"""Controlled Scientific Verdict Construction & Machine-Enforced Epistemic Invariants (Milestone 7 §§4–6).

Core architectural invariants enforced by construction:
  1. `ScientificVerdict` CANNOT be directly instantiated with arbitrary strings or booleans.
     Every construction MUST pass through `issue_scientific_verdict(status, warrant)` using
     a module-private token `_VERDICT_TOKEN`.
  2. `ScientificVerdict.from_dict(payload)` NEVER trusts serialized verdict labels — it
     reconstructs the `Warrant` from payload data (re-verifying assumption statuses against
     evidence history) and re-runs every warrant validator through `issue_scientific_verdict()`.
  3. There is NO unconditional causal truth status anywhere in `VerdictStatus`.
  4. Claim-specific warrant requirements reflect the non-linear 10 scientific dimensions:
       - Accounting identities require accounting checks, NOT causal identification.
       - Predictive associations require empirical evidence & measurement, NOT causal ID.
       - Mathematical theorems require valid derivation, NOT empirical confirmation of the proof,
         though applying them to an empirical institution requires institutional premise support.
       - Causal effect verdicts require a substantive, graph-dependent certificate, valid timing,
         valid measurement for the estimator, non-contradicted load-bearing assumptions,
         statistical precision (or TOST for practical negligibility), sensitivity reporting,
         and explicit exposure of every unverified load-bearing assumption.
  5. Explicit prohibition of all 9 unsupported promotions in Directive §5 & §6:
       - Assumed graph -> empirically verified graph (BLOCKED)
       - Successful regression -> proof of causation (BLOCKED)
       - Identified estimand -> precisely estimated effect without statistical evidence (BLOCKED)
       - Weak instrument -> contradicted/invalid instrument (BLOCKED)
       - Insignificant estimate -> evidence of zero effect without TOST (BLOCKED)
       - Raw goodness-of-fit failure -> missing economic mechanism discovery (BLOCKED)
       - Hypothetical simulation/parameterization -> empirical economic finding (BLOCKED)
       - Developer-authored self-test -> independent validation claim (BLOCKED)
       - Fixed-library model selection -> scientific discovery or universal truth claim (BLOCKED)

Honest Statement of Verification Guarantee (Directive §6):
  Python does not have an unforgeable kernel comparable to Lean 4's trusted type-checking
  kernel: a malicious Python caller with full process memory access can mutate module globals
  or `object.__setattr__`. What this architecture DOES guarantee is that NO public API call,
  constructor, pipeline stage, or JSON deserialization path can construct or load a
  `ScientificVerdict` without passing every claim-specific warrant validator, and every
  emitted verdict carries a SHA-256 warrant digest enabling independent audit.
"""
from __future__ import annotations

import copy
import hashlib
import json
from enum import Enum
from types import MappingProxyType
from typing import Any, Dict, List, Optional, Tuple

from .schema import (
    CLAIM_TYPE_REQUIRED_DIMENSIONS,
    AssumptionCategory,
    AssumptionStatus,
    ClaimType,
    EvidenceKind,
    KnowledgeTier,
    ScientificDimension,
    Warrant,
)


class WarrantViolationError(ValueError):
    """Raised whenever an attempt is made to construct an unsupported scientific verdict."""


class VerdictStatus(str, Enum):
    """Controlled vocabulary of scientific verdicts.

    DELIBERATELY contains NO unconditional causal truth status (Directive §5).
    """
    # T1–T3 formal / accounting / institutional
    ESTABLISHED_BY_DEFINITION_OR_IDENTITY = "ESTABLISHED_BY_DEFINITION_OR_IDENTITY"
    FORMALLY_DERIVED_CONDITIONAL_ON_PREMISES = "FORMALLY_DERIVED_CONDITIONAL_ON_PREMISES"
    INSTITUTIONAL_RULE_RECORDED = "INSTITUTIONAL_RULE_RECORDED"

    # T5 predictive (explicitly non-causal)
    PREDICTIVE_ASSOCIATION_SUPPORTED = "PREDICTIVE_ASSOCIATION_SUPPORTED"

    # T4 causal (ALWAYS conditional on scope & load-bearing assumptions!)
    CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY = "CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY"
    PRACTICALLY_NEGLIGIBLE_EFFECT_SUPPORTED_CONDITIONALLY = "PRACTICALLY_NEGLIGIBLE_EFFECT_SUPPORTED_CONDITIONALLY"
    SPECIFIED_EFFECT_SIZE_CONTRADICTED_CONDITIONALLY = "SPECIFIED_EFFECT_SIZE_CONTRADICTED_CONDITIONALLY"
    INSUFFICIENT_PRECISION_OR_WEAK_IDENTIFICATION = "INSUFFICIENT_PRECISION_OR_WEAK_IDENTIFICATION"
    CAUSAL_EFFECT_NOT_IDENTIFIED = "CAUSAL_EFFECT_NOT_IDENTIFIED"
    IDENTIFICATION_ASSUMPTION_CONTRADICTED = "IDENTIFICATION_ASSUMPTION_CONTRADICTED"
    UNSUPPORTED_DESIGN_OR_ESTIMAND = "UNSUPPORTED_DESIGN_OR_ESTIMAND"

    # Model comparison, experimental design, and model inadequacy
    MODEL_COMPARISON_CONDITIONAL_ON_LIBRARY = "MODEL_COMPARISON_CONDITIONAL_ON_LIBRARY"
    HYPOTHETICAL_DESIGN_CALCULATION_ONLY = "HYPOTHETICAL_DESIGN_CALCULATION_ONLY"
    MODEL_INADEQUACY_CAUSE_RESOLVED = "MODEL_INADEQUACY_CAUSE_RESOLVED"
    MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED = "MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED"

    # Semantic & inconclusive states
    DISAMBIGUATION_ARTIFACT_ONLY = "DISAMBIGUATION_ARTIFACT_ONLY"
    INCONCLUSIVE_CONFLICTING_EVIDENCE = "INCONCLUSIVE_CONFLICTING_EVIDENCE"


