"""Layer 0 — Protocol v0.1 epistemology schema package.

Immutable, strictly typed, dependency-free (standard library only) dataclasses
and enums for the Layer 0 epistemic gatekeeper.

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

from .epistemology_v0_1 import (
    AccountingDerivationArtifact,
    Asset,
    CausalIdentificationArtifact,
    DocumentaryEvidenceArtifact,
    EmpiricalSeriesArtifact,
    EpistemicCategory,
    ExecutionProvenance,
    FormalClaim,
    FinancialClaim,
    FalsificationSpecArtifact,
    InstitutionalRule,
    LeanProofArtifact,
    RealAsset,
    SystemBoundary,
    TrustOrigin,
    Unit,
    UnitKind,
    VerificationStatus,
    verify_epistemic_gate,
)

__all__ = [
    "AccountingDerivationArtifact",
    "Asset",
    "CausalIdentificationArtifact",
    "DocumentaryEvidenceArtifact",
    "EmpiricalSeriesArtifact",
    "EpistemicCategory",
    "ExecutionProvenance",
    "FormalClaim",
    "FinancialClaim",
    "FalsificationSpecArtifact",
    "InstitutionalRule",
    "LeanProofArtifact",
    "RealAsset",
    "SystemBoundary",
    "TrustOrigin",
    "Unit",
    "UnitKind",
    "VerificationStatus",
    "verify_epistemic_gate",
]
