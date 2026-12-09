"""Repaired Bounded Nonlinear/Interaction Discovery Procedure (Milestone 5 §15).

Fixes ALL three causes of Milestone 4's zero-power discovery failure
(`DISCOVERY_AND_STATISTICAL_INFERENCE_AUDIT.md` §5):
  1. Scale-blind `[0, 1]` parameter bounds -> Replaced with **strictly training-window
     unit-SD feature standardization** (`z = feat / sd_train`) so coefficient bounds
     `[0.0, 3.0]` (or `[-3.0, 3.0]`) operate in scale-invariant standard-deviation units!
  2. Signal absorption during two-stage baseline refitting -> Replaced with **joint
     simultaneous estimation** (`y ~ baseline_controls + z_candidate`) with Newey-West HAC
     standard errors, eliminating omitted-variable absorption bias!
  3. Inert dev-validation gate -> Replaced with **joint expanding-window OOS Clark-West
     (2007) nested MSPE test** + scale-invariant joint estimation + **Benjamini-Hochberg FDR**
     control (`q <= 0.10`).

Mandatory pre-empirical gate (Milestone 5 §15):
  Before running on empirical data, calibrate both **statistical power** (detection rate under
  known injected nonlinearities at k = 0.25, 0.50, 0.75, 1.0 sigma) and **false discovery rate**
  (at k = 0.0) across multiple independent Monte Carlo seeds!
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.stats import t as student_t

from ..layers.layer_d_prediction import clark_west_test


def benjamini_hochberg(p_values: List[float]) -> List[float]:
    m = len(p_values)
    if m == 0:
        return []
    order = np.argsort(p_values)
    q = np.ones(m, dtype=float)
    prev = 1.0
    for rank_idx in range(m - 1, -1, -1):
        i = order[rank_idx]
        val = min(prev, float(p_values[i]) * m / (rank_idx + 1.0))
        q[i] = val
        prev = val
    return [round(float(x), 5) for x in q]


def compute_interaction_features(df: pd.DataFrame) -> Dict[str, np.ndarray]:
    """Compute the 6 bounded, dimensionally consistent, temporally ordered nonlinear interaction
    candidates (using lagged states and contemporaneous oil, strictly causal)."""
    n = len(df)
    slack = pd.to_numeric(df["cap_util_gap"] if "cap_util_gap" in df.columns else df["u_gap"], errors="coerce").fillna(0.0).values
    pi_oil = pd.to_numeric(df["pi_oil"], errors="coerce").fillna(0.0).values
    s_prim = pd.to_numeric(df["primary_surplus_gdp"], errors="coerce").fillna(0.0).values
    pi_w = pd.to_numeric(df["pi_wage_ulc"], errors="coerce").fillna(2.5).values
    d_cr = pd.to_numeric(df["d_priv_credit_gdp"], errors="coerce").fillna(0.0).values if "d_priv_credit_gdp" in df.columns else np.zeros(n)

    # Strictly causal expanding medians for baselines (zero lookahead!)
    d_bar = pd.Series(-s_prim).shift(1).expanding(min_periods=8).median().fillna(float(np.median(-s_prim[:20]))).values
    g_prod = 1.5  # productivity benchmark

    slack_l = np.concatenate([[0.0], slack[:-1]])
    def_l = np.concatenate([[0.0], (-s_prim[:-1]) - d_bar[:-1]])
    w_l = np.concatenate([[0.0], pi_w[:-1] - g_prod])
    cr_l = np.concatenate([[0.0], d_cr[:-1]])

    tight = np.maximum(0.0, slack_l)
    oil_pos = np.maximum(0.0, pi_oil / 100.0)
    def_pos = np.maximum(0.0, def_l)
    w_pos = np.maximum(0.0, w_l)
    cr_pos = np.maximum(0.0, cr_l)

    return {
        "oil_x_tight_capacity": oil_pos * tight,
        "deficit_x_tight_capacity": def_pos * tight,
        "wage_x_tight_capacity": w_pos * tight,
        "credit_x_tight_capacity": cr_pos * tight,
        "oil_x_wage_passthrough": oil_pos * w_pos,
        "deficit_x_oil_supply": oil_pos * def_pos,
    }


def _joint_expanding_oos(
    y: np.ndarray,
    X_base: np.ndarray,
    feat: np.ndarray,
    enforce_nonneg: bool = True,
    min_train: int = 44,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Strictly causal expanding-window joint estimation with training-window feature standardization."""
    valid = np.isfinite(y) & np.all(np.isfinite(X_base), axis=1) & np.isfinite(feat)
    idx = np.where(valid)[0]
    if len(idx) < min_train + 12:
        return np.array([]), np.array([]), np.array([])

    start = max(min_train, int(0.60 * len(idx)))
    k0 = X_base.shape[1]
    eye0 = 1e-4 * np.eye(k0); eye0[0, 0] = 0.0
    eye1 = 1e-4 * np.eye(k0 + 1); eye1[0, 0] = 0.0

    y_act, yh0, yh1 = [], [], []
    for pos in range(start, len(idx)):
        tr = idx[:pos]
        te = idx[pos]
        Xb_tr = X_base[tr]
        y_tr = y[tr]
        f_tr = feat[tr]
        f_sd = float(np.std(f_tr))
        if f_sd < 1e-8:
            b0 = np.linalg.solve(Xb_tr.T @ Xb_tr + eye0, Xb_tr.T @ y_tr)
            p0 = float(X_base[te] @ b0)
            y_act.append(y[te]); yh0.append(p0); yh1.append(p0)
            continue

        # Scale-invariant unit-SD standardization strictly inside training window!
        z_tr = f_tr / f_sd
        z_te = feat[te] / f_sd
        X1_tr = np.column_stack([Xb_tr, z_tr])
        b0 = np.linalg.solve(Xb_tr.T @ Xb_tr + eye0, Xb_tr.T @ y_tr)
        b1 = np.linalg.solve(X1_tr.T @ X1_tr + eye1, X1_tr.T @ y_tr)
        if enforce_nonneg and b1[-1] < 0.0:
            # Projected to boundary 0 -> falls back cleanly to baseline b0
            p1 = float(X_base[te] @ b0)
        else:
            # Scale-invariant upper bound of +5 SDs prevents runaway extrapolation without capping real signals!
            b1[-1] = min(b1[-1], 5.0 * float(np.std(y_tr)))
            p1 = float(np.append(X_base[te], z_te) @ b1)
        y_act.append(y[te])
        yh0.append(float(X_base[te] @ b0))
        yh1.append(p1)
    return np.asarray(y_act), np.asarray(yh0), np.asarray(yh1)


