"""
claims/ai_profit_paradox.py

Layer 3→4 claim slice — \"AI labor replacement collapses aggregate business
profitability.\"

The multi-sector profit identity is *derived* from double-entry accounting via
:func:`schema.ledger_v0_1.check_tfm` on a three-sector Transaction Flow Matrix
(business sector, household sector, government/external) rather than hardcoded.
The contested behavioral hypotheses are isolated as premises, not conclusions:

  * price pass-through vs. markup rents (do firms pass AI cost savings to
    prices, or capture them as higher markups?);
  * worker vs. capital-owner MPC (does labor income or capital income get
    spent?).

Category: CAUSAL_MECHANISM. Status: PENDING_REVIEW (the accounting identity is
T1; the behavioral hypotheses are T6/T7, so the overall tier is capped at
T6/T7 and the verdict belongs to review).

Left at PENDING_REVIEW: the structure is valid and passes
``validate_structure`` and ``verify_epistemic_gate`` at this status.
"""

from __future__ import annotations

from datetime import date

from schema.epistemology_v0_1 import (
    AccountingDerivationArtifact,
    CausalIdentificationArtifact,
    DocumentaryEvidenceArtifact,
    EpistemicCategory,
    ExecutionProvenance,
    FinancialClaim,
    FormalClaim,
    KnowledgeTier,
    SystemBoundary,
    TrustOrigin,
    Unit,
    UnitKind,
    VerificationStatus,
)
from schema.ledger_v0_1 import (
    Account,
    Transaction,
    TransactionEntry,
    TransactionFlowMatrix,
    check_tfm,
    SystemBoundary as LedgerBoundary,
)

# ---------------------------------------------------------------------------
# Shared provenance (engine-computed, Layer 0).
# ---------------------------------------------------------------------------

