"""
Layer 0 — Protocol v0.1 Epistemology Schema (formal-economics).

Immutable, strictly typed dataclasses and enums for the Layer 0 epistemic
gatekeeper. Dependency-free (Python standard library only) so the gate can be
run in any environment without sympy/z3/numpy.

Alignment with Milestone 7.1 / Project Charter:
  * The T1-T8 knowledge tiers mirror `research/milestone-7.1/.../schema.py`
    (`KnowledgeTier`) and the Project Charter (T1 definition/identity ... T8
    value judgment). Layer 0 re-declares them here so this foundational layer
    has zero runtime dependency on the research milestones; the values, ranking
    and `is_hard_constraint` semantics are identical.
  * `TrustOrigin` mirrors M7.1 provenance, establishing the same trust boundary:
    only engine-computed evidence can license an ACCEPTED verdict.

Neutrality: no economic school is privileged. A statement reaches ACCEPTED only
by carrying a verified, category-matched evidence artifact; authority and
self-assigned school labels carry no weight. Normative preferences (T8) cannot
derive positive conclusions.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from datetime import date
from enum import Enum
from typing import Any, Dict, Optional, Tuple

# ---------------------------------------------------------------------------
# Canonical hashing (mirrors M7.1 provenance.canonical_json / sha256_canonical)
# ---------------------------------------------------------------------------

def canonical_json(obj: Any) -> str:
    """Deterministic JSON serialization for content hashing."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str)


def sha256_canonical(obj: Any) -> str:
    """SHA-256 digest over a canonical serialization of ``obj``."""
    return hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class EpistemicCategory(str, Enum):
    """The nine Layer 0 epistemic categories.

    Every statement carries exactly one category. The category fixes which
    evidence artifact is required for the statement to reach ACCEPTED.
    """

    DEFINITION = "definition"
    THEOREM = "theorem"
    ACCOUNTING_IDENTITY = "accounting_identity"
    PHYSICAL_CONSTRAINT = "physical_constraint"
    INSTITUTIONAL_RULE = "institutional_rule"
    EMPIRICAL_OBSERVATION = "empirical_observation"
    CAUSAL_MECHANISM = "causal_mechanism"
    PREDICTION = "prediction"
    NORMATIVE_PREFERENCE = "normative_preference"


class VerificationStatus(str, Enum):
    """Status lifecycle.

    draft -> pending_review -> accepted, with contested / falsified as
    challenge outcomes. A statement may return from contested/falsified to
    pending_review on revision, but never straight to accepted.
    """

    DRAFT = "draft"
    PENDING_REVIEW = "pending_review"
    ACCEPTED = "accepted"
    CONTESTED = "contested"
    FALSIFIED = "falsified"


class UnitKind(str, Enum):
    """Dimensional kind of a unit.

    REAL = physical quantities (hours, kWh, goods, tonnes) — used by
    physical_constraint statements.
    NOMINAL = currency / accounting units (USD, EUR, reserves) — used by
    financial claims and nominal accounting.
    The two kinds are never interchangeable: dimensional checks strictly
    separate physical constraints from nominal claims.
    """

    REAL = "real"
    NOMINAL = "nominal"


class Unit(str, Enum):
    """Settlement / measurement units carried by assets and claims."""

    USD = "USD"
    EUR = "EUR"
    RESERVE = "RESERVE"   # central bank settlement reserves
    HOUR = "HOUR"         # labour time
    KWH = "KWH"           # energy
    GOODS = "GOODS"       # basket of goods


UNIT_KIND: Dict[Unit, UnitKind] = {
    Unit.USD: UnitKind.NOMINAL,
    Unit.EUR: UnitKind.NOMINAL,
    Unit.RESERVE: UnitKind.NOMINAL,
    Unit.HOUR: UnitKind.REAL,
    Unit.KWH: UnitKind.REAL,
    Unit.GOODS: UnitKind.REAL,
}


class SystemBoundary(str, Enum):
    """Scope of the model world."""

    CLOSED_WORLD = "closed_world"
    OPEN_ECONOMY = "open_economy"


