"""Controlled Scientific Verdict Construction & Machine-Enforced Epistemic Invariants (Milestone 7.1 — Repair A).

Core architectural invariants enforced by construction:
  1. `ScientificVerdict` CANNOT be directly instantiated with arbitrary strings or booleans.
     Every construction MUST pass through `issue_scientific_verdict(status, warrant)` using
     a module-private token `_VERDICT_TOKEN`.
  2. Explicit trust boundary (`TrustOrigin`): authoritative empirical, causal, formal, and
     institutional verdicts require `ENGINE_COMPUTED` provenance attested by the generating
     M7.1 computational procedure (`ExecutionProvenance`). Caller-asserted or unverified
     externally imported records cannot license authoritative scientific conclusions.
  3. Complete verdict integrity: `verdict_digest` and `verdict_attestation` bind the ENTIRE
     verdict (`verdict_id`, `issued_at_utc`, `verdict_status`, `effective_tier`, `explanation`,
     `validation_provenance`, and `warrant_digest`). `ScientificVerdict.from_dict()` requires
     non-null digests & attestation, checks optional `VerdictRegister` revocation status, and
     re-runs every warrant validator and statistical recomputation.
  4. Claim-type tier ceilings (`CLAIM_TYPE_MIN_TIER`): e.g. `CAUSAL_EFFECT` can never exceed
     `T4_CAUSAL_IDENTIFIED` regardless of caller-supplied tier fields.
  5. Explicit prohibition of all unsupported promotions:
       - Assumed graph -> empirically verified graph (BLOCKED via typed `AssumptionRole.GRAPH_REALITY`)
       - Successful regression -> proof of causation (BLOCKED)
       - Identified estimand -> precisely estimated effect without statistical evidence (BLOCKED)
       - Weak instrument -> contradicted/invalid instrument (BLOCKED; weak-ID recomputed from F)
       - Insignificant estimate -> evidence of zero effect without recomputed TOST (BLOCKED)
       - Raw goodness-of-fit failure or free string -> cause-resolved diagnosis (BLOCKED)
       - Hypothetical simulation/parameterization -> empirical economic finding (BLOCKED)
       - Developer-authored self-test -> independent validation without external reviewer key (BLOCKED)
       - Fixed-library model selection -> scientific discovery or universal truth claim (BLOCKED)
       - Contradictory/undated institutional premises -> T3 institutional rule (BLOCKED via Z3)
       - Stale revoked verdict -> accepted after subsequent contradicting evidence (BLOCKED via VerdictRegister)

Honest Statement of Verification Guarantee (Milestone 7.1 — Repair A):
  Cryptographic hashes and HMAC attestations establish *content integrity* and *procedure binding*
  across public API, JSON serialization, and CLI boundaries: no public API call or tampered JSON
  payload can forge an authoritative verdict without executing the bound M7.1 procedures.
  They do NOT establish that the supplied causal graph, institutional assumptions, or external
  datasets are true descriptions of economic reality. In an open Python process without an
  external key file (`M7_ATTESTATION_KEY_FILE`), a caller with full source/memory access could
  inspect module internals; for sealed independent review, pass an external attestation key and
  reviewer key via environment variables.
"""
from __future__ import annotations

import copy
import json
import os
import re
from enum import Enum
from pathlib import Path
from types import MappingProxyType
from typing import Any, Dict, List, Optional, Tuple

import z3

