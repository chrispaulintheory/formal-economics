"""Layer G: Scientific Evidence Synthesis & Identification Boundary Report (Milestone 5 §7, §8, §12).

Records strictly what each independent layer (A–F) established, what remains uncertain,
why competing explanations cannot currently be separated when identification fails,
and what specific observations, interventions, instruments, or institutional variations
would resolve the identification boundary.

NEVER collapses layers A–F into a single scalar score.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from ..ontology import IdentificationCertificate, IdentificationVerdict, StructuredVerdict


def synthesize_scientific_evidence(
    claim: str,
    layer_a: StructuredVerdict,
    layer_b: StructuredVerdict,
    layer_c: StructuredVerdict,
    layer_d: StructuredVerdict,
    layer_e: Optional[StructuredVerdict],
    layer_f: StructuredVerdict,
    certificate: Optional[IdentificationCertificate] = None,
) -> Dict[str, Any]:
    """Compile all seven layers into a structured Scientific Evidence Dossier & Identification Report."""
    layer_verdicts = {
        "A_Measurement": layer_a.verdict.value,
        "B_Accounting": layer_b.verdict.value,
        "C_MathematicalStructure": layer_c.verdict.value,
        "D_Prediction": layer_d.verdict.value,
        "E_CausalIdentification": layer_e.verdict.value if layer_e else IdentificationVerdict.MECHANISM_NOT_TESTED.value,
        "F_MechanismDiscrimination": layer_f.verdict.value,
    }

    established: List[str] = []
    uncertain: List[str] = []
    cannot_distinguish_reason: List[str] = []
    next_evidence: List[str] = []

    # Layer-by-layer non-inheriting audit
    if layer_a.verdict == IdentificationVerdict.MEASUREMENT_INADEQUATE:
        uncertain.append("Layer A (Measurement): Proxy measurement is inadequate (noise, bias, missingness, or leakage).")
        next_evidence.extend(layer_a.what_would_resolve)
    else:
        established.append("Layer A (Measurement): Required observable series passed baseline reliability/availability checks.")

    if layer_b.verdict == IdentificationVerdict.ACCOUNTING_CONSISTENT:
        established.append("Layer B (Accounting): Relevant accounting/stock-flow checks passed (does NOT imply causal direction).")
    else:
        uncertain.append("Layer B (Accounting): Accounting inconsistency detected.")
        next_evidence.extend(layer_b.what_would_resolve)

    if layer_c.verdict == IdentificationVerdict.STRUCTURAL_MODEL_INVALID:
        uncertain.append("Layer C (Structure): Mathematical model failed structural/dimensional/Z3 verification.")
        next_evidence.extend(layer_c.what_would_resolve)
    else:
        established.append(f"Layer C (Structure): Mathematical specification status = {layer_c.verdict.value} (logical check only, NOT empirical truth).")

    if layer_d.verdict == IdentificationVerdict.PREDICTIVE_RELATIONSHIP_SUPPORTED:
        established.append(
            f"Layer D (Prediction): Strictly ex-ante predictive gain over AR(2) supported "
            f"(gain={layer_d.uncertainty.get('oos_rmse_gain_pct')}%, CW p={layer_d.uncertainty.get('cw_p_onesided')})."
        )
    else:
        uncertain.append(f"Layer D (Prediction): {layer_d.verdict.value}.")

    if layer_e is not None:
        if layer_e.verdict == IdentificationVerdict.CAUSAL_EFFECT_IDENTIFIED_UNDER_ASSUMPTIONS:
            established.append(
                f"Layer E (Causal ID): Causal effect identified CONDITIONALLY under explicit assumptions "
                f"(uncertainty={layer_e.uncertainty})."
            )
        elif layer_e.verdict == IdentificationVerdict.CAUSAL_EFFECT_REFUTED_UNDER_ASSUMPTIONS:
            established.append(
                "Layer E (Causal ID): Identifying variation REFUTED a direct causal effect under stated assumptions."
            )
        else:
            uncertain.append(f"Layer E (Causal ID): {layer_e.verdict.value}.")
            cannot_distinguish_reason.extend(layer_e.limits_of_conclusion)
            next_evidence.extend(layer_e.what_would_resolve)

    if layer_f.verdict in (
        IdentificationVerdict.OBSERVATIONALLY_EQUIVALENT,
        IdentificationVerdict.CAUSAL_EFFECT_NOT_IDENTIFIED,
        IdentificationVerdict.MODEL_INADEQUATE,
        IdentificationVerdict.MEASUREMENT_INADEQUATE,
    ):
        cannot_distinguish_reason.extend(layer_f.limits_of_conclusion)
        next_evidence.extend(layer_f.what_would_resolve)

    # Deduplicate while preserving order
    next_evidence = list(dict.fromkeys(next_evidence))
    cannot_distinguish_reason = list(dict.fromkeys(cannot_distinguish_reason))

    verdict_g = StructuredVerdict(
        layer="G_ScientificEvidence",
        verdict=layer_f.verdict,
        claim=claim,
        evidence={
            "layer_verdicts": layer_verdicts,
            "what_is_established": established,
            "what_remains_uncertain": uncertain,
            "why_existing_evidence_cannot_distinguish": cannot_distinguish_reason,
            "non_inheritance_check": {
                "predictive_supported": layer_d.verdict == IdentificationVerdict.PREDICTIVE_RELATIONSHIP_SUPPORTED,
                "causal_identified": (layer_e is not None and layer_e.verdict == IdentificationVerdict.CAUSAL_EFFECT_IDENTIFIED_UNDER_ASSUMPTIONS),
                "prediction_without_causation_flagged": (
                    layer_d.verdict == IdentificationVerdict.PREDICTIVE_RELATIONSHIP_SUPPORTED
                    and (layer_e is None or layer_e.verdict != IdentificationVerdict.CAUSAL_EFFECT_IDENTIFIED_UNDER_ASSUMPTIONS)
                ),
            },
        },
        assumptions_required=list(dict.fromkeys(
            layer_a.assumptions_required
            + layer_c.assumptions_required
            + (layer_e.assumptions_required if layer_e else [])
        )),
        uncertainty={
            "layer_d": layer_d.uncertainty,
            "layer_e": layer_e.uncertainty if layer_e else {},
            "layer_f": layer_f.uncertainty,
        },
        alternatives_considered=layer_f.alternatives_considered,
        limits_of_conclusion=[
            "No single truth score is assigned; consult individual layer verdicts A–F.",
            *layer_f.limits_of_conclusion,
        ],
        what_would_resolve=next_evidence,
    )

    return {
        "claim": claim,
        "layer_verdicts": layer_verdicts,
        "overall_discrimination_verdict": layer_f.verdict.value,
        "selected_family": layer_f.evidence.get("selected_or_focal_family"),
        "top_predictive_family": layer_f.evidence.get("top_predictive_family"),
        "layers": {
            "A_Measurement": layer_a.to_dict(),
            "B_Accounting": layer_b.to_dict(),
            "C_MathematicalStructure": layer_c.to_dict(),
            "D_Prediction": layer_d.to_dict(),
            "E_CausalIdentification": layer_e.to_dict() if layer_e else None,
            "F_MechanismDiscrimination": layer_f.to_dict(),
            "G_ScientificEvidence": verdict_g.to_dict(),
        },
        "identification_certificate": certificate.to_dict() if certificate else None,
        "identification_boundary_report": {
            "causal_claim": claim,
            "competing_causal_structures": certificate.competing_admissible_structures if certificate else layer_f.alternatives_considered,
            "why_current_evidence_cannot_distinguish": cannot_distinguish_reason,
            "additional_evidence_needed": next_evidence,
        },
    }