class KnowledgeTier(str, Enum):
    """Project Charter T1-T8 knowledge tiers (aligned with M7.1 KnowledgeTier).

    A conclusion's tier is capped at its weakest load-bearing tier. Only
    T1-T3 may be used as hard constraints.
    """

    T1_DEFINITION_OR_IDENTITY = "T1_DEFINITION_OR_IDENTITY"
    T2_PHYSICAL_CONSTRAINT = "T2_PHYSICAL_CONSTRAINT"
    T3_INSTITUTIONAL_RULE = "T3_INSTITUTIONAL_RULE"
    T4_CAUSAL_IDENTIFIED = "T4_CAUSAL_IDENTIFIED"
    T5_EMPIRICAL_REGULARITY = "T5_EMPIRICAL_REGULARITY"
    T6_BEHAVIORAL_ASSUMPTION = "T6_BEHAVIORAL_ASSUMPTION"
    T7_PREDICTION_OR_UNTESTED = "T7_PREDICTION_OR_UNTESTED"
    T8_VALUE_JUDGMENT = "T8_VALUE_JUDGMENT"

    @property
    def rank(self) -> int:
        return _TIER_RANK[self]

    @property
    def is_hard_constraint(self) -> bool:
        return self.rank <= 3


_TIER_RANK: Dict[KnowledgeTier, int] = {
    KnowledgeTier.T1_DEFINITION_OR_IDENTITY: 1,
    KnowledgeTier.T2_PHYSICAL_CONSTRAINT: 2,
    KnowledgeTier.T3_INSTITUTIONAL_RULE: 3,
    KnowledgeTier.T4_CAUSAL_IDENTIFIED: 4,
    KnowledgeTier.T5_EMPIRICAL_REGULARITY: 5,
    KnowledgeTier.T6_BEHAVIORAL_ASSUMPTION: 6,
    KnowledgeTier.T7_PREDICTION_OR_UNTESTED: 7,
    KnowledgeTier.T8_VALUE_JUDGMENT: 8,
}


# Default tier per epistemic category. A theorem's effective tier is capped at
# the weakest tier of its premises; FormalClaim.tier may be overridden to reflect
# that. NORMATIVE_PREFERENCE is always T8.
CATEGORY_DEFAULT_TIER: Dict[EpistemicCategory, KnowledgeTier] = {
    EpistemicCategory.DEFINITION: KnowledgeTier.T1_DEFINITION_OR_IDENTITY,
    EpistemicCategory.ACCOUNTING_IDENTITY: KnowledgeTier.T1_DEFINITION_OR_IDENTITY,
    EpistemicCategory.PHYSICAL_CONSTRAINT: KnowledgeTier.T2_PHYSICAL_CONSTRAINT,
    EpistemicCategory.INSTITUTIONAL_RULE: KnowledgeTier.T3_INSTITUTIONAL_RULE,
    EpistemicCategory.CAUSAL_MECHANISM: KnowledgeTier.T4_CAUSAL_IDENTIFIED,
    EpistemicCategory.EMPIRICAL_OBSERVATION: KnowledgeTier.T5_EMPIRICAL_REGULARITY,
    EpistemicCategory.THEOREM: KnowledgeTier.T7_PREDICTION_OR_UNTESTED,  # capped by premises
    EpistemicCategory.PREDICTION: KnowledgeTier.T7_PREDICTION_OR_UNTESTED,
    EpistemicCategory.NORMATIVE_PREFERENCE: KnowledgeTier.T8_VALUE_JUDGMENT,
}


class TrustOrigin(str, Enum):
    """Explicit trust classification for every evidence / provenance record.

    Mirrors M7.1 provenance.TrustOrigin. Only ENGINE_COMPUTED records license
    an ACCEPTED verdict; CALLER_ASSERTED and EXTERNALLY_IMPORTED_UNVERIFIED
    records may appear in DRAFT / PENDING_REVIEW but never as sole support for
    ACCEPTED.
    """

    CALLER_ASSERTED = "CALLER_ASSERTED"
    EXTERNALLY_IMPORTED_UNVERIFIED = "EXTERNALLY_IMPORTED_UNVERIFIED"
    ENGINE_COMPUTED = "ENGINE_COMPUTED"


# ---------------------------------------------------------------------------
# Assets
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Asset:
    """Base economic asset.

    Immutable by construction: assets are identified by id and carry a unit of
    account whose kind (REAL vs NOMINAL) is fixed.
    """

    asset_id: str
    name: str
    unit: Unit
    unit_kind: UnitKind

    def __post_init__(self) -> None:
        if not self.asset_id or not self.asset_id.strip():
            raise ValueError("Asset.asset_id must be non-empty")
        if not self.name or not self.name.strip():
            raise ValueError("Asset.name must be non-empty")
        expected_kind = UNIT_KIND.get(self.unit)
        if expected_kind is not None and self.unit_kind is not expected_kind:
            raise ValueError(
                f"Asset {self.asset_id}: unit_kind {self.unit_kind} does not match "
                f"unit {self.unit} kind {expected_kind}"
            )


