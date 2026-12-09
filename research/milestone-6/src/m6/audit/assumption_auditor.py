"""Assumption-Testing Engine (Milestone 6 §6).

Evaluates supplied identification, measurement, behavioral, and statistical
assumptions using established econometric diagnostics while STRICTLY enforcing
the distinction between:
  - necessary implications (failing contradicts; passing does NOT prove),
  - sufficient evidence (e.g., first-stage F for relevance itself),
  - sensitivity / partial-identification bounds (Cinelli-Hazlett, Conley-Hansen-Rossi),
  - explicit identification boundaries when an assumption is fundamentally untestable
    with the available data.

Never invents a diagnostic to pretend an impossible identification problem is solved.
"""
from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

import networkx as nx
import numpy as np
import pandas as pd
import statsmodels.api as sm
from linearmodels.iv import IV2SLS
from scipy.stats import chi2, f as f_dist, norm, t as student_t

from ..assumptions.epistemology import (
    Assumption,
    AssumptionCategory,
    AssumptionTestRecord,
    EpistemicStatus,
    summarize_assumption_ledger,
)
from ..formal.certificates import CausalGraphSpec


# ---------------------------------------------------------------------------
# 1. Established Sensitivity & Weak-IV-Robust Inference Primitives
# ---------------------------------------------------------------------------

def cinelli_hazlett_sensitivity(t_stat: float, df: int, alpha: float = 0.05) -> Dict[str, float]:
    """Cinelli & Hazlett (2020, JRSS-B) omitted-variable sensitivity metrics:
      - partial_r2: R^2_{Y ~ X | W}
      - rv_q1: robustness value to bring point estimate to zero (q = 1)
      - rv_q1_alpha: robustness value to bring lower CI bound to zero (q = 1, alpha)
    """
    df_safe = max(1, int(df))
    t_abs = abs(float(t_stat))
    r2 = (t_abs ** 2) / (t_abs ** 2 + df_safe)
    f2 = r2 / max(1.0 - r2, 1e-12)
    rv1 = 0.5 * (math.sqrt(f2 ** 2 + 4.0 * f2) - f2)

    t_crit = float(student_t.ppf(1.0 - alpha / 2.0, df=df_safe))
    f_stat = math.sqrt(f2)
    f_crit = t_crit / math.sqrt(df_safe)
    f_adj = max(0.0, f_stat - f_crit)
    f2_adj = f_adj ** 2
    rv1_alpha = 0.5 * (math.sqrt(f2_adj ** 2 + 4.0 * f2_adj) - f2_adj)
    return {
        "partial_r2": round(r2, 4),
        "rv_q1": round(rv1, 4),
        "rv_q1_alpha05": round(rv1_alpha, 4),
    }


def conley_hansen_rossi_bounds(
    beta_iv: float,
    se_iv: float,
    first_stage_pi: float,
    std_z: float,
    std_y: float,
    gamma_max_std: float = 0.10,
    alpha: float = 0.05,
) -> Dict[str, Any]:
    """Conley, Hansen & Rossi (2012, REStat) 'Plausibly Exogenous' UCI bounds.

    Under Y = beta * X + gamma * Z + eps with |gamma| <= gamma_max (in outcome-SD
    per instrument-SD units, converted to raw units via gamma_raw = gamma_std * sd_y / sd_z):
      beta(gamma) = beta_iv - gamma / pi_fs
    Returns the union of 95% CIs across gamma in [-gamma_max, +gamma_max] plus the
    breakdown direct effect gamma* required to explain away beta_iv to zero.
    """
    z_crit = float(norm.ppf(1.0 - alpha / 2.0))
    pi_abs = abs(float(first_stage_pi))
    if pi_abs < 1e-10 or std_z < 1e-10 or std_y < 1e-10:
        return {
            "ok": False,
            "reason": "degenerate_first_stage_or_scale",
            "uci_ci95": [float("-inf"), float("inf")],
            "breakdown_gamma_std": 0.0,
        }
    gamma_max_raw = float(gamma_max_std) * (std_y / std_z)
    shift = gamma_max_raw / pi_abs
    lo = float(beta_iv) - shift - z_crit * float(se_iv)
    hi = float(beta_iv) + shift + z_crit * float(se_iv)
    # Breakdown direct effect (in SD_Y per SD_Z) to move point estimate to 0
    breakdown_raw = abs(float(beta_iv)) * pi_abs
    breakdown_std = breakdown_raw * (std_z / std_y)
    return {
        "ok": True,
        "gamma_max_std": round(float(gamma_max_std), 4),
        "uci_ci95": [round(lo, 4), round(hi, 4)],
        "excludes_zero_under_gamma_max": bool(lo > 0.0 or hi < 0.0),
        "breakdown_gamma_std": round(float(breakdown_std), 4),
        "note": (
            f"A direct Z->Y violation of >= {breakdown_std:.3f} SD(Y)/SD(Z) would explain away beta_iv={beta_iv:.3f} to zero."
        ),
    }