from .dependency_graph import AssumptionDependencyGraph
from .provenance import (
    _ENGINE_PROVENANCE_TOKEN,
    ExecutionProvenance,
    TrustOrigin,
    VerdictRegister,
    compute_verdict_attestation,
    compute_verdict_digest,
    sha256_canonical,
    utc_now_iso,
    verify_engine_provenance,
    verify_independent_validation_attestation,
    verify_verdict_attestation,
)
from .schema import (
    CLAIM_TYPE_MIN_TIER,
    CLAIM_TYPE_REQUIRED_DIMENSIONS,
    ESTABLISHED_STATUSES,
    AssumptionCategory,
    AssumptionRole,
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

    DELIBERATELY contains NO unconditional causal truth status.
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
    OBSERVABLE_IMPLICATION_REJECTED_CAUSE_UNRESOLVED = "OBSERVABLE_IMPLICATION_REJECTED_CAUSE_UNRESOLVED"
    GRAPH_MISSPECIFIED_NON_LOAD_BEARING = "GRAPH_MISSPECIFIED_NON_LOAD_BEARING"
    UNSUPPORTED_DESIGN_OR_ESTIMAND = "UNSUPPORTED_DESIGN_OR_ESTIMAND"

    # Model comparison, experimental design, and model inadequacy
    MODEL_COMPARISON_CONDITIONAL_ON_LIBRARY = "MODEL_COMPARISON_CONDITIONAL_ON_LIBRARY"
    HYPOTHETICAL_DESIGN_CALCULATION_ONLY = "HYPOTHETICAL_DESIGN_CALCULATION_ONLY"
    MODEL_INADEQUACY_CAUSE_RESOLVED = "MODEL_INADEQUACY_CAUSE_RESOLVED"
    MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED = "MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED"

    # Semantic & inconclusive states
    DISAMBIGUATION_ARTIFACT_ONLY = "DISAMBIGUATION_ARTIFACT_ONLY"
    INCONCLUSIVE_CONFLICTING_EVIDENCE = "INCONCLUSIVE_CONFLICTING_EVIDENCE"


# Closed vocabulary of legitimate inadequacy classifications (fixes W18: no free strings).
ALLOWED_INADEQUACY_CLASSIFICATIONS = frozenset({
    "NOT_EVALUATED",
    "ADEQUATE_FIT",
    "INCORRECT_NOISE_VARIANCE_OR_SCALE",
    "INCORRECT_NOISE_DISTRIBUTION_HEAVY_TAILS",
    "SERIAL_DEPENDENCE_DETECTED",
    "VARIANCE_REGIME_BREAK",
    "STRUCTURAL_INSTABILITY_OR_REGIME_CHANGE",
    "INCORRECT_PARAMETER_VALUES",
    "MEASUREMENT_ERROR_MISMATCH",
    "OMITTED_MECHANISM_OR_STRUCTURAL_PATH_CANDIDATE",
    "MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED",
})

RESOLVED_INADEQUACY_CLASSIFICATIONS = frozenset({
    "INCORRECT_NOISE_VARIANCE_OR_SCALE",
    "INCORRECT_NOISE_DISTRIBUTION_HEAVY_TAILS",
    "SERIAL_DEPENDENCE_DETECTED",
    "VARIANCE_REGIME_BREAK",
    "STRUCTURAL_INSTABILITY_OR_REGIME_CHANGE",
    "INCORRECT_PARAMETER_VALUES",
    "MEASUREMENT_ERROR_MISMATCH",
    "OMITTED_MECHANISM_OR_STRUCTURAL_PATH_CANDIDATE",
})

# Default pairwise institutional incompatibilities checked via Z3 on T3 verdicts (fixes W21).
INSTITUTIONAL_INCOMPATIBILITY_PAIRS: Tuple[Tuple[str, str, str], ...] = (
    (
        "sovereign_fiat_currency_issuer",
        "currency_union_member_without_monetary_sovereignty",
        "Cannot simultaneously issue a sovereign floating fiat currency and lack monetary sovereignty in a currency union.",
    ),
    (
        "fixed_exchange_rate_hard_peg",
        "independent_floating_taylor_rule",
        "Hard exchange-rate peg under free capital mobility is incompatible with an independent Taylor rule.",
    ),
    (
        "full_gold_convertibility",
        "unconstrained_fiat_currency_issuer",
        "Binding gold-convertibility constraint contradicts unconstrained fiat currency issuance.",
    ),
    (
        "fixed_exchange_rate",
        "independent_floating",
        "Fixed exchange rate regime is incompatible with an independent floating monetary policy rule.",
    ),
)

VERIFICATION_GUARANTEE_STATEMENT = (
    "Milestone 7.1 Repair A enforces procedure-bound ExecutionProvenance (SHA-256 + HMAC-SHA256), "
    "full-verdict digest/attestation covering status and explanation, statistical/evidence recomputation, "
    "Charter tier ceilings, Z3 institutional consistency, mandatory dependency-graph audits, and "
    "revocable VerdictRegister checks across public API, JSON deserialization, and CLI paths. "
    "Cryptographic integrity binds outputs to their generating procedures and prevents public-API "
    "fabrication or JSON tampering; it does NOT establish that supplied causal graphs, datasets, "
    "or identifying assumptions are true in reality."
)

# Private sentinel object preventing direct `ScientificVerdict(...)` construction.
_VERDICT_TOKEN = object()


class ScientificVerdict:
    """Immutable, warrant-validated, provenance-attested scientific verdict.

    Cannot be directly instantiated by external callers; must be obtained from
    `issue_scientific_verdict(status, warrant)` or `ScientificVerdict.from_dict(payload)`.
    """

    __slots__ = (
        "_verdict_id",
        "_issued_at_utc",
        "_status",
        "_effective_tier",
        "_claim_id",
        "_claim_type",
        "_warrant_snapshot",
        "_warrant_digest",
        "_verdict_digest",
        "_verdict_attestation",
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
        issued_at_utc: Optional[str] = None,
        verdict_id: Optional[str] = None,
        _token: Any = None,
    ) -> None:
        if _token is not _VERDICT_TOKEN:
            raise WarrantViolationError(
                "Direct construction of ScientificVerdict is prohibited. "
                "Use issue_scientific_verdict(status, warrant) so all epistemic invariants are checked."
            )
        ts = issued_at_utc or utc_now_iso()
        snapshot = copy.deepcopy(warrant.to_dict())
        w_digest = warrant.fingerprint()
        vid = verdict_id or f"V_{w_digest[:12]}_{sha256_canonical({'ts': ts, 'st': status.value})[:8]}"
        v_digest = compute_verdict_digest(
            verdict_status=status.value,
            effective_tier=effective_tier.value,
            claim_id=warrant.claim.claim_id,
            claim_type=warrant.claim.claim_type.value,
            explanation=str(explanation),
            validation_provenance=validation_provenance,
            warrant_digest=w_digest,
            verdict_id=vid,
            issued_at_utc=ts,
        )
        v_att = compute_verdict_attestation(v_digest, w_digest, _token=_ENGINE_PROVENANCE_TOKEN)

        object.__setattr__(self, "_verdict_id", vid)
        object.__setattr__(self, "_issued_at_utc", ts)
        object.__setattr__(self, "_status", status)
        object.__setattr__(self, "_effective_tier", effective_tier)
        object.__setattr__(self, "_claim_id", warrant.claim.claim_id)
        object.__setattr__(self, "_claim_type", warrant.claim.claim_type)
        object.__setattr__(self, "_warrant_snapshot", snapshot)
        object.__setattr__(self, "_warrant_digest", w_digest)
        object.__setattr__(self, "_verdict_digest", v_digest)
        object.__setattr__(self, "_verdict_attestation", v_att)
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
    def verdict_id(self) -> str:
        return self._verdict_id

    @property
    def issued_at_utc(self) -> str:
        return self._issued_at_utc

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
    def verdict_digest(self) -> str:
        return self._verdict_digest

    @property
    def verdict_attestation(self) -> str:
        return self._verdict_attestation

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
            "verdict_id": self._verdict_id,
            "issued_at_utc": self._issued_at_utc,
            "claim_id": self._claim_id,
            "claim_type": self._claim_type.value,
            "verdict_status": self._status.value,
            "effective_tier": self._effective_tier.value,
            "warrant_digest": self._warrant_digest,
            "verdict_digest": self._verdict_digest,
            "verdict_attestation": self._verdict_attestation,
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
    def from_dict(
        cls,
        payload: Dict[str, Any],
        *,
        registry: Optional[VerdictRegister] = None,
        require_registered: bool = False,
    ) -> "ScientificVerdict":
        """Re-construct, authenticate, check revocation, AND re-validate a verdict from JSON/dict.

        Enforces W02, W06, W07, W10, W20:
          - Requires mandatory `warrant_digest`, `verdict_digest`, and `verdict_attestation`.
          - Verifies both digests and HMAC attestation covering status, tier, explanation, and warrant.
          - Checks `VerdictRegister` (explicit or via `M7_VERDICT_REGISTRY` env var) for revocation.
          - Re-runs every provenance, statistical, and epistemic invariant via `issue_scientific_verdict()`.
        """
        if not isinstance(payload, dict):
            raise WarrantViolationError("Verdict payload must be a dict.")
        for req_key in ("warrant", "verdict_status", "warrant_digest", "verdict_digest", "verdict_attestation"):
            if not payload.get(req_key):
                raise WarrantViolationError(
                    f"Serialized verdict missing mandatory integrity field '{req_key}' (fixes W02/W06/W07)."
                )
        try:
            status = VerdictStatus(payload["verdict_status"])
        except Exception as exc:
            raise WarrantViolationError(f"Unknown or illegal verdict_status: {payload.get('verdict_status')}") from exc
        try:
            warrant = Warrant.from_dict(payload["warrant"])
        except Exception as exc:
            raise WarrantViolationError(f"Invalid or tampered warrant payload: {exc}") from exc

        recomputed_w_digest = warrant.fingerprint()
        claimed_w_digest = str(payload["warrant_digest"])
        if claimed_w_digest != recomputed_w_digest:
            raise WarrantViolationError(
                f"Warrant digest mismatch (possible JSON tampering): claimed={claimed_w_digest}, "
                f"recomputed={recomputed_w_digest}."
            )

        recomputed_v_digest = compute_verdict_digest(
            verdict_status=status.value,
            effective_tier=str(payload.get("effective_tier", "")),
            claim_id=str(payload.get("claim_id", "")),
            claim_type=str(payload.get("claim_type", "")),
            explanation=str(payload.get("explanation", "")),
            validation_provenance=str(payload.get("validation_provenance", "")),
            warrant_digest=recomputed_w_digest,
            verdict_id=str(payload.get("verdict_id", "")),
            issued_at_utc=str(payload.get("issued_at_utc", "")),
        )
        claimed_v_digest = str(payload["verdict_digest"])
        if claimed_v_digest != recomputed_v_digest:
            raise WarrantViolationError(
                "Verdict digest mismatch: verdict_status, explanation, tier, or metadata was altered after issuance."
            )

        if not verify_verdict_attestation(recomputed_v_digest, recomputed_w_digest, payload.get("verdict_attestation")):
            raise WarrantViolationError(
                "Verdict attestation HMAC failed: verdict cannot be authenticated as engine-issued."
            )

        # Check revocation / subsequent contradicting evidence in VerdictRegister (fixes W20)
        eff_reg = registry
        if eff_reg is None:
            env_reg_path = os.environ.get("M7_VERDICT_REGISTRY")
            if env_reg_path:
                eff_reg = VerdictRegister(Path(env_reg_path))
        if eff_reg is not None:
            ok_reg, reg_msg = eff_reg.check_verdict(payload, require_registered=require_registered)
            if not ok_reg:
                raise WarrantViolationError(f"VerdictRegister rejected verdict: {reg_msg}")

        return issue_scientific_verdict(
            requested_status=status,
            warrant=warrant,
            explanation=str(payload.get("explanation", "")),
            _preserve_issued_at_utc=str(payload.get("issued_at_utc", "")) or None,
            _preserve_verdict_id=str(payload.get("verdict_id", "")) or None,
        )

    @classmethod
    def from_json(
        cls,
        raw: str,
        *,
        registry: Optional[VerdictRegister] = None,
        require_registered: bool = False,
    ) -> "ScientificVerdict":
        return cls.from_dict(json.loads(raw), registry=registry, require_registered=require_registered)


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


def _peek_recomputed_status(a) -> AssumptionStatus:
    tmp = copy.deepcopy(a)
    return tmp.recompute_status()


def _is_graph_reality_assumption(a) -> bool:
    if a.role == AssumptionRole.GRAPH_REALITY:
        return True
    aid_l = a.assumption_id.lower()
    stmt_l = a.statement.lower()
    if "graph_matches_reality" in aid_l or "dag_is_true" in aid_l or "true_dag" in aid_l:
        return True
    if (AssumptionCategory.CAUSAL in a.categories or AssumptionCategory.IDENTIFICATION in a.categories):
        if any(phrase in stmt_l for phrase in (
            "true data-generating graph",
            "dag is the true",
            "graph matches reality",
            "causal graph accurately reflects real",
        )):
            return True
    return False


def _token_present(token: str, text: str) -> bool:
    """Case-insensitive identifier boundary check for variable/estimand cross-checking (W15)."""
    if not token or not text:
        return False
    pattern = r"(?<![A-Za-z0-9_])" + re.escape(token.lower()) + r"(?![A-Za-z0-9_])"
    return re.search(pattern, text.lower()) is not None


def _check_institutional_consistency_z3(inst_assumps: List[Any]) -> Tuple[bool, List[str]]:
    """Run Z3 mutual-exclusivity check across normalized institutional premises (fixes W21)."""
    normalized_texts: List[Tuple[str, str]] = []
    for a in inst_assumps:
        blob = f"{a.assumption_id} {a.statement} {a.formal_representation or ''}".lower().replace("-", "_").replace(" ", "_")
        normalized_texts.append((a.assumption_id, blob))

    s = z3.Solver()
    bvars = {aid: z3.Bool(aid) for aid, _ in normalized_texts}
    for bv in bvars.values():
        s.add(bv)

    conflicts: List[str] = []
    for kw_a, kw_b, reason in INSTITUTIONAL_INCOMPATIBILITY_PAIRS:
        matches_a = [aid for aid, blob in normalized_texts if kw_a in blob]
        matches_b = [aid for aid, blob in normalized_texts if kw_b in blob]
        for a_id in matches_a:
            for b_id in matches_b:
                if a_id != b_id:
                    s.add(z3.Not(z3.And(bvars[a_id], bvars[b_id])))
                    conflicts.append(f"{a_id} vs {b_id}: {reason}")
    return (s.check() == z3.sat), conflicts


def _check_global_invariants(requested_status: VerdictStatus, warrant: Warrant) -> None:
    """Invariants that hold across ALL claim types and verdicts."""
    claim = warrant.claim
    scope = claim.scope

    # Global Invariant 1: Semantic disambiguation required for non-disambiguation substantive claims
    if not claim.semantically_disambiguated and requested_status != VerdictStatus.DISAMBIGUATION_ARTIFACT_ONLY:
        raise WarrantViolationError(
            "Cannot issue substantive scientific verdict for an ambiguous / undisambiguated claim."
        )

    # Global Invariant 1b: Charter Tier Ceiling by ClaimType (fixes W03)
    min_tier = CLAIM_TYPE_MIN_TIER.get(claim.claim_type, KnowledgeTier.T7_PREDICTION_OR_UNTESTED)
    if claim.claimed_tier.rank < min_tier.rank:
        raise WarrantViolationError(
            f"EPISTEMIC INVARIANT VIOLATION: ClaimType.{claim.claim_type.value} cannot claim tier "
            f"{claim.claimed_tier.value} (ceiling is {min_tier.value} or weaker)."
        )

    # Global Invariant 2: Supplied causal graph can NEVER be marked as empirically verified reality!
    if warrant.identification is not None and warrant.identification.graph_reality_verified:
        raise WarrantViolationError(
            "EPISTEMIC INVARIANT VIOLATION: An assumed causal graph cannot be marked "
            "`graph_reality_verified=True`. Identification is always conditional on the supplied graph."
        )
    for a in warrant.assumptions:
        if _is_graph_reality_assumption(a) and a.is_established:
            raise WarrantViolationError(
                f"EPISTEMIC INVARIANT VIOLATION: Graph-reality assumption '{a.assumption_id}' "
                f"cannot have established status {a.status.value} (fixes W12)."
            )
        # Re-check evidence consistency for ALL statuses (fixes W11: stale ASSUMED_NOT_VERIFIED with failing evidence!)
        if a.evidence_history:
            expected = _peek_recomputed_status(a)
            if expected != a.status:
                raise WarrantViolationError(
                    f"Assumption '{a.assumption_id}' status {a.status.value} is inconsistent "
                    f"with its evidence history (recomputed: {expected.value}; fixes W11)."
                )
        else:
            # No evidence-free established statuses except pure DEFINITIONAL (fixes W12)
            if a.status in ESTABLISHED_STATUSES and a.status != AssumptionStatus.DEFINITIONAL:
                raise WarrantViolationError(
                    f"EPISTEMIC INVARIANT VIOLATION: Assumption '{a.assumption_id}' cannot hold "
                    f"established status {a.status.value} without supporting evidence in evidence_history."
                )

    # Global Invariant 3: Independent validation requires external reviewer attestation (fixes W13)
    if scope.is_developer_self_test and scope.is_independent_validation:
        raise WarrantViolationError(
            "EPISTEMIC INVARIANT VIOLATION: A developer-authored test cannot simultaneously "
            "be labeled `is_independent_validation=True`."
        )
    if scope.data_provenance == "synthetic_developer" and scope.is_independent_validation:
        raise WarrantViolationError(
            "EPISTEMIC INVARIANT VIOLATION: Developer synthetic data cannot be labeled independent validation."
        )
    if scope.is_independent_validation:
        if not verify_independent_validation_attestation(
            scope.reviewer_id,
            scope.reviewer_attestation,
            scope.population_or_economy,
            scope.time_period,
            scope.data_provenance,
        ):
            raise WarrantViolationError(
                "EPISTEMIC INVARIANT VIOLATION: `is_independent_validation=True` cannot be self-declared "
                "without a verified external reviewer attestation (fixes W13)."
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


def _validate_estimation_internal_consistency(est) -> None:
    """Recompute weak_identification, statistically_significant, and TOST from recorded statistics (fixes W08, W09, W16)."""
    # 1. Recompute weak identification from recorded first-stage F statistics (fixes W09)
    f_vals = [v for v in (est.first_stage_f_robust, est.first_stage_f_conv) if v is not None]
    if f_vals:
        if (est.first_stage_f_robust is not None and est.first_stage_f_robust < 10.0) or (
            est.first_stage_f_robust is None and est.first_stage_f_conv is not None and est.first_stage_f_conv < 10.0
        ):
            if not est.weak_identification:
                raise WarrantViolationError(
                    f"PROVENANCE/STATISTICS MISMATCH: Recorded first-stage F "
                    f"(robust={est.first_stage_f_robust}, conv={est.first_stage_f_conv}) < 10 "
                    "requires weak_identification=True (fixes W09)."
                )

    # 2. Recompute statistical significance from ci95 / p_value / AR set (fixes W08 & Repair A6)
    if est.ci95 is not None:
        ci_excludes_zero = bool(est.ci95[0] > 0.0 or est.ci95[1] < 0.0)
        p_sig = True if est.p_value is None else bool(est.p_value < 0.05)
        recomputed_sig = ci_excludes_zero and p_sig
        if est.ar_ci95 is not None or est.ar_bounded is not None:
            recomputed_sig = bool(recomputed_sig and est.ar_bounded and est.ar_excludes_zero)
        if est.statistically_significant is True and not recomputed_sig:
            raise WarrantViolationError(
                f"STATISTICAL MISMATCH: `statistically_significant=True` disagrees with recorded "
                f"ci95={est.ci95}, p_value={est.p_value}, ar_ci95={est.ar_ci95} (fixes W08)."
            )
    elif est.ar_bounded is False and est.statistically_significant is True:
        raise WarrantViolationError(
            "STATISTICAL MISMATCH: Cannot mark `statistically_significant=True` when AR confidence set is unbounded."
        )

    # 3. Recompute TOST from ci90 (and ar_ci90 if present) vs sesoi_raw (fixes W16)
    if est.tost_passed is True:
        if est.sesoi_raw is None or est.sesoi_raw <= 0:
            raise WarrantViolationError("STATISTICAL MISMATCH: `tost_passed=True` without positive sesoi_raw.")
        if est.ci90 is None:
            raise WarrantViolationError("STATISTICAL MISMATCH: `tost_passed=True` without recorded ci90.")
        delta = abs(float(est.sesoi_raw))
        wald_in = bool(est.ci90[0] > -delta and est.ci90[1] < delta)
        ar_in = True
        if est.ar_ci90 is not None:
            ar_in = bool(est.ar_ci90[0] > -delta and est.ar_ci90[1] < delta)
        if not (wald_in and ar_in):
            raise WarrantViolationError(
                f"STATISTICAL MISMATCH: `tost_passed=True` disagrees with ci90={est.ci90} "
                f"(and ar_ci90={est.ar_ci90}) vs SESOI=+/-{delta} (fixes W16)."
            )


def _validate_causal_positive_warrant(
    requested_status: VerdictStatus,
    warrant: Warrant,
    dependency_graph: Optional[AssumptionDependencyGraph] = None,
) -> None:
    """Enforce strict provenance, statistical recomputation, cross-checks, and dependency warrants."""
    if warrant.claim.claim_type != ClaimType.CAUSAL_EFFECT:
        raise WarrantViolationError(
            f"Verdict {requested_status.value} requires ClaimType.CAUSAL_EFFECT, got {warrant.claim.claim_type.value}."
        )
    ident = warrant.identification
    est = warrant.estimation

    # 1. Substantive, graph-dependent, ENGINE_COMPUTED identification certificate (fixes W01, W02)
    if ident is None:
        raise WarrantViolationError(
            f"Cannot issue {requested_status.value} without a substantive IdentificationResult (no causal ID strategy)."
        )
    ok_id_prov, msg_id_prov = verify_engine_provenance(
        ident.provenance, ident.to_dict(), allowed_procedure_prefixes=("m7.identification.",)
    )
    if not ok_id_prov:
        raise WarrantViolationError(
            f"PROVENANCE VIOLATION on IdentificationResult: {msg_id_prov}"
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

    # 2. ENGINE_COMPUTED empirical estimation evidence (fixes W01, W02, W08, W09, W16)
    if est is None or not est.ok or est.beta is None or est.se is None or est.ci95 is None:
        raise WarrantViolationError(
            f"Cannot issue {requested_status.value}: an identified estimand without valid empirical statistical estimation is NOT a precisely estimated effect."
        )
    ok_est_prov, msg_est_prov = verify_engine_provenance(
        est.provenance, est.to_dict(), allowed_procedure_prefixes=("m7.audit.", "m7.estimation.")
    )
    if not ok_est_prov:
        raise WarrantViolationError(
            f"PROVENANCE VIOLATION on EstimationResult: {msg_est_prov}"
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

    # Cross-check statistical consistency (W08, W09, W16)
    _validate_estimation_internal_consistency(est)

    # Cross-check claim, certificate, and estimation variables/graph (fixes W15)
    if est.treatment is not None and est.treatment != ident.treatment:
        raise WarrantViolationError(
            f"VARIABLE MISMATCH: Estimation treatment '{est.treatment}' != certificate treatment '{ident.treatment}'."
        )
    if est.outcome is not None and est.outcome != ident.outcome:
        raise WarrantViolationError(
            f"VARIABLE MISMATCH: Estimation outcome '{est.outcome}' != certificate outcome '{ident.outcome}'."
        )
    if not (_token_present(ident.treatment, est.estimand) and _token_present(ident.outcome, est.estimand)):
        raise WarrantViolationError(
            f"ESTIMAND MISMATCH: Estimation estimand '{est.estimand}' does not reference certificate "
            f"treatment '{ident.treatment}' and outcome '{ident.outcome}' (fixes W15)."
        )
    if warrant.claim.estimand_summary:
        if not (
            _token_present(ident.treatment, warrant.claim.estimand_summary)
            and _token_present(ident.outcome, warrant.claim.estimand_summary)
        ):
            raise WarrantViolationError(
                f"CLAIM/CERTIFICATE MISMATCH: Claim estimand_summary '{warrant.claim.estimand_summary}' "
                f"does not match certificate treatment '{ident.treatment}' / outcome '{ident.outcome}' (fixes W15)."
            )
    if est.provenance.model_or_graph_hash and est.provenance.model_or_graph_hash != ident.graph_hash:
        raise WarrantViolationError(
            f"GRAPH HASH MISMATCH: Estimation bound to graph '{est.provenance.model_or_graph_hash}' "
            f"but certificate has graph_hash '{ident.graph_hash}' (fixes W15)."
        )
    if est.provenance.assumptions_digest is not None:
        actual_a_digest = sha256_canonical([a.to_dict() for a in warrant.assumptions])
        if actual_a_digest != est.provenance.assumptions_digest:
            raise WarrantViolationError(
                "EVIDENCE TAMPERING DETECTED: Warrant assumptions/evidence history was modified after "
                "engine estimation (assumptions_digest mismatch; fixes W10)."
            )

    # 3. Require explicit unverified GRAPH_REALITY assumption (fixes W12)
    if not any(_is_graph_reality_assumption(a) for a in warrant.assumptions):
        raise WarrantViolationError(
            f"Cannot issue {requested_status.value}: causal warrant must explicitly expose a "
            "non-established AssumptionRole.GRAPH_REALITY assumption."
        )

    # 4. No contradicted load-bearing identification or causal assumptions + MANDATORY engine dependency audit (fixes W22, P8)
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

    if dependency_graph is not None:
        dep_status = dependency_graph.derive_conclusion_support_status(warrant.claim.claim_id)
        if not dep_status["has_intact_derivation"]:
            raise WarrantViolationError(
                f"Cannot issue {requested_status.value}: live AssumptionDependencyGraph reports "
                f"{dep_status['support_status']} (contradicted={dep_status['contradicted_assumptions']})."
            )
    else:
        if warrant.dependency_audit is None:
            raise WarrantViolationError(
                f"Cannot issue {requested_status.value}: engine-computed `dependency_audit` is mandatory "
                "for causal verdicts (fixes W22)."
            )
        dep_prov = ExecutionProvenance.from_dict(warrant.dependency_audit.get("provenance"))
        ok_dep_prov, msg_dep_prov = verify_engine_provenance(
            dep_prov,
            warrant.dependency_audit,
            allowed_procedure_prefixes=("m7.epistemology.dependency_graph.",),
        )
        if not ok_dep_prov:
            raise WarrantViolationError(
                f"PROVENANCE VIOLATION on dependency_audit: {msg_dep_prov} (fixes W10/W22)."
            )
        if not warrant.dependency_audit.get("has_intact_derivation", False):
            raise WarrantViolationError(
                f"Cannot issue {requested_status.value}: dependency graph reports NO intact derivation path."
            )

    # 5. Must expose load-bearing assumptions (no hidden unconditional causal claims!)
    if not warrant.load_bearing_assumptions():
        raise WarrantViolationError(
            f"Cannot issue {requested_status.value}: every causal conclusion MUST expose its load-bearing assumptions."
        )

    # 6. Status-specific statistical gates
    if requested_status == VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY:
        # Repair A6: For IV designs, ALWAYS gate SUPPORT on bounded AR95 excluding zero (not Wald alone!)
        if ident.identification_method == "iv" or est.ar_bounded is not None or est.ar_ci95 is not None:
            if not (est.ar_bounded and est.ar_excludes_zero):
                raise WarrantViolationError(
                    "Cannot issue CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY for IV unless "
                    "the weak-IV-robust Anderson-Rubin 95% set is bounded and excludes zero (Repair A6)."
                )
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

    elif requested_status == VerdictStatus.SPECIFIED_EFFECT_SIZE_CONTRADICTED_CONDITIONALLY:
        if est.specified_effect_size is None:
            raise WarrantViolationError(
                "Cannot issue SPECIFIED_EFFECT_SIZE_CONTRADICTED_CONDITIONALLY without a recorded "
                "`specified_effect_size` in EstimationResult (fixes W07)."
            )
        target = float(est.specified_effect_size)
        outside_wald = bool(target < est.ci95[0] or target > est.ci95[1])
        outside_ar = True
        if est.ar_ci95 is not None and est.ar_bounded:
            outside_ar = bool(target < est.ar_ci95[0] or target > est.ar_ci95[1])
        elif est.weak_identification and not est.ar_bounded:
            outside_ar = False
        if not (outside_wald and outside_ar):
            raise WarrantViolationError(
                f"Cannot issue SPECIFIED_EFFECT_SIZE_CONTRADICTED_CONDITIONALLY: specified_effect_size={target} "
                f"is NOT excluded by ci95={est.ci95} / ar_ci95={est.ar_ci95} (fixes W07)."
            )


def _validate_status_specific_warrant(
    requested_status: VerdictStatus,
    warrant: Warrant,
    dependency_graph: Optional[AssumptionDependencyGraph] = None,
) -> None:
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
        ok_der, msg_der = verify_engine_provenance(
            warrant.derivation.provenance,
            warrant.derivation.to_dict(),
            allowed_procedure_prefixes=(
                "m7.epistemology.schema.verify_accounting_identity",
                "m7.epistemology.schema.verify_formal_derivation",
            ),
        )
        if not ok_der or not warrant.derivation.proof_artifact_digest:
            raise WarrantViolationError(
                f"PROVENANCE VIOLATION: ESTABLISHED_BY_DEFINITION_OR_IDENTITY requires a machine-checked "
                f"Derivation from verify_accounting_identity()/verify_formal_derivation() ({msg_der}; fixes W04)."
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
        ok_der, msg_der = verify_engine_provenance(
            warrant.derivation.provenance,
            warrant.derivation.to_dict(),
            allowed_procedure_prefixes=(
                "m7.epistemology.schema.verify_formal_derivation",
                "m7.epistemology.schema.verify_accounting_identity",
            ),
        )
        if not ok_der:
            raise WarrantViolationError(
                f"PROVENANCE VIOLATION: Formal derivation must be produced by verify_formal_derivation() ({msg_der})."
            )
        # Institution-match guard fires for ANY scope that is not explicitly `formal_model_only` (fixes W05)!
        if (
            claim.scope.data_provenance != "formal_model_only"
            and not warrant.derivation.premise_institution_match_verified
        ):
            raise WarrantViolationError(
                "EPISTEMIC INVARIANT VIOLATION: Mathematical proof scoped outside `formal_model_only` "
                f"(got data_provenance='{claim.scope.data_provenance}', economy='{claim.scope.population_or_economy}') "
                "whose premises have not been verified to describe the target institution cannot be applied "
                "as an institutional/empirical conclusion (fixes W05)."
            )
        return

    if requested_status == VerdictStatus.INSTITUTIONAL_RULE_RECORDED:
        if claim.claim_type != ClaimType.INSTITUTIONAL_RULE:
            raise WarrantViolationError("INSTITUTIONAL_RULE_RECORDED requires ClaimType.INSTITUTIONAL_RULE.")
        inst = [a for a in warrant.assumptions if AssumptionCategory.INSTITUTIONAL in a.categories]
        if not inst or any(a.is_contradicted for a in inst):
            raise WarrantViolationError("INSTITUTIONAL_RULE_RECORDED requires non-contradicted dated institutional assumptions.")
        for a in inst:
            if a.status != AssumptionStatus.INSTITUTIONALLY_VERIFIED:
                raise WarrantViolationError(
                    f"Institutional assumption '{a.assumption_id}' must have status INSTITUTIONALLY_VERIFIED, "
                    f"got {a.status.value} (fixes W21)."
                )
            if not a.dated_effective_period or not a.dated_effective_period.strip():
                raise WarrantViolationError(
                    f"Institutional assumption '{a.assumption_id}' lacks a dated_effective_period (fixes W21)."
                )
            inst_ev = [
                e for e in a.evidence_history
                if e.is_active and e.kind == EvidenceKind.INSTITUTIONAL_RECORD and e.passed is True
            ]
            if not inst_ev or not any(
                verify_engine_provenance(
                    e.provenance, e.to_dict(), allowed_procedure_prefixes=("m7.epistemology.schema.record_institutional_assumption",)
                )[0]
                for e in inst_ev
            ):
                raise WarrantViolationError(
                    f"Institutional assumption '{a.assumption_id}' lacks engine-attested INSTITUTIONAL_RECORD evidence (fixes W21)."
                )
        z3_ok, conflicts = _check_institutional_consistency_z3(inst)
        if not z3_ok:
            raise WarrantViolationError(
                f"EPISTEMIC INVARIANT VIOLATION: Mutually exclusive institutional premises detected via Z3: "
                f"{conflicts} (fixes W21)."
            )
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
        ok_est, msg_est = verify_engine_provenance(
            warrant.estimation.provenance,
            warrant.estimation.to_dict(),
            allowed_procedure_prefixes=("m7.audit.", "m7.estimation."),
        )
        if not ok_est:
            raise WarrantViolationError(f"PROVENANCE VIOLATION on predictive EstimationResult: {msg_est}")
        _validate_estimation_internal_consistency(warrant.estimation)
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
        _validate_causal_positive_warrant(requested_status, warrant, dependency_graph=dependency_graph)
        return

    if requested_status == VerdictStatus.IDENTIFICATION_ASSUMPTION_CONTRADICTED:
        # Guard against weak-IV misclassification AND unrelated evidence-free contradictions (fixes W17)!
        id_categories = {
            AssumptionCategory.IDENTIFICATION,
            AssumptionCategory.CAUSAL,
            AssumptionCategory.INTERVENTION,
            AssumptionCategory.INSTITUTIONAL,
        }
        contra_id_assumps = [
            a for a in warrant.assumptions
            if a.is_contradicted and bool(set(a.categories) & id_categories)
        ]
        weak_only = [a for a in warrant.assumptions if a.status == AssumptionStatus.INSUFFICIENT_IDENTIFYING_VARIATION]
        if not contra_id_assumps:
            if weak_only:
                raise WarrantViolationError(
                    "EPISTEMIC INVARIANT VIOLATION: Weak identifying variation (e.g. weak IV) "
                    "does NOT establish that an identification assumption is contradicted. "
                    "Use INSUFFICIENT_PRECISION_OR_WEAK_IDENTIFICATION."
                )
            raise WarrantViolationError(
                "IDENTIFICATION_ASSUMPTION_CONTRADICTED requires at least one contradicted "
                "IDENTIFICATION/CAUSAL/INTERVENTION/INSTITUTIONAL assumption (fixes W17)."
            )
        # Require actual ENGINE_COMPUTED failing evidence backing at least one contradicted ID assumption!
        verified_failing_ev = False
        for a in contra_id_assumps:
            for ev in a.evidence_history:
                if ev.is_active and ev.passed is False:
                    ok_ev, _ = verify_engine_provenance(
                        ev.provenance,
                        ev.to_dict(),
                        allowed_procedure_prefixes=("m7.audit.", "m7.identification.", "m7.epistemology."),
                    )
                    if ok_ev:
                        verified_failing_ev = True
                        break
            if verified_failing_ev:
                break
        if not verified_failing_ev:
            raise WarrantViolationError(
                "PROVENANCE VIOLATION: IDENTIFICATION_ASSUMPTION_CONTRADICTED requires active failing "
                "ENGINE_COMPUTED evidence backing the contradicted identification assumption (fixes W17)."
            )
        return

    if requested_status == VerdictStatus.OBSERVABLE_IMPLICATION_REJECTED_CAUSE_UNRESOLVED:
        all_evs = list(warrant.evidence) + [ev for a in warrant.assumptions for ev in a.evidence_history]
        has_verified_fail = any(
            ev.is_active
            and ev.passed is False
            and verify_engine_provenance(
                ev.provenance,
                ev.to_dict(),
                allowed_procedure_prefixes=("m7.audit.", "m7.identification.", "m7.epistemology."),
            )[0]
            for ev in all_evs
        )
        if not has_verified_fail:
            raise WarrantViolationError(
                "OBSERVABLE_IMPLICATION_REJECTED_CAUSE_UNRESOLVED requires at least one active failing "
                "ENGINE_COMPUTED observable-implication diagnostic."
            )
        return

    if requested_status == VerdictStatus.GRAPH_MISSPECIFIED_NON_LOAD_BEARING:
        if warrant.identification is None or not warrant.identification.identified_conditionally:
            raise WarrantViolationError(
                "GRAPH_MISSPECIFIED_NON_LOAD_BEARING requires a conditionally identified IdentificationResult."
            )
        ok_id, msg_id = verify_engine_provenance(
            warrant.identification.provenance,
            warrant.identification.to_dict(),
            allowed_procedure_prefixes=("m7.identification.",),
        )
        if not ok_id:
            raise WarrantViolationError(f"PROVENANCE VIOLATION on IdentificationResult: {msg_id}")
        all_evs = list(warrant.evidence) + [ev for a in warrant.assumptions for ev in a.evidence_history]
        has_ci_fail = any(
            ev.is_active
            and ev.passed is False
            and ev.test_name.startswith("dag_ci:")
            and verify_engine_provenance(
                ev.provenance,
                ev.to_dict(),
                allowed_procedure_prefixes=("m7.audit.",),
            )[0]
            for ev in all_evs
        )
        if not has_ci_fail:
            raise WarrantViolationError(
                "GRAPH_MISSPECIFIED_NON_LOAD_BEARING requires a failing ENGINE_COMPUTED non-load-bearing DAG CI test."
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
        if disc.inadequacy_classification not in RESOLVED_INADEQUACY_CLASSIFICATIONS:
            raise WarrantViolationError(
                f"EPISTEMIC INVARIANT VIOLATION: Inadequacy classification '{disc.inadequacy_classification}' "
                "is not a sanctioned resolved classification enum value (fixes W18)."
            )
        ok_disc, msg_disc = verify_engine_provenance(
            disc.provenance,
            disc.to_dict(),
            allowed_procedure_prefixes=("m7.inadequacy.", "m7.experiments."),
        )
        if not ok_disc:
            raise WarrantViolationError(
                f"PROVENANCE VIOLATION on DiscriminationResult for inadequacy diagnosis: {msg_disc} (fixes W18)."
            )
        return

    if requested_status == VerdictStatus.MODEL_COMPARISON_CONDITIONAL_ON_LIBRARY:
        disc = warrant.discrimination
        if disc is None or not disc.hypothesis_ids:
            raise WarrantViolationError(
                "MODEL_COMPARISON_CONDITIONAL_ON_LIBRARY requires a DiscriminationResult with candidate hypotheses."
            )
        ok_disc, msg_disc = verify_engine_provenance(
            disc.provenance,
            disc.to_dict(),
            allowed_procedure_prefixes=("m7.experiments.",),
        )
        if not ok_disc:
            raise WarrantViolationError(
                f"PROVENANCE VIOLATION on DiscriminationResult: {msg_disc} (fixes W19)."
            )
        if not disc.dataset_fingerprint or not disc.provenance.dataset_fingerprint:
            raise WarrantViolationError(
                "PROVENANCE VIOLATION: MODEL_COMPARISON_CONDITIONAL_ON_LIBRARY requires a non-null "
                "engine-bound dataset_fingerprint from observed data (hypothetical parameterizations "
                "must use HYPOTHETICAL_DESIGN_CALCULATION_ONLY; fixes W19)."
            )
        return

    if requested_status == VerdictStatus.HYPOTHETICAL_DESIGN_CALCULATION_ONLY:
        return


def issue_scientific_verdict(
    requested_status: VerdictStatus,
    warrant: Warrant,
    explanation: str = "",
    *,
    dependency_graph: Optional[AssumptionDependencyGraph] = None,
    registry: Optional[VerdictRegister] = None,
    _preserve_issued_at_utc: Optional[str] = None,
    _preserve_verdict_id: Optional[str] = None,
) -> ScientificVerdict:
    """The SOLE sanctioned factory for constructing a `ScientificVerdict`.

    Validates global invariants, provenance bindings, claim-type / status-specific warrants,
    computes the Charter effective tier (capped by claim type & weakest load-bearing tier),
    builds the 10-dimension assessment, and returns an immutable, attested `ScientificVerdict`.
    """
    if not isinstance(requested_status, VerdictStatus):
        raise WarrantViolationError(f"Verdict status must be a VerdictStatus enum, got {type(requested_status).__name__}.")
    if not isinstance(warrant, Warrant):
        raise WarrantViolationError(f"Warrant must be a Warrant instance, got {type(warrant).__name__}.")

    _check_global_invariants(requested_status, warrant)
    _validate_status_specific_warrant(requested_status, warrant, dependency_graph=dependency_graph)

    dim_status = _assess_dimensions(warrant)
    eff_tier = warrant.effective_tier()

    # Determine honest validation provenance string (never trusts self-declared independent validation!)
    scope = warrant.claim.scope
    if scope.is_hypothetical_only or scope.data_provenance == "hypothetical_parameterization":
        prov = "HYPOTHETICAL_PARAMETERIZATION_ONLY"
    elif scope.is_independent_validation and verify_independent_validation_attestation(
        scope.reviewer_id,
        scope.reviewer_attestation,
        scope.population_or_economy,
        scope.time_period,
        scope.data_provenance,
    ):
        prov = f"INDEPENDENT_BLIND_VALIDATION:{scope.reviewer_id}"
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

    verdict = ScientificVerdict(
        status=requested_status,
        effective_tier=eff_tier,
        warrant=warrant,
        dimension_status=dim_status,
        explanation=final_explanation,
        limitations=tuple(dict.fromkeys(limitations)),
        validation_provenance=prov,
        issued_at_utc=_preserve_issued_at_utc,
        verdict_id=_preserve_verdict_id,
        _token=_VERDICT_TOKEN,
    )
    if registry is not None:
        registry.register_verdict(verdict.to_dict())
    return verdict