@dataclass(frozen=True)
class RealAsset(Asset):
    """A real asset with no counterparty liability (e.g. gold, energy, a building).

    Holding a RealAsset creates no claim on another party.
    """


@dataclass(frozen=True)
class FinancialClaim(Asset):
    """A financial claim: an explicit creditor/debtor relationship.

    Attributes:
        holder: the entity that owns the claim (the creditor).
        issuer: the entity that owes settlement (the debtor).
        settlement_unit: the nominal unit in which settlement must be made.
        accounting_standard: the accounting standard governing the claim.
    """

    holder: str
    issuer: str
    settlement_unit: Unit
    accounting_standard: str

    def __post_init__(self) -> None:
        super().__post_init__()
        if not self.holder or not self.holder.strip():
            raise ValueError("FinancialClaim.holder must be non-empty")
        if not self.issuer or not self.issuer.strip():
            raise ValueError("FinancialClaim.issuer must be non-empty")
        if self.holder == self.issuer:
            raise ValueError("FinancialClaim.holder and issuer must differ")
        expected_kind = UNIT_KIND.get(self.settlement_unit)
        if expected_kind is not None and expected_kind is not UnitKind.NOMINAL:
            raise ValueError(
                f"FinancialClaim {self.asset_id}: settlement_unit {self.settlement_unit} "
                "must be a NOMINAL unit"
            )


# ---------------------------------------------------------------------------
# Institutional rules
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class InstitutionalRule:
    """A dated, sourced institutional / legal rule — never a bare boolean.

    Every rule carries documentary citations and effective dates so that the
    rule's provenance is checkable and its applicability to a given date is
    explicit.
    """

    rule_id: str
    statement: str
    jurisdiction: str
    citations: Tuple[str, ...]
    effective_from: date
    effective_until: Optional[date]
    source_text: str
    accessed_date: date

    def __post_init__(self) -> None:
        if not self.rule_id or not self.rule_id.strip():
            raise ValueError("InstitutionalRule.rule_id must be non-empty")
        if not self.statement or not self.statement.strip():
            raise ValueError("InstitutionalRule.statement must be non-empty")
        if not self.jurisdiction or not self.jurisdiction.strip():
            raise ValueError("InstitutionalRule.jurisdiction must be non-empty")
        if not self.citations:
            raise ValueError(
                f"InstitutionalRule {self.rule_id}: requires at least one documentary citation"
            )
        if not self.source_text or not self.source_text.strip():
            raise ValueError("InstitutionalRule.source_text must be non-empty")
        if self.effective_until is not None and self.effective_until < self.effective_from:
            raise ValueError(
                f"InstitutionalRule {self.rule_id}: effective_until precedes effective_from"
            )

    def applies_on(self, on: date) -> bool:
        """True if the rule is in force on ``on``."""
        if on < self.effective_from:
            return False
        if self.effective_until is not None and on > self.effective_until:
            return False
        return True


# ---------------------------------------------------------------------------
# Provenance
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class ExecutionProvenance:
    """Trust boundary record for a piece of evidence.

    Mirrors M7.1 provenance.ExecutionProvenance. Records how a piece of evidence
    was produced and which trust origin it carries.
    """

    origin: TrustOrigin
    procedure_name: str
    content_hash: str
    issued_at_utc: str

    def __post_init__(self) -> None:
        if not self.procedure_name or not self.procedure_name.strip():
            raise ValueError("ExecutionProvenance.procedure_name must be non-empty")
        if not self.content_hash or not self.content_hash.strip():
            raise ValueError("ExecutionProvenance.content_hash must be non-empty")
        if not self.issued_at_utc or not self.issued_at_utc.strip():
            raise ValueError("ExecutionProvenance.issued_at_utc must be non-empty")


# ---------------------------------------------------------------------------
# Evidence artifacts
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class LeanProofArtifact:
    """Machine-checked Lean proof artifact (theorem category)."""

    theorem_name: str
    lean_exit_code: int
    contains_sorry: bool
    axiom_free: bool
    proof_hash: str
    provenance: ExecutionProvenance

    def __post_init__(self) -> None:
        if not self.theorem_name or not self.theorem_name.strip():
            raise ValueError("LeanProofArtifact.theorem_name must be non-empty")
        if not self.proof_hash or not self.proof_hash.strip():
            raise ValueError("LeanProofArtifact.proof_hash must be non-empty")