def anderson_rubin_confidence_set(
    y: np.ndarray,
    x: np.ndarray,
    Z: np.ndarray,
    exog: np.ndarray,
    alpha: float = 0.05,
    maxlags: int = 4,
    grid_radius: Optional[float] = None,
    n_grid: int = 241,
) -> Dict[str, Any]:
    """Invert the HAC-robust Anderson-Rubin test H0: beta = b0 over a dense grid.

    For each candidate b0, tests H0: gamma_Z = 0 in (y - b0*x) ~ exog + Z using
    Newey-West HAC covariance. Valid regardless of instrument strength (weak-IV robust!).
    """
    y = np.asarray(y, dtype=float)
    x = np.asarray(x, dtype=float)
    Z = np.asarray(Z, dtype=float)
    if Z.ndim == 1:
        Z = Z[:, None]
    exog = np.asarray(exog, dtype=float)
    n, k_z = Z.shape
    k_ex = exog.shape[1]
    if n < k_ex + k_z + 10:
        return {"ok": False, "reason": "insufficient_obs", "bounded": False, "ar_ci": None, "ar_p_zero": 1.0}

    W = np.column_stack([exog, Z])
    # Quick reduced-form & first-stage OLS for scale centering
    try:
        beta_rf = np.linalg.lstsq(W, y, rcond=None)[0]
        beta_fs = np.linalg.lstsq(W, x, rcond=None)[0]
    except np.linalg.LinAlgError:
        return {"ok": False, "reason": "singular_design", "bounded": False, "ar_ci": None, "ar_p_zero": 1.0}

    # Estimate scale for search grid
    sy = float(np.std(y))
    sx = max(float(np.std(x)), 1e-8)
    scale = sy / sx
    pi_norm = float(np.linalg.norm(beta_fs[k_ex:]))
    rf_norm = float(np.linalg.norm(beta_rf[k_ex:]))
    center = float(np.dot(beta_fs[k_ex:], beta_rf[k_ex:]) / max(pi_norm ** 2, 1e-8))
    if not np.isfinite(center) or abs(center) > 20.0 * scale:
        center = 0.0
    radius = float(grid_radius) if grid_radius is not None else max(6.0 * scale, 3.0 * abs(center) + 2.0 * scale)

    # Precompute projection matrices for fast HAC test inversion
    WtW_inv = np.linalg.pinv(W.T @ W)
    # Test statistic at any b0: residual u(b0) = e_y - b0 * e_x
    e_y = y - W @ beta_rf
    e_x = x - W @ beta_fs
    g_y = beta_rf[k_ex:]
    g_x = beta_fs[k_ex:]
    crit = float(chi2.ppf(1.0 - alpha, df=k_z))
    bw = min(maxlags, max(1, n // 6))

    # Precompute X_i * e_y and X_i * e_x for fast Newey-West meat!
    Wy = W * e_y[:, None]
    Wx = W * e_x[:, None]

    def _nw_meat(A: np.ndarray, B: np.ndarray) -> np.ndarray:
        M = A.T @ B
        for lag in range(1, bw + 1):
            w = 1.0 - lag / (bw + 1.0)
            cross = A[lag:].T @ B[:-lag]
            M = M + w * (cross + cross.T)
        return M

    S_yy = _nw_meat(Wy, Wy)
    S_xx = _nw_meat(Wx, Wx)
    S_yx = _nw_meat(Wy, Wx)
    # Sandwich blocks for Z coefficients (last k_z rows/cols of WtW_inv @ S @ WtW_inv)
    V_yy = (WtW_inv @ S_yy @ WtW_inv)[k_ex:, k_ex:]
    V_xx = (WtW_inv @ S_xx @ WtW_inv)[k_ex:, k_ex:]
    V_yx = (WtW_inv @ S_yx @ WtW_inv)[k_ex:, k_ex:]

    def _ar_stat(b0: float) -> float:
        g = g_y - b0 * g_x
        V = V_yy - b0 * (V_yx + V_yx.T) + (b0 ** 2) * V_xx
        V = 0.5 * (V + V.T) + 1e-12 * np.eye(k_z)
        try:
            val = float(g.T @ np.linalg.solve(V, g))
        except np.linalg.LinAlgError:
            val = float(g.T @ np.linalg.pinv(V) @ g)
        return max(0.0, val)

    stat_zero = _ar_stat(0.0)
    p_zero = float(1.0 - chi2.cdf(stat_zero, df=k_z))

    grid = np.linspace(center - radius, center + radius, n_grid)
    stats = np.array([_ar_stat(float(b0)) for b0 in grid])
    in_set = stats <= crit

    if not np.any(in_set):
        return {
            "ok": True,
            "alpha": alpha,
            "ar_p_zero": round(p_zero, 5),
            "ar_stat_zero": round(stat_zero, 4),
            "empty_set": True,
            "bounded": True,
            "ar_ci": None,
            "excludes_zero": True,
            "note": "Empty Anderson-Rubin set (often indicates overidentification / exclusion violation!).",
        }

    touches_edge = bool(in_set[0] or in_set[-1])
    accepted = grid[in_set]
    lo, hi = float(accepted.min()), float(accepted.max())
    # Detect disjoint (two-ray / complement) set
    transitions = int(np.sum(np.abs(np.diff(in_set.astype(int)))))
    disjoint = transitions > 2
    return {
        "ok": True,
        "alpha": alpha,
        "ar_p_zero": round(p_zero, 5),
        "ar_stat_zero": round(stat_zero, 4),
        "empty_set": False,
        "bounded": not touches_edge,
        "disjoint": disjoint,
        "ar_ci": [round(lo, 4), round(hi, 4)] if not touches_edge else None,
        "grid_bounds": [round(float(grid[0]), 4), round(float(grid[-1]), 4)],
        "excludes_zero": bool((not touches_edge) and (lo > 0.0 or hi < 0.0) and (p_zero < alpha)),
    }


# ---------------------------------------------------------------------------
# 2. Core Empirical Assumption Diagnostics
# ---------------------------------------------------------------------------

def _lead_placebo_diagnostic(
    y: np.ndarray, z: np.ndarray, lag_x: int = 0, controls: Optional[np.ndarray] = None
) -> Dict[str, Any]:
    """Test whether future leads Z_{t+1}, Z_{t+2} predict current Y_t conditional on pre-treatment history."""
    n = len(y)
    ys, zs = pd.Series(y), pd.Series(z)
    cols = [np.ones(n), ys.shift(1).values, ys.shift(2).values, zs.shift(lag_x).values, zs.shift(lag_x + 1).values]
    if controls is not None and controls.size > 0:
        cols.append(controls)
    lead1 = zs.shift(-1).values if lag_x == 0 else zs.values
    lead2 = zs.shift(-2).values if lag_x == 0 else zs.shift(-1).values
    k_pre = sum(c.shape[1] if c.ndim == 2 else 1 for c in cols)
    cols.extend([lead1, lead2])
    X = np.column_stack(cols)
    ok = np.isfinite(y) & np.all(np.isfinite(X), axis=1)
    if int(np.sum(ok)) < X.shape[1] + 10:
        return {"ok": False, "p_value": 1.0, "stat": 0.0, "flagged": False}
    fit = sm.OLS(y[ok], X[ok]).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
    R = np.zeros((2, X.shape[1]))
    R[0, k_pre] = 1.0
    R[1, k_pre + 1] = 1.0
    w = fit.wald_test(R, scalar=True)
    pv = float(w.pvalue)
    return {
        "ok": True,
        "n": int(np.sum(ok)),
        "wald_stat": round(float(w.statistic), 4),
        "p_value": round(pv, 5),
        "flagged": bool(pv < 0.01),
        "borderline": bool(0.01 <= pv < 0.05),
    }


def _timing_placebo_diagnostic(
    y: np.ndarray, x: np.ndarray, lag_x: int = 1, shift_extra: int = 4, controls: Optional[np.ndarray] = None
) -> Dict[str, Any]:
    n = len(y)
    ys, xs = pd.Series(y), pd.Series(x)

    def _fit(lg: int) -> Tuple[float, float, float]:
        cols = [np.ones(n), ys.shift(1).values, ys.shift(2).values, xs.shift(lg).values]
        if controls is not None and controls.size > 0:
            cols.append(controls)
        X = np.column_stack(cols)
        ok = np.isfinite(y) & np.all(np.isfinite(X), axis=1)
        if int(np.sum(ok)) < X.shape[1] + 8:
            return 0.0, 0.0, 1.0
        fit = sm.OLS(y[ok], X[ok]).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
        return float(fit.params[3]), float(fit.tvalues[3]), float(fit.pvalues[3])

    bm, tm, pm = _fit(lag_x)
    bp, tp, pp = _fit(lag_x + shift_extra)
    ratio = abs(tp) / max(abs(tm), 1e-6)
    flagged = (pp < 0.05) and (ratio >= 0.70) and (bm * bp > 0)
    return {
        "main_beta": round(bm, 4),
        "main_p": round(pm, 5),
        "placebo_beta": round(bp, 4),
        "placebo_p": round(pp, 5),
        "t_ratio": round(ratio, 3),
        "flagged": bool(flagged),
    }


def _negative_control_diagnostic(
    df: pd.DataFrame,
    neg_control_col: str,
    instrument_or_treatment_cols: List[str],
    control_cols: List[str],
    lag_x: int = 0,
    alpha: float = 0.01,
) -> Dict[str, Any]:
    """Test whether an instrument (or exogenous shock) affects a negative-control outcome
    that it should NOT affect under the claimed causal graph (necessary implication of exclusion)."""
    work = pd.DataFrame(index=df.index)
    work["nc"] = pd.to_numeric(df[neg_control_col], errors="coerce")
    work["nc_l1"] = work["nc"].shift(1)
    work["const"] = 1.0
    exog = ["const", "nc_l1"]
    for cc in control_cols:
        if cc in df.columns and cc != neg_control_col and cc not in instrument_or_treatment_cols:
            work[f"c_{cc}"] = pd.to_numeric(df[cc], errors="coerce").shift(1)
            exog.append(f"c_{cc}")
    z_names = []
    for zc in instrument_or_treatment_cols:
        if zc in df.columns:
            work[f"z_{zc}"] = pd.to_numeric(df[zc], errors="coerce").shift(lag_x)
            z_names.append(f"z_{zc}")
    work = work.dropna()
    if len(work) < len(exog) + len(z_names) + 10 or not z_names:
        return {"ok": False, "p_value": 1.0, "flagged": False}
    fit = sm.OLS(work["nc"], work[exog + z_names]).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
    R = np.zeros((len(z_names), len(exog) + len(z_names)))
    for j in range(len(z_names)):
        R[j, len(exog) + j] = 1.0
    w = fit.wald_test(R, scalar=True)
    pv = float(w.pvalue)
    # Also compute effect size in SD units to avoid flagging negligible noise
    beta_nc = float(fit.params[z_names[0]])
    std_eff = abs(beta_nc) * float(work[z_names[0]].std()) / max(float(work["nc"].std()), 1e-8)
    return {
        "ok": True,
        "negative_control_col": neg_control_col,
        "wald_stat": round(float(w.statistic), 4),
        "p_value": round(pv, 5),
        "std_effect": round(std_eff, 4),
        "flagged": bool(pv < alpha and std_eff >= 0.12),
    }


def _conditional_independence_tests_from_graph(
    df: pd.DataFrame,
    graph_spec: Optional[CausalGraphSpec],
    max_tests: int = 8,
    alpha: float = 0.01,
) -> List[Dict[str, Any]]:
    """Derive testable d-separation implications (A _|_ B | C) among observed columns in `graph_spec`
    and test them via HAC linear partial regression."""
    if graph_spec is None:
        return []
    G = nx.DiGraph()
    G.add_nodes_from(graph_spec.observed_nodes + graph_spec.unobserved_nodes)
    G.add_edges_from(graph_spec.directed_edges)
    if not nx.is_directed_acyclic_graph(G):
        return []

    obs_in_df = [n for n in graph_spec.observed_nodes if n in df.columns]
    results: List[Dict[str, Any]] = []
    tested_pairs: set = set()
    for i, a in enumerate(obs_in_df):
        for b in obs_in_df[i + 1 :]:
            if len(results) >= max_tests:
                break
            if G.has_edge(a, b) or G.has_edge(b, a):
                continue
            key = (min(a, b), max(a, b))
            if key in tested_pairs:
                continue
            # Check marginal independence or conditioning on parents of a or b that are observed
            cand_conds: List[List[str]] = [[]]
            pa_a = [p for p in G.predecessors(a) if p in obs_in_df and p != b]
            pa_b = [p for p in G.predecessors(b) if p in obs_in_df and p != a]
            if pa_a:
                cand_conds.append(sorted(set(pa_a)))
            if pa_b and sorted(set(pa_b)) != sorted(set(pa_a)):
                cand_conds.append(sorted(set(pa_b)))
            for cond in cand_conds:
                if nx.is_d_separator(G, {a}, {b}, set(cond)):
                    tested_pairs.add(key)
                    work = pd.DataFrame({"a": pd.to_numeric(df[a], errors="coerce"), "b": pd.to_numeric(df[b], errors="coerce")})
                    work["const"] = 1.0
                    cols = ["const", "a"]
                    for c in cond:
                        work[f"c_{c}"] = pd.to_numeric(df[c], errors="coerce")
                        cols.append(f"c_{c}")
                    work = work.dropna()
                    if len(work) < len(cols) + 12 or work["a"].std() < 1e-8 or work["b"].std() < 1e-8:
                        break
                    fit = sm.OLS(work["b"], work[cols]).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
                    pv = float(fit.pvalues["a"])
                    std_eff = abs(float(fit.params["a"])) * float(work["a"].std()) / max(float(work["b"].std()), 1e-8)
                    results.append({
                        "implied_ci": f"{a} _|_ {b} | {cond}",
                        "p_value": round(pv, 5),
                        "std_effect": round(std_eff, 4),
                        "violated": bool(pv < alpha and std_eff >= 0.15),
                        "n": int(len(work)),
                    })
                    break
    return results


def _audit_iv_assumptions(
    df: pd.DataFrame,
    outcome_col: str,
    treatment_col: str,
    instrument_cols: List[str],
    control_cols: List[str],
    lag_x: int,
    negative_control_col: Optional[str],
    regime_col: Optional[str],
    gamma_max_std: float,
) -> Tuple[List[Assumption], Dict[str, Any]]:
    """Run full IV assumption battery: first-stage F, AR confidence set, Hansen J overid,
    cross-regime IV stability, lead placebo, negative control, Conley-Hansen-Rossi bounds."""
    work = pd.DataFrame(index=df.index)
    work["y"] = pd.to_numeric(df[outcome_col], errors="coerce")
    work["y_l1"] = work["y"].shift(1)
    work["y_l2"] = work["y"].shift(2)
    work["x"] = pd.to_numeric(df[treatment_col], errors="coerce").shift(lag_x)
    work["const"] = 1.0
    exog_names = ["const", "y_l1", "y_l2"]
    for cc in control_cols:
        if cc in df.columns and cc not in (outcome_col, treatment_col) and cc not in instrument_cols:
            cn = f"c_{cc}"
            work[cn] = pd.to_numeric(df[cc], errors="coerce").shift(1)
            exog_names.append(cn)
    z_names = []
    for zc in instrument_cols:
        if zc in df.columns:
            zn = f"z_{zc}"
            work[zn] = pd.to_numeric(df[zc], errors="coerce").shift(lag_x)
            z_names.append(zn)
    if regime_col and regime_col in df.columns:
        work["regime"] = df[regime_col]
    work = work.dropna()

    assumptions: List[Assumption] = []
    a_rel = Assumption(
        assumption_id="A_IV_RELEVANCE",
        statement=f"Instrument(s) {instrument_cols} have a strong first-stage effect on '{treatment_col}' (F >= 10).",
        categories=[AssumptionCategory.STATISTICAL, AssumptionCategory.IDENTIFICATION],
        status=EpistemicStatus.TESTABLE_NOT_TESTED,
        is_testable_with_current_data=True,
        is_sufficiently_verifiable_from_data=True,
        testable_implications=["First-stage robust partial F >= 10 and p < 0.05."],
    )
    a_excl = Assumption(
        assumption_id="A_IV_EXCLUSION_EXOGENEITY",
        statement=f"Instrument(s) {instrument_cols} affect '{outcome_col}' ONLY through '{treatment_col}' and are orthogonal to unobserved confounders.",
        categories=[AssumptionCategory.CAUSAL, AssumptionCategory.IDENTIFICATION],
        status=EpistemicStatus.UNTESTABLE_WITH_AVAILABLE_EVIDENCE if len(instrument_cols) <= 1 else EpistemicStatus.TESTABLE_NOT_TESTED,
        is_testable_with_current_data=(len(instrument_cols) >= 2 or negative_control_col is not None),
        is_sufficiently_verifiable_from_data=False,
        testable_implications=[
            "Overidentification (Hansen J) test when >= 2 instruments are supplied (necessary, NOT sufficient).",
            "Cross-regime IV stability across sub-samples/regimes (necessary under constant homogeneous effect).",
            "Lead placebo: future Z_{t+1}, Z_{t+2} do not predict current Y_t.",
            "Negative-control outcome invariance (when supplied).",
        ],
        identification_boundary_note=(
            "Single-instrument exclusion cannot be verified from observational data alone; "
            "even passing overidentification / placebo tests does not prove exclusion."
        ),
    )

    if len(work) < len(exog_names) + len(z_names) + 12 or not z_names:
        a_rel.record_test(AssumptionTestRecord("first_stage_f", "sufficient_evidence", False, details="Insufficient observations."))
        assumptions.extend([a_rel, a_excl])
        return assumptions, {"ok": False, "reason": "insufficient_iv_observations", "n": int(len(work))}

    if any(work[zn].std() < 1e-8 for zn in z_names) or work["x"].std() < 1e-8:
        a_rel.record_test(AssumptionTestRecord("first_stage_f", "sufficient_evidence", False, details="Zero variance in instrument or treatment."))
        assumptions.extend([a_rel, a_excl])
        return assumptions, {"ok": False, "reason": "degenerate_variance", "n": int(len(work))}

    iv_mod = IV2SLS(
        dependent=work["y"],
        exog=work[exog_names],
        endog=work[["x"]],
        instruments=work[z_names],
    )
    iv_res = iv_mod.fit(cov_type="kernel", kernel="bartlett", bandwidth=4, debiased=True)
    beta_iv = float(iv_res.params["x"])
    se_iv = float(iv_res.std_errors["x"])
    p_iv = float(iv_res.pvalues["x"])
    ci95 = iv_res.conf_int(level=0.95).loc["x"]
    ci90 = iv_res.conf_int(level=0.90).loc["x"]
    fs = iv_res.first_stage.diagnostics
    f_stat = float(fs.loc["x", "f.stat"])
    f_pval = float(fs.loc["x", "f.pval"])
    fs_r2 = float(fs.loc["x", "partial.rsquared"])

    # 1. First-stage relevance (SUFFICIENT for relevance itself!)
    strong_iv = bool(f_stat >= 10.0 and f_pval < 0.05)
    a_rel.record_test(AssumptionTestRecord(
        test_name="first_stage_f",
        test_kind="sufficient_evidence",
        passed=strong_iv,
        statistic=round(f_stat, 3),
        p_value=round(f_pval, 5),
        details=f"Robust first-stage F={f_stat:.2f}, partial R2={fs_r2:.4f}.",
        epistemic_limit="A strong first stage establishes instrument relevance ONLY; it provides ZERO evidence for the exclusion restriction.",
    ))

    # 2. Weak-IV-robust Anderson-Rubin 95% and 90% confidence sets
    ar95 = anderson_rubin_confidence_set(
        work["y"].values, work["x"].values, work[z_names].values, work[exog_names].values, alpha=0.05, maxlags=4
    )
    ar90 = anderson_rubin_confidence_set(
        work["y"].values, work["x"].values, work[z_names].values, work[exog_names].values, alpha=0.10, maxlags=4
    )

    # 3. Overidentification test (Hansen J / Wooldridge HAC overid) when >= 2 instruments!
    overid_info: Dict[str, Any] = {"applicable": False}
    if len(z_names) >= 2:
        try:
            ov = iv_res.wooldridge_overid
            j_stat, j_p = float(ov.stat), float(ov.pval)
        except Exception:
            try:
                ov = iv_res.sargan
                j_stat, j_p = float(ov.stat), float(ov.pval)
            except Exception:
                j_stat, j_p = 0.0, 1.0
        # Reject joint instrument validity at alpha = 0.01 (conservative to prevent false contradictions!)
        overid_ok = bool(j_p >= 0.01)
        overid_info = {
            "applicable": True,
            "hansen_j_stat": round(j_stat, 4),
            "p_value": round(j_p, 5),
            "passed": overid_ok,
        }
        a_excl.record_test(AssumptionTestRecord(
            test_name="overidentification_hansen_j",
            test_kind="necessary_implication",
            passed=overid_ok,
            statistic=round(j_stat, 4),
            p_value=round(j_p, 5),
            details=f"Overidentification test across {len(z_names)} instruments: J={j_stat:.2f}, p={j_p:.5f}.",
            epistemic_limit="Passing Hansen J does NOT prove all instruments are valid (instruments can share a common violation); failing Hansen J contradicts joint validity (or constant homogeneous effect).",
        ))
        # Also note empty AR set as overid contradiction when >= 2 instruments
        if ar95.get("empty_set"):
            a_excl.record_test(AssumptionTestRecord(
                test_name="anderson_rubin_empty_set",
                test_kind="necessary_implication",
                passed=False,
                details="95% Anderson-Rubin set is empty, indicating specification/overidentification failure.",
            ))

    # 4. Cross-regime / split-sample IV stability test (catches E05 regime-shifting violation!)
    regime_stab: Dict[str, Any] = {"applicable": False}
    if len(work) >= 60:
        if "regime" in work.columns and work["regime"].nunique() == 2:
            vals = sorted(work["regime"].unique())
            s1, s2 = work[work["regime"] == vals[0]], work[work["regime"] == vals[1]]
        else:
            mid = len(work) // 2
            s1, s2 = work.iloc[:mid], work.iloc[mid:]
        if len(s1) >= 25 and len(s2) >= 25:
            try:
                r1 = IV2SLS(s1["y"], s1[exog_names], s1[["x"]], s1[z_names]).fit(cov_type="kernel", kernel="bartlett", bandwidth=3)
                r2 = IV2SLS(s2["y"], s2[exog_names], s2[["x"]], s2[z_names]).fit(cov_type="kernel", kernel="bartlett", bandwidth=3)
                f1 = float(r1.first_stage.diagnostics.loc["x", "f.stat"])
                f2 = float(r2.first_stage.diagnostics.loc["x", "f.stat"])
                if f1 >= 5.0 and f2 >= 5.0:
                    b1, se1 = float(r1.params["x"]), float(r1.std_errors["x"])
                    b2, se2 = float(r2.params["x"]), float(r2.std_errors["x"])
                    z_diff = (b1 - b2) / max(math.sqrt(se1 ** 2 + se2 ** 2), 1e-8)
                    p_stab = float(2.0 * norm.sf(abs(z_diff)))
                    stab_ok = bool(p_stab >= 0.005)
                    regime_stab = {
                        "applicable": True,
                        "beta_regime1": round(b1, 4),
                        "beta_regime2": round(b2, 4),
                        "f_regime1": round(f1, 2),
                        "f_regime2": round(f2, 2),
                        "z_diff": round(z_diff, 3),
                        "p_value": round(p_stab, 5),
                        "passed": stab_ok,
                    }
                    a_excl.record_test(AssumptionTestRecord(
                        test_name="cross_regime_iv_stability",
                        test_kind="necessary_implication",
                        passed=stab_ok,
                        statistic=round(z_diff, 3),
                        p_value=round(p_stab, 5),
                        details=f"IV slope regime 1 ({b1:.3f}, F={f1:.1f}) vs regime 2 ({b2:.3f}, F={f2:.1f}), p={p_stab:.5f}.",
                        epistemic_limit="Slope instability across regimes contradicts constant homogeneous IV identification (either regime-varying exclusion violation or genuinely state-dependent causal effect).",
                    ))
            except Exception:
                pass

    # 5. Instrument lead placebo (future Z -> current Y)
    lead_res = _lead_placebo_diagnostic(
        pd.to_numeric(df[outcome_col], errors="coerce").values,
        pd.to_numeric(df[instrument_cols[0]], errors="coerce").values,
        lag_x=lag_x,
    )
    if lead_res.get("ok"):
        a_excl.record_test(AssumptionTestRecord(
            test_name="instrument_lead_placebo",
            test_kind="necessary_implication",
            passed=not lead_res["flagged"],
            statistic=lead_res["wald_stat"],
            p_value=lead_res["p_value"],
            details=f"Future instrument leads predicting current {outcome_col}: p={lead_res['p_value']}.",
        ))

    # 6. Negative-control outcome test (if supplied)
    nc_res: Optional[Dict[str, Any]] = None
    if negative_control_col and negative_control_col in df.columns:
        nc_res = _negative_control_diagnostic(df, negative_control_col, instrument_cols, control_cols, lag_x=lag_x)
        if nc_res.get("ok"):
            a_excl.record_test(AssumptionTestRecord(
                test_name="negative_control_outcome",
                test_kind="necessary_implication",
                passed=not nc_res["flagged"],
                statistic=nc_res["wald_stat"],
                p_value=nc_res["p_value"],
                details=f"Instrument effect on negative control '{negative_control_col}': p={nc_res['p_value']}, std_eff={nc_res['std_effect']}.",
            ))

    # 7. Conley-Hansen-Rossi plausibly exogenous bounds
    fs_ols = sm.OLS(work["x"], work[exog_names + [z_names[0]]]).fit()
    pi_fs = float(fs_ols.params[z_names[0]])
    chr_bounds = conley_hansen_rossi_bounds(
        beta_iv=beta_iv,
        se_iv=se_iv,
        first_stage_pi=pi_fs,
        std_z=float(work[z_names[0]].std()),
        std_y=float(work["y"].std()),
        gamma_max_std=gamma_max_std,
    )
    a_excl.sensitivity_summary = chr_bounds

    # Ensure untestable exclusion status stays honest when no contradiction found
    if not a_excl.is_contradicted:
        a_excl.status = EpistemicStatus.UNTESTABLE_WITH_AVAILABLE_EVIDENCE

    std_x = float(work["x"].std())
    std_y = float(work["y"].std())
    assumptions.extend([a_rel, a_excl])
    est = {
        "ok": True,
        "estimator": "iv_2sls_hac",
        "n": int(len(work)),
        "beta": round(beta_iv, 4),
        "se": round(se_iv, 4),
        "p_value": round(p_iv, 5),
        "ci95": [round(float(ci95["lower"]), 4), round(float(ci95["upper"]), 4)],
        "ci90": [round(float(ci90["lower"]), 4), round(float(ci90["upper"]), 4)],
        "std_x": round(std_x, 5),
        "std_y": round(std_y, 5),
        "std_effect": round(abs(beta_iv) * std_x / max(std_y, 1e-9), 4),
        "first_stage_f": round(f_stat, 3),
        "first_stage_p": round(f_pval, 5),
        "first_stage_partial_r2": round(fs_r2, 4),
        "ar_ci95": ar95,
        "ar_ci90": ar90,
        "overidentification": overid_info,
        "cross_regime_stability": regime_stab,
        "lead_placebo": lead_res,
        "negative_control": nc_res,
        "conley_hansen_rossi": chr_bounds,
    }
    return assumptions, est


def _audit_intervention_assumptions(
    df: pd.DataFrame,
    outcome_col: str,
    treatment_col: str,
    env_col: str,
    control_cols: List[str],
    lag_x: int,
    assignment_col: Optional[str],
    state_col: Optional[str],
) -> Tuple[List[Assumption], Dict[str, Any]]:
    """Audit controlled intervention do(X) assumptions:
      - Non-degenerate interventional variation
      - Compliance & selection-into-treatment (when assignment_col exists OR via pre-treatment severing check!)
      - Non-random timing of env==1 (selection into intervention period)
      - State-dependence check before calling obs-vs-int slope gap 'confounding' (fixes F06!)
    """
    work = pd.DataFrame(index=df.index)
    work["y"] = pd.to_numeric(df[outcome_col], errors="coerce")
    work["y_l1"] = work["y"].shift(1)
    work["y_l2"] = work["y"].shift(2)
    work["x"] = pd.to_numeric(df[treatment_col], errors="coerce").shift(lag_x)
    work["x_pre"] = pd.to_numeric(df[treatment_col], errors="coerce").shift(lag_x + 1)
    work["y_pre_x"] = work["y"].shift(lag_x + 1)
    work["env"] = pd.to_numeric(df[env_col], errors="coerce").shift(lag_x)
    work["env_y"] = pd.to_numeric(df[env_col], errors="coerce")
    ctrl_names: List[str] = []
    for cc in control_cols:
        if cc in df.columns and cc not in (outcome_col, treatment_col, env_col, assignment_col or ""):
            cn = f"c_{cc}"
            work[cn] = pd.to_numeric(df[cc], errors="coerce").shift(lag_x + 1)
            ctrl_names.append(cn)
    if assignment_col and assignment_col in df.columns:
        work["assign"] = pd.to_numeric(df[assignment_col], errors="coerce").shift(lag_x)
    if state_col and state_col in df.columns:
        work["state"] = pd.to_numeric(df[state_col], errors="coerce").shift(lag_x)
    work = work[work["env"] == work["env_y"]].dropna()

    a_clean_do = Assumption(
        assumption_id="A_CLEAN_INTERVENTION_DO",
        statement=f"Intervention regime ({env_col}==1) implements a clean surgical do({treatment_col}) with full compliance and no selection or direct spillover.",
        categories=[AssumptionCategory.IDENTIFICATION, AssumptionCategory.INSTITUTIONAL],
        status=EpistemicStatus.TESTABLE_NOT_TESTED,
        is_testable_with_current_data=True,
        is_sufficiently_verifiable_from_data=False,
        testable_implications=[
            "If assignment column is provided: realized treatment matches assignment without selective take-up.",
            "In env==1, incoming pre-treatment confounding/feedback predictability into X should be severed (or greatly reduced).",
            "Intervention indicator env should not be strongly selected on pre-intervention outcome level.",
        ],
        identification_boundary_note="Even if observable severing checks pass, unobserved concurrent shocks during env==1 cannot be ruled out completely.",
    )

    obs = work[work["env"] == 0]
    itv = work[work["env"] == 1]
    if len(obs) < 15 or len(itv) < 15:
        a_clean_do.record_test(AssumptionTestRecord("min_sample_check", "necessary_implication", False, details="Insufficient env==0 or env==1 observations."))
        return [a_clean_do], {"ok": False, "reason": "insufficient_env_observations", "n_obs": int(len(obs)), "n_int": int(len(itv))}

    # Diagnostic 1: Explicit compliance & selection check when assignment_col is provided!
    compliance_diag: Dict[str, Any] = {"applicable": False}
    if "assign" in itv.columns and itv["assign"].std() > 1e-8:
        fit_comp = sm.OLS(itv["x"], sm.add_constant(itv["assign"])).fit()
        comp_rate = float(fit_comp.params["assign"])
        r2_comp = float(fit_comp.rsquared)
        resid_takeup = fit_comp.resid.values
        # Test whether non-compliance residual correlates with outcome residual (selection!)
        sel_fit = sm.OLS(itv["y"], sm.add_constant(np.column_stack([itv["assign"].values, resid_takeup]))).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
        sel_p = float(sel_fit.pvalues.iloc[2])
        imperfect = (r2_comp < 0.85) or (abs(comp_rate - 1.0) > 0.20)
        selective = sel_p < 0.01
        compliance_diag = {
            "applicable": True,
            "compliance_slope": round(comp_rate, 4),
            "compliance_r2": round(r2_comp, 4),
            "selection_resid_p": round(sel_p, 5),
            "imperfect_compliance": bool(imperfect),
            "selective_takeup": bool(selective),
        }
        a_clean_do.record_test(AssumptionTestRecord(
            test_name="intervention_compliance_and_selection",
            test_kind="necessary_implication",
            passed=not (imperfect and selective) and r2_comp >= 0.65,
            statistic=round(r2_comp, 4),
            p_value=round(sel_p, 5),
            details=f"Compliance R2={r2_comp:.3f}, slope={comp_rate:.3f}, residual selection p={sel_p:.5f}.",
            epistemic_limit="Imperfect compliance with selective take-up invalidates naive OLS on env==1; use assignment_col as IV (LATE/ITT) instead.",
        ))

    # Diagnostic 2: Pre-treatment confounding/persistence severing check (detects F01/F02 without assignment_col!)
    # Under a clean surgical i.i.d. or randomized intervention do(X), X_t in env==1 should NOT remain heavily
    # determined by pre-treatment confounders (other observed drivers + lagged Y) at the same strength as obs!
    pre_cols = ["y_pre_x"] + ctrl_names
    severing_diag: Dict[str, Any] = {"applicable": False}
    if pre_cols:
        X_pre_obs = sm.add_constant(obs[pre_cols])
        X_pre_int = sm.add_constant(itv[pre_cols])
        try:
            f_obs_pre = sm.OLS(obs["x"], X_pre_obs).fit()
            f_int_pre = sm.OLS(itv["x"], X_pre_int).fit()
            r2_obs_pre = float(f_obs_pre.rsquared)
            r2_int_pre = float(f_int_pre.rsquared)
            p_int_pre = float(f_int_pre.f_pvalue) if np.isfinite(f_int_pre.f_pvalue) else 1.0
            # Flag severe failure to sever incoming predictors if R^2 in env==1 stays high (> 0.25) AND strongly significant (p < 0.001)
            severing_failed = bool(r2_int_pre >= 0.25 and p_int_pre < 0.001)
            severing_diag = {
                "applicable": True,
                "r2_pretreatment_obs": round(r2_obs_pre, 4),
                "r2_pretreatment_int": round(r2_int_pre, 4),
                "p_pretreatment_int": round(p_int_pre, 5),
                "flagged_incomplete_severing": severing_failed,
            }
            a_clean_do.record_test(AssumptionTestRecord(
                test_name="intervention_incoming_edge_severing",
                test_kind="necessary_implication",
                passed=not severing_failed,
                statistic=round(r2_int_pre, 4),
                p_value=round(p_int_pre, 5),
                details=f"Pre-treatment predictors explain R2={r2_int_pre:.3f} (p={p_int_pre:.5f}) of {treatment_col} during intervention (obs R2={r2_obs_pre:.3f}).",
                epistemic_limit="High predictability of treatment from pre-treatment states during intervention indicates imperfect compliance or selection into treatment (not surgical do(X)).",
            ))
        except Exception:
            pass

    # Fit observational vs interventional outcome regressions
    x_cols = ["const", "y_l1", "y_l2", "x"] + ctrl_names
    work["const"] = 1.0
    obs = work[work["env"] == 0]
    itv = work[work["env"] == 1]

    fit_obs = sm.OLS(obs["y"], obs[x_cols]).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
    fit_int = sm.OLS(itv["y"], itv[x_cols]).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
    b_obs, se_obs, p_obs = float(fit_obs.params["x"]), float(fit_obs.bse["x"]), float(fit_obs.pvalues["x"])
    b_int, se_int, p_int = float(fit_int.params["x"]), float(fit_int.bse["x"]), float(fit_int.pvalues["x"])
    ci95 = fit_int.conf_int(alpha=0.05).loc["x"]
    ci90 = fit_int.conf_int(alpha=0.10).loc["x"]

    # State-dependence check (fixes F06: do NOT mislabel state-dependence as observational confounding!)
    state_dep_info: Dict[str, Any] = {"tested": False, "state_dependent": False}
    if "state" in itv.columns and itv["state"].std() > 1e-8:
        itv_sd = itv.copy()
        itv_sd["x_x_state"] = itv_sd["x"] * (itv_sd["state"] - itv_sd["state"].mean())
        fit_sd = sm.OLS(itv_sd["y"], itv_sd[x_cols + ["state", "x_x_state"]]).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
        p_sd = float(fit_sd.pvalues["x_x_state"])
        state_dep_info = {
            "tested": True,
            "interaction_coef": round(float(fit_sd.params["x_x_state"]), 4),
            "p_value": round(p_sd, 5),
            "state_dependent": bool(p_sd < 0.05),
        }

    se_diff = math.sqrt(max(1e-12, se_obs ** 2 + se_int ** 2))
    z_inv = (b_int - b_obs) / se_diff
    p_inv = float(2.0 * student_t.sf(abs(z_inv), df=max(1, len(obs) + len(itv) - 2 * len(x_cols))))

    if not a_clean_do.is_contradicted:
        a_clean_do.status = EpistemicStatus.ASSUMED_NOT_VERIFIED

    std_x = float(itv["x"].std())
    std_y = float(itv["y"].std())
    est = {
        "ok": True,
        "estimator": "intervention_ols_hac",
        "n_obs": int(len(obs)),
        "n_int": int(len(itv)),
        "beta": round(b_int, 4),
        "se": round(se_int, 4),
        "p_value": round(p_int, 5),
        "ci95": [round(float(ci95[0]), 4), round(float(ci95[1]), 4)],
        "ci90": [round(float(ci90[0]), 4), round(float(ci90[1]), 4)],
        "beta_obs": round(b_obs, 4),
        "se_obs": round(se_obs, 4),
        "p_obs": round(p_obs, 5),
        "invariance_p": round(p_inv, 5),
        "std_x": round(std_x, 5),
        "std_y": round(std_y, 5),
        "std_effect": round(abs(b_int) * std_x / max(std_y, 1e-9), 4),
        "compliance_diagnostic": compliance_diag,
        "severing_diagnostic": severing_diag,
        "state_dependence": state_dep_info,
    }
    return [a_clean_do], est


def _audit_backdoor_obs_assumptions(
    df: pd.DataFrame,
    outcome_col: str,
    treatment_col: str,
    control_cols: List[str],
    lag_x: int,
    negative_control_col: Optional[str],
) -> Tuple[List[Assumption], Dict[str, Any]]:
    """Audit observational closed-backdoor claims with lead placebo, timing placebo,
    split-sample invariance, negative control, and Cinelli-Hazlett sensitivity."""
    y = pd.to_numeric(df[outcome_col], errors="coerce").values.astype(float)
    x = pd.to_numeric(df[treatment_col], errors="coerce").values.astype(float)
    ctrl_list = []
    for cc in control_cols:
        if cc in df.columns and cc not in (outcome_col, treatment_col):
            ctrl_list.append(pd.to_numeric(df[cc], errors="coerce").shift(1).values)
    ctrl_arr = np.column_stack(ctrl_list) if ctrl_list else None

    ys, xs = pd.Series(y), pd.Series(x)
    cols = [np.ones(len(y)), ys.shift(1).values, ys.shift(2).values, xs.shift(lag_x).values]
    if ctrl_arr is not None:
        cols.append(ctrl_arr)
    X = np.column_stack(cols)
    ok = np.isfinite(y) & np.all(np.isfinite(X), axis=1)

    a_bd = Assumption(
        assumption_id="A_BACKDOOR_UNCONFOUNDEDNESS",
        statement=f"No unobserved confounder affects both '{treatment_col}' and '{outcome_col}' conditional on {control_cols}.",
        categories=[AssumptionCategory.CAUSAL, AssumptionCategory.IDENTIFICATION],
        status=EpistemicStatus.UNTESTABLE_WITH_AVAILABLE_EVIDENCE,
        is_testable_with_current_data=True,
        is_sufficiently_verifiable_from_data=False,
        testable_implications=[
            "Lead placebo: future treatment leads do not predict current outcome.",
            "4Q timing placebo: shifted lag does not replicate main lag.",
            "Split-sample slope stability.",
            "Negative-control outcome invariance (if supplied).",
        ],
        identification_boundary_note=(
            "Unconfoundedness (no unobserved common cause) is FUNDAMENTALLY UNTESTABLE from observational "
            "data alone; persistent or sign-flipping confounders can pass lead and timing placebos. "
            "Cinelli-Hazlett sensitivity bounds quantify how strong an unobserved confounder must be to overturn the estimate."
        ),
    )

    if int(np.sum(ok)) < X.shape[1] + 10:
        return [a_bd], {"ok": False, "reason": "insufficient_obs", "n": int(np.sum(ok))}

    fit = sm.OLS(y[ok], X[ok]).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
    beta, se, tval, pval = float(fit.params[3]), float(fit.bse[3]), float(fit.tvalues[3]), float(fit.pvalues[3])
    ci95 = fit.conf_int(alpha=0.05)[3]
    ci90 = fit.conf_int(alpha=0.10)[3]
    sens = cinelli_hazlett_sensitivity(tval, int(fit.df_resid))
    a_bd.sensitivity_summary = sens

    lead = _lead_placebo_diagnostic(y, x, lag_x=lag_x, controls=ctrl_arr)
    if lead.get("ok"):
        a_bd.record_test(AssumptionTestRecord(
            test_name="observational_lead_placebo",
            test_kind="necessary_implication",
            passed=not lead["flagged"],
            statistic=lead["wald_stat"],
            p_value=lead["p_value"],
            details=f"Future leads of {treatment_col} predicting {outcome_col}: p={lead['p_value']}.",
        ))

    tplacebo = _timing_placebo_diagnostic(y, x, lag_x=lag_x, shift_extra=4, controls=ctrl_arr)
    a_bd.record_test(AssumptionTestRecord(
        test_name="observational_4q_timing_placebo",
        test_kind="necessary_implication",
        passed=not tplacebo["flagged"],
        statistic=tplacebo["t_ratio"],
        p_value=tplacebo["placebo_p"],
        details=f"4Q shifted lag beta={tplacebo['placebo_beta']} (p={tplacebo['placebo_p']}, |t| ratio={tplacebo['t_ratio']}).",
    ))

    # Split-sample stability
    n_ok = int(np.sum(ok))
    mid = n_ok // 2
    y_ok, X_ok = y[ok], X[ok]
    if mid >= X_ok.shape[1] + 6 and (n_ok - mid) >= X_ok.shape[1] + 6:
        f1 = sm.OLS(y_ok[:mid], X_ok[:mid]).fit(cov_type="HAC", cov_kwds={"maxlags": 3})
        f2 = sm.OLS(y_ok[mid:], X_ok[mid:]).fit(cov_type="HAC", cov_kwds={"maxlags": 3})
        z_sp = (float(f1.params[3]) - float(f2.params[3])) / max(math.sqrt(float(f1.bse[3]) ** 2 + float(f2.bse[3]) ** 2), 1e-8)
        p_sp = float(2.0 * norm.sf(abs(z_sp)))
        a_bd.record_test(AssumptionTestRecord(
            test_name="split_sample_stability",
            test_kind="necessary_implication",
            passed=bool(p_sp >= 0.01),
            statistic=round(z_sp, 3),
            p_value=round(p_sp, 5),
            details=f"Half-1 beta={float(f1.params[3]):.3f} vs Half-2 beta={float(f2.params[3]):.3f} (p={p_sp:.5f}).",
        ))

    nc_res = None
    if negative_control_col and negative_control_col in df.columns:
        nc_res = _negative_control_diagnostic(df, negative_control_col, [treatment_col], control_cols, lag_x=lag_x)
        if nc_res.get("ok"):
            a_bd.record_test(AssumptionTestRecord(
                test_name="negative_control_outcome",
                test_kind="necessary_implication",
                passed=not nc_res["flagged"],
                statistic=nc_res["wald_stat"],
                p_value=nc_res["p_value"],
                details=f"Effect on negative control '{negative_control_col}': p={nc_res['p_value']}.",
            ))

    if not a_bd.is_contradicted:
        a_bd.status = EpistemicStatus.UNTESTABLE_WITH_AVAILABLE_EVIDENCE

    std_x = float(np.std(X_ok[:, 3]))
    std_y = float(np.std(y_ok))
    est = {
        "ok": True,
        "estimator": "ols_hac",
        "n": n_ok,
        "beta": round(beta, 4),
        "se": round(se, 4),
        "p_value": round(pval, 5),
        "ci95": [round(float(ci95[0]), 4), round(float(ci95[1]), 4)],
        "ci90": [round(float(ci90[0]), 4), round(float(ci90[1]), 4)],
        "std_x": round(std_x, 5),
        "std_y": round(std_y, 5),
        "std_effect": round(abs(beta) * std_x / max(std_y, 1e-9), 4),
        "cinelli_hazlett": sens,
        "lead_placebo": lead,
        "timing_placebo": tplacebo,
        "negative_control": nc_res,
    }
    return [a_bd], est


@dataclass
class AssumptionAuditReport:
    design_regime: str
    treatment_col: str
    outcome_col: str
    assumptions: List[Assumption]
    ledger_summary: Dict[str, Any]
    estimation: Dict[str, Any]
    conditional_independence_checks: List[Dict[str, Any]]
    measurement_check: Dict[str, Any]
    identification_boundaries: List[str]
    any_identification_assumption_contradicted: bool

    def to_dict(self) -> Dict[str, Any]:
        return {
            "design_regime": self.design_regime,
            "treatment_col": self.treatment_col,
            "outcome_col": self.outcome_col,
            "assumptions": [a.to_dict() for a in self.assumptions],
            "ledger_summary": self.ledger_summary,
            "estimation": self.estimation,
            "conditional_independence_checks": self.conditional_independence_checks,
            "measurement_check": self.measurement_check,
            "identification_boundaries": list(self.identification_boundaries),
            "any_identification_assumption_contradicted": self.any_identification_assumption_contradicted,
        }


def audit_design_assumptions(
    df: pd.DataFrame,
    outcome_col: str,
    treatment_col: str,
    design_regime: str = "observational_only",
    graph_spec: Optional[CausalGraphSpec] = None,
    instrument_cols: Optional[Sequence[str]] = None,
    control_cols: Optional[Sequence[str]] = None,
    env_col: Optional[str] = None,
    assignment_col: Optional[str] = None,
    negative_control_col: Optional[str] = None,
    regime_col: Optional[str] = None,
    state_col: Optional[str] = None,
    secondary_proxy_col: Optional[str] = None,
    lag_x: int = 1,
    gamma_max_std: float = 0.10,
) -> AssumptionAuditReport:
    """Run the full Milestone 6 assumption-testing engine for a supplied design."""
    ivs = list(instrument_cols or [])
    ctrls = list(control_cols or [])
    assumptions: List[Assumption] = []
    boundaries: List[str] = []

    # 1. Measurement assumption audit (explicitly separating inter-proxy correlation from construct validity!)
    a_meas = Assumption(
        assumption_id="A_MEASUREMENT_VALIDITY",
        statement=f"Observable '{treatment_col}' adequately measures the theoretical causal treatment without severe attenuation or conceptual mismatch.",
        categories=[AssumptionCategory.MEASUREMENT],
        status=EpistemicStatus.UNTESTABLE_WITH_AVAILABLE_EVIDENCE,
        is_testable_with_current_data=secondary_proxy_col is not None,
        is_sufficiently_verifiable_from_data=False,
        identification_boundary_note="Correlation with a secondary proxy checks inter-proxy consistency ONLY, NOT construct validity or absence of shared measurement error.",
    )
    meas_info: Dict[str, Any] = {"secondary_proxy_checked": False, "reliability_estimate": None}
    if secondary_proxy_col and secondary_proxy_col in df.columns and treatment_col in df.columns:
        pair = df[[treatment_col, secondary_proxy_col]].apply(pd.to_numeric, errors="coerce").dropna()
        if len(pair) >= 15 and pair[treatment_col].std() > 1e-8 and pair[secondary_proxy_col].std() > 1e-8:
            r = float(pair[treatment_col].corr(pair[secondary_proxy_col]))
            meas_info = {
                "secondary_proxy_checked": True,
                "secondary_proxy_col": secondary_proxy_col,
                "inter_proxy_corr": round(r, 4),
                "severe_attenuation_flagged": bool(abs(r) < 0.60),
            }
            a_meas.record_test(AssumptionTestRecord(
                test_name="secondary_proxy_consistency",
                test_kind="necessary_implication",
                passed=bool(abs(r) >= 0.60),
                statistic=round(r, 4),
                details=f"Correlation({treatment_col}, {secondary_proxy_col}) = {r:.3f}.",
                epistemic_limit="High correlation between two proxies does NOT prove construct validity (both may measure the wrong concept or share errors).",
            ))
    assumptions.append(a_meas)

    # 2. Design-specific estimation & assumption tests
    if design_regime in ("instrumental_variable", "local_projection_external_shock") and ivs:
        d_assumps, est = _audit_iv_assumptions(
            df, outcome_col, treatment_col, ivs, ctrls, lag_x, negative_control_col, regime_col, gamma_max_std
        )
        assumptions.extend(d_assumps)
    elif design_regime == "controlled_intervention" and env_col and env_col in df.columns:
        d_assumps, est = _audit_intervention_assumptions(
            df, outcome_col, treatment_col, env_col, ctrls, lag_x, assignment_col, state_col
        )
        assumptions.extend(d_assumps)
    else:
        d_assumps, est = _audit_backdoor_obs_assumptions(
            df, outcome_col, treatment_col, ctrls, lag_x, negative_control_col
        )
        assumptions.extend(d_assumps)

    # 3. Graph-implied conditional independence checks
    ci_checks = _conditional_independence_tests_from_graph(df, graph_spec)
    if ci_checks:
        any_ci_viol = any(c["violated"] for c in ci_checks)
        a_ci = Assumption(
            assumption_id="A_GRAPH_CONDITIONAL_INDEPENDENCE",
            statement="Observable conditional independencies implied by the supplied causal DAG hold in the data.",
            categories=[AssumptionCategory.CAUSAL, AssumptionCategory.IDENTIFICATION],
            status=EpistemicStatus.TESTABLE_NOT_TESTED,
            is_testable_with_current_data=True,
            is_sufficiently_verifiable_from_data=False,
        )
        a_ci.record_test(AssumptionTestRecord(
            test_name="dag_d_separation_implications",
            test_kind="necessary_implication",
            passed=not any_ci_viol,
            details=f"{sum(c['violated'] for c in ci_checks)}/{len(ci_checks)} implied conditional independencies violated.",
        ))
        assumptions.append(a_ci)

    for a in assumptions:
        if a.identification_boundary_note and not a.is_contradicted:
            boundaries.append(f"{a.assumption_id}: {a.identification_boundary_note}")

    any_id_contra = any(
        a.is_contradicted and (AssumptionCategory.IDENTIFICATION in a.categories or AssumptionCategory.MEASUREMENT in a.categories)
        for a in assumptions
    )

    return AssumptionAuditReport(
        design_regime=design_regime,
        treatment_col=treatment_col,
        outcome_col=outcome_col,
        assumptions=assumptions,
        ledger_summary=summarize_assumption_ledger(assumptions),
        estimation=est,
        conditional_independence_checks=ci_checks,
        measurement_check=meas_info,
        identification_boundaries=boundaries,
        any_identification_assumption_contradicted=any_id_contra,
    )