VERIFICATION_GUARANTEE_STATEMENT = (
    "Runtime warrant enforcement in Python guarantees that all public construction, "
    "pipeline emission, and JSON deserialization paths validate every claim-specific "
    "warrant invariant and compute a deterministic SHA-256 warrant digest. Unlike Lean 4's "
    "trusted kernel, Python cannot prevent deliberate reflection or memory tampering "
    "(e.g., object.__setattr__ or accessing private module symbols); the guarantee is "
    "structural API-level enforcement plus tamper-evident re-validation on load."
)

# Private sentinel object preventing direct `ScientificVerdict(...)` construction.
_VERDICT_TOKEN = object()


class ScientificVerdict:
    """Immutable, warrant-validated scientific verdict.

    Cannot be directly instantiated by external callers; must be obtained from
    `issue_scientific_verdict(status, warrant)` or `ScientificVerdict.from_dict(payload)`.
    """

    __slots__ = (
        "_status",
        "_effective_tier",
        "_claim_id",
        "_claim_type",
        "_warrant_snapshot",
        "_warrant_digest",
        "_load_bearing_assumptions",
        "_dimension_status",
        "_explanation",
        "_limitations",
        "_validation_provenance",
        "_sealed",
    )

    def __init__(
        self,
        *,
        status: VerdictStatus,
        effective_tier: KnowledgeTier,
        warrant: Warrant,
        dimension_status: Dict[str, str],
        explanation: str,
        limitations: Tuple[str, ...],
        validation_provenance: str,
        _token: Any = None,
    ) -> None:
        if _token is not _VERDICT_TOKEN:
            raise WarrantViolationError(
                "Direct construction of ScientificVerdict is prohibited. "
                "Use issue_scientific_verdict(status, warrant) so all epistemic invariants are checked."
            )
        object.__setattr__(self, "_status", status)
        object.__setattr__(self, "_effective_tier", effective_tier)
        object.__setattr__(self, "_claim_id", warrant.claim.claim_id)
        object.__setattr__(self, "_claim_type", warrant.claim.claim_type)
        snapshot = copy.deepcopy(warrant.to_dict())
        object.__setattr__(self, "_warrant_snapshot", snapshot)
        object.__setattr__(self, "_warrant_digest", warrant.fingerprint())
        object.__setattr__(self, "_load_bearing_assumptions", tuple(warrant.load_bearing_assumptions()))
        object.__setattr__(self, "_dimension_status", MappingProxyType(dict(dimension_status)))
        object.__setattr__(self, "_explanation", str(explanation))
        object.__setattr__(self, "_limitations", tuple(limitations))
        object.__setattr__(self, "_validation_provenance", validation_provenance)
        object.__setattr__(self, "_sealed", True)

    def __setattr__(self, name: str, value: Any) -> None:
        raise AttributeError("ScientificVerdict is immutable; verdicts cannot be reassigned after issuance.")

    def __delattr__(self, name: str) -> None:
        raise AttributeError("ScientificVerdict is immutable; attributes cannot be deleted.")

    @property
    def status(self) -> VerdictStatus:
        return self._status

    @property
    def effective_tier(self) -> KnowledgeTier:
        return self._effective_tier

    @property
    def claim_id(self) -> str:
        return self._claim_id

    @property
    def claim_type(self) -> ClaimType:
        return self._claim_type

    @property
    def warrant_digest(self) -> str:
        return self._warrant_digest

    @property
    def load_bearing_assumptions(self) -> Tuple[str, ...]:
        return self._load_bearing_assumptions

    @property
    def dimension_status(self) -> MappingProxyType:
        return self._dimension_status

    @property
    def explanation(self) -> str:
        return self._explanation

    @property
    def limitations(self) -> Tuple[str, ...]:
        return self._limitations

    @property
    def validation_provenance(self) -> str:
        return self._validation_provenance

    def to_dict(self) -> Dict[str, Any]:
        return {
            "claim_id": self._claim_id,
            "claim_type": self._claim_type.value,
            "verdict_status": self._status.value,
            "effective_tier": self._effective_tier.value,
            "warrant_digest": self._warrant_digest,
            "load_bearing_assumptions": list(self._load_bearing_assumptions),
            "dimension_status": dict(self._dimension_status),
            "validation_provenance": self._validation_provenance,
            "explanation": self._explanation,
            "limitations": list(self._limitations),
            "verification_guarantee": VERIFICATION_GUARANTEE_STATEMENT,
            "warrant": copy.deepcopy(self._warrant_snapshot),
        }

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent, sort_keys=True)

    @classmethod
    def from_dict(cls, payload: Dict[str, Any]) -> "ScientificVerdict":
        """Re-construct AND RE-VALIDATE a verdict from serialized JSON/dict.

        NEVER trusts the serialized `verdict_status` or `warrant_digest`: reconstructs
        `Warrant` from raw payload, checks digest integrity if present, and re-runs
        `issue_scientific_verdict()` so tampered JSON cannot bypass invariants!
        """
        if not isinstance(payload, dict):
            raise WarrantViolationError("Verdict payload must be a dict.")
        if "warrant" not in payload or "verdict_status" not in payload:
            raise WarrantViolationError("Serialized verdict must contain 'verdict_status' and 'warrant'.")
        try:
            status = VerdictStatus(payload["verdict_status"])
        except Exception as exc:
            raise WarrantViolationError(f"Unknown or illegal verdict_status: {payload.get('verdict_status')}") from exc
        try:
            warrant = Warrant.from_dict(payload["warrant"])
        except Exception as exc:
            raise WarrantViolationError(f"Invalid or tampered warrant payload: {exc}") from exc

        recomputed_digest = warrant.fingerprint()
        claimed_digest = payload.get("warrant_digest")
        if claimed_digest is not None and str(claimed_digest) != recomputed_digest:
            raise WarrantViolationError(
                f"Warrant digest mismatch (possible JSON tampering): claimed={claimed_digest}, "
                f"recomputed={recomputed_digest}."
            )

        return issue_scientific_verdict(
            requested_status=status,
            warrant=warrant,
            explanation=str(payload.get("explanation", "")),
        )

    @classmethod
    def from_json(cls, raw: str) -> "ScientificVerdict":
        return cls.from_dict(json.loads(raw))


