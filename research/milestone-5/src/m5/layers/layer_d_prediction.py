"""Layer D: Predictive Evaluation (Milestone 5 §7, §8, §11).

Evaluates strictly ex-ante out-of-sample forecasting improvement over an autoregressive
baseline AR(2) using the Clark-West (2007) MSPE-adjusted test for nested models,
and runs ARMA-relative residual diagnostics (Ljung-Box, McLeod-Li, rolling-mean break)
to detect unmodeled residual structure without confusing white noise for a missing mechanism.

CRITICAL INVARIANT:
  Layer D NEVER outputs a causal verdict. Predictive support stays strictly predictive.
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.stats import f as f_dist, norm, t as student_t
from statsmodels.stats.diagnostic import acorr_ljungbox

from ..ontology import IdentificationVerdict, StructuredVerdict


def clark_west_test(
    actual: np.ndarray,
    pred_restricted: np.ndarray,
    pred_unrestricted: np.ndarray,
    horizon: int = 1,
) -> Dict[str, Any]:
    """Clark & West (2007, J. Econometrics) MSPE-adjusted test for equal predictive accuracy
    of nested models. H0: restricted model (AR baseline) is true; H1: unrestricted model
    (adding candidate driver) has strictly lower MSPE (one-sided upper-tail test on f_t).
    """
    y = np.asarray(actual, dtype=float)
    y0 = np.asarray(pred_restricted, dtype=float)
    y1 = np.asarray(pred_unrestricted, dtype=float)
    ok = np.isfinite(y) & np.isfinite(y0) & np.isfinite(y1)
    y, y0, y1 = y[ok], y0[ok], y1[ok]
    n = len(y)
    if n < 10:
        return {"cw_stat": None, "p_onesided": 1.0, "n": n, "rmse_base": None, "rmse_cand": None, "gain_pct": 0.0}

    e0 = y - y0
    e1 = y - y1
    rmse0 = float(np.sqrt(np.mean(e0 ** 2)))
    rmse1 = float(np.sqrt(np.mean(e1 ** 2)))
    gain_pct = 100.0 * (rmse0 - rmse1) / max(rmse0, 1e-9)

    f_vec = e0 ** 2 - (e1 ** 2 - (y0 - y1) ** 2)
    f_bar = float(np.mean(f_vec))
    fc = f_vec - f_bar
    L = max(0, int(horizon) - 1)
    lrv = float(np.dot(fc, fc) / n)
    for k in range(1, min(L + 1, n - 1)):
        w = 1.0 - k / (L + 1.0)
        lrv += 2.0 * w * float(np.dot(fc[k:], fc[:-k]) / n)
    lrv = max(lrv, 1e-12)
    se = math.sqrt(lrv / n)
    cw_stat = f_bar / se
    p_one = float(1.0 - norm.cdf(cw_stat))
    return {
        "cw_stat": round(cw_stat, 4),
        "p_onesided": round(p_one, 5),
        "n": int(n),
        "rmse_base": round(rmse0, 4),
        "rmse_cand": round(rmse1, 4),
        "gain_pct": round(gain_pct, 3),
    }


def _expanding_oos_predictions(
    y: np.ndarray,
    X_base: np.ndarray,
    X_cand: np.ndarray,
    min_train: int = 40,
    ridge: float = 1e-4,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Strictly causal expanding-window 1-step OOS predictions for base vs candidate linear models."""
    n = len(y)
    valid = np.isfinite(y) & np.all(np.isfinite(X_base), axis=1) & np.all(np.isfinite(X_cand), axis=1)
    idx_valid = np.where(valid)[0]
    if len(idx_valid) < min_train + 10:
        return np.array([]), np.array([]), np.array([])

    # Use first 60% (at least min_train) as initial training window; evaluate on remainder
    start_pos = max(min_train, int(0.55 * len(idx_valid)))
    if len(idx_valid) - start_pos < 12:
        start_pos = max(20, len(idx_valid) - 15)

    y_act, y_hat0, y_hat1 = [], [], []
    k0 = X_base.shape[1]
    k1 = X_cand.shape[1]
    eye0 = ridge * np.eye(k0); eye0[0, 0] = 0.0
    eye1 = ridge * np.eye(k1); eye1[0, 0] = 0.0

    for pos in range(start_pos, len(idx_valid)):
        tr = idx_valid[:pos]
        te = idx_valid[pos]
        b0 = np.linalg.solve(X_base[tr].T @ X_base[tr] + eye0, X_base[tr].T @ y[tr])
        b1 = np.linalg.solve(X_cand[tr].T @ X_cand[tr] + eye1, X_cand[tr].T @ y[tr])
        y_act.append(y[te])
        y_hat0.append(float(X_base[te] @ b0))
        y_hat1.append(float(X_cand[te] @ b1))
    return np.asarray(y_act), np.asarray(y_hat0), np.asarray(y_hat1)


