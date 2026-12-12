"""
Reference vertical slice for Protocol v0.1 Layer 0.

Claim: "Banks lend out their customers' deposits."

This module encodes the claim using the Layer 0 schema, separating:

  * explicit term definitions (bank_deposit, central_bank_reserve,
    commercial_bank_loan);
  * verifiable institutional / accounting rules (double-entry balance-sheet
    mechanics of loan origination versus reserve / capital / liquidity
    constraints);
  * where the colloquial statement fails on balance-sheet mechanics (loans
    create deposits; "lending out deposits" inverts causality) versus where
    liquidity / regulatory constraints genuinely bind (reserve requirements,
    capital ratios, the liquidity coverage ratio, access to central-bank
    settlement).

The reference claim is left at PENDING_REVIEW: its structure is fully valid
and it passes ``validate_structure`` and ``verify_epistemic_gate`` at that
status, but it is not asserted as ACCEPTED here -- that judgement belongs to
review.
"""

from __future__ import annotations

from datetime import date

from schema.epistemology_v0_1 import (
    AccountingDerivationArtifact,
    CausalIdentificationArtifact,
    DocumentaryEvidenceArtifact,
    ExecutionProvenance,
    EpistemicCategory,
    FormalClaim,
    FinancialClaim,
    InstitutionalRule,
    KnowledgeTier,
    SystemBoundary,
    TrustOrigin,
    Unit,
    UnitKind,
    VerificationStatus,
)

# ---------------------------------------------------------------------------
# Shared provenance for the reference slice (engine-computed, Layer 0).
# ---------------------------------------------------------------------------

_PROVENANCE = ExecutionProvenance(
    origin=TrustOrigin.ENGINE_COMPUTED,
    procedure_name="layer0.reference.banks_lend_deposits",
    content_hash="placeholder-content-hash-v0.1",
    issued_at_utc="2026-12-12T00:00:00Z",
)

# ---------------------------------------------------------------------------
# Units (strictly NOMINAL for currency / settlement units).
# ---------------------------------------------------------------------------

USD = Unit.USD
RESERVE = Unit.RESERVE

# ---------------------------------------------------------------------------
# Term definitions.
#
# bank_deposit : a financial claim held by a customer on a commercial bank,
#                settled in USD.
# central_bank_reserve : a financial claim held by a commercial bank on the
#                central bank, settled in reserves.
# commercial_bank_loan : a financial claim held by a commercial bank on a
#                borrower, settled in USD (an asset of the bank, a liability
#                of the borrower).
# ---------------------------------------------------------------------------

bank_deposit = FinancialClaim(
    asset_id="term.bank_deposit",
    name="Bank deposit (customer claim on commercial bank)",
    unit=USD,
    unit_kind=UnitKind.NOMINAL,
    holder="customer",
    issuer="commercial_bank",
    settlement_unit=USD,
    accounting_standard="double-entry",
)

central_bank_reserve = FinancialClaim(
    asset_id="term.central_bank_reserve",
    name="Central bank reserve (commercial bank claim on central bank)",
    unit=RESERVE,
    unit_kind=UnitKind.NOMINAL,
    holder="commercial_bank",
    issuer="central_bank",
    settlement_unit=RESERVE,
    accounting_standard="double-entry",
)

commercial_bank_loan = FinancialClaim(
    asset_id="term.commercial_bank_loan",
    name="Commercial bank loan (bank claim on borrower)",
    unit=USD,
    unit_kind=UnitKind.NOMINAL,
    holder="commercial_bank",
    issuer="borrower",
    settlement_unit=USD,
    accounting_standard="double-entry",
)

TERMS: tuple[str, ...] = (
    "bank_deposit: a financial claim (liability of the commercial bank, asset of "
    "the customer), settled in USD.",
    "central_bank_reserve: a financial claim (liability of the central bank, asset "
    "of the commercial bank), settled in central-bank reserves.",
    "commercial_bank_loan: a financial claim (asset of the commercial bank, "
    "liability of the borrower), settled in USD.",
)

# ---------------------------------------------------------------------------
# Institutional / accounting rules (dated, sourced -- never bare booleans).
# ---------------------------------------------------------------------------

loan_origination_rule = InstitutionalRule(
    rule_id="rule.loan_origination_double_entry",
    statement="Loan origination is a double-entry entry: Dr loan asset, Cr new "
              "deposit liability. No pre-existing customer deposit is required to "
              "create the loan; the loan creates the deposit.",
    jurisdiction="general",
    citations=("Bank of England (2014), 'Money creation in the modern economy'",),
    effective_from=date(2014, 3, 1),
    effective_until=None,
    source_text="Bank of England Quarterly Bulletin 2014 Q1",
    accessed_date=date(2026, 12, 12),
)

reserve_requirement_rule = InstitutionalRule(
    rule_id="rule.reserve_requirement",
    statement="Reserve requirements constrain the cost / feasibility of settlement "
              "but do not fund loan creation; reserves are obtained after the fact "
              "to meet reserve / settlement obligations.",
    jurisdiction="general",
    citations=("Federal Reserve, Regulation D (reserve requirements)",),
    effective_from=date(2020, 3, 26),
    effective_until=None,
    source_text="Federal Reserve Regulation D, 12 CFR Part 204",
    accessed_date=date(2026, 12, 12),
)

capital_requirement_rule = InstitutionalRule(
    rule_id="rule.capital_requirement",
    statement="Capital requirements constrain loan expansion: a bank must hold "
              "sufficient own-funds capital against risk-weighted assets, including "
              "new loans.",
    jurisdiction="general",
    citations=("Basel III capital framework",),
    effective_from=date(2015, 1, 1),
    effective_until=None,
    source_text="Basel Committee on Banking Supervision, Basel III",
    accessed_date=date(2026, 12, 12),
)

