"""Evidence-Based Assumption Auditing & End-to-End Controlled Verdict Pipeline (Milestone 7 §§4–11).

Repairs every Milestone 6 auditing failure:
  1. Weak valid IVs -> `INSUFFICIENT_IDENTIFYING_VARIATION` (routed to AR sets),
     NEVER `EMPIRICALLY_CONTRADICTED`.
  2. Classical measurement error under valid IV -> `MEASUREMENT_ATTENUATION_DETECTED`
     (2SLS remains consistent!), NEVER falsely contradicting IV identification.
  3. Simultaneous feedback with valid exogenous shifter -> skips feedback-violated
     static d-separation pairs and does NOT mislabel feedback dynamics as exclusion failure.
  4. Benjamini-Hochberg FDR control across all necessary-implication diagnostics so
     running multiple checks does not inflate false-contradiction rates on valid designs.
  5. Analytical power computed and reported for every placebo & negative-control test.
  6. Uses ONLY `certificate.verified_instruments` (never rejected instruments).
  7. Builds the repaired `AssumptionDependencyGraph` (NEVER marking the supplied graph
     verified!) and issues the final `ScientificVerdict` strictly through
     `issue_scientific_verdict()`.
"""
from __future__ import annotations

import hashlib
import math
from typing import Any, Dict, List, Optional, Sequence, Tuple

import networkx as nx
import numpy as np
import pandas as pd
import statsmodels.api as sm
from linearmodels.iv import IV2SLS
from scipy.stats import norm, t as student_t

from ..epistemology import (
    Assumption,
    AssumptionCategory,
    AssumptionDependencyGraph,
    AssumptionRole,
    AssumptionStatus,
    ClaimType,
    DiagnosticFailureCause,
    EpistemicNode,
    EpistemicNodeType,
    EstimationResult,
    Evidence,
    EvidenceKind,
    KnowledgeTier,
    ScientificClaim,
    ScientificVerdict,
    Scope,
    VerdictRegister,
    VerdictStatus,
    Warrant,
    issue_scientific_verdict,
    summarize_assumption_ledger,
)
from ..epistemology.provenance import (
    _ENGINE_PROVENANCE_TOKEN,
    stamp_engine_provenance,
    utc_now_iso,
)
from ..estimation import (
    estimate_backdoor_ols,
    estimate_intervention_ols,
    estimate_iv_2sls_and_ar,
    tost_equivalence_test,
)
from ..identification import (
    CausalGraphSpec,
    GraphDependentCertificate,
    TimingSpec,
    build_graph_dependent_certificate,
    period_shift_series,
    resolve_time_index,
)


def _df_fingerprint(df: pd.DataFrame, cols: Sequence[str]) -> str:
    present = [c for c in sorted(set(cols)) if c in df.columns]
    if not present:
        return "empty"
    arr = df[present].apply(pd.to_numeric, errors="coerce").to_numpy(dtype=float)
    arr_clean = np.nan_to_num(arr, nan=-999999.0)
    return hashlib.sha256(np.round(arr_clean, 6).tobytes()).hexdigest()[:16]


def _two_sided_power(se: float, benchmark_effect: float, alpha: float) -> float:
    """Asymptotic two-sided test power to detect `benchmark_effect` at level `alpha` given `se`."""
    if se <= 1e-12 or not np.isfinite(se):
        return 0.0
    z_crit = float(norm.ppf(1.0 - alpha / 2.0))
    ncp = abs(benchmark_effect) / se
    pwr = float(norm.sf(z_crit - ncp) + norm.cdf(-z_crit - ncp))
    return round(min(1.0, max(0.0, pwr)), 4)


def _benjamini_hochberg(p_values: Sequence[float]) -> List[float]:
    """Exact Benjamini-Hochberg FDR-adjusted p-values (q-values)."""
    m = len(p_values)
    if m == 0:
        return []
    indexed = sorted(enumerate(p_values), key=lambda kv: kv[1])
    q_vals = [1.0] * m
    prev = 1.0
    for rank_idx in range(m - 1, -1, -1):
        orig_idx, pv = indexed[rank_idx]
        rank = rank_idx + 1
        q = min(prev, float(pv) * m / rank)
        q = min(1.0, max(0.0, q))
        q_vals[orig_idx] = q
        prev = q
    return q_vals


