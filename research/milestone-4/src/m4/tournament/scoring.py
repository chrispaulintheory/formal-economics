"""Forecast scoring metrics, probabilistic scores, and overlapping-horizon HAC Diebold-Mariano tests."""
from __future__ import annotations

import math
from typing import Dict, List, Optional, Tuple

import numpy as np
from scipy.stats import norm, t as student_t


def gaussian_crps(y: float, mu: float, sigma: float) -> float:
    """Exact closed-form Continuous Ranked Probability Score for N(mu, sigma^2). Lower is better."""
    s = max(1e-4, float(sigma))
    z = (float(y) - float(mu)) / s
    return float(s * (z * (2.0 * norm.cdf(z) - 1.0) + 2.0 * norm.pdf(z) - 1.0 / math.sqrt(math.pi)))


def gaussian_nll(y: float, mu: float, sigma: float) -> float:
    """Gaussian Negative Log Predictive Density (log score). Lower is better."""
    s = max(1e-4, float(sigma))
    z = (float(y) - float(mu)) / s
    return float(0.5 * math.log(2.0 * math.pi) + math.log(s) + 0.5 * z * z)


def score_forecast_records(records: List[dict]) -> dict:
    """Compute full suite of deterministic and probabilistic forecast accuracy scores.
    Each record has: actual, point, std, lo80, hi80, lo95, hi95, origin_pi."""
    if not records:
        return {"n": 0}
    actual = np.array([r["actual"] for r in records], dtype=float)
    point = np.array([r["point"] for r in records], dtype=float)
    std = np.array([max(0.1, r["std"]) for r in records], dtype=float)
    err = point - actual
    rmse = float(np.sqrt(np.mean(err ** 2)))
    mae = float(np.mean(np.abs(err)))
    bias = float(np.mean(err))

    # Directional accuracy: sign(point - origin_pi) == sign(actual - origin_pi)
    dir_hits = []
    for r in records:
        if "origin_pi" in r and np.isfinite(r["origin_pi"]):
            d_act = r["actual"] - r["origin_pi"]
            d_pred = r["point"] - r["origin_pi"]
            if abs(d_act) > 1e-6:
                dir_hits.append(1.0 if (d_act * d_pred > 0) else 0.0)
    dir_acc = float(np.mean(dir_hits)) if dir_hits else float("nan")

    cov80 = float(np.mean([(r["lo80"] <= r["actual"] <= r["hi80"]) for r in records]))
    cov95 = float(np.mean([(r["lo95"] <= r["actual"] <= r["hi95"]) for r in records]))
    crps = float(np.mean([gaussian_crps(r["actual"], r["point"], r["std"]) for r in records]))
    nll = float(np.mean([gaussian_nll(r["actual"], r["point"], r["std"]) for r in records]))

    # Out-of-sample R^2 relative to actual mean (diagnostic)
    ss_res = float(np.sum(err ** 2))
    ss_tot = float(np.sum((actual - np.mean(actual)) ** 2))
    oos_r2 = 1.0 - ss_res / ss_tot if ss_tot > 1e-9 else float("nan")

    return {
        "n": int(len(records)),
        "rmse": round(rmse, 4),
        "mae": round(mae, 4),
        "bias": round(bias, 4),
        "dir_acc": round(dir_acc, 4) if np.isfinite(dir_acc) else None,
        "cov80": round(cov80, 4),
        "cov95": round(cov95, 4),
        "crps": round(crps, 4),
        "log_score": round(nll, 4),
        "oos_r2": round(oos_r2, 4) if np.isfinite(oos_r2) else None,
    }


def diebold_mariano_hln(
    err_model: np.ndarray,
    err_bench: np.ndarray,
    horizon: int = 1,
    loss: str = "mse",
) -> dict:
    """Diebold-Mariano (1995) test with Harvey-Leybourne-Newbold (1997) finite-sample
    correction and Newey-West Bartlett HAC variance estimator (lag L = horizon - 1)
    accounting for overlapping multi-step forecast horizons.

    Loss differential d_t = L(err_model_t) - L(err_bench_t).
    Negative DM stat => model has LOWER loss (better) than benchmark.
    """
    e1 = np.asarray(err_model, dtype=float)
    e2 = np.asarray(err_bench, dtype=float)
    mask = np.isfinite(e1) & np.isfinite(e2)
    e1, e2 = e1[mask], e2[mask]
    T = len(e1)
    if T < 5:
        return {"dm_stat": None, "p_value": None, "mean_loss_diff": None, "n": T, "effective_n": round(T / max(1, horizon), 2)}

    if loss == "mse":
        d = e1 ** 2 - e2 ** 2
    elif loss == "mae":
        d = np.abs(e1) - np.abs(e2)
    else:
        raise ValueError(f"Unknown loss: {loss}")

    d_bar = float(np.mean(d))
    dm_c = d - d_bar
    # Bartlett-weighted Newey-West HAC long-run variance for MA(h-1) overlapping errors
    L = max(0, int(horizon) - 1)
    gamma0 = float(np.dot(dm_c, dm_c) / T)
    lrv = gamma0
    for k in range(1, min(L + 1, T - 1)):
        w = 1.0 - k / (L + 1.0)
        gk = float(np.dot(dm_c[k:], dm_c[:-k]) / T)
        lrv += 2.0 * w * gk
    # Guarantee positive variance floor
    lrv = max(lrv, 1e-12)
    var_dbar = lrv / T
    dm_raw = d_bar / math.sqrt(var_dbar)
    # Harvey-Leybourne-Newbold (1997) small-sample scaling factor
    h = max(1, int(horizon))
    hln_factor_sq = max(1e-6, (T + 1.0 - 2.0 * h + (h * (h - 1.0)) / T) / T)
    dm_hln = dm_raw * math.sqrt(hln_factor_sq)
    p_val = float(2.0 * student_t.sf(abs(dm_hln), df=max(1, T - 1)))
    return {
        "dm_stat": round(float(dm_hln), 4),
        "p_value": round(p_val, 4),
        "mean_loss_diff": round(d_bar, 4),
        "n": int(T),
        "effective_n": round(T / h, 2),
    }


def holm_bonferroni(p_values: List[float]) -> List[float]:
    """Holm-Bonferroni step-down family-wise error rate (FWER) adjusted p-values."""
    m = len(p_values)
    if m == 0:
        return []
    order = np.argsort(p_values)
    adj = np.ones(m, dtype=float)
    running_max = 0.0
    for rank, idx in enumerate(order):
        val = min(1.0, float(p_values[idx]) * (m - rank))
        running_max = max(running_max, val)
        adj[idx] = running_max
    return [round(float(x), 5) for x in adj]


def benjamini_hochberg(p_values: List[float]) -> List[float]:
    """Benjamini-Hochberg false discovery rate (FDR) adjusted q-values."""
    m = len(p_values)
    if m == 0:
        return []
    order = np.argsort(p_values)
    adj = np.ones(m, dtype=float)
    running_min = 1.0
    for rank in range(m - 1, -1, -1):
        idx = order[rank]
        val = min(1.0, float(p_values[idx]) * m / (rank + 1.0))
        running_min = min(running_min, val)
        adj[idx] = running_min
    return [round(float(x), 5) for x in adj]
