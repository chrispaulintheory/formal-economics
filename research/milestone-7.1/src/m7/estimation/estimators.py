"""Corrected Causal & Statistical Estimators with Explicit Timing & Calibrated Inference (Milestone 7 §§7, 11).

Key repairs over Milestone 6:
  1. NO blanket `.shift(1)` control lagging: aligns every control strictly according
     to `TimingSpec.control_shift(col)` (default = contemporaneous with treatment).
  2. NO blind injection of `y_l1, y_l2` into static/cross-sectional regressions:
     lagged outcomes are included ONLY when declared in `TimingSpec.outcome_lags`.
  3. Calibrated covariance & CIs:
       - Tests residual serial correlation (lag-1 autocorrelation / Ljung-Box) and checks
         `TimingSpec.is_time_series`.
       - Uses HC3 (OLS) or debiased HC1 (IV2SLS) on non-autocorrelated data, and
         Newey-West Bartlett HAC with Andrews/NW bandwidth when serial dependence is
         detected or declared, always using finite-sample Student-t critical values.
  4. Exact analytical quadratic Anderson-Rubin (AR) confidence sets for k_Z == 1
     (and adaptive dense grid for k_Z >= 2), plus BOTH conventional and robust F-stats.
  5. Uses ONLY `verified_instruments` from the identification certificate (never rejected IVs).
  6. Explicit `UNSUPPORTED_DESIGN` return when `TimingSpec` flags an unsupported dynamic estimand.
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
import statsmodels.api as sm
from linearmodels.iv import IV2SLS, IVLIML
from scipy.stats import chi2, norm, t as student_t

from ..identification.timing import (
    EstimandKind,
    TimingSpec,
    period_shift_series,
    resolve_time_index,
)


def _detect_serial_dependence(resid: np.ndarray, force_ts: bool = False) -> Tuple[bool, float, float, int]:
    """Detect residual AR(1) serial dependence to choose HC3 vs Newey-West HAC cleanly."""
    r = np.asarray(resid, dtype=float)
    r = r[np.isfinite(r)]
    n = len(r)
    if n < 15 or float(np.std(r)) < 1e-12:
        return bool(force_ts), 0.0, 1.0, 0
    r0 = r[:-1] - np.mean(r[:-1])
    r1 = r[1:] - np.mean(r[1:])
    denom = float(math.sqrt(max(1e-24, float(np.sum(r0 ** 2) * np.sum(r1 ** 2)))))
    rho1 = float(np.sum(r0 * r1) / denom)
    # Approximate Bartlett SE under white noise is 1/sqrt(n)
    z_stat = abs(rho1) * math.sqrt(n)
    p_val = float(2.0 * norm.sf(z_stat))
    use_hac = bool(force_ts or (abs(rho1) >= 0.12 and p_val < 0.05))
    if not use_hac:
        return False, rho1, p_val, 0
    # Newey-West (1994) automatic plug-in bandwidth floor(4 * (n/100)^(2/9))
    bw = max(1, min(int(math.floor(4.0 * ((n / 100.0) ** (2.0 / 9.0)))), max(1, n // 8)))
    return True, rho1, p_val, bw


def cinelli_hazlett_sensitivity(t_stat: float, df: int, alpha: float = 0.05) -> Dict[str, float]:
    """Cinelli & Hazlett (2020, JRSS-B) omitted-variable sensitivity metrics on the true regression."""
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
    df: Optional[int] = None,
) -> Dict[str, Any]:
    """Conley, Hansen & Rossi (2012, REStat) Plausibly Exogenous UCI bounds."""
    crit = float(student_t.ppf(1.0 - alpha / 2.0, df=max(1, df))) if df is not None else float(norm.ppf(1.0 - alpha / 2.0))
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
    lo = float(beta_iv) - shift - crit * float(se_iv)
    hi = float(beta_iv) + shift + crit * float(se_iv)
    breakdown_std = abs(float(beta_iv)) * pi_abs * (std_z / std_y)
    return {
        "ok": True,
        "gamma_max_std": round(float(gamma_max_std), 4),
        "uci_ci95": [round(lo, 4), round(hi, 4)],
        "excludes_zero_under_gamma_max": bool(lo > 0.0 or hi < 0.0),
        "breakdown_gamma_std": round(float(breakdown_std), 4),
        "note": f"Direct Z->Y violation >= {breakdown_std:.3f} SD(Y)/SD(Z) explains away beta_iv={beta_iv:.3f} to zero.",
    }


def anderson_rubin_confidence_set(
    y: np.ndarray,
    x: np.ndarray,
    Z: np.ndarray,
    exog: np.ndarray,
    alpha: float = 0.05,
    bandwidth: int = 0,
    n_grid: int = 301,
) -> Dict[str, Any]:
    """Weak-IV-robust Anderson-Rubin (AR) confidence set.

    For k_Z == 1: solves the EXACT analytical Fieller/AR quadratic inequality
      (g_y - b * g_x)^2 <= crit * (v_yy - 2 * b * v_yx + b^2 * v_xx)
    giving exact bounded intervals, unbounded sets, or two-ray complements with zero grid error!
    Uses finite-sample degrees-of-freedom adjustment n / (n - k) on the robust/HAC sandwich.
    """
    y = np.asarray(y, dtype=float)
    x = np.asarray(x, dtype=float)
    Z = np.asarray(Z, dtype=float)
    if Z.ndim == 1:
        Z = Z[:, None]
    exog = np.asarray(exog, dtype=float)
    n, k_z = Z.shape
    k_ex = exog.shape[1]
    k_tot = k_ex + k_z
    df_resid = n - k_tot
    if df_resid < 8:
        return {"ok": False, "reason": "insufficient_obs", "bounded": False, "ar_ci": None, "ar_p_zero": 1.0}

    W = np.column_stack([exog, Z])
    try:
        beta_rf = np.linalg.lstsq(W, y, rcond=None)[0]
        beta_fs = np.linalg.lstsq(W, x, rcond=None)[0]
    except np.linalg.LinAlgError:
        return {"ok": False, "reason": "singular_design", "bounded": False, "ar_ci": None, "ar_p_zero": 1.0}

    WtW_inv = np.linalg.pinv(W.T @ W)
    e_y = y - W @ beta_rf
    e_x = x - W @ beta_fs
    g_y = beta_rf[k_ex:]
    g_x = beta_fs[k_ex:]

    # Debiased HC1 (when bandwidth == 0) or Bartlett HAC (when bandwidth > 0)
    dof_scale = float(n) / float(max(1, df_resid))
    Wy = W * e_y[:, None]
    Wx = W * e_x[:, None]

    def _meat(A: np.ndarray, B: np.ndarray) -> np.ndarray:
        M = A.T @ B
        for lag in range(1, bandwidth + 1):
            w = 1.0 - lag / (bandwidth + 1.0)
            cross = A[lag:].T @ B[:-lag]
            M = M + w * (cross + cross.T)
        return dof_scale * M

    S_yy = _meat(Wy, Wy)
    S_xx = _meat(Wx, Wx)
    S_yx = _meat(Wy, Wx)
    V_yy = (WtW_inv @ S_yy @ WtW_inv)[k_ex:, k_ex:]
    V_xx = (WtW_inv @ S_xx @ WtW_inv)[k_ex:, k_ex:]
    V_yx = (WtW_inv @ S_yx @ WtW_inv)[k_ex:, k_ex:]

    # Use F-critical value k_z * F(k_z, df_resid) for better finite-sample calibration!
    from scipy.stats import f as f_dist
    crit = float(k_z * f_dist.ppf(1.0 - alpha, dfn=k_z, dfd=df_resid))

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
    p_zero = float(f_dist.sf(stat_zero / k_z, dfn=k_z, dfd=df_resid))

    # Exact closed-form quadratic solution when k_Z == 1!
    if k_z == 1:
        gy0, gx0 = float(g_y[0]), float(g_x[0])
        vyy, vxx, vyx = float(V_yy[0, 0]), float(V_xx[0, 0]), float(V_yx[0, 0])
        # Inequality: A*b^2 + B*b + C <= 0
        A = gx0 ** 2 - crit * vxx
        B = -2.0 * (gx0 * gy0 - crit * vyx)
        C = gy0 ** 2 - crit * vyy
        disc = B ** 2 - 4.0 * A * C
        if A > 1e-14:
            if disc < 0:
                return {
                    "ok": True,
                    "method": "exact_quadratic_ar",
                    "alpha": alpha,
                    "ar_p_zero": round(p_zero, 5),
                    "ar_stat_zero": round(stat_zero, 4),
                    "empty_set": True,
                    "bounded": True,
                    "disjoint": False,
                    "ar_ci": None,
                    "excludes_zero": True,
                }
            s_disc = math.sqrt(max(0.0, disc))
            r1 = (-B - s_disc) / (2.0 * A)
            r2 = (-B + s_disc) / (2.0 * A)
            lo, hi = min(r1, r2), max(r1, r2)
            return {
                "ok": True,
                "method": "exact_quadratic_ar",
                "alpha": alpha,
                "ar_p_zero": round(p_zero, 5),
                "ar_stat_zero": round(stat_zero, 4),
                "empty_set": False,
                "bounded": True,
                "disjoint": False,
                "ar_ci": [round(lo, 4), round(hi, 4)],
                "excludes_zero": bool((lo > 0.0 or hi < 0.0) and (p_zero < alpha)),
            }
        # A <= 0: either entire real line (disc <= 0) or disjoint two-ray complement (disc > 0)!
        return {
            "ok": True,
            "method": "exact_quadratic_ar",
            "alpha": alpha,
            "ar_p_zero": round(p_zero, 5),
            "ar_stat_zero": round(stat_zero, 4),
            "empty_set": False,
            "bounded": False,
            "disjoint": bool(disc > 0),
            "ar_ci": None,
            "excludes_zero": bool(p_zero < alpha),
            "note": "Unbounded Anderson-Rubin set (weak instrument identification).",
        }

    # k_Z >= 2: dense adaptive grid
    sy = float(np.std(y))
    sx = max(float(np.std(x)), 1e-8)
    scale = sy / sx
    pi_norm = float(np.linalg.norm(g_x))
    center = float(np.dot(g_x, g_y) / max(pi_norm ** 2, 1e-8))
    if not np.isfinite(center) or abs(center) > 20.0 * scale:
        center = 0.0
    radius = max(8.0 * scale, 4.0 * abs(center) + 2.5 * scale)
    grid = np.linspace(center - radius, center + radius, n_grid)
    stats = np.array([_ar_stat(float(b0)) for b0 in grid])
    in_set = stats <= crit
    if not np.any(in_set):
        return {
            "ok": True,
            "method": "grid_ar",
            "alpha": alpha,
            "ar_p_zero": round(p_zero, 5),
            "ar_stat_zero": round(stat_zero, 4),
            "empty_set": True,
            "bounded": True,
            "disjoint": False,
            "ar_ci": None,
            "excludes_zero": True,
            "note": "Empty AR set (overidentification/exclusion violation).",
        }
    touches_edge = bool(in_set[0] or in_set[-1])
    accepted = grid[in_set]
    lo, hi = float(accepted.min()), float(accepted.max())
    transitions = int(np.sum(np.abs(np.diff(in_set.astype(int)))))
    return {
        "ok": True,
        "method": "grid_ar",
        "alpha": alpha,
        "ar_p_zero": round(p_zero, 5),
        "ar_stat_zero": round(stat_zero, 4),
        "empty_set": False,
        "bounded": not touches_edge,
        "disjoint": transitions > 2,
        "ar_ci": [round(lo, 4), round(hi, 4)] if not touches_edge else None,
        "excludes_zero": bool((not touches_edge) and (lo > 0.0 or hi < 0.0) and (p_zero < alpha)),
    }


def tost_equivalence_test(
    beta: float,
    se: float,
    sesoi_raw: float,
    alpha: float = 0.05,
    df: Optional[int] = None,
    ar_ci90: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Two One-Sided Tests (TOST) against explicit raw-unit [-sesoi, +sesoi] with Student-t calibration."""
    se_safe = max(float(se), 1e-12)
    delta = abs(float(sesoi_raw))
    t_lo = (float(beta) - (-delta)) / se_safe
    t_hi = (delta - float(beta)) / se_safe
    if df is not None and df >= 2:
        p_lo = float(student_t.sf(t_lo, df=df))
        p_hi = float(student_t.sf(t_hi, df=df))
        crit_90 = float(student_t.ppf(1.0 - alpha, df=df))
    else:
        p_lo = float(norm.sf(t_lo))
        p_hi = float(norm.sf(t_hi))
        crit_90 = float(norm.ppf(1.0 - alpha))
    p_tost = max(p_lo, p_hi)
    ci90 = [round(float(beta) - crit_90 * se_safe, 4), round(float(beta) + crit_90 * se_safe, 4)]
    equiv_wald = bool(p_tost < alpha)

    ar_ok = True
    if ar_ci90 is not None and ar_ci90.get("ok"):
        if not ar_ci90.get("bounded") or ar_ci90.get("ar_ci") is None or ar_ci90.get("empty_set"):
            ar_ok = False
        else:
            alo, ahi = ar_ci90["ar_ci"]
            ar_ok = bool(alo > -delta and ahi < delta)

    return {
        "sesoi_raw": round(delta, 4),
        "alpha": alpha,
        "ci90_wald": ci90,
        "p_lower": round(p_lo, 5),
        "p_upper": round(p_hi, 5),
        "p_tost": round(p_tost, 5),
        "equivalent_wald": equiv_wald,
        "ar_bounded_within_sesoi": ar_ok,
        "practically_negligible_supported": bool(equiv_wald and ar_ok),
    }