def _lead_placebo_test(
    df: pd.DataFrame,
    outcome_col: str,
    target_col: str,
    control_cols: Sequence[str],
    timing_spec: TimingSpec,
    alpha: float = 0.01,
) -> Dict[str, Any]:
    """Test whether future lead target_{t+1} predicts current Y_t using exact period lookup (Repair D)."""
    time_info = resolve_time_index(df, timing_spec, control_cols=control_cols)
    if not time_info.get("ok") or not time_info.get("uses_period_index"):
        return {"ok": False, "p_value": 1.0, "stat": 0.0, "power_025sd": 0.0}
    src_df = time_info["sorted_df"]
    work = pd.DataFrame(index=src_df.index)
    work["y"] = pd.to_numeric(src_df[outcome_col], errors="coerce")
    work["const"] = 1.0
    work["target_curr"] = period_shift_series(src_df[target_col], timing_spec.treatment_lag, time_info)
    # Include contemporaneous controls (and any declared lagged controls)
    pre_cols = ["const", "target_curr"]
    for lg in timing_spec.outcome_lags:
        work[f"y_l{lg}"] = period_shift_series(src_df[outcome_col], lg, time_info)
        pre_cols.append(f"y_l{lg}")
    espec_lp = timing_spec.resolved_estimand_spec()
    extra_x_lags = set(timing_spec.treatment_lags_controls)
    if espec_lp.horizon_end > 0:
        extra_x_lags.update(range(1, espec_lp.horizon_end + 1))
    for lg in sorted(extra_x_lags):
        if lg != timing_spec.treatment_lag:
            work[f"x_l{lg}"] = period_shift_series(src_df[target_col], timing_spec.treatment_lag + lg, time_info)
            pre_cols.append(f"x_l{lg}")
    for cc in control_cols:
        if cc in src_df.columns and cc not in (outcome_col, target_col):
            work[f"c_{cc}"] = period_shift_series(src_df[cc], timing_spec.control_shift(cc), time_info)
            pre_cols.append(f"c_{cc}")
    work["lead1"] = period_shift_series(src_df[target_col], timing_spec.treatment_lag - 1, time_info)
    work = work.dropna()
    if len(work) < len(pre_cols) + 12 or float(work["lead1"].std()) < 1e-10:
        return {"ok": False, "p_value": 1.0, "stat": 0.0, "power_025sd": 0.0}

    cols = pre_cols + ["lead1"]
    fit = sm.OLS(work["y"], work[cols]).fit(
        cov_type="HAC" if timing_spec.is_time_series else "HC3",
        **({"cov_kwds": {"maxlags": max(1, min(4, len(work) // 10))}} if timing_spec.is_time_series else {}),
        use_t=True,
    )
    coef = float(fit.params["lead1"])
    se = float(fit.bse["lead1"])
    pv = float(fit.pvalues["lead1"])
    # Power to detect a 0.25 SD(Y)/SD(lead1) anticipatory/confounding violation
    bench = 0.25 * float(work["y"].std()) / max(float(work["lead1"].std()), 1e-8)
    pwr = _two_sided_power(se, bench, alpha=alpha)
    return {
        "ok": True,
        "n": int(len(work)),
        "coef": round(coef, 4),
        "se": round(se, 4),
        "stat": round(abs(coef / max(se, 1e-12)), 4),
        "p_value": round(pv, 5),
        "power_025sd": pwr,
    }


def _negative_control_test(
    df: pd.DataFrame,
    neg_control_col: str,
    target_cols: Sequence[str],
    control_cols: Sequence[str],
    timing_spec: TimingSpec,
    alpha: float = 0.01,
) -> Dict[str, Any]:
    """Test whether instrument(s)/treatment affect a negative-control outcome using exact period lookup."""
    time_info = resolve_time_index(df, timing_spec, control_cols=control_cols)
    if not time_info.get("ok"):
        return {"ok": False, "p_value": 1.0, "stat": 0.0, "power_025sd": 0.0, "std_effect": 0.0}
    src_df = time_info["sorted_df"]
    work = pd.DataFrame(index=src_df.index)
    work["nc"] = pd.to_numeric(src_df[neg_control_col], errors="coerce")
    work["const"] = 1.0
    exog = ["const"]
    for cc in control_cols:
        if cc in src_df.columns and cc != neg_control_col and cc not in target_cols:
            work[f"c_{cc}"] = period_shift_series(src_df[cc], timing_spec.control_shift(cc), time_info)
            exog.append(f"c_{cc}")
    z_names = []
    for zc in target_cols:
        if zc in src_df.columns:
            work[f"z_{zc}"] = period_shift_series(src_df[zc], timing_spec.treatment_lag, time_info)
            z_names.append(f"z_{zc}")
    work = work.dropna()
    if len(work) < len(exog) + len(z_names) + 12 or not z_names:
        return {"ok": False, "p_value": 1.0, "stat": 0.0, "power_025sd": 0.0, "std_effect": 0.0}

    fit = sm.OLS(work["nc"], work[exog + z_names]).fit(
        cov_type="HAC" if timing_spec.is_time_series else "HC3",
        **({"cov_kwds": {"maxlags": max(1, min(4, len(work) // 10))}} if timing_spec.is_time_series else {}),
        use_t=True,
    )
    R = np.zeros((len(z_names), len(exog) + len(z_names)))
    for j in range(len(z_names)):
        R[j, len(exog) + j] = 1.0
    w = fit.wald_test(R, scalar=True)
    pv = float(w.pvalue)
    b0 = float(fit.params[z_names[0]])
    se0 = float(fit.bse[z_names[0]])
    sd_z = max(float(work[z_names[0]].std()), 1e-8)
    sd_nc = max(float(work["nc"].std()), 1e-8)
    std_eff = abs(b0) * sd_z / sd_nc
    bench = 0.25 * sd_nc / sd_z
    pwr = _two_sided_power(se0, bench, alpha=alpha)
    return {
        "ok": True,
        "negative_control_col": neg_control_col,
        "n": int(len(work)),
        "stat": round(float(w.statistic), 4),
        "p_value": round(pv, 5),
        "std_effect": round(std_eff, 4),
        "power_025sd": pwr,
    }


def _is_ci_failure_load_bearing(
    graph_spec: CausalGraphSpec,
    a: str,
    b: str,
    design_regime: str,
    verified_ivs: Sequence[str],
    prop_adj: Sequence[str],
) -> bool:
    """Determine whether rejecting d-separation (a _|_ b | cond) breaks causal identification (Repair B).

    Tests three structural perturbations explaining an observed dependence between `a` and `b`:
      1. Directed edge `a -> b` (if acyclic)
      2. Directed edge `b -> a` (if acyclic)
      3. Latent common cause `U_ab -> a` and `U_ab -> b`
    If ALL THREE perturbations preserve graphical identification of (X, Y) under the supplied
    design and adjustment set / verified instruments, the omitted edge is provably non-load-bearing
    for identification (e.g., an omitted edge strictly among pre-treatment controls W1 -> W2).
    """
    base_G = nx.DiGraph()
    base_G.add_nodes_from(sorted(graph_spec.all_nodes()))
    base_G.add_edges_from(sorted(set(graph_spec.directed_edges)))
    x = graph_spec.treatment
    y = graph_spec.outcome
    adj_set = set(prop_adj)
    ivs = list(verified_ivs)

    def _still_identified(Gp: nx.DiGraph) -> bool:
        if not nx.is_directed_acyclic_graph(Gp):
            return False
        if design_regime in ("instrumental_variable", "local_projection_external_shock"):
            if not ivs:
                return False
            G_no_x = Gp.copy()
            G_no_x.remove_edges_from(list(G_no_x.out_edges(x)))
            desc_x = nx.descendants(Gp, x) | {x}
            if adj_set & desc_x:
                return False
            for z in ivs:
                if z not in Gp or z in adj_set:
                    return False
                if nx.is_d_separator(Gp, {z}, {x}, adj_set):
                    return False
                if not nx.is_d_separator(G_no_x, {z}, {y}, adj_set):
                    return False
            return True
        else:
            # Backdoor / intervention
            desc_x = nx.descendants(Gp, x) | {x}
            if adj_set & desc_x:
                return False
            G_no_x = Gp.copy()
            G_no_x.remove_edges_from(list(G_no_x.out_edges(x)))
            return bool(nx.is_d_separator(G_no_x, {x}, {y}, adj_set))

    # Build the 3 perturbations
    perturbations: List[nx.DiGraph] = []
    g1 = base_G.copy()
    g1.add_edge(a, b)
    if nx.is_directed_acyclic_graph(g1):
        perturbations.append(g1)
    g2 = base_G.copy()
    g2.add_edge(b, a)
    if nx.is_directed_acyclic_graph(g2):
        perturbations.append(g2)
    g3 = base_G.copy()
    u_node = f"__U_PERTURB_{a}_{b}"
    g3.add_node(u_node)
    g3.add_edge(u_node, a)
    g3.add_edge(u_node, b)
    perturbations.append(g3)

    if not perturbations:
        return True
    return not all(_still_identified(Gp) for Gp in perturbations)


def _graph_ci_tests(
    df: pd.DataFrame,
    graph_spec: CausalGraphSpec,
    max_tests: int = 6,
    *,
    design_regime: str = "observational_only",
    verified_ivs: Sequence[str] = (),
    prop_adj: Sequence[str] = (),
) -> List[Dict[str, Any]]:
    """Test observable d-separation implications from G, skipping feedback-connected pairs
    and tagging whether each implication is load-bearing for causal identification."""
    G = nx.DiGraph()
    G.add_nodes_from(sorted(graph_spec.all_nodes()))
    G.add_edges_from(sorted(set(graph_spec.directed_edges)))
    # Also add feedback edges so we never claim independence between feedback-connected variables!
    fb_nodes: set = set()
    for u, v in graph_spec.feedback_pairs:
        fb_nodes.add(u)
        fb_nodes.add(v)
    if not nx.is_directed_acyclic_graph(G):
        return []

    obs_in_df = sorted(n for n in graph_spec.observed_nodes if n in df.columns)
    results: List[Dict[str, Any]] = []
    tested: set = set()
    for i, a in enumerate(obs_in_df):
        for b in obs_in_df[i + 1 :]:
            if len(results) >= max_tests:
                break
            if G.has_edge(a, b) or G.has_edge(b, a):
                continue
            # Do NOT test static DAG d-separation involving simultaneous feedback nodes
            if a in fb_nodes or b in fb_nodes:
                continue
            key = (a, b)
            if key in tested:
                continue
            cand_conds: List[List[str]] = [[]]
            pa_a = sorted(p for p in G.predecessors(a) if p in obs_in_df and p != b and p not in fb_nodes)
            pa_b = sorted(p for p in G.predecessors(b) if p in obs_in_df and p != a and p not in fb_nodes)
            if pa_a:
                cand_conds.append(pa_a)
            if pa_b and pa_b != pa_a:
                cand_conds.append(pa_b)
            for cond in cand_conds:
                if nx.is_d_separator(G, {a}, {b}, set(cond)):
                    tested.add(key)
                    work = pd.DataFrame({
                        "a": pd.to_numeric(df[a], errors="coerce"),
                        "b": pd.to_numeric(df[b], errors="coerce"),
                        "const": 1.0,
                    })
                    cols = ["const", "a"]
                    for c in cond:
                        work[f"c_{c}"] = pd.to_numeric(df[c], errors="coerce")
                        cols.append(f"c_{c}")
                    work = work.dropna()
                    if len(work) < len(cols) + 12 or float(work["a"].std()) < 1e-8 or float(work["b"].std()) < 1e-8:
                        break
                    fit = sm.OLS(work["b"], work[cols]).fit(cov_type="HC3", use_t=True)
                    pv = float(fit.pvalues["a"])
                    se = float(fit.bse["a"])
                    std_eff = abs(float(fit.params["a"])) * float(work["a"].std()) / max(float(work["b"].std()), 1e-8)
                    bench = 0.25 * float(work["b"].std()) / max(float(work["a"].std()), 1e-8)
                    lb = _is_ci_failure_load_bearing(
                        graph_spec, a, b, design_regime=design_regime, verified_ivs=verified_ivs, prop_adj=prop_adj
                    )
                    results.append({
                        "node_a": a,
                        "node_b": b,
                        "cond": list(cond),
                        "implied_ci": f"{a} _|_ {b} | {cond}",
                        "load_bearing_for_identification": lb,
                        "p_value": round(pv, 5),
                        "std_effect": round(std_eff, 4),
                        "power_025sd": _two_sided_power(se, bench, alpha=0.01),
                        "n": int(len(work)),
                    })
                    break
    return results


def run_epistemic_causal_audit(
    df: pd.DataFrame,
    outcome_col: str,
    treatment_col: str,
    graph_spec: CausalGraphSpec,
    design_regime: str = "observational_only",
    instrument_cols: Optional[Sequence[str]] = None,
    adjustment_set: Optional[Sequence[str]] = None,
    env_col: Optional[str] = None,
    environment_node: Optional[str] = None,
    intervention_node: Optional[str] = None,
    assignment_col: Optional[str] = None,
    negative_control_col: Optional[str] = None,
    regime_col: Optional[str] = None,
    state_col: Optional[str] = None,
    secondary_proxy_col: Optional[str] = None,
    timing_spec: Optional[TimingSpec] = None,
    sesoi_raw: Optional[float] = None,
    sesoi_std: Optional[float] = None,
    specified_effect_size: Optional[float] = None,
    gamma_max_std: float = 0.10,
    fdr_alpha: float = 0.01,
    alpha: float = 0.05,
    scope: Optional[Scope] = None,
    causal_claim: Optional[str] = None,
    claim_id: str = "CLAIM_CAUSAL_PRIMARY",
    interference_detected: bool = False,
    registry: Optional[VerdictRegister] = None,
) -> Dict[str, Any]:
    """Execute the full Milestone 7.1 epistemic causal audit pipeline:
      1. Build genuinely graph-dependent identification certificate (ENGINE_COMPUTED provenance).
      2. Estimate using ONLY graph-verified instruments & explicit TimingSpec.
      3. Run evidence-based assumption diagnostics with BH-FDR control and power reporting.
      4. Build repaired AND/OR AssumptionDependencyGraph (NEVER marking supplied graph verified!).
      5. Issue immutable, provenance-bound ScientificVerdict strictly via `issue_scientific_verdict()`.
    """
    ts = timing_spec or TimingSpec()
    prop_ivs = list(instrument_cols or [])
    prop_adj = list(adjustment_set or [])
    claim_text = causal_claim or f"Causal effect of {treatment_col} on {outcome_col} ({design_regime})"
    eff_scope = scope or Scope(
        population_or_economy="unspecified_sample",
        time_period=f"n={len(df)}_observations",
        institutional_regime=",".join(graph_spec.institutional_assumptions) or "unspecified_institution",
        model_class="linear_structural_model",
        data_provenance="unspecified",  # Fixes W14: never default unspecified input to 'empirical_observed'
    )
    fp = _df_fingerprint(df, [outcome_col, treatment_col] + prop_ivs + prop_adj)

    # 1. Substantive graph-dependent certificate
    cert: GraphDependentCertificate = build_graph_dependent_certificate(
        certificate_id=f"CERT_{graph_spec.name}_{design_regime}",
        causal_claim=claim_text,
        graph_spec=graph_spec,
        design_regime=design_regime,
        proposed_instruments=prop_ivs,
        proposed_adjustment_set=prop_adj,
        environment_node=environment_node,
        intervention_node=intervention_node,
        dataset=df,
        timing_spec=ts,
    )
    ident_res = cert.to_identification_result()

    # 2. Core assumptions ledger
    assumptions: List[Assumption] = []
    # Explicit assumption: supplied graph matches reality (NEVER marked FORMALLY_ESTABLISHED!)
    a_graph_reality = Assumption(
        assumption_id="A_GRAPH_MATCHES_REALITY",
        statement=f"Supplied causal graph '{graph_spec.name}' (hash={cert.graph_hash}) accurately reflects real-world causal structure with no omitted confounders or excluded edges.",
        categories=[AssumptionCategory.CAUSAL, AssumptionCategory.IDENTIFICATION],
        tier=KnowledgeTier.T6_BEHAVIORAL_ASSUMPTION,
        status=AssumptionStatus.NOT_IDENTIFIABLE_FROM_AVAILABLE_EVIDENCE,
        is_testable_with_current_data=True,
        is_sufficiently_verifiable_from_data=False,
        identifiable_from_available_evidence=False,
        identification_boundary_note="Graph correctness as a description of reality is NEVER verified by graphical certification.",
        role=AssumptionRole.GRAPH_REALITY,
    )
    assumptions.append(a_graph_reality)

    # Measurement assumption (separates proxy attenuation from IV consistency!)
    a_meas = Assumption(
        assumption_id="A_MEASUREMENT_VALIDITY",
        statement=f"Observable '{treatment_col}' measures the intended causal treatment construct without estimator-invalidating measurement distortion.",
        categories=[AssumptionCategory.MEASUREMENT],
        tier=KnowledgeTier.T5_EMPIRICAL_REGULARITY,
        status=AssumptionStatus.NOT_IDENTIFIABLE_FROM_AVAILABLE_EVIDENCE,
        is_testable_with_current_data=secondary_proxy_col is not None,
        is_sufficiently_verifiable_from_data=False,
        identifiable_from_available_evidence=False,
        identification_boundary_note="Secondary-proxy correlation checks inter-proxy consistency only; classical measurement error in X leaves valid 2SLS consistent.",
    )
    meas_info: Dict[str, Any] = {"secondary_proxy_checked": False, "inter_proxy_corr": None, "attenuation_detected": False}
    measurement_valid_for_estimator = True
    if secondary_proxy_col and secondary_proxy_col in df.columns and treatment_col in df.columns:
        pair = df[[treatment_col, secondary_proxy_col]].apply(pd.to_numeric, errors="coerce").dropna()
        if len(pair) >= 15 and float(pair[treatment_col].std()) > 1e-8 and float(pair[secondary_proxy_col].std()) > 1e-8:
            r = float(pair[treatment_col].corr(pair[secondary_proxy_col]))
            low_corr = bool(abs(r) < 0.60)
            meas_info = {
                "secondary_proxy_checked": True,
                "secondary_proxy_col": secondary_proxy_col,
                "inter_proxy_corr": round(r, 4),
                "attenuation_detected": low_corr,
            }
            a_meas.record_evidence(Evidence(
                evidence_id="EV_MEAS_PROXY",
                test_name="secondary_proxy_consistency",
                kind=EvidenceKind.MEASUREMENT_PROXY_CHECK,
                passed=not low_corr,
                statistic=round(r, 4),
                sample_size=int(len(pair)),
                dataset_fingerprint=fp,
                possible_failure_causes=[DiagnosticFailureCause.MEASUREMENT_ERROR] if low_corr else [],
                details=(
                    f"r({treatment_col}, {secondary_proxy_col}) = {r:.3f}. "
                    + ("Classical measurement error attenuates OLS but leaves valid 2SLS consistent." if low_corr else "Proxies concordant (construct validity still unverified).")
                ),
            ))
            # Under OLS / observational backdoor, severe proxy attenuation invalidates naive OLS consistency;
            # under IV with a valid external instrument, 2SLS stays consistent for classical error in X!
            if low_corr and design_regime not in ("instrumental_variable", "local_projection_external_shock"):
                measurement_valid_for_estimator = False
    assumptions.append(a_meas)

    # Repair B: Explicitly expose previously hidden warrant assumptions!
    a_linearity = Assumption(
        assumption_id="A_LINEARITY",
        statement=f"Conditional expectation of '{outcome_col}' given '{treatment_col}' and controls {prop_adj} is well-approximated by a linear functional form.",
        categories=[AssumptionCategory.MATHEMATICAL, AssumptionCategory.STATISTICAL],
        tier=KnowledgeTier.T6_BEHAVIORAL_ASSUMPTION,
        status=AssumptionStatus.NOT_IDENTIFIABLE_FROM_AVAILABLE_EVIDENCE,
        is_testable_with_current_data=False,
        is_sufficiently_verifiable_from_data=False,
        identifiable_from_available_evidence=False,
        role=AssumptionRole.LINEARITY,
        identification_boundary_note="Linear adjustment/2SLS can be biased under strong nonlinear confounding.",
    )
    a_homog = Assumption(
        assumption_id="A_EFFECT_HOMOGENEITY",
        statement=f"Treatment effect of '{treatment_col}' on '{outcome_col}' is homogeneous across instruments and regimes (otherwise IV identifies LATE).",
        categories=[AssumptionCategory.CAUSAL, AssumptionCategory.STATISTICAL],
        tier=KnowledgeTier.T6_BEHAVIORAL_ASSUMPTION,
        status=AssumptionStatus.NOT_IDENTIFIABLE_FROM_AVAILABLE_EVIDENCE,
        is_testable_with_current_data=False,
        is_sufficiently_verifiable_from_data=False,
        identifiable_from_available_evidence=False,
        role=AssumptionRole.EFFECT_HOMOGENEITY,
        identification_boundary_note="Overidentification and cross-regime tests reject under EITHER exclusion failure OR heterogeneous treatment effects.",
    )
    time_info_audit = resolve_time_index(df, ts, control_cols=prop_adj)
    t_meta_audit = {
        "uses_period_index": bool(time_info_audit.get("uses_period_index", False)),
        "time_index_col": time_info_audit.get("time_index_col"),
        "sampling_frequency": time_info_audit.get("sampling_frequency"),
        "period_step": int(time_info_audit.get("period_step", 1)),
        "is_regular_grid": time_info_audit.get("is_regular_grid"),
        "missing_periods_count": int(time_info_audit.get("missing_periods_count", 0)),
        "missing_period_fraction": float(time_info_audit.get("missing_period_fraction", 0.0)),
        "n_observed_periods": int(time_info_audit.get("n_observed_periods", len(df))),
        "was_unsorted": bool(time_info_audit.get("was_unsorted", False)),
    }

    a_temporal_or_order = Assumption(
        assumption_id="A_TIME_INDEX_REGULARITY" if ts.requires_time_index(prop_adj) else "A_ROW_ORDER_EXCHANGEABILITY",
        statement=(
            f"Temporal alignment uses explicit period index '{t_meta_audit['time_index_col']}' "
            f"(frequency={t_meta_audit['sampling_frequency']}, regular_grid={t_meta_audit['is_regular_grid']}, "
            f"missing_periods={t_meta_audit['missing_periods_count']}); lags are built by exact period lookup (never raw row shift)."
            if ts.requires_time_index(prop_adj)
            else "Cross-sectional observations have arbitrary row ordering; lead/lag row-order tests are disabled."
        ),
        categories=[AssumptionCategory.STATISTICAL, AssumptionCategory.BOUNDARY],
        tier=KnowledgeTier.T5_EMPIRICAL_REGULARITY,
        status=AssumptionStatus.ASSUMED_NOT_VERIFIED,
        is_testable_with_current_data=False,
        is_sufficiently_verifiable_from_data=False,
        identifiable_from_available_evidence=False,
        role=AssumptionRole.TIME_INDEX_REGULARITY,
    )
    assumptions.extend([a_linearity, a_homog, a_temporal_or_order])

    if t_meta_audit["missing_periods_count"] > 0:
        assumptions.append(Assumption(
            assumption_id="A_MISSING_PERIOD_HANDLING",
            statement=(
                f"{t_meta_audit['missing_periods_count']} missing periods detected ({t_meta_audit['missing_period_fraction']:.1%}) "
                f"in '{t_meta_audit['time_index_col']}'; incomplete lag transitions are dropped as NaN without interpolation or row compression, "
                "assuming missingness is ignorable conditional on observed controls."
            ),
            categories=[AssumptionCategory.STATISTICAL, AssumptionCategory.BOUNDARY],
            tier=KnowledgeTier.T6_BEHAVIORAL_ASSUMPTION,
            status=AssumptionStatus.NOT_IDENTIFIABLE_FROM_AVAILABLE_EVIDENCE,
            is_testable_with_current_data=False,
            is_sufficiently_verifiable_from_data=False,
            identifiable_from_available_evidence=False,
            role=AssumptionRole.TIME_INDEX_REGULARITY,
        ))

    a_nc_validity: Optional[Assumption] = None
    if negative_control_col and negative_control_col in df.columns:
        a_nc_validity = Assumption(
            assumption_id="A_NEGATIVE_CONTROL_VALIDITY",
            statement=f"Negative-control outcome '{negative_control_col}' is causally unaffected by '{treatment_col}' (and instruments) and shares the relevant confounding structure.",
            categories=[AssumptionCategory.CAUSAL, AssumptionCategory.MEASUREMENT],
            tier=KnowledgeTier.T6_BEHAVIORAL_ASSUMPTION,
            status=AssumptionStatus.NOT_IDENTIFIABLE_FROM_AVAILABLE_EVIDENCE,
            is_testable_with_current_data=False,
            is_sufficiently_verifiable_from_data=False,
            identifiable_from_available_evidence=False,
            role=AssumptionRole.NEGATIVE_CONTROL_VALIDITY,
            identification_boundary_note="Negative-control rejection implies EITHER identification failure OR invalid negative control.",
        )
        assumptions.append(a_nc_validity)

    # Non-load-bearing & joint-ambiguous diagnostic holders (do NOT falsely contradict identification!)
    a_non_load_bearing = Assumption(
        assumption_id="A_GRAPH_NON_LOAD_BEARING_IMPLICATIONS",
        statement="Auxiliary d-separation implications among controls that do not open biasing paths between treatment and outcome.",
        categories=[AssumptionCategory.BOUNDARY, AssumptionCategory.STATISTICAL],
        tier=KnowledgeTier.T5_EMPIRICAL_REGULARITY,
        status=AssumptionStatus.TESTABLE_NOT_TESTED,
        is_testable_with_current_data=True,
        is_sufficiently_verifiable_from_data=False,
        identifiable_from_available_evidence=True,
    )
    a_joint_implication = Assumption(
        assumption_id="A_JOINT_OBSERVABLE_IMPLICATION",
        statement="Joint observable implications whose rejection reflects ambiguity between identification and auxiliary assumptions (homogeneity / negative-control validity).",
        categories=[AssumptionCategory.BOUNDARY, AssumptionCategory.STATISTICAL],
        tier=KnowledgeTier.T5_EMPIRICAL_REGULARITY,
        status=AssumptionStatus.TESTABLE_NOT_TESTED,
        is_testable_with_current_data=True,
        is_sufficiently_verifiable_from_data=False,
        identifiable_from_available_evidence=True,
    )

    # 3. Design-specific estimation & FDR-controlled empirical diagnostics
    est_dict: Dict[str, Any] = {"ok": False, "estimator": "none", "n": 0}
    # Each tuple: (pass_target_assumption, fail_target_assumption, evidence_obj, raw_p_value, effect_size_gate_passed, attribution_kind, candidate_causes)
    necessary_test_bucket: List[Tuple[Assumption, Assumption, Evidence, float, bool, str, List[str]]] = []
    joint_rejection_records: List[Dict[str, Any]] = []
    non_load_bearing_rejections: List[Dict[str, Any]] = []

    if cert.unsupported_reason is not None or not time_info_audit.get("ok", True):
        est_dict = {
            "ok": False,
            "estimator": "unsupported",
            "n": int(len(df)),
            "unsupported_design": True,
            "unsupported_reason": cert.unsupported_reason or time_info_audit.get("unsupported_reason"),
            "timing_valid": False,
            "temporal_metadata": t_meta_audit,
        }
    elif design_regime in ("instrumental_variable", "local_projection_external_shock"):
        # CRITICAL FIX: Estimate ONLY using `cert.verified_instruments` (never rejected IVs)!
        use_ivs = list(cert.verified_instruments)
        a_rel = Assumption(
            assumption_id="A_IV_RELEVANCE",
            statement=f"Verified instrument(s) {use_ivs or prop_ivs} provide sufficient first-stage variation in '{treatment_col}' (robust F >= 10).",
            categories=[AssumptionCategory.STATISTICAL, AssumptionCategory.IDENTIFICATION],
            tier=KnowledgeTier.T5_EMPIRICAL_REGULARITY,
            status=AssumptionStatus.TESTABLE_NOT_TESTED,
            is_testable_with_current_data=True,
            is_sufficiently_verifiable_from_data=True,
            identifiable_from_available_evidence=True,
        )
        a_excl = Assumption(
            assumption_id="A_IV_EXCLUSION_EXOGENEITY",
            statement=f"Instrument(s) {use_ivs or prop_ivs} satisfy exclusion and exogeneity relative to '{outcome_col}'.",
            categories=[AssumptionCategory.CAUSAL, AssumptionCategory.IDENTIFICATION],
            tier=KnowledgeTier.T4_CAUSAL_IDENTIFIED,
            status=AssumptionStatus.NOT_IDENTIFIABLE_FROM_AVAILABLE_EVIDENCE,
            is_testable_with_current_data=(len(use_ivs) >= 2 or negative_control_col is not None),
            is_sufficiently_verifiable_from_data=False,
            identifiable_from_available_evidence=False,
            identification_boundary_note="Single-IV exclusion cannot be verified from observational data; passing necessary tests never proves exclusion.",
        )

        if use_ivs and cert.conditional_identification:
            est_dict = estimate_iv_2sls_and_ar(
                df, outcome_col, treatment_col, use_ivs, prop_adj,
                timing_spec=ts, gamma_max_std=gamma_max_std, alpha=alpha,
            )
            if est_dict.get("ok"):
                weak_id = bool(est_dict["weak_identification"])
                a_rel.record_evidence(Evidence(
                    evidence_id="EV_IV_FIRST_STAGE",
                    test_name="first_stage_robust_f",
                    kind=EvidenceKind.WEAK_VARIATION_CHECK,
                    passed=not weak_id,
                    statistic=est_dict["first_stage_f_robust"],
                    p_value=est_dict["first_stage_p_robust"],
                    sample_size=est_dict["n"],
                    dataset_fingerprint=fp,
                    possible_failure_causes=[DiagnosticFailureCause.WEAK_IDENTIFYING_VARIATION] if weak_id else [],
                    details=(
                        f"Robust F={est_dict['first_stage_f_robust']} (p={est_dict['first_stage_p_robust']}), "
                        f"Conventional F={est_dict['first_stage_f_conv']} (p={est_dict['first_stage_p_conv']}). "
                        + ("Weak identifying variation routes to Anderson-Rubin inference; does NOT establish instrument invalidity." if weak_id else "Strong first stage (establishes relevance only, NOT exclusion).")
                    ),
                ))
                a_excl.sensitivity_summary = est_dict.get("conley_hansen_rossi")

                # Necessary test 1: Overidentification (Hansen J / Wooldridge)
                # Repair B: Overid tests (Exclusion AND Effect Homogeneity) jointly — NEVER blame exclusion alone!
                ov = est_dict.get("overidentification", {})
                if ov.get("applicable"):
                    ev_ov = Evidence(
                        evidence_id="EV_IV_OVERID",
                        test_name="overidentification_j",
                        kind=EvidenceKind.NECESSARY_IMPLICATION,
                        passed=True,  # updated after BH-FDR
                        statistic=ov["stat"],
                        p_value=ov["p_value"],
                        sample_size=est_dict["n"],
                        dataset_fingerprint=fp,
                        possible_failure_causes=[
                            DiagnosticFailureCause.FALSE_ASSUMPTION,
                            DiagnosticFailureCause.HETEROGENEOUS_EFFECT_LATE,
                        ],
                        details=f"Overidentification ({ov['test_name']}): stat={ov['stat']}, p={ov['p_value']}. Jointly tests IV exclusion AND treatment-effect homogeneity (LATE heterogeneity also rejects).",
                    )
                    necessary_test_bucket.append((
                        a_excl,
                        a_joint_implication,
                        ev_ov,
                        float(ov["p_value"]),
                        True,
                        "joint_ambiguous",
                        ["A_IV_EXCLUSION_EXOGENEITY", "A_EFFECT_HOMOGENEITY"],
                    ))

                # Necessary test 2: Cross-regime stability (jointly tests exclusion AND regime homogeneity!)
                work = est_dict["_work_frame"]
                exog_names = est_dict["_exog_names"]
                z_names = est_dict["_z_names"]
                bw = est_dict["_bandwidth"]
                if regime_col and regime_col in df.columns:
                    reg_s = df.loc[work.index, regime_col]
                    vals = sorted(reg_s.dropna().unique())
                    if len(vals) == 2:
                        s1, s2 = work[reg_s == vals[0]], work[reg_s == vals[1]]
                        if len(s1) >= 25 and len(s2) >= 25:
                            try:
                                cov_kw = {"cov_type": "kernel", "kernel": "bartlett", "bandwidth": max(1, bw), "debiased": True} if bw > 0 else {"cov_type": "robust", "debiased": True}
                                r1 = IV2SLS(s1["y"], s1[exog_names], s1[["x"]], s1[z_names]).fit(**cov_kw)
                                r2 = IV2SLS(s2["y"], s2[exog_names], s2[["x"]], s2[z_names]).fit(**cov_kw)
                                f1 = float(r1.first_stage.diagnostics.loc["x", "f.stat"])
                                f2 = float(r2.first_stage.diagnostics.loc["x", "f.stat"])
                                if f1 >= 10.0 and f2 >= 10.0:
                                    b1, se1 = float(r1.params["x"]), float(r1.std_errors["x"])
                                    b2, se2 = float(r2.params["x"]), float(r2.std_errors["x"])
                                    se_diff = math.sqrt(max(1e-12, se1 ** 2 + se2 ** 2))
                                    z_diff = (b1 - b2) / se_diff
                                    p_stab = float(2.0 * norm.sf(abs(z_diff)))
                                    pwr_stab = _two_sided_power(se_diff, 0.25 * float(work["y"].std()) / max(float(work["x"].std()), 1e-8), alpha=fdr_alpha)
                                    ev_st = Evidence(
                                        evidence_id="EV_IV_REGIME_STABILITY",
                                        test_name="cross_regime_iv_stability",
                                        kind=EvidenceKind.NECESSARY_IMPLICATION,
                                        passed=True,
                                        statistic=round(z_diff, 4),
                                        p_value=round(p_stab, 5),
                                        power_estimate=pwr_stab,
                                        sample_size=int(len(s1) + len(s2)),
                                        dataset_fingerprint=fp,
                                        possible_failure_causes=[
                                            DiagnosticFailureCause.FALSE_ASSUMPTION,
                                            DiagnosticFailureCause.STRUCTURAL_INSTABILITY,
                                            DiagnosticFailureCause.HETEROGENEOUS_EFFECT_LATE,
                                        ],
                                        details=f"Regime 1 beta={b1:.3f} (F={f1:.1f}) vs Regime 2 beta={b2:.3f} (F={f2:.1f}), p={p_stab:.5f}. Jointly tests exclusion AND cross-regime effect homogeneity.",
                                    )
                                    necessary_test_bucket.append((
                                        a_excl,
                                        a_joint_implication,
                                        ev_st,
                                        p_stab,
                                        True,
                                        "joint_ambiguous",
                                        ["A_IV_EXCLUSION_EXOGENEITY", "A_EFFECT_HOMOGENEITY"],
                                    ))
                            except Exception:
                                pass

                # Necessary test 3: Instrument lead placebo — Repair B: ONLY on declared time series
                # (NEVER on cross-sectional data whose rows may be sorted by X!)
                z_has_fb = any(use_ivs[0] in pair for pair in graph_spec.feedback_pairs)
                if ts.is_time_series and not z_has_fb:
                    lp = _lead_placebo_test(df, outcome_col, use_ivs[0], prop_adj, ts, alpha=fdr_alpha)
                    if lp.get("ok"):
                        ev_lp = Evidence(
                            evidence_id="EV_IV_LEAD_PLACEBO",
                            test_name="instrument_lead_placebo",
                            kind=EvidenceKind.NECESSARY_IMPLICATION,
                            passed=True,
                            statistic=lp["stat"],
                            p_value=lp["p_value"],
                            power_estimate=lp["power_025sd"],
                            sample_size=lp["n"],
                            dataset_fingerprint=fp,
                            possible_failure_causes=[
                                DiagnosticFailureCause.FALSE_ASSUMPTION,
                                DiagnosticFailureCause.MODEL_MISSPECIFICATION,
                                DiagnosticFailureCause.CHANCE_REJECTION,
                            ],
                            details=f"Future lead of '{use_ivs[0]}' predicting current '{outcome_col}': p={lp['p_value']}, power(0.25SD)={lp['power_025sd']}.",
                        )
                        necessary_test_bucket.append((
                            a_excl,
                            a_excl,
                            ev_lp,
                            float(lp["p_value"]),
                            True,
                            "direct_load_bearing",
                            ["A_IV_EXCLUSION_EXOGENEITY"],
                        ))

                # Necessary test 4: Negative-control outcome — Repair B: jointly tests Exclusion AND NC Validity!
                if negative_control_col and negative_control_col in df.columns:
                    nc = _negative_control_test(df, negative_control_col, use_ivs, prop_adj, ts, alpha=fdr_alpha)
                    if nc.get("ok"):
                        ev_nc = Evidence(
                            evidence_id="EV_IV_NEG_CONTROL",
                            test_name="negative_control_outcome",
                            kind=EvidenceKind.NECESSARY_IMPLICATION,
                            passed=True,
                            statistic=nc["stat"],
                            p_value=nc["p_value"],
                            power_estimate=nc["power_025sd"],
                            sample_size=nc["n"],
                            dataset_fingerprint=fp,
                            possible_failure_causes=[
                                DiagnosticFailureCause.FALSE_ASSUMPTION,
                                DiagnosticFailureCause.MODEL_MISSPECIFICATION,
                            ],
                            details=f"Negative control '{negative_control_col}': p={nc['p_value']}, std_eff={nc['std_effect']}, power(0.25SD)={nc['power_025sd']}. Jointly tests IV exclusion AND negative-control validity.",
                        )
                        necessary_test_bucket.append((
                            a_excl,
                            a_joint_implication,
                            ev_nc,
                            float(nc["p_value"]),
                            bool(nc["std_effect"] >= 0.12),
                            "joint_ambiguous",
                            ["A_IV_EXCLUSION_EXOGENEITY", "A_NEGATIVE_CONTROL_VALIDITY"],
                        ))
            else:
                a_rel.record_evidence(Evidence(
                    evidence_id="EV_IV_INSUFFICIENT_SAMPLE",
                    test_name="first_stage_sample_check",
                    kind=EvidenceKind.WEAK_VARIATION_CHECK,
                    passed=False,
                    sample_size=int(est_dict.get("n", 0)),
                    dataset_fingerprint=fp,
                    possible_failure_causes=[DiagnosticFailureCause.INSUFFICIENT_SAMPLE_SIZE],
                    details=str(est_dict.get("reason", "insufficient_observations")),
                ))
        assumptions.extend([a_rel, a_excl])

    elif design_regime == "controlled_intervention" and env_col and env_col in df.columns:
        a_do = Assumption(
            assumption_id="A_CLEAN_INTERVENTION_DO",
            statement=f"Intervention regime ({env_col}==1) implements clean surgical do({treatment_col}) with full compliance, no interference/spillover, and no selective take-up.",
            categories=[AssumptionCategory.IDENTIFICATION, AssumptionCategory.INTERVENTION],
            tier=KnowledgeTier.T4_CAUSAL_IDENTIFIED,
            status=AssumptionStatus.TESTABLE_NOT_TESTED,
            is_testable_with_current_data=True,
            is_sufficiently_verifiable_from_data=False,
            identifiable_from_available_evidence=False,
            identification_boundary_note="Even clean randomized interventions depend on SUTVA (no interference), compliance, and scope conditions.",
        )
        if interference_detected:
            a_do.record_evidence(Evidence(
                evidence_id="EV_INT_INTERFERENCE",
                test_name="sutva_interference_check",
                kind=EvidenceKind.NECESSARY_IMPLICATION,
                passed=False,
                dataset_fingerprint=fp,
                possible_failure_causes=[DiagnosticFailureCause.FALSE_ASSUMPTION],
                details="Interference / spillover detected across treated and control units, violating SUTVA.",
            ))

        if cert.conditional_identification:
            est_dict = estimate_intervention_ols(
                df, outcome_col, treatment_col, env_col, prop_adj,
                timing_spec=ts, assignment_col=assignment_col, state_col=state_col, alpha=alpha,
            )
            if est_dict.get("ok"):
                itv = est_dict["_itv_frame"]
                obs = est_dict["_obs_frame"]
                # Compliance & selective take-up check (when assignment_col supplied)
                if "assign" in itv.columns and float(itv["assign"].std()) > 1e-8:
                    fit_c = sm.OLS(itv["x"], sm.add_constant(itv["assign"])).fit()
                    r2_c = float(fit_c.rsquared)
                    comp_rate = float(fit_c.params["assign"])
                    resid_tu = fit_c.resid.values
                    sel_fit = sm.OLS(itv["y"], sm.add_constant(np.column_stack([itv["assign"].values, resid_tu]))).fit(cov_type="HC3", use_t=True)
                    sel_p = float(sel_fit.pvalues.iloc[2])
                    imperfect = (r2_c < 0.85) or (abs(comp_rate - 1.0) > 0.20)
                    ev_comp = Evidence(
                        evidence_id="EV_INT_COMPLIANCE",
                        test_name="intervention_compliance_selection",
                        kind=EvidenceKind.NECESSARY_IMPLICATION,
                        passed=True,
                        statistic=round(r2_c, 4),
                        p_value=round(sel_p, 5),
                        sample_size=int(len(itv)),
                        dataset_fingerprint=fp,
                        possible_failure_causes=[DiagnosticFailureCause.FALSE_ASSUMPTION],
                        details=f"Compliance R2={r2_c:.3f}, slope={comp_rate:.3f}, take-up selection p={sel_p:.5f}.",
                    )
                    necessary_test_bucket.append((
                        a_do,
                        a_do,
                        ev_comp,
                        sel_p if imperfect else 1.0,
                        imperfect,
                        "direct_load_bearing",
                        ["A_CLEAN_INTERVENTION_DO"],
                    ))
        assumptions.append(a_do)

    else:
        # Observational backdoor
        a_bd = Assumption(
            assumption_id="A_BACKDOOR_UNCONFOUNDEDNESS",
            statement=f"No unobserved confounder affects both '{treatment_col}' and '{outcome_col}' conditional on {prop_adj}.",
            categories=[AssumptionCategory.CAUSAL, AssumptionCategory.IDENTIFICATION],
            tier=KnowledgeTier.T6_BEHAVIORAL_ASSUMPTION,
            status=AssumptionStatus.NOT_IDENTIFIABLE_FROM_AVAILABLE_EVIDENCE,
            is_testable_with_current_data=True,
            is_sufficiently_verifiable_from_data=False,
            identifiable_from_available_evidence=False,
            role=AssumptionRole.UNCONFOUNDEDNESS,
            identification_boundary_note="Unconfoundedness is fundamentally untestable from observational data alone; Cinelli-Hazlett bounds quantify confounder strength needed to overturn the estimate.",
        )
        if cert.conditional_identification:
            est_dict = estimate_backdoor_ols(df, outcome_col, treatment_col, prop_adj, timing_spec=ts, alpha=alpha)
            if est_dict.get("ok"):
                a_bd.sensitivity_summary = est_dict.get("cinelli_hazlett")
                # Repair B: Lead placebo ONLY on declared time series AND ONLY when outcome-lag policy feedback
                # is NOT declared (under x_t <- y_{t-1}, future x_{t+1} legitimately responds to current y_t!).
                has_declared_policy_feedback = bool(ts.outcome_lags) or any(
                    {outcome_col, treatment_col} == set(pair) for pair in graph_spec.feedback_pairs
                )
                if ts.is_time_series and not has_declared_policy_feedback:
                    lp = _lead_placebo_test(df, outcome_col, treatment_col, prop_adj, ts, alpha=fdr_alpha)
                    if lp.get("ok"):
                        ev_lp = Evidence(
                            evidence_id="EV_BD_LEAD_PLACEBO",
                            test_name="observational_lead_placebo",
                            kind=EvidenceKind.NECESSARY_IMPLICATION,
                            passed=True,
                            statistic=lp["stat"],
                            p_value=lp["p_value"],
                            power_estimate=lp["power_025sd"],
                            sample_size=lp["n"],
                            dataset_fingerprint=fp,
                            possible_failure_causes=[
                                DiagnosticFailureCause.FALSE_ASSUMPTION,
                                DiagnosticFailureCause.MODEL_MISSPECIFICATION,
                                DiagnosticFailureCause.CHANCE_REJECTION,
                            ],
                            details=f"Lead placebo for '{treatment_col}' given contemporaneous {prop_adj}: p={lp['p_value']}, power(0.25SD)={lp['power_025sd']}.",
                        )
                        necessary_test_bucket.append((
                            a_bd,
                            a_bd,
                            ev_lp,
                            float(lp["p_value"]),
                            True,
                            "direct_load_bearing",
                            ["A_BACKDOOR_UNCONFOUNDEDNESS"],
                        ))
                # Negative control — Repair B: jointly tests Backdoor Unconfoundedness AND NC Validity!
                if negative_control_col and negative_control_col in df.columns:
                    nc = _negative_control_test(df, negative_control_col, [treatment_col], prop_adj, ts, alpha=fdr_alpha)
                    if nc.get("ok"):
                        ev_nc = Evidence(
                            evidence_id="EV_BD_NEG_CONTROL",
                            test_name="negative_control_outcome",
                            kind=EvidenceKind.NECESSARY_IMPLICATION,
                            passed=True,
                            statistic=nc["stat"],
                            p_value=nc["p_value"],
                            power_estimate=nc["power_025sd"],
                            sample_size=nc["n"],
                            dataset_fingerprint=fp,
                            possible_failure_causes=[
                                DiagnosticFailureCause.FALSE_ASSUMPTION,
                                DiagnosticFailureCause.MODEL_MISSPECIFICATION,
                            ],
                            details=f"Negative control '{negative_control_col}': p={nc['p_value']}, std_eff={nc['std_effect']}, power={nc['power_025sd']}. Jointly tests unconfoundedness AND negative-control validity.",
                        )
                        necessary_test_bucket.append((
                            a_bd,
                            a_joint_implication,
                            ev_nc,
                            float(nc["p_value"]),
                            bool(nc["std_effect"] >= 0.12),
                            "joint_ambiguous",
                            ["A_BACKDOOR_UNCONFOUNDEDNESS", "A_NEGATIVE_CONTROL_VALIDITY"],
                        ))
        assumptions.append(a_bd)

    # 4. Graph-implied conditional independence checks (respecting feedback & load-bearing relevance!)
    ci_checks = _graph_ci_tests(
        df,
        graph_spec,
        design_regime=design_regime,
        verified_ivs=cert.verified_instruments,
        prop_adj=prop_adj,
    )
    for idx_ci, ci in enumerate(ci_checks):
        is_lb = bool(ci.get("load_bearing_for_identification", True))
        ev_ci = Evidence(
            evidence_id=f"EV_GRAPH_CI_{idx_ci}",
            test_name=f"dag_ci:{ci['implied_ci']}",
            kind=EvidenceKind.NECESSARY_IMPLICATION,
            passed=True,
            statistic=ci["std_effect"],
            p_value=ci["p_value"],
            power_estimate=ci["power_025sd"],
            sample_size=ci["n"],
            dataset_fingerprint=fp,
            possible_failure_causes=[
                DiagnosticFailureCause.FALSE_ASSUMPTION,
                DiagnosticFailureCause.MODEL_MISSPECIFICATION,
                DiagnosticFailureCause.CHANCE_REJECTION,
            ],
            details=(
                f"DAG implied {ci['implied_ci']} (load_bearing={is_lb}): "
                f"p={ci['p_value']}, std_eff={ci['std_effect']}, power={ci['power_025sd']}."
            ),
        )
        if is_lb:
            necessary_test_bucket.append((
                a_graph_reality,
                a_graph_reality,
                ev_ci,
                float(ci["p_value"]),
                bool(ci["std_effect"] >= 0.15),
                "direct_load_bearing",
                ["A_GRAPH_MATCHES_REALITY"],
            ))
        else:
            necessary_test_bucket.append((
                a_non_load_bearing,
                a_non_load_bearing,
                ev_ci,
                float(ci["p_value"]),
                bool(ci["std_effect"] >= 0.15),
                "non_load_bearing_graph",
                ["A_GRAPH_NON_LOAD_BEARING_IMPLICATIONS"],
            ))

    # 5. Apply Benjamini-Hochberg FDR control across ALL necessary-implication tests!
    if necessary_test_bucket:
        raw_ps = [item[3] for item in necessary_test_bucket]
        q_vals = _benjamini_hochberg(raw_ps)
        for (pass_target, fail_target, ev_obj, raw_p, eff_gate, attr_kind, cand_causes), qv in zip(necessary_test_bucket, q_vals):
            ev_obj.fdr_adjusted_p = round(float(qv), 5)
            passed = not bool(qv < fdr_alpha and eff_gate)
            ev_obj.passed = passed
            if passed:
                pass_target.record_evidence(ev_obj, recompute=False)
            else:
                fail_target.record_evidence(ev_obj, recompute=False)
                if attr_kind == "joint_ambiguous":
                    joint_rejection_records.append({
                        "evidence_id": ev_obj.evidence_id,
                        "test_name": ev_obj.test_name,
                        "p_value": ev_obj.p_value,
                        "fdr_adjusted_p": ev_obj.fdr_adjusted_p,
                        "candidate_causes": list(cand_causes),
                        "details": ev_obj.details,
                    })
                elif attr_kind == "non_load_bearing_graph":
                    non_load_bearing_rejections.append({
                        "evidence_id": ev_obj.evidence_id,
                        "test_name": ev_obj.test_name,
                        "p_value": ev_obj.p_value,
                        "fdr_adjusted_p": ev_obj.fdr_adjusted_p,
                        "details": ev_obj.details,
                    })

    if a_non_load_bearing.evidence_history:
        assumptions.append(a_non_load_bearing)
    if a_joint_implication.evidence_history:
        assumptions.append(a_joint_implication)
    for a in assumptions:
        a.recompute_status()

    # Stamp ENGINE_COMPUTED provenance on every finalized Evidence object produced by this audit
    audit_ts = utc_now_iso()
    for a in assumptions:
        for ev in a.evidence_history:
            ev.recorded_at_utc = ev.recorded_at_utc or audit_ts
            ev.provenance = stamp_engine_provenance(
                procedure_name="m7.audit.auditor.run_epistemic_causal_audit",
                result_payload=ev.to_dict(),
                dataset_fingerprint=fp,
                model_or_graph_hash=cert.graph_hash,
                estimand_summary=cert.causal_estimand,
                config={"fdr_alpha": fdr_alpha, "alpha": alpha, "design_regime": design_regime},
                _token=_ENGINE_PROVENANCE_TOKEN,
            )

    # Strip private helper frames before serializing estimation dict
    est_clean = {k: v for k, v in est_dict.items() if not k.startswith("_")}

    # 6. Build finalized assumptions (including evidence-backed graphical entailment) + EstimationResult
    ev_graph_cert = Evidence(
        evidence_id=f"EV_CERT_{cert.certificate_id}",
        test_name="graph_dependent_symbolic_and_dsep_certificate",
        kind=EvidenceKind.LOGICAL_CONSISTENCY,
        passed=bool(cert.conditional_identification),
        dataset_fingerprint=fp,
        details=f"Certificate '{cert.certificate_id}' (graph_hash={cert.graph_hash}): conditional_identification={cert.conditional_identification}.",
        recorded_at_utc=audit_ts,
    )
    ev_graph_cert.provenance = stamp_engine_provenance(
        procedure_name="m7.identification.certificates.build_graph_dependent_certificate",
        result_payload=ev_graph_cert.to_dict(),
        dataset_fingerprint=fp,
        model_or_graph_hash=cert.graph_hash,
        estimand_summary=cert.causal_estimand,
        _token=_ENGINE_PROVENANCE_TOKEN,
    )
    a_graph_entailment = Assumption(
        assumption_id="A_GRAPHICAL_CRITERION_MET_CONDITIONAL_ON_DAG",
        statement=f"Supplied DAG '{graph_spec.name}' satisfies graphical and symbolic identification criteria.",
        categories=[AssumptionCategory.MATHEMATICAL],
        tier=KnowledgeTier.T1_DEFINITION_OR_IDENTITY,
        status=AssumptionStatus.FORMALLY_ESTABLISHED if cert.conditional_identification else AssumptionStatus.FORMALLY_CONTRADICTED,
        is_testable_with_current_data=False,
        is_sufficiently_verifiable_from_data=False,
        role=AssumptionRole.GRAPHICAL_ENTAILMENT,
    )
    a_graph_entailment.record_evidence(ev_graph_cert, recompute=True)
    all_assumptions = assumptions + [a_graph_entailment]

    if sesoi_raw is not None:
        delta_raw = abs(float(sesoi_raw))
        sesoi_source = "user_supplied_raw"
    elif sesoi_std is not None and est_clean.get("ok") and est_clean.get("std_x", 0.0) > 1e-9:
        delta_raw = abs(float(sesoi_std)) * float(est_clean["std_y"]) / float(est_clean["std_x"])
        sesoi_source = "data_dependent_std_warning"
    else:
        delta_raw = None
        sesoi_source = "unspecified"

    tost_res: Optional[Dict[str, Any]] = None
    stat_sig: Optional[bool] = None
    ar95_d = est_clean.get("ar_ci95") if est_clean.get("ok") else None
    ar90_d = est_clean.get("ar_ci90") if est_clean.get("ok") else None
    is_iv_design = design_regime in ("instrumental_variable", "local_projection_external_shock")
    verdict_ci95: Optional[Tuple[float, float]] = None
    verdict_ci95_source: Optional[str] = None
    verdict_p_value: Optional[float] = None

    if est_clean.get("ok"):
        beta_v = float(est_clean["beta"])
        se_v = float(est_clean["se"])
        ci95_v = est_clean["ci95"]
        p_v = float(est_clean["p_value"])
        df_r = est_clean.get("df_resid")
        est_clean["wald_ci95"] = list(ci95_v)
        est_clean["wald_p_value"] = p_v

        if is_iv_design and isinstance(ar95_d, dict) and ar95_d.get("ok"):
            # Repair A6: IV verdicts ALWAYS report the weak-IV-robust AR95 set and gate SUPPORT on AR95!
            verdict_ci95_source = "anderson_rubin_95"
            verdict_p_value = float(ar95_d.get("ar_p_zero", p_v))
            if ar95_d.get("bounded") and ar95_d.get("ar_ci") is not None:
                verdict_ci95 = (float(ar95_d["ar_ci"][0]), float(ar95_d["ar_ci"][1]))
                est_clean["verdict_ci95"] = list(verdict_ci95)
            else:
                verdict_ci95 = None
                est_clean["verdict_ci95"] = None
            est_clean["verdict_ci95_source"] = "anderson_rubin_95"
            stat_sig = bool(ar95_d.get("bounded") and ar95_d.get("excludes_zero"))
        else:
            verdict_ci95_source = "wald_robust_95"
            verdict_ci95 = (float(ci95_v[0]), float(ci95_v[1]))
            verdict_p_value = p_v
            est_clean["verdict_ci95"] = list(verdict_ci95)
            est_clean["verdict_ci95_source"] = "wald_robust_95"
            stat_sig = bool(p_v < alpha and (ci95_v[0] > 0.0 or ci95_v[1] < 0.0))

        if delta_raw is not None:
            tost_res = tost_equivalence_test(beta_v, se_v, delta_raw, alpha=alpha, df=df_r, ar_ci90=ar90_d)

    sens_bounds: Dict[str, Any] = {}
    if "cinelli_hazlett" in est_clean:
        sens_bounds["cinelli_hazlett"] = est_clean["cinelli_hazlett"]
    if "conley_hansen_rossi" in est_clean:
        sens_bounds["conley_hansen_rossi"] = est_clean["conley_hansen_rossi"]
    if is_iv_design and est_clean.get("wald_ci95") is not None:
        sens_bounds["wald_ci95_reference"] = est_clean["wald_ci95"]

    est_prelim = EstimationResult(
        ok=bool(est_clean.get("ok", False)),
        estimator=str(est_clean.get("estimator", "none")),
        estimand=cert.causal_estimand,
        n=int(est_clean.get("n", 0)),
        beta=est_clean.get("beta") if est_clean.get("ok") else None,
        se=est_clean.get("se") if est_clean.get("ok") else None,
        p_value=verdict_p_value,
        ci95=verdict_ci95,
        ci90=tuple(est_clean["ci90"]) if est_clean.get("ok") and est_clean.get("ci90") else None,
        ar_ci95=tuple(ar95_d["ar_ci"]) if isinstance(ar95_d, dict) and ar95_d.get("ar_ci") else None,
        ar_ci90=tuple(ar90_d["ar_ci"]) if isinstance(ar90_d, dict) and ar90_d.get("ar_ci") else None,
        ar_bounded=ar95_d.get("bounded") if isinstance(ar95_d, dict) else None,
        ar_excludes_zero=ar95_d.get("excludes_zero") if isinstance(ar95_d, dict) else None,
        first_stage_f_conv=est_clean.get("first_stage_f_conv"),
        first_stage_f_robust=est_clean.get("first_stage_f_robust"),
        weak_identification=bool(est_clean.get("weak_identification", False)),
        sesoi_raw=round(delta_raw, 4) if delta_raw is not None else None,
        sesoi_source=sesoi_source,
        tost_passed=tost_res["practically_negligible_supported"] if tost_res else None,
        statistically_significant=stat_sig,
        measurement_valid_for_estimator=measurement_valid_for_estimator,
        interference_detected=bool(interference_detected),
        timing_valid=bool(est_clean.get("timing_valid", cert.timing_summary.get("valid", True))),
        unsupported_design=bool(est_clean.get("unsupported_design", cert.unsupported_reason is not None)),
        unsupported_reason=est_clean.get("unsupported_reason") or cert.unsupported_reason,
        sensitivity_bounds=sens_bounds,
        specified_effect_size=float(specified_effect_size) if specified_effect_size is not None else None,
        treatment=treatment_col,
        outcome=outcome_col,
        estimand_kind=ts.estimand_kind,
        verdict_ci95_source=verdict_ci95_source,
        temporal_metadata=dict(est_clean.get("temporal_metadata") or t_meta_audit),
    )
    est_prov = stamp_engine_provenance(
        procedure_name="m7.audit.auditor.run_epistemic_causal_audit",
        result_payload=est_prelim.to_dict(),
        dataset_fingerprint=fp,
        model_or_graph_hash=cert.graph_hash,
        estimand_summary=cert.causal_estimand,
        config={
            "design_regime": design_regime,
            "treatment_col": treatment_col,
            "outcome_col": outcome_col,
            "alpha": alpha,
            "fdr_alpha": fdr_alpha,
            "sesoi_raw": sesoi_raw,
            "specified_effect_size": specified_effect_size,
        },
        assumptions_payload=[a.to_dict() for a in all_assumptions],
        _token=_ENGINE_PROVENANCE_TOKEN,
    )
    est_res = EstimationResult(
        ok=est_prelim.ok,
        estimator=est_prelim.estimator,
        estimand=est_prelim.estimand,
        n=est_prelim.n,
        beta=est_prelim.beta,
        se=est_prelim.se,
        p_value=est_prelim.p_value,
        ci95=est_prelim.ci95,
        ci90=est_prelim.ci90,
        ar_ci95=est_prelim.ar_ci95,
        ar_ci90=est_prelim.ar_ci90,
        ar_bounded=est_prelim.ar_bounded,
        ar_excludes_zero=est_prelim.ar_excludes_zero,
        first_stage_f_conv=est_prelim.first_stage_f_conv,
        first_stage_f_robust=est_prelim.first_stage_f_robust,
        weak_identification=est_prelim.weak_identification,
        sesoi_raw=est_prelim.sesoi_raw,
        sesoi_source=est_prelim.sesoi_source,
        tost_passed=est_prelim.tost_passed,
        statistically_significant=est_prelim.statistically_significant,
        measurement_valid_for_estimator=est_prelim.measurement_valid_for_estimator,
        interference_detected=est_prelim.interference_detected,
        timing_valid=est_prelim.timing_valid,
        unsupported_design=est_prelim.unsupported_design,
        unsupported_reason=est_prelim.unsupported_reason,
        sensitivity_bounds=est_prelim.sensitivity_bounds,
        specified_effect_size=est_prelim.specified_effect_size,
        treatment=est_prelim.treatment,
        outcome=est_prelim.outcome,
        estimand_kind=est_prelim.estimand_kind,
        verdict_ci95_source=est_prelim.verdict_ci95_source,
        temporal_metadata=est_prelim.temporal_metadata,
        provenance=est_prov,
    )

    # 7. Build Repaired AssumptionDependencyGraph (DRIVES the verdict!)
    dep_g = AssumptionDependencyGraph()
    dep_g.add_node(EpistemicNode("OBS_DATA", EpistemicNodeType.OBSERVATION, f"Dataset fingerprint {fp} (n={len(df)})"))
    dep_g.add_node(EpistemicNode("ID_STRATEGY", EpistemicNodeType.IDENTIFICATION_STRATEGY, f"{design_regime}:{cert.identification_method}"))
    dep_g.add_node(EpistemicNode("EST_MAIN", EpistemicNodeType.EMPIRICAL_ESTIMATE, f"beta={est_res.beta}, ci95={est_res.ci95}"))
    dep_g.add_node(EpistemicNode(claim_id, EpistemicNodeType.SCIENTIFIC_CONCLUSION, claim_text))

    non_id_diagnostic_ids = {"A_GRAPH_NON_LOAD_BEARING_IMPLICATIONS", "A_JOINT_OBSERVABLE_IMPLICATION"}
    id_premises = ["OBS_DATA"]
    for a in all_assumptions:
        dep_g.add_assumption(a)
        if a.assumption_id not in non_id_diagnostic_ids:
            id_premises.append(a.assumption_id)

    dep_g.add_derivation("R_ID", "ID_STRATEGY", id_premises, "Identification requires graphical criteria AND non-contradicted load-bearing assumptions.")
    dep_g.add_derivation("R_EST", "EST_MAIN", ["OBS_DATA", "ID_STRATEGY"], "Estimation conditional on identification.")
    dep_g.add_derivation("R_CONC", claim_id, ["EST_MAIN", "ID_STRATEGY"], "Causal conclusion derived from estimate + identification.")
    dep_support = dep_g.derive_conclusion_support_status(claim_id)
    dep_audit = dep_support["audit"]

    # 8. Derive requested verdict strictly from dependency graph + certificate + estimation + TOST
    claim_obj = ScientificClaim(
        claim_id=claim_id,
        claim_type=ClaimType.CAUSAL_EFFECT,
        statement=claim_text,
        claimed_tier=KnowledgeTier.T4_CAUSAL_IDENTIFIED,
        scope=eff_scope,
        semantically_disambiguated=True,
        estimand_summary=cert.causal_estimand,
    )
    warrant = Warrant(
        claim=claim_obj,
        assumptions=all_assumptions,
        evidence=[ev for a in all_assumptions for ev in a.evidence_history],
        identification=ident_res,
        estimation=est_res,
        dependency_audit=dep_audit,
    )

    # Determine sanctioned VerdictStatus (Repair B: relevance-aware attribution!)
    load_bearing_id_cats = {
        AssumptionCategory.IDENTIFICATION,
        AssumptionCategory.CAUSAL,
        AssumptionCategory.INTERVENTION,
        AssumptionCategory.INSTITUTIONAL,
    }
    contra_substantive = [
        a.assumption_id
        for a in assumptions
        if a.is_contradicted
        and a.assumption_id not in non_id_diagnostic_ids
        and bool(set(a.categories) & load_bearing_id_cats)
    ]
    if cert.unsupported_reason is not None or est_res.unsupported_design:
        req_status = VerdictStatus.UNSUPPORTED_DESIGN_OR_ESTIMAND
        expl = f"Estimand/design unsupported: {cert.unsupported_reason or est_res.unsupported_reason}."
    elif not cert.conditional_identification:
        req_status = VerdictStatus.CAUSAL_EFFECT_NOT_IDENTIFIED
        expl = f"Not identified under supplied graph ({cert.status.value}); violating paths={cert.violating_paths[:2]}."
    elif contra_substantive or not dep_audit["has_intact_derivation"]:
        req_status = VerdictStatus.IDENTIFICATION_ASSUMPTION_CONTRADICTED
        expl = f"Load-bearing identification assumption(s) contradicted (FDR-controlled): {contra_substantive or dep_audit['contradicted_assumptions']}."
    elif joint_rejection_records:
        req_status = VerdictStatus.OBSERVABLE_IMPLICATION_REJECTED_CAUSE_UNRESOLVED
        causes_flat = sorted({c for rec in joint_rejection_records for c in rec["candidate_causes"]})
        tests_flat = [rec["test_name"] for rec in joint_rejection_records]
        expl = (
            f"Joint observable implication test(s) {tests_flat} rejected (FDR-controlled), "
            f"but the test alone cannot distinguish between competing causes: {causes_flat}. "
            "Neither causal support nor identification-contradiction is claimed."
        )
    elif non_load_bearing_rejections:
        req_status = VerdictStatus.GRAPH_MISSPECIFIED_NON_LOAD_BEARING
        tests_flat = [rec["test_name"] for rec in non_load_bearing_rejections]
        expl = (
            f"Supplied DAG is misspecified on non-load-bearing control implication(s) {tests_flat}: "
            f"adding the omitted control edge does NOT break identification of tau({treatment_col}->{outcome_col}) "
            f"given W={prop_adj}. Conditional estimate beta={est_res.beta}, 95% CI ({verdict_ci95_source})={list(est_res.ci95) if est_res.ci95 else None}."
        )
    elif not est_res.measurement_valid_for_estimator:
        req_status = VerdictStatus.CAUSAL_EFFECT_NOT_IDENTIFIED
        expl = "Severe measurement attenuation invalidates naive OLS consistency for this observational design."
    elif not est_res.ok or est_res.beta is None:
        req_status = VerdictStatus.INSUFFICIENT_PRECISION_OR_WEAK_IDENTIFICATION
        expl = f"Conditionally identified graphically, but estimation could not complete ({est_clean.get('reason', 'unknown')})."
    elif est_res.weak_identification or (is_iv_design and not est_res.ar_bounded):
        # Weak IV or unbounded AR set NEVER becomes CONTRADICTED! Route to AR inference:
        if tost_res and tost_res["practically_negligible_supported"]:
            req_status = VerdictStatus.PRACTICALLY_NEGLIGIBLE_EFFECT_SUPPORTED_CONDITIONALLY
            expl = f"Weak first-stage F={est_res.first_stage_f_robust}, yet bounded AR 90% set lies within SESOI +/-{delta_raw:.3f}."
        elif est_res.ar_bounded and est_res.ar_excludes_zero and stat_sig:
            req_status = VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY
            expl = f"Weak first-stage F={est_res.first_stage_f_robust}, but exact bounded AR 95% set {list(est_res.ar_ci95 or ())} excludes zero."
        else:
            req_status = VerdictStatus.INSUFFICIENT_PRECISION_OR_WEAK_IDENTIFICATION
            expl = (
                f"Weak identifying variation or unbounded AR set (robust F={est_res.first_stage_f_robust}, conv F={est_res.first_stage_f_conv}); "
                f"AR 95% set={list(est_res.ar_ci95) if est_res.ar_ci95 else 'unbounded'}. "
                "Weakness is a precision limit, NOT evidence that the instrument is invalid."
            )
    elif est_res.ci95 is None:
        req_status = VerdictStatus.INSUFFICIENT_PRECISION_OR_WEAK_IDENTIFICATION
        expl = f"No bounded 95% confidence interval available (source={verdict_ci95_source})."
    elif tost_res and tost_res["practically_negligible_supported"]:
        req_status = VerdictStatus.PRACTICALLY_NEGLIGIBLE_EFFECT_SUPPORTED_CONDITIONALLY
        expl = (
            f"TOST passed (p={tost_res['p_tost']} < {alpha}): 90% CI {tost_res['ci90_wald']} lies strictly inside "
            f"[-{delta_raw:.3f}, +{delta_raw:.3f}] (source={sesoi_source})."
        )
    elif stat_sig and (delta_raw is None or abs(est_res.beta) >= delta_raw):
        req_status = VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY
        expl = (
            f"Nonzero causal effect supported CONDITIONALLY on unverified graph/identifying assumptions "
            f"for estimand {cert.causal_estimand}: "
            f"beta={est_res.beta:.4f}, 95% verdict CI ({verdict_ci95_source}) {list(est_res.ci95)}"
            + (f", Wald reference CI {est_clean.get('wald_ci95')}" if is_iv_design else "")
            + "."
        )
    elif specified_effect_size is not None and (
        float(specified_effect_size) < est_res.ci95[0] or float(specified_effect_size) > est_res.ci95[1]
    ):
        req_status = VerdictStatus.SPECIFIED_EFFECT_SIZE_CONTRADICTED_CONDITIONALLY
        expl = f"Specified effect {specified_effect_size} lies outside 95% CI {list(est_res.ci95)} (TOST did not establish zero)."
    else:
        req_status = VerdictStatus.INSUFFICIENT_PRECISION_OR_WEAK_IDENTIFICATION
        expl = f"Insufficient precision to establish nonzero effect or practical equivalence: beta={est_res.beta:.4f}, 95% CI ({verdict_ci95_source}) {list(est_res.ci95)}."

    verdict: ScientificVerdict = issue_scientific_verdict(
        req_status,
        warrant,
        explanation=expl,
        dependency_graph=dep_g,
        registry=registry,
    )

    return {
        "claim": claim_text,
        "certificate": cert.to_dict(),
        "estimation": est_clean,
        "tost": tost_res,
        "measurement_check": meas_info,
        "conditional_independence_checks": ci_checks,
        "joint_observable_implication_rejections": joint_rejection_records,
        "non_load_bearing_graph_misspecifications": non_load_bearing_rejections,
        "assumptions": [a.to_dict() for a in all_assumptions],
        "assumption_ledger": summarize_assumption_ledger(all_assumptions),
        "dependency_graph_audit": dep_audit,
        "verdict": verdict.to_dict(),
        "_objects": {
            "certificate": cert,
            "verdict": verdict,
            "warrant": warrant,
            "dependency_graph": dep_g,
        },
    }


def run_predictive_association_audit(
    df: pd.DataFrame,
    outcome_col: str,
    predictor_col: str,
    control_cols: Optional[Sequence[str]] = None,
    *,
    alpha: float = 0.05,
    scope: Optional[Scope] = None,
    claim_id: str = "CLAIM_PREDICTIVE_PRIMARY",
    statement: Optional[str] = None,
    registry: Optional[VerdictRegister] = None,
) -> Dict[str, Any]:
    """Sanctioned ENGINE_COMPUTED predictive association audit (explicitly non-causal, T5)."""
    controls = list(control_cols or [])
    fp = _df_fingerprint(df, [outcome_col, predictor_col] + controls)
    est_dict = estimate_backdoor_ols(df, outcome_col, predictor_col, controls, timing_spec=TimingSpec(), alpha=alpha)
    eff_scope = scope or Scope(
        population_or_economy="unspecified_sample",
        time_period=f"n={len(df)}_observations",
        institutional_regime="predictive_association_only",
        data_provenance="unspecified",
    )
    ok = bool(est_dict.get("ok", False))
    ci95 = tuple(est_dict["ci95"]) if ok and est_dict.get("ci95") else None
    ci90 = tuple(est_dict["ci90"]) if ok and est_dict.get("ci90") else None
    p_v = float(est_dict["p_value"]) if ok and est_dict.get("p_value") is not None else None
    sig = bool(ok and ci95 is not None and (ci95[0] > 0.0 or ci95[1] < 0.0) and (p_v is None or p_v < alpha))
    estimand = f"predictive_slope({predictor_col} -> {outcome_col} | controls={controls})"
    est_prelim = EstimationResult(
        ok=ok,
        estimator=str(est_dict.get("estimator", "ols_HC3")),
        estimand=estimand,
        n=int(est_dict.get("n", 0)),
        beta=float(est_dict["beta"]) if ok else None,
        se=float(est_dict["se"]) if ok else None,
        p_value=p_v,
        ci95=ci95,
        ci90=ci90,
        statistically_significant=sig,
        measurement_valid_for_estimator=True,
        treatment=predictor_col,
        outcome=outcome_col,
    )
    est_prov = stamp_engine_provenance(
        procedure_name="m7.audit.auditor.run_predictive_association_audit",
        result_payload=est_prelim.to_dict(),
        dataset_fingerprint=fp,
        estimand_summary=estimand,
        config={"outcome_col": outcome_col, "predictor_col": predictor_col, "controls": controls, "alpha": alpha},
        _token=_ENGINE_PROVENANCE_TOKEN,
    )
    est_res = EstimationResult(
        ok=est_prelim.ok,
        estimator=est_prelim.estimator,
        estimand=est_prelim.estimand,
        n=est_prelim.n,
        beta=est_prelim.beta,
        se=est_prelim.se,
        p_value=est_prelim.p_value,
        ci95=est_prelim.ci95,
        ci90=est_prelim.ci90,
        statistically_significant=est_prelim.statistically_significant,
        measurement_valid_for_estimator=True,
        treatment=predictor_col,
        outcome=outcome_col,
        provenance=est_prov,
    )
    claim_obj = ScientificClaim(
        claim_id=claim_id,
        claim_type=ClaimType.PREDICTIVE_ASSOCIATION,
        statement=statement or f"Predictive association between {predictor_col} and {outcome_col} (non-causal).",
        claimed_tier=KnowledgeTier.T5_EMPIRICAL_REGULARITY,
        scope=eff_scope,
        estimand_summary=estimand,
    )
    req_status = (
        VerdictStatus.PREDICTIVE_ASSOCIATION_SUPPORTED
        if sig
        else VerdictStatus.INSUFFICIENT_PRECISION_OR_WEAK_IDENTIFICATION
    )
    warrant = Warrant(claim=claim_obj, estimation=est_res)
    verdict = issue_scientific_verdict(req_status, warrant, registry=registry)
    return {
        "estimation": {k: v for k, v in est_dict.items() if not k.startswith("_")},
        "verdict": verdict.to_dict(),
        "_objects": {"verdict": verdict, "warrant": warrant, "estimation": est_res},
    }