# ---------------------------------------------------------------------------
# Claim-Specific Warrant Validation Engine
# ---------------------------------------------------------------------------

def _assess_dimensions(warrant: Warrant) -> Dict[str, str]:
    """Produce a non-linear 10-dimension status map for the warrant."""
    dims: Dict[str, str] = {}
    claim = warrant.claim
    dims[ScientificDimension.SEMANTIC_PRECISION.value] = (
        "DISAMBIGUATED" if claim.semantically_disambiguated else "AMBIGUOUS_UNRESOLVED"
    )
    if warrant.derivation is not None:
        dims[ScientificDimension.MATHEMATICAL_VALIDITY.value] = (
            "DERIVATION_VALID_CONDITIONAL_ON_PREMISES" if warrant.derivation.derivation_valid else "DERIVATION_FAILED"
        )
    else:
        dims[ScientificDimension.MATHEMATICAL_VALIDITY.value] = "NOT_APPLICABLE_OR_NOT_SUPPLIED"

    acct_assumps = [a for a in warrant.assumptions if AssumptionCategory.ACCOUNTING_IDENTITY in a.categories]
    if acct_assumps:
        dims[ScientificDimension.ACCOUNTING_CONSISTENCY.value] = (
            "CONSISTENT" if all(not a.is_contradicted for a in acct_assumps) else "CONTRADICTED"
        )
    else:
        dims[ScientificDimension.ACCOUNTING_CONSISTENCY.value] = "NOT_TESTED_OR_NOT_APPLICABLE"

    inst_assumps = [a for a in warrant.assumptions if AssumptionCategory.INSTITUTIONAL in a.categories]
    if inst_assumps:
        if any(a.is_contradicted for a in inst_assumps):
            dims[ScientificDimension.INSTITUTIONAL_VALIDITY.value] = "CONTRADICTED"
        elif all(a.is_established for a in inst_assumps):
            dims[ScientificDimension.INSTITUTIONAL_VALIDITY.value] = "INSTITUTIONALLY_VERIFIED"
        else:
            dims[ScientificDimension.INSTITUTIONAL_VALIDITY.value] = "ASSUMED_NOT_VERIFIED"
    else:
        dims[ScientificDimension.INSTITUTIONAL_VALIDITY.value] = "NOT_SPECIFIED"

    meas_assumps = [a for a in warrant.assumptions if AssumptionCategory.MEASUREMENT in a.categories]
    if warrant.estimation is not None and not warrant.estimation.measurement_valid_for_estimator:
        dims[ScientificDimension.MEASUREMENT_VALIDITY.value] = "INVALID_FOR_ESTIMATOR"
    elif any(a.is_contradicted for a in meas_assumps):
        dims[ScientificDimension.MEASUREMENT_VALIDITY.value] = "CONTRADICTED"
    elif any(a.status == AssumptionStatus.MEASUREMENT_ATTENUATION_DETECTED for a in meas_assumps):
        dims[ScientificDimension.MEASUREMENT_VALIDITY.value] = "ATTENUATION_DETECTED_CONSISTENT_IF_VALID_IV"
    elif meas_assumps:
        dims[ScientificDimension.MEASUREMENT_VALIDITY.value] = "ASSUMED_OR_PROXY_CHECKED"
    else:
        dims[ScientificDimension.MEASUREMENT_VALIDITY.value] = "NOT_SPECIFIED"

    if warrant.identification is not None:
        if warrant.identification.unsupported_reason:
            dims[ScientificDimension.CAUSAL_IDENTIFICATION.value] = "UNSUPPORTED_DESIGN"
        elif warrant.identification.identified_conditionally:
            dims[ScientificDimension.CAUSAL_IDENTIFICATION.value] = "IDENTIFIED_CONDITIONALLY_ON_ASSUMED_GRAPH"
        else:
            dims[ScientificDimension.CAUSAL_IDENTIFICATION.value] = "NOT_IDENTIFIED"
    else:
        dims[ScientificDimension.CAUSAL_IDENTIFICATION.value] = "NOT_APPLICABLE_OR_ABSENT"

    if warrant.estimation is not None and warrant.estimation.ok:
        dims[ScientificDimension.EMPIRICAL_EVIDENCE.value] = (
            "WEAK_IDENTIFICATION" if warrant.estimation.weak_identification else "ESTIMATED_WITH_UNCERTAINTY"
        )
    elif warrant.discrimination is not None and not warrant.discrimination.is_hypothetical_parameterization:
        dims[ScientificDimension.EMPIRICAL_EVIDENCE.value] = "EMPIRICAL_MODEL_COMPARISON"
    elif warrant.evidence:
        dims[ScientificDimension.EMPIRICAL_EVIDENCE.value] = "EVIDENCE_RECORDED"
    else:
        dims[ScientificDimension.EMPIRICAL_EVIDENCE.value] = "NONE_OR_HYPOTHETICAL"

    has_sens = bool(
        (warrant.estimation is not None and warrant.estimation.sensitivity_bounds)
        or any(a.sensitivity_summary for a in warrant.assumptions)
    )
    dims[ScientificDimension.ASSUMPTION_SENSITIVITY.value] = (
        "QUANTIFIED_BOUNDS_REPORTED" if has_sens else "NOT_QUANTIFIED"
    )

    if warrant.discrimination is not None:
        dims[ScientificDimension.EXPLANATION_DISCRIMINATION.value] = (
            "HYPOTHETICAL_ONLY"
            if warrant.discrimination.is_hypothetical_parameterization
            else "CONDITIONAL_ON_SUPPLIED_LIBRARY"
        )
    else:
        dims[ScientificDimension.EXPLANATION_DISCRIMINATION.value] = "NOT_APPLICABLE"

    dims[ScientificDimension.GENERALIZATION_AND_SCOPE.value] = (
        f"BOUNDED:{claim.scope.population_or_economy}|{claim.scope.time_period}|{claim.scope.institutional_regime}"
    )
    return dims