def _temporal_meta_summary(time_info: Dict[str, Any], n_complete: int) -> Dict[str, Any]:
    return {
        "uses_period_index": bool(time_info.get("uses_period_index", False)),
        "time_index_col": time_info.get("time_index_col"),
        "sampling_frequency": time_info.get("sampling_frequency"),
        "period_step": int(time_info.get("period_step", 1)),
        "is_regular_grid": time_info.get("is_regular_grid"),
        "n_observed_periods": int(time_info.get("n_observed_periods", n_complete)),
        "missing_periods_count": int(time_info.get("missing_periods_count", 0)),
        "missing_period_fraction": float(time_info.get("missing_period_fraction", 0.0)),
        "n_complete_period_transitions": int(n_complete),
        "was_unsorted": bool(time_info.get("was_unsorted", False)),
    }


def _build_aligned_frame(
    df: pd.DataFrame,
    outcome_col: str,
    treatment_col: str,
    control_cols: Sequence[str],
    timing_spec: TimingSpec,
    instrument_cols: Sequence[str] = (),
    extra_cols: Optional[Dict[str, Tuple[str, int]]] = None,
) -> Tuple[Optional[pd.DataFrame], List[str], List[str], Dict[str, Any]]:
    """Build estimation DataFrame using exact period-aware lookup (Repair D: NO silent `.shift()` on row order!)."""
    time_info = resolve_time_index(df, timing_spec, control_cols=control_cols)
    if not time_info.get("ok"):
        return None, [], [], time_info

    src_df = time_info["sorted_df"]
    work = pd.DataFrame(index=src_df.index)
    work["y"] = pd.to_numeric(src_df[outcome_col], errors="coerce")
    work["x"] = period_shift_series(src_df[treatment_col], timing_spec.treatment_lag, time_info)
    work["const"] = 1.0
    exog_names: List[str] = ["const"]

    for lg in timing_spec.outcome_lags:
        cname = f"y_l{lg}"
        work[cname] = period_shift_series(src_df[outcome_col], lg, time_info)
        exog_names.append(cname)

    for lg in timing_spec.treatment_lags_controls:
        cname = f"x_l{lg}"
        work[cname] = period_shift_series(src_df[treatment_col], timing_spec.treatment_lag + lg, time_info)
        exog_names.append(cname)

    for cc in control_cols:
        if cc in src_df.columns and cc not in (outcome_col, treatment_col) and cc not in instrument_cols:
            shift_val = timing_spec.control_shift(cc)
            cn = f"c_{cc}"
            work[cn] = period_shift_series(src_df[cc], shift_val, time_info)
            exog_names.append(cn)

    z_names: List[str] = []
    for zc in instrument_cols:
        if zc in src_df.columns:
            zn = f"z_{zc}"
            work[zn] = period_shift_series(src_df[zc], timing_spec.treatment_lag, time_info)
            z_names.append(zn)

    if extra_cols:
        for alias, (col_name, sh) in extra_cols.items():
            if col_name in src_df.columns:
                work[alias] = period_shift_series(src_df[col_name], sh, time_info)

    return work.dropna(), exog_names, z_names, time_info


