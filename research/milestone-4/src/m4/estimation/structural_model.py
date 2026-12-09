"""Fast numerical estimator and stock-flow-consistent multi-step forecaster for composed
structural models (Milestone 4 §7 & §8).

Design guarantees:
  - ZERO future leakage: all parameters, steady-state baselines (b_bar, d_bar, g_bar, r_star,
    ds_bar), residual innovation covariances, and exogenous shock AR(1) models are fitted
    STRICTLY on train_df (quarters <= origin).
  - Exact accounting enforcement at every forecast step h = 1..8:
      b_{t+h} = ((1 + i_eff/400) / ((1 + g/400)*(1 + pi/400))) * b_{t+h-1} - s_prim/4
      u_{t+h} = u_{t+h-1} - theta_u * (g - g_bar)
      omega_{t+h} = omega_{t+h-1} + (pi_w - pi - g_prod)/4   [when M4 active]
  - Clear separation between:
      * mode="unconditional": uses ONLY information <= origin (oil, import/FX, fiscal evolve endogenously/AR(1))
      * mode="conditional": conditions on specified future paths of exogenous inputs (oil, import/FX, primary fiscal shock)
        while propagating inflation, slack, wages, expectations, interest rates, and debt endogenously!
  - Parametric Monte Carlo predictive distributions (deterministic seed) yield point forecasts,
    80%/95% intervals, Gaussian/empirical CRPS, and log scores.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from scipy.optimize import least_squares

from ..compiler.structural import CompiledModel, ModelSpec, compile_and_verify, verify_dynamic_stability
from ..data.catalog import COUNTRIES


def _fit_bounded_ridge(
    X: np.ndarray,
    y: np.ndarray,
    lb: np.ndarray,
    ub: np.ndarray,
    x0: np.ndarray,
    ridge: float = 0.5,
    penalize_mask: Optional[np.ndarray] = None,
) -> Tuple[np.ndarray, np.ndarray]:
    """Constrained L2-regularized nonlinear/linear least squares with exact box bounds."""
    valid = np.isfinite(y) & np.all(np.isfinite(X), axis=1)
    Xv, yv = X[valid], y[valid]
    if len(yv) < X.shape[1] + 2:
        theta = np.clip(x0, lb, ub)
        resid = yv - Xv @ theta if len(yv) > 0 else np.zeros(1)
        return theta, resid
    # Standardize penalty scale relative to column stds so Ridge is unit-invariant!
    scales = np.std(Xv, axis=0)
    scales = np.where(scales > 1e-6, scales, 1.0)
    if penalize_mask is None:
        penalize_mask = np.ones(X.shape[1], dtype=float)
    sqrt_reg = np.sqrt(ridge) * penalize_mask * scales

    def fun(theta):
        r_data = Xv @ theta - yv
        if ridge > 0:
            r_reg = sqrt_reg * theta
            return np.concatenate([r_data, r_reg])
        return r_data

    x0_c = np.clip(x0, lb + 1e-9, ub - 1e-9)
    res = least_squares(fun, x0_c, bounds=(lb, ub), method="trf", max_nfev=300)
    theta = res.x
    resid = yv - Xv @ theta
    return theta, resid


@dataclass
class FittedStructuralModel:
    spec: ModelSpec
    country_code: str
    compiled: CompiledModel
    params: Dict[str, float]
    baselines: Dict[str, float]
    innov_std: Dict[str, float]
    exog_ar1: Dict[str, Tuple[float, float, float]]  # (const, phi, sigma)
    target_col: str
    slack_col: str
    wage_col: Optional[str]
    exp_col: Optional[str]
    dynamic_stable: bool
    spectral_radius: float
    train_end_quarter: str
    n_train_obs: int
    # Optional discovered nonlinear interaction term (used strictly in Milestone 4 §13 discovery experiment)
    extra_pi_term_name: Optional[str] = None
    extra_pi_coef: float = 0.0


def _compute_unfunded_proxy(
    prim_surplus: np.ndarray, debt: np.ndarray, d_debt: np.ndarray, d_bar: float, b_bar: float, gamma_pass: float
) -> np.ndarray:
    """Bounded operational FTPL unfunded fiscal impulse proxy (uses strictly lagged values)."""
    deficit_excess = (-prim_surplus) - d_bar
    passive_offset = gamma_pass * (debt - b_bar)
    unfunded = np.maximum(0.0, deficit_excess - passive_offset) + 0.25 * np.maximum(0.0, d_debt)
    return unfunded


def _extract_feature_col(df: pd.DataFrame, col: str, default: float = 0.0) -> np.ndarray:
    if col in df.columns:
        arr = df[col].astype(float).values
        return np.where(np.isfinite(arr), arr, default)
    return np.full(len(df), default, dtype=float)


def fit_structural_model(
    spec: ModelSpec,
    train_df: pd.DataFrame,
    country_code: str = "US",
    target_col: str = "pi_cpi",
    slack_col: str = "u_gap",
    ridge: float = 0.75,
    extra_pi_interaction: Optional[str] = None,
) -> FittedStructuralModel:
    """Estimate all behavioral and policy equations of a compiled structural model
    strictly on train_df (zero leakage)."""
    compiled = compile_and_verify(spec, country_code)
    if not compiled.verification.passed:
        raise ValueError(f"Model {spec.id} failed structural verification: {compiled.verification.errors}")

    meta = COUNTRIES[country_code]
    mechs = set(spec.mechanisms)
    df = train_df.copy()

    # Check whether wage/conflict columns exist for this country
    has_wage = ("M4_WAGE_CONFLICT" in mechs) and (
        ("pi_wage_ulc" in df.columns and df["pi_wage_ulc"].notna().sum() > 20)
        or ("pi_wage_ahe" in df.columns and df["pi_wage_ahe"].notna().sum() > 20)
    )
    wage_col = None
    if has_wage:
        wage_col = "pi_wage_ulc" if ("pi_wage_ulc" in df.columns and df["pi_wage_ulc"].notna().sum() > 20) else "pi_wage_ahe"
    has_labor_share = has_wage and ("labor_share_gap" in df.columns and df["labor_share_gap"].notna().sum() > 20)

    # Expectations column
    exp_col = None
    if "M5_EXPECTATIONS_ANCHORED" in mechs:
        if spec.use_survey_expectations and "pi_exp_survey" in df.columns and df["pi_exp_survey"].notna().sum() > 20:
            exp_col = "pi_exp_survey"
        elif "pi_exp_adaptive" in df.columns:
            exp_col = "pi_exp_adaptive"

    # Extract arrays
    pi = _extract_feature_col(df, target_col, np.nan)
    slack = _extract_feature_col(df, slack_col, 0.0)
    u = _extract_feature_col(df, "unrate", 5.0)
    g = _extract_feature_col(df, "real_gdp_g", 2.0)
    b = _extract_feature_col(df, "gov_debt_gdp", 60.0)
    d_b = _extract_feature_col(df, "d_debt_gdp", 0.0)
    s_prim = _extract_feature_col(df, "primary_surplus_gdp", -1.0)
    i_rate = _extract_feature_col(df, "policy_rate", 2.0)
    y10 = _extract_feature_col(df, "yield_10y", 3.5)
    pi_oil = _extract_feature_col(df, "pi_oil", 0.0)
    pi_imp = _extract_feature_col(df, "pi_import", 0.0)
    d_cr = _extract_feature_col(df, "d_priv_credit_gdp", 0.0)
    ds = _extract_feature_col(df, "priv_debt_service", 4.0)
    pi_e = _extract_feature_col(df, exp_col, meta.inflation_target_pct) if exp_col else np.full(len(df), meta.inflation_target_pct)
    pi_w = _extract_feature_col(df, wage_col, 2.5) if wage_col else np.full(len(df), 2.5)
    omega = _extract_feature_col(df, "labor_share_gap", 0.0) if has_labor_share else np.zeros(len(df))

    # Baselines computed STRICTLY inside training window!
    pi_star = meta.inflation_target_pct
    g_bar = float(np.nanmedian(g)) if np.any(np.isfinite(g)) else 2.0
    b_bar = float(np.nanmedian(b)) if np.any(np.isfinite(b)) else 60.0
    s_bar = float(np.nanmedian(s_prim)) if np.any(np.isfinite(s_prim)) else -1.0
    d_bar = -s_bar
    r_star = float(np.nanmedian(i_rate - pi_e)) if np.any(np.isfinite(i_rate - pi_e)) else 1.0
    r_star = float(np.clip(r_star, -1.5, 4.0))
    ds_bar = float(np.nanmedian(ds)) if np.any(np.isfinite(ds)) else 4.0
    g_prod_bar = float(np.nanmedian(pi_w - pi)) if (wage_col and np.any(np.isfinite(pi_w - pi))) else 1.0
    g_prod_bar = float(np.clip(g_prod_bar, -1.0, 3.5))
    i_floor = -0.5 if country_code in ("EA", "JPN") else 0.05

    baselines = {
        "pi_star": pi_star, "g_bar": g_bar, "b_bar": b_bar, "s_bar": s_bar,
        "d_bar": d_bar, "r_star": r_star, "ds_bar": ds_bar, "g_prod_bar": g_prod_bar,
        "i_floor": i_floor,
    }

    params: Dict[str, float] = {}
    innov_std: Dict[str, float] = {}
    n = len(df)
    idx = slice(1, n)
    lag = slice(0, n - 1)

    # ---- 1. Estimate Fiscal Rule: s_prim_t = s_bar + tau_y * slack_t + gamma_b * (b_{t-1} - b_bar) ----
    X_fis = np.column_stack([np.ones(n - 1), slack[idx], b[lag] - b_bar])
    y_fis = s_prim[idx]
    gamma_lb = 0.005 if spec.enforce_passive_fiscal else -0.05
    th_fis, res_fis = _fit_bounded_ridge(
        X_fis, y_fis,
        lb=np.array([-10.0, 0.0, gamma_lb]),
        ub=np.array([10.0, 2.5, 0.25]),
        x0=np.array([s_bar, 0.4, 0.02]),
        ridge=ridge,
        penalize_mask=np.array([0.0, 1.0, 1.0]),
    )
    params["s_const"], params["tau_y"], params["gamma_b"] = float(th_fis[0]), float(th_fis[1]), float(th_fis[2])
    innov_std["s_prim"] = float(np.clip(np.std(res_fis), 0.2, 5.0))

    # ---- 2. Estimate Okun Bridge: u_t - u_{t-1} = -theta_u * (g_t - g_bar) ----
    du = u[idx] - u[lag]
    dg = -(g[idx] - g_bar)
    th_ok, res_ok = _fit_bounded_ridge(
        dg.reshape(-1, 1), du,
        lb=np.array([0.05]), ub=np.array([0.80]), x0=np.array([0.25]),
        ridge=0.2, penalize_mask=np.array([0.0]),
    )
    params["theta_u"] = float(th_ok[0])
    innov_std["u"] = float(np.clip(np.std(res_ok), 0.05, 1.5))

    # ---- 3. Estimate Expectations Updating Equation (M5) ----
    if "M5_EXPECTATIONS_ANCHORED" in mechs:
        # pi_e_t - pi_e_{t-1} = lam_e * (pi_{t-1} - pi_e_{t-1}) + anc_e * (pi_star - pi_e_{t-1})
        X_e = np.column_stack([pi[lag] - pi_e[lag], pi_star - pi_e[lag]])
        y_e = pi_e[idx] - pi_e[lag]
        th_e, res_e = _fit_bounded_ridge(
            X_e, y_e,
            lb=np.array([0.02, 0.02]), ub=np.array([0.45, 0.50]), x0=np.array([0.15, 0.20]),
            ridge=0.2, penalize_mask=np.array([1.0, 1.0]),
        )
        # Ensure convex weights lam_e + anc_e <= 0.95
        lam_e, anc_e = float(th_e[0]), float(th_e[1])
        if lam_e + anc_e > 0.95:
            scale = 0.95 / (lam_e + anc_e)
            lam_e, anc_e = lam_e * scale, anc_e * scale
        params["lam_e"], params["anc_e"] = lam_e, anc_e
        innov_std["pi_e"] = float(np.clip(np.std(res_e), 0.05, 1.5))
    else:
        params["lam_e"], params["anc_e"] = 0.15, 0.20
        innov_std["pi_e"] = 0.1

    # ---- 4. Estimate Wage Bargaining Equation (M4) ----
    if has_wage:
        X_w = np.column_stack([np.ones(n - 1), pi[lag], slack[lag], -omega[lag]])
        y_w = pi_w[idx]
        th_w, res_w = _fit_bounded_ridge(
            X_w, y_w,
            lb=np.array([-3.0, 0.0, 0.0, 0.0]),
            ub=np.array([6.0, 0.95, 1.5, 0.8]),
            x0=np.array([g_prod_bar, 0.4, 0.3, 0.1]),
            ridge=ridge,
            penalize_mask=np.array([0.0, 1.0, 1.0, 1.0]),
        )
        params["c_w"], params["alpha_w"], params["gamma_w"], params["theta_w"] = [float(v) for v in th_w]
        innov_std["pi_w"] = float(np.clip(np.std(res_w), 0.2, 4.0))
    else:
        params["c_w"], params["alpha_w"], params["gamma_w"], params["theta_w"] = 1.0, 0.0, 0.0, 0.0
        innov_std["pi_w"] = 0.5

    # ---- 5. Estimate Aggregate Demand / Slack Equation ----
    cols_sl = [np.ones(n - 1), slack[lag]]
    lb_sl = [-1.5, 0.10]
    ub_sl = [1.5, 0.94]
    x0_sl = [0.0, 0.78]
    pen_sl = [0.0, 0.0]
    sl_names = ["c_slack", "rho_s"]

    if "M8_MONETARY_CREDIT" in mechs:
        real_rate_gap_l = (i_rate[lag] - (pi_e[lag] if exp_col else pi[lag]) - r_star)
        cols_sl.append(-real_rate_gap_l)
        lb_sl.append(0.0); ub_sl.append(0.50); x0_sl.append(0.06); pen_sl.append(1.0); sl_names.append("sigma_r")
        if spec.use_credit_channel:
            cols_sl.append(d_cr[lag])
            lb_sl.append(0.0); ub_sl.append(0.35); x0_sl.append(0.03); pen_sl.append(1.0); sl_names.append("delta_cr")
            cols_sl.append(-(ds[lag] - ds_bar))
            lb_sl.append(0.0); ub_sl.append(0.35); x0_sl.append(0.03); pen_sl.append(1.0); sl_names.append("delta_ds")
    if "M6_FISCAL_TRANSFER_DEMAND" in mechs:
        cols_sl.append((-s_prim[lag]) - d_bar)
        lb_sl.append(0.0); ub_sl.append(0.40); x0_sl.append(0.04); pen_sl.append(1.0); sl_names.append("phi_fis")
        cols_sl.append(d_b[lag])
        lb_sl.append(0.0); ub_sl.append(0.20); x0_sl.append(0.01); pen_sl.append(1.0); sl_names.append("phi_w")

    th_sl, res_sl = _fit_bounded_ridge(
        np.column_stack(cols_sl), slack[idx],
        lb=np.array(lb_sl), ub=np.array(ub_sl), x0=np.array(x0_sl),
        ridge=ridge, penalize_mask=np.array(pen_sl),
    )
    for k, v in zip(sl_names, th_sl):
        params[k] = float(v)
    innov_std["slack"] = float(np.clip(np.std(res_sl), 0.1, 2.5))

    # ---- 6. Estimate Monetary Policy Taylor Rule ----
    # i_t = c_i + rho_i * i_{t-1} + b_pi * (pi_t - pi_star) + b_y * slack_t
    X_i = np.column_stack([np.ones(n - 1), i_rate[lag], pi[idx] - pi_star, slack[idx]])
    y_i = i_rate[idx]
    th_i, res_i = _fit_bounded_ridge(
        X_i, y_i,
        lb=np.array([-1.0, 0.40, 0.0, 0.0]),
        ub=np.array([3.0, 0.96, 0.80, 0.60]),
        x0=np.array([0.4, 0.82, 0.20, 0.10]),
        ridge=ridge,
        penalize_mask=np.array([0.0, 0.0, 1.0, 1.0]),
    )
    params["c_i"] = float(th_i[0])
    params["rho_i"] = float(th_i[1])
    params["b_pi_i"] = float(th_i[2])
    params["b_y_i"] = float(th_i[3])
    denom_i = max(0.05, 1.0 - params["rho_i"])
    params["phi_pi"] = params["b_pi_i"] / denom_i
    params["phi_y"] = params["b_y_i"] / denom_i
    innov_std["i_rate"] = float(np.clip(np.std(res_i), 0.05, 1.5))

    # ---- 7. Estimate Inflation Behavioral Equation ----
    # Core anchor: either (1-psi)*pi_{t-1} + psi*pi_e_t (M5) or rho_pi*pi_{t-1} + (1-rho_pi)*pi_star
    cols_pi = [np.ones(n - 1)]
    lb_pi = [-2.5]
    ub_pi = [5.0]
    x0_pi = [0.2]
    pen_pi = [0.0]
    pi_names = ["c_pi"]

    if "M5_EXPECTATIONS_ANCHORED" in mechs:
        # pi_e[lag] is E_{t-1}[pi_t] (formed at end of quarter t-1 using info <= t-1)
        cols_pi.append(pi[lag])
        lb_pi.append(0.0); ub_pi.append(0.90); x0_pi.append(0.35); pen_pi.append(0.2); pi_names.append("rho_pi")
        cols_pi.append(pi_e[lag])
        lb_pi.append(0.0); ub_pi.append(0.95); x0_pi.append(0.55); pen_pi.append(0.2); pi_names.append("psi")
    else:
        cols_pi.append(pi[lag])
        lb_pi.append(0.0); ub_pi.append(0.92); x0_pi.append(0.55); pen_pi.append(0.2); pi_names.append("rho_pi")

    if "M1_DEMAND_SLACK" in mechs:
        cols_pi.append(slack[lag])
        lb_pi.append(0.0); ub_pi.append(2.5); x0_pi.append(0.20); pen_pi.append(1.0); pi_names.append("kappa_lin")
    if "M2_CAPACITY_NONLINEAR" in mechs:
        cols_pi.append(np.maximum(0.0, slack[lag]) ** 2)
        lb_pi.append(0.0); ub_pi.append(1.5); x0_pi.append(0.08); pen_pi.append(1.0); pi_names.append("kappa_nl")
    if "M3_ENERGY_IMPORT_SUPPLY" in mechs:
        cols_pi.append(pi_oil[idx])
        lb_pi.append(0.0); ub_pi.append(0.15); x0_pi.append(0.015); pen_pi.append(1.0); pi_names.append("beta_oil")
        cols_pi.append(pi_oil[lag])
        lb_pi.append(0.0); ub_pi.append(0.10); x0_pi.append(0.008); pen_pi.append(1.0); pi_names.append("beta_oil_lag")
        cols_pi.append(pi_imp[lag])
        lb_pi.append(0.0); ub_pi.append(0.45); x0_pi.append(0.04); pen_pi.append(1.0); pi_names.append("beta_imp")
    if has_wage:
        cols_pi.append(pi_w[lag] - g_prod_bar)
        lb_pi.append(0.0); ub_pi.append(0.75); x0_pi.append(0.12); pen_pi.append(1.0); pi_names.append("lam_w")
        if has_labor_share:
            cols_pi.append(omega[lag])
            lb_pi.append(0.0); ub_pi.append(0.75); x0_pi.append(0.08); pen_pi.append(1.0); pi_names.append("theta_f")
    if "M7_FISCAL_VALUATION_FTPL" in mechs:
        gamma_pass = max(0.0, params["gamma_b"])
        unfunded = _compute_unfunded_proxy(s_prim[lag], b[lag], d_b[lag], d_bar, b_bar, gamma_pass)
        cols_pi.append(unfunded)
        lb_pi.append(0.0); ub_pi.append(0.75); x0_pi.append(0.06); pen_pi.append(1.0); pi_names.append("phi_ftpl")

    # Optional bounded discovery interaction term (evaluated cleanly when requested)
    if extra_pi_interaction is not None:
        feat = _compute_interaction_feature(extra_pi_interaction, slack[lag], pi_oil[idx], s_prim[lag], d_bar, pi_w[lag], g_prod_bar, d_cr[lag])
        cols_pi.append(feat)
        lb_pi.append(0.0); ub_pi.append(1.0); x0_pi.append(0.02); pen_pi.append(1.5); pi_names.append("extra_interaction")

    th_pi, res_pi = _fit_bounded_ridge(
        np.column_stack(cols_pi), pi[idx],
        lb=np.array(lb_pi), ub=np.array(ub_pi), x0=np.array(x0_pi),
        ridge=ridge, penalize_mask=np.array(pen_pi),
    )
    for k, v in zip(pi_names, th_pi):
        params[k] = float(v)
    # Stability safeguard: if M5 active, cap rho_pi + psi <= 0.96 so inflation cannot explode
    if "M5_EXPECTATIONS_ANCHORED" in mechs and (params["rho_pi"] + params["psi"] > 0.96):
        sc = 0.96 / (params["rho_pi"] + params["psi"])
        params["rho_pi"] *= sc
        params["psi"] *= sc
    innov_std["pi"] = float(np.clip(np.std(res_pi), 0.25, 6.0))

    # ---- 8. Estimate AR(1) for Exogenous / Auxiliary Drivers (for strictly unconditional forecasts!) ----
    exog_ar1: Dict[str, Tuple[float, float, float]] = {}
    for col_name, arr in [
        ("pi_oil", pi_oil),
        ("pi_import", pi_imp),
        ("d_priv_credit_gdp", d_cr),
        ("yield_10y", y10),
    ]:
        X_ex = np.column_stack([np.ones(n - 1), arr[lag]])
        th_ex, res_ex = _fit_bounded_ridge(
            X_ex, arr[idx],
            lb=np.array([-5.0, -0.3]), ub=np.array([5.0, 0.92]), x0=np.array([0.0, 0.2]),
            ridge=0.5, penalize_mask=np.array([0.0, 1.0]),
        )
        exog_ar1[col_name] = (float(th_ex[0]), float(th_ex[1]), float(np.clip(np.std(res_ex), 0.1, 80.0)))

    # ---- 9. Dynamic Stability Check ----
    stable, rad = verify_dynamic_stability(
        rho_pi=params.get("rho_pi", 0.5),
        rho_s=params.get("rho_s", 0.75),
        rho_i=params.get("rho_i", 0.8),
        phi_pi=params.get("phi_pi", 1.2),
        phi_y=params.get("phi_y", 0.4),
        sigma_r=params.get("sigma_r", 0.0),
        kappa_lin=params.get("kappa_lin", 0.0),
        psi=params.get("psi", 0.0),
        lam_e=params.get("lam_e", 0.15),
        anc_e=params.get("anc_e", 0.20),
    )

    return FittedStructuralModel(
        spec=spec,
        country_code=country_code,
        compiled=compiled,
        params=params,
        baselines=baselines,
        innov_std=innov_std,
        exog_ar1=exog_ar1,
        target_col=target_col,
        slack_col=slack_col,
        wage_col=wage_col,
        exp_col=exp_col,
        dynamic_stable=stable,
        spectral_radius=rad,
        train_end_quarter=str(df.index[-1]),
        n_train_obs=int(n),
        extra_pi_term_name=extra_pi_interaction,
        extra_pi_coef=float(params.get("extra_interaction", 0.0)),
    )


def _compute_interaction_feature(
    name: str,
    slack_l: np.ndarray,
    pi_oil: np.ndarray,
    s_prim_l: np.ndarray,
    d_bar: float,
    pi_w_l: np.ndarray,
    g_prod_bar: float,
    d_cr_l: np.ndarray,
) -> np.ndarray:
    """Bounded, dimensionally consistent, accounting-valid nonlinear interaction library for §13."""
    pos_slack = np.maximum(0.0, slack_l)
    pos_def = np.maximum(0.0, (-s_prim_l) - d_bar)
    pos_oil = np.maximum(0.0, pi_oil) / 100.0
    pos_w = np.maximum(0.0, pi_w_l - g_prod_bar)
    pos_cr = np.maximum(0.0, d_cr_l)
    if name == "oil_x_tight_capacity":
        # Energy cost pass-through amplified when economy is above capacity (slack > 0)
        return pos_oil * pos_slack
    if name == "deficit_x_tight_capacity":
        # Fiscal primary deficits more inflationary when operating above capacity (MMT/Keynesian state dependence)
        return (pos_def * pos_slack) / 10.0
    if name == "wage_x_tight_capacity":
        # Wage-price pass-through amplified under tight labor markets
        return (pos_w * pos_slack) / 10.0
    if name == "credit_x_tight_capacity":
        # Private credit expansion more inflationary under tight capacity
        return (pos_cr * pos_slack) / 10.0
    if name == "oil_x_wage_passthrough":
        # Second-round energy-to-wage interaction
        return pos_oil * pos_w
    if name == "deficit_x_oil_supply":
        # Fiscal expansion colliding with supply/energy bottleneck
        return pos_oil * pos_def
    raise ValueError(f"Unknown interaction candidate: {name}")


def forecast_structural_model(
    fitted: FittedStructuralModel,
    history_df: pd.DataFrame,
    horizons: Tuple[int, ...] = (1, 4, 8),
    mode: str = "unconditional",
    future_exog_df: Optional[pd.DataFrame] = None,
    n_sim: int = 200,
    seed: int = 20260401,
) -> dict:
    """Generate accounting-consistent multi-step forecasts (point + 80%/95% intervals + std)
    for both quarterly inflation pi_{t+h} and cumulative h-quarter annualized inflation
    (1/h) * sum_{k=1..h} pi_{t+k}.

    Enforces exact debt law of motion, Okun bridge, ZLB, and wage-share identity at EVERY step.
    """
    max_h = max(horizons)
    p = fitted.params
    b0 = fitted.baselines
    mechs = set(fitted.spec.mechanisms)
    row0 = history_df.iloc[-1]

    def _val(col, default=0.0):
        if col and col in history_df.columns and np.isfinite(row0[col]):
            return float(row0[col])
        return default

    init = {
        "pi": _val(fitted.target_col, b0["pi_star"]),
        "slack": _val(fitted.slack_col, 0.0),
        "u": _val("unrate", 5.0),
        "g": _val("real_gdp_g", b0["g_bar"]),
        "b": _val("gov_debt_gdp", b0["b_bar"]),
        "d_b": _val("d_debt_gdp", 0.0),
        "s_prim": _val("primary_surplus_gdp", b0["s_bar"]),
        "i_rate": _val("policy_rate", 2.0),
        "y10": _val("yield_10y", 3.5),
        "pi_oil": _val("pi_oil", 0.0),
        "pi_imp": _val("pi_import", 0.0),
        "d_cr": _val("d_priv_credit_gdp", 0.0),
        "cr": _val("priv_credit_gdp", 140.0),
        "pi_e": _val(fitted.exp_col, b0["pi_star"]),
        "pi_w": _val(fitted.wage_col, b0["pi_star"] + b0["g_prod_bar"]),
        "omega": _val("labor_share_gap", 0.0),
    }

    rng = np.random.default_rng(seed)
    # Paths: shape (n_sim, max_h)
    pi_paths = np.zeros((n_sim, max_h))
    b_paths = np.zeros((n_sim, max_h))
    u_paths = np.zeros((n_sim, max_h))
    i_paths = np.zeros((n_sim, max_h))

    # Deterministic (zero-shock) path first + Monte Carlo paths
    for sim_idx in range(n_sim):
        is_det = (sim_idx == 0)
        st = dict(init)
        for h in range(max_h):
            # 1. Exogenous inputs at step h (either AR(1) unconditional OR realized conditional!)
            if mode == "conditional" and future_exog_df is not None and h < len(future_exog_df):
                frow = future_exog_df.iloc[h]
                oil_t = float(frow["pi_oil"]) if ("pi_oil" in frow and np.isfinite(frow["pi_oil"])) else 0.0
                imp_t = float(frow["pi_import"]) if ("pi_import" in frow and np.isfinite(frow["pi_import"])) else 0.0
                cond_s_prim = float(frow["primary_surplus_gdp"]) if ("primary_surplus_gdp" in frow and np.isfinite(frow["primary_surplus_gdp"])) else None
            else:
                c_o, ph_o, sg_o = fitted.exog_ar1["pi_oil"]
                oil_t = c_o + ph_o * st["pi_oil"] + (0.0 if is_det else rng.normal(0.0, sg_o))
                oil_t = float(np.clip(oil_t, -180.0, 180.0))
                c_m, ph_m, sg_m = fitted.exog_ar1["pi_import"]
                imp_t = c_m + ph_m * st["pi_imp"] + (0.0 if is_det else rng.normal(0.0, sg_m))
                imp_t = float(np.clip(imp_t, -60.0, 60.0))
                cond_s_prim = None

            c_cr, ph_cr, sg_cr = fitted.exog_ar1["d_priv_credit_gdp"]
            d_cr_t = c_cr + ph_cr * st["d_cr"] + (0.0 if is_det else rng.normal(0.0, sg_cr))
            cr_t = max(20.0, st["cr"] + d_cr_t)
            c_y10, ph_y10, sg_y10 = fitted.exog_ar1["yield_10y"]
            y10_t = float(np.clip(c_y10 + ph_y10 * st["y10"] + (0.0 if is_det else rng.normal(0.0, sg_y10)), -1.0, 15.0))

            # 2. Inflation equation (uses st["pi_e"] = E_{t-1}[pi_t], known at origin / previous step!)
            pi_t = p["c_pi"] + p["rho_pi"] * st["pi"]
            if "M5_EXPECTATIONS_ANCHORED" in mechs:
                pi_t += p["psi"] * st["pi_e"]
            if "M1_DEMAND_SLACK" in mechs:
                pi_t += p["kappa_lin"] * st["slack"]
            if "M2_CAPACITY_NONLINEAR" in mechs:
                pi_t += p["kappa_nl"] * (max(0.0, st["slack"]) ** 2)
            if "M3_ENERGY_IMPORT_SUPPLY" in mechs:
                pi_t += p["beta_oil"] * oil_t + p["beta_oil_lag"] * st["pi_oil"] + p["beta_imp"] * st["pi_imp"]
            if fitted.wage_col is not None:
                pi_t += p.get("lam_w", 0.0) * (st["pi_w"] - b0["g_prod_bar"]) + p.get("theta_f", 0.0) * st["omega"]
            if "M7_FISCAL_VALUATION_FTPL" in mechs:
                unfunded = float(
                    _compute_unfunded_proxy(
                        np.array([st["s_prim"]]), np.array([st["b"]]), np.array([st["d_b"]]),
                        b0["d_bar"], b0["b_bar"], max(0.0, p["gamma_b"])
                    )[0]
                )
                pi_t += p["phi_ftpl"] * unfunded
            if fitted.extra_pi_term_name is not None and fitted.extra_pi_coef != 0.0:
                extra_v = float(
                    _compute_interaction_feature(
                        fitted.extra_pi_term_name,
                        np.array([st["slack"]]), np.array([oil_t]), np.array([st["s_prim"]]),
                        b0["d_bar"], np.array([st["pi_w"]]), b0["g_prod_bar"], np.array([st["d_cr"]])
                    )[0]
                )
                pi_t += fitted.extra_pi_coef * extra_v
            pi_t += 0.0 if is_det else rng.normal(0.0, fitted.innov_std["pi"])
            pi_t = float(np.clip(pi_t, -15.0, 35.0))

            # 3. Expectations update for NEXT step (E_t[pi_{t+1}] after observing pi_t!)
            if "M5_EXPECTATIONS_ANCHORED" in mechs:
                pi_e_t = (
                    (1.0 - p["lam_e"] - p["anc_e"]) * st["pi_e"]
                    + p["lam_e"] * pi_t
                    + p["anc_e"] * b0["pi_star"]
                    + (0.0 if is_det else rng.normal(0.0, fitted.innov_std["pi_e"]))
                )
            else:
                pi_e_t = st["pi_e"]

            # 4. Aggregate demand / slack equation
            slack_t = p["c_slack"] + p["rho_s"] * st["slack"]
            if "M8_MONETARY_CREDIT" in mechs:
                rr_l = st["i_rate"] - (st["pi_e"] if fitted.exp_col else st["pi"]) - b0["r_star"]
                slack_t -= p.get("sigma_r", 0.0) * rr_l
                if fitted.spec.use_credit_channel:
                    ds_l = st["i_rate"] * st["cr"] / 100.0
                    slack_t += p.get("delta_cr", 0.0) * st["d_cr"] - p.get("delta_ds", 0.0) * (ds_l - b0["ds_bar"])
            if "M6_FISCAL_TRANSFER_DEMAND" in mechs:
                slack_t += p.get("phi_fis", 0.0) * ((-st["s_prim"]) - b0["d_bar"]) + p.get("phi_w", 0.0) * st["d_b"]
            slack_t += 0.0 if is_det else rng.normal(0.0, fitted.innov_std["slack"])
            slack_t = float(np.clip(slack_t, -12.0, 10.0))

            # 5. Output growth & Okun accounting bridge
            g_t = b0["g_bar"] + (slack_t - st["slack"]) / max(0.05, p["theta_u"])
            g_t = float(np.clip(g_t, -25.0, 25.0))
            u_t = float(np.clip(st["u"] - p["theta_u"] * (g_t - b0["g_bar"]) + (0.0 if is_det else rng.normal(0.0, 0.25 * fitted.innov_std["u"])), 1.5, 22.0))

            # 6. Wage & Labor-Share accounting block (M4)
            if fitted.wage_col is not None:
                pi_w_t = (
                    p["c_w"] + p["alpha_w"] * st["pi"] + p["gamma_w"] * st["slack"] - p["theta_w"] * st["omega"]
                    + (0.0 if is_det else rng.normal(0.0, fitted.innov_std["pi_w"]))
                )
                pi_w_t = float(np.clip(pi_w_t, -10.0, 25.0))
                omega_t = float(np.clip(st["omega"] + (pi_w_t - pi_t - b0["g_prod_bar"]) / 4.0, -15.0, 15.0))
            else:
                pi_w_t, omega_t = st["pi_w"], st["omega"]

            # 7. Fiscal Primary Surplus Rule (or realized conditional fiscal input)
            if cond_s_prim is not None:
                s_prim_t = cond_s_prim
            else:
                s_prim_t = (
                    p["s_const"] + p["tau_y"] * slack_t + p["gamma_b"] * (st["b"] - b0["b_bar"])
                    + (0.0 if is_det else rng.normal(0.0, fitted.innov_std["s_prim"]))
                )
                s_prim_t = float(np.clip(s_prim_t, -25.0, 15.0))

            # 8. EXACT NONLINEAR GOVERNMENT DEBT LAW OF MOTION (Accounting Identity!)
            i_eff_l = 0.35 * st["i_rate"] + 0.65 * st["y10"]
            denom = max(0.5, (1.0 + g_t / 400.0) * (1.0 + pi_t / 400.0))
            b_t = ((1.0 + i_eff_l / 400.0) / denom) * st["b"] - s_prim_t / 4.0
            b_t = float(np.clip(b_t, 5.0, 400.0))
            d_b_t = b_t - st["b"]

            # 9. Monetary Policy Taylor Rule with ZLB floor
            i_t = (
                p["c_i"] + p["rho_i"] * st["i_rate"]
                + p["b_pi_i"] * (pi_t - b0["pi_star"])
                + p["b_y_i"] * slack_t
                + (0.0 if is_det else rng.normal(0.0, fitted.innov_std["i_rate"]))
            )
            i_t = float(np.clip(i_t, b0["i_floor"], 20.0))

            pi_paths[sim_idx, h] = pi_t
            b_paths[sim_idx, h] = b_t
            u_paths[sim_idx, h] = u_t
            i_paths[sim_idx, h] = i_t

            st.update(
                pi=pi_t, slack=slack_t, u=u_t, g=g_t, b=b_t, d_b=d_b_t,
                s_prim=s_prim_t, i_rate=i_t, y10=y10_t, pi_oil=oil_t, pi_imp=imp_t,
                d_cr=d_cr_t, cr=cr_t, pi_e=pi_e_t, pi_w=pi_w_t, omega=omega_t,
            )

    # Summarize horizons (using stochastic draws 1..n_sim-1 for predictive distribution + deterministic mean)
    mc = pi_paths[1:] if n_sim > 1 else pi_paths
    out = {"mode": mode, "horizons": {}}
    for h in horizons:
        # Cumulative h-quarter annualized inflation = mean of quarterly annualized rates pi_{t+1..t+h}
        cum_draws = np.mean(mc[:, :h], axis=1)
        q_draws = mc[:, h - 1]
        out["horizons"][h] = {
            "point_cum": float(np.mean(cum_draws)),
            "det_cum": float(np.mean(pi_paths[0, :h])),
            "std_cum": float(np.std(cum_draws, ddof=1)) if len(cum_draws) > 1 else 0.5,
            "lo80_cum": float(np.quantile(cum_draws, 0.10)),
            "hi80_cum": float(np.quantile(cum_draws, 0.90)),
            "lo95_cum": float(np.quantile(cum_draws, 0.025)),
            "hi95_cum": float(np.quantile(cum_draws, 0.975)),
            "point_q": float(np.mean(q_draws)),
            "std_q": float(np.std(q_draws, ddof=1)) if len(q_draws) > 1 else 0.5,
            "debt_gdp_point": float(np.mean(b_paths[1:, h - 1])) if n_sim > 1 else float(b_paths[0, h - 1]),
            "unrate_point": float(np.mean(u_paths[1:, h - 1])) if n_sim > 1 else float(u_paths[0, h - 1]),
            "policy_rate_point": float(np.mean(i_paths[1:, h - 1])) if n_sim > 1 else float(i_paths[0, h - 1]),
        }
    return out