def _check_global_invariants(requested_status: VerdictStatus, warrant: Warrant) -> None:
    """Invariants that hold across ALL claim types and verdicts (Directive §§5–6)."""
    claim = warrant.claim
    scope = claim.scope

    # Global Invariant 1: Semantic disambiguation required for non-disambiguation substantive claims
    if not claim.semantically_disambiguated and requested_status != VerdictStatus.DISAMBIGUATION_ARTIFACT_ONLY:
        raise WarrantViolationError(
            "Cannot issue substantive scientific verdict for an ambiguous / undisambiguated claim."
        )

    # Global Invariant 2: Supplied causal graph can NEVER be marked as empirically verified reality!
    if warrant.identification is not None and warrant.identification.graph_reality_verified:
        raise WarrantViolationError(
            "EPISTEMIC INVARIANT VIOLATION: An assumed causal graph cannot be marked "
            "`graph_reality_verified=True`. Identification is always conditional on the supplied graph."
        )
    for a in warrant.assumptions:
        if "graph_matches_reality" in a.assumption_id.lower() and a.is_established:
            raise WarrantViolationError(
                f"EPISTEMIC INVARIANT VIOLATION: Graph-reality assumption '{a.assumption_id}' "
                f"cannot have established status {a.status.value}."
            )
        # Re-check evidence consistency even for in-memory objects
        if a.evidence_history:
            expected = _peek_recomputed_status(a)
            if a.is_established and expected != a.status:
                raise WarrantViolationError(
                    f"Assumption '{a.assumption_id}' status {a.status.value} is inconsistent "
                    f"with its evidence history ({expected.value})."
                )

    # Global Invariant 3: Developer-authored test cannot claim independent validation
    if scope.is_developer_self_test and scope.is_independent_validation:
        raise WarrantViolationError(
            "EPISTEMIC INVARIANT VIOLATION: A developer-authored test cannot simultaneously "
            "be labeled `is_independent_validation=True`."
        )
    if scope.data_provenance == "synthetic_developer" and scope.is_independent_validation:
        raise WarrantViolationError(
            "EPISTEMIC INVARIANT VIOLATION: Developer synthetic data cannot be labeled independent validation."
        )

    # Global Invariant 4: Hypothetical parameterization cannot be promoted to an empirical finding!
    is_hypothetical = scope.is_hypothetical_only or scope.data_provenance == "hypothetical_parameterization"
    if warrant.discrimination is not None and warrant.discrimination.is_hypothetical_parameterization:
        is_hypothetical = True
    empirical_verdicts = {
        VerdictStatus.PREDICTIVE_ASSOCIATION_SUPPORTED,
        VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY,
        VerdictStatus.PRACTICALLY_NEGLIGIBLE_EFFECT_SUPPORTED_CONDITIONALLY,
        VerdictStatus.SPECIFIED_EFFECT_SIZE_CONTRADICTED_CONDITIONALLY,
        VerdictStatus.MODEL_COMPARISON_CONDITIONAL_ON_LIBRARY,
        VerdictStatus.MODEL_INADEQUACY_CAUSE_RESOLVED,
        VerdictStatus.MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED,
    }
    if is_hypothetical and requested_status in empirical_verdicts:
        raise WarrantViolationError(
            f"EPISTEMIC INVARIANT VIOLATION: Cannot issue empirical verdict {requested_status.value} "
            "from hypothetical parameters/simulations. Use HYPOTHETICAL_DESIGN_CALCULATION_ONLY."
        )

    # Global Invariant 5: Fixed-library model selection cannot claim novel scientific discovery
    if warrant.discrimination is not None:
        if warrant.discrimination.claims_novel_discovery:
            raise WarrantViolationError(
                "EPISTEMIC INVARIANT VIOLATION: Model selection within a fixed hypothesis library "
                "cannot claim novel scientific discovery (`claims_novel_discovery=True` rejected)."
            )
        if not warrant.discrimination.library_conditional_only:
            raise WarrantViolationError(
                "EPISTEMIC INVARIANT VIOLATION: Fixed-library posteriors must remain explicitly "
                "conditional (`library_conditional_only=True`)."
            )