def estimate_backdoor_ols(
    df: pd.DataFrame,
    outcome_col: str,
    treatment_col: str,
    control_cols: Sequence[str],
    timing_spec: Optional[TimingSpec] = None,
    alpha: float = 0.05,
) -> Dict[str, Any]:
    """Backdoor OLS estimator honoring TimingSpec & EstimandSpec (Repair C).

    Supported estimands:
      - total_causal_effect / contemporaneous_impact: exact slope on X_{t - treatment_lag}
      - horizon_impulse_response (h >= 0): exact distributed-lag slope beta_h on X_{t-h}
      - cumulative_impulse_response (h0..h1): exact sum sum_{k=h0}^{h1} beta_k with HAC delta-method SE
    All unsupported/underspecified estimands are refused cleanly with `unsupported_design=True`.
    """
    ts = timing_spec or TimingSpec()
    tcheck = ts.validate_adjustment_set(control_cols, "observational_only")
    if tcheck["unsupported_design"]:
        return {
            "ok": False,
            "unsupported_design": True,
            "unsupported_reason": tcheck["unsupported_reason"],
            "estimator": "unsupported",
            "n": 0,
        }
    if not tcheck["valid"]:
        return {
            "ok": False,
            "timing_valid": False,
            "reason": "; ".join(tcheck["violations"]),
            "estimator": "ols_backdoor_rejected_timing",
            "n": 0,
        }

    espec = ts.resolved_estimand_spec(treatment_col, outcome_col)
    if espec.estimand_kind in (EstimandKind.HORIZON_IMPULSE_RESPONSE, EstimandKind.CUMULATIVE_IMPULSE_RESPONSE):
        return _estimate_distributed_lag_backdoor_ols(
            df=df,
            outcome_col=outcome_col,
            treatment_col=treatment_col,
            control_cols=control_cols,
            timing_spec=ts,
            tcheck=tcheck,
            alpha=alpha,
        )

    work, exog_names, _, time_info = _build_aligned_frame(df, outcome_col, treatment_col, control_cols, ts)
    if work is None:
        return {
            "ok": False,
            "unsupported_design": True,
            "unsupported_reason": time_info.get("unsupported_reason", "invalid_time_index"),
            "timing_valid": False,
            "estimator": "unsupported",
            "n": 0,
        }
    cols = ["x"] + exog_names
    n = len(work)
    if n < len(cols) + 10 or float(work["x"].std()) < 1e-10:
        return {"ok": False, "reason": "insufficient_obs_or_zero_variance", "estimator": "ols_backdoor", "n": n}

    # First fit OLS to check residual serial correlation
    ols_raw = sm.OLS(work["y"], work[cols]).fit()
    use_hac, rho1, p_ar1, bw = _detect_serial_dependence(ols_raw.resid.values, force_ts=ts.is_time_series)
    if use_hac:
        fit = sm.OLS(work["y"], work[cols]).fit(cov_type="HAC", cov_kwds={"maxlags": bw}, use_t=True)
        cov_label = f"HAC_bartlett_bw{bw}"
    else:
        fit = sm.OLS(work["y"], work[cols]).fit(cov_type="HC3", use_t=True)
        cov_label = "HC3"

    beta = float(fit.params["x"])
    se = float(fit.bse["x"])
    tval = float(fit.tvalues["x"])
    pval = float(fit.pvalues["x"])
    df_resid = int(fit.df_resid)
    t_95 = float(student_t.ppf(1.0 - alpha / 2.0, df=max(1, df_resid)))
    t_90 = float(student_t.ppf(1.0 - alpha, df=max(1, df_resid)))
    ci95 = [round(beta - t_95 * se, 4), round(beta + t_95 * se, 4)]
    ci90 = [round(beta - t_90 * se, 4), round(beta + t_90 * se, 4)]
    sens = cinelli_hazlett_sensitivity(tval, df_resid, alpha=alpha)

    return {
        "ok": True,
        "estimator": f"ols_backdoor_{cov_label}",
        "estimand_kind": espec.estimand_kind.value,
        "estimand_description": espec.describe(treatment_col, outcome_col),
        "cov_type": cov_label,
        "n": int(n),
        "df_resid": df_resid,
        "beta": round(beta, 4),
        "se": round(se, 4),
        "t_stat": round(tval, 4),
        "p_value": round(pval, 5),
        "ci95": ci95,
        "ci90": ci90,
        "std_x": round(float(work["x"].std()), 5),
        "std_y": round(float(work["y"].std()), 5),
        "residual_ar1": round(rho1, 4),
        "residual_ar1_p": round(p_ar1, 5),
        "resolved_control_shifts": tcheck["resolved_control_shifts"],
        "cinelli_hazlett": sens,
        "temporal_metadata": _temporal_meta_summary(time_info, n),
        "timing_valid": True,
        "unsupported_design": False,
    }