def andrews_sup_wald_break_test(y: np.ndarray, X: np.ndarray, trim: float = 0.15) -> Dict[str, Any]:
    """Andrews (1993, Econometrica) Sup-Wald test for a structural break at an unknown date
    in linear regression y = X beta + eps (e.g., AR(2) intercept + lag slopes).

    Uses Andrews (1993) Table 1 asymptotic critical values for trim=0.15, q=X.shape[1] parameters:
      q=1: 5%=8.85, 1%=12.35, 0.25%=15.5
      q=2: 5%=11.79, 1%=15.51, 0.25%=18.8
      q=3: 5%=14.15, 1%=18.07, 0.25%=21.5
      q=4: 5%=16.45, 1%=20.71, 0.25%=24.2
    Calibrated strictly for stationary null (AR(2)/white noise) -> detects hidden regime shifts!
    """
    ok = np.isfinite(y) & np.all(np.isfinite(X), axis=1)
    yv, Xv = y[ok], X[ok]
    n, k = Xv.shape
    lo = max(k + 8, int(math.floor(trim * n)))
    hi = min(n - k - 8, int(math.ceil((1.0 - trim) * n)))
    if hi <= lo:
        return {"sup_wald": 0.0, "critical_0025": 99.0, "break_detected": False, "break_index": None}

    # Full-sample restricted SSR
    b_all, *_ = np.linalg.lstsq(Xv, yv, rcond=None)
    ssr_r = float(np.sum((yv - Xv @ b_all) ** 2))
    best_w = 0.0
    best_idx = lo
    for tau in range(lo, hi + 1):
        X1, y1 = Xv[:tau], yv[:tau]
        X2, y2 = Xv[tau:], yv[tau:]
        b1, *_ = np.linalg.lstsq(X1, y1, rcond=None)
        b2, *_ = np.linalg.lstsq(X2, y2, rcond=None)
        ssr_u = float(np.sum((y1 - X1 @ b1) ** 2) + np.sum((y2 - X2 @ b2) ** 2))
        sigma2 = max(ssr_u / max(1, n - 2 * k), 1e-12)
        w = max(0.0, (ssr_r - ssr_u) / sigma2)
        if w > best_w:
            best_w = w
            best_idx = tau

    # Andrews (1993) conservative 0.25% critical value (matches our Bonferroni family alpha=0.0025!)
    crit_map = {1: 15.5, 2: 18.8, 3: 21.5, 4: 24.2, 5: 26.8}
    crit = crit_map.get(k, 21.5 + 2.6 * max(0, k - 3))
    return {
        "sup_wald": round(best_w, 4),
        "critical_0025": crit,
        "break_detected": bool(best_w > crit),
        "break_index": int(best_idx),
    }