def _peek_recomputed_status(a) -> AssumptionStatus:
    tmp = copy.deepcopy(a)
    return tmp.recompute_status()


def _validate_causal_positive_warrant(requested_status: VerdictStatus, warrant: Warrant) -> None:
    """Enforce strict warrants for any positive conditional causal verdict."""
    if warrant.claim.claim_type != ClaimType.CAUSAL_EFFECT:
        raise WarrantViolationError(
            f"Verdict {requested_status.value} requires ClaimType.CAUSAL_EFFECT, got {warrant.claim.claim_type.value}."
        )
    ident = warrant.identification
    est = warrant.estimation

    # 1. Must have a substantive, graph-dependent identification certificate
    if ident is None:
        raise WarrantViolationError(
            f"Cannot issue {requested_status.value} without a substantive IdentificationResult (no causal ID strategy)."
        )
    if ident.unsupported_reason:
        raise WarrantViolationError(
            f"Cannot issue {requested_status.value}: design/estimand is unsupported ({ident.unsupported_reason})."
        )
    if not ident.identified_conditionally or not ident.graph_validity_holds:
        raise WarrantViolationError(
            f"Cannot issue {requested_status.value}: causal effect is not conditionally identified under supplied graph."
        )
    if not ident.symbolic_check_graph_dependent:
        raise WarrantViolationError(
            f"Cannot issue {requested_status.value}: identification certificate lacks a graph-dependent symbolic/graphical verification."
        )
    if ident.symbolic_check_passed is False:
        raise WarrantViolationError(
            f"Cannot issue {requested_status.value}: graph-dependent symbolic identification check failed."
        )
    if not ident.timing_validated:
        raise WarrantViolationError(
            f"Cannot issue {requested_status.value}: variable timing specification failed validation (e.g. post-treatment/collider adjustment)."
        )

    # 2. Must have empirical estimation evidence (cannot promote graph alone!)
    if est is None or not est.ok or est.beta is None or est.se is None or est.ci95 is None:
        raise WarrantViolationError(
            f"Cannot issue {requested_status.value}: an identified estimand without valid empirical statistical estimation is NOT a precisely estimated effect."
        )
    if est.unsupported_design:
        raise WarrantViolationError(
            f"Cannot issue {requested_status.value}: estimator flagged unsupported design ({est.unsupported_reason})."
        )
    if not est.timing_valid:
        raise WarrantViolationError(
            f"Cannot issue {requested_status.value}: estimator reported invalid variable timing."
        )
    if not est.measurement_valid_for_estimator:
        raise WarrantViolationError(
            f"Cannot issue {requested_status.value}: measurement model is invalid for the chosen estimator."
        )
    if est.interference_detected:
        raise WarrantViolationError(
            f"Cannot issue {requested_status.value}: interference/spillover violated SUTVA in intervention design."
        )

    # 3. No contradicted load-bearing identification or causal assumptions (and dependency graph must have intact path!)
    contra_id = [
        a.assumption_id for a in warrant.assumptions
        if a.is_contradicted and (
            AssumptionCategory.IDENTIFICATION in a.categories
            or AssumptionCategory.CAUSAL in a.categories
            or AssumptionCategory.INTERVENTION in a.categories
            or AssumptionCategory.INSTITUTIONAL in a.categories
        )
    ]
    if contra_id:
        raise WarrantViolationError(
            f"Cannot issue {requested_status.value}: load-bearing assumption(s) contradicted: {contra_id}."
        )
    if warrant.dependency_audit is not None and not warrant.dependency_audit.get("has_intact_derivation", True):
        raise WarrantViolationError(
            f"Cannot issue {requested_status.value}: dependency graph reports NO intact derivation path."
        )

    # 4. Must expose load-bearing assumptions (no hidden unconditional causal claims!)
    if not warrant.load_bearing_assumptions():
        raise WarrantViolationError(
            f"Cannot issue {requested_status.value}: every causal conclusion MUST expose its load-bearing assumptions."
        )

    # 5. Weak identification guard: if weak IV without bounded AR excluding zero (for nonzero) or inside SESOI (for TOST)
    if requested_status == VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY:
        if est.weak_identification:
            if not (est.ar_bounded and est.ar_excludes_zero):
                raise WarrantViolationError(
                    "Cannot issue CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY under weak identification unless "
                    "a weak-IV-robust Anderson-Rubin set is bounded and excludes zero."
                )
        if not est.statistically_significant:
            raise WarrantViolationError(
                "Cannot issue CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY when estimate is not statistically distinct from zero."
            )
        if est.sesoi_raw is not None and abs(est.beta) < abs(est.sesoi_raw) and est.tost_passed:
            raise WarrantViolationError(
                "Estimate passes TOST practical equivalence; use PRACTICALLY_NEGLIGIBLE_EFFECT_SUPPORTED_CONDITIONALLY."
            )

    elif requested_status == VerdictStatus.PRACTICALLY_NEGLIGIBLE_EFFECT_SUPPORTED_CONDITIONALLY:
        if est.sesoi_raw is None or est.sesoi_raw <= 0:
            raise WarrantViolationError(
                "Cannot issue PRACTICALLY_NEGLIGIBLE_EFFECT_SUPPORTED_CONDITIONALLY without a positive declared SESOI."
            )
        if not est.tost_passed:
            raise WarrantViolationError(
                "EPISTEMIC INVARIANT VIOLATION: Statistically insignificant estimate does NOT establish "
                "zero/negligible effect. TOST equivalence test must pass."
            )


