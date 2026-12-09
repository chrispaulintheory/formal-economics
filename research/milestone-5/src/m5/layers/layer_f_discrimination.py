"""Layer F: Mechanism Discrimination (Milestone 5 §7, §8, §9, §10, §12).

Evaluates competing economic mechanisms jointly to separate:
  - CAUSAL_EFFECT_IDENTIFIED_UNDER_ASSUMPTIONS (unique mechanism passing Layers A, D, E)
  - CAUSAL_EFFECT_REFUTED_UNDER_ASSUMPTIONS (predictive proxy refuted by intervention / strong IV)
  - CAUSAL_EFFECT_NOT_IDENTIFIED (predictive support without causal identification)
  - OBSERVATIONALLY_EQUIVALENT (competing mechanisms indistinguishable on available observations)
  - MODEL_INADEQUATE (missing mechanism: residuals retain structured non-white-noise dynamics)
  - MEASUREMENT_INADEQUATE (proxy failure / severe attenuation / leakage rather than mechanism failure)
  - PREDICTIVE_RELATIONSHIP_NOT_SUPPORTED (null environment with white-noise residuals)
  - INSUFFICIENT_EVIDENCE (underpowered / ambiguous)
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.stats import t as student_t

from ..mechanisms.spec import CausalGraphSpec, IDENTIFICATION_MECHANISMS
from ..ontology import IdentificationCertificate, IdentificationVerdict, StructuredVerdict
from .layer_a_measurement import audit_measurement
from .layer_d_prediction import _expanding_oos_predictions, clark_west_test, diagnose_residual_structure, evaluate_prediction
from .layer_e_identification import evaluate_causal_identification


def holm_bonferroni(p_values: List[float]) -> List[float]:
    m = len(p_values)
    if m == 0:
        return []
    order = np.argsort(p_values)
    adj = np.ones(m, dtype=float)
    running = 0.0
    for rank, idx in enumerate(order):
        val = min(1.0, float(p_values[idx]) * (m - rank))
        running = max(running, val)
        adj[idx] = running
    return [round(float(x), 5) for x in adj]


def dm_non_nested(e1: np.ndarray, e2: np.ndarray, horizon: int = 1) -> Dict[str, Any]:
    """Two-sided Harvey-Leybourne-Newbold Diebold-Mariano test comparing two non-nested models.
    Aligns trailing overlapping evaluation quarters if two series have different start dates."""
    a1 = np.asarray(e1, dtype=float)
    a2 = np.asarray(e2, dtype=float)
    m = min(len(a1), len(a2))
    if m < 10:
        return {"dm_stat": 0.0, "p_value": 1.0, "n": m}
    d = a1[-m:] ** 2 - a2[-m:] ** 2
    d = d[np.isfinite(d)]
    n = len(d)
    if n < 10:
        return {"dm_stat": 0.0, "p_value": 1.0, "n": n}
    d_bar = float(np.mean(d))
    dc = d - d_bar
    L = max(0, horizon - 1)
    lrv = float(np.dot(dc, dc) / n)
    for k in range(1, min(L + 1, n - 1)):
        w = 1.0 - k / (L + 1.0)
        lrv += 2.0 * w * float(np.dot(dc[k:], dc[:-k]) / n)
    lrv = max(lrv, 1e-12)
    dm = d_bar / math.sqrt(lrv / n)
    h = max(1, horizon)
    hln = math.sqrt(max(1e-6, (n + 1.0 - 2.0 * h + h * (h - 1.0) / n) / n))
    stat = dm * hln
    pval = float(2.0 * student_t.sf(abs(stat), df=max(1, n - 1)))
    return {"dm_stat": round(stat, 4), "p_value": round(pval, 5), "n": int(n)}


@dataclass
class CandidateChannel:
    """One candidate economic mechanism channel evaluated by Layer F."""
    mechanism_id: str
    family: str
    driver_col: str
    lags: Tuple[int, ...] = (1, 2)
    include_contemporaneous: bool = False
    primary_lag: int = 1
    graph_spec: Optional[CausalGraphSpec] = None
    secondary_proxy_col: Optional[str] = None
    declared_reliability: Optional[float] = None
    declared_proxy_bias_flag: bool = False
    declared_leakage_flag: bool = False


DEFAULT_MACRO_CHANNELS: List[CandidateChannel] = [
    CandidateChannel("M1_DEMAND_SLACK", "DEMAND", "u_gap", lags=(1, 2), include_contemporaneous=False, primary_lag=1),
    CandidateChannel("M3_ENERGY_IMPORT_SUPPLY", "SUPPLY", "pi_oil", lags=(1,), include_contemporaneous=True, primary_lag=0),
    CandidateChannel("M5_EXPECTATIONS_ANCHORED", "EXPECTATIONS", "pi_exp_survey", lags=(1,), include_contemporaneous=False, primary_lag=1),
    CandidateChannel("M4_WAGE_CONFLICT", "CONFLICT", "pi_wage_ulc", lags=(1, 2), include_contemporaneous=False, primary_lag=1),
    CandidateChannel("M6_FISCAL_TRANSFER_DEMAND", "FISCAL", "primary_deficit_gdp", lags=(1, 2), include_contemporaneous=False, primary_lag=1),
    CandidateChannel("M8_MONETARY_CREDIT", "MONETARY", "policy_rate", lags=(1, 2), include_contemporaneous=False, primary_lag=1),
]


def _driver_max_abs_corr(df: pd.DataFrame, col_a: str, col_b: str, lag_a: int, lag_b: int) -> float:
    """Compute max absolute correlation between two aligned drivers (raw and positive-part)."""
    sa = pd.to_numeric(df[col_a], errors="coerce").shift(lag_a)
    sb = pd.to_numeric(df[col_b], errors="coerce").shift(lag_b)
    ok = sa.notna() & sb.notna()
    if ok.sum() < 15:
        return 0.0
    a, b = sa[ok].values.astype(float), sb[ok].values.astype(float)
    if np.std(a) < 1e-8 or np.std(b) < 1e-8:
        return 0.0
    c_raw = abs(float(np.corrcoef(a, b)[0, 1]))
    ap, bp = np.maximum(0.0, a), np.maximum(0.0, b)
    c_pos = abs(float(np.corrcoef(ap, bp)[0, 1])) if (np.std(ap) > 1e-8 and np.std(bp) > 1e-8) else 0.0
    return round(max(c_raw, c_pos), 4)


def _make_channel_graph(
    ch: CandidateChannel,
    outcome_col: str,
    closed_backdoor_families: set,
    instrument_cols: List[str],
    has_feedback: bool = False,
) -> CausalGraphSpec:
    """Construct a CausalGraphSpec for channel `ch`, using conservative unobserved confounding
    unless the family is explicitly declared backdoor-closed."""
    if ch.graph_spec is not None:
        return ch.graph_spec
    is_closed = ch.family in closed_backdoor_families
    obs_nodes = [f"{outcome_col}_l", ch.driver_col, outcome_col] + list(instrument_cols)
    unobs = [] if is_closed else [f"U_{ch.family.lower()}_confounder"]
    edges = [(f"{outcome_col}_l", outcome_col), (ch.driver_col, outcome_col)]
    if not is_closed:
        edges.append((unobs[0], ch.driver_col))
        edges.append((unobs[0], outcome_col))
    for zc in instrument_cols:
        edges.append((zc, ch.driver_col))
    fb = [(outcome_col, ch.driver_col)] if (has_feedback or ch.family in ("MONETARY", "CONFLICT", "FISCAL")) else []
    if is_closed:
        fb = []
    return CausalGraphSpec(
        name=f"{ch.mechanism_id}_{ch.driver_col}",
        treatment=ch.driver_col,
        outcome=outcome_col,
        observed_nodes=obs_nodes,
        unobserved_nodes=unobs,
        directed_edges=edges,
        instruments=list(instrument_cols),
        feedback_pairs=fb,
    )


def discriminate_mechanisms(
    df: pd.DataFrame,
    outcome_col: str = "pi_cpi",
    channels: Optional[List[CandidateChannel]] = None,
    design_regime: str = "observational_only",
    instrument_map: Optional[Dict[str, List[str]]] = None,
    env_col: Optional[str] = None,
    intervened_family: Optional[str] = None,
    closed_backdoor_families: Optional[List[str]] = None,
    alpha: float = 0.05,
    min_gain_pct: float = 1.5,
    collinearity_threshold: float = 0.80,
) -> Dict[str, Any]:
    """Layer F: Jointly evaluate candidate mechanisms across Measurement (A), Prediction (D),
    Causal Identification (E), Equivalence, Missing-Mechanism, and Null discrimination.

    Returns a dictionary containing:
      - verdict_layer_a: aggregated Layer A measurement verdict
      - verdict_layer_d: best predictive Layer D verdict
      - verdict_layer_e: causal identification verdict for top/intervened channel
      - verdict_layer_f: mechanism discrimination StructuredVerdict
      - certificate: IdentificationCertificate for focal mechanism
      - per_channel: detailed diagnostic table for every candidate channel
      - ar2_residual_diagnostics: white-noise vs missing-mechanism check on AR(2) baseline
    """
    cand_list = list(channels) if channels is not None else list(DEFAULT_MACRO_CHANNELS)
    inst_map = dict(instrument_map or {})
    closed_set = set(closed_backdoor_families or [])

    # Keep only channels whose driver_col is present in df (or record missing explicitly)
    present_channels = [c for c in cand_list if c.driver_col in df.columns]
    missing_channels = [c.mechanism_id for c in cand_list if c.driver_col not in df.columns]

    # For observational analysis when env_col exists, evaluate Layer D strictly on observational slice (env==0)
    # so interventional variance does not distort observational predictive diagnostics!
    df_obs = df[df[env_col] == 0].copy() if (env_col and env_col in df.columns and (df[env_col] == 0).sum() >= 35) else df.copy()

    # 1. Baseline AR(2) residual diagnostics (for Missing Mechanism vs Null!)
    y_obs = pd.to_numeric(df_obs[outcome_col], errors="coerce").values.astype(float)
    n_obs = len(y_obs)
    X_ar2 = np.column_stack([np.ones(n_obs), pd.Series(y_obs).shift(1).values, pd.Series(y_obs).shift(2).values])
    ok_ar2 = np.isfinite(y_obs) & np.all(np.isfinite(X_ar2), axis=1)
    if np.sum(ok_ar2) >= 24:
        fit_ar2 = sm.OLS(y_obs[ok_ar2], X_ar2[ok_ar2]).fit()
        ar2_resid_diag = diagnose_residual_structure(fit_ar2.resid, y_series=y_obs[ok_ar2], X_design=X_ar2[ok_ar2])
    else:
        ar2_resid_diag = {"structured_misspecification": False, "n": int(np.sum(ok_ar2))}

    # 2. Evaluate Layer A (Measurement) & Layer D (Prediction) on every present channel
    per_channel: Dict[str, Dict[str, Any]] = {}
    oos_errors: Dict[str, np.ndarray] = {}
    cw_pvals: List[float] = []
    valid_pred_keys: List[str] = []

    for ch in present_channels:
        meas_v = audit_measurement(
            df_obs,
            treatment_col=ch.driver_col,
            outcome_col=outcome_col,
            secondary_proxy_col=ch.secondary_proxy_col,
            declared_reliability=ch.declared_reliability,
            declared_proxy_bias_flag=ch.declared_proxy_bias_flag,
            declared_leakage_flag=ch.declared_leakage_flag,
        )
        pred_v = evaluate_prediction(
            df_obs,
            treatment_col=ch.driver_col,
            outcome_col=outcome_col,
            lags=ch.lags,
            include_contemporaneous=ch.include_contemporaneous,
            alpha=alpha,
            min_gain_pct=min_gain_pct,
        )
        # Recompute OOS error vector for pairwise non-nested DM equivalence checks
        x_ser = pd.to_numeric(df_obs[ch.driver_col], errors="coerce")
        extra_cols = ([x_ser.values] if ch.include_contemporaneous else []) + [x_ser.shift(lg).values for lg in ch.lags]
        X_cand = np.column_stack([X_ar2] + extra_cols)
        ya, yh0, yh1 = _expanding_oos_predictions(y_obs, X_ar2, X_cand)
        oos_errors[ch.family] = (ya - yh1) if len(ya) > 0 else np.array([])

        cw = pred_v.evidence["clark_west"]
        per_channel[ch.family] = {
            "mechanism_id": ch.mechanism_id,
            "driver_col": ch.driver_col,
            "primary_lag": ch.primary_lag,
            "measurement_verdict": meas_v.verdict.value,
            "measurement_details": meas_v.evidence,
            "prediction_verdict": pred_v.verdict.value,
            "cw_p_raw": cw["p_onesided"],
            "oos_rmse": cw["rmse_cand"],
            "oos_rmse_base": cw["rmse_base"],
            "oos_gain_pct": cw["gain_pct"],
            "residual_diagnostics": pred_v.evidence["residual_diagnostics"],
            "_meas_obj": meas_v,
            "_pred_obj": pred_v,
            "_channel": ch,
        }
        cw_pvals.append(float(cw["p_onesided"]))
        valid_pred_keys.append(ch.family)

    # Apply Holm-Bonferroni FWER correction across all K candidate mechanisms!
    holm_ps = holm_bonferroni(cw_pvals)
    for fam, hp in zip(valid_pred_keys, holm_ps):
        per_channel[fam]["cw_p_holm"] = hp
        per_channel[fam]["predictive_supported_holm"] = bool(
            hp < alpha
            and per_channel[fam]["oos_gain_pct"] >= min_gain_pct
            and per_channel[fam]["measurement_verdict"] != IdentificationVerdict.MEASUREMENT_INADEQUATE.value
        )

    # Identify measurement-failed channels
    meas_failed = [f for f, d in per_channel.items() if d["measurement_verdict"] == IdentificationVerdict.MEASUREMENT_INADEQUATE.value]
    pred_supported = [f for f, d in per_channel.items() if d["predictive_supported_holm"]]

    # Rank present channels by OOS gain (descending)
    ranked = sorted(per_channel.keys(), key=lambda f: per_channel[f]["oos_gain_pct"], reverse=True)
    top_fam = ranked[0] if ranked else None

    # 3. Special focal override: if an intervention or IV specifically targets a family, evaluate it in Layer E!
    focal_fam = top_fam
    if design_regime == "controlled_intervention" and intervened_family and intervened_family in per_channel:
        focal_fam = intervened_family
    elif design_regime in ("instrumental_variable", "local_projection_external_shock") and inst_map:
        # Pick the instrumented family with highest OOS gain or first available instrumented family
        inst_fams = [f for f in ranked if f in inst_map and len(inst_map[f]) > 0]
        if inst_fams:
            focal_fam = inst_fams[0]

    # 4. Run Layer E on focal_fam (and on any other instrumented/intervened families)
    focal_e_verdict: Optional[StructuredVerdict] = None
    focal_cert: Optional[IdentificationCertificate] = None
    if focal_fam is not None:
        fch = per_channel[focal_fam]["_channel"]
        f_ivs = inst_map.get(focal_fam, [])
        # Determine effective design regime for focal_fam
        eff_regime = design_regime
        if design_regime == "controlled_intervention" and intervened_family and focal_fam != intervened_family:
            eff_regime = "observational_only"
        elif design_regime in ("instrumental_variable", "local_projection_external_shock") and not f_ivs:
            eff_regime = "observational_only"

        g_spec = _make_channel_graph(fch, outcome_col, closed_set, f_ivs)
        focal_e_verdict, focal_cert = evaluate_causal_identification(
            df=df,
            treatment_col=fch.driver_col,
            outcome_col=outcome_col,
            graph_spec=g_spec,
            design_regime=eff_regime,
            instrument_cols=f_ivs,
            env_col=env_col,
            lag_x=fch.primary_lag,
            alpha=alpha,
        )

    # 5. Synthesize Layer F Mechanism Discrimination Verdict
    claim_f = f"Discriminate among {len(present_channels)} candidate economic mechanisms for {outcome_col} (design={design_regime})."
    alternatives = [f"{per_channel[f]['mechanism_id']} ({f}: gain={per_channel[f]['oos_gain_pct']:.2f}%, p_holm={per_channel[f]['cw_p_holm']:.4f})" for f in ranked]

    # Case A: Controlled intervention or strong IV actively resolved focal family!
    if focal_e_verdict is not None and design_regime in ("controlled_intervention", "instrumental_variable", "local_projection_external_shock"):
        if focal_e_verdict.verdict == IdentificationVerdict.CAUSAL_EFFECT_IDENTIFIED_UNDER_ASSUMPTIONS:
            f_verdict = IdentificationVerdict.CAUSAL_EFFECT_IDENTIFIED_UNDER_ASSUMPTIONS
            f_selected = focal_fam
            f_reason = f"Identifying variation ({design_regime}) uniquely identified {focal_fam} ({per_channel[focal_fam]['mechanism_id']})."
            f_limits = list(focal_e_verdict.limits_of_conclusion)
            f_resolve = list(focal_e_verdict.what_would_resolve)
        elif focal_e_verdict.verdict == IdentificationVerdict.CAUSAL_EFFECT_REFUTED_UNDER_ASSUMPTIONS:
            f_verdict = IdentificationVerdict.CAUSAL_EFFECT_REFUTED_UNDER_ASSUMPTIONS
            f_selected = focal_fam
            f_reason = (
                f"Identifying variation ({design_regime}) REFUTED a direct causal effect for {focal_fam} "
                f"despite observational predictive gain ({per_channel[focal_fam]['oos_gain_pct']:.1f}%)."
            )
            f_limits = list(focal_e_verdict.limits_of_conclusion)
            f_resolve = [f"Investigate unobserved confounders or alternative mechanisms outside {focal_fam}."]
        else:
            f_verdict = focal_e_verdict.verdict
            f_selected = focal_fam
            f_reason = f"Identifying variation ({design_regime}) for {focal_fam} returned {focal_e_verdict.verdict.value}."
            f_limits = list(focal_e_verdict.limits_of_conclusion)
            f_resolve = list(focal_e_verdict.what_would_resolve)

    # Case B: Observational-only regime (or no identifying variation for top channel)
    else:
        # B1: Severe measurement failure with NO clean predictive winner -> MEASUREMENT_INADEQUATE
        if meas_failed and not pred_supported:
            f_verdict = IdentificationVerdict.MEASUREMENT_INADEQUATE
            f_selected = meas_failed[0]
            f_reason = f"Measurement audit failed for {meas_failed} (low proxy reliability, bias, missingness, or leakage) while no clean mechanism passed predictive screening."
            f_limits = [
                "Cannot distinguish mechanism absence from proxy failure when measurement reliability is inadequate.",
            ]
            f_resolve = [f"Replace noisy/biased proxies in {meas_failed} with direct measurements or errors-in-variables instruments."]

        # B2: NO candidate beats AR(2) after Holm correction -> Missing Mechanism vs Null!
        elif not pred_supported:
            if ar2_resid_diag.get("structured_misspecification", False):
                f_verdict = IdentificationVerdict.MODEL_INADEQUATE
                f_selected = None
                f_reason = (
                    f"No candidate mechanism improved forecasts over AR(2) after Holm correction, AND AR(2) residuals "
                    f"retain structured unexplained dynamics ({'; '.join(ar2_resid_diag.get('triggers', []))}), "
                    "indicating a missing mechanism outside the candidate library."
                )
                f_limits = [
                    "Detects missing systematic structure relative to AR(2); cannot tell what the missing mechanism is without new observables.",
                ]
                f_resolve = ["Expand observables and candidate mechanism library to capture the unmodeled persistent/regime factor."]
            else:
                f_verdict = IdentificationVerdict.PREDICTIVE_RELATIONSHIP_NOT_SUPPORTED
                f_selected = None
                f_reason = (
                    "No candidate mechanism beat AR(2) after Holm FWER correction AND baseline residuals are consistent "
                    "with stationary white noise (no missing-mechanism signature detected)."
                )
                f_limits = [
                    "Null predictive result does not prove zero effect below minimum detectable effect size (statistical power limit).",
                ]
                f_resolve = ["Increase sample size or test with exogenous variation if a small mechanism effect is hypothesized."]

        # B3: At least one candidate beats AR(2) predictively (Layer D = PREDICTIVE_RELATIONSHIP_SUPPORTED)
        else:
            # Check observational equivalence against rivals!
            top_d = per_channel[top_fam]
            top_ch = top_d["_channel"]
            top_err = oos_errors[top_fam]
            equiv_rivals: List[Dict[str, Any]] = []
            for rfam in ranked[1:]:
                rd = per_channel[rfam]
                rch = rd["_channel"]
                corr_ab = _driver_max_abs_corr(df_obs, top_ch.driver_col, rch.driver_col, top_ch.primary_lag, rch.primary_lag)
                dm_pair = dm_non_nested(top_err, oos_errors[rfam], horizon=1)
                # Rival is observationally equivalent if:
                # (i) drivers are highly collinear (|r| >= 0.80) AND rival also has positive OOS gain, OR
                # (ii) rival is also predictively supported (or CW p_raw < 0.05 & gain >= 1.5%) AND DM cannot distinguish them (p >= 0.10)!
                if (corr_ab >= collinearity_threshold and rd["oos_gain_pct"] >= min_gain_pct) or (
                    rd["cw_p_raw"] < alpha and rd["oos_gain_pct"] >= min_gain_pct and dm_pair["p_value"] >= 0.10
                ):
                    equiv_rivals.append({
                        "rival_family": rfam,
                        "rival_mechanism_id": rd["mechanism_id"],
                        "driver_abs_corr": corr_ab,
                        "dm_p_vs_top": dm_pair["p_value"],
                        "rival_gain_pct": rd["oos_gain_pct"],
                    })

            if equiv_rivals:
                f_verdict = IdentificationVerdict.OBSERVATIONALLY_EQUIVALENT
                f_selected = top_fam
                rival_names = [r["rival_family"] for r in equiv_rivals]
                f_reason = (
                    f"Top predictive family {top_fam} (gain {top_d['oos_gain_pct']:.1f}%) is observationally "
                    f"indistinguishable from rival(s) {rival_names} via collinearity or non-nested DM overlap."
                )
                f_limits = [
                    "Multiple distinct mechanisms explain the observed distribution equally well.",
                    "Selecting a single winner on observational data alone would be scientifically arbitrary.",
                ]
                f_resolve = [
                    f"Introduce an intervention or instrument that moves {top_fam} independently of {rival_names}.",
                ]
            elif top_d["residual_diagnostics"].get("structured_misspecification", False) and top_d["oos_gain_pct"] < 15.0:
                f_verdict = IdentificationVerdict.MODEL_INADEQUATE
                f_selected = top_fam
                f_reason = (
                    f"Best candidate {top_fam} provides modest predictive gain ({top_d['oos_gain_pct']:.1f}%) "
                    f"but leaves severe structured residual misspecification ({top_d['residual_diagnostics'].get('triggers', [])})."
                )
                f_limits = ["Substantial unexplained systematic dynamics remain outside the candidate library."]
                f_resolve = ["Investigate omitted persistent shocks or nonlinear mechanisms."]
            elif focal_e_verdict is not None and focal_e_verdict.verdict == IdentificationVerdict.CAUSAL_EFFECT_IDENTIFIED_UNDER_ASSUMPTIONS:
                f_verdict = IdentificationVerdict.CAUSAL_EFFECT_IDENTIFIED_UNDER_ASSUMPTIONS
                f_selected = top_fam
                f_reason = (
                    f"{top_fam} ({top_d['mechanism_id']}) uniquely beats AR(2) (gain {top_d['oos_gain_pct']:.1f}%, "
                    f"Holm p={top_d['cw_p_holm']:.4f}), has no observationally equivalent rival, and passed Layer E "
                    "causal identification under explicitly stated closed-backdoor assumptions and empirical falsifiers."
                )
                f_limits = list(focal_e_verdict.limits_of_conclusion)
                f_resolve = list(focal_e_verdict.what_would_resolve)
            else:
                # Predictive winner exists, NO equivalent rival in library, BUT Layer E refused causal ID!
                f_verdict = IdentificationVerdict.CAUSAL_EFFECT_NOT_IDENTIFIED
                f_selected = top_fam
                f_reason = (
                    f"Layer D supports predictive power for {top_fam} (gain {top_d['oos_gain_pct']:.1f}%, "
                    f"Holm p={top_d['cw_p_holm']:.4f}), BUT Layer E refused causal identification "
                    f"({focal_e_verdict.verdict.value if focal_e_verdict else 'NO_ID'}) due to unblocked confounding, "
                    "reverse causality, or failed empirical falsifiers."
                )
                f_limits = (
                    list(focal_e_verdict.limits_of_conclusion) if focal_e_verdict else
                    ["Observational predictive association cannot be upgraded into causal mechanism identification."]
                )
                f_resolve = (
                    list(focal_e_verdict.what_would_resolve) if focal_e_verdict else
                    ["Provide controlled intervention data or a valid external instrument."]
                )

    # Strip private helper objects from JSON-serializable per_channel table
    clean_per_channel = {
        fam: {k: v for k, v in d.items() if not k.startswith("_")}
        for fam, d in per_channel.items()
    }

    verdict_f = StructuredVerdict(
        layer="F_MechanismDiscrimination",
        verdict=f_verdict,
        claim=claim_f,
        evidence={
            "selected_or_focal_family": f_selected,
            "top_predictive_family": top_fam,
            "predictive_supported_families_holm": pred_supported,
            "measurement_inadequate_families": meas_failed,
            "missing_channel_columns": missing_channels,
            "ar2_residual_diagnostics": ar2_resid_diag,
            "reason": f_reason,
            "per_channel": clean_per_channel,
        },
        assumptions_required=(
            focal_e_verdict.assumptions_required if focal_e_verdict else
            ["Holm-Bonferroni FWER control across candidate library; AR(2) baseline adequacy."]
        ),
        uncertainty={
            "top_gain_pct": per_channel[top_fam]["oos_gain_pct"] if top_fam else 0.0,
            "top_cw_p_holm": per_channel[top_fam]["cw_p_holm"] if top_fam else 1.0,
            "layer_e_uncertainty": focal_e_verdict.uncertainty if focal_e_verdict else {},
        },
        alternatives_considered=alternatives,
        limits_of_conclusion=f_limits,
        what_would_resolve=f_resolve,
    )

    # Representative Layer A and Layer D verdicts (Layer D reflects Holm FWER across all K candidates!)
    rep_fam = focal_fam or top_fam
    verdict_a = per_channel[rep_fam]["_meas_obj"] if rep_fam else StructuredVerdict(
        layer="A_Measurement", verdict=IdentificationVerdict.MEASUREMENT_INADEQUATE, claim="No candidate drivers present."
    )
    if top_fam:
        raw_d = per_channel[top_fam]["_pred_obj"]
        d_holm_ok = per_channel[top_fam]["predictive_supported_holm"]
        verdict_d = StructuredVerdict(
            layer="D_Prediction",
            verdict=IdentificationVerdict.PREDICTIVE_RELATIONSHIP_SUPPORTED if d_holm_ok else IdentificationVerdict.PREDICTIVE_RELATIONSHIP_NOT_SUPPORTED,
            claim=raw_d.claim,
            evidence={**raw_d.evidence, "cw_p_holm": per_channel[top_fam]["cw_p_holm"], "k_candidates_tested": len(present_channels)},
            assumptions_required=raw_d.assumptions_required + ["Holm-Bonferroni FWER control across candidate mechanism library."],
            uncertainty={**raw_d.uncertainty, "cw_p_holm": per_channel[top_fam]["cw_p_holm"]},
            alternatives_considered=raw_d.alternatives_considered,
            limits_of_conclusion=raw_d.limits_of_conclusion,
            what_would_resolve=raw_d.what_would_resolve,
        )
    else:
        verdict_d = StructuredVerdict(
            layer="D_Prediction", verdict=IdentificationVerdict.INSUFFICIENT_EVIDENCE, claim="No candidate drivers present."
        )

    return {
        "verdict_layer_a": verdict_a,
        "verdict_layer_d": verdict_d,
        "verdict_layer_e": focal_e_verdict,
        "verdict_layer_f": verdict_f,
        "certificate": focal_cert,
        "per_channel": clean_per_channel,
        "ar2_residual_diagnostics": ar2_resid_diag,
        "selected_family": f_selected,
        "top_predictive_family": top_fam,
    }
