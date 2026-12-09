"""Corrected Causal Verdicts and Uncertainty Handling (Milestone 6 §7).

Replaces Milestone 5's unsupported `REFUTED` rule (`p >= 0.10`), which produced an
11.8% false-refutation rate on genuine non-zero effects in independent blind review.

Explicitly distinguishes:
  - CAUSAL_EFFECT_IDENTIFIED_CONDITIONALLY
  - CAUSAL_EFFECT_NOT_IDENTIFIED
  - NONZERO_EFFECT_SUPPORTED_UNDER_ASSUMPTIONS
  - PRACTICALLY_NEGLIGIBLE_EFFECT_SUPPORTED (strictly via TOST equivalence test!)
  - INSUFFICIENT_PRECISION (wide CI / uninformative AR set -> NEVER called zero!)
  - SPECIFIED_EFFECT_SIZE_CONTRADICTED
  - IDENTIFICATION_ASSUMPTION_CONTRADICTED
  - IDENTIFICATION_ASSUMPTION_UNVERIFIED
  - OBSERVATIONALLY_EQUIVALENT
  - MODEL_MISSPECIFICATION_DETECTED

Core epistemic guarantees:
  1. Statistical insignificance (p >= 0.05 or p >= 0.10) NEVER automatically yields a zero-effect verdict.
  2. A statistically significant effect whose 90% CI lies entirely within (-delta, +delta) is labeled
     PRACTICALLY_NEGLIGIBLE_EFFECT_SUPPORTED (with explicit statistically_significant_yet_negligible flag).
  3. Conditional identification preserves every unverified assumption and sensitivity bound in the verdict.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

from scipy.stats import norm

from ..audit.assumption_auditor import AssumptionAuditReport
from ..formal.certificates import SubstantiveIdentificationCertificate


class CausalVerdict(str, Enum):
    CAUSAL_EFFECT_IDENTIFIED_CONDITIONALLY = "CAUSAL_EFFECT_IDENTIFIED_CONDITIONALLY"
    CAUSAL_EFFECT_NOT_IDENTIFIED = "CAUSAL_EFFECT_NOT_IDENTIFIED"
    NONZERO_EFFECT_SUPPORTED_UNDER_ASSUMPTIONS = "NONZERO_EFFECT_SUPPORTED_UNDER_ASSUMPTIONS"
    PRACTICALLY_NEGLIGIBLE_EFFECT_SUPPORTED = "PRACTICALLY_NEGLIGIBLE_EFFECT_SUPPORTED"
    INSUFFICIENT_PRECISION = "INSUFFICIENT_PRECISION"
    SPECIFIED_EFFECT_SIZE_CONTRADICTED = "SPECIFIED_EFFECT_SIZE_CONTRADICTED"
    IDENTIFICATION_ASSUMPTION_CONTRADICTED = "IDENTIFICATION_ASSUMPTION_CONTRADICTED"
    IDENTIFICATION_ASSUMPTION_UNVERIFIED = "IDENTIFICATION_ASSUMPTION_UNVERIFIED"
    OBSERVATIONALLY_EQUIVALENT = "OBSERVATIONALLY_EQUIVALENT"
    MODEL_MISSPECIFICATION_DETECTED = "MODEL_MISSPECIFICATION_DETECTED"


def tost_equivalence_test(
    beta: float,
    se: float,
    sesoi: float,
    alpha: float = 0.05,
    ar_ci90: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Two One-Sided Tests (TOST, Schuirmann 1987; Lakens 2017) against [-sesoi, +sesoi].

    Establishes practical equivalence (|beta| < sesoi) at significance level alpha
    if and only if BOTH:
      H0_lower: beta <= -sesoi is rejected (p_lower < alpha), AND
      H0_upper: beta >= +sesoi is rejected (p_upper < alpha)
    Equivalently, the (1 - 2*alpha) = 90% CI lies strictly inside (-sesoi, +sesoi).
    When an Anderson-Rubin weak-IV 90% set is supplied, it must ALSO be bounded inside (-sesoi, +sesoi)!
    """
    se_safe = max(float(se), 1e-12)
    delta = abs(float(sesoi))
    z_lo = (float(beta) - (-delta)) / se_safe
    z_hi = (delta - float(beta)) / se_safe
    p_lo = float(norm.sf(z_lo))
    p_hi = float(norm.sf(z_hi))
    p_tost = max(p_lo, p_hi)
    z_90 = float(norm.ppf(1.0 - alpha))
    ci90 = [round(float(beta) - z_90 * se_safe, 4), round(float(beta) + z_90 * se_safe, 4)]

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