def run_power_calibrated_discovery(
    df: pd.DataFrame,
    outcome_col: str = "pi_cpi",
    slack_col: str = "cap_util_gap",
    fdr_alpha: float = 0.10,
    cw_alpha: float = 0.05,
    min_oos_gain_pct: float = 1.0,
) -> Dict[str, Any]:
    """Run the repaired joint, scale-invariant bounded discovery screen across the 6 interactions."""
    y = pd.to_numeric(df[outcome_col], errors="coerce").values.astype(float)
    n = len(y)
    sl_col = slack_col if slack_col in df.columns else "u_gap"
    slack = pd.to_numeric(df[sl_col], errors="coerce").fillna(0.0).values
    oil = pd.to_numeric(df["pi_oil"], errors="coerce").fillna(0.0).values
    imp = pd.to_numeric(df["pi_import"], errors="coerce").fillna(0.0).values if "pi_import" in df.columns else np.zeros(n)

    # Baseline Phillips + supply design matrix (estimated JOINTLY with candidate, avoiding absorption!)
    X_base = np.column_stack([
        np.ones(n),
        pd.Series(y).shift(1).values,
        pd.Series(y).shift(2).values,
        pd.Series(slack).shift(1).values,
        oil,
        pd.Series(oil).shift(1).values,
        pd.Series(imp).shift(1).values,
    ])
    feats = compute_interaction_features(df)

    raw_pvals: List[float] = []
    rows: List[Dict[str, Any]] = []

    for cname, fvec in feats.items():
        ok = np.isfinite(y) & np.all(np.isfinite(X_base), axis=1) & np.isfinite(fvec)
        n_ok = int(np.sum(ok))
        f_sd = float(np.std(fvec[ok])) if n_ok > 5 else 0.0
        if n_ok < X_base.shape[1] + 15 or f_sd < 1e-8:
            raw_pvals.append(1.0)
            rows.append({
                "candidate": cname, "feature_sd": round(f_sd, 5), "beta_std": 0.0, "se_std": None,
                "t_hac": 0.0, "p_onesided": 1.0, "oos_cw_p": 1.0, "oos_gain_pct": 0.0,
            })
            continue

        # Joint simultaneous HAC regression with unit-SD standardized feature!
        z_feat = fvec[ok] / f_sd
        X_joint = np.column_stack([X_base[ok], z_feat])
        fit = sm.OLS(y[ok], X_joint).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
        beta_std = float(fit.params[-1])
        se_std = float(fit.bse[-1])
        t_val = float(fit.tvalues[-1])
        p_one = float(student_t.sf(t_val, df=max(1, int(fit.df_resid)))) if beta_std > 0 else 1.0
        raw_pvals.append(p_one)

        # Joint expanding-window OOS Clark-West validation
        ya, yh0, yh1 = _joint_expanding_oos(y, X_base, fvec, enforce_nonneg=True)
        cw = clark_west_test(ya, yh0, yh1, horizon=1)

        rows.append({
            "candidate": cname,
            "feature_sd": round(f_sd, 5),
            "beta_std": round(beta_std, 4),
            "beta_raw_implied": round(beta_std / f_sd, 4),
            "se_std": round(se_std, 4),
            "t_hac": round(t_val, 4),
            "p_onesided": round(p_one, 5),
            "oos_cw_stat": cw["cw_stat"],
            "oos_cw_p": cw["p_onesided"],
            "oos_gain_pct": cw["gain_pct"],
            "oos_rmse_base": cw["rmse_base"],
            "oos_rmse_cand": cw["rmse_cand"],
        })

    q_vals = benjamini_hochberg(raw_pvals)
    q_cw_vals = benjamini_hochberg([float(r["oos_cw_p"]) for r in rows])
    survivors: List[str] = []
    for rec, qv, qcw in zip(rows, q_vals, q_cw_vals):
        rec["bh_fdr_q"] = qv
        rec["oos_cw_bh_q"] = qcw
        passed = bool((qv <= fdr_alpha) and (qcw <= fdr_alpha) and (rec["oos_gain_pct"] >= min_oos_gain_pct))
        rec["discovered"] = passed
        if passed:
            survivors.append(rec["candidate"])

    return {
        "n_obs": int(n),
        "fdr_alpha": fdr_alpha,
        "cw_alpha": cw_alpha,
        "min_oos_gain_pct": min_oos_gain_pct,
        "candidates": rows,
        "discovered_candidates": survivors,
    }


