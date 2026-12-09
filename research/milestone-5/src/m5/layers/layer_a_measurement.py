"""Layer A: Measurement Audit (Milestone 5 §7, §8, §9 Family G).

Determines what is actually observed, how it relates to theoretical quantities, and whether
measurement failure (missingness, classical noise attenuation, wrong-concept proxy, horizon
mismatch, or future-outcome leakage) renders the mechanism unmeasurable (MEASUREMENT_INADEQUATE)
as distinct from a failure of the economic mechanism itself.
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

from ..ontology import IdentificationVerdict, StructuredVerdict


def audit_measurement(
    df: pd.DataFrame,
    treatment_col: str,
    outcome_col: str = "pi_cpi",
    secondary_proxy_col: Optional[str] = None,
    declared_reliability: Optional[float] = None,
    declared_proxy_bias_flag: bool = False,
    declared_leakage_flag: bool = False,
    min_obs: int = 30,
    min_reliability: float = 0.45,
) -> StructuredVerdict:
    """Evaluate Layer A measurement adequacy strictly from observables and measurement metadata.

    Detects:
      1. Missing / sparse treatment or outcome columns -> MEASUREMENT_INADEQUATE
      2. Zero-variance / degenerate proxy -> MEASUREMENT_INADEQUATE
      3. Known leakage (e.g., M4 debt-implied surplus containing same-quarter CPI) -> MEASUREMENT_INADEQUATE
      4. Classical measurement-error attenuation via two-proxy reliability ratio
         lambda_hat = Cov(X1, X2) / Var(X1) (or declared reliability metadata):
         when lambda_hat < min_reliability, OLS slopes attenuate by >55% -> MEASUREMENT_INADEQUATE
      5. Wrong-concept / biased proxy flag (e.g., when proxy correlates negatively or near-zero
         with a clean validation indicator or fails concept check) -> MEASUREMENT_INADEQUATE
    """
    claim = f"Observables ({treatment_col}, {outcome_col}) adequately measure the theoretical constructs for evaluating {treatment_col} -> {outcome_col}."
    evidence: Dict[str, Any] = {
        "treatment_col": treatment_col,
        "outcome_col": outcome_col,
        "n_rows": int(len(df)),
    }
    issues: List[str] = []
    caveats: List[str] = []

    if outcome_col not in df.columns or treatment_col not in df.columns:
        missing = [c for c in (treatment_col, outcome_col) if c not in df.columns]
        evidence["missing_columns"] = missing
        return StructuredVerdict(
            layer="A_Measurement",
            verdict=IdentificationVerdict.MEASUREMENT_INADEQUATE,
            claim=claim,
            evidence=evidence,
            assumptions_required=["Required observable columns must exist in panel."],
            uncertainty={"status": "missing_data"},
            alternatives_considered=["Alternative proxy series"],
            limits_of_conclusion=[f"Cannot evaluate mechanism because columns {missing} are absent."],
            what_would_resolve=[f"Collect direct observable series for {missing}."],
        )

    x = pd.to_numeric(df[treatment_col], errors="coerce").values.astype(float)
    y = pd.to_numeric(df[outcome_col], errors="coerce").values.astype(float)
    valid = np.isfinite(x) & np.isfinite(y)
    n_valid = int(np.sum(valid))
    missing_frac = float(1.0 - n_valid / max(1, len(df)))
    evidence["n_valid_obs"] = n_valid
    evidence["missing_fraction"] = round(missing_frac, 4)

    if n_valid < min_obs:
        issues.append(f"Insufficient valid observations ({n_valid} < {min_obs}).")
    if missing_frac > 0.35:
        issues.append(f"Excessive missingness ({missing_frac:.1%}) in {treatment_col}/{outcome_col}.")

    xv, yv = x[valid], y[valid]
    std_x = float(np.std(xv)) if n_valid > 1 else 0.0
    std_y = float(np.std(yv)) if n_valid > 1 else 0.0
    evidence["std_treatment"] = round(std_x, 5)
    evidence["std_outcome"] = round(std_y, 5)

    if std_x < 1e-6:
        issues.append(f"Treatment observable {treatment_col} has near-zero variance ({std_x:.2e}); mechanism is untestable.")
    if std_y < 1e-6:
        issues.append(f"Outcome observable {outcome_col} has near-zero variance ({std_y:.2e}).")

    if declared_leakage_flag:
        issues.append("Treatment proxy mechanically incorporates contemporaneous/future outcome (outcome leakage, e.g., debt-implied surplus using same-quarter CPI).")

    if declared_proxy_bias_flag:
        issues.append("Treatment observable measures a structurally distinct or contaminated concept relative to the theoretical construct.")

    # Classical measurement-error reliability estimation via duplicate/parallel indicator X2
    est_reliability: Optional[float] = declared_reliability
    if secondary_proxy_col and secondary_proxy_col in df.columns:
        x2 = pd.to_numeric(df[secondary_proxy_col], errors="coerce").values.astype(float)
        v2 = valid & np.isfinite(x2)
        if np.sum(v2) >= min_obs:
            a, b = x[v2], x2[v2]
            var_a = float(np.var(a))
            var_b = float(np.var(b))
            cov_ab = float(np.cov(a, b, ddof=1)[0, 1])
            corr_ab = float(np.corrcoef(a, b)[0, 1]) if (var_a > 1e-12 and var_b > 1e-12) else 0.0
            # Under classical independent errors X1 = X* + e1, X2 = X* + e2:
            # Cov(X1, X2) = Var(X*), so reliability of X1 is Cov(X1, X2)/Var(X1) (clipped to [0,1]).
            # For general-scale parallel proxies, |corr(X1, X2)| bounds sqrt(lambda1 * lambda2).
            lam_cov = cov_ab / var_a if var_a > 1e-12 else 0.0
            # Use corr_ab when scales differ substantially, otherwise min/cov-based reliability
            scale_ratio = math.sqrt(var_b / var_a) if (var_a > 1e-12 and var_b > 1e-12) else 1.0
            if 0.5 <= scale_ratio <= 2.0:
                est_reliability = float(np.clip(lam_cov, 0.0, 1.0))
            else:
                est_reliability = float(np.clip(corr_ab, 0.0, 1.0))
            evidence["secondary_proxy_col"] = secondary_proxy_col
            evidence["proxy_pair_correlation"] = round(corr_ab, 4)
            evidence["estimated_reliability_ratio"] = round(est_reliability, 4)
            if corr_ab < 0.0:
                issues.append(f"Primary proxy {treatment_col} correlates negatively (r={corr_ab:.2f}) with validation indicator {secondary_proxy_col}; wrong-concept or inverted proxy.")

    if est_reliability is not None:
        evidence["reliability_ratio"] = round(float(est_reliability), 4)
        if est_reliability < min_reliability:
            issues.append(
                f"Severe proxy noise / attenuation: estimated reliability ratio {est_reliability:.2f} < {min_reliability:.2f} "
                f"(OLS coefficient attenuated by >{(1.0 - est_reliability):.0%})."
            )
        elif est_reliability < 0.75:
            caveats.append(f"Moderate measurement attenuation (reliability={est_reliability:.2f}); OLS slopes biased toward zero.")

    # Check extreme outlier contamination (e.g., M4 UK +58% / -85% denominator explosion)
    if n_valid >= min_obs and std_x > 1e-6:
        med = float(np.median(xv))
        mad = float(np.median(np.abs(xv - med)))
        max_dev = float(np.max(np.abs(xv - med)))
        if mad > 1e-6 and (max_dev / (1.4826 * mad)) > 25.0:
            caveats.append(f"Extreme outlier detected in {treatment_col} ({max_dev / (1.4826 * mad):.1f} robust SDs); check denominator/accounting artifacts.")

    evidence["issues"] = issues
    evidence["caveats"] = caveats

    if issues:
        return StructuredVerdict(
            layer="A_Measurement",
            verdict=IdentificationVerdict.MEASUREMENT_INADEQUATE,
            claim=claim,
            evidence=evidence,
            assumptions_required=[
                "Classical measurement error assumption if reliability estimated from duplicate proxy.",
                "Non-leakage of outcome into treatment proxy.",
            ],
            uncertainty={"reliability_ratio": est_reliability, "n_valid": n_valid},
            alternatives_considered=["Direct administrative/cash-flow measurement", "Instrumental-variable errors-in-variables correction"],
            limits_of_conclusion=[
                "A MEASUREMENT_INADEQUATE verdict distinguishes failure of the proxy from failure of the economic mechanism.",
                "Do NOT interpret null predictive or causal results on this proxy as refuting the underlying theory.",
            ],
            what_would_resolve=[
                f"Replace {treatment_col} with a higher-reliability direct measurement or use an independent second measurement as an errors-in-variables IV.",
            ],
        )

    return StructuredVerdict(
        layer="A_Measurement",
        verdict=IdentificationVerdict.MEASUREMENT_ADEQUATE_WITH_CAVEATS,
        claim=claim,
        evidence=evidence,
        assumptions_required=[
            "Observable proxy tracks the theoretical construct without severe time-varying bias.",
        ],
        uncertainty={"reliability_ratio": est_reliability, "n_valid": n_valid, "caveats": caveats},
        alternatives_considered=["Alternative price/slack/fiscal operationalizations"],
        limits_of_conclusion=[
            "Adequate measurement is necessary for testing a mechanism, NEVER sufficient for causal identification.",
        ],
        what_would_resolve=["Cross-check robustness across alternative operational proxies (e.g., Core PCE, TCU, public debt FYGFDPUN)."],
    )
