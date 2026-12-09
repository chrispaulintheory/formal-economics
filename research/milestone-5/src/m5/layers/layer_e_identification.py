"""Layer E: Causal Identification & Empirical Estimation (Milestone 5 §5, §7, §8, §10, §12).

Integrates:
  1. Formal graphical + Z3 SMT identification certificate (DoWhy + NetworkX + Z3)
  2. Instrumental Variables 2SLS with Kleibergen-Paap / first-stage F & Anderson-Rubin weak-IV test
     via `linearmodels.iv.IV2SLS`
  3. Controlled intervention `do(X)` & Multi-Environment Invariant Causal Prediction (ICP)
     testing both interventional causal effect AND Chow-Wald observational-vs-interventional invariance
  4. Observational falsification battery:
     - Reverse-causality / lead-Granger test (does future X_{t+1}, X_{t+2} predict Y_t?)
     - 4-quarter timing-placebo test (catches non-timing-specific episode proxies like M4 US FTPL!)
     - Split-sample structural stability test
     - Cinelli & Hazlett (2020) omitted-variable sensitivity robustness value RV_{q=1}

CRITICAL EPISTEMIC INVARIANT:
  If the identification assumptions or identifying variation are absent or falsified, Layer E
  MUST NOT promote predictive evidence into causal evidence.
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
import statsmodels.api as sm
from linearmodels.iv import IV2SLS
from scipy.stats import f as f_dist, t as student_t

from ..formal.identification_verifier import certify_identification
from ..mechanisms.spec import CausalGraphSpec
from ..ontology import IdentificationCertificate, IdentificationVerdict, StructuredVerdict


def cinelli_hazlett_rv(t_stat: float, df: int) -> Dict[str, float]:
    """Cinelli & Hazlett (2020, JRSS-B) omitted-variable bias sensitivity metrics.

    Computes:
      - partial_r2: R^2_{Y ~ X | W} = t^2 / (t^2 + df)
      - robustness_value_rv1: minimum strength (both R^2_{Y~U|X,W} and R^2_{X~U|W}) an unobserved
        confounder U would need to explain to reduce the point estimate to zero (q = 1).
    """
    t2 = float(t_stat) ** 2
    df_safe = max(1, int(df))
    r2_yx = t2 / (t2 + df_safe)
    f2 = r2_yx / max(1.0 - r2_yx, 1e-12)
    rv1 = 0.5 * (math.sqrt(f2 ** 2 + 4.0 * f2) - f2)
    return {
        "partial_r2": round(r2_yx, 4),
        "robustness_value_rv1": round(rv1, 4),
    }


def _lead_placebo_test(
    y: np.ndarray, x: np.ndarray, lag_x: int = 1, controls: Optional[np.ndarray] = None
) -> Dict[str, Any]:
    """Test whether FUTURE realizations of treatment (X_{t+1}, X_{t+2}) predict current Y_t
    conditional on Y_{t-1}, Y_{t-2}, X_{t-lag_x}, and controls.

    Under true unidirectional X -> Y without unobserved persistent confounding or reverse causality
    Y -> X, future innovations in X should NOT predict current Y_t!
    Note: We orthogonalize future X against X_{t-lag_x} and Y_{t-1} by including both in the regression.
    """
    n = len(y)
    ys = pd.Series(y)
    xs = pd.Series(x)
    cols = [
        np.ones(n),
        ys.shift(1).values,
        ys.shift(2).values,
        xs.shift(lag_x).values,
        xs.shift(lag_x + 1).values,
    ]
    if controls is not None and controls.size > 0:
        cols.append(controls)
    # Add future leads X_{t+1} (or X_t when lag_x >= 1) and X_{t+2}
    lead_1 = xs.shift(-1).values if lag_x == 0 else xs.values
    lead_2 = xs.shift(-2).values if lag_x == 0 else xs.shift(-1).values
    k_pre = sum(c.shape[1] if c.ndim == 2 else 1 for c in cols)
    cols.extend([lead_1, lead_2])
    X = np.column_stack(cols)
    ok = np.isfinite(y) & np.all(np.isfinite(X), axis=1)
    if np.sum(ok) < X.shape[1] + 10:
        return {"p_value": 1.0, "f_stat": 0.0, "flagged": False, "n": int(np.sum(ok))}
    fit = sm.OLS(y[ok], X[ok]).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
    R = np.zeros((2, X.shape[1]))
    R[0, k_pre] = 1.0
    R[1, k_pre + 1] = 1.0
    wald = fit.wald_test(R, scalar=True)
    pval = float(wald.pvalue)
    stat = float(wald.statistic)
    return {
        "wald_stat": round(stat, 4),
        "p_value": round(pval, 5),
        "lead_coefs": [round(float(fit.params[k_pre]), 4), round(float(fit.params[k_pre + 1]), 4)],
        "flagged_reverse_or_confounding": bool(pval < 0.05),
        "n": int(np.sum(ok)),
    }


def _timing_placebo_test(
    y: np.ndarray, x: np.ndarray, lag_x: int = 1, shift_extra: int = 4, controls: Optional[np.ndarray] = None
) -> Dict[str, Any]:
    """Compare regression t-stat of X at hypothesized lag vs X shifted 4 quarters late (placebo).
    If the 4Q-shifted placebo retains >= 75% of the baseline |t| AND is itself significant (p < 0.05),
    the signal is likely a slow episode proxy rather than a timing-specific mechanism (M4 FTPL finding).
    """
    n = len(y)
    ys = pd.Series(y)
    xs = pd.Series(x)

    def _fit_at_lag(lg: int) -> Tuple[float, float, float]:
        cols = [np.ones(n), ys.shift(1).values, ys.shift(2).values, xs.shift(lg).values]
        if controls is not None and controls.size > 0:
            cols.append(controls)
        X = np.column_stack(cols)
        ok = np.isfinite(y) & np.all(np.isfinite(X), axis=1)
        if np.sum(ok) < X.shape[1] + 8:
            return 0.0, 0.0, 1.0
        fit = sm.OLS(y[ok], X[ok]).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
        return float(fit.params[3]), float(fit.tvalues[3]), float(fit.pvalues[3])

    b_main, t_main, p_main = _fit_at_lag(lag_x)
    b_plac, t_plac, p_plac = _fit_at_lag(lag_x + shift_extra)
    ratio = abs(t_plac) / max(abs(t_main), 1e-6)
    placebo_survives = (p_plac < 0.05) and (ratio >= 0.75) and (b_main * b_plac > 0)
    return {
        "main_beta": round(b_main, 4),
        "main_t": round(t_main, 4),
        "main_p": round(p_main, 5),
        "placebo_lag": int(lag_x + shift_extra),
        "placebo_beta": round(b_plac, 4),
        "placebo_t": round(t_plac, 4),
        "placebo_p": round(p_plac, 5),
        "t_ratio_placebo_to_main": round(ratio, 3),
        "placebo_survives_warning": bool(placebo_survives),
    }


def _split_sample_invariance_test(
    y: np.ndarray, x: np.ndarray, lag_x: int = 1, controls: Optional[np.ndarray] = None
) -> Dict[str, Any]:
    """Chow-Wald test of slope invariance across first half vs second half of observational sample."""
    n = len(y)
    ys = pd.Series(y)
    xs = pd.Series(x)
    x_l = xs.shift(lag_x).values
    split = np.zeros(n)
    split[n // 2 :] = 1.0
    cols = [np.ones(n), ys.shift(1).values, ys.shift(2).values, split, x_l, x_l * split]
    if controls is not None and controls.size > 0:
        cols.append(controls)
    X = np.column_stack(cols)
    ok = np.isfinite(y) & np.all(np.isfinite(X), axis=1)
    if np.sum(ok) < X.shape[1] + 10:
        return {"p_invariance": 1.0, "beta_half1": 0.0, "beta_half2": 0.0, "stable": True}
    fit = sm.OLS(y[ok], X[ok]).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
    b1 = float(fit.params[4])
    delta = float(fit.params[5])
    p_inv = float(fit.pvalues[5])
    return {
        "beta_half1": round(b1, 4),
        "beta_half2": round(b1 + delta, 4),
        "delta": round(delta, 4),
        "p_invariance": round(p_inv, 5),
        "stable": bool(p_inv >= 0.05),
    }


def _estimate_iv_2sls(
    df: pd.DataFrame,
    outcome_col: str,
    treatment_col: str,
    instrument_cols: List[str],
    lag_x: int = 1,
    control_cols: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Run established `linearmodels.iv.IV2SLS` with Bartlett kernel HAC SEs, first-stage F,
    Anderson-Rubin weak-IV-robust reduced-form test, and Wu-Hausman endogeneity test."""
    work = pd.DataFrame(index=df.index)
    work["y"] = pd.to_numeric(df[outcome_col], errors="coerce")
    work["y_l1"] = work["y"].shift(1)
    work["y_l2"] = work["y"].shift(2)
    work["x"] = pd.to_numeric(df[treatment_col], errors="coerce").shift(lag_x)
    exog_names = ["const", "y_l1", "y_l2"]
    work["const"] = 1.0
    for cc in (control_cols or []):
        if cc in df.columns and cc not in (outcome_col, treatment_col) and cc not in instrument_cols:
            cname = f"ctrl_{cc}"
            work[cname] = pd.to_numeric(df[cc], errors="coerce").shift(1)
            exog_names.append(cname)
    z_names = []
    for zc in instrument_cols:
        zn = f"z_{zc}"
        work[zn] = pd.to_numeric(df[zc], errors="coerce").shift(lag_x)
        z_names.append(zn)
    work = work.dropna()
    n = len(work)
    if n < len(exog_names) + len(z_names) + 12:
        return {"ok": False, "reason": "insufficient_iv_observations", "n": n}

    # Check instrument variance
    if any(work[zn].std() < 1e-8 for zn in z_names) or work["x"].std() < 1e-8:
        return {"ok": False, "reason": "degenerate_instrument_or_treatment", "n": n}

    mod = IV2SLS(
        dependent=work["y"],
        exog=work[exog_names],
        endog=work[["x"]],
        instruments=work[z_names],
    )
    res = mod.fit(cov_type="kernel", kernel="bartlett", bandwidth=4)

    beta_iv = float(res.params["x"])
    se_iv = float(res.std_errors["x"])
    p_iv = float(res.pvalues["x"])
    ci = res.conf_int()
    ci_lo, ci_hi = float(ci.loc["x", "lower"]), float(ci.loc["x", "upper"])

    # First-stage F-statistic (robust partial F of instruments on x)
    fs = res.first_stage.diagnostics
    f_stat = float(fs.loc["x", "f.stat"])
    f_pval = float(fs.loc["x", "f.pval"])
    partial_r2 = float(fs.loc["x", "partial.rsquared"])

    # Anderson-Rubin weak-IV-robust test: reduced-form Wald test of Z in Y ~ exog + Z
    rf = sm.OLS(work["y"], work[exog_names + z_names]).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
    R_ar = np.zeros((len(z_names), len(exog_names) + len(z_names)))
    for j in range(len(z_names)):
        R_ar[j, len(exog_names) + j] = 1.0
    ar_wald = rf.wald_test(R_ar, scalar=True)
    ar_p = float(ar_wald.pvalue)

    # Wu-Hausman endogeneity test (compares IV vs OLS)
    try:
        wh = res.wu_hausman()
        wh_p = float(wh.pval)
    except Exception:
        wh_p = None

    # Lead placebo on instrument Z (future Z_{t+2} should NOT predict Y_t!)
    z0_raw = pd.to_numeric(df[instrument_cols[0]], errors="coerce").values
    lead_z = _lead_placebo_test(
        pd.to_numeric(df[outcome_col], errors="coerce").values,
        z0_raw,
        lag_x=lag_x,
    )

    # Standardized effect size for practical significance
    std_x = float(work["x"].std())
    std_y = float(work["y"].std())
    std_beta = abs(beta_iv) * std_x / max(std_y, 1e-9)

    return {
        "ok": True,
        "n": int(n),
        "beta_iv": round(beta_iv, 4),
        "se_iv": round(se_iv, 4),
        "p_value": round(p_iv, 5),
        "ci95": [round(ci_lo, 4), round(ci_hi, 4)],
        "std_effect_size": round(std_beta, 4),
        "first_stage_f": round(f_stat, 3),
        "first_stage_p": round(f_pval, 5),
        "first_stage_partial_r2": round(partial_r2, 4),
        "strong_iv": bool(f_stat >= 10.0),
        "anderson_rubin_p": round(ar_p, 5),
        "wu_hausman_p": round(wh_p, 5) if wh_p is not None else None,
        "instrument_lead_placebo": lead_z,
    }