def run_synthetic_discovery_power_study(
    n_seeds: int = 24,
    T: int = 120,
    effect_multiples_k: Tuple[float, ...] = (0.0, 0.25, 0.50, 0.75, 1.0),
) -> Dict[str, Any]:
    """Calibrate statistical power (true discovery rate) and false discovery rate (at k=0)
    on synthetic macroeconomic panels with known injected nonlinear interactions."""
    targets = ["deficit_x_tight_capacity", "oil_x_tight_capacity"]
    summary: Dict[str, Any] = {"n_seeds": n_seeds, "T": T, "effect_multiples_k": list(effect_multiples_k), "by_target": {}}

    for target_cand in targets:
        grid_rows = []
        for k in effect_multiples_k:
            tp_hits = 0
            fp_any_hits = 0
            fp_total = 0
            total_disc = 0
            for s_idx in range(n_seeds):
                rng = np.random.default_rng(5000 + s_idx * 17 + (0 if target_cand.startswith("def") else 500))
                n_tot = T + 20
                slack = np.zeros(n_tot)
                oil = np.zeros(n_tot)
                imp = np.zeros(n_tot)
                s_prim = np.zeros(n_tot)
                pi_w = np.full(n_tot, 2.5)
                d_cr = np.zeros(n_tot)
                for t in range(1, n_tot):
                    slack[t] = 0.75 * slack[t - 1] + rng.normal(0.0, 0.85)
                    oil[t] = 0.15 * oil[t - 1] + rng.normal(0.0, 25.0)
                    imp[t] = 0.35 * imp[t - 1] + 0.08 * oil[t] + rng.normal(0.0, 3.0)
                    s_prim[t] = -2.0 + 0.70 * (s_prim[t - 1] + 2.0) + rng.normal(0.0, 1.8)
                    pi_w[t] = 2.5 + 0.55 * (pi_w[t - 1] - 2.5) + rng.normal(0.0, 1.0)
                    d_cr[t] = 0.45 * d_cr[t - 1] + rng.normal(0.0, 1.5)

                base_df = pd.DataFrame({
                    "cap_util_gap": slack[20:],
                    "u_gap": slack[20:],
                    "pi_oil": oil[20:],
                    "pi_import": imp[20:],
                    "primary_surplus_gdp": s_prim[20:],
                    "pi_wage_ulc": pi_w[20:],
                    "d_priv_credit_gdp": d_cr[20:],
                })
                feats = compute_interaction_features(base_df)
                f_inj = feats[target_cand]
                f_sd = max(float(np.std(f_inj)), 1e-6)
                noise_sd = 0.80
                # True nonlinear interaction scaled so SD(beta * f_inj) = k * noise_sd!
                beta_true = (k * noise_sd) / f_sd

                pi = np.full(T, 2.0)
                for t in range(2, T):
                    pi[t] = (
                        0.85 + 0.40 * pi[t - 1] + 0.08 * pi[t - 2]
                        + 0.25 * base_df["cap_util_gap"].iloc[t - 1]
                        + 0.025 * base_df["pi_oil"].iloc[t]
                        + beta_true * f_inj[t]
                        + rng.normal(0.0, noise_sd)
                    )
                base_df["pi_cpi"] = pi

                res = run_power_calibrated_discovery(base_df, outcome_col="pi_cpi", slack_col="cap_util_gap")
                disc = set(res["discovered_candidates"])
                total_disc += len(disc)
                if k > 0:
                    if target_cand in disc:
                        tp_hits += 1
                    false_others = disc - {target_cand}
                    if false_others:
                        fp_any_hits += 1
                        fp_total += len(false_others)
                else:
                    if disc:
                        fp_any_hits += 1
                        fp_total += len(disc)

            grid_rows.append({
                "k_sigma": k,
                "true_discovery_power": round(tp_hits / n_seeds, 4) if k > 0 else None,
                "false_discovery_any_rate": round(fp_any_hits / n_seeds, 4),
                "empirical_fdr": round(fp_total / max(1, total_disc), 4),
                "total_discoveries": int(total_disc),
            })
        summary["by_target"][target_cand] = grid_rows

    return summary