@dataclass
class CausalVerdictReport:
    primary_verdict: CausalVerdict
    secondary_tags: List[CausalVerdict]
    treatment: str
    outcome: str
    design_regime: str
    point_estimate: Optional[float]
    se: Optional[float]
    ci95: Optional[List[float]]
    ar_ci95: Optional[List[float]]
    ar_bounded: Optional[bool]
    sesoi_raw: Optional[float]
    sesoi_std: float
    tost: Optional[Dict[str, Any]]
    statistically_significant: Optional[bool]
    statistically_significant_yet_negligible: bool
    specified_effect_tested: Optional[float]
    sensitivity_bounds: Dict[str, Any]
    unverified_assumptions: List[str]
    contradicted_assumptions: List[str]
    explanation: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "primary_verdict": self.primary_verdict.value,
            "secondary_tags": [t.value for t in self.secondary_tags],
            "treatment": self.treatment,
            "outcome": self.outcome,
            "design_regime": self.design_regime,
            "point_estimate": self.point_estimate,
            "se": self.se,
            "ci95": self.ci95,
            "ar_ci95": self.ar_ci95,
            "ar_bounded": self.ar_bounded,
            "sesoi_raw": self.sesoi_raw,
            "sesoi_std": self.sesoi_std,
            "tost": self.tost,
            "statistically_significant": self.statistically_significant,
            "statistically_significant_yet_negligible": self.statistically_significant_yet_negligible,
            "specified_effect_tested": self.specified_effect_tested,
            "sensitivity_bounds": self.sensitivity_bounds,
            "unverified_assumptions": list(self.unverified_assumptions),
            "contradicted_assumptions": list(self.contradicted_assumptions),
            "explanation": self.explanation,
        }


