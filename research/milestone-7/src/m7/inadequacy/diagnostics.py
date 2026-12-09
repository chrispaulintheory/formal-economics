"""Nuisance-Robust Model Inadequacy Diagnosis (Milestone 7 §12).

Replaces Milestone 6's non-specific `TRUE_MECHANISM_LIKELY_OUTSIDE_LIBRARY` flag
(which fired 10/10 times when the mechanism was correct and only noise SDs were 1.35x).

Structured 5-stage diagnostic hierarchy BEFORE any missing-mechanism attribution:
  1. Effective sample size & serial dependence (AR(1) Bartlett inflation factor).
  2. Noise scale / variance mismatch (compare scale-invariant correlation structure
     against model structural correlations; allow free diagonal variance scaling).
  3. Heavy-tailed / non-Gaussian distribution check (Student-t profile MLE vs Gaussian).
  4. Structural instability / variance-break check (split-sample covariance/slope shift).
  5. Structural mechanism / correlation adequacy (even after allowing parameter refit
     within each hypothesis's declared DAG/model class).

When goodness-of-fit fails and the cause cannot be cleanly resolved, returns:
  `MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED`
NEVER automatically claims a missing economic mechanism from raw GoF failure alone!
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import gammaln
from scipy.stats import chi2


class InadequacyClassification(str, Enum):
    ADEQUATE_FIT = "ADEQUATE_FIT"
    INCORRECT_NOISE_VARIANCE_OR_SCALE = "INCORRECT_NOISE_VARIANCE_OR_SCALE"
    INCORRECT_NOISE_DISTRIBUTION_HEAVY_TAILS = "INCORRECT_NOISE_DISTRIBUTION_HEAVY_TAILS"
    SERIAL_DEPENDENCE_DETECTED = "SERIAL_DEPENDENCE_DETECTED"
    VARIANCE_REGIME_BREAK = "VARIANCE_REGIME_BREAK"
    STRUCTURAL_INSTABILITY_OR_REGIME_CHANGE = "STRUCTURAL_INSTABILITY_OR_REGIME_CHANGE"
    INCORRECT_PARAMETER_VALUES = "INCORRECT_PARAMETER_VALUES"
    MEASUREMENT_ERROR_MISMATCH = "MEASUREMENT_ERROR_MISMATCH"
    OMITTED_MECHANISM_OR_STRUCTURAL_PATH_CANDIDATE = "OMITTED_MECHANISM_OR_STRUCTURAL_PATH_CANDIDATE"
    MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED = "MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED"


def estimate_effective_sample_size(X: np.ndarray) -> Tuple[float, float]:
    """Estimate max lag-1 autocorrelation across columns and Bartlett effective sample size N_eff."""
    n, d = X.shape
    if n < 12:
        return float(n), 0.0
    rhos = []
    for j in range(d):
        col = X[:, j]
        c0 = col[:-1] - np.mean(col[:-1])
        c1 = col[1:] - np.mean(col[1:])
        den = math.sqrt(max(1e-24, float(np.sum(c0 ** 2) * np.sum(c1 ** 2))))
        rhos.append(float(np.sum(c0 * c1) / den))
    max_abs_rho = float(max(abs(r) for r in rhos)) if rhos else 0.0
    # Effective sample size factor (1 - rho) / (1 + rho) for AR(1) dependence
    rho_clamped = min(0.92, max(0.0, max_abs_rho))
    if rho_clamped < 0.15:
        return float(n), round(max_abs_rho, 4)
    n_eff = max(8.0, float(n) * (1.0 - rho_clamped) / (1.0 + rho_clamped))
    return round(n_eff, 2), round(max_abs_rho, 4)


def _gaussian_ll(X: np.ndarray, mu: np.ndarray, sigma: np.ndarray) -> float:
    n, d = X.shape
    S = 0.5 * (sigma + sigma.T)
    sign, logdet = np.linalg.slogdet(S)
    if sign <= 0:
        return -1e12
    inv_s = np.linalg.inv(S)
    diff = X - mu[None, :]
    quad = float(np.trace(inv_s @ (diff.T @ diff)))
    return float(-0.5 * (n * d * math.log(2.0 * math.pi) + n * logdet + quad))


def _multivariate_t_ll(X: np.ndarray, mu: np.ndarray, scale_mat: np.ndarray, nu: float) -> float:
    """Exact multivariate Student-t log-likelihood (scale_mat = (nu-2)/nu * cov when nu > 2)."""
    n, d = X.shape
    S = 0.5 * (scale_mat + scale_mat.T)
    sign, logdet = np.linalg.slogdet(S)
    if sign <= 0:
        return -1e12
    inv_s = np.linalg.inv(S)
    diff = X - mu[None, :]
    maha = np.einsum("ij,jk,ik->i", diff, inv_s, diff)
    c = (
        gammaln(0.5 * (nu + d))
        - gammaln(0.5 * nu)
        - 0.5 * d * math.log(nu * math.pi)
        - 0.5 * logdet
    )
    return float(n * c - 0.5 * (nu + d) * np.sum(np.log1p(np.maximum(maha, 0.0) / nu)))


def _cov_to_corr(S: np.ndarray) -> np.ndarray:
    sd = np.sqrt(np.maximum(np.diag(S), 1e-12))
    R = S / np.outer(sd, sd)
    np.fill_diagonal(R, 1.0)
    return 0.5 * (R + R.T)


def _corr_fit_lrt(X: np.ndarray, R_model: np.ndarray, n_eff: float) -> Tuple[float, float, float]:
    """Scale-invariant covariance goodness-of-fit: optimize diagonal variances s_j > 0
    while holding the model's structural correlation matrix R_model FIXED!
    Returns (lrt_stat_neff, p_value, max_corr_gap).
    """
    n, d = X.shape
    m_hat = np.mean(X, axis=0)
    S_hat = np.cov(X, rowvar=False, bias=True)
    if S_hat.ndim == 0:
        S_hat = np.array([[float(S_hat)]])
    S_hat = 0.5 * (S_hat + S_hat.T) + 1e-8 * np.eye(d)
    sd_hat = np.sqrt(np.maximum(np.diag(S_hat), 1e-10))
    R_hat = _cov_to_corr(S_hat)
    max_corr_gap = float(np.max(np.abs(R_hat - R_model))) if d > 1 else 0.0

    # Rescaled covariance preserving exact model correlation structure R_model
    S_rescaled = np.outer(sd_hat, sd_hat) * R_model
    S_rescaled = 0.5 * (S_rescaled + S_rescaled.T)
    eigmin = float(np.min(np.linalg.eigvalsh(S_rescaled)))
    if eigmin < 1e-8:
        S_rescaled = S_rescaled + (1e-6 - min(0.0, eigmin)) * np.eye(d)

    # Wishart / Gaussian KL divergence between R_hat and R_model scaled by N_eff
    inv_m = np.linalg.inv(S_rescaled)
    _, ld_m = np.linalg.slogdet(S_rescaled)
    _, ld_h = np.linalg.slogdet(S_hat)
    kl_corr = max(0.0, 0.5 * (float(np.trace(inv_m @ S_hat)) - d + float(ld_m - ld_h)))
    lrt_corr = 2.0 * n_eff * kl_corr
    df_corr = max(1, d * (d - 1) // 2)
    p_corr = float(chi2.sf(lrt_corr, df=df_corr))
    return round(lrt_corr, 4), round(p_corr, 6), round(max_corr_gap, 4)


def _split_sample_break_test(X: np.ndarray, n_eff: float) -> Dict[str, Any]:
    """Detect variance break vs structural correlation break between first and second half."""
    n, d = X.shape
    if n < 30:
        return {"applicable": False, "variance_break": False, "correlation_break": False}
    mid = n // 2
    X1, X2 = X[:mid], X[mid:]
    S1 = np.cov(X1, rowvar=False, bias=True)
    S2 = np.cov(X2, rowvar=False, bias=True)
    if S1.ndim == 0:
        S1, S2 = np.array([[float(S1)]]), np.array([[float(S2)]])
    S1 = 0.5 * (S1 + S1.T) + 1e-8 * np.eye(d)
    S2 = 0.5 * (S2 + S2.T) + 1e-8 * np.eye(d)
    S_pool = 0.5 * (S1 + S2)
    _, ld1 = np.linalg.slogdet(S1)
    _, ld2 = np.linalg.slogdet(S2)
    _, ldp = np.linalg.slogdet(S_pool)
    scale = n_eff / max(float(n), 1.0)
    box_stat = max(0.0, scale * (n * ldp - mid * ld1 - (n - mid) * ld2))
    df_b = max(1, d * (d + 1) // 2)
    p_cov_break = float(chi2.sf(box_stat, df=df_b))

    var_ratios = np.diag(S2) / np.maximum(np.diag(S1), 1e-10)
    max_var_ratio = float(np.max(np.maximum(var_ratios, 1.0 / np.maximum(var_ratios, 1e-10))))
    R1 = _cov_to_corr(S1)
    R2 = _cov_to_corr(S2)
    max_corr_shift = float(np.max(np.abs(R1 - R2))) if d > 1 else 0.0
    return {
        "applicable": True,
        "box_m_stat": round(box_stat, 3),
        "p_cov_break": round(p_cov_break, 6),
        "max_variance_ratio": round(max_var_ratio, 3),
        "max_corr_shift": round(max_corr_shift, 4),
        "variance_break": bool(p_cov_break < 1e-3 and max_var_ratio >= 1.65 and max_corr_shift < 0.25),
        "correlation_break": bool(p_cov_break < 1e-3 and max_corr_shift >= 0.25),
    }


def diagnose_model_inadequacy(
    df: pd.DataFrame,
    vars_list: Sequence[str],
    candidate_moments: Dict[str, List[Tuple[np.ndarray, np.ndarray]]],
    candidate_free_corr_fn: Optional[Dict[str, Any]] = None,
    raw_alpha: float = 1e-3,
) -> Dict[str, Any]:
    """Run nuisance-robust model inadequacy diagnosis across a library of candidate models.

    Parameters
    ----------
    df : observed DataFrame
    vars_list : observed variables to evaluate
    candidate_moments : dict mapping hypothesis_id -> list of (mu, Sigma) draws from its prior
    candidate_free_corr_fn : optional dict mapping hypothesis_id -> callable(X) -> (best_R_free, best_corr_gap_free)
        allowing parameter refit within each hypothesis's declared DAG structure before attributing
        correlation misfit to a missing mechanism vs incorrect parameter values.

    Returns a detailed structured diagnosis distinguishing nuisance misspecifications
    (scale, heavy tails, autocorrelation, variance break, wrong parameters) from
    structural mechanism inadequacy and unresolved inadequacy!
    """
    present = [v for v in vars_list if v in df.columns]
    if not present:
        return {
            "ok": False,
            "classification": InadequacyClassification.MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED.value,
            "cause_resolved": False,
            "reason": "no_overlapping_variables",
        }
    sub = df[present].apply(pd.to_numeric, errors="coerce").dropna()
    X = sub.values.astype(float)
    n, d = X.shape
    if n < 12:
        return {
            "ok": False,
            "classification": InadequacyClassification.MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED.value,
            "cause_resolved": False,
            "reason": "insufficient_observations",
        }

    n_eff, max_abs_rho = estimate_effective_sample_size(X)
    m_hat = np.mean(X, axis=0)
    S_hat = np.cov(X, rowvar=False, bias=True)
    if S_hat.ndim == 0:
        S_hat = np.array([[float(S_hat)]])
    S_hat = 0.5 * (S_hat + S_hat.T) + 1e-8 * np.eye(d)
    ll_sat = _gaussian_ll(X, m_hat, S_hat)

    # Evaluate every hypothesis under (a) raw Gaussian, (b) N_eff-adjusted Gaussian,
    # (c) scale-free correlation fit, and (d) Student-t heavy-tail fit!
    per_hyp: Dict[str, Dict[str, Any]] = {}
    for hid, draws in sorted(candidate_moments.items()):
        best_ll = -1e18
        best_mu, best_S = draws[0]
        for mu, S in draws:
            ll = _gaussian_ll(X, mu, S)
            if ll > best_ll:
                best_ll = ll
                best_mu, best_S = mu, S

        # Also search best correlation match across prior draws (in case scale is off so raw LL picked poorly!)
        best_corr_p = -1.0
        best_corr_lrt = 1e9
        best_corr_gap = 1e9
        best_R_draw = _cov_to_corr(best_S)
        for mu, S in draws:
            Rm = _cov_to_corr(S)
            lrt_c, p_c, gap_c = _corr_fit_lrt(X, Rm, n_eff)
            if gap_c < best_corr_gap:
                best_corr_gap = gap_c
                best_corr_lrt = lrt_c
                best_corr_p = p_c
                best_R_draw = Rm

        df_full = d + d * (d + 1) // 2
        lrt_raw = max(0.0, 2.0 * (ll_sat - best_ll))
        p_raw = float(chi2.sf(lrt_raw, df=df_full))
        kl_per_obs = float((ll_sat - best_ll) / max(n, 1))

        # Effective-sample-size adjusted LRT
        lrt_neff = lrt_raw * (n_eff / max(float(n), 1.0))
        p_neff = float(chi2.sf(lrt_neff, df=df_full))

        # Variance scale ratio
        sd_hat = np.sqrt(np.maximum(np.diag(S_hat), 1e-10))
        sd_mod = np.sqrt(np.maximum(np.diag(best_S), 1e-10))
        scale_ratios = sd_hat / sd_mod
        max_sd_mismatch = float(np.max(np.maximum(scale_ratios, 1.0 / np.maximum(scale_ratios, 1e-10))))

        # Heavy-tail check (Student-t profile MLE on whitened rescaled covariance)
        S_resc = np.outer(sd_hat, sd_hat) * best_R_draw
        S_resc = 0.5 * (S_resc + S_resc.T) + 1e-6 * np.eye(d)
        ll_gauss_resc = _gaussian_ll(X, m_hat, S_resc)
        best_nu = float("inf")
        best_t_ll = ll_gauss_resc
        for nu in (2.5, 3.5, 5.0, 8.0, 15.0):
            # Scale matrix for Student-t matching sample variance when nu > 2
            scale_t = S_resc * ((nu - 2.0) / nu)
            tll = _multivariate_t_ll(X, m_hat, scale_t, nu)
            if tll > best_t_ll:
                best_t_ll = tll
                best_nu = nu
        delta_t_ll = float(best_t_ll - ll_gauss_resc)
        heavy_tails_favored = bool(best_nu <= 10.0 and (2.0 * delta_t_ll > math.log(max(n, 2)) + 6.0))

        # Optional free-parameter DAG refit check (separates wrong parameter values from wrong DAG structure!)
        free_corr_gap = best_corr_gap
        free_corr_p = best_corr_p
        if candidate_free_corr_fn and hid in candidate_free_corr_fn:
            try:
                R_free = candidate_free_corr_fn[hid](X)
                if R_free is not None:
                    _, p_f, gap_f = _corr_fit_lrt(X, R_free, n_eff)
                    free_corr_gap = min(best_corr_gap, gap_f)
                    free_corr_p = max(best_corr_p, p_f)
            except Exception:
                pass

        per_hyp[hid] = {
            "raw_lrt": round(lrt_raw, 3),
            "raw_p": round(p_raw, 6),
            "kl_per_obs": round(kl_per_obs, 4),
            "neff_lrt": round(lrt_neff, 3),
            "neff_p": round(p_neff, 6),
            "corr_lrt_neff": best_corr_lrt,
            "corr_p_neff": best_corr_p,
            "max_corr_gap": best_corr_gap,
            "free_param_corr_gap": round(free_corr_gap, 4),
            "free_param_corr_p": round(free_corr_p, 6),
            "max_sd_mismatch_ratio": round(max_sd_mismatch, 3),
            "student_t_best_nu": best_nu if np.isfinite(best_nu) else "inf",
            "student_t_ll_gain": round(delta_t_ll, 3),
            "heavy_tails_favored": heavy_tails_favored,
        }

    break_info = _split_sample_break_test(X, n_eff)

    # Decision tree across the best-fitting hypotheses:
    best_neff_p = max(h["neff_p"] for h in per_hyp.values())
    best_raw_p = max(h["raw_p"] for h in per_hyp.values())
    best_corr_p = max(h["corr_p_neff"] for h in per_hyp.values())
    min_corr_gap = min(h["max_corr_gap"] for h in per_hyp.values())
    min_free_corr_gap = min(h["free_param_corr_gap"] for h in per_hyp.values())
    best_free_corr_p = max(h["free_param_corr_p"] for h in per_hyp.values())
    any_heavy_tails = any(h["heavy_tails_favored"] for h in per_hyp.values())
    best_hyp_by_corr = min(per_hyp.keys(), key=lambda k: per_hyp[k]["max_corr_gap"])
    best_sd_mismatch = per_hyp[best_hyp_by_corr]["max_sd_mismatch_ratio"]

    # Stage 2: Structural correlation break vs Variance break vs Heavy tails (model-comparison BIC)
    # Compare exact log-likelihood gain of two-regime variance break vs heavy-tailed Student-t!
    var_break_ll_gain = 0.5 * float(break_info.get("box_m_stat", 0.0)) if break_info.get("applicable") else 0.0
    best_t_ll_gain = max(float(h["student_t_ll_gain"]) for h in per_hyp.values())

    if best_raw_p >= raw_alpha and min_corr_gap < 0.20 and not break_info.get("correlation_break"):
        classification = InadequacyClassification.ADEQUATE_FIT
        cause_resolved = True
        structural_inadequacy = False
        note = f"At least one hypothesis fits adequately (best raw p={best_raw_p:.4f}, min corr gap={min_corr_gap:.3f})."

    elif break_info.get("correlation_break") and not (any_heavy_tails and best_t_ll_gain > var_break_ll_gain + 4.0):
        classification = InadequacyClassification.STRUCTURAL_INSTABILITY_OR_REGIME_CHANGE
        cause_resolved = True
        structural_inadequacy = True
        note = (
            f"Structural correlation regime change across halves (corr shift={break_info['max_corr_shift']}, "
            f"Box-M p={break_info['p_cov_break']})."
        )

    elif break_info.get("variance_break") and (var_break_ll_gain >= best_t_ll_gain) and best_corr_p >= raw_alpha and min_corr_gap < 0.20:
        classification = InadequacyClassification.VARIANCE_REGIME_BREAK
        cause_resolved = True
        structural_inadequacy = False
        note = (
            f"Variance regime break detected across halves (max var ratio={break_info['max_variance_ratio']}, "
            f"corr shift={break_info['max_corr_shift']}); structural correlations remain consistent with {best_hyp_by_corr}."
        )

    # Stage 3: Pure serial dependence (AR rows inflated raw LRT, but N_eff-adjusted fit passes!)
    elif max_abs_rho >= 0.30 and (best_neff_p >= raw_alpha or (best_corr_p >= raw_alpha and min_corr_gap < 0.22)):
        classification = InadequacyClassification.SERIAL_DEPENDENCE_DETECTED
        cause_resolved = True
        structural_inadequacy = False
        note = (
            f"Strong serial dependence detected (max |rho_1|={max_abs_rho:.2f}, N_eff={n_eff:.1f}/{n}); "
            "after autocorrelation adjustment, structural correlation structure fits the library."
        )

    # Stage 4: Heavy-tailed noise (Student-t clearly beats Gaussian while correlations match!)
    elif any_heavy_tails and (best_corr_p >= raw_alpha or min_corr_gap < 0.22):
        classification = InadequacyClassification.INCORRECT_NOISE_DISTRIBUTION_HEAVY_TAILS
        cause_resolved = True
        structural_inadequacy = False
        note = (
            f"Heavy-tailed innovations favored over Gaussian (Student-t nu={per_hyp[best_hyp_by_corr]['student_t_best_nu']}), "
            f"while structural correlations match {best_hyp_by_corr} (gap={min_corr_gap:.3f}). NOT a missing mechanism!"
        )

    # Stage 5: Pure noise variance / scale mismatch (raw Gaussian failed, but scale-invariant correlations pass!)
    elif (best_corr_p >= raw_alpha or min_corr_gap < 0.16) and best_sd_mismatch >= 1.15:
        classification = InadequacyClassification.INCORRECT_NOISE_VARIANCE_OR_SCALE
        cause_resolved = True
        structural_inadequacy = False
        note = (
            f"Noise variance/scale mismatch (max SD ratio={best_sd_mismatch:.2f}), while scale-invariant "
            f"correlation structure matches {best_hyp_by_corr} (corr p={best_corr_p:.4f}, gap={min_corr_gap:.3f}). "
            "NOT a missing economic mechanism!"
        )

    # Stage 6: Wrong parameter values within a declared DAG (prior draws missed, free DAG refit passes statistically!)
    elif candidate_free_corr_fn and (best_free_corr_p >= raw_alpha and min_free_corr_gap < 0.16) and min_corr_gap >= 0.16:
        classification = InadequacyClassification.INCORRECT_PARAMETER_VALUES
        cause_resolved = True
        structural_inadequacy = False
        note = (
            f"Prior parameter draws missed empirical correlations (gap={min_corr_gap:.3f}), "
            f"but refitting edge weights within the existing DAG passes (p={best_free_corr_p:.4f}, gap={min_free_corr_gap:.3f})."
        )

    # Stage 7: Structural correlation mismatch persists AFTER all nuisance extensions (scale, heavy tails, N_eff, free refit)!
    elif best_free_corr_p < raw_alpha and min_free_corr_gap >= 0.10:
        if candidate_free_corr_fn:
            classification = InadequacyClassification.OMITTED_MECHANISM_OR_STRUCTURAL_PATH_CANDIDATE
            cause_resolved = True
            structural_inadequacy = True
            note = (
                f"Scale-invariant correlation structure fails EVERY hypothesis even after nuisance extensions "
                f"(N_eff={n_eff:.1f}, free-refit corr gap={min_free_corr_gap:.3f}, p={best_free_corr_p:.5f}). "
                "Consistent with an omitted structural path or mechanism (still conditional on linear/measurement assumptions)."
            )
        else:
            # Without testing free DAG refit or specific alternatives, we MUST NOT claim a missing mechanism!
            classification = InadequacyClassification.MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED
            cause_resolved = False
            structural_inadequacy = True
            note = (
                f"Model inadequacy persists after scale/tail/autocorrelation checks (corr gap={min_corr_gap:.3f}, "
                f"p={best_corr_p:.5f}), but parameter misspecification vs omitted mechanism vs nonlinearity cannot be resolved."
            )
    else:
        classification = InadequacyClassification.MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED
        cause_resolved = False
        structural_inadequacy = True
        note = (
            f"Goodness-of-fit tension detected (best raw p={best_raw_p:.5f}, best corr gap={min_corr_gap:.3f}), "
            "but available diagnostics do not uniquely resolve the cause."
        )

    return {
        "ok": True,
        "n": int(n),
        "d": int(d),
        "n_eff": n_eff,
        "max_abs_lag1_autocorr": max_abs_rho,
        "classification": classification.value,
        "cause_resolved": bool(cause_resolved),
        "structural_mechanism_inadequacy_suspected": bool(structural_inadequacy),
        "is_nuisance_only": classification in (
            InadequacyClassification.INCORRECT_NOISE_VARIANCE_OR_SCALE,
            InadequacyClassification.INCORRECT_NOISE_DISTRIBUTION_HEAVY_TAILS,
            InadequacyClassification.SERIAL_DEPENDENCE_DETECTED,
            InadequacyClassification.VARIANCE_REGIME_BREAK,
            InadequacyClassification.INCORRECT_PARAMETER_VALUES,
        ),
        "break_diagnostics": break_info,
        "per_hypothesis": per_hyp,
        "note": note,
    }