liquidity_coverage_rule = InstitutionalRule(
    rule_id="rule.liquidity_coverage_ratio",
    statement="The LCR requires banks to hold enough high-quality liquid assets to "
              "meet net cash outflows over a 30-day stress window; it is a "
              "liquidity constraint, not a loan-funding source.",
    jurisdiction="general",
    citations=("Basel III Liquidity Coverage Ratio",),
    effective_from=date(2015, 1, 1),
    effective_until=None,
    source_text="Basel Committee on Banking Supervision, Basel III LCR",
    accessed_date=date(2026, 12, 12),
)

settlement_reserve_rule = InstitutionalRule(
    rule_id="rule.settlement_reserves",
    statement="Central-bank reserves are needed to settle interbank payments and "
              "customer withdrawals, not to originate loans. A bank short of "
              "reserves borrows them (interbank market or central-bank facility).",
    jurisdiction="general",
    citations=("Bank of England (2014), 'Money creation in the modern economy'",),
    effective_from=date(2014, 3, 1),
    effective_until=None,
    source_text="Bank of England Quarterly Bulletin 2014 Q1",
    accessed_date=date(2026, 12, 12),
)

RULES: tuple[InstitutionalRule, ...] = (
    loan_origination_rule,
    reserve_requirement_rule,
    capital_requirement_rule,
    liquidity_coverage_rule,
    settlement_reserve_rule,
)

# ---------------------------------------------------------------------------
# Evidence artifacts for the reference slice.
# ---------------------------------------------------------------------------

# Accounting derivation of loan origination (double-entry, balances check passes).
loan_origination_derivation = AccountingDerivationArtifact(
    entries=(
        "Dr Loan asset (commercial_bank_loan)  +100 USD",
        "Cr Deposit liability (bank_deposit)   +100 USD",
        "Net effect on equity: 0; balance sheet expands by +100 / +100.",
    ),
    balances_check=True,
    derivation_hash="sha256:loan-origination-double-entry-v0.1",
    provenance=_PROVENANCE,
)

# Documentary evidence for the term definitions / mechanics.
money_creation_evidence = DocumentaryEvidenceArtifact(
    citation="Bank of England (2014), 'Money creation in the modern economy', "
             "Quarterly Bulletin 2014 Q1",
    quote="In the modern economy, most money takes the form of bank deposits. "
          "But how those bank deposits are created is often misunderstood: the "
          "principal way is through commercial banks making loans.",
    accessed_date=date(2026, 12, 12),
    document_hash="sha256:boe-money-creation-2014-v0.1",
    provenance=_PROVENANCE,
)

# Causal identification: loans create deposits; reserves / liquidity constrain
# settlement but do not fund loan creation.
causal_evidence = CausalIdentificationArtifact(
    identification_strategy="double-entry balance-sheet mechanics + institutional "
                            "rules (reserve / capital / liquidity constraints)",
    graph_hash="sha256:loan-creates-deposit-mechanism-v0.1",
    assumptions=(
        "double-entry accounting holds",
        "the bank is solvent and meets capital / liquidity requirements",
        "access to central-bank settlement / interbank reserves is available",
    ),
    identification_hash="sha256:causal-loan-creates-deposit-v0.1",
    provenance=_PROVENANCE,
)

EVIDENCE: tuple = (
    money_creation_evidence,
    loan_origination_derivation,
    causal_evidence,
)

# ---------------------------------------------------------------------------
# The reference claim.
#
# Category: causal_mechanism (the colloquial claim makes a causal / mechanistic
# claim about how loans relate to deposits). Status: PENDING_REVIEW -- structure
# is valid and the gate passes, but ACCEPTED is a review decision, not an
# assertion made here.
# ---------------------------------------------------------------------------

def build_banks_lend_deposits_claim() -> FormalClaim:
    """Build the "banks lend out their customers' deposits" reference claim.

    Returns a fully structured FormalClaim that passes
    ``validate_structure`` and ``verify_epistemic_gate`` at PENDING_REVIEW.
    """
    return FormalClaim(
        claim_id="claim.banks_lend_deposits.v0.1",
        category=EpistemicCategory.CAUSAL_MECHANISM,
        statement=(
            "Banks lend out their customers' deposits: a commercial bank takes "
            "customer deposits and on-lends them to borrowers."
        ),
        status=VerificationStatus.PENDING_REVIEW,
        terms=TERMS,
        premises=(
            "Commercial banks hold customer deposits (bank_deposit).",
            "Commercial banks extend loans (commercial_bank_loan).",
            "Loan origination is double-entry: Dr loan, Cr new deposit "
            "(loan_origination_rule).",
            "Reserves / capital / liquidity constrain settlement and expansion "
            "(reserve_requirement_rule, capital_requirement_rule, "
            "liquidity_coverage_rule, settlement_reserve_rule).",
        ),
        conclusion=(
            "Loans create deposits; the colloquial claim 'banks lend out their "
            "customers' deposits' inverts causality. It is true only insofar as "
            "deposits fund settlement and liquidity needs, not loan creation."
        ),
        evidence=EVIDENCE,
        system_boundary=SystemBoundary.OPEN_ECONOMY,
        normative_tag=None,
        tier=KnowledgeTier.T4_CAUSAL_IDENTIFIED,
        normative_premise_ids=(),
        provenance=_PROVENANCE,
    )