def diagnose_residual_structure(
    resid: np.ndarray,
    y_series: Optional[np.ndarray] = None,
    X_design: Optional[np.ndarray] = None,
) -> Dict[str, Any]:
    """Distinguish structured unexplained dynamics (missing mechanism) from stationary white noise.

    Fixes Milestone 4's OOS R^2 < 0.45 bug (which labeled pure white noise as MODEL_INADEQUATE 16/16):
    Tests FIVE orthogonal signatures of unmodeled structure:
      1. Linear serial correlation: Ljung-Box Q(4) and Q(8)
      2. Nonlinear / volatility / regime clustering: McLeod-Li Ljung-Box on squared residuals r_t^2
      3. Persistent regime / mean shift: 4-block ANOVA F-test across chronological quartiles of r_t
      4. Variance regime break: 4-block Brown-Forsythe test on |r_t - med| across chronological quartiles
      5. Andrews (1993) Sup-Wald unknown-date parameter/regime break test on the AR(2) equation
    Under stationary i.i.d. white noise OR stationary AR(1) null, ALL FIVE tests remain calibrated!
    """
    r = np.asarray(resid, dtype=float)
    r = r[np.isfinite(r)]
    n = len(r)
    if n < 24:
        return {"structured_misspecification": False, "reason": "insufficient_residuals", "n": n}

    # 1. Ljung-Box on residuals (linear autocorrelation beyond AR(2))
    lb = acorr_ljungbox(r, lags=[4, 8], return_df=True)
    lb_p4 = float(lb["lb_pvalue"].iloc[0])
    lb_p8 = float(lb["lb_pvalue"].iloc[1])

    # 2. McLeod-Li test on squared residuals (ARCH / regime bursts / hidden nonlinear threshold)
    r2 = (r - np.mean(r)) ** 2
    lb2 = acorr_ljungbox(r2, lags=[4, 8], return_df=True)
    ml_p4 = float(lb2["lb_pvalue"].iloc[0])
    ml_p8 = float(lb2["lb_pvalue"].iloc[1])

    # 3. 4-block chronological mean-shift ANOVA F-test (detects hidden level / regime shift!)
    blocks = np.array_split(r, 4)
    grand = float(np.mean(r))
    ss_between = sum(len(b) * (float(np.mean(b)) - grand) ** 2 for b in blocks)
    ss_within = sum(float(np.sum((b - np.mean(b)) ** 2)) for b in blocks)
    df1, df2 = 3, max(1, n - 4)
    f_mean = (ss_between / df1) / max(ss_within / df2, 1e-12)
    p_mean_break = float(f_dist.sf(f_mean, df1, df2))

    # 4. 4-block Brown-Forsythe variance-shift test on |r - block_median|
    abs_dev = [np.abs(b - np.median(b)) for b in blocks]
    all_ad = np.concatenate(abs_dev)
    g_ad = float(np.mean(all_ad))
    ss_b_v = sum(len(b) * (float(np.mean(b)) - g_ad) ** 2 for b in abs_dev)
    ss_w_v = sum(float(np.sum((b - np.mean(b)) ** 2)) for b in abs_dev)
    f_var = (ss_b_v / df1) / max(ss_w_v / df2, 1e-12)
    p_var_break = float(f_dist.sf(f_var, df1, df2))

    # 5. Andrews (1993) Sup-Wald unknown-date structural break test (when y & X supplied)
    sup_w = {"sup_wald": 0.0, "critical_0025": 21.5, "break_detected": False, "break_index": None}
    if y_series is not None and X_design is not None:
        sup_w = andrews_sup_wald_break_test(y_series, X_design, trim=0.15)

    p_family = [min(lb_p4, lb_p8), min(ml_p4, ml_p8), p_mean_break, p_var_break]
    p_min_raw = min(p_family)
    n_sig_01 = sum(p < 0.01 for p in p_family)
    structured = (p_min_raw < 0.0025) or (n_sig_01 >= 2) or bool(sup_w["break_detected"])

    triggers = []
    if min(lb_p4, lb_p8) < 0.01:
        triggers.append(f"residual_autocorrelation (LB p={min(lb_p4, lb_p8):.4f})")
    if min(ml_p4, ml_p8) < 0.01:
        triggers.append(f"squared_residual_clustering (McLeod-Li p={min(ml_p4, ml_p8):.4f})")
    if p_mean_break < 0.01:
        triggers.append(f"chronological_mean_regime_break (F={f_mean:.2f}, p={p_mean_break:.4f})")
    if p_var_break < 0.01:
        triggers.append(f"chronological_variance_break (F={f_var:.2f}, p={p_var_break:.4f})")
    if sup_w["break_detected"]:
        triggers.append(f"andrews_sup_wald_structural_break (W={sup_w['sup_wald']:.2f} > {sup_w['critical_0025']})")

    return {
        "n": int(n),
        "resid_std": round(float(np.std(r)), 4),
        "ljung_box_p4": round(lb_p4, 5),
        "ljung_box_p8": round(lb_p8, 5),
        "mcleod_li_p4": round(ml_p4, 5),
        "mcleod_li_p8": round(ml_p8, 5),
        "mean_break_p": round(p_mean_break, 5),
        "var_break_p": round(p_var_break, 5),
        "andrews_sup_wald": sup_w,
        "structured_misspecification": bool(structured),
        "triggers": triggers,
    }