def _estimate_intervention_and_icp(
    df: pd.DataFrame,
    outcome_col: str,
    treatment_col: str,
    env_col: str = "env",
    lag_x: int = 1,
    control_cols: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Estimate causal effect under controlled intervention (env == 1) and test Invariant
    Causal Prediction (ICP) between observational (env == 0) and interventional (env == 1) regimes.
    """
    work = pd.DataFrame(index=df.index)
    work["y"] = pd.to_numeric(df[outcome_col], errors="coerce")
    work["y_l1"] = work["y"].shift(1)
    work["y_l2"] = work["y"].shift(2)
    work["x"] = pd.to_numeric(df[treatment_col], errors="coerce").shift(lag_x)
    # Environment indicator aligned with treatment lag! (If do(X_{t-lag}) occurred in env==1, outcome is Y_t)
    work["env"] = pd.to_numeric(df[env_col], errors="coerce").shift(lag_x)
    # Require contiguous environment (do not bleed across the transition quarter!)
    work["env_y"] = pd.to_numeric(df[env_col], errors="coerce")
    work = work[work["env"] == work["env_y"]].copy()
    ctrl_names = []
    for cc in (control_cols or []):
        if cc in df.columns and cc not in (outcome_col, treatment_col, env_col):
            cn = f"ctrl_{cc}"
            work[cn] = pd.to_numeric(df[cc], errors="coerce").shift(1)
            ctrl_names.append(cn)
    work = work.dropna()

    obs = work[work["env"] == 0]
    itv = work[work["env"] == 1]
    if len(obs) < 15 or len(itv) < 15:
        return {"ok": False, "reason": "insufficient_env_observations", "n_obs": len(obs), "n_int": len(itv)}

    x_cols = ["const", "y_l1", "y_l2", "x"] + ctrl_names
    work["const"] = 1.0
    obs = work[work["env"] == 0]
    itv = work[work["env"] == 1]

    fit_obs = sm.OLS(obs["y"], obs[x_cols]).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
    fit_int = sm.OLS(itv["y"], itv[x_cols]).fit(cov_type="HAC", cov_kwds={"maxlags": 4})

    b_obs, se_obs, p_obs = float(fit_obs.params["x"]), float(fit_obs.bse["x"]), float(fit_obs.pvalues["x"])
    b_int, se_int, p_int = float(fit_int.params["x"]), float(fit_int.bse["x"]), float(fit_int.pvalues["x"])
    ci_int = fit_int.conf_int().loc["x"]

    # Pooled Chow / ICP slope invariance test: H0: beta_obs == beta_int
    # Using independent-environment Wald statistic: (b_int - b_obs) / sqrt(se_int^2 + se_obs^2)
    se_diff = math.sqrt(max(1e-12, se_obs ** 2 + se_int ** 2))
    z_inv = (b_int - b_obs) / se_diff
    p_inv = float(2.0 * student_t.sf(abs(z_inv), df=max(1, len(obs) + len(itv) - 2 * len(x_cols))))

    # Check non-degenerate shift in X across environments (variance ratio or mean shift)
    var_obs = float(obs["x"].var())
    var_int = float(itv["x"].var())
    std_x_int = float(itv["x"].std())
    std_y_int = float(itv["y"].std())
    std_eff_int = abs(b_int) * std_x_int / max(std_y_int, 1e-9)

    return {
        "ok": True,
        "n_obs": int(len(obs)),
        "n_int": int(len(itv)),
        "beta_obs": round(b_obs, 4),
        "se_obs": round(se_obs, 4),
        "p_obs": round(p_obs, 5),
        "beta_int": round(b_int, 4),
        "se_int": round(se_int, 4),
        "p_int": round(p_int, 5),
        "ci95_int": [round(float(ci_int[0]), 4), round(float(ci_int[1]), 4)],
        "std_effect_int": round(std_eff_int, 4),
        "invariance_z": round(z_inv, 4),
        "invariance_p": round(p_inv, 5),
        "mechanism_invariant_across_regimes": bool(p_inv >= 0.05),
        "x_var_obs": round(var_obs, 4),
        "x_var_int": round(var_int, 4),
    }


def evaluate_causal_identification(
    df: pd.DataFrame,
    treatment_col: str,
    outcome_col: str = "pi_cpi",
    graph_spec: Optional[CausalGraphSpec] = None,
    design_regime: str = "observational_only",
    instrument_cols: Optional[List[str]] = None,
    env_col: Optional[str] = None,
    lag_x: int = 1,
    control_cols: Optional[List[str]] = None,
    alpha: float = 0.05,
    min_std_effect: float = 0.10,
) -> Tuple[StructuredVerdict, IdentificationCertificate]:
    """Layer E: Evaluate causal identification for treatment_col -> outcome_col.

    Returns (StructuredVerdict, IdentificationCertificate).
    NEVER upgrades observational predictive correlation into causal identification when
    unblocked confounding/feedback exists without valid identifying variation!
    """
    claim = f"Intervening on {treatment_col} causally changes {outcome_col} (lag={lag_x}, design={design_regime})."

    # Build a conservative default graph (explicitly including unobserved confounder U_confounder)
    # whenever the caller does not provide a domain-specific CausalGraphSpec!
    if graph_spec is None:
        obs_nodes = [f"{outcome_col}_l", treatment_col, outcome_col] + list(instrument_cols or [])
        edges = [(f"{outcome_col}_l", outcome_col), (treatment_col, outcome_col), ("U_confounder", treatment_col), ("U_confounder", outcome_col)]
        for zc in (instrument_cols or []):
            edges.append((zc, treatment_col))
        graph_spec = CausalGraphSpec(
            name=f"DefaultConfounded_{treatment_col}_to_{outcome_col}",
            treatment=treatment_col,
            outcome=outcome_col,
            observed_nodes=obs_nodes,
            unobserved_nodes=["U_confounder"],
            directed_edges=edges,
            instruments=list(instrument_cols or []),
        )

    cert = certify_identification(
        certificate_id=f"CERT_{graph_spec.name}_{design_regime}",
        causal_claim=claim,
        graph_spec=graph_spec,
        design_regime=design_regime,
        available_instruments=instrument_cols,
    )

    # --- REGIME 1: Controlled intervention do(X) ---
    if design_regime == "controlled_intervention" and env_col and env_col in df.columns:
        est = _estimate_intervention_and_icp(df, outcome_col, treatment_col, env_col=env_col, lag_x=lag_x, control_cols=control_cols)
        if not est.get("ok"):
            return StructuredVerdict(
                layer="E_CausalIdentification",
                verdict=IdentificationVerdict.INSUFFICIENT_EVIDENCE,
                claim=claim,
                evidence={"estimation": est, "certificate_id": cert.certificate_id},
                assumptions_required=cert.untestable_assumptions,
                uncertainty={"reason": est.get("reason")},
                alternatives_considered=cert.competing_admissible_structures,
                limits_of_conclusion=["Insufficient observations in observational or interventional regime."],
                what_would_resolve=["Collect >= 15 quarters in both observational and interventional environments."],
            ), cert

        sig_int = (est["p_int"] < alpha) and (est["std_effect_int"] >= min_std_effect)
        # Check if intervention solidly refutes a causal effect (null under do(X) with decent precision)
        ci_half = 0.5 * (est["ci95_int"][1] - est["ci95_int"][0])
        std_y = float(pd.to_numeric(df[outcome_col], errors="coerce").std())
        std_x = float(pd.to_numeric(df[treatment_col], errors="coerce").std())
        ci_half_std = ci_half * std_x / max(std_y, 1e-9)

        if sig_int:
            verdict = IdentificationVerdict.CAUSAL_EFFECT_IDENTIFIED_UNDER_ASSUMPTIONS
            limits = [
                f"Identified strictly under intervention assumption do({treatment_col}) severing incoming confounders.",
                ("Observational and interventional slopes are statistically invariant (consistent with unconfounded obs regime)."
                 if est["mechanism_invariant_across_regimes"] else
                 f"IMPORTANT: Observational slope ({est['beta_obs']}) differed significantly from interventional slope ({est['beta_int']}, ICP p={est['invariance_p']}), proving observational confounding/feedback was present and resolved by intervention!"),
            ]
        elif (est["p_int"] >= 0.10) and (
            (not est["mechanism_invariant_across_regimes"] and est["p_obs"] < 0.05)
            or (ci_half_std < 0.35 and est["std_effect_int"] < min_std_effect)
        ):
            verdict = IdentificationVerdict.CAUSAL_EFFECT_REFUTED_UNDER_ASSUMPTIONS
            limits = [
                f"Under intervention do({treatment_col}), estimated causal effect is indistinguishable from zero (beta_int={est['beta_int']}, p={est['p_int']}).",
                f"Observational association (beta_obs={est['beta_obs']}, p={est['p_obs']}) was spurious (confounding or reverse causality).",
            ]
        else:
            verdict = IdentificationVerdict.INSUFFICIENT_EVIDENCE
            limits = ["Interventional confidence interval is too wide to establish or rule out an economically meaningful effect."]

        return StructuredVerdict(
            layer="E_CausalIdentification",
            verdict=verdict,
            claim=claim,
            evidence={"estimation": est, "formal_z3": cert.z3_formal_result, "dowhy": cert.dowhy_estimand_summary},
            assumptions_required=cert.untestable_assumptions + cert.testable_implications,
            uncertainty={"beta_int": est["beta_int"], "ci95_int": est["ci95_int"], "p_int": est["p_int"], "invariance_p": est["invariance_p"]},
            alternatives_considered=cert.competing_admissible_structures,
            limits_of_conclusion=limits,
            what_would_resolve=["Replicate intervention across an independent policy/institutional setting to test external validity."],
        ), cert

    # --- REGIME 2: Instrumental Variable / External Shock LP-IV ---
    if design_regime in ("instrumental_variable", "local_projection_external_shock") and instrument_cols:
        iv_est = _estimate_iv_2sls(df, outcome_col, treatment_col, instrument_cols, lag_x=lag_x, control_cols=control_cols)
        if not iv_est.get("ok"):
            return StructuredVerdict(
                layer="E_CausalIdentification",
                verdict=IdentificationVerdict.INSUFFICIENT_EVIDENCE,
                claim=claim,
                evidence={"iv_estimation": iv_est, "formal_z3": cert.z3_formal_result},
                assumptions_required=cert.untestable_assumptions,
                uncertainty={"reason": iv_est.get("reason")},
                alternatives_considered=cert.competing_admissible_structures,
                limits_of_conclusion=["IV estimation could not be completed due to missing/degenerate data."],
                what_would_resolve=["Supply a non-degenerate instrument with >= 25 complete observations."],
            ), cert

        if not iv_est["strong_iv"]:
            return StructuredVerdict(
                layer="E_CausalIdentification",
                verdict=IdentificationVerdict.INSUFFICIENT_EVIDENCE,
                claim=claim,
                evidence={"iv_estimation": iv_est, "formal_z3": cert.z3_formal_result},
                assumptions_required=cert.untestable_assumptions,
                uncertainty={"first_stage_f": iv_est["first_stage_f"], "ci95": iv_est["ci95"]},
                alternatives_considered=cert.competing_admissible_structures,
                limits_of_conclusion=[
                    f"Weak instrument: first-stage F = {iv_est['first_stage_f']} < 10 (Stock-Yogo bar); 2SLS point estimate is unreliable.",
                ],
                what_would_resolve=["Obtain a stronger instrument (F >= 10) or larger sample size."],
            ), cert

        if iv_est["instrument_lead_placebo"]["flagged_reverse_or_confounding"] and iv_est["instrument_lead_placebo"]["p_value"] < 0.01:
            return StructuredVerdict(
                layer="E_CausalIdentification",
                verdict=IdentificationVerdict.CAUSAL_EFFECT_NOT_IDENTIFIED,
                claim=claim,
                evidence={"iv_estimation": iv_est, "formal_z3": cert.z3_formal_result},
                assumptions_required=cert.untestable_assumptions,
                uncertainty={"lead_placebo_p": iv_est["instrument_lead_placebo"]["p_value"]},
                alternatives_considered=cert.competing_admissible_structures,
                limits_of_conclusion=[
                    f"Instrument falsification FAILED: future instrument leads predict current {outcome_col} (p={iv_est['instrument_lead_placebo']['p_value']}), violating strict exogeneity.",
                ],
                what_would_resolve=["Replace endogenous instrument with a genuinely pre-determined external shock."],
            ), cert

        sig_iv = (iv_est["p_value"] < alpha) and (iv_est["anderson_rubin_p"] < alpha) and (iv_est["std_effect_size"] >= min_std_effect)
        if sig_iv:
            verdict = IdentificationVerdict.CAUSAL_EFFECT_IDENTIFIED_UNDER_ASSUMPTIONS
            limits = [
                f"Identified ONLY conditional on untestable exclusion restriction for {instrument_cols}.",
                "Formal Z3/DoWhy verification proves logical uniqueness IF exclusion & relevance hold, NOT that exclusion is empirically true.",
            ]
        elif iv_est["p_value"] >= 0.10 and iv_est["anderson_rubin_p"] >= 0.10:
            verdict = IdentificationVerdict.CAUSAL_EFFECT_REFUTED_UNDER_ASSUMPTIONS
            limits = [
                f"Strong instrument (F={iv_est['first_stage_f']}) finds NO statistically significant causal effect of {treatment_col} on {outcome_col} (beta_iv={iv_est['beta_iv']}, AR p={iv_est['anderson_rubin_p']}).",
            ]
        else:
            verdict = IdentificationVerdict.INSUFFICIENT_EVIDENCE
            limits = ["Borderline IV significance or small standardized effect size."]

        return StructuredVerdict(
            layer="E_CausalIdentification",
            verdict=verdict,
            claim=claim,
            evidence={"iv_estimation": iv_est, "formal_z3": cert.z3_formal_result, "dowhy": cert.dowhy_estimand_summary},
            assumptions_required=cert.untestable_assumptions + [f"First-stage relevance (verified: F={iv_est['first_stage_f']} >= 10)"],
            uncertainty={"beta_iv": iv_est["beta_iv"], "ci95": iv_est["ci95"], "p_value": iv_est["p_value"], "anderson_rubin_p": iv_est["anderson_rubin_p"]},
            alternatives_considered=cert.competing_admissible_structures,
            limits_of_conclusion=limits,
            what_would_resolve=["Test overidentification with a second independent instrument and negative-control outcomes."],
        ), cert

    # --- REGIME 3: Observational Only ---
    y = pd.to_numeric(df[outcome_col], errors="coerce").values.astype(float)
    x = pd.to_numeric(df[treatment_col], errors="coerce").values.astype(float)
    ctrl_arr = None
    if control_cols:
        c_list = [pd.to_numeric(df[c], errors="coerce").shift(1).values for c in control_cols if c in df.columns and c != treatment_col]
        if c_list:
            ctrl_arr = np.column_stack(c_list)

    # Reduced-form observational regression with HAC SEs
    ys, xs = pd.Series(y), pd.Series(x)
    cols = [np.ones(len(y)), ys.shift(1).values, ys.shift(2).values, xs.shift(lag_x).values]
    if ctrl_arr is not None:
        cols.append(ctrl_arr)
    X_obs = np.column_stack(cols)
    ok = np.isfinite(y) & np.all(np.isfinite(X_obs), axis=1)
    if np.sum(ok) < X_obs.shape[1] + 10:
        return StructuredVerdict(
            layer="E_CausalIdentification",
            verdict=IdentificationVerdict.INSUFFICIENT_EVIDENCE,
            claim=claim,
            evidence={"n_valid": int(np.sum(ok)), "certificate_id": cert.certificate_id},
            assumptions_required=cert.untestable_assumptions,
            uncertainty={"n_valid": int(np.sum(ok))},
            alternatives_considered=cert.competing_admissible_structures,
            limits_of_conclusion=["Too few valid observations."],
            what_would_resolve=cert.what_would_identify,
        ), cert

    fit_obs = sm.OLS(y[ok], X_obs[ok]).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
    beta_obs = float(fit_obs.params[3])
    se_obs = float(fit_obs.bse[3])
    t_obs = float(fit_obs.tvalues[3])
    p_obs = float(fit_obs.pvalues[3])
    ci_obs = [round(float(fit_obs.conf_int()[3, 0]), 4), round(float(fit_obs.conf_int()[3, 1]), 4)]
    std_eff_obs = abs(beta_obs) * float(np.std(X_obs[ok, 3])) / max(float(np.std(y[ok])), 1e-9)

    sens = cinelli_hazlett_rv(t_obs, int(fit_obs.df_resid))
    lead_test = _lead_placebo_test(y, x, lag_x=lag_x, controls=ctrl_arr)
    timing_placebo = _timing_placebo_test(y, x, lag_x=lag_x, shift_extra=4, controls=ctrl_arr)
    split_inv = _split_sample_invariance_test(y, x, lag_x=lag_x, controls=ctrl_arr)

    obs_evidence = {
        "n_valid": int(np.sum(ok)),
        "beta_obs_hac": round(beta_obs, 4),
        "se_obs_hac": round(se_obs, 4),
        "t_obs_hac": round(t_obs, 4),
        "p_obs_hac": round(p_obs, 5),
        "ci95_obs": ci_obs,
        "std_effect_obs": round(std_eff_obs, 4),
        "cinelli_hazlett_sensitivity": sens,
        "lead_placebo": lead_test,
        "timing_placebo_4q": timing_placebo,
        "split_sample_invariance": split_inv,
        "formal_identified_under_graph": cert.identified_under_stated_assumptions,
        "formal_z3": cert.z3_formal_result,
        "open_backdoor_paths": cert.open_backdoor_paths,
        "dowhy": cert.dowhy_estimand_summary,
    }

    # STRICT EPISTEMIC GATE:
    # 1. If formal causal graph is NOT observationally identified (open unobserved confounder or feedback),
    #    NEVER promote observational association to causal identification!
    if not cert.identified_under_stated_assumptions:
        return StructuredVerdict(
            layer="E_CausalIdentification",
            verdict=IdentificationVerdict.CAUSAL_EFFECT_NOT_IDENTIFIED,
            claim=claim,
            evidence=obs_evidence,
            assumptions_required=cert.untestable_assumptions,
            uncertainty={
                "beta_obs_not_causal": round(beta_obs, 4),
                "ci95_obs": ci_obs,
                "cinelli_hazlett_rv1": sens["robustness_value_rv1"],
            },
            alternatives_considered=cert.competing_admissible_structures,
            limits_of_conclusion=[
                f"FORMAL NON-IDENTIFICATION ({cert.z3_formal_result}): Open confounding paths {cert.open_backdoor_paths} "
                f"and/or feedback prevent point identification of {treatment_col} -> {outcome_col} from observational data alone.",
                "Even if Layer D shows strong predictive gain, observational association CANNOT be interpreted causally.",
            ],
            what_would_resolve=cert.what_would_identify,
        ), cert

    # 2. Graph claims closed backdoor (e.g., exogenous external shock), NOW subject it to empirical falsifiers!
    falsifiers_failed = []
    if lead_test["flagged_reverse_or_confounding"]:
        falsifiers_failed.append(f"Lead/reverse-causality test failed (p={lead_test['p_value']})")
    if timing_placebo["placebo_survives_warning"]:
        falsifiers_failed.append(f"4Q timing placebo survived (placebo t={timing_placebo['placebo_t']} vs main t={timing_placebo['main_t']})")
    if not split_inv["stable"]:
        falsifiers_failed.append(f"Split-sample slope instability (p={split_inv['p_invariance']}, half1={split_inv['beta_half1']} vs half2={split_inv['beta_half2']})")

    if falsifiers_failed:
        return StructuredVerdict(
            layer="E_CausalIdentification",
            verdict=IdentificationVerdict.CAUSAL_EFFECT_NOT_IDENTIFIED,
            claim=claim,
            evidence={**obs_evidence, "falsifiers_failed": falsifiers_failed},
            assumptions_required=cert.untestable_assumptions,
            uncertainty={"cinelli_hazlett_rv1": sens["robustness_value_rv1"], "p_obs": round(p_obs, 5)},
            alternatives_considered=cert.competing_admissible_structures,
            limits_of_conclusion=[
                f"Stated closed-backdoor exogeneity assumption was FALSIFIED empirically: {'; '.join(falsifiers_failed)}.",
            ],
            what_would_resolve=cert.what_would_identify,
        ), cert

    # 3. Closed-backdoor graph + all empirical falsifiers passed: check signal & sensitivity bar
    if p_obs < alpha and std_eff_obs >= min_std_effect and sens["robustness_value_rv1"] >= 0.15:
        verdict = IdentificationVerdict.CAUSAL_EFFECT_IDENTIFIED_UNDER_ASSUMPTIONS
        limits = [
            "Identified ONLY under the untestable backdoor-closure assumption (no unobserved confounder U -> (X, Y)).",
            f"Cinelli-Hazlett sensitivity: an unobserved confounder explaining >= {sens['robustness_value_rv1']:.1%} of residual variance of both X and Y could explain away this estimate.",
        ]
    elif p_obs >= 0.10:
        verdict = IdentificationVerdict.PREDICTIVE_RELATIONSHIP_NOT_SUPPORTED
        limits = ["No significant association found even under the stated exogenous-driver assumption."]
    else:
        verdict = IdentificationVerdict.INSUFFICIENT_EVIDENCE
        limits = [f"Weak sensitivity robustness (RV_1={sens['robustness_value_rv1']:.3f} < 0.15) or small effect size."]

    return StructuredVerdict(
        layer="E_CausalIdentification",
        verdict=verdict,
        claim=claim,
        evidence=obs_evidence,
        assumptions_required=cert.untestable_assumptions + ["Passed lead placebo, 4Q timing placebo, and split-sample invariance."],
        uncertainty={"beta": round(beta_obs, 4), "ci95": ci_obs, "p_value": round(p_obs, 5), "rv1": sens["robustness_value_rv1"]},
        alternatives_considered=cert.competing_admissible_structures,
        limits_of_conclusion=limits,
        what_would_resolve=["Verify with an explicit external instrument or controlled intervention."],
    ), cert