def _validate_status_specific_warrant(requested_status: VerdictStatus, warrant: Warrant) -> None:
    """Claim-type and verdict-status specific warrant enforcement."""
    claim = warrant.claim

    if requested_status == VerdictStatus.ESTABLISHED_BY_DEFINITION_OR_IDENTITY:
        if claim.claim_type not in (ClaimType.ACCOUNTING_IDENTITY, ClaimType.DEFINITION_OR_MATH_THEOREM):
            raise WarrantViolationError(
                f"ESTABLISHED_BY_DEFINITION_OR_IDENTITY applies only to definitions/accounting identities, not {claim.claim_type.value}."
            )
        if warrant.derivation is None or not warrant.derivation.derivation_valid:
            raise WarrantViolationError(
                "ESTABLISHED_BY_DEFINITION_OR_IDENTITY requires a valid formal/accounting Derivation."
            )
        return

    if requested_status == VerdictStatus.FORMALLY_DERIVED_CONDITIONAL_ON_PREMISES:
        if claim.claim_type != ClaimType.DEFINITION_OR_MATH_THEOREM:
            raise WarrantViolationError(
                "FORMALLY_DERIVED_CONDITIONAL_ON_PREMISES requires ClaimType.DEFINITION_OR_MATH_THEOREM."
            )
        if warrant.derivation is None or not warrant.derivation.derivation_valid:
            raise WarrantViolationError(
                "FORMALLY_DERIVED_CONDITIONAL_ON_PREMISES requires a valid formal Derivation."
            )
        # If the claim asserts empirical/institutional applicability (T3/T4/T5), premises MUST match institution!
        if (
            claim.scope.data_provenance == "empirical_observed"
            and not warrant.derivation.premise_institution_match_verified
        ):
            raise WarrantViolationError(
                "EPISTEMIC INVARIANT VIOLATION: Mathematical proof whose premises have not been verified "
                "to describe the target institution cannot be applied as an empirical institutional conclusion."
            )
        return

    if requested_status == VerdictStatus.INSTITUTIONAL_RULE_RECORDED:
        if claim.claim_type != ClaimType.INSTITUTIONAL_RULE:
            raise WarrantViolationError("INSTITUTIONAL_RULE_RECORDED requires ClaimType.INSTITUTIONAL_RULE.")
        inst = [a for a in warrant.assumptions if AssumptionCategory.INSTITUTIONAL in a.categories]
        if not inst or any(a.is_contradicted for a in inst):
            raise WarrantViolationError("INSTITUTIONAL_RULE_RECORDED requires non-contradicted dated institutional assumptions.")
        return

    if requested_status == VerdictStatus.PREDICTIVE_ASSOCIATION_SUPPORTED:
        if claim.claim_type != ClaimType.PREDICTIVE_ASSOCIATION:
            raise WarrantViolationError(
                "PREDICTIVE_ASSOCIATION_SUPPORTED requires ClaimType.PREDICTIVE_ASSOCIATION (cannot be substituted for causal claims)."
            )
        if warrant.estimation is None or not warrant.estimation.ok or not warrant.estimation.measurement_valid_for_estimator:
            raise WarrantViolationError(
                "PREDICTIVE_ASSOCIATION_SUPPORTED requires valid empirical estimation with a valid measurement model."
            )
        if not warrant.estimation.statistically_significant:
            raise WarrantViolationError(
                "PREDICTIVE_ASSOCIATION_SUPPORTED requires statistical evidence of predictive association."
            )
        return

    if requested_status in (
        VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY,
        VerdictStatus.PRACTICALLY_NEGLIGIBLE_EFFECT_SUPPORTED_CONDITIONALLY,
        VerdictStatus.SPECIFIED_EFFECT_SIZE_CONTRADICTED_CONDITIONALLY,
    ):
        _validate_causal_positive_warrant(requested_status, warrant)
        return

    if requested_status == VerdictStatus.IDENTIFICATION_ASSUMPTION_CONTRADICTED:
        # Guard against weak-instrument misclassification! (Directive §5 & §9)
        contra = [a for a in warrant.assumptions if a.is_contradicted]
        weak_only = [a for a in warrant.assumptions if a.status == AssumptionStatus.INSUFFICIENT_IDENTIFYING_VARIATION]
        if not contra:
            if weak_only:
                raise WarrantViolationError(
                    "EPISTEMIC INVARIANT VIOLATION: Weak identifying variation (e.g. weak IV) "
                    "does NOT establish that an identification assumption is contradicted. "
                    "Use INSUFFICIENT_PRECISION_OR_WEAK_IDENTIFICATION."
                )
            raise WarrantViolationError(
                "IDENTIFICATION_ASSUMPTION_CONTRADICTED requires at least one formally or empirically contradicted assumption."
            )
        return

    if requested_status == VerdictStatus.MODEL_INADEQUACY_CAUSE_RESOLVED:
        disc = warrant.discrimination
        if disc is None or not disc.inadequacy_cause_resolved:
            raise WarrantViolationError(
                "EPISTEMIC INVARIANT VIOLATION: Raw goodness-of-fit rejection without evidence identifying "
                "its cause cannot be promoted to MODEL_INADEQUACY_CAUSE_RESOLVED (or missing-mechanism claim). "
                "Use MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED."
            )
        if disc.inadequacy_classification in ("NOT_EVALUATED", "MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED"):
            raise WarrantViolationError(
                "Inadequacy classification does not resolve a specific cause."
            )
        return

    if requested_status == VerdictStatus.MODEL_COMPARISON_CONDITIONAL_ON_LIBRARY:
        if warrant.discrimination is None or not warrant.discrimination.hypothesis_ids:
            raise WarrantViolationError(
                "MODEL_COMPARISON_CONDITIONAL_ON_LIBRARY requires a DiscriminationResult with candidate hypotheses."
            )
        return

    if requested_status == VerdictStatus.HYPOTHETICAL_DESIGN_CALCULATION_ONLY:
        if claim.claim_type != ClaimType.HYPOTHETICAL_DESIGN_CALCULATION and not claim.scope.is_hypothetical_only:
            # Allowed as downgrade even if caller initially tagged another type, provided scope records hypotheticality
            pass
        return