def evaluate_prediction(
    df: pd.DataFrame,
    treatment_col: str,
    outcome_col: str = "pi_cpi",
    lags: Tuple[int, ...] = (1, 2),
    include_contemporaneous: bool = False,
    control_cols: Optional[List[str]] = None,
    alpha: float = 0.05,
    min_gain_pct: float = 1.5,
) -> StructuredVerdict:
    """Layer D: Strictly out-of-sample predictive evaluation of treatment_col for outcome_col.

    NEVER promotes predictive improvement into causal identification.
    """
    claim = f"Observing {treatment_col} (lags={lags}, contemp={include_contemporaneous}) improves strictly out-of-sample 1-step forecasts of {outcome_col} over AR(2)."
    work = df.copy()
    y = pd.to_numeric(work[outcome_col], errors="coerce").values.astype(float)
    n = len(y)

    # Base design: [1, y_{t-1}, y_{t-2}, optional controls_{t-1}]
    base_cols = [np.ones(n), pd.Series(y).shift(1).values, pd.Series(y).shift(2).values]
    for cc in (control_cols or []):
        if cc in work.columns and cc != treatment_col:
            base_cols.append(pd.to_numeric(work[cc], errors="coerce").shift(1).values)
    X_base = np.column_stack(base_cols)

    # Candidate design: base + lagged (and optionally contemporaneous) treatment_col
    x_ser = pd.to_numeric(work[treatment_col], errors="coerce")
    extra_cols = []
    if include_contemporaneous:
        extra_cols.append(x_ser.values)
    for lg in lags:
        extra_cols.append(x_ser.shift(lg).values)
    X_cand = np.column_stack(base_cols + extra_cols)

    y_act, y_hat0, y_hat1 = _expanding_oos_predictions(y, X_base, X_cand)
    cw = clark_west_test(y_act, y_hat0, y_hat1, horizon=1)

    # Full-sample in-sample OLS residual diagnostics for candidate & AR(2) baseline
    valid = np.isfinite(y) & np.all(np.isfinite(X_cand), axis=1)
    if np.sum(valid) >= 24:
        ols_cand = sm.OLS(y[valid], X_cand[valid]).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
        resid_diag = diagnose_residual_structure(ols_cand.resid)
        # Joint Wald test of candidate lags in-sample (diagnostic only)
        k_base = X_base.shape[1]
        k_extra = len(extra_cols)
        R = np.zeros((k_extra, X_cand.shape[1]))
        for j in range(k_extra):
            R[j, k_base + j] = 1.0
        wald = ols_cand.wald_test(R, scalar=True)
        in_sample_wald_p = float(wald.pvalue)
        sum_beta = float(np.sum(ols_cand.params[k_base:]))
        # Standard error of sum of treatment lags
        cov_sub = ols_cand.cov_params()[k_base:, k_base:]
        se_sum = float(math.sqrt(max(1e-12, float(np.sum(cov_sub)))))
    else:
        resid_diag = {"structured_misspecification": False, "n": int(np.sum(valid))}
        in_sample_wald_p = 1.0
        sum_beta, se_sum = 0.0, float("nan")

    # Decide Layer D verdict strictly on out-of-sample predictive performance
    supported = (
        cw["n"] >= 12
        and cw["p_onesided"] < alpha
        and cw["gain_pct"] >= min_gain_pct
    )

    if cw["n"] < 12:
        verdict = IdentificationVerdict.INSUFFICIENT_EVIDENCE
    elif supported:
        verdict = IdentificationVerdict.PREDICTIVE_RELATIONSHIP_SUPPORTED
    else:
        verdict = IdentificationVerdict.PREDICTIVE_RELATIONSHIP_NOT_SUPPORTED

    return StructuredVerdict(
        layer="D_Prediction",
        verdict=verdict,
        claim=claim,
        evidence={
            "clark_west": cw,
            "in_sample_hac_wald_p": round(in_sample_wald_p, 5),
            "in_sample_sum_beta": round(sum_beta, 4),
            "in_sample_se_sum_beta": round(se_sum, 4) if np.isfinite(se_sum) else None,
            "residual_diagnostics": resid_diag,
            "practical_gain_threshold_pct": min_gain_pct,
        },
        assumptions_required=[
            "Strictly ex-ante expanding-window estimation (zero future leakage).",
            "Stationary or slowly evolving forecasting relationship within evaluation window.",
        ],
        uncertainty={
            "n_oos": cw["n"],
            "cw_p_onesided": cw["p_onesided"],
            "oos_rmse_gain_pct": cw["gain_pct"],
        },
        alternatives_considered=["AR(2) autoregressive baseline (plus lagged controls if specified)"],
        limits_of_conclusion=[
            "LAYER D BOUNDARY: Out-of-sample predictive support establishes statistical forecasting value ONLY.",
            "It does NOT establish causal direction, rule out unobserved confounding, or guarantee stability under intervention.",
        ],
        what_would_resolve=[
            "Pass to Layer E (Causal Identification) with an explicit causal graph and identifying variation (intervention, IV, or invariance shift).",
        ],
    )
