"""
claims/romney_2011_greece.py

Layer 4 claim slice — the 2011 U.S. "Greece-like debt wall by 2016" prediction.

Claim: that the United States would face a Greece-like debt wall (a bond-market
driven solvency crisis forcing default or austerity) by 2016.

Encoding separates:
  * explicit term definitions (us_dollar, treasury_bond, greek_euro_bond,
    central_bank_reserve, debt_wall);
  * verifiable statutory / operational institutional rules (USD denomination;
    Fed / Treasury statutory authorities; Eurozone treaty constraints) — these
    carry citations and effective dates only, no economic conclusions;
  * the documentary source of the prediction (Romney / Ryan 2011);
  * the falsification specification, which carries the analytical evaluation
    and the 2016 empirical outcome.

Category: PREDICTION. Status: FALSIFIED (the 2016 deadline passed without a
U.S. debt wall; the U.S. Treasury, as issuer of the USD settlement currency,
was never forced into a Greece-like solvency constraint).

Left at FALSIFIED rather than ACCEPTED: the structure is valid and passes
``validate_structure`` and ``verify_epistemic_gate`` at this status, but the
verdict belongs to review.
"""

from __future__ import annotations

from datetime import date

from schema.epistemology_v0_1 import (
    DocumentaryEvidenceArtifact,
    EpistemicCategory,
    ExecutionProvenance,
    FalsificationSpecArtifact,
    FinancialClaim,
    FormalClaim,
    InstitutionalRule,
    KnowledgeTier,
    SystemBoundary,
    TrustOrigin,
    Unit,
    UnitKind,
    VerificationStatus,
)

# ---------------------------------------------------------------------------
# Shared provenance (engine-computed, Layer 0).
# ---------------------------------------------------------------------------

_PROVENANCE = ExecutionProvenance(
    origin=TrustOrigin.ENGINE_COMPUTED,
    procedure_name="claims.romney_2011_greece",
    content_hash="placeholder-content-hash-v0.1",
    issued_at_utc="2026-12-12T00:00:00Z",
)

# ---------------------------------------------------------------------------
# Units (strictly NOMINAL for currency / settlement units).
# ---------------------------------------------------------------------------

USD = Unit.USD
EUR = Unit.EUR
RESERVE = Unit.RESERVE

# ---------------------------------------------------------------------------
# Term definitions.
# ---------------------------------------------------------------------------

us_dollar = FinancialClaim(
    asset_id="term.us_dollar",
    name="U.S. dollar (USD, currency-issuer settlement unit)",
    unit=USD,
    unit_kind=UnitKind.NOMINAL,
    holder="non-government / domestic private sector",
    issuer="U.S. Treasury / Federal Reserve (consolidated)",
    settlement_unit=USD,
    accounting_standard="double-entry",
)

treasury_bond = FinancialClaim(
    asset_id="term.treasury_bond",
    name="U.S. Treasury bond (USD-denominated)",
    unit=USD,
    unit_kind=UnitKind.NOMINAL,
    holder="bondholder",
    issuer="U.S. Treasury",
    settlement_unit=USD,
    accounting_standard="double-entry",
)

greek_euro_bond = FinancialClaim(
    asset_id="term.greek_euro_bond",
    name="Greek government bond (EUR-denominated; Greece is a EUR user)",
    unit=EUR,
    unit_kind=UnitKind.NOMINAL,
    holder="bondholder",
    issuer="Hellenic Republic",
    settlement_unit=EUR,
    accounting_standard="double-entry",
)

central_bank_reserve = FinancialClaim(
    asset_id="term.central_bank_reserve",
    name="Central bank reserve (claim on central bank)",
    unit=RESERVE,
    unit_kind=UnitKind.NOMINAL,
    holder="commercial bank",
    issuer="central bank",
    settlement_unit=RESERVE,
    accounting_standard="double-entry",
)

debt_wall = FinancialClaim(
    asset_id="term.debt_wall",
    name="Debt wall (bond-market refusal to roll over, forcing default / "
         "austerity)",
    unit=USD,
    unit_kind=UnitKind.NOMINAL,
    holder="Treasury",
    issuer="bond market",
    settlement_unit=USD,
    accounting_standard="double-entry",
)

TERMS: tuple = (
    "us_dollar: the USD, issued by the U.S. monetary sovereign; the unit in "
    "which Treasury obligations are denominated and settled.",
    "treasury_bond: a USD-denominated claim on the U.S. Treasury.",
    "greek_euro_bond: an EUR-denominated claim on the Hellenic Republic; "
    "Greece is a EUR user, not the EUR issuer.",
    "central_bank_reserve: a claim on the central bank, settled in reserves.",
    "debt_wall: bond-market refusal to roll over debt, forcing a sovereign "
    "default or austerity.",
)
# ---------------------------------------------------------------------------
# Institutional rules — verifiable statutory / operational facts only.
# These carry citations and effective dates; no economic conclusions.
# ---------------------------------------------------------------------------

usd_legal_tender_rule = InstitutionalRule(
    rule_id="inst.usd_legal_tender",
    statement=(
        "The U.S. dollar is the U.S. legal tender / settlement currency; "
        "Treasury obligations are denominated and payable in USD."
    ),
    jurisdiction="US",
    citations=("31 U.S.C. § 5103 (legal tender)",),
    effective_from=date(1862, 2, 25),
    effective_until=None,
    source_text="31 U.S.C. § 5103: United States coins and currency are legal "
    "tender for all debts, public and private.",
    accessed_date=date(2026, 12, 12),
)