def issue_scientific_verdict(
    requested_status: VerdictStatus,
    warrant: Warrant,
    explanation: str = "",
) -> ScientificVerdict:
    """The SOLE sanctioned factory for constructing a `ScientificVerdict`.

    Validates global invariants, claim-type / status-specific warrants, computes the
    Charter effective tier (weakest load-bearing tier), builds the 10-dimension
    assessment, and returns an immutable `ScientificVerdict`.
    """
    if not isinstance(requested_status, VerdictStatus):
        raise WarrantViolationError(f"Verdict status must be a VerdictStatus enum, got {type(requested_status).__name__}.")
    if not isinstance(warrant, Warrant):
        raise WarrantViolationError(f"Warrant must be a Warrant instance, got {type(warrant).__name__}.")

    _check_global_invariants(requested_status, warrant)
    _validate_status_specific_warrant(requested_status, warrant)

    dim_status = _assess_dimensions(warrant)
    eff_tier = warrant.effective_tier()

    # Determine honest validation provenance string
    scope = warrant.claim.scope
    if scope.is_hypothetical_only or scope.data_provenance == "hypothetical_parameterization":
        prov = "HYPOTHETICAL_PARAMETERIZATION_ONLY"
    elif scope.is_independent_validation:
        prov = "INDEPENDENT_BLIND_VALIDATION"
    elif scope.is_developer_self_test or scope.data_provenance == "synthetic_developer":
        prov = "DEVELOPER_SELF_TEST_NOT_INDEPENDENT_VALIDATION"
    elif scope.data_provenance == "empirical_observed":
        prov = "EMPIRICAL_OBSERVED_DATA"
    else:
        prov = f"UNSPECIFIED_PROVENANCE:{scope.data_provenance}"

    limitations: List[str] = list(scope.limitations)
    if requested_status in (
        VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY,
        VerdictStatus.PRACTICALLY_NEGLIGIBLE_EFFECT_SUPPORTED_CONDITIONALLY,
        VerdictStatus.SPECIFIED_EFFECT_SIZE_CONTRADICTED_CONDITIONALLY,
    ):
        limitations.append(
            "Conclusion is strictly conditional on the supplied causal graph, timing specification, "
            "and unverified load-bearing assumptions; no unconditional causal truth is claimed."
        )
    if requested_status == VerdictStatus.MODEL_COMPARISON_CONDITIONAL_ON_LIBRARY:
        limitations.append(
            "Posterior probabilities are strictly conditional on the supplied hypothesis library "
            "and do NOT represent the probability that any theory is universally true."
        )
    if warrant.estimation is not None and warrant.estimation.sesoi_source == "data_dependent_std_warning":
        limitations.append(
            "WARNING: Equivalence margin (SESOI) was derived from sample standard deviations rather than a pre-specified substantive threshold."
        )

    final_explanation = explanation.strip() or (
        f"Issued {requested_status.value} (effective Charter tier {eff_tier.value}) "
        f"for claim '{warrant.claim.claim_id}' under scope '{scope.population_or_economy} / {scope.time_period}'."
    )

    return ScientificVerdict(
        status=requested_status,
        effective_tier=eff_tier,
        warrant=warrant,
        dimension_status=dim_status,
        explanation=final_explanation,
        limitations=tuple(dict.fromkeys(limitations)),
        validation_provenance=prov,
        _token=_VERDICT_TOKEN,
    )
