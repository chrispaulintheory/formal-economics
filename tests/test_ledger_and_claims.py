"""
tests/test_ledger_and_claims.py

Comprehensive pytest suite for Layers 3 & 4:

  * schema/ledger_v0_1: balanced vs. unbalanced TFMs, closed vs. open economy,
    unit consistency (NOMINAL only; REAL rejected; mixed units rejected),
    deterministic content hash.
  * schema/lean_verifier: Lean file existence, sorry/admit/axiom scanning
    (with comment stripping), lake build on the targeted module, graceful
    degradation.
  * claims/romney_2011_greece.py and claims/ai_profit_paradox.py:
    validate_structure() and verify_epistemic_gate() pass; category-matched
    evidence present; content-hash determinism.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest

from schema.epistemology_v0_1 import (
    AccountingDerivationArtifact,
    CausalIdentificationArtifact,
    DocumentaryEvidenceArtifact,
    EpistemicCategory,
    ExecutionProvenance,
    FalsificationSpecArtifact,
    FinancialClaim,
    FormalClaim,
    KnowledgeTier,
    LeanProofArtifact,
    SystemBoundary,
    TrustOrigin,
    Unit,
    UnitKind,
    VerificationStatus,
    verify_epistemic_gate,
)
from schema.lean_verifier import verify_lean_file
from schema.ledger_v0_1 import (
    Account,
    Transaction,
    TransactionEntry,
    TransactionFlowMatrix,
    check_tfm,
    SystemBoundary as LedgerBoundary,
)
from claims.romney_2011_greece import build_romney_2011_greece_claim
from claims.ai_profit_paradox import build_ai_profit_paradox_claim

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


def _usd_account(account_id: str, name: str, sector: str) -> Account:
    return Account(account_id, name, sector, Unit.USD, UnitKind.NOMINAL)


def _balanced_tfm() -> TransactionFlowMatrix:
    """A closed-world TFM where every column and row sums to zero.

    Two reverse transfers keep each account's net at zero.
    """
    return TransactionFlowMatrix(
        accounts=(
            _usd_account("a", "Account A", "s1"),
            _usd_account("b", "Account B", "s2"),
        ),
        transactions=(
            Transaction("t1", "transfer A->b", (
                TransactionEntry("a", -50.0),
                TransactionEntry("b", +50.0),
            )),
            Transaction("t2", "transfer b->A", (
                TransactionEntry("a", +50.0),
                TransactionEntry("b", -50.0),
            )),
        ),
    )


def _unbalanced_column_tfm() -> TransactionFlowMatrix:
    return TransactionFlowMatrix(
        accounts=(
            _usd_account("a", "Account A", "s1"),
            _usd_account("b", "Account B", "s2"),
        ),
        transactions=(
            Transaction("t1", "unbalanced", (
                TransactionEntry("a", -50.0),
                TransactionEntry("b", +30.0),
            )),
        ),
    )


def _unbalanced_row_tfm() -> TransactionFlowMatrix:
    """Columns balance but rows do not (closed world must fail)."""
    return TransactionFlowMatrix(
        accounts=(
            _usd_account("a", "Account A", "s1"),
            _usd_account("b", "Account B", "s2"),
        ),
        transactions=(
            Transaction("t1", "transfer", (
                TransactionEntry("a", -50.0),
                TransactionEntry("b", +50.0),
            )),
            Transaction("t2", "injection", (
                TransactionEntry("a", +20.0),
                TransactionEntry("b", -20.0),
            )),
        ),
    )


def _open_economy_balanced_tfm() -> TransactionFlowMatrix:
    """Open-economy TFM balanced via an external account (closed loop)."""
    return TransactionFlowMatrix(
        accounts=(
            _usd_account("a", "Account A", "s1"),
            _usd_account("b", "Account B", "s2"),
            Account("external", "Rest of World", "ext", Unit.USD, UnitKind.NOMINAL),
        ),
        transactions=(
            Transaction("t1", "A->B", (
                TransactionEntry("a", -50.0),
                TransactionEntry("b", +50.0),
            )),
            Transaction("t2", "B->external", (
                TransactionEntry("b", -50.0),
                TransactionEntry("external", +50.0),
            )),
            Transaction("t3", "external->A", (
                TransactionEntry("external", -50.0),
                TransactionEntry("a", +50.0),
            )),
        ),
    )
# ---------------------------------------------------------------------------
# TFM tests (Layer 3)
# ---------------------------------------------------------------------------

def test_tfm_balanced_closed_world_passes():
    art = check_tfm(_balanced_tfm(), LedgerBoundary.CLOSED_WORLD)
    assert art.balances_check is True
    assert isinstance(art, AccountingDerivationArtifact)
    assert len(art.entries) > 0


def test_tfm_unbalanced_column_fails():
    art = check_tfm(_unbalanced_column_tfm(), LedgerBoundary.CLOSED_WORLD)
    assert art.balances_check is False
    assert "unbalanced" in art.entries[0].lower() or "column" in art.entries[0].lower()


def test_tfm_unbalanced_row_fails_closed_world():
    art = check_tfm(_unbalanced_row_tfm(), LedgerBoundary.CLOSED_WORLD)
    assert art.balances_check is False


def test_tfm_open_economy_requires_external_account():
    art = check_tfm(_balanced_tfm(), LedgerBoundary.OPEN_ECONOMY)
    assert art.balances_check is False
    assert "external" in art.entries[0].lower()


def test_tfm_open_economy_with_external_passes():
    tfm = _open_economy_balanced_tfm()
    art = check_tfm(tfm, LedgerBoundary.OPEN_ECONOMY, external_account_id="external")
    assert art.balances_check is True


def test_tfm_rejects_mixed_units_within_transaction():
    tfm = TransactionFlowMatrix(
        accounts=(
            _usd_account("a", "Account A", "s1"),
            Account("h", "Hours", "labor", Unit.HOUR, UnitKind.REAL),
        ),
        transactions=(
            Transaction("t1", "mixed units", (
                TransactionEntry("a", -50.0),
                TransactionEntry("h", +50.0),
            )),
        ),
    )
    art = check_tfm(tfm, LedgerBoundary.CLOSED_WORLD)
    assert art.balances_check is False


def test_tfm_rejects_real_unit():
    tfm = TransactionFlowMatrix(
        accounts=(
            Account("h", "Hours", "labor", Unit.HOUR, UnitKind.REAL),
        ),
        transactions=(
            Transaction("t1", "real unit", (
                TransactionEntry("h", +50.0),
                TransactionEntry("h", -50.0),
            )),
        ),
    )
    art = check_tfm(tfm, LedgerBoundary.CLOSED_WORLD)
    assert art.balances_check is False


def test_tfm_unknown_account_fails():
    tfm = TransactionFlowMatrix(
        accounts=(_usd_account("a", "Account A", "s1"),),
        transactions=(
            Transaction("t1", "unknown", (
                TransactionEntry("a", -50.0),
                TransactionEntry("ghost", +50.0),
            )),
        ),
    )
    art = check_tfm(tfm, LedgerBoundary.CLOSED_WORLD)
    assert art.balances_check is False


def test_tfm_content_hash_deterministic():
    tfm = _balanced_tfm()
    a1 = check_tfm(tfm, LedgerBoundary.CLOSED_WORLD)
    a2 = check_tfm(tfm, LedgerBoundary.CLOSED_WORLD)
    assert a1.derivation_hash == a2.derivation_hash
    assert len(a1.derivation_hash) == 64


def test_tfm_content_hash_changes_when_matrix_changes():
    a1 = check_tfm(_balanced_tfm(), LedgerBoundary.CLOSED_WORLD)
    a2 = check_tfm(_unbalanced_column_tfm(), LedgerBoundary.CLOSED_WORLD)
    assert a1.derivation_hash != a2.derivation_hash

# ---------------------------------------------------------------------------
# Lean verifier tests (Layer 4)
# ---------------------------------------------------------------------------

def test_lean_real_file_static_scan_clean():
    r = verify_lean_file(
        "FormalEconomics/MonetaryObligations.lean", run_lake=False
    )
    assert r.file_exists is True
    assert r.contains_sorry is False
    assert r.contains_admit is False
    assert r.contains_axiom_decl is False
    assert r.axiom_free is True
    assert r.lake_exit_code is None  # lake not run
    assert r.verdict == "verified"


def test_lean_lake_build_targeted_module_succeeds():
    r = verify_lean_file(
        "FormalEconomics/MonetaryObligations.lean", run_lake=True
    )
    assert r.file_exists is True
    assert r.axiom_free is True
    assert r.lake_exit_code == 0
    assert r.verdict == "verified"


def test_lean_missing_file_handled_gracefully():
    r = verify_lean_file("FormalEconomics/DoesNotExist.lean", run_lake=False)
    assert r.file_exists is False
    assert r.axiom_free is False
    assert r.verdict == "file_not_found"
    assert "not found" in r.lake_stderr


def test_strip_lean_comments_removes_sorry_in_comment():
    from schema.lean_verifier import strip_lean_comments, _SORRY, _ADMIT, _AXIOM_DECL
    source = (
        "theorem t : True := by trivial  -- no sorry here\n"
        "/- this file deliberately contains no admit or axiom -/\n"
    )
    cleaned = strip_lean_comments(source)
    assert _SORRY.search(cleaned) is None
    assert _ADMIT.search(cleaned) is None
    assert _AXIOM_DECL.search(cleaned) is None


def test_lean_proof_artifact_from_real_file():
    from schema.lean_verifier import lean_proof_artifact
    art = lean_proof_artifact(
        theorem_name="obligation_not_imply_assetShortage",
        lean_file_rel_path="FormalEconomics/MonetaryObligations.lean",
        run_lake=False,
    )
    assert art.theorem_name == "obligation_not_imply_assetShortage"
    assert art.contains_sorry is False
    assert art.axiom_free is True
    assert art.lean_exit_code == -1  # lake not run
    assert len(art.proof_hash) == 64
    assert art.provenance.origin is TrustOrigin.ENGINE_COMPUTED

# ---------------------------------------------------------------------------
# Macro claim tests
# ---------------------------------------------------------------------------

def test_romney_2011_greece_claim_structure_and_gate():
    claim = build_romney_2011_greece_claim()
    assert claim.claim_id == "claim.romney_2011_greece.v0.1"
    assert claim.category == EpistemicCategory.PREDICTION
    assert claim.status == VerificationStatus.FALSIFIED
    assert claim.system_boundary == SystemBoundary.OPEN_ECONOMY
    assert claim.tier == KnowledgeTier.T7_PREDICTION_OR_UNTESTED
    assert claim.validate_structure() == ()
    ok, errors = verify_epistemic_gate(claim)
    assert ok, errors
    # PREDICTION must carry a FalsificationSpecArtifact.
    assert any(isinstance(a, FalsificationSpecArtifact) for a in claim.evidence)
    # Documentary evidence present with citation + accessed_date.
    docs = [a for a in claim.evidence if isinstance(a, DocumentaryEvidenceArtifact)]
    assert len(docs) >= 1
    assert all(d.citation and d.accessed_date for d in docs)
    # Institutional rules are statutory facts only (carry citations/dates).
    assert len(claim.terms) == 5


def test_romney_claim_content_hash_deterministic():
    c1 = build_romney_2011_greece_claim()
    c2 = build_romney_2011_greece_claim()
    assert c1.content_hash() == c2.content_hash()
    assert len(c1.content_hash()) == 64


def test_ai_profit_paradox_claim_structure_and_gate():
    claim = build_ai_profit_paradox_claim()
    assert claim.claim_id == "claim.ai_profit_paradox.v0.1"
    assert claim.category == EpistemicCategory.CAUSAL_MECHANISM
    assert claim.status == VerificationStatus.PENDING_REVIEW
    assert claim.system_boundary == SystemBoundary.OPEN_ECONOMY
    assert claim.tier == KnowledgeTier.T6_BEHAVIORAL_ASSUMPTION
    assert claim.validate_structure() == ()
    ok, errors = verify_epistemic_gate(claim)
    assert ok, errors
    # CAUSAL_MECHANISM must carry a CausalIdentificationArtifact.
    assert any(isinstance(a, CausalIdentificationArtifact) for a in claim.evidence)
    # The AccountingDerivationArtifact must come from the ledger (layer 3).
    derivs = [a for a in claim.evidence if isinstance(a, AccountingDerivationArtifact)]
    assert len(derivs) >= 1
    assert derivs[0].balances_check is True


def test_ai_profit_claim_isolates_contested_hypotheses():
    claim = build_ai_profit_paradox_claim()
    text = " ".join(claim.premises)
    assert "price pass-through" in text
    assert "markup rents" in text
    assert "MPC" in text


def test_ai_profit_claim_content_hash_deterministic():
    c1 = build_ai_profit_paradox_claim()
    c2 = build_ai_profit_paradox_claim()
    assert c1.content_hash() == c2.content_hash()
    assert len(c1.content_hash()) == 64