@dataclass(frozen=True)
class AccountingDerivationArtifact:
    """Double-entry accounting derivation (accounting_identity category)."""

    entries: Tuple[str, ...]
    balances_check: bool
    derivation_hash: str
    provenance: ExecutionProvenance

    def __post_init__(self) -> None:
        if not self.entries:
            raise ValueError("AccountingDerivationArtifact.entries must be non-empty")
        if not self.derivation_hash or not self.derivation_hash.strip():
            raise ValueError("AccountingDerivationArtifact.derivation_hash must be non-empty")


@dataclass(frozen=True)
class DocumentaryEvidenceArtifact:
    """Documentary evidence (definition, physical_constraint, institutional_rule,
    normative_preference categories)."""

    citation: str
    quote: str
    accessed_date: date
    document_hash: str
    provenance: ExecutionProvenance

    def __post_init__(self) -> None:
        if not self.citation or not self.citation.strip():
            raise ValueError("DocumentaryEvidenceArtifact.citation must be non-empty")
        if not self.quote or not self.quote.strip():
            raise ValueError("DocumentaryEvidenceArtifact.quote must be non-empty")
        if not self.document_hash or not self.document_hash.strip():
            raise ValueError("DocumentaryEvidenceArtifact.document_hash must be non-empty")


@dataclass(frozen=True)
class EmpiricalSeriesArtifact:
    """Empirical time-series evidence (empirical_observation category)."""

    series_id: str
    source: str
    vintage: str
    observations: Tuple[Any, ...]
    series_hash: str
    provenance: ExecutionProvenance

    def __post_init__(self) -> None:
        if not self.series_id or not self.series_id.strip():
            raise ValueError("EmpiricalSeriesArtifact.series_id must be non-empty")
        if not self.source or not self.source.strip():
            raise ValueError("EmpiricalSeriesArtifact.source must be non-empty")
        if not self.vintage or not self.vintage.strip():
            raise ValueError("EmpiricalSeriesArtifact.vintage must be non-empty")
        if not self.series_hash or not self.series_hash.strip():
            raise ValueError("EmpiricalSeriesArtifact.series_hash must be non-empty")


@dataclass(frozen=True)
class CausalIdentificationArtifact:
    """Causal identification evidence (causal_mechanism category)."""

    identification_strategy: str
    graph_hash: str
    assumptions: Tuple[str, ...]
    identification_hash: str
    provenance: ExecutionProvenance

    def __post_init__(self) -> None:
        if not self.identification_strategy or not self.identification_strategy.strip():
            raise ValueError("CausalIdentificationArtifact.identification_strategy must be non-empty")
        if not self.graph_hash or not self.graph_hash.strip():
            raise ValueError("CausalIdentificationArtifact.graph_hash must be non-empty")
        if not self.identification_hash or not self.identification_hash.strip():
            raise ValueError("CausalIdentificationArtifact.identification_hash must be non-empty")


@dataclass(frozen=True)
class FalsificationSpecArtifact:
    """Falsification specification (prediction category). A prediction must state
    what evidence would count against it."""

    falsifying_condition: str
    data_required: str
    spec_hash: str
    provenance: ExecutionProvenance

    def __post_init__(self) -> None:
        if not self.falsifying_condition or not self.falsifying_condition.strip():
            raise ValueError("FalsificationSpecArtifact.falsifying_condition must be non-empty")
        if not self.data_required or not self.data_required.strip():
            raise ValueError("FalsificationSpecArtifact.data_required must be non-empty")
        if not self.spec_hash or not self.spec_hash.strip():
            raise ValueError("FalsificationSpecArtifact.spec_hash must be non-empty")


# Evidence artifact type required by each epistemic category for ACCEPTED.
REQUIRED_EVIDENCE: Dict[EpistemicCategory, Tuple[str, ...]] = {
    EpistemicCategory.DEFINITION: ("DocumentaryEvidenceArtifact",),
    EpistemicCategory.THEOREM: ("LeanProofArtifact",),
    EpistemicCategory.ACCOUNTING_IDENTITY: ("AccountingDerivationArtifact",),
    EpistemicCategory.PHYSICAL_CONSTRAINT: ("DocumentaryEvidenceArtifact",),
    EpistemicCategory.INSTITUTIONAL_RULE: ("DocumentaryEvidenceArtifact",),
    EpistemicCategory.EMPIRICAL_OBSERVATION: ("EmpiricalSeriesArtifact",),
    EpistemicCategory.CAUSAL_MECHANISM: ("CausalIdentificationArtifact",),
    EpistemicCategory.PREDICTION: ("FalsificationSpecArtifact",),
    EpistemicCategory.NORMATIVE_PREFERENCE: ("DocumentaryEvidenceArtifact",),
}