def evaluate_causal_verdict(
    certificate: SubstantiveIdentificationCertificate,
    audit_report: AssumptionAuditReport,
    sesoi_std: float = 0.10,
    sesoi_raw: Optional[float] = None,
    specified_effect_size: Optional[float] = None,
    alpha: float = 0.05,
    observationally_equivalent_rivals: Optional[List[str]] = None,
    model_misspecification_detected: bool = False,
) -> CausalVerdictReport:
    """Produce a principled causal & uncertainty verdict from certificate + assumption audit.

    Preserves conditional qualifications and never confuses statistical insignificance with zero.
    """
    est = audit_report.estimation
    contra = [a.assumption_id for a in audit_report.assumptions if a.is_contradicted]
    unverified = list(certificate.unverified_assumptions_required) + [
        f"{a.assumption_id} ({a.status.value})"
        for a in audit_report.assumptions
        if a.is_unsupported
    ]
    unverified = list(dict.fromkeys(unverified))

    sens_bounds: Dict[str, Any] = {}
    if "conley_hansen_rossi" in est:
        sens_bounds["conley_hansen_rossi"] = est["conley_hansen_rossi"]
    if "cinelli_hazlett" in est:
        sens_bounds["cinelli_hazlett"] = est["cinelli_hazlett"]

    beta = est.get("beta") if est.get("ok") else None
    se = est.get("se") if est.get("ok") else None
    ci95 = est.get("ci95") if est.get("ok") else None
    p_val = est.get("p_value") if est.get("ok") else None
    ar95_dict = est.get("ar_ci95") if est.get("ok") else None
    ar90_dict = est.get("ar_ci90") if est.get("ok") else None
    ar_ci95 = ar95_dict.get("ar_ci") if isinstance(ar95_dict, dict) else None
    ar_bounded = ar95_dict.get("bounded") if isinstance(ar95_dict, dict) else None

    # Compute raw-unit SESOI from standardized SESOI if not given explicitly
    if sesoi_raw is not None:
        delta_raw = abs(float(sesoi_raw))
    elif est.get("ok") and est.get("std_x", 0.0) > 1e-9 and est.get("std_y", 0.0) > 1e-9:
        delta_raw = float(sesoi_std) * float(est["std_y"]) / float(est["std_x"])
    else:
        delta_raw = float(sesoi_std)

    secondary: List[CausalVerdict] = []

    # Priority 1: Identification assumption empirically contradicted (e.g. Hansen J, lead placebo, weak IV, imperfect compliance/selection, negative control, measurement failure)
    if audit_report.any_identification_assumption_contradicted:
        return CausalVerdictReport(
            primary_verdict=CausalVerdict.IDENTIFICATION_ASSUMPTION_CONTRADICTED,
            secondary_tags=[CausalVerdict.CAUSAL_EFFECT_NOT_IDENTIFIED],
            treatment=certificate.treatment,
            outcome=certificate.outcome,
            design_regime=certificate.design_regime,
            point_estimate=beta,
            se=se,
            ci95=ci95,
            ar_ci95=ar_ci95,
            ar_bounded=ar_bounded,
            sesoi_raw=round(delta_raw, 4),
            sesoi_std=sesoi_std,
            tost=None,
            statistically_significant=None,
            statistically_significant_yet_negligible=False,
            specified_effect_tested=specified_effect_size,
            sensitivity_bounds=sens_bounds,
            unverified_assumptions=unverified,
            contradicted_assumptions=contra,
            explanation=f"Identification assumption(s) empirically contradicted: {contra}. Causal effect is NOT identified.",
        )

    # Priority 2: Model misspecification outside candidate library
    if model_misspecification_detected and not certificate.identified_conditionally:
        return CausalVerdictReport(
            primary_verdict=CausalVerdict.MODEL_MISSPECIFICATION_DETECTED,
            secondary_tags=[CausalVerdict.CAUSAL_EFFECT_NOT_IDENTIFIED],
            treatment=certificate.treatment,
            outcome=certificate.outcome,
            design_regime=certificate.design_regime,
            point_estimate=beta,
            se=se,
            ci95=ci95,
            ar_ci95=ar_ci95,
            ar_bounded=ar_bounded,
            sesoi_raw=round(delta_raw, 4),
            sesoi_std=sesoi_std,
            tost=None,
            statistically_significant=None,
            statistically_significant_yet_negligible=False,
            specified_effect_tested=specified_effect_size,
            sensitivity_bounds=sens_bounds,
            unverified_assumptions=unverified,
            contradicted_assumptions=contra,
            explanation="Structured residual misspecification indicates an omitted mechanism outside the candidate hypothesis set.",
        )

    # Priority 3: Observational equivalence among competing mechanisms
    if observationally_equivalent_rivals and not certificate.identified_conditionally:
        return CausalVerdictReport(
            primary_verdict=CausalVerdict.OBSERVATIONALLY_EQUIVALENT,
            secondary_tags=[CausalVerdict.CAUSAL_EFFECT_NOT_IDENTIFIED],
            treatment=certificate.treatment,
            outcome=certificate.outcome,
            design_regime=certificate.design_regime,
            point_estimate=beta,
            se=se,
            ci95=ci95,
            ar_ci95=ar_ci95,
            ar_bounded=ar_bounded,
            sesoi_raw=round(delta_raw, 4),
            sesoi_std=sesoi_std,
            tost=None,
            statistically_significant=None,
            statistically_significant_yet_negligible=False,
            specified_effect_tested=specified_effect_size,
            sensitivity_bounds=sens_bounds,
            unverified_assumptions=unverified,
            contradicted_assumptions=contra,
            explanation=f"Competing explanations {observationally_equivalent_rivals} are observationally indistinguishable on available data.",
        )

    # Priority 4: Certificate did NOT establish conditional identification (e.g. open backdoor, missing/invalid IV, invalid spec)
    if not certificate.identified_conditionally:
        return CausalVerdictReport(
            primary_verdict=CausalVerdict.CAUSAL_EFFECT_NOT_IDENTIFIED,
            secondary_tags=[],
            treatment=certificate.treatment,
            outcome=certificate.outcome,
            design_regime=certificate.design_regime,
            point_estimate=beta,
            se=se,
            ci95=ci95,
            ar_ci95=ar_ci95,
            ar_bounded=ar_bounded,
            sesoi_raw=round(delta_raw, 4),
            sesoi_std=sesoi_std,
            tost=None,
            statistically_significant=None,
            statistically_significant_yet_negligible=False,
            specified_effect_tested=specified_effect_size,
            sensitivity_bounds=sens_bounds,
            unverified_assumptions=unverified,
            contradicted_assumptions=contra,
            explanation=f"Not identified under stated graph/design ({certificate.status.value}); violating paths={certificate.violating_paths[:2]}.",
        )

    # Priority 5: Conditionally identified -> evaluate estimation precision, TOST equivalence, and specified effect size!
    if not est.get("ok") or beta is None or se is None or ci95 is None:
        return CausalVerdictReport(
            primary_verdict=CausalVerdict.INSUFFICIENT_PRECISION,
            secondary_tags=[CausalVerdict.CAUSAL_EFFECT_IDENTIFIED_CONDITIONALLY],
            treatment=certificate.treatment,
            outcome=certificate.outcome,
            design_regime=certificate.design_regime,
            point_estimate=None,
            se=None,
            ci95=None,
            ar_ci95=None,
            ar_bounded=None,
            sesoi_raw=round(delta_raw, 4),
            sesoi_std=sesoi_std,
            tost=None,
            statistically_significant=None,
            statistically_significant_yet_negligible=False,
            specified_effect_tested=specified_effect_size,
            sensitivity_bounds=sens_bounds,
            unverified_assumptions=unverified,
            contradicted_assumptions=contra,
            explanation=f"Conditionally identified graphically, but estimation could not be completed ({est.get('reason', 'unknown')}).",
        )

    secondary.append(CausalVerdict.CAUSAL_EFFECT_IDENTIFIED_CONDITIONALLY)
    if unverified:
        secondary.append(CausalVerdict.IDENTIFICATION_ASSUMPTION_UNVERIFIED)

    tost_res = tost_equivalence_test(beta, se, delta_raw, alpha=alpha, ar_ci90=ar90_dict)
    stat_sig_wald = bool(p_val is not None and p_val < alpha and (ci95[0] > 0.0 or ci95[1] < 0.0))
    if isinstance(ar95_dict, dict) and ar95_dict.get("ok"):
        stat_sig = bool(stat_sig_wald and ar95_dict.get("excludes_zero") and ar95_dict.get("bounded"))
    else:
        stat_sig = stat_sig_wald

    # Case A: Practical equivalence (TOST passes -> entire 90% CI and bounded AR set lie strictly inside (-delta, +delta))
    if tost_res["practically_negligible_supported"]:
        sig_yet_negligible = bool(stat_sig)
        return CausalVerdictReport(
            primary_verdict=CausalVerdict.PRACTICALLY_NEGLIGIBLE_EFFECT_SUPPORTED,
            secondary_tags=secondary,
            treatment=certificate.treatment,
            outcome=certificate.outcome,
            design_regime=certificate.design_regime,
            point_estimate=beta,
            se=se,
            ci95=ci95,
            ar_ci95=ar_ci95,
            ar_bounded=ar_bounded,
            sesoi_raw=round(delta_raw, 4),
            sesoi_std=sesoi_std,
            tost=tost_res,
            statistically_significant=stat_sig,
            statistically_significant_yet_negligible=sig_yet_negligible,
            specified_effect_tested=specified_effect_size,
            sensitivity_bounds=sens_bounds,
            unverified_assumptions=unverified,
            contradicted_assumptions=contra,
            explanation=(
                f"TOST equivalence passed (p_tost={tost_res['p_tost']} < {alpha}): 90% CI {tost_res['ci90_wald']} "
                f"lies strictly within [-{delta_raw:.3f}, +{delta_raw:.3f}] (SESOI={sesoi_std} SD), supporting an economically negligible effect"
                + (" despite statistical significance." if sig_yet_negligible else " conditional on stated assumptions.")
            ),
        )

    # Case B: Non-zero effect supported under assumptions (statistically significant AND not economically negligible!)
    if stat_sig and abs(beta) >= delta_raw:
        return CausalVerdictReport(
            primary_verdict=CausalVerdict.NONZERO_EFFECT_SUPPORTED_UNDER_ASSUMPTIONS,
            secondary_tags=secondary,
            treatment=certificate.treatment,
            outcome=certificate.outcome,
            design_regime=certificate.design_regime,
            point_estimate=beta,
            se=se,
            ci95=ci95,
            ar_ci95=ar_ci95,
            ar_bounded=ar_bounded,
            sesoi_raw=round(delta_raw, 4),
            sesoi_std=sesoi_std,
            tost=tost_res,
            statistically_significant=True,
            statistically_significant_yet_negligible=False,
            specified_effect_tested=specified_effect_size,
            sensitivity_bounds=sens_bounds,
            unverified_assumptions=unverified,
            contradicted_assumptions=contra,
            explanation=(
                f"Non-zero effect supported CONDITIONALLY on unverified assumptions: beta={beta:.4f}, 95% CI {ci95}"
                + (f", 95% AR set {ar_ci95}." if ar_ci95 is not None else ".")
            ),
        )

    # Case C: Specified effect size contradicted (e.g., hypothesis claims beta >= 0.5, 95% CI & AR exclude 0.5, yet CI too wide for TOST zero!)
    if specified_effect_size is not None:
        b_spec = float(specified_effect_size)
        excl_wald = bool(b_spec < ci95[0] or b_spec > ci95[1])
        excl_ar = True
        if isinstance(ar95_dict, dict) and ar95_dict.get("ok"):
            excl_ar = bool(ar95_dict.get("bounded") and ar_ci95 is not None and (b_spec < ar_ci95[0] or b_spec > ar_ci95[1]))
        if excl_wald and excl_ar:
            return CausalVerdictReport(
                primary_verdict=CausalVerdict.SPECIFIED_EFFECT_SIZE_CONTRADICTED,
                secondary_tags=secondary,
                treatment=certificate.treatment,
                outcome=certificate.outcome,
                design_regime=certificate.design_regime,
                point_estimate=beta,
                se=se,
                ci95=ci95,
                ar_ci95=ar_ci95,
                ar_bounded=ar_bounded,
                sesoi_raw=round(delta_raw, 4),
                sesoi_std=sesoi_std,
                tost=tost_res,
                statistically_significant=stat_sig,
                statistically_significant_yet_negligible=False,
                specified_effect_tested=b_spec,
                sensitivity_bounds=sens_bounds,
                unverified_assumptions=unverified,
                contradicted_assumptions=contra,
                explanation=(
                    f"Specified effect size beta={b_spec:.3f} lies outside 95% CI {ci95}"
                    + (f" and AR set {ar_ci95}" if ar_ci95 is not None else "")
                    + ", contradicting that specific magnitude WITHOUT establishing a zero effect (TOST failed)."
                ),
            )

    # Case D: Wide CI / uninformative AR set / inconclusive precision -> INSUFFICIENT_PRECISION (NEVER zero/refuted!)
    return CausalVerdictReport(
        primary_verdict=CausalVerdict.INSUFFICIENT_PRECISION,
        secondary_tags=secondary,
        treatment=certificate.treatment,
        outcome=certificate.outcome,
        design_regime=certificate.design_regime,
        point_estimate=beta,
        se=se,
        ci95=ci95,
        ar_ci95=ar_ci95,
        ar_bounded=ar_bounded,
        sesoi_raw=round(delta_raw, 4),
        sesoi_std=sesoi_std,
        tost=tost_res,
        statistically_significant=stat_sig,
        statistically_significant_yet_negligible=False,
        specified_effect_tested=specified_effect_size,
        sensitivity_bounds=sens_bounds,
        unverified_assumptions=unverified,
        contradicted_assumptions=contra,
        explanation=(
            f"Insufficient precision to establish either a non-zero effect or practical equivalence within +/-{delta_raw:.3f}: "
            f"beta={beta:.4f}, 95% CI {ci95}"
            + (f", 95% AR set {ar_ci95} (bounded={ar_bounded})." if ar95_dict is not None else ".")
        ),
    )