def _estimate_distributed_lag_backdoor_ols(
    df: pd.DataFrame,
    outcome_col: str,
    treatment_col: str,
    control_cols: Sequence[str],
    timing_spec: TimingSpec,
    tcheck: Dict[str, Any],
    alpha: float = 0.05,
) -> Dict[str, Any]:
    """Distributed-lag backdoor OLS for HORIZON_IMPULSE_RESPONSE and CUMULATIVE_IMPULSE_RESPONSE (Repair C + D)."""
    time_info = resolve_time_index(df, timing_spec, control_cols=control_cols)
    if not time_info.get("ok"):
        return {
            "ok": False,
            "unsupported_design": True,
            "unsupported_reason": time_info.get("unsupported_reason", "invalid_time_index"),
            "timing_valid": False,
            "estimator": "unsupported",
            "n": 0,
        }
    src_df = time_info["sorted_df"]
    espec = timing_spec.resolved_estimand_spec(treatment_col, outcome_col)
    h0 = int(espec.horizon_start)
    h1 = int(espec.horizon_end)
    max_lag = max([h1] + [int(l) for l in timing_spec.treatment_lags_controls])

    work = pd.DataFrame(index=src_df.index)
    work["y"] = pd.to_numeric(src_df[outcome_col], errors="coerce")
    work["const"] = 1.0
    x_lag_cols: List[str] = []
    for k in range(0, max_lag + 1):
        cname = f"x_h{k}"
        work[cname] = period_shift_series(src_df[treatment_col], k, time_info)
        x_lag_cols.append(cname)

    exog_names: List[str] = ["const"]
    for lg in timing_spec.outcome_lags:
        cn = f"y_l{lg}"
        work[cn] = period_shift_series(src_df[outcome_col], lg, time_info)
        exog_names.append(cn)
    for cc in control_cols:
        if cc in src_df.columns and cc not in (outcome_col, treatment_col):
            sh = timing_spec.control_shift(cc)
            cn = f"c_{cc}"
            work[cn] = period_shift_series(src_df[cc], sh, time_info)
            exog_names.append(cn)

    work = work.dropna()
    cols = x_lag_cols + exog_names
    n = len(work)
    if n < len(cols) + 12 or any(float(work[c].std()) < 1e-10 for c in x_lag_cols):
        return {
            "ok": False,
            "reason": "insufficient_obs_or_collinear_distributed_lags",
            "estimator": "ols_distributed_lag",
            "n": n,
        }

    ols_raw = sm.OLS(work["y"], work[cols]).fit()
    use_hac, rho1, p_ar1, bw = _detect_serial_dependence(ols_raw.resid.values, force_ts=True)
    fit = sm.OLS(work["y"], work[cols]).fit(cov_type="HAC", cov_kwds={"maxlags": max(1, bw)}, use_t=True)
    cov_label = f"HAC_bartlett_bw{max(1, bw)}"

    target_cols = [f"x_h{k}" for k in range(h0, h1 + 1)]
    c_vec = np.array([1.0 if c in target_cols else 0.0 for c in cols], dtype=float)
    params_vec = np.asarray(fit.params[cols].values, dtype=float)
    vcov = np.asarray(fit.cov_params().loc[cols, cols].values, dtype=float)

    beta = float(c_vec @ params_vec)
    var_comb = max(1e-16, float(c_vec @ vcov @ c_vec))
    se = math.sqrt(var_comb)
    df_resid = int(fit.df_resid)
    tval = beta / max(se, 1e-12)
    pval = float(2.0 * student_t.sf(abs(tval), df=max(1, df_resid)))
    t_95 = float(student_t.ppf(1.0 - alpha / 2.0, df=max(1, df_resid)))
    t_90 = float(student_t.ppf(1.0 - alpha, df=max(1, df_resid)))
    ci95 = [round(beta - t_95 * se, 4), round(beta + t_95 * se, 4)]
    ci90 = [round(beta - t_90 * se, 4), round(beta + t_90 * se, 4)]
    per_h = {f"h={k}": round(float(fit.params[f"x_h{k}"]), 4) for k in range(0, max_lag + 1)}
    sens = cinelli_hazlett_sensitivity(tval, df_resid, alpha=alpha)

    return {
        "ok": True,
        "estimator": f"ols_distributed_lag_{espec.estimand_kind.value}_{cov_label}",
        "estimand_kind": espec.estimand_kind.value,
        "estimand_description": espec.describe(treatment_col, outcome_col),
        "horizon_start": h0,
        "horizon_end": h1,
        "aggregation": espec.aggregation,
        "per_horizon_effects": per_h,
        "cov_type": cov_label,
        "n": int(n),
        "df_resid": df_resid,
        "beta": round(beta, 4),
        "se": round(se, 4),
        "t_stat": round(tval, 4),
        "p_value": round(pval, 5),
        "ci95": ci95,
        "ci90": ci90,
        "std_x": round(float(work["x_h0"].std()), 5),
        "std_y": round(float(work["y"].std()), 5),
        "residual_ar1": round(rho1, 4),
        "residual_ar1_p": round(p_ar1, 5),
        "resolved_control_shifts": tcheck["resolved_control_shifts"],
        "cinelli_hazlett": sens,
        "temporal_metadata": _temporal_meta_summary(time_info, n),
        "timing_valid": True,
        "unsupported_design": False,
    }