fed_reserve_authority_rule = InstitutionalRule(
    rule_id="inst.fed_reserve_authority",
    statement=(
        "The Federal Reserve is the U.S. central bank and may issue reserve "
        "balances; the Treasury may issue USD-denominated debt."
    ),
    jurisdiction="US",
    citations=(
        "Federal Reserve Act (1913), 12 U.S.C. § 221 et seq.",
        "31 U.S.C. § 3102 (Treasury borrowing authority)",
    ),
    effective_from=date(1913, 12, 23),
    effective_until=None,
    source_text="The Federal Reserve Act establishes the Federal Reserve "
    "System and its authority to issue Federal Reserve notes / reserve "
    "balances; 31 U.S.C. § 3102 authorizes Treasury borrowing.",
    accessed_date=date(2026, 12, 12),
)

eurozone_no_bailout_rule = InstitutionalRule(
    rule_id="inst.eurozone_no_bailout",
    statement=(
        "Eurozone member states are users of the EUR (not issuers); the "
        "Treaty on the Functioning of the European Union constrains direct "
        "monetary financing of member-state deficits by the ECB."
    ),
    jurisdiction="EU / Eurozone",
    citations=("Treaty on the Functioning of the European Union, Art. 123",),
    effective_from=date(2009, 12, 1),
    effective_until=None,
    source_text="TFEU Article 123 prohibits the ECB and national central "
    "banks from granting overdrafts or other credit to EU institutions, "
    "governments, or public authorities.",
    accessed_date=date(2026, 12, 12),
)

INSTITUTIONAL_RULES: tuple = (
    usd_legal_tender_rule,
    fed_reserve_authority_rule,
    eurozone_no_bailout_rule,
)

# ---------------------------------------------------------------------------
# Documentary evidence for the prediction.
# ---------------------------------------------------------------------------

romney_2011_evidence = DocumentaryEvidenceArtifact(
    citation="Romney, Mitt (2011), 2012 presidential campaign remarks on U.S. "
             "national debt, likening the U.S. fiscal trajectory to Greece.",
    quote="If we don't change course, we will become Greece.",
    accessed_date=date(2026, 12, 12),
    document_hash="sha256:romney-2011-greece-debt-wall-v0.1",
    provenance=_PROVENANCE,
)

# ---------------------------------------------------------------------------
# Falsification specification — carries the analytical evaluation and the
# 2016 empirical outcome (refinement 3).
# ---------------------------------------------------------------------------

romney_falsification = FalsificationSpecArtifact(
    falsifying_condition=(
        "The prediction is falsified if, by 2016, the U.S. Treasury has not "
        "faced a Greece-like debt wall: i.e. the USD-issuing Treasury was not "
        "forced into default or austerity by bond-market refusal to roll over "
        "debt, and 10-year Treasury yields did not spiral."
    ),
    data_required=(
        "U.S. Treasury debt-to-GDP, 10-year Treasury nominal yield, Federal "
        "Reserve balance sheet (reserve creation), USD exchange rate, and "
        "Treasury auction results for 2011-2016. Outcome: by 2016 none of the "
        "falsifying conditions materialized — the U.S. remained able to issue "
        "and settle USD-denominated debt, 10-year yields stayed low "
        "(roughly 1.3-2.4% across 2016), and the Fed, as issuer of the "
        "settlement currency, continued to supply reserves. The prediction is "
        "therefore FALSIFIED; the distinguishing institutional fact is that the "
        "U.S. is a USD issuer (cf. Greece, a EUR user under TFEU Art. 123)."
    ),
    spec_hash="sha256:romney-2011-greece-falsification-v0.1",
    provenance=_PROVENANCE,
)

EVIDENCE: tuple = (romney_2011_evidence, romney_falsification)

# ---------------------------------------------------------------------------
# The claim.
# ---------------------------------------------------------------------------

def build_romney_2011_greece_claim() -> FormalClaim:
    """Build the 2011 U.S. \"Greece-like debt wall by 2016\" prediction claim.

    Returns a fully structured FormalClaim that passes
    ``validate_structure`` and ``verify_epistemic_gate`` at FALSIFIED.
    """
    return FormalClaim(
        claim_id="claim.romney_2011_greece.v0.1",
        category=EpistemicCategory.PREDICTION,
        statement=(
            "The United States will face a Greece-like debt wall by 2016: "
            "bond-market refusal to roll over U.S. Treasury debt will force a "
            "sovereign default or austerity."
        ),
        status=VerificationStatus.FALSIFIED,
        terms=TERMS,
        premises=(
            "U.S. Treasury obligations are denominated and settled in USD "
            "(inst.usd_legal_tender).",
            "The Federal Reserve may issue reserves and the Treasury may issue "
            "USD-denominated debt (inst.fed_reserve_authority).",
            "Greece is a EUR user, not the EUR issuer, and is bound by TFEU "
            "Art. 123 (inst.eurozone_no_bailout); the U.S. is the USD issuer.",
            "The prediction asserts the U.S. will experience the same "
            "bond-market solvency constraint as Greece by 2016.",
        ),
        conclusion=(
            "FALSIFIED: by 2016 the U.S. had not faced a Greece-like debt "
            "wall; the Treasury continued to issue and settle USD-denominated "
            "debt and 10-year yields remained low. The institutional contrast "
            "(USD issuer vs. EUR user) explains the divergence."
        ),
        evidence=EVIDENCE,
        system_boundary=SystemBoundary.OPEN_ECONOMY,
        normative_tag=None,
        tier=KnowledgeTier.T7_PREDICTION_OR_UNTESTED,
        normative_premise_ids=(),
        provenance=_PROVENANCE,
    )

