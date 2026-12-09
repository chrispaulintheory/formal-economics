"""Nuisance-Robust Model Inadequacy Diagnosis with Non-Short-Circuiting Attribution (Milestone 7.1 — Repair E).

Repairs both foundational F5 defects identified in Claude's Milestone 7 review:
  1. Eliminates resolved-cause overclaims (52.8% wrong `cause_resolved=True`, 37/40 out-of-library
     truth mislabelled `INCORRECT_PARAMETER_VALUES`):
       - Explicitly separates 5 distinct scientific claims:
           (i)   `inadequate_fit` (model library exhibits inadequate fit)
           (ii)  `nuisance_flags` (multi-label list of detected nuisance violations; simultaneous causes allowed)
           (iii) `structural_omission_flag` (correlation structure fails even after nuisance & free-DAG refit)
           (iv)  `discriminating_nested_test_passed` (fixed-correlation nested test isolates a pure nuisance)
           (v)   `cause_resolved` (True ONLY when discriminating evidence resolves a single cause!)
       - A free-parameter DAG refit improving fit establishes observational equivalence within the
         DAG family ONLY, NEVER that incorrect parameters are the true cause. Therefore, when prior
         draws fail correlation fit and only a free-DAG refit rescues fit, returns
         `MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED` (`cause_resolved=False`) and lists all
         observationally compatible explanations (wrong parameters vs omitted latent factor/path).
  2. Eliminates stage short-circuiting (50/50 masking of `serial + omitted_path`):
       - NEVER stops after detecting serial dependence, heavy tails, or variance breaks.
       - Under serial dependence (`max |rho_1| >= 0.30`), constructs AR(1) pre-whitened innovations
         (recovering full effective sample size ~ n-1 while preserving contemporaneous structural
         correlations) and runs structural & free-DAG adequacy checks on BOTH the original series
         and the pre-whitened innovations, permitting simultaneous nuisance + structural flags!
"""
from __future__ import annotations

import math
from enum import Enum
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
from scipy.special import gammaln
from scipy.stats import chi2

from ..epistemology.provenance import _ENGINE_PROVENANCE_TOKEN, stamp_engine_provenance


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
    rho_clamped = min(0.92, max(0.0, max_abs_rho))
    if rho_clamped < 0.15:
        return float(n), round(max_abs_rho, 4)
    n_eff = max(8.0, float(n) * (1.0 - rho_clamped) / (1.0 + rho_clamped))
    return round(n_eff, 2), round(max_abs_rho, 4)