def estimate_iv_2sls_and_ar(
    df: pd.DataFrame,
    outcome_col: str,
    treatment_col: str,
    instrument_cols: Sequence[str],
    control_cols: Sequence[str],
    timing_spec: Optional[TimingSpec] = None,
    gamma_max_std: float = 0.10,
    alpha: float = 0.05,
    weak_f_threshold: float = 10.0,
) -> Dict[str, Any]:
    """Corrected IV 2SLS + LIML + Exact Anderson-Rubin estimator.

    Reports BOTH conventional and robust/HAC first-stage F statistics and NEVER
    contradicts identification solely because F < 10 (flags `weak_identification=True`).
    """
    ts = timing_spec or TimingSpec()
    tcheck = ts.validate_adjustment_set(control_cols, "instrumental_variable")
    if tcheck["unsupported_design"]:
        return {
            "ok": False,
            "unsupported_design": True,
            "unsupported_reason": tcheck["unsupported_reason"],
            "estimator": "unsupported",
            "n": 0,
        }
    if not tcheck["valid"]:
        return {
            "ok": False,
            "timing_valid": False,
            "reason": "; ".join(tcheck["violations"]),
            "estimator": "iv_2sls_rejected_timing",
            "n": 0,
        }

    work, exog_names, z_names, time_info = _build_aligned_frame(
        df, outcome_col, treatment_col, control_cols, ts, instrument_cols=instrument_cols
    )
    if work is None:
        return {
            "ok": False,
            "unsupported_design": True,
            "unsupported_reason": time_info.get("unsupported_reason", "invalid_time_index"),
            "timing_valid": False,
            "estimator": "unsupported",
            "n": 0,
        }
    n = len(work)
    if n < len(exog_names) + len(z_names) + 12 or not z_names:
        return {"ok": False, "reason": "insufficient_iv_observations", "estimator": "iv_2sls", "n": n}
    if any(float(work[zn].std()) < 1e-10 for zn in z_names) or float(work["x"].std()) < 1e-10:
        return {"ok": False, "reason": "degenerate_variance", "estimator": "iv_2sls", "n": n}

    # Check residual autocorrelation on unadjusted 2SLS residuals to select HC vs HAC
    iv_mod = IV2SLS(dependent=work["y"], exog=work[exog_names], endog=work[["x"]], instruments=work[z_names])
    res_unadj = iv_mod.fit(cov_type="unadjusted", debiased=True)
    use_hac, rho1, p_ar1, bw = _detect_serial_dependence(res_unadj.resids.values, force_ts=ts.is_time_series)

    if use_hac:
        iv_res = iv_mod.fit(cov_type="kernel", kernel="bartlett", bandwidth=bw, debiased=True)
        cov_label = f"HAC_bartlett_bw{bw}"
    else:
        iv_res = iv_mod.fit(cov_type="robust", debiased=True)
        cov_label = "HC1_debiased"

    # Conventional F (homoskedastic) vs Robust/HAC F (explicitly distinguished — Directive §18!)
    f_conv = float(res_unadj.first_stage.diagnostics.loc["x", "f.stat"])
    f_conv_p = float(res_unadj.first_stage.diagnostics.loc["x", "f.pval"])
    f_rob = float(iv_res.first_stage.diagnostics.loc["x", "f.stat"])
    f_rob_p = float(iv_res.first_stage.diagnostics.loc["x", "f.pval"])
    fs_r2 = float(iv_res.first_stage.diagnostics.loc["x", "partial.rsquared"])

    beta_iv = float(iv_res.params["x"])
    se_iv = float(iv_res.std_errors["x"])
    df_resid = int(iv_res.df_resid)
    t_95 = float(student_t.ppf(1.0 - alpha / 2.0, df=max(1, df_resid)))
    t_90 = float(student_t.ppf(1.0 - alpha, df=max(1, df_resid)))
    p_iv = float(2.0 * student_t.sf(abs(beta_iv / max(se_iv, 1e-12)), df=max(1, df_resid)))
    ci95 = [round(beta_iv - t_95 * se_iv, 4), round(beta_iv + t_95 * se_iv, 4)]
    ci90 = [round(beta_iv - t_90 * se_iv, 4), round(beta_iv + t_90 * se_iv, 4)]

    # LIML cross-check (more robust under many/weak instruments)
    beta_liml = None
    try:
        liml_res = IVLIML(dependent=work["y"], exog=work[exog_names], endog=work[["x"]], instruments=work[z_names]).fit(
            cov_type="kernel" if use_hac else "robust",
            **({"kernel": "bartlett", "bandwidth": bw, "debiased": True} if use_hac else {"debiased": True}),
        )
        beta_liml = round(float(liml_res.params["x"]), 4)
    except Exception:
        pass

    # Exact weak-IV-robust Anderson-Rubin sets
    ar95 = anderson_rubin_confidence_set(
        work["y"].values, work["x"].values, work[z_names].values, work[exog_names].values, alpha=alpha, bandwidth=bw
    )
    ar90 = anderson_rubin_confidence_set(
        work["y"].values, work["x"].values, work[z_names].values, work[exog_names].values, alpha=2.0 * alpha, bandwidth=bw
    )

    weak_id = bool(f_rob < weak_f_threshold or f_rob_p >= 0.05)

    # Conley-Hansen-Rossi bounds
    fs_ols = sm.OLS(work["x"], work[exog_names + [z_names[0]]]).fit()
    pi_fs = float(fs_ols.params[z_names[0]])
    chr_bounds = conley_hansen_rossi_bounds(
        beta_iv=beta_iv,
        se_iv=se_iv,
        first_stage_pi=pi_fs,
        std_z=float(work[z_names[0]].std()),
        std_y=float(work["y"].std()),
        gamma_max_std=gamma_max_std,
        alpha=alpha,
        df=df_resid,
    )

    # Overidentification (when >= 2 instruments)
    overid_info: Dict[str, Any] = {"applicable": False}
    if len(z_names) >= 2:
        try:
            ov = iv_res.wooldridge_overid
            j_stat, j_p = float(ov.stat), float(ov.pval)
            ov_name = "wooldridge_overid"
        except Exception:
            try:
                ov = iv_res.sargan
                j_stat, j_p = float(ov.stat), float(ov.pval)
                ov_name = "sargan"
            except Exception:
                j_stat, j_p, ov_name = 0.0, 1.0, "unavailable"
        overid_info = {
            "applicable": True,
            "test_name": ov_name,
            "stat": round(j_stat, 4),
            "p_value": round(j_p, 5),
        }

    return {
        "ok": True,
        "estimator": f"iv_2sls_{cov_label}",
        "cov_type": cov_label,
        "n": int(n),
        "df_resid": df_resid,
        "beta": round(beta_iv, 4),
        "beta_liml": beta_liml,
        "se": round(se_iv, 4),
        "p_value": round(p_iv, 5),
        "ci95": ci95,
        "ci90": ci90,
        "std_x": round(float(work["x"].std()), 5),
        "std_y": round(float(work["y"].std()), 5),
        "first_stage_f_conv": round(f_conv, 3),
        "first_stage_p_conv": round(f_conv_p, 5),
        "first_stage_f_robust": round(f_rob, 3),
        "first_stage_p_robust": round(f_rob_p, 5),
        "first_stage_partial_r2": round(fs_r2, 4),
        "weak_identification": weak_id,
        "ar_ci95": ar95,
        "ar_ci90": ar90,
        "overidentification": overid_info,
        "conley_hansen_rossi": chr_bounds,
        "residual_ar1": round(rho1, 4),
        "residual_ar1_p": round(p_ar1, 5),
        "resolved_control_shifts": tcheck["resolved_control_shifts"],
        "temporal_metadata": _temporal_meta_summary(time_info, n),
        "timing_valid": True,
        "unsupported_design": False,
        "_work_frame": work,
        "_exog_names": exog_names,
        "_z_names": z_names,
        "_bandwidth": bw,
    }


