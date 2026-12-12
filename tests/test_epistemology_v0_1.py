"""
Layer 0 Protocol v0.1 verification suite.

Covers:
  * Valid ACCEPTED statements with complete category-matched evidence pass.
  * ACCEPTED theorems with contains_sorry=True or non-zero Lean exit code fail.
  * Normative premises deriving positive conclusions fail.
  * Predictions lacking falsification criteria fail.
  * Category errors (missing terms, real-vs-nominal unit mismatch,
    holder==issuer) are rejected.
  * Institutional rules require citations and effective dates.
  * The banks_lend_deposits reference claim passes structural validation.
  * Status lifecycle transitions and dataclass immutability.
"""

from __future__ import annotations

from datetime import date

import pytest

from claims.banks_lend_deposits import build_banks_lend_deposits_claim
from schema.epistemology_v0_1 import (
    AccountingDerivationArtifact,
    CausalIdentificationArtifact,
    DocumentaryEvidenceArtifact,
    EmpiricalSeriesArtifact,
    EpistemicCategory,
    ExecutionProvenance,
    FalsificationSpecArtifact,
    FinancialClaim,
    FormalClaim,
    InstitutionalRule,
    KnowledgeTier,
    LeanProofArtifact,
    RealAsset,
    SystemBoundary,
    TrustOrigin,
    Unit,
    UnitKind,
    VerificationStatus,
    verify_epistemic_gate,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _prov(origin: TrustOrigin = TrustOrigin.ENGINE_COMPUTED) -> ExecutionProvenance:
    return ExecutionProvenance(
        origin=origin,
        procedure_name="test.procedure",
        content_hash="sha256:test-hash",
        issued_at_utc="2026-12-12T00:00:00Z",
    )


def _lean_proof(*, contains_sorry: bool = False, exit_code: int = 0,
                axiom_free: bool = True,
                origin: TrustOrigin = TrustOrigin.ENGINE_COMPUTED) -> LeanProofArtifact:
    return LeanProofArtifact(
        theorem_name="test.theorem",
        lean_exit_code=exit_code,
        contains_sorry=contains_sorry,
        axiom_free=axiom_free,
        proof_hash="sha256:proof",
        provenance=_prov(origin),
    )


def _accounting_derivation(*, balances_check: bool = True) -> AccountingDerivationArtifact:
    return AccountingDerivationArtifact(
        entries=("Dr Cash 100", "Cr Deposit 100"),
        balances_check=balances_check,
        derivation_hash="sha256:derivation",
        provenance=_prov(),
    )


def _documentary(*, citations=("src",), accessed=date(2026, 12, 12),
                 origin: TrustOrigin = TrustOrigin.ENGINE_COMPUTED
                 ) -> DocumentaryEvidenceArtifact:
    return DocumentaryEvidenceArtifact(
        citation="src",
        quote="a quote",
        accessed_date=accessed,
        document_hash="sha256:doc",
        provenance=_prov(origin),
    )


def _empirical() -> EmpiricalSeriesArtifact:
    return EmpiricalSeriesArtifact(
        series_id="s1",
        source="FRED",
        vintage="2026",
        observations=(1.0, 2.0, 3.0),
        series_hash="sha256:series",
        provenance=_prov(),
    )


def _causal() -> CausalIdentificationArtifact:
    return CausalIdentificationArtifact(
        identification_strategy="IV",
        graph_hash="sha256:graph",
        assumptions=("exclusion",),
        identification_hash="sha256:id",
        provenance=_prov(),
    )


def _falsification() -> FalsificationSpecArtifact:
    return FalsificationSpecArtifact(
        falsifying_condition="inflation rises above target",
        data_required="CPI series",
        spec_hash="sha256:falsify",
        provenance=_prov(),
    )


def _make_claim(*, category=EpistemicCategory.DEFINITION,
                statement="a statement",
                status=VerificationStatus.PENDING_REVIEW,
                tier=None, evidence=(), terms=("t1",),
                normative_tag=None, normative_premise_ids=(),
                conclusion="a conclusion") -> FormalClaim:
    if tier is None:
        tier = KnowledgeTier.T1_DEFINITION_OR_IDENTITY
    return FormalClaim(
        claim_id="test.claim",
        category=category,
        statement=statement,
        status=status,
        terms=terms,
        premises=("p1",),
        conclusion=conclusion,
        evidence=evidence,
        system_boundary=SystemBoundary.OPEN_ECONOMY,
        normative_tag=normative_tag,
        tier=tier,
        normative_premise_ids=normative_premise_ids,
        provenance=_prov(),
    )


# ---------------------------------------------------------------------------
# Valid ACCEPTED statements with complete category-matched evidence pass.
# ---------------------------------------------------------------------------

def test_accepted_definition_passes():
    claim = _make_claim(
        category=EpistemicCategory.DEFINITION,
        status=VerificationStatus.ACCEPTED,
        evidence=(_documentary(),),
    )
    ok, errors = verify_epistemic_gate(claim)
    assert ok, errors


def test_accepted_theorem_passes():
    claim = _make_claim(
        category=EpistemicCategory.THEOREM,
        status=VerificationStatus.ACCEPTED,
        tier=KnowledgeTier.T4_CAUSAL_IDENTIFIED,
        evidence=(_lean_proof(),),
    )
    ok, errors = verify_epistemic_gate(claim)
    assert ok, errors


def test_accepted_accounting_identity_passes():
    claim = _make_claim(
        category=EpistemicCategory.ACCOUNTING_IDENTITY,
        status=VerificationStatus.ACCEPTED,
        tier=KnowledgeTier.T1_DEFINITION_OR_IDENTITY,
        evidence=(_accounting_derivation(),),
    )
    ok, errors = verify_epistemic_gate(claim)
    assert ok, errors


def test_accepted_physical_constraint_passes():
    claim = _make_claim(
        category=EpistemicCategory.PHYSICAL_CONSTRAINT,
        status=VerificationStatus.ACCEPTED,
        tier=KnowledgeTier.T2_PHYSICAL_CONSTRAINT,
        evidence=(_documentary(),),
    )
    ok, errors = verify_epistemic_gate(claim)
    assert ok, errors


def test_accepted_institutional_rule_passes():
    claim = _make_claim(
        category=EpistemicCategory.INSTITUTIONAL_RULE,
        status=VerificationStatus.ACCEPTED,
        tier=KnowledgeTier.T3_INSTITUTIONAL_RULE,
        evidence=(_documentary(),),
    )
    ok, errors = verify_epistemic_gate(claim)
    assert ok, errors


def test_accepted_empirical_observation_passes():
    claim = _make_claim(
        category=EpistemicCategory.EMPIRICAL_OBSERVATION,
        status=VerificationStatus.ACCEPTED,
        tier=KnowledgeTier.T5_EMPIRICAL_REGULARITY,
        evidence=(_empirical(),),
    )
    ok, errors = verify_epistemic_gate(claim)
    assert ok, errors


def test_accepted_causal_mechanism_passes():
    claim = _make_claim(
        category=EpistemicCategory.CAUSAL_MECHANISM,
        status=VerificationStatus.ACCEPTED,
        tier=KnowledgeTier.T4_CAUSAL_IDENTIFIED,
        evidence=(_causal(),),
    )
    ok, errors = verify_epistemic_gate(claim)
    assert ok, errors


def test_accepted_prediction_passes():
    claim = _make_claim(
        category=EpistemicCategory.PREDICTION,
        status=VerificationStatus.ACCEPTED,
        tier=KnowledgeTier.T7_PREDICTION_OR_UNTESTED,
        evidence=(_falsification(),),
    )
    ok, errors = verify_epistemic_gate(claim)
    assert ok, errors


def test_accepted_normative_preference_passes_t8():
    claim = _make_claim(
        category=EpistemicCategory.NORMATIVE_PREFERENCE,
        status=VerificationStatus.ACCEPTED,
        tier=KnowledgeTier.T8_VALUE_JUDGMENT,
        evidence=(_documentary(),),
    )
    ok, errors = verify_epistemic_gate(claim)
    assert ok, errors


def test_draft_claim_without_evidence_passes_structure():
    claim = _make_claim(
        category=EpistemicCategory.DEFINITION,
        status=VerificationStatus.DRAFT,
        evidence=(),
    )
    ok, errors = verify_epistemic_gate(claim)
    assert ok, errors


# ---------------------------------------------------------------------------
# ACCEPTED theorems with contains_sorry=True or non-zero exit code fail.
# ---------------------------------------------------------------------------

def test_accepted_theorem_with_sorry_fails():
    claim = _make_claim(
        category=EpistemicCategory.THEOREM,
        status=VerificationStatus.ACCEPTED,
        tier=KnowledgeTier.T4_CAUSAL_IDENTIFIED,
        evidence=(_lean_proof(contains_sorry=True),),
    )
    ok, errors = verify_epistemic_gate(claim)
    assert not ok
    assert any("sorry" in e for e in errors)


def test_accepted_theorem_non_zero_exit_fails():
    claim = _make_claim(
        category=EpistemicCategory.THEOREM,
        status=VerificationStatus.ACCEPTED,
        tier=KnowledgeTier.T4_CAUSAL_IDENTIFIED,
        evidence=(_lean_proof(exit_code=1),),
    )
    ok, errors = verify_epistemic_gate(claim)
    assert not ok
    assert any("exited with code" in e for e in errors)


def test_accepted_theorem_not_axiom_free_fails():
    claim = _make_claim(
        category=EpistemicCategory.THEOREM,
        status=VerificationStatus.ACCEPTED,
        tier=KnowledgeTier.T4_CAUSAL_IDENTIFIED,
        evidence=(_lean_proof(axiom_free=False),),
    )
    ok, errors = verify_epistemic_gate(claim)
    assert not ok
    assert any("axiom-free" in e for e in errors)


def test_accepted_theorem_without_proof_fails():
    claim = _make_claim(
        category=EpistemicCategory.THEOREM,
        status=VerificationStatus.ACCEPTED,
        tier=KnowledgeTier.T4_CAUSAL_IDENTIFIED,
        evidence=(),
    )
    ok, errors = verify_epistemic_gate(claim)
    assert not ok
    assert any("LeanProofArtifact" in e for e in errors)


# ---------------------------------------------------------------------------
# Normative premises deriving positive conclusions fail.
# ---------------------------------------------------------------------------

def test_positive_claim_with_normative_premise_fails():
    # The normative/positive firewall is enforced at construction.
    with pytest.raises(ValueError, match="normative"):
        _make_claim(
            category=EpistemicCategory.EMPIRICAL_OBSERVATION,
            tier=KnowledgeTier.T5_EMPIRICAL_REGULARITY,
            normative_premise_ids=("norm.pref.1",),
            evidence=(_empirical(),),
        )


def test_normative_preference_carry_t7_fails_structure():
    # A positive category claim may not carry T8 (normative firewall).
    with pytest.raises(ValueError):
        _make_claim(
            category=EpistemicCategory.THEOREM,
            tier=KnowledgeTier.T8_VALUE_JUDGMENT,
        )


def test_normative_preference_not_t8_fails_structure():
    with pytest.raises(ValueError):
        _make_claim(
            category=EpistemicCategory.NORMATIVE_PREFERENCE,
            tier=KnowledgeTier.T5_EMPIRICAL_REGULARITY,
        )


def test_accepted_positive_claim_with_normative_premise_fails_gate():
    # The gate re-asserts the normative firewall (claim built past the
    # constructor to isolate gate behaviour).
    claim = object.__new__(FormalClaim)
    claim.__dict__.update(
        claim_id="test.claim",
        category=EpistemicCategory.CAUSAL_MECHANISM,
        statement="s",
        status=VerificationStatus.ACCEPTED,
        terms=("t1",),
        premises=("p1",),
        conclusion="c",
        evidence=(_causal(),),
        system_boundary=SystemBoundary.OPEN_ECONOMY,
        normative_tag=None,
        tier=KnowledgeTier.T4_CAUSAL_IDENTIFIED,
        normative_premise_ids=("np",),
        provenance=_prov(),
    )
    ok, errors = verify_epistemic_gate(claim)
    assert not ok
    assert any("normative" in e.lower() for e in errors)


# ---------------------------------------------------------------------------
# Predictions lacking falsification criteria fail.
# ---------------------------------------------------------------------------

def test_accepted_prediction_without_falsification_fails():
    claim = _make_claim(
        category=EpistemicCategory.PREDICTION,
        status=VerificationStatus.ACCEPTED,
        tier=KnowledgeTier.T7_PREDICTION_OR_UNTESTED,
        evidence=(_documentary(),),  # wrong artifact type; no falsification spec
    )
    ok, errors = verify_epistemic_gate(claim)
    assert not ok
    assert any("FalsificationSpecArtifact" in e or "unfalsifiable" in e
               for e in errors)


def test_prediction_with_wrong_evidence_fails():
    claim = _make_claim(
        category=EpistemicCategory.PREDICTION,
        status=VerificationStatus.ACCEPTED,
        tier=KnowledgeTier.T7_PREDICTION_OR_UNTESTED,
        evidence=(),
    )
    ok, errors = verify_epistemic_gate(claim)
    assert not ok


# ---------------------------------------------------------------------------
# Category errors: missing terms, unit-kind mismatch, holder == issuer.
# ---------------------------------------------------------------------------

def test_missing_terms_fails_structure():
    with pytest.raises(ValueError):
        FormalClaim(
            claim_id="c",
            category=EpistemicCategory.DEFINITION,
            statement="s",
            status=VerificationStatus.DRAFT,
            terms=(),
            premises=(),
            conclusion="c",
            evidence=(),
            system_boundary=SystemBoundary.OPEN_ECONOMY,
            normative_tag=None,
            tier=KnowledgeTier.T1_DEFINITION_OR_IDENTITY,
            normative_premise_ids=(),
            provenance=_prov(),
        )


def test_empty_statement_fails_structure():
    with pytest.raises(ValueError):
        _make_claim(statement="")


def test_unit_kind_mismatch_raises():
    with pytest.raises(ValueError):
        RealAsset(
            asset_id="x",
            name="x",
            unit=Unit.USD,
            unit_kind=UnitKind.REAL,  # USD is NOMINAL
        )


def test_financial_claim_holder_equals_issuer_raises():
    with pytest.raises(ValueError):
        FinancialClaim(
            asset_id="x",
            name="x",
            unit=Unit.USD,
            unit_kind=UnitKind.NOMINAL,
            holder="same",
            issuer="same",
            settlement_unit=Unit.USD,
            accounting_standard="de",
        )


def test_financial_claim_settlement_unit_must_be_nominal_raises():
    with pytest.raises(ValueError):
        FinancialClaim(
            asset_id="x",
            name="x",
            unit=Unit.HOUR,
            unit_kind=UnitKind.REAL,
            holder="a",
            issuer="b",
            settlement_unit=Unit.HOUR,  # not NOMINAL
            accounting_standard="de",
        )


# ---------------------------------------------------------------------------
# Institutional rules require citations and effective dates.
# ---------------------------------------------------------------------------

def test_institutional_rule_without_citations_raises():
    with pytest.raises(ValueError):
        InstitutionalRule(
            rule_id="r",
            statement="s",
            jurisdiction="US",
            citations=(),
            effective_from=date(2020, 1, 1),
            effective_until=None,
            source_text="src",
            accessed_date=date(2026, 1, 1),
        )


def test_institutional_rule_dates_inverted_raises():
    with pytest.raises(ValueError):
        InstitutionalRule(
            rule_id="r",
            statement="s",
            jurisdiction="US",
            citations=("c",),
            effective_from=date(2026, 1, 1),
            effective_until=date(2020, 1, 1),
            source_text="src",
            accessed_date=date(2026, 1, 1),
        )


def test_accepted_institutional_rule_without_documentary_evidence_fails():
    claim = _make_claim(
        category=EpistemicCategory.INSTITUTIONAL_RULE,
        status=VerificationStatus.ACCEPTED,
        tier=KnowledgeTier.T3_INSTITUTIONAL_RULE,
        evidence=(_empirical(),),  # wrong artifact type
    )
    ok, errors = verify_epistemic_gate(claim)
    assert not ok
    assert any("DocumentaryEvidenceArtifact" in e for e in errors)


# ---------------------------------------------------------------------------
# banks_lend_deposits reference claim passes structural validation + gate.
# ---------------------------------------------------------------------------

def test_banks_lend_deposits_reference_claim_structure_valid():
    claim = build_banks_lend_deposits_claim()
    errs = claim.validate_structure()
    assert errs == (), errs


def test_banks_lend_deposits_reference_claim_gate_passes():
    claim = build_banks_lend_deposits_claim()
    ok, errors = verify_epistemic_gate(claim)
    assert ok, errors


def test_banks_lend_deposits_claim_fields():
    claim = build_banks_lend_deposits_claim()
    assert claim.category == EpistemicCategory.CAUSAL_MECHANISM
    assert claim.status == VerificationStatus.PENDING_REVIEW
    assert claim.tier == KnowledgeTier.T4_CAUSAL_IDENTIFIED
    assert claim.system_boundary == SystemBoundary.OPEN_ECONOMY
    assert claim.normative_tag is None
    assert claim.normative_premise_ids == ()
    assert len(claim.terms) == 3
    assert len(claim.evidence) == 3


# ---------------------------------------------------------------------------
# Status lifecycle transitions.
# ---------------------------------------------------------------------------

def test_status_lifecycle_values():
    statuses = {s.value for s in VerificationStatus}
    assert {"draft", "pending_review", "accepted", "contested", "falsified"} <= statuses


def test_draft_to_pending_review_transition_allowed():
    claim = _make_claim(status=VerificationStatus.DRAFT, evidence=())
    ok, _ = verify_epistemic_gate(claim)
    assert ok
    pending = FormalClaim(
        claim_id=claim.claim_id,
        category=claim.category,
        statement=claim.statement,
        status=VerificationStatus.PENDING_REVIEW,
        terms=claim.terms,
        premises=claim.premises,
        conclusion=claim.conclusion,
        evidence=claim.evidence,
        system_boundary=claim.system_boundary,
        normative_tag=claim.normative_tag,
        tier=claim.tier,
        normative_premise_ids=claim.normative_premise_ids,
        provenance=claim.provenance,
    )
    ok2, _ = verify_epistemic_gate(pending)
    assert ok2


# ---------------------------------------------------------------------------
# Dataclass immutability.
# ---------------------------------------------------------------------------

def test_formal_claim_is_frozen():
    claim = _make_claim()
    with pytest.raises(Exception):
        claim.statement = "mutated"


def test_asset_is_frozen():
    a = RealAsset(asset_id="a", name="a", unit=Unit.GOODS, unit_kind=UnitKind.REAL)
    with pytest.raises(Exception):
        a.unit = Unit.KWH


def test_rule_is_frozen():
    rule = InstitutionalRule(
        rule_id="r", statement="s", jurisdiction="US", citations=("c",),
        effective_from=date(2020, 1, 1), effective_until=None,
        source_text="src", accessed_date=date(2026, 1, 1),
    )
    with pytest.raises(Exception):
        rule.statement = "mutated"


# ---------------------------------------------------------------------------
# Content hash determinism.
# ---------------------------------------------------------------------------

def test_content_hash_deterministic():
    claim = _make_claim()
    h1 = claim.content_hash()
    h2 = claim.content_hash()
    assert h1 == h2
    assert len(h1) == 64  # SHA-256 hex


def test_caller_asserted_alone_cannot_support_accepted():
    claim = _make_claim(
        category=EpistemicCategory.DEFINITION,
        status=VerificationStatus.ACCEPTED,
        evidence=(_documentary(origin=TrustOrigin.CALLER_ASSERTED),),
    )
    ok, errors = verify_epistemic_gate(claim)
    assert not ok
    assert any("caller-asserted" in e for e in errors)