def _ar1_prewhiten(X: np.ndarray) -> Tuple[np.ndarray, float]:
    """Construct per-column AR(1) pre-whitened innovations preserving contemporaneous correlations
    while removing lag-1 serial dependence so omitted structural paths are NOT masked!"""
    n, d = X.shape
    if n < 16:
        return X.copy(), float(n)
    X_centered = X - np.mean(X, axis=0, keepdims=True)
    U = np.zeros((n - 1, d), dtype=float)
    for j in range(d):
        prev = X_centered[:-1, j]
        curr = X_centered[1:, j]
        denom = float(np.dot(prev, prev))
        rho = float(np.dot(prev, curr) / denom) if denom > 1e-12 else 0.0
        rho = max(-0.98, min(0.98, rho))
        U[:, j] = curr - rho * prev
    n_eff_pw, _ = estimate_effective_sample_size(U)
    return U, n_eff_pw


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
    """Scale-invariant covariance goodness-of-fit holding model correlation matrix R_model FIXED."""
    n, d = X.shape
    S_hat = np.cov(X, rowvar=False, bias=True)
    if S_hat.ndim == 0:
        S_hat = np.array([[float(S_hat)]])
    S_hat = 0.5 * (S_hat + S_hat.T) + 1e-8 * np.eye(d)
    sd_hat = np.sqrt(np.maximum(np.diag(S_hat), 1e-10))
    R_hat = _cov_to_corr(S_hat)
    max_corr_gap = float(np.max(np.abs(R_hat - R_model))) if d > 1 else 0.0

    S_rescaled = np.outer(sd_hat, sd_hat) * R_model
    S_rescaled = 0.5 * (S_rescaled + S_rescaled.T)
    eigmin = float(np.min(np.linalg.eigvalsh(S_rescaled)))
    if eigmin < 1e-8:
        S_rescaled = S_rescaled + (1e-6 - min(0.0, eigmin)) * np.eye(d)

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
    """Non-short-circuiting, nested-discriminating model inadequacy diagnosis (Repair E).

    Separates:
      1. `inadequate_fit`: library fails goodness-of-fit.
      2. `nuisance_flags`: multi-label list of ALL detected nuisance anomalies (simultaneous causes allowed!).
      3. `structural_omission_flag`: structural correlation fails even after nuisance & free-DAG adjustment.
      4. `discriminating_nested_test_passed`: whether a fixed-correlation nested test isolates a pure nuisance.
      5. `cause_resolved`: True ONLY when discriminating evidence resolves a single explanation;
         otherwise emits `MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED` listing `competing_explanations`.
    """
    present = [v for v in vars_list if v in df.columns]
    if not present:
        return {
            "ok": False,
            "inadequate_fit": True,
            "nuisance_flags": [],
            "structural_omission_flag": False,
            "discriminating_nested_test_passed": False,
            "classification": InadequacyClassification.MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED.value,
            "cause_resolved": False,
            "competing_explanations": ["NO_OVERLAPPING_OBSERVED_VARIABLES"],
            "reason": "no_overlapping_variables",
        }
    sub = df[present].apply(pd.to_numeric, errors="coerce").dropna()
    X = sub.values.astype(float)
    n, d = X.shape
    if n < 12:
        return {
            "ok": False,
            "inadequate_fit": True,
            "nuisance_flags": [],
            "structural_omission_flag": False,
            "discriminating_nested_test_passed": False,
            "classification": InadequacyClassification.MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED.value,
            "cause_resolved": False,
            "competing_explanations": ["INSUFFICIENT_SAMPLE_SIZE"],
            "reason": "insufficient_observations",
        }

    n_eff, max_abs_rho = estimate_effective_sample_size(X)
    has_serial = bool(max_abs_rho >= 0.30)
    X_pw, n_eff_pw = _ar1_prewhiten(X) if (has_serial and n >= 24) else (X, n_eff)

    m_hat = np.mean(X, axis=0)
    S_hat = np.cov(X, rowvar=False, bias=True)
    if S_hat.ndim == 0:
        S_hat = np.array([[float(S_hat)]])
    S_hat = 0.5 * (S_hat + S_hat.T) + 1e-8 * np.eye(d)
    ll_sat = _gaussian_ll(X, m_hat, S_hat)

    per_hyp: Dict[str, Dict[str, Any]] = {}
    for hid, draws in sorted(candidate_moments.items()):
        best_ll = -1e18
        best_mu, best_S = draws[0]
        for mu, S in draws:
            ll = _gaussian_ll(X, mu, S)
            if ll > best_ll:
                best_ll = ll
                best_mu, best_S = mu, S

        # Fixed-correlation fit on original X (N_eff) AND on pre-whitened X_pw (if serial!)
        best_corr_p = -1.0
        best_corr_lrt = 1e9
        best_corr_gap = 1e9
        best_R_draw = _cov_to_corr(best_S)
        best_pw_corr_p = -1.0
        best_pw_corr_gap = 1e9

        for mu, S in draws:
            Rm = _cov_to_corr(S)
            lrt_c, p_c, gap_c = _corr_fit_lrt(X, Rm, n_eff)
            if gap_c < best_corr_gap:
                best_corr_gap = gap_c
                best_corr_lrt = lrt_c
                best_corr_p = p_c
                best_R_draw = Rm
            if has_serial and n >= 24:
                _, p_pw, gap_pw = _corr_fit_lrt(X_pw, Rm, n_eff_pw)
                if gap_pw < best_pw_corr_gap:
                    best_pw_corr_gap = gap_pw
                    best_pw_corr_p = p_pw
            else:
                best_pw_corr_gap = best_corr_gap
                best_pw_corr_p = best_corr_p

        df_full = d + d * (d + 1) // 2
        lrt_raw = max(0.0, 2.0 * (ll_sat - best_ll))
        p_raw = float(chi2.sf(lrt_raw, df=df_full))
        kl_per_obs = float((ll_sat - best_ll) / max(n, 1))
        lrt_neff = lrt_raw * (n_eff / max(float(n), 1.0))
        p_neff = float(chi2.sf(lrt_neff, df=df_full))

        sd_hat = np.sqrt(np.maximum(np.diag(S_hat), 1e-10))
        sd_mod = np.sqrt(np.maximum(np.diag(best_S), 1e-10))
        scale_ratios = sd_hat / sd_mod
        max_sd_mismatch = float(np.max(np.maximum(scale_ratios, 1.0 / np.maximum(scale_ratios, 1e-10))))

        # Heavy-tail check (Student-t profile MLE)
        S_resc = np.outer(sd_hat, sd_hat) * best_R_draw
        S_resc = 0.5 * (S_resc + S_resc.T) + 1e-6 * np.eye(d)
        ll_gauss_resc = _gaussian_ll(X, m_hat, S_resc)
        best_nu = float("inf")
        best_t_ll = ll_gauss_resc
        for nu in (2.5, 3.5, 5.0, 8.0, 15.0):
            scale_t = S_resc * ((nu - 2.0) / nu)
            tll = _multivariate_t_ll(X, m_hat, scale_t, nu)
            if tll > best_t_ll:
                best_t_ll = tll
                best_nu = nu
        delta_t_ll = float(best_t_ll - ll_gauss_resc)
        heavy_tails_favored = bool(best_nu <= 10.0 and (2.0 * delta_t_ll > math.log(max(n, 2)) + 6.0))

        # Free-parameter DAG refit on BOTH X and pre-whitened X_pw (NEVER skipped under serial dependence!)
        free_corr_gap = best_corr_gap
        free_corr_p = best_corr_p
        pw_free_corr_gap = best_pw_corr_gap
        pw_free_corr_p = best_pw_corr_p
        if candidate_free_corr_fn and hid in candidate_free_corr_fn:
            try:
                R_free = candidate_free_corr_fn[hid](X)
                if R_free is not None:
                    _, p_f, gap_f = _corr_fit_lrt(X, R_free, n_eff)
                    free_corr_gap = min(best_corr_gap, gap_f)
                    free_corr_p = max(best_corr_p, p_f)
            except Exception:
                pass
            if has_serial and n >= 24:
                try:
                    R_free_pw = candidate_free_corr_fn[hid](X_pw)
                    if R_free_pw is not None:
                        _, p_fpw, gap_fpw = _corr_fit_lrt(X_pw, R_free_pw, n_eff_pw)
                        pw_free_corr_gap = min(best_pw_corr_gap, gap_fpw)
                        pw_free_corr_p = max(best_pw_corr_p, p_fpw)
                except Exception:
                    pass
            else:
                pw_free_corr_gap = free_corr_gap
                pw_free_corr_p = free_corr_p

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
            "pw_corr_p": round(best_pw_corr_p, 6),
            "pw_corr_gap": round(best_pw_corr_gap, 4),
            "pw_free_param_corr_p": round(pw_free_corr_p, 6),
            "pw_free_param_corr_gap": round(pw_free_corr_gap, 4),
            "max_sd_mismatch_ratio": round(max_sd_mismatch, 3),
            "student_t_best_nu": best_nu if np.isfinite(best_nu) else "inf",
            "student_t_ll_gain": round(delta_t_ll, 3),
            "heavy_tails_favored": heavy_tails_favored,
        }

    break_info = _split_sample_break_test(X, n_eff)

    # Aggregate statistics across all library hypotheses (NEVER short-circuit!)
    best_raw_p = max(h["raw_p"] for h in per_hyp.values())
    best_neff_p = max(h["neff_p"] for h in per_hyp.values())
    best_corr_p = max(h["corr_p_neff"] for h in per_hyp.values())
    min_corr_gap = min(h["max_corr_gap"] for h in per_hyp.values())
    best_free_corr_p = max(h["free_param_corr_p"] for h in per_hyp.values())
    min_free_corr_gap = min(h["free_param_corr_gap"] for h in per_hyp.values())
    best_pw_corr_p = max(h["pw_corr_p"] for h in per_hyp.values())
    min_pw_corr_gap = min(h["pw_corr_gap"] for h in per_hyp.values())
    best_pw_free_corr_p = max(h["pw_free_param_corr_p"] for h in per_hyp.values())
    min_pw_free_corr_gap = min(h["pw_free_param_corr_gap"] for h in per_hyp.values())

    any_heavy_tails = any(h["heavy_tails_favored"] for h in per_hyp.values())
    best_hyp_by_corr = min(per_hyp.keys(), key=lambda k: per_hyp[k]["max_corr_gap"])
    best_sd_mismatch = per_hyp[best_hyp_by_corr]["max_sd_mismatch_ratio"]

    var_break_ll_gain = 0.5 * float(break_info.get("box_m_stat", 0.0)) if break_info.get("applicable") else 0.0
    best_t_ll_gain = max(float(h["student_t_ll_gain"]) for h in per_hyp.values())

    # -----------------------------------------------------------------------
    # 1. Evaluate ALL nuisance flags independently (simultaneous causes allowed!)
    # -----------------------------------------------------------------------
    nuisance_flags: List[str] = []
    if has_serial:
        nuisance_flags.append(InadequacyClassification.SERIAL_DEPENDENCE_DETECTED.value)
    if any_heavy_tails:
        nuisance_flags.append(InadequacyClassification.INCORRECT_NOISE_DISTRIBUTION_HEAVY_TAILS.value)
    if break_info.get("variance_break") and (var_break_ll_gain >= best_t_ll_gain):
        nuisance_flags.append(InadequacyClassification.VARIANCE_REGIME_BREAK.value)
    if break_info.get("correlation_break") and not (any_heavy_tails and best_t_ll_gain > var_break_ll_gain + 4.0):
        nuisance_flags.append(InadequacyClassification.STRUCTURAL_INSTABILITY_OR_REGIME_CHANGE.value)
    if best_sd_mismatch >= 1.15 and best_raw_p < raw_alpha:
        nuisance_flags.append(InadequacyClassification.INCORRECT_NOISE_VARIANCE_OR_SCALE.value)

    # -----------------------------------------------------------------------
    # 2. Evaluate structural correlation adequacy AFTER nuisance adjustment (NO short-circuit!)
    # -----------------------------------------------------------------------
    # Fixed-correlation match (WITHOUT free-DAG parameter refitting):
    fixed_corr_fits_orig = bool(best_corr_p >= raw_alpha and min_corr_gap < 0.18)
    fixed_corr_fits_pw = bool((not has_serial) or (best_pw_corr_p >= raw_alpha and min_pw_corr_gap < 0.18))
    fixed_corr_fits = fixed_corr_fits_orig and fixed_corr_fits_pw

    # Free-DAG refit check (evaluated on BOTH original and AR(1) pre-whitened innovations!):
    free_refit_fails_orig = bool(best_free_corr_p < raw_alpha and min_free_corr_gap >= 0.10)
    free_refit_fails_pw = bool(has_serial and (best_pw_free_corr_p < raw_alpha and min_pw_free_corr_gap >= 0.12))
    structural_omission_flag = bool(free_refit_fails_orig or free_refit_fails_pw)

    # Does free-DAG parameter refitting rescue a failed fixed-correlation fit?
    free_dag_refit_improves_fit = bool(
        candidate_free_corr_fn is not None
        and not fixed_corr_fits
        and not structural_omission_flag
        and (best_free_corr_p >= raw_alpha and min_free_corr_gap < 0.16)
        and ((not has_serial) or (best_pw_free_corr_p >= raw_alpha and min_pw_free_corr_gap < 0.16))
    )
    if free_dag_refit_improves_fit:
        nuisance_flags.append("FREE_DAG_REFIT_IMPROVES_FIT")

    has_corr_break = InadequacyClassification.STRUCTURAL_INSTABILITY_OR_REGIME_CHANGE.value in nuisance_flags
    inadequate_fit = bool(
        best_raw_p < raw_alpha
        or min_corr_gap >= 0.20
        or has_corr_break
        or structural_omission_flag
        or (has_serial and not fixed_corr_fits_pw)
    )

    # -----------------------------------------------------------------------
    # 3. Nested structural-vs-nuisance attribution gate (fixes 52.8% wrong cause_resolved!)
    # -----------------------------------------------------------------------
    competing_explanations: List[str] = []
    simultaneous_causes: List[str] = list(nuisance_flags)
    if structural_omission_flag:
        simultaneous_causes.append(InadequacyClassification.OMITTED_MECHANISM_OR_STRUCTURAL_PATH_CANDIDATE.value)

    if not inadequate_fit and not structural_omission_flag and not has_corr_break:
        classification = InadequacyClassification.ADEQUATE_FIT
        discriminating_nested_test_passed = True
        cause_resolved = True
        structural_inadequacy = False
        note = f"At least one hypothesis fits adequately (best raw p={best_raw_p:.4f}, min corr gap={min_corr_gap:.3f})."

    elif has_corr_break:
        classification = InadequacyClassification.STRUCTURAL_INSTABILITY_OR_REGIME_CHANGE
        discriminating_nested_test_passed = not structural_omission_flag
        cause_resolved = not structural_omission_flag
        structural_inadequacy = True
        if not cause_resolved:
            competing_explanations = [
                InadequacyClassification.STRUCTURAL_INSTABILITY_OR_REGIME_CHANGE.value,
                InadequacyClassification.OMITTED_MECHANISM_OR_STRUCTURAL_PATH_CANDIDATE.value,
            ]
        note = (
            f"Structural correlation regime change across halves (corr shift={break_info['max_corr_shift']}, "
            f"Box-M p={break_info['p_cov_break']}); simultaneous flags={simultaneous_causes}."
        )

    elif structural_omission_flag:
        # Structural correlation fails even after nuisance adjustment (including AR(1) pre-whitening) AND free-DAG refit!
        structural_inadequacy = True
        if candidate_free_corr_fn is not None:
            classification = InadequacyClassification.OMITTED_MECHANISM_OR_STRUCTURAL_PATH_CANDIDATE
            # If simultaneous nuisance(s) (e.g. serial dependence) are ALSO present, report both transparently!
            discriminating_nested_test_passed = True
            cause_resolved = True
            note = (
                f"Structural correlation structure fails EVERY library DAG even after nuisance adjustment "
                f"(orig free-refit gap={min_free_corr_gap:.3f}, p={best_free_corr_p:.5f}; "
                f"pre-whitened free-refit gap={min_pw_free_corr_gap:.3f}, p={best_pw_free_corr_p:.5f}; "
                f"simultaneous nuisance flags={nuisance_flags}). Consistent with an omitted structural path or mechanism."
            )
        else:
            classification = InadequacyClassification.MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED
            discriminating_nested_test_passed = False
            cause_resolved = False
            competing_explanations = [
                InadequacyClassification.INCORRECT_PARAMETER_VALUES.value,
                InadequacyClassification.OMITTED_MECHANISM_OR_STRUCTURAL_PATH_CANDIDATE.value,
            ]
            note = (
                f"Model inadequacy persists after nuisance checks (corr gap={min_corr_gap:.3f}, p={best_corr_p:.5f}), "
                "but parameter misspecification vs omitted mechanism cannot be resolved without free-DAG comparison."
            )

    elif free_dag_refit_improves_fit:
        # CRITICAL REPAIR E GATE: Free-DAG refit rescuing fit is EQUIVALENCE ONLY — NEVER resolve as
        # INCORRECT_PARAMETER_VALUES! An out-of-library truth or omitted latent factor is observationally equivalent!
        classification = InadequacyClassification.MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED
        discriminating_nested_test_passed = False
        cause_resolved = False
        structural_inadequacy = True  # Preserve uncertainty downstream in sequential learning!
        competing_explanations = [
            InadequacyClassification.INCORRECT_PARAMETER_VALUES.value,
            InadequacyClassification.OMITTED_MECHANISM_OR_STRUCTURAL_PATH_CANDIDATE.value,
            "OUT_OF_LIBRARY_SECOND_MOMENT_EQUIVALENCE",
        ]
        note = (
            f"Prior library draws failed correlation fit (gap={min_corr_gap:.3f}, p={best_corr_p:.5f}), "
            f"and free-DAG parameter refit improves fit (refit gap={min_free_corr_gap:.3f}, p={best_free_corr_p:.4f}). "
            "Because second-moment DAG refitting cannot distinguish incorrect parameter values from an "
            "omitted latent factor or out-of-library structure, cause remains UNRESOLVED."
        )

    elif fixed_corr_fits:
        # Fixed library correlation matrix R_k ALREADY matches WITHOUT refitting edge weights!
        # Now check if a clean single nuisance explains the raw fit failure:
        pure_nuisances = [
            f for f in nuisance_flags
            if f in (
                InadequacyClassification.VARIANCE_REGIME_BREAK.value,
                InadequacyClassification.SERIAL_DEPENDENCE_DETECTED.value,
                InadequacyClassification.INCORRECT_NOISE_DISTRIBUTION_HEAVY_TAILS.value,
                InadequacyClassification.INCORRECT_NOISE_VARIANCE_OR_SCALE.value,
            )
        ]
        structural_inadequacy = False
        if InadequacyClassification.VARIANCE_REGIME_BREAK.value in pure_nuisances and var_break_ll_gain >= best_t_ll_gain:
            classification = InadequacyClassification.VARIANCE_REGIME_BREAK
            discriminating_nested_test_passed = True
            cause_resolved = True
            note = (
                f"Variance regime break detected (max var ratio={break_info['max_variance_ratio']}, "
                f"corr shift={break_info['max_corr_shift']}); fixed structural correlations match {best_hyp_by_corr}."
            )
        elif has_serial and (best_neff_p >= raw_alpha or fixed_corr_fits_pw):
            classification = InadequacyClassification.SERIAL_DEPENDENCE_DETECTED
            discriminating_nested_test_passed = True
            cause_resolved = True
            note = (
                f"Serial dependence detected (max |rho_1|={max_abs_rho:.2f}, N_eff={n_eff:.1f}/{n}); "
                f"structural correlation fits {best_hyp_by_corr} on both N_eff-adjusted and AR(1) pre-whitened innovations "
                f"(pw corr gap={min_pw_corr_gap:.3f}, p={best_pw_corr_p:.4f})."
            )
        elif any_heavy_tails:
            classification = InadequacyClassification.INCORRECT_NOISE_DISTRIBUTION_HEAVY_TAILS
            discriminating_nested_test_passed = True
            cause_resolved = True
            note = (
                f"Heavy-tailed innovations favored over Gaussian (Student-t nu={per_hyp[best_hyp_by_corr]['student_t_best_nu']}), "
                f"while fixed structural correlations match {best_hyp_by_corr} (gap={min_corr_gap:.3f})."
            )
        elif best_sd_mismatch >= 1.15:
            classification = InadequacyClassification.INCORRECT_NOISE_VARIANCE_OR_SCALE
            discriminating_nested_test_passed = True
            cause_resolved = True
            note = (
                f"Noise variance/scale mismatch (max SD ratio={best_sd_mismatch:.2f}), while fixed scale-invariant "
                f"structural correlations match {best_hyp_by_corr} (corr p={best_corr_p:.4f}, gap={min_corr_gap:.3f})."
            )
        else:
            classification = InadequacyClassification.MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED
            discriminating_nested_test_passed = False
            cause_resolved = False
            competing_explanations = pure_nuisances or ["MEAN_SHIFT_OR_UNSPECIFIED_NUISANCE", "MEASUREMENT_ERROR_MISMATCH"]
            note = (
                f"Raw goodness-of-fit failed (p={best_raw_p:.5f}) while fixed correlations match {best_hyp_by_corr}, "
                "but no single nuisance mechanism uniquely accounts for the discrepancy."
            )
    else:
        classification = InadequacyClassification.MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED
        discriminating_nested_test_passed = False
        cause_resolved = False
        structural_inadequacy = True
        competing_explanations = list(dict.fromkeys(
            nuisance_flags + [
                InadequacyClassification.INCORRECT_PARAMETER_VALUES.value,
                InadequacyClassification.OMITTED_MECHANISM_OR_STRUCTURAL_PATH_CANDIDATE.value,
            ]
        ))
        note = (
            f"Model inadequacy detected (raw p={best_raw_p:.5f}, corr gap={min_corr_gap:.3f}, "
            f"free-refit gap={min_free_corr_gap:.3f}), but available diagnostics do not uniquely resolve the cause."
        )

    is_nuisance_only = bool(
        (not structural_inadequacy)
        and (not structural_omission_flag)
        and classification in (
            InadequacyClassification.INCORRECT_NOISE_VARIANCE_OR_SCALE,
            InadequacyClassification.INCORRECT_NOISE_DISTRIBUTION_HEAVY_TAILS,
            InadequacyClassification.SERIAL_DEPENDENCE_DETECTED,
            InadequacyClassification.VARIANCE_REGIME_BREAK,
        )
    )

    out: Dict[str, Any] = {
        "ok": True,
        "n": int(n),
        "d": int(d),
        "n_eff": n_eff,
        "n_eff_prewhitened": n_eff_pw,
        "max_abs_lag1_autocorr": max_abs_rho,
        # Explicit 5-claim separation (Repair E)
        "inadequate_fit": inadequate_fit,
        "nuisance_flags": nuisance_flags,
        "structural_omission_flag": structural_omission_flag,
        "discriminating_nested_test_passed": discriminating_nested_test_passed,
        "cause_resolved": bool(cause_resolved),
        "free_dag_refit_improves_fit": free_dag_refit_improves_fit,
        "simultaneous_causes": simultaneous_causes,
        "competing_explanations": competing_explanations,
        # Backward-compatible fields
        "classification": classification.value,
        "structural_mechanism_inadequacy_suspected": bool(structural_inadequacy),
        "is_nuisance_only": is_nuisance_only,
        "break_diagnostics": break_info,
        "per_hypothesis": per_hyp,
        "note": note,
    }
    out["provenance"] = stamp_engine_provenance(
        procedure_name="m7.inadequacy.diagnostics.diagnose_model_inadequacy",
        result_payload=out,
        config={"vars_list": list(present), "raw_alpha": raw_alpha},
        _token=_ENGINE_PROVENANCE_TOKEN,
    ).to_dict()
    return out