def estimate_intervention_ols(
    df: pd.DataFrame,
    outcome_col: str,
    treatment_col: str,
    env_col: str,
    control_cols: Sequence[str],
    timing_spec: Optional[TimingSpec] = None,
    assignment_col: Optional[str] = None,
    state_col: Optional[str] = None,
    alpha: float = 0.05,
) -> Dict[str, Any]:
    """Corrected controlled-intervention estimator using explicit contemporaneous/declared TimingSpec."""
    ts = timing_spec or TimingSpec()
    tcheck = ts.validate_adjustment_set(control_cols, "controlled_intervention")
    if tcheck["unsupported_design"]:
        return {
            "ok": False,
            "unsupported_design": True,
            "unsupported_reason": tcheck["unsupported_reason"],
            "estimator": "unsupported",
            "n": 0,
        }
    if not tcheck["valid"]:
        return {
            "ok": False,
            "timing_valid": False,
            "reason": "; ".join(tcheck["violations"]),
            "estimator": "intervention_ols_rejected_timing",
            "n": 0,
        }

    extra: Dict[str, Tuple[str, int]] = {
        "env": (env_col, ts.treatment_lag),
        "env_y": (env_col, 0),
    }
    if assignment_col and assignment_col in df.columns:
        extra["assign"] = (assignment_col, ts.treatment_lag)
    if state_col and state_col in df.columns:
        extra["state"] = (state_col, ts.treatment_lag)

    work, exog_names, _, time_info = _build_aligned_frame(df, outcome_col, treatment_col, control_cols, ts, extra_cols=extra)
    if work is None:
        return {
            "ok": False,
            "unsupported_design": True,
            "unsupported_reason": time_info.get("unsupported_reason", "invalid_time_index"),
            "timing_valid": False,
            "estimator": "unsupported",
            "n": 0,
        }
    work = work[work["env"] == work["env_y"]].dropna()
    obs = work[work["env"] == 0]
    itv = work[work["env"] == 1]
    cols = ["x"] + exog_names
    if len(obs) < len(cols) + 6 or len(itv) < len(cols) + 6:
        return {"ok": False, "reason": "insufficient_env_observations", "estimator": "intervention_ols", "n": int(len(itv))}

    raw_int = sm.OLS(itv["y"], itv[cols]).fit()
    use_hac, rho1, p_ar1, bw = _detect_serial_dependence(raw_int.resid.values, force_ts=ts.is_time_series)
    if use_hac:
        fit_int = sm.OLS(itv["y"], itv[cols]).fit(cov_type="HAC", cov_kwds={"maxlags": bw}, use_t=True)
        fit_obs = sm.OLS(obs["y"], obs[cols]).fit(cov_type="HAC", cov_kwds={"maxlags": bw}, use_t=True)
        cov_label = f"HAC_bartlett_bw{bw}"
    else:
        fit_int = sm.OLS(itv["y"], itv[cols]).fit(cov_type="HC3", use_t=True)
        fit_obs = sm.OLS(obs["y"], obs[cols]).fit(cov_type="HC3", use_t=True)
        cov_label = "HC3"

    b_int, se_int, p_int = float(fit_int.params["x"]), float(fit_int.bse["x"]), float(fit_int.pvalues["x"])
    b_obs, se_obs, p_obs = float(fit_obs.params["x"]), float(fit_obs.bse["x"]), float(fit_obs.pvalues["x"])
    df_resid = int(fit_int.df_resid)
    t_95 = float(student_t.ppf(1.0 - alpha / 2.0, df=max(1, df_resid)))
    t_90 = float(student_t.ppf(1.0 - alpha, df=max(1, df_resid)))
    ci95 = [round(b_int - t_95 * se_int, 4), round(b_int + t_95 * se_int, 4)]
    ci90 = [round(b_int - t_90 * se_int, 4), round(b_int + t_90 * se_int, 4)]

    return {
        "ok": True,
        "estimator": f"intervention_ols_{cov_label}",
        "cov_type": cov_label,
        "n": int(len(itv)),
        "n_obs": int(len(obs)),
        "n_int": int(len(itv)),
        "df_resid": df_resid,
        "beta": round(b_int, 4),
        "se": round(se_int, 4),
        "p_value": round(p_int, 5),
        "ci95": ci95,
        "ci90": ci90,
        "beta_obs": round(b_obs, 4),
        "se_obs": round(se_obs, 4),
        "p_obs": round(p_obs, 5),
        "std_x": round(float(itv["x"].std()), 5),
        "std_y": round(float(itv["y"].std()), 5),
        "residual_ar1": round(rho1, 4),
        "residual_ar1_p": round(p_ar1, 5),
        "resolved_control_shifts": tcheck["resolved_control_shifts"],
        "temporal_metadata": _temporal_meta_summary(time_info, len(itv)),
        "timing_valid": True,
        "unsupported_design": False,
        "_obs_frame": obs,
        "_itv_frame": itv,
        "_exog_names": exog_names,
        "_bandwidth": bw,
    }
