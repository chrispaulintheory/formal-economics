"""Reusable Method for Exposing Ambiguous Economic Language (Milestone 6 §20).

Transforms an ambiguous natural-language economic statement (e.g., "Rising oil prices
caused inflation") into an explicit set of formal, non-equivalent propositions, classifying
each by whether it can be established via:
  - ACCOUNTING_AND_MEASUREMENT_ONLY
  - OBSERVATIONAL_ASSOCIATION_ONLY
  - CAUSAL_IDENTIFICATION_REQUIRED
  - CAUSAL_AND_BEHAVIORAL_ASSUMPTIONS_REQUIRED
  - GENERAL_EQUILIBRIUM_STRUCTURAL_MODEL_REQUIRED
and pairing every proposition with a structured `CausalEstimand` and pairwise
semantic comparison (`compare_causal_estimands`).
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any, Dict, List, Sequence

from ..assumptions import Assumption, AssumptionCategory, EpistemicStatus
from ..hypotheses import CausalEstimand, compare_causal_estimands


class ClaimEpistemicRequirement(str, Enum):
    ACCOUNTING_AND_MEASUREMENT_ONLY = "ACCOUNTING_AND_MEASUREMENT_ONLY"
    OBSERVATIONAL_ASSOCIATION_ONLY = "OBSERVATIONAL_ASSOCIATION_ONLY"
    CAUSAL_IDENTIFICATION_REQUIRED = "CAUSAL_IDENTIFICATION_REQUIRED"
    CAUSAL_AND_BEHAVIORAL_ASSUMPTIONS_REQUIRED = "CAUSAL_AND_BEHAVIORAL_ASSUMPTIONS_REQUIRED"
    GENERAL_EQUILIBRIUM_STRUCTURAL_MODEL_REQUIRED = "GENERAL_EQUILIBRIUM_STRUCTURAL_MODEL_REQUIRED"


@dataclass
class DisambiguatedClaim:
    claim_id: str
    informal_statement: str
    precise_proposition: str
    epistemic_requirement: ClaimEpistemicRequirement
    estimand: CausalEstimand
    key_assumptions: List[Assumption]
    distinguishing_evidence: List[str]
    current_empirical_status: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "claim_id": self.claim_id,
            "informal_statement": self.informal_statement,
            "precise_proposition": self.precise_proposition,
            "epistemic_requirement": self.epistemic_requirement.value,
            "estimand": self.estimand.to_dict(),
            "key_assumptions": [a.to_dict() for a in self.key_assumptions],
            "distinguishing_evidence": list(self.distinguishing_evidence),
            "current_empirical_status": self.current_empirical_status,
        }


def disambiguate_economic_statement(
    informal_statement: str,
    claims: Sequence[DisambiguatedClaim],
) -> Dict[str, Any]:
    """Reusable engine routine: analyze an ambiguous statement into formal claims,
    verify pairwise non-equivalence semantically, and group by epistemic requirement."""
    n = len(claims)
    pairwise = []
    n_interchangeable = 0
    for i in range(n):
        for j in range(i + 1, n):
            cmp_res = compare_causal_estimands(claims[i].estimand, claims[j].estimand)
            if cmp_res["interchangeable"]:
                n_interchangeable += 1
            pairwise.append({
                "pair": [claims[i].claim_id, claims[j].claim_id],
                "interchangeable": cmp_res["interchangeable"],
                "divergent_dimensions": sorted(cmp_res["divergences"].keys()),
            })

    by_req: Dict[str, List[str]] = {}
    for c in claims:
        by_req.setdefault(c.epistemic_requirement.value, []).append(c.claim_id)

    return {
        "informal_statement": informal_statement,
        "n_distinct_formal_claims": n,
        "n_pairs_checked": len(pairwise),
        "n_interchangeable_pairs": n_interchangeable,
        "by_epistemic_requirement": by_req,
        "claims": [c.to_dict() for c in claims],
        "pairwise_comparisons": pairwise,
    }


def build_oil_inflation_disambiguation() -> Dict[str, Any]:
    """Formal decomposition of 'Rising oil prices caused inflation' into all 8 propositions (§20)."""
    stmt = "Rising oil prices caused inflation."

    claims = [
        DisambiguatedClaim(
            claim_id="OIL_01_EXOG_SUPPLY_CONTRACTION",
            informal_statement=stmt,
            precise_proposition="An externally generated oil-supply contraction (or contractionary supply news shock) raises US headline CPI over h = 0..12 months.",
            epistemic_requirement=ClaimEpistemicRequirement.CAUSAL_IDENTIFICATION_REQUIRED,
            estimand=CausalEstimand.from_flexible(
                "EST_OIL_01", stmt, "total_causal_effect", "oil_supply_news_shock", "headline_cpi",
                intervention_text="+10% real oil", horizon=(0, 12), mechanism_tag="exogenous_oil_supply_contraction",
            ),
            key_assumptions=[
                Assumption("A_O1_EXCL", "OPEC announcement futures surprises satisfy exclusion & no global-demand information contamination.", [AssumptionCategory.CAUSAL, AssumptionCategory.IDENTIFICATION], EpistemicStatus.UNTESTABLE_WITH_AVAILABLE_EVIDENCE),
                Assumption("A_O1_FS", "OPEC futures surprises strongly move real oil prices (F >= 10).", [AssumptionCategory.STATISTICAL, AssumptionCategory.IDENTIFICATION], EpistemicStatus.EMPIRICALLY_SUPPORTED),
            ],
            distinguishing_evidence=["High-frequency OPEC futures surprises (Känzig 2021) + negative/non-booming IP response + CPI response."],
            current_empirical_status="CONDITIONALLY_SUPPORTED_AT_SHORT_HORIZON (headline CPI h=3-6M in monthly LP-IV & h=1Q in quarterly LP-IV; Proxy-SVAR(12) h=0..24M; conditional on OPEC exclusion).",
        ),
        DisambiguatedClaim(
            claim_id="OIL_02_ORIGIN_AGNOSTIC_PRICE_CHANGE",
            informal_statement=stmt,
            precise_proposition="Any +10% oil-price increase (regardless of whether caused by OPEC cuts, global demand, or speculation) has the same causal effect on inflation.",
            epistemic_requirement=ClaimEpistemicRequirement.GENERAL_EQUILIBRIUM_STRUCTURAL_MODEL_REQUIRED,
            estimand=CausalEstimand.from_flexible(
                "EST_OIL_02", stmt, "total_causal_effect", "p_oil_origin_agnostic", "headline_cpi",
                intervention_text="+10% oil", horizon=(0, 12), mechanism_tag="origin_invariant_oil_price_effect",
            ),
            key_assumptions=[
                Assumption("A_O2_SUTVA", "Shock-origin invariance (structural stability of dCPI/dP_oil regardless of underlying shock).", [AssumptionCategory.CAUSAL, AssumptionCategory.BEHAVIORAL], EpistemicStatus.EMPIRICALLY_CONTRADICTED),
            ],
            distinguishing_evidence=["Compare IRFs per +10% oil under OPEC supply news vs global demand shocks (Kilian 2009): real activity and core CPI respond differently by shock origin."],
            current_empirical_status="ILL_POSED_OR_CONTRADICTED (oil price is an endogenous equilibrium price, not a single well-defined intervention; Kilian 2009).",
        ),
        DisambiguatedClaim(
            claim_id="OIL_03_OBSERVATIONAL_ASSOCIATION",
            informal_statement=stmt,
            precise_proposition="Changes in crude oil prices are positively correlated with contemporaneous and 1–4 quarter headline CPI inflation.",
            epistemic_requirement=ClaimEpistemicRequirement.OBSERVATIONAL_ASSOCIATION_ONLY,
            estimand=CausalEstimand.from_flexible(
                "EST_OIL_03", stmt, "forecasting", "d_ln_oil_price", "headline_cpi",
                intervention_text="+10% oil", horizon=(0, 4), mechanism_tag="reduced_form_association",
            ),
            key_assumptions=[
                Assumption("A_O3_STAT", "Stationarity and valid HAC covariance estimation of reduced-form regression.", [AssumptionCategory.STATISTICAL], EpistemicStatus.EMPIRICALLY_SUPPORTED),
            ],
            distinguishing_evidence=["Observational LP-OLS / rolling correlation alone establishes association without identifying cause."],
            current_empirical_status="EMPIRICALLY_SUPPORTED_AS_ASSOCIATION_ONLY (+0.34% to +0.41% per +10% oil in LP-OLS; establishes ZERO causal direction).",
        ),
        DisambiguatedClaim(
            claim_id="OIL_04_CPI_ENERGY_ACCOUNTING",
            informal_statement=stmt,
            precise_proposition="Because energy goods carry weight w_E (~7–8%) in the BLS CPI-U basket, a realized rise in retail energy prices arithmetically adds w_E * Delta(P_energy) to Headline CPI.",
            epistemic_requirement=ClaimEpistemicRequirement.ACCOUNTING_AND_MEASUREMENT_ONLY,
            estimand=CausalEstimand.from_flexible(
                "EST_OIL_04", stmt, "accounting_contribution", "cpi_energy_subindex", "headline_cpi",
                intervention_text="+10% energy", horizon=(0, 0), mechanism_tag="laspeyres_index_accounting_identity",
            ),
            key_assumptions=[
                Assumption("A_O4_DEF", "CPI-U Laspeyres index aggregation formula with published BLS expenditure weights.", [AssumptionCategory.DEFINITION, AssumptionCategory.ACCOUNTING_IDENTITY], EpistemicStatus.DEFINITIONAL),
            ],
            distinguishing_evidence=["BLS CPI relative-importance tables + CPI energy subindex (establishes accounting share without identifying why energy rose or counterfactual non-energy prices)."],
            current_empirical_status="ESTABLISHED_BY_ACCOUNTING_IDENTITY (holds mechanically by index construction; does NOT identify causal pass-through to non-energy prices).",
        ),
        DisambiguatedClaim(
            claim_id="OIL_05_GE_GLOBAL_DEMAND_RESPONSE",
            informal_statement=stmt,
            precise_proposition="A global aggregate demand expansion simultaneously drives up crude oil prices, global/US industrial production, and broad consumer inflation.",
            epistemic_requirement=ClaimEpistemicRequirement.GENERAL_EQUILIBRIUM_STRUCTURAL_MODEL_REQUIRED,
            estimand=CausalEstimand.from_flexible(
                "EST_OIL_05", stmt, "total_causal_effect", "global_aggregate_demand_shock", "headline_cpi",
                intervention_text="+1 SD global demand", horizon=(0, 12), mechanism_tag="global_demand_general_equilibrium",
            ),
            key_assumptions=[
                Assumption("A_O5_DEM", "Global demand shock raises oil price, world IP, and CPI jointly (Kilian 2009 / Baumeister-Hamilton 2019).", [AssumptionCategory.CAUSAL, AssumptionCategory.BEHAVIORAL], EpistemicStatus.ASSUMED_NOT_VERIFIED),
            ],
            distinguishing_evidence=["Joint positive co-movement of WORLDIP/INDPRO, oil prices, and Core CPI under demand-side identification."],
            current_empirical_status="PLAUSIBLE_CO_OPERATIVE_MECHANISM (explains why observational LP-OLS differs in sign/magnitude from supply-shock IP responses, though exact supply-vs-demand variance shares remain sensitive to identification priors).",
        ),
        DisambiguatedClaim(
            claim_id="OIL_06_INFLATION_EXPECTATIONS_CHANNEL",
            informal_statement=stmt,
            precise_proposition="An oil-price shock raises household short-run inflation expectations (MICH 1Y), which in turn feeds into wage/price setting.",
            epistemic_requirement=ClaimEpistemicRequirement.CAUSAL_AND_BEHAVIORAL_ASSUMPTIONS_REQUIRED,
            estimand=CausalEstimand.from_flexible(
                "EST_OIL_06", stmt, "controlled_direct_effect", "oil_supply_news_shock", "mich_1y_expectations",
                intervention_text="+10% oil", horizon=(0, 4), controlled_mediators=["real_activity"], mechanism_tag="expectations_salience_channel",
            ),
            key_assumptions=[
                Assumption("A_O6_BEH", "Households extrapolate salient gasoline/oil price changes into broader inflation expectations and wage demands.", [AssumptionCategory.BEHAVIORAL, AssumptionCategory.MEASUREMENT], EpistemicStatus.ASSUMED_NOT_VERIFIED),
            ],
            distinguishing_evidence=["Response of MICH 1Y vs 5Y expectations and TIPS breakevens to high-frequency OPEC shocks, plus separate identification of expectations -> core prices."],
            current_empirical_status="PARTIALLY_SUPPORTED_FOR_1Y_SALIECE_UNIDENTIFIED_FOR_SECOND_ROUND (short-run 1Y expectations jump temporarily, but causal transmission from expectations to persistent core inflation is not separately identified here).",
        ),
        DisambiguatedClaim(
            claim_id="OIL_07_TEMP_RELATIVE_PRICE_ADJUSTMENT",
            informal_statement=stmt,
            precise_proposition="An exogenous oil-supply contraction produces a temporary 1–2 quarter relative price-level shift (Headline CPI rises via energy; Core CPI impact at h=1Q is practically negligible).",
            epistemic_requirement=ClaimEpistemicRequirement.CAUSAL_IDENTIFICATION_REQUIRED,
            estimand=CausalEstimand.from_flexible(
                "EST_OIL_07", stmt, "total_causal_effect", "oil_supply_news_shock", "relative_energy_to_core_cpi",
                intervention_text="+10% oil", horizon=(0, 2), mechanism_tag="temporary_relative_price_shift",
            ),
            key_assumptions=[
                Assumption("A_O7_ANCHOR", "Anchored monetary regime prevents relative energy price jumps from passing immediately into core prices.", [AssumptionCategory.BEHAVIORAL, AssumptionCategory.INSTITUTIONAL], EpistemicStatus.EMPIRICALLY_SUPPORTED),
            ],
            distinguishing_evidence=["Headline CPI positive & robust at h=0..2Q while Core CPI h=1Q passes TOST equivalence (within +/-0.15%) under Känzig OPEC surprises."],
            current_empirical_status="CONDITIONALLY_SUPPORTED_AT_H1Q (Headline +0.43% [AR95 +0.18, +0.58], Core CPI h=1Q +0.05% [AR95 -0.08, +0.12] passes TOST negligible).",
        ),
        DisambiguatedClaim(
            claim_id="OIL_08_PERSISTENT_GENERALIZED_INFLATION",
            informal_statement=stmt,
            precise_proposition="An exogenous oil-supply contraction triggers persistent, broad-based Core CPI inflation across non-energy goods and services at 1–2 year horizons.",
            epistemic_requirement=ClaimEpistemicRequirement.CAUSAL_AND_BEHAVIORAL_ASSUMPTIONS_REQUIRED,
            estimand=CausalEstimand.from_flexible(
                "EST_OIL_08", stmt, "total_causal_effect", "oil_supply_news_shock", "core_cpi",
                intervention_text="+10% oil", horizon=(4, 8), mechanism_tag="persistent_second_round_core_inflation",
            ),
            key_assumptions=[
                Assumption("A_O8_PASS", "Second-round input-cost pass-through and/or expectations de-anchoring propagate energy shocks into non-energy core prices.", [AssumptionCategory.BEHAVIORAL, AssumptionCategory.CAUSAL], EpistemicStatus.ASSUMED_NOT_VERIFIED),
            ],
            distinguishing_evidence=["1–2 year Core CPI / Core PCE LP-IV response with bounded AR set excluding zero (and TOST test if small)."],
            current_empirical_status="INSUFFICIENT_PRECISION (Core CPI h=4Q under Känzig IV has wide AR95 [-0.29%, +0.14%]: neither persistent core pass-through nor exact zero is established!).",
        ),
    ]
    return disambiguate_economic_statement(stmt, claims)