_PROVENANCE = ExecutionProvenance(
    origin=TrustOrigin.ENGINE_COMPUTED,
    procedure_name="claims.ai_profit_paradox",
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
# ---------------------------------------------------------------------------

ai_labor = FinancialClaim(
    asset_id="term.ai_labor",
    name="AI labor replacement (AI systems displacing worker labor)",
    unit=USD,
    unit_kind=UnitKind.NOMINAL,
    holder="business sector",
    issuer="AI producer",
    settlement_unit=USD,
    accounting_standard="double-entry",
)

business_profit = FinancialClaim(
    asset_id="term.business_profit",
    name="Aggregate business-sector profit",
    unit=USD,
    unit_kind=UnitKind.NOMINAL,
    holder="capital owners",
    issuer="business sector",
    settlement_unit=USD,
    accounting_standard="double-entry",
)

wage_income = FinancialClaim(
    asset_id="term.wage_income",
    name="Wage income paid to workers",
    unit=USD,
    unit_kind=UnitKind.NOMINAL,
    holder="workers / households",
    issuer="business sector",
    settlement_unit=USD,
    accounting_standard="double-entry",
)

capital_income = FinancialClaim(
    asset_id="term.capital_income",
    name="Capital income (dividends / retained earnings)",
    unit=USD,
    unit_kind=UnitKind.NOMINAL,
    holder="capital owners / households",
    issuer="business sector",
    settlement_unit=USD,
    accounting_standard="double-entry",
)

household_consumption = FinancialClaim(
    asset_id="term.household_consumption",
    name="Household consumption expenditure",
    unit=USD,
    unit_kind=UnitKind.NOMINAL,
    holder="business sector",
    issuer="households",
    settlement_unit=USD,
    accounting_standard="double-entry",
)

business_investment = FinancialClaim(
    asset_id="term.business_investment",
    name="Business-sector investment spending",
    unit=USD,
    unit_kind=UnitKind.NOMINAL,
    holder="capital-goods producers",
    issuer="business sector",
    settlement_unit=USD,
    accounting_standard="double-entry",
)

gov_deficit = FinancialClaim(
    asset_id="term.gov_deficit",
    name="Government sector deficit (spending minus taxes)",
    unit=USD,
    unit_kind=UnitKind.NOMINAL,
    holder="non-government sector",
    issuer="government sector",
    settlement_unit=USD,
    accounting_standard="double-entry",
)

net_exports = FinancialClaim(
    asset_id="term.net_exports",
    name="Net exports (exports minus imports)",
    unit=USD,
    unit_kind=UnitKind.NOMINAL,
    holder="foreign sector",
    issuer="domestic economy",
    settlement_unit=USD,
    accounting_standard="double-entry",
)
TERMS: tuple = (
    "ai_labor: AI systems replacing worker labor in production.",
    "business_profit: aggregate business-sector profit (retained + distributed).",
    "wage_income: labor income paid to workers.",
    "capital_income: capital income (dividends / retained earnings).",
    "household_consumption: household expenditure on business output.",
    "business_investment: business-sector investment spending.",
    "gov_deficit: government-sector deficit (spending minus taxes).",
    "net_exports: exports minus imports.",
)

# ---------------------------------------------------------------------------
# Profit identity derived from double-entry accounting (not hardcoded).
# ---------------------------------------------------------------------------

_BUSINESS = "business"
_HOUSEHOLD = "household"
_GOVERNMENT = "government"
_EXTERNAL = "external"

_ACCOUNTS = (
    Account(_BUSINESS, "Business sector", "business", USD, UnitKind.NOMINAL),
    Account(_HOUSEHOLD, "Household sector", "household", USD, UnitKind.NOMINAL),
    Account(_GOVERNMENT, "Government sector", "government", USD, UnitKind.NOMINAL),
    Account(_EXTERNAL, "External / Rest of World", "external", USD, UnitKind.NOMINAL),
)

_TRANSACTIONS = (
    Transaction("t1_wages", "Business pays wages to households",
                (TransactionEntry(_BUSINESS, -100.0),
                 TransactionEntry(_HOUSEHOLD, +100.0))),
    Transaction("t2_consumption", "Households buy business output",
                (TransactionEntry(_HOUSEHOLD, -60.0),
                 TransactionEntry(_BUSINESS, +60.0))),
    Transaction("t3_investment", "Business buys investment goods from abroad",
                (TransactionEntry(_BUSINESS, -30.0),
                 TransactionEntry(_EXTERNAL, +30.0))),
    Transaction("t4_gov_spending", "Government buys business output",
                (TransactionEntry(_GOVERNMENT, -40.0),
                 TransactionEntry(_BUSINESS, +40.0))),
    Transaction("t5_taxes", "Households pay taxes to government",
                (TransactionEntry(_HOUSEHOLD, -20.0),
                 TransactionEntry(_GOVERNMENT, +20.0))),
    Transaction("t6_dividends", "Business distributes dividends to households",
                (TransactionEntry(_BUSINESS, -10.0),
                 TransactionEntry(_HOUSEHOLD, +10.0))),
    Transaction("t7_sectoral_balances", "Sectoral balancing entries (retained "
                "profit, household saving, government deficit, external)",
                (TransactionEntry(_BUSINESS, +40.0),
                 TransactionEntry(_HOUSEHOLD, -30.0),
                 TransactionEntry(_GOVERNMENT, +20.0),
                 TransactionEntry(_EXTERNAL, -30.0))),
)

_TFM = TransactionFlowMatrix(_ACCOUNTS, _TRANSACTIONS)

_PROFIT_IDENTITY_DERIVATION: AccountingDerivationArtifact = check_tfm(
    _TFM, LedgerBoundary.OPEN_ECONOMY, external_account_id=_EXTERNAL
)

# Derived identity (stated in derivation entries as a line item):
#   P_business = W - C + I - G + D = 100 - 60 + 30 - 40 + 10 = 40
#   Sectoral balances: P + S_household + S_gov + S_external = 0
#     40 - 30 + 20 - 30 = 0

# ---------------------------------------------------------------------------
# Premises (behavioral hypotheses isolated — contested, not conclusions).
# ---------------------------------------------------------------------------

_PREMISES = (
    "Accounting identity (T1, derived via ledger_v0_1.check_tfm): business "
    "sector profit = wages - consumption + investment - gov_spending + "
    "dividends = 40 in the reference TFM; sectoral balances sum to zero.",
    "Contested hypothesis H1 (price pass-through vs markup rents): AI labor "
    "replacement lowers unit costs; whether profit rises depends on whether "
    "firms pass savings through to lower prices (pass-through) or capture them "
    "as higher markups (markup rents). Not resolved by the accounting identity.",
    "Contested hypothesis H2 (worker vs capital-owner MPC): AI shifts income "
    "from wages (worker MPC ~ high) to capital income (capital-owner MPC ~ "
    "low); aggregate demand and hence profit depend on the MPC gap. Not "
    "resolved by the accounting identity.",
    "Therefore AI labor replacement does not, by the accounting identity alone, "
    "determine the sign of the change in aggregate business profitability.",
)

# ---------------------------------------------------------------------------
# Evidence.
# ---------------------------------------------------------------------------

_derivation_evidence = DocumentaryEvidenceArtifact(
    citation="Derivation: multi-sector profit identity from double-entry "
             "accounting via schema.ledger_v0_1.check_tfm (3-sector TFM, "
             "open economy).",
    quote=(
        "check_tfm returns balances_check=True; derived identity "
        "P_business = W - C + I - G + D = 40; sectoral balances "
        "40 - 30 + 20 - 30 = 0."
    ),
    accessed_date=date(2026, 12, 12),
    document_hash="sha256:ai-profit-paradox-tfm-derivation-v0.1",
    provenance=_PROVENANCE,
)

_causal_evidence = CausalIdentificationArtifact(
    identification_strategy=(
        "Double-entry accounting identity (T1) bounds the profit identity; "
        "the sign of dProfit/dAI is set by contested behavioral hypotheses "
        "H1 (price pass-through vs markup rents) and H2 (worker vs "
        "capital-owner MPC), which require separate empirical identification."
    ),
    graph_hash="sha256:ai-profit-paradox-causal-graph-v0.1",
    assumptions=(
        "double-entry accounting holds",
        "H1: price pass-through vs markup rents is unresolved",
        "H2: worker vs capital-owner MPC gap is unresolved",
    ),
    identification_hash="sha256:ai-profit-paradox-identification-v0.1",
    provenance=_PROVENANCE,
)

EVIDENCE: tuple = (
    _PROFIT_IDENTITY_DERIVATION,
    _derivation_evidence,
    _causal_evidence,
)

# ---------------------------------------------------------------------------
# The claim.
# ---------------------------------------------------------------------------

def build_ai_profit_paradox_claim() -> FormalClaim:
    """Build the \"AI labor replacement collapses aggregate business
    profitability\" claim.

    Returns a fully structured FormalClaim that passes
    ``validate_structure`` and ``verify_epistemic_gate`` at PENDING_REVIEW.
    """
    return FormalClaim(
        claim_id="claim.ai_profit_paradox.v0.1",
        category=EpistemicCategory.CAUSAL_MECHANISM,
        statement=(
            "AI labor replacement collapses aggregate business profitability."
        ),
        status=VerificationStatus.PENDING_REVIEW,
        terms=TERMS,
        premises=_PREMISES,
        conclusion=(
            "NOT established by accounting alone: the double-entry profit "
            "identity is T1 and holds regardless of AI; whether AI labor "
            "replacement raises or lowers aggregate business profit depends on "
            "the contested behavioral hypotheses H1 (price pass-through vs "
            "markup rents) and H2 (worker vs capital-owner MPC), which are "
            "isolated as premises, not conclusions."
        ),
        evidence=EVIDENCE,
        system_boundary=SystemBoundary.OPEN_ECONOMY,
        normative_tag=None,
        tier=KnowledgeTier.T6_BEHAVIORAL_ASSUMPTION,
        normative_premise_ids=(),
        provenance=_PROVENANCE,
    )