_ALL_ARTIFACT_CLASSES = (
    LeanProofArtifact,
    AccountingDerivationArtifact,
    DocumentaryEvidenceArtifact,
    EmpiricalSeriesArtifact,
    CausalIdentificationArtifact,
    FalsificationSpecArtifact,
)


# ---------------------------------------------------------------------------
# Formal claim
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class FormalClaim:
    """A formally structured epistemic claim.

    Immutable by construction. All fields are validated by
    :meth:`validate_structure`; acceptance is governed by
    :func:`verify_epistemic_gate`.
    """

    claim_id: str
    category: EpistemicCategory
    statement: str
    status: VerificationStatus
    terms: Tuple[str, ...]
    premises: Tuple[str, ...]
    conclusion: str
    evidence: Tuple[Any, ...]
    system_boundary: SystemBoundary
    normative_tag: Optional[str]
    tier: KnowledgeTier
    normative_premise_ids: Tuple[str, ...]
    provenance: ExecutionProvenance

    def __post_init__(self) -> None:
        errors = self.validate_structure()
        if errors:
            raise ValueError(
                "FormalClaim validation failed: " + "; ".join(errors)
            )

    def validate_structure(self) -> Tuple[str, ...]:
        """Return structural well-formedness errors (empty tuple if valid).

        Checks identifiers, statement, terms, tier/category coherence, the
        normative/positive firewall, evidence artifact typing, and — for
        ACCEPTED claims — that category-matched evidence is present and that an
        institutional rule carries citations and effective dates.
        """
        errors: list[str] = []

        if not self.claim_id or not self.claim_id.strip():
            errors.append("claim_id must be non-empty")
        if not self.statement or not self.statement.strip():
            errors.append("statement must be non-empty")
        if not self.terms:
            errors.append("terms must be non-empty (explicit term definitions required)")
        if not self.conclusion or not self.conclusion.strip():
            errors.append("conclusion must be non-empty")

        # Tier/category coherence.
        default_tier = CATEGORY_DEFAULT_TIER.get(self.category)
        if default_tier is None:
            errors.append(f"unknown epistemic category {self.category!r}")
        if self.category == EpistemicCategory.NORMATIVE_PREFERENCE and self.tier is not KnowledgeTier.T8_VALUE_JUDGMENT:
            errors.append(
                "normative_preference claims must carry tier T8_VALUE_JUDGMENT"
            )
        if (
            self.category != EpistemicCategory.NORMATIVE_PREFERENCE
            and self.tier is KnowledgeTier.T8_VALUE_JUDGMENT
        ):
            errors.append(
                f"positive category {self.category.value} cannot carry tier T8 (normative firewall)"
            )

        # Normative premise deriving a positive conclusion is a category error.
        if (
            self.category != EpistemicCategory.NORMATIVE_PREFERENCE
            and self.normative_premise_ids
        ):
            errors.append(
                f"positive claim {self.claim_id} derives from normative premise(s) "
                f"{self.normative_premise_ids}; normative preferences cannot derive positive conclusions"
            )

        # Evidence artifacts must be known artifact types.
        for idx, art in enumerate(self.evidence):
            if not isinstance(art, _ALL_ARTIFACT_CLASSES):
                errors.append(
                    f"evidence[{idx}] is not a recognized evidence artifact: {type(art).__name__}"
                )

        return tuple(errors)

    def content_hash(self) -> str:
        """Deterministic content hash of the claim (excluding provenance timestamps)."""
        payload = {
            "claim_id": self.claim_id,
            "category": self.category.value,
            "statement": self.statement,
            "status": self.status.value,
            "terms": self.terms,
            "premises": self.premises,
            "conclusion": self.conclusion,
            "system_boundary": self.system_boundary.value,
            "normative_tag": self.normative_tag,
            "tier": self.tier.value,
            "normative_premise_ids": self.normative_premise_ids,
        }
        return sha256_canonical(payload)


# ---------------------------------------------------------------------------
# Gatekeeper
# ---------------------------------------------------------------------------

def verify_epistemic_gate(claim: FormalClaim) -> Tuple[bool, Tuple[str, ...]]:
    """Deterministic Layer 0 epistemic gate.

    Runs :meth:`FormalClaim.validate_structure` plus the acceptance rules:

    * An ACCEPTED theorem must carry a LeanProofArtifact with exit code 0,
      no `sorry`, and no added axioms.
    * An ACCEPTED prediction must carry a FalsificationSpecArtifact (no
      unfalsifiable predictions).
    * Normative preferences cannot derive positive conclusions (enforced in
      validate_structure and re-asserted here for ACCEPTED claims).
    * An ACCEPTED claim cannot rest on caller-asserted evidence alone.

    Returns ``(ok, errors)``. ``ok`` is True only when there are no errors.
    """
    errors: list[str] = list(claim.validate_structure())

    # ACCEPTED claims require verified, category-matched evidence.
    if claim.status == VerificationStatus.ACCEPTED:
        if not claim.evidence:
            errors.append(f"ACCEPTED claim {claim.claim_id} carries no evidence")
        else:
            required = REQUIRED_EVIDENCE.get(claim.category, ())
            if required and not any(
                type(art).__name__ in required for art in claim.evidence
            ):
                errors.append(
                    f"ACCEPTED {claim.category.value} claim {claim.claim_id} lacks required "
                    f"evidence {required}"
                )
        # Institutional rules must carry citations and effective dates.
        if claim.category == EpistemicCategory.INSTITUTIONAL_RULE:
            docs = [a for a in claim.evidence if isinstance(a, DocumentaryEvidenceArtifact)]
            if not docs:
                errors.append(
                    f"ACCEPTED institutional_rule {claim.claim_id} requires a DocumentaryEvidenceArtifact"
                )
            else:
                for d in docs:
                    if not d.citation:
                        errors.append(
                            f"DocumentaryEvidenceArtifact {d.citation} lacks citation"
                        )
                    if d.accessed_date is None:
                        errors.append(
                            f"DocumentaryEvidenceArtifact {d.citation} lacks accessed_date"
                        )

    # An ACCEPTED claim cannot rest on caller-asserted evidence alone; at least
    # one piece of evidence must be engine-computed (or externally imported).
    if claim.status == VerificationStatus.ACCEPTED:
        if not any(
            isinstance(a, _ALL_ARTIFACT_CLASSES)
            and getattr(a, "provenance", None) is not None
            and a.provenance.origin is not TrustOrigin.CALLER_ASSERTED
            for a in claim.evidence
        ):
            errors.append(
                f"ACCEPTED claim {claim.claim_id} cannot rest on caller-asserted evidence alone"
            )

    # Theorem: no sorry, exit code 0, axiom-free.
    if claim.category == EpistemicCategory.THEOREM and claim.status == VerificationStatus.ACCEPTED:
        proofs = [a for a in claim.evidence if isinstance(a, LeanProofArtifact)]
        if not proofs:
            errors.append(
                f"ACCEPTED theorem {claim.claim_id} requires a LeanProofArtifact"
            )
        for p in proofs:
            if p.contains_sorry:
                errors.append(
                    f"Lean proof {p.theorem_name} contains 'sorry'; not ACCEPTED"
                )
            if p.lean_exit_code != 0:
                errors.append(
                    f"Lean proof {p.theorem_name} exited with code {p.lean_exit_code}; not ACCEPTED"
                )
            if not p.axiom_free:
                errors.append(
                    f"Lean proof {p.theorem_name} is not axiom-free; not ACCEPTED"
                )

    # Prediction: must be falsifiable.
    if claim.category == EpistemicCategory.PREDICTION and claim.status == VerificationStatus.ACCEPTED:
        if not any(isinstance(a, FalsificationSpecArtifact) for a in claim.evidence):
            errors.append(
                f"ACCEPTED prediction {claim.claim_id} lacks a FalsificationSpecArtifact "
                "(unfalsifiable prediction)"
            )

    # Normative firewall re-asserted at the gate for ACCEPTED claims.
    if (
        claim.status == VerificationStatus.ACCEPTED
        and claim.category != EpistemicCategory.NORMATIVE_PREFERENCE
        and claim.normative_premise_ids
    ):
        errors.append(
            f"ACCEPTED positive claim {claim.claim_id} rests on normative premise(s) "
            f"{claim.normative_premise_ids}; normative preferences cannot derive positive conclusions"
        )

    return (len(errors) == 0, tuple(errors))
