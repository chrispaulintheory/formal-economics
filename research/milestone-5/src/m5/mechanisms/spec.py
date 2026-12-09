"""Identification-Aware Mechanism Library & Economic Language Disambiguation (Milestone 5 §6, §17).

Extends Milestone 4's mechanism library so EVERY mechanism explicitly distinguishes:
  - hypothesized_causal_mechanism
  - mathematical_representation
  - observable_variables & latent_variables
  - measurement_assumptions
  - potential_confounders, mediating_variables, colliders, feedback_relationships
  - temporal_ordering & institutional_prerequisites
  - interventions & exclusion_restrictions
  - identification_assumptions (split into testable_implications & untestable_assumptions)
  - alternative_explanations & scope_conditions
  - formal dynamic causal graph specification (nodes, directed edges, unobserved nodes)
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Dict, List, Tuple

from ..ontology import CausalEstimandSpec


@dataclass(frozen=True)
class CausalGraphSpec:
    """Explicit time-indexed causal graph for DoWhy / NetworkX / Z3 identification analysis."""
    name: str
    treatment: str
    outcome: str
    observed_nodes: List[str]
    unobserved_nodes: List[str]
    directed_edges: List[Tuple[str, str]]
    instruments: List[str] = field(default_factory=list)
    mediators: List[str] = field(default_factory=list)
    colliders: List[str] = field(default_factory=list)
    feedback_pairs: List[Tuple[str, str]] = field(default_factory=list)

    def to_gml(self) -> str:
        lines = ["graph [", "  directed 1"]
        all_nodes = list(dict.fromkeys(self.observed_nodes + self.unobserved_nodes))
        for n in all_nodes:
            lines.append(f'  node [ id "{n}" label "{n}" ]')
        for u, v in self.directed_edges:
            lines.append(f'  edge [ source "{u}" target "{v}" ]')
        lines.append("]")
        return "\n".join(lines)

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class IdentificationMechanismSpec:
    id: str
    name: str
    family: str  # DEMAND | SUPPLY | EXPECTATIONS | CONFLICT | FISCAL_DEMAND | FISCAL_VALUATION | MONETARY_CREDIT
    hypothesized_causal_mechanism: str
    mathematical_representation: str
    observable_variables: List[str]
    latent_variables: List[str]
    measurement_assumptions: List[str]
    potential_confounders: List[str]
    mediating_variables: List[str]
    colliders: List[str]
    feedback_relationships: List[str]
    temporal_ordering: str
    institutional_prerequisites: List[str]
    requires_sovereign_fiat: bool
    interventions: List[str]
    exclusion_restrictions: List[str]
    identification_assumptions: List[str]
    testable_implications: List[str]
    untestable_assumptions: List[str]
    alternative_explanations: List[str]
    scope_conditions: List[str]
    primary_driver_col: str
    default_graph: CausalGraphSpec

    def to_dict(self) -> dict:
        d = asdict(self)
        return d


IDENTIFICATION_MECHANISMS: Dict[str, IdentificationMechanismSpec] = {
    "M1_DEMAND_SLACK": IdentificationMechanismSpec(
        id="M1_DEMAND_SLACK",
        name="Demand-Driven Price Pressure (Linear Phillips Curve)",
        family="DEMAND",
        hypothesized_causal_mechanism=(
            "Higher aggregate demand raises labor and physical resource utilization above "
            "non-inflationary capacity, inducing firms to raise prices."
        ),
        mathematical_representation="pi_t = c + rho*pi_{t-1} + kappa_lin * slack_{t-1} + eps_t",
        observable_variables=["pi_cpi", "unrate", "u_gap", "cap_util_gap", "real_gdp_g"],
        latent_variables=["NAIRU u*_t", "potential_output Y*_t", "U_supply_shock"],
        measurement_assumptions=[
            "One-sided slack proxy (u_gap or TCU deviation) monotonically tracks true resource tightness with high reliability.",
            "Aggregate CPI reflects domestic demand pressure rather than purely external or administered prices.",
        ],
        potential_confounders=[
            "Unobserved negative supply shocks (raise pi_t while lowering slack_t, biasing kappa_lin downward).",
            "Endogenous central bank tightening responding to expected inflation.",
            "Fiscal demand shocks simultaneously moving slack and expectations.",
        ],
        mediating_variables=["nominal_wage_growth (pi_w)", "firm_markups", "inflation_expectations (pi_e)"],
        colliders=["policy_rate_t (responds to both slack_t and pi_t)", "real_gdp_g_t (affected by demand and supply)"],
        feedback_relationships=[
            "slack_{t-1} -> pi_t -> i_t (Taylor rule) -> slack_{t+1} (IS curve)",
            "U_supply_t -> pi_t AND U_supply_t -> slack_t (simultaneous supply confounding)",
        ],
        temporal_ordering="Exogenous demand shift at t-2/t-1 -> slack_{t-1} -> pi_t (1-4Q lag).",
        institutional_prerequisites=["Market-mediated wage and price adjustment responding to utilization"],
        requires_sovereign_fiat=False,
        interventions=[
            "Exogenous aggregate demand shift (do(slack) via identified monetary or fiscal demand instrument)",
            "Cross-regional or cross-sectoral demand shock (e.g., Bartik/shift-share or defense procurement)",
        ],
        exclusion_restrictions=[
            "Demand instrument Z_t affects pi_t ONLY through aggregate utilization slack_{t-1}, not directly through input costs or inflation expectations.",
        ],
        identification_assumptions=[
            "No unobserved contemporaneous supply shock correlated with lagged slack (or valid demand IV Z_t satisfying relevance and exclusion).",
            "Do NOT condition on collider i_t (post-outcome policy rate).",
        ],
        testable_implications=[
            "First-stage relevance F >= 10 when demand instrument is available.",
            "Slope kappa_lin remains invariant across monetary/fiscal demand regimes (ICP).",
            "Future slack leads slack_{t+2} do not explain pi_t conditional on slack_{t-1} after controlling for persistence.",
        ],
        untestable_assumptions=[
            "Absence of unobserved supply shocks correlated with the demand instrument (exclusion restriction).",
            "Absence of direct expectation jumps from the instrument bypassing slack.",
        ],
        alternative_explanations=[
            "Cost-push energy/import shocks moving both output and inflation.",
            "Fiscal-valuation expectation channel (FTPL) moving both demand and prices simultaneously.",
        ],
        scope_conditions=["Normal utilization range where linear approximation holds; breaks near capacity wall."],
        primary_driver_col="u_gap",
        default_graph=CausalGraphSpec(
            name="M1_Demand_Phillips",
            treatment="slack_l",
            outcome="pi",
            observed_nodes=["pi_l", "slack_l", "pi", "i_rate", "pi_oil"],
            unobserved_nodes=["U_supply"],
            directed_edges=[
                ("pi_l", "pi"),
                ("slack_l", "pi"),
                ("pi_oil", "pi"),
                ("U_supply", "slack_l"),
                ("U_supply", "pi"),
                ("slack_l", "i_rate"),
                ("pi", "i_rate"),
            ],
            mediators=[],
            colliders=["i_rate"],
            feedback_pairs=[("slack_l", "i_rate"), ("pi", "i_rate")],
        ),
    ),
    "M2_CAPACITY_NONLINEAR": IdentificationMechanismSpec(
        id="M2_CAPACITY_NONLINEAR",
        name="Nonlinear Capacity Constraints / Reverse-L Bottleneck Pricing",
        family="DEMAND",
        hypothesized_causal_mechanism=(
            "Once utilization breaches physical or labor capacity bottlenecks (slack > 0), "
            "marginal costs and prices accelerate convexly rather than linearly."
        ),
        mathematical_representation="pi_t = c + rho*pi_{t-1} + kappa_lin*slack_{t-1} + kappa_nl*max(0, cap_util_gap_{t-1})^2 + eps_t",
        observable_variables=["pi_cpi", "cap_util_gap", "u_gap"],
        latent_variables=["sectoral_bottleneck_threshold Y*_s", "U_global_supply_chain"],
        measurement_assumptions=[
            "Industrial capacity utilization (TCU) or sectoral vacancy-to-unemployment ratio measures physical bottlenecks better than aggregate unemployment^2.",
            "Threshold location (0 in standardized gap) approximates the kink in aggregate supply.",
        ],
        potential_confounders=[
            "Global supply-chain disruptions reducing capacity Y* while directly raising goods prices.",
            "Concurrent fiscal stimulus or energy shocks occurring precisely during tight-capacity booms.",
        ],
        mediating_variables=["delivery_times", "sectoral_goods_prices", "wage_bottlenecks"],
        colliders=["policy_rate_t", "imported_goods_volume_t"],
        feedback_relationships=["Bottlenecks raise inflation -> tighter monetary policy -> relieves bottlenecks."],
        temporal_ordering="Tight capacity cap_util_gap_{t-1} > 0 -> convex price jump in pi_t (1-3Q).",
        institutional_prerequisites=["Rigid short-run physical capacity / inelastic short-run supply in bottleneck sectors"],
        requires_sovereign_fiat=False,
        interventions=["Exogenous demand surge hitting an economy above vs below capacity (state-dependent experiment)."],
        exclusion_restrictions=["Exogenous demand shock has identical direct effect regardless of capacity state; differential price response comes from the capacity kink."],
        identification_assumptions=[
            "State-dependent interaction requires variation in exogenous demand across BOTH slack and tight capacity regimes.",
            "Estimator bounds must be feature-scale-aware (not pinned at zero as in M4).",
        ],
        testable_implications=[
            "Inflation elasticity to an exogenous demand/fiscal shock is strictly larger when cap_util_gap > 0 than when cap_util_gap <= 0.",
            "Convex term outperforms linear-only specification on tight-capacity episodes without hurting slack episodes.",
        ],
        untestable_assumptions=[
            "Capacity regime indicator is not proxying for an unmeasured regime shift in expectations or mark-ups.",
        ],
        alternative_explanations=[
            "Piecewise expectations de-anchoring during high inflation rather than physical capacity limits.",
            "Energy/supply-chain cost shocks concentrated in boom years.",
        ],
        scope_conditions=["Requires observable episodes in both slack and tight-capacity regimes."],
        primary_driver_col="cap_util_gap",
        default_graph=CausalGraphSpec(
            name="M2_Capacity_Nonlinear",
            treatment="cap_util_pos_sq_l",
            outcome="pi",
            observed_nodes=["pi_l", "cap_util_gap_l", "cap_util_pos_sq_l", "pi", "pi_oil"],
            unobserved_nodes=["U_bottleneck_shock"],
            directed_edges=[
                ("pi_l", "pi"),
                ("cap_util_gap_l", "cap_util_pos_sq_l"),
                ("cap_util_gap_l", "pi"),
                ("cap_util_pos_sq_l", "pi"),
                ("pi_oil", "pi"),
                ("U_bottleneck_shock", "cap_util_gap_l"),
                ("U_bottleneck_shock", "pi"),
            ],
            mediators=[],
            colliders=[],
            feedback_pairs=[],
        ),
    ),
    "M3_ENERGY_IMPORT_SUPPLY": IdentificationMechanismSpec(
        id="M3_ENERGY_IMPORT_SUPPLY",
        name="Energy & Import Cost-Push Supply Transmission",
        family="SUPPLY",
        hypothesized_causal_mechanism=(
            "Exogenous increases in global energy and imported intermediate input prices raise firms' "
            "marginal costs and directly enter consumer energy/goods baskets, raising domestic CPI."
        ),
        mathematical_representation="pi_t = c + rho*pi_{t-1} + beta_0*pi_oil_t + beta_1*pi_oil_{t-1} + beta_imp*pi_import_{t-1} + eps_t",
        observable_variables=["pi_cpi", "pi_core_cpi", "pi_oil", "pi_import", "neer_depr", "global_oil_prod_shock"],
        latent_variables=["U_global_demand", "OPEC_geopolitical_supply_shock"],
        measurement_assumptions=[
            "Brent crude oil (MCOILBRENTEU) and BEA import deflator measure marginal energy/import costs accurately.",
            "Headline CPI includes direct energy share (~7-8%); Core CPI isolates second-round indirect pass-through.",
        ],
        potential_confounders=[
            "Global aggregate demand shocks (Kilian 2009) simultaneously raising global oil prices AND domestic inflation.",
            "Exchange-rate depreciation driven by domestic monetary policy / fiscal risk.",
        ],
        mediating_variables=["ppi_energy", "transport_costs", "household_expectations (MICH)", "core_cpi_second_round"],
        colliders=["central_bank_policy_rate_t (responds to inflation and output)"],
        feedback_relationships=[
            "Global demand -> oil prices AND domestic inflation (confounding).",
            "For large economies (US), domestic demand shocks can move global oil prices (reverse causality).",
        ],
        temporal_ordering="External oil supply disruption at t -> spot Brent jump at t -> headline CPI at t..t+1 -> core CPI at t+1..t+4.",
        institutional_prerequisites=["Open or energy-importing economy with market pass-through (absence of full fuel price freezes)"],
        requires_sovereign_fiat=False,
        interventions=[
            "External geopolitical/OPEC oil-supply disruption (Kilian 2009 / Baumeister-Hamilton 2019 / Känzig 2021 OPEC announcement shock)",
            "External fuel excise tax change",
        ],
        exclusion_restrictions=[
            "External OPEC/geopolitical oil supply shock Z_oil affects domestic CPI ONLY through energy/import prices (not via domestic fiscal/demand channels except through the energy shock itself).",
        ],
        identification_assumptions=[
            "External oil-supply instrument Z_oil is orthogonal to domestic US demand shocks conditional on pre-shock macro controls.",
            "For plain observational OLS without Z_oil, oil prices are partially confounded by global demand.",
        ],
        testable_implications=[
            "Strong first stage: Z_oil raises Brent oil prices significantly (F >= 10).",
            "Immediate impact on Headline CPI at h=0..1, followed by smaller/delayed response in Core CPI and real activity contraction (distinguishing supply from global demand!).",
            "Fails lead placebo: future oil-supply shocks Z_{t+2} do not predict current CPI pi_t.",
            "Negative control: supply shock should NOT boost domestic industrial production on impact (unlike a global demand shock).",
        ],
        untestable_assumptions=[
            "OPEC supply announcements / geopolitical production drops do not simultaneously carry non-energy global demand news orthogonal to controls.",
        ],
        alternative_explanations=[
            "Global aggregate demand boom raising both oil prices and domestic inflation simultaneously.",
            "Domestic monetary expansion weakening the currency and raising import prices.",
        ],
        scope_conditions=["Pass-through magnitude depends on energy intensity, fuel subsidies, and monetary anchoring."],
        primary_driver_col="pi_oil",
        default_graph=CausalGraphSpec(
            name="M3_Energy_Supply",
            treatment="pi_oil",
            outcome="pi",
            observed_nodes=["Z_oil_supply", "pi_oil", "pi_l", "pi", "indpro"],
            unobserved_nodes=["U_global_demand"],
            directed_edges=[
                ("Z_oil_supply", "pi_oil"),
                ("U_global_demand", "pi_oil"),
                ("U_global_demand", "pi"),
                ("U_global_demand", "indpro"),
                ("pi_oil", "pi"),
                ("pi_oil", "indpro"),
                ("pi_l", "pi"),
            ],
            instruments=["Z_oil_supply"],
            mediators=[],
            colliders=[],
            feedback_pairs=[],
        ),
    ),
    "M4_WAGE_CONFLICT": IdentificationMechanismSpec(
        id="M4_WAGE_CONFLICT",
        name="Wage-Price Interaction & Distributional Conflict",
        family="CONFLICT",
        hypothesized_causal_mechanism=(
            "Exogenous increases in nominal wages / unit labor costs above productivity growth compress "
            "firm profit margins, causing firms to pass higher labor costs into prices."
        ),
        mathematical_representation="pi_t = c + rho*pi_{t-1} + lam_w*(pi_w_{t-1} - g_prod) + theta_f*omega_gap_{t-1} + eps_t",
        observable_variables=["pi_cpi", "pi_wage_ulc", "pi_wage_ahe", "labor_share_gap"],
        latent_variables=["target_wage_share omega_w", "target_markup mu*", "U_cost_or_demand_shock"],
        measurement_assumptions=[
            "ULCNFB adjusts for productivity; AHETPI suffers severe compositional bias (e.g., 2020Q2 low-wage job losses).",
            "Cross-country wage data are missing for CAN and EA (must be flagged MEASUREMENT_INADEQUATE / MECHANISM_NOT_TESTED, not rejected!).",
        ],
        potential_confounders=[
            "Common unobserved demand or cost shocks driving both nominal wages and prices (M4 blind world F1!).",
            "Expected inflation simultaneously incorporated into both wage contracts and firm price setting.",
        ],
        mediating_variables=["unit_labor_cost_growth", "profit_margins"],
        colliders=["real_wage_change (pi_w - pi)"],
        feedback_relationships=[
            "Classic wage-price spiral: pi_w -> pi -> pi_w (bidirectional reverse causality!).",
        ],
        temporal_ordering="Exogenous wage-bargaining / statutory wage shock at t-1 -> firm marginal cost -> pi_t.",
        institutional_prerequisites=["Collective or decentralized nominal wage bargaining and markup pricing"],
        requires_sovereign_fiat=False,
        interventions=[
            "Statutory minimum-wage hikes, public-sector wage agreements, or payroll-tax wedges (do(pi_w))",
        ],
        exclusion_restrictions=[
            "Wage-setting institutional shock affects prices ONLY through labor costs, not through simultaneous demand or supply shocks.",
        ],
        identification_assumptions=[
            "Requires exogenous wage-cost shifter Z_w or multi-environment intervention breaking U -> (pi_w, pi) and pi -> pi_w feedback.",
            "Observational predictive correlation between wages and inflation is NOT causally identified (blind world F1).",
        ],
        testable_implications=[
            "Under wage-push intervention do(pi_w), prices rise with invariant pass-through lam_w while in a confounded proxy world prices do not move.",
            "Lead test: future wage growth pi_w_{t+1} should not predict pi_t once lagged prices are controlled unless reverse causality/common shock is present.",
        ],
        untestable_assumptions=[
            "Absence of unobserved productivity/demand shifts coinciding with wage-setting reforms.",
        ],
        alternative_explanations=[
            "Common demand shock lifting both wages and prices without independent wage-push causation.",
            "Price-to-wage catch-up (reverse causality: inflation causes wage growth).",
        ],
        scope_conditions=["Requires non-missing, composition-adjusted wage series (ULC or ECI)."],
        primary_driver_col="pi_wage_ulc",
        default_graph=CausalGraphSpec(
            name="M4_Wage_Conflict",
            treatment="pi_wage_l",
            outcome="pi",
            observed_nodes=["pi_l", "pi_wage_l", "pi"],
            unobserved_nodes=["U_demand_cost"],
            directed_edges=[
                ("pi_l", "pi"),
                ("pi_l", "pi_wage_l"),
                ("pi_wage_l", "pi"),
                ("U_demand_cost", "pi_wage_l"),
                ("U_demand_cost", "pi"),
            ],
            mediators=[],
            colliders=[],
            feedback_pairs=[("pi", "pi_wage_l")],
        ),
    ),
    "M5_EXPECTATIONS_ANCHORED": IdentificationMechanismSpec(
        id="M5_EXPECTATIONS_ANCHORED",
        name="Inflation Expectations Channel (Survey / Professional / Market)",
        family="EXPECTATIONS",
        hypothesized_causal_mechanism=(
            "Forward-looking price and wage setters set current prices partly based on their subjective "
            "expectation of future inflation; exogenous shifts in expectations directly shift realized inflation."
        ),
        mathematical_representation="pi_t = c + psi*pi_e_{t-1} + (1 - psi)*pi_{t-1} + eps_t",
        observable_variables=["pi_cpi", "pi_exp_spf_4q", "pi_exp_mich_4q", "t5yifr"],
        latent_variables=["true_firm_price_setter_expectations", "U_news_about_future_shocks"],
        measurement_assumptions=[
            "NEVER use hard-coded adaptive shrinkage (0.60/0.15/0.25 toward 2%) as a measured expectations variable (fixes M4 C6).",
            "Align survey forecast horizon with target horizon (MICH is 12-month / 4Q ahead, NOT 1Q ahead!).",
            "Distinguish professional forecasts (SPF) from household surveys (MICH, gas-price sensitive) and TIPS breakevens (liquidity premia).",
        ],
        potential_confounders=[
            "Rational/informed foresight: survey forecasters observe leading news U_news about upcoming inflation shocks (energy, supply, demand) without expectations *causing* the inflation!",
            "Gasoline/energy prices moving MICH household expectations and headline CPI simultaneously.",
        ],
        mediating_variables=["wage_contract_indexation", "menu_price_revisions"],
        colliders=["ex_post_forecast_error (pi_t - pi_e_{t-1})"],
        feedback_relationships=["Realized inflation pi_t updates future expectations pi_e_{t+1} (de-anchoring loop)."],
        temporal_ordering="Exogenous expectations shift (e.g., central bank communication/target change) at t-1 -> price setting at t.",
        institutional_prerequisites=["Forward-looking price setting; observable survey or market expectation measures"],
        requires_sovereign_fiat=False,
        interventions=[
            "Information-provision experiments (Coibion-Gorodnichenko style randomized treatment) or credible central bank target announcements (do(pi_e)).",
        ],
        exclusion_restrictions=[
            "Expectations instrument Z_exp shifts subjective expectations without conveying real supply/demand fundamentals.",
        ],
        identification_assumptions=[
            "Observational forecast power of SPF/MICH does NOT distinguish causal expectation pass-through from superior forecasting of unobserved shocks U_news!",
            "Causal identification requires an expectations shifter orthogonal to real fundamentals.",
        ],
        testable_implications=[
            "Under an exogenous expectations shift, realized inflation moves proportionally to psi even controlling for oil, slack, and fiscal variables.",
            "Survey expectations move BEFORE realized inflation following credible policy regime announcements.",
        ],
        untestable_assumptions=[
            "Survey respondent expectations match firm price-setter expectations.",
            "Communication shock does not simultaneously signal hidden central-bank private information about demand (Fed information effect).",
        ],
        alternative_explanations=[
            "Forecasters simply predict upcoming inflation accurately (predictive association without causal expectations channel).",
            "Gasoline price salience driving both MICH and headline CPI.",
        ],
        scope_conditions=["Horizon alignment mandatory: 4Q survey expectations evaluated on 4Q cumulative inflation."],
        primary_driver_col="pi_exp_survey",
        default_graph=CausalGraphSpec(
            name="M5_Expectations",
            treatment="pi_e_l",
            outcome="pi",
            observed_nodes=["pi_l", "pi_e_l", "pi", "pi_oil"],
            unobserved_nodes=["U_news"],
            directed_edges=[
                ("pi_l", "pi"),
                ("pi_l", "pi_e_l"),
                ("pi_e_l", "pi"),
                ("pi_oil", "pi_e_l"),
                ("pi_oil", "pi"),
                ("U_news", "pi_e_l"),
                ("U_news", "pi"),
            ],
            mediators=[],
            colliders=[],
            feedback_pairs=[("pi", "pi_e_l")],
        ),
    ),
    "M6_FISCAL_TRANSFER_DEMAND": IdentificationMechanismSpec(
        id="M6_FISCAL_TRANSFER_DEMAND",
        name="Fiscal Transfer & Disposable-Income Demand Channel (SFC / Keynesian / MMT)",
        family="FISCAL_DEMAND",
        hypothesized_causal_mechanism=(
            "Direct fiscal transfers to households and net government spending raise private disposable "
            "income and aggregate spending; inflation rises INDIRECTLY if and when demand pushes against capacity."
        ),
        mathematical_representation=(
            "slack_t = rho_s*slack_{t-1} + phi_tr*transfers_gdp_{t-1} + eps_s; "
            "pi_t = c + rho*pi_{t-1} + kappa*slack_{t-1} + kappa_nl*max(0, slack_{t-1})^2 + eps_pi"
        ),
        observable_variables=["gov_transfers_gdp", "gov_purchases_gdp", "primary_deficit_gdp", "cap_util_gap", "u_gap", "pi_cpi"],
        latent_variables=["household_MPC", "U_recession_or_pandemic_shock"],
        measurement_assumptions=[
            "MUST separate household transfers (BEA A084RC1Q027SBEA) from aggregate primary deficits and interest outlays.",
            "NEVER use debt-implied primary surplus from market-value debt + same-quarter CPI (fixes M4 cross-country leak!).",
        ],
        potential_confounders=[
            "Counter-cyclical automatic stabilizers: recessions/pandemics (U) simultaneously trigger huge fiscal transfers AND move inflation/supply (M4 blind world F2!).",
            "Concurrent monetary easing during fiscal crises.",
        ],
        mediating_variables=["household_disposable_income", "personal_consumption_expenditure", "capacity_utilization (slack)"],
        colliders=["ex_post_debt_to_gdp_t (eroded by inflation pi_t)"],
        feedback_relationships=[
            "Automatic stabilizers: slack_t -> primary_surplus_t -> slack_{t+1} (endogenous fiscal feedback).",
        ],
        temporal_ordering="Exogenous transfer / spending legislation at t-1 -> disposable income & consumption -> capacity tightness -> inflation (2-6Q).",
        institutional_prerequisites=["Non-Ricardian households (MPC > 0); cash-flow fiscal measurement"],
        requires_sovereign_fiat=False,
        interventions=[
            "Dated legislative fiscal shocks (e.g., military spending news Ramey 2011, randomized/staggered stimulus check disbursement Parker et al. 2013, do(transfers)).",
        ],
        exclusion_restrictions=[
            "Fiscal demand shock affects inflation strictly through real demand/capacity mediation (distinguishing M6 from direct M7 FTPL valuation!).",
        ],
        identification_assumptions=[
            "Requires exogenous fiscal variation (narrative military/legislative shock, CBO forecast revision, or controlled intervention) breaking counter-cyclical confounding.",
            "Must beat timing placebos (4Q/8Q shifts) to establish mechanism timing rather than episode correlation.",
        ],
        testable_implications=[
            "Intervening on transfers raises consumption and capacity utilization FIRST, and raises inflation MORE when capacity is tight (state-dependence).",
            "Timing specificity: actual transfer timing beats 4-quarter shifted placebo.",
            "Unlike FTPL (M7), fully tax-backed or balanced-budget transfers to high-MPC households still move demand.",
        ],
        untestable_assumptions=[
            "Absence of simultaneous unobserved supply-chain shocks aligned with transfer timing.",
        ],
        alternative_explanations=[
            "Common pandemic/recession shock causing both transfers and supply-driven inflation (M4 blind F2).",
            "FTPL unbacked fiscal valuation moving prices directly without capacity mediation (M7).",
        ],
        scope_conditions=["Effect on inflation depends on initial capacity slack; effect on spending depends on household MPC."],
        primary_driver_col="gov_transfers_gdp",
        default_graph=CausalGraphSpec(
            name="M6_Fiscal_Transfer_Demand",
            treatment="gov_transfers_l",
            outcome="pi",
            observed_nodes=["pi_l", "gov_transfers_l", "slack_l", "pi"],
            unobserved_nodes=["U_crisis_shock"],
            directed_edges=[
                ("pi_l", "pi"),
                ("gov_transfers_l", "slack_l"),
                ("slack_l", "pi"),
                ("U_crisis_shock", "gov_transfers_l"),
                ("U_crisis_shock", "slack_l"),
                ("U_crisis_shock", "pi"),
            ],
            mediators=["slack_l"],
            colliders=[],
            feedback_pairs=[("slack_l", "gov_transfers_l")],
        ),
    ),
    "M7_FISCAL_VALUATION_FTPL": IdentificationMechanismSpec(
        id="M7_FISCAL_VALUATION_FTPL",
        name="Fiscal Backing & Debt Valuation Channel (FTPL)",
        family="FISCAL_VALUATION",
        hypothesized_causal_mechanism=(
            "Under an active fiscal / passive monetary regime in a sovereign fiat issuer, a drop in "
            "expected present-value future primary surpluses relative to nominal debt held by the public "
            "directly raises the equilibrium price level (and lowers long-term bond prices) to restore "
            "the intertemporal government valuation equation."
        ),
        mathematical_representation="B_{t-1} / P_t = E_t[sum_{j>=0} beta^j s_{t+j}];  Delta_pi_t = phi_ftpl * unbacked_fiscal_news_t",
        observable_variables=["debt_public_gdp (FYGFDPUN)", "primary_surplus_gdp", "yield_10y", "t5yifr", "pi_cpi"],
        latent_variables=["expected_PV_future_primary_surpluses E_t[PV(s)]", "fiscal_monetary_regime_indicator", "U_crisis_shock"],
        measurement_assumptions=[
            "MUST use debt held by the public (FYGFDPUN) or market-value debt, NOT gross debt including intragovernmental trust funds (GFDEGDQ188S).",
            "Expected future surpluses E_t[PV(s)] are fundamentally latent; lagged realized deficits are an imperfect proxy unless paired with CBO baseline revisions or legislative fiscal news.",
            "NEVER apply sovereign-fiat FTPL valuation directly to Euro Area aggregate (monetary union without single treasury).",
        ],
        potential_confounders=[
            "Unobserved crisis/war/pandemic shocks causing both large deficits and supply-driven inflation (M4 blind F2 — falsely triggered 7/8!).",
            "Direct Keynesian/MMT aggregate demand effect of deficits (M6) operating through capacity.",
            "Observational equivalence between active-fiscal and passive-fiscal equilibria along a single historical path (proven in Lean M1/M2 active_passive_same_path!).",
        ],
        mediating_variables=["long_term_bond_yields (yield_10y)", "inflation_expectations (t5yifr / SPF)"],
        colliders=["ex_post_real_debt_ratio (B/P)"],
        feedback_relationships=["Inflation erodes real debt ratio B/P and raises nominal interest outlays via Fisher/Taylor channels."],
        temporal_ordering="Unbacked fiscal news at t -> immediate jump in inflation expectations & long yields -> price level adjustment.",
        institutional_prerequisites=[
            "Sovereign fiat currency issuer borrowing in nominal own-currency debt",
            "Active fiscal / passive monetary policy regime (non-Ricardian fiscal backing)",
        ],
        requires_sovereign_fiat=True,
        interventions=[
            "Exogenous unbacked fiscal news shock (e.g., unfunded legislative expansion / CBO surplus revision) holding monetary rule fixed",
            "Cross-regime comparison (sovereign fiat issuer vs currency-union member without fiscal backing)",
        ],
        exclusion_restrictions=[
            "Unbacked fiscal news shifts expected future surpluses E_t[PV(s)] without shifting current productive capacity or energy supply.",
        ],
        identification_assumptions=[
            "Observational deficit-inflation correlation in ONE episode is fundamentally UNIDENTIFIED (observational equivalence + confounding).",
            "Distinctive FTPL identification requires: (1) failure of timing placebos, (2) joint movement of long yields/breakevens and inflation on dated unbacked fiscal news, and (3) separation from M6 demand mediation.",
        ],
        testable_implications=[
            "Fails 4Q/8Q timing placebos (unlike M4's US M7 proxy which survived the 4Q placebo!).",
            "Distinctive FTPL implication: unbacked fiscal news lowers long bond prices (raises 10Y yields) and raises inflation breakevens TOGETHER even before capacity tightens.",
            "Sovereign-fiat vs monetary-union asymmetry (in EA, unbacked national deficits show sovereign default spreads rather than EA-wide valuation inflation).",
        ],
        untestable_assumptions=[
            "Agents' subjective expectations of surpluses 10–30 years ahead match econometrician's fiscal news measure.",
            "Regime belief (active vs passive) is stationary across the test window.",
        ],
        alternative_explanations=[
            "Keynesian/MMT disposable-income demand channel (M6) acting through tight capacity.",
            "Common crisis shock causing deficits and supply inflation simultaneously (blind F2).",
            "Passive-fiscal equilibrium with exogenous expectation shift (observational equivalence).",
        ],
        scope_conditions=["Sovereign nominal debt issuers only; requires nominal debt with positive maturity."],
        primary_driver_col="unfunded_fiscal_proxy",
        default_graph=CausalGraphSpec(
            name="M7_Fiscal_Valuation_FTPL",
            treatment="unfunded_fiscal_l",
            outcome="pi",
            observed_nodes=["pi_l", "unfunded_fiscal_l", "yield_10y", "slack_l", "pi"],
            unobserved_nodes=["U_crisis_shock", "L_expected_PV_surplus"],
            directed_edges=[
                ("pi_l", "pi"),
                ("unfunded_fiscal_l", "L_expected_PV_surplus"),
                ("L_expected_PV_surplus", "pi"),
                ("L_expected_PV_surplus", "yield_10y"),
                ("unfunded_fiscal_l", "slack_l"),
                ("slack_l", "pi"),
                ("U_crisis_shock", "unfunded_fiscal_l"),
                ("U_crisis_shock", "pi"),
            ],
            mediators=["L_expected_PV_surplus", "slack_l"],
            colliders=[],
            feedback_pairs=[("pi", "unfunded_fiscal_l")],
        ),
    ),
    "M8_MONETARY_CREDIT": IdentificationMechanismSpec(
        id="M8_MONETARY_CREDIT",
        name="Monetary Policy Transmission & Credit Channel",
        family="MONETARY_CREDIT",
        hypothesized_causal_mechanism=(
            "An exogenous increase in the policy interest rate raises real borrowing costs and tightens "
            "credit conditions, reducing aggregate demand (slack) and lowering inflation with a lag."
        ),
        mathematical_representation="slack_t = rho_s*slack_{t-1} - sigma_r*(i_{t-1} - pi_e_{t-1} - r*) + eps_s;  pi_t = ... + kappa*slack_{t-1}",
        observable_variables=["policy_rate", "yield_10y", "priv_credit_gdp", "u_gap", "pi_cpi"],
        latent_variables=["natural_rate r*", "central_bank_inflation_forecast U_cb_info"],
        measurement_assumptions=[
            "Policy rate is censored at the effective lower bound (ZLB); shadow stance / 2Y Treasury captures QE/forward guidance better.",
        ],
        potential_confounders=[
            "Endogenous Taylor-rule response: central bank raises i_t IN ANTICIPATION of rising inflation U_cb_info, creating the classic Sims 'price puzzle' (positive observational correlation between i_t and future pi_t!).",
            "Common demand booms raising both interest rates and inflation.",
        ],
        mediating_variables=["real_interest_rate", "private_credit_growth", "aggregate_demand_slack", "inflation_expectations"],
        colliders=["ex_post_real_rate (i_t - pi_{t+1})"],
        feedback_relationships=[
            "Simultaneous two-way feedback: pi_t -> i_t (Taylor rule, positive) AND i_t -> pi_{t+h} (monetary transmission, negative)!",
        ],
        temporal_ordering="Exogenous monetary surprise at t -> financial conditions (t) -> real activity/slack (t+1..t+4) -> inflation (t+2..t+8).",
        institutional_prerequisites=["Active interest-rate-setting central bank off the ZLB; credit-sensitive private sector"],
        requires_sovereign_fiat=False,
        interventions=[
            "High-frequency FOMC monetary policy surprises (Gertler-Karadi 2015 / Nakamura-Steinsson 2018 / Bauer-Swanson 2023) or Romer-Romer (2004) narrative shocks (do(i_t)).",
        ],
        exclusion_restrictions=[
            "High-frequency rate surprise in a 30-minute FOMC window reflects pure monetary policy news, not concurrent macro shocks or Fed private information.",
        ],
        identification_assumptions=[
            "Observational regression of inflation on interest rates is SEVERELY confounded by reverse causality (Taylor rule).",
            "Causal identification requires an exogenous monetary policy instrument Z_mon or controlled intervention do(i_t).",
        ],
        testable_implications=[
            "Under exogenous monetary tightening do(i_t), slack and inflation decline (negative sign), overturning the observational positive correlation (price puzzle).",
            "In a pure reverse-causality world (Taylor rule only, sigma_r=0), exogenous monetary intervention produces zero inflation response.",
        ],
        untestable_assumptions=[
            "No 'Fed information effect' confounding FOMC surprises with private central-bank news about demand.",
        ],
        alternative_explanations=[
            "Pure Taylor-rule reverse causality (inflation causes interest rates, not vice versa).",
            "Neo-Fisherian channel (persistently higher nominal rates eventually raise inflation expectations).",
        ],
        scope_conditions=["Away from binding ZLB; transmission lags 2-8 quarters."],
        primary_driver_col="policy_rate",
        default_graph=CausalGraphSpec(
            name="M8_Monetary_Policy",
            treatment="policy_rate_l",
            outcome="pi",
            observed_nodes=["pi_l", "policy_rate_l", "slack_l", "pi", "Z_mon_shock"],
            unobserved_nodes=["U_infl_forecast"],
            directed_edges=[
                ("Z_mon_shock", "policy_rate_l"),
                ("pi_l", "policy_rate_l"),
                ("pi_l", "pi"),
                ("U_infl_forecast", "policy_rate_l"),
                ("U_infl_forecast", "pi"),
                ("policy_rate_l", "slack_l"),
                ("slack_l", "pi"),
            ],
            instruments=["Z_mon_shock"],
            mediators=["slack_l"],
            colliders=[],
            feedback_pairs=[("pi", "policy_rate_l")],
        ),
    ),
}


# ---------------------------------------------------------------------------
# Economic Language Disambiguation Catalog (Milestone 5 §17)
# ---------------------------------------------------------------------------

DISAMBIGUATED_FISCAL_INFLATION_QUESTIONS: List[CausalEstimandSpec] = [
    CausalEstimandSpec(
        estimand_id="Q_FISC_01_FORECAST",
        informal_question="Does government spending cause inflation?",
        precise_question="Does lagged primary fiscal deficit improve out-of-sample forecasts of US CPI inflation over 1-4Q?",
        estimand_type="forecasting",
        treatment_concept="Observed aggregate primary fiscal deficit",
        treatment_operational_var="primary_deficit_gdp_{t-1}",
        outcome_concept="Headline CPI inflation",
        outcome_operational_var="pi_cpi_{t..t+3}",
        intervention_definition="NONE (purely observational conditional expectation E[pi_{t+h} | I_t]).",
        conditioning_or_state_set=["pi_cpi_{t-1}", "u_gap_{t-1}", "pi_oil_{t-1}"],
        horizon_quarters="1-4Q",
        aggregation_level="Aggregate US macro",
        institutional_boundary="US federal government (sovereign fiat)",
        counterfactual_baseline="Forecast without fiscal variable (AR / Phillips curve benchmark)",
        minimum_identifying_evidence="Strictly out-of-sample forecast loss test (DM/CW) with multiple-testing control; establishes PREDICTION ONLY, never causation.",
        school_affiliations=["Empirical forecasting (school-neutral)"],
    ),
    CausalEstimandSpec(
        estimand_id="Q_FISC_02_UNEXPECTED_SPENDING_TOTAL",
        informal_question="Does government spending cause inflation?",
        precise_question="What is the total causal impulse response of CPI inflation to an exogenous unexpected +1% of GDP increase in government purchases?",
        estimand_type="total_causal_effect",
        treatment_concept="Unexpected exogenous government purchases shock",
        treatment_operational_var="Z_gov_purchases_shock_t (Ramey military / Blanchard-Perotti SVAR / CBO news)",
        outcome_concept="Headline & Core CPI inflation",
        outcome_operational_var="pi_cpi_{t+h}",
        intervention_definition="do(G_purchases_t = G_t + 1% GDP) holding monetary rule endogenous, financed by standard debt issuance.",
        conditioning_or_state_set=["pre-shock macro lags (pi, GDP, i, debt)"],
        horizon_quarters="0-12Q",
        aggregation_level="Aggregate US macro",
        institutional_boundary="US sovereign fiat, post-1980 inflation-targeting Fed",
        counterfactual_baseline="No unexpected government spending shock (Z_t = 0)",
        minimum_identifying_evidence="Valid external spending shock IV (F >= 10, exclusion restriction) or controlled intervention; local projection LP-IV.",
        school_affiliations=["New Keynesian", "Mainstream empirical macro"],
    ),
    CausalEstimandSpec(
        estimand_id="Q_FISC_03_NOMINAL_DEMAND_STEP",
        informal_question="Does government spending cause inflation?",
        precise_question="Does an exogenous fiscal expansion increase nominal aggregate spending (nominal GDP / PCE) on impact?",
        estimand_type="direct_mechanism_effect",
        treatment_concept="Exogenous fiscal expenditure or transfer injection",
        treatment_operational_var="Z_fiscal_t",
        outcome_concept="Nominal aggregate demand (nominal GDP / nominal PCE growth)",
        outcome_operational_var="nom_gdp_g_{t+h}",
        intervention_definition="do(fiscal_outlay_t = +1% GDP) via exogenous legislative or timing variation.",
        conditioning_or_state_set=["pre-shock macro state"],
        horizon_quarters="0-4Q",
        aggregation_level="Aggregate macro / household sector",
        institutional_boundary="Monetary economy with non-Ricardian households (MPC > 0)",
        counterfactual_baseline="Zero net fiscal injection",
        minimum_identifying_evidence="Exogenous fiscal shock or staggered transfer disbursement; note that raising nominal demand does NOT automatically imply price inflation if real output expands!",
        school_affiliations=["Keynesian", "MMT", "SFC", "HANK"],
    ),
    CausalEstimandSpec(
        estimand_id="Q_FISC_04_CAPACITY_INTERACTION",
        informal_question="Does government spending cause inflation?",
        precise_question="Does an exogenous demand/fiscal expansion raise prices MORE when physical capacity is tight (cap_util_gap > 0) than when the economy has slack?",
        estimand_type="state_dependent_effect",
        treatment_concept="Interaction of exogenous fiscal demand shock with pre-existing capacity utilization",
        treatment_operational_var="Z_fiscal_t * I(cap_util_gap_{t-1} > 0)",
        outcome_concept="Price inflation vs real output growth split (Delta P / Delta Y)",
        outcome_operational_var="pi_cpi_{t+h} and real_gdp_g_{t+h}",
        intervention_definition="Compare do(G_t = +1% GDP) in tight-capacity state S=1 vs slack state S=0.",
        conditioning_or_state_set=["pre-shock capacity regime S_{t-1}", "oil/supply controls"],
        horizon_quarters="1-8Q",
        aggregation_level="Aggregate or sectoral bottleneck industries",
        institutional_boundary="Real resource / physical capacity constrained production economy",
        counterfactual_baseline="Same fiscal shock under slack capacity (S=0)",
        minimum_identifying_evidence="Exogenous fiscal shock variation across BOTH tight and slack regimes, testing state-dependent local projections (Auerbach-Gorodnichenko style).",
        school_affiliations=["MMT (reverse-L capacity constraint)", "Nonlinear Keynesian Phillips curve"],
    ),
    CausalEstimandSpec(
        estimand_id="Q_FISC_05_FTPL_REGIME_VALUATION",
        informal_question="Does government spending cause inflation?",
        precise_question="Holding current real slack and monetary policy fixed, does an unbacked shift in expected future primary surpluses determine the current price level and long-bond yields?",
        estimand_type="regime_expectation_effect",
        treatment_concept="Expected present value of future primary surpluses relative to nominal debt held by public (active fiscal regime news)",
        treatment_operational_var="Delta E_t[PV(s)] (CBO long-run surplus revision / unbacked fiscal event, debt held by public FYGFDPUN)",
        outcome_concept="Simultaneous price level / breakeven inflation jump and long-bond yield rise",
        outcome_operational_var="(pi_cpi_{t+h}, t5yifr_t, yield_10y_t)",
        intervention_definition="do(E_t[PV(s)] drops by 1% GDP without matching future tax backing), holding monetary rule passive.",
        conditioning_or_state_set=["current slack", "oil shocks", "debt maturity structure"],
        horizon_quarters="0-8Q (expectation & bond impact immediate; price level adjustment 1-8Q)",
        aggregation_level="Sovereign fiscal-monetary regime",
        institutional_boundary="STRICTLY sovereign fiat currency issuer with nominal own-currency debt (excludes Euro Area member treasuries!)",
        counterfactual_baseline="Identical current deficit backed by credible future primary surpluses (Ricardian / passive fiscal regime)",
        minimum_identifying_evidence="Dated unbacked vs backed fiscal news events + joint response of long yields, breakevens, and inflation + failure of timing placebos; UNIDENTIFIABLE from historical deficits alone!",
        school_affiliations=["FTPL (Cochrane, Sims, Leeper)"],
    ),
    CausalEstimandSpec(
        estimand_id="Q_FISC_06_HOUSEHOLD_TRANSFER_MICRO",
        informal_question="Does government spending cause inflation?",
        precise_question="Does a direct lump-sum fiscal transfer to households (e.g., stimulus check) increase household expenditure?",
        estimand_type="direct_mechanism_effect",
        treatment_concept="Direct household cash transfer (disaggregated from government purchases & interest)",
        treatment_operational_var="household_transfers_t (NIPA A084RC1Q027SBEA or micro staggered rebate timing)",
        outcome_concept="Household personal consumption expenditure (PCE)",
        outcome_operational_var="pce_real_g_{t+h}",
        intervention_definition="do(Transfer_i,t = +$1) exploiting randomized/staggered disbursement timing or cross-household eligibility.",
        conditioning_or_state_set=["household liquidity / income quintile", "pre-transfer spending trend"],
        horizon_quarters="0-2Q",
        aggregation_level="Household / sectoral consumption (micro-to-macro bridge requires general equilibrium!)",
        institutional_boundary="Direct fiscal transfer payments to private sector",
        counterfactual_baseline="Household receiving transfer in a later disbursement wave (or zero transfer)",
        minimum_identifying_evidence="Staggered disbursement DiD / natural experiment (Parker et al. 2013); establishes MPC on household spending, NOT automatically aggregate inflation!",
        school_affiliations=["HANK", "SFC", "Keynesian / MMT"],
    ),
    CausalEstimandSpec(
        estimand_id="Q_FISC_07_EPISODE_COUNTERFACTUAL",
        informal_question="Does government spending cause inflation?",
        precise_question="Would US 2021-2022 inflation have been lower under a specified counterfactual fiscal path (e.g., no 2021 ARP package) holding energy shocks and Fed policy rule fixed?",
        estimand_type="counterfactual_episode",
        treatment_concept="Historical policy package counterfactual (ARP = 0 vs realized ARP)",
        treatment_operational_var="counterfactual_primary_deficit_2021Q1_Q4",
        outcome_concept="2021Q2-2022Q4 cumulative CPI inflation",
        outcome_operational_var="pi_cpi_2021Q2_2022Q4_counterfactual",
        intervention_definition="Pearl Level-3 counterfactual Y_{ARP=0}(u_{2021-2022}) via Abduction-Action-Prediction.",
        conditioning_or_state_set=["realized 2021-2022 energy, supply-chain, and reopening shocks u_{2021-2022}"],
        horizon_quarters="2021Q2-2022Q4 (7Q episode)",
        aggregation_level="Single historical US episode (N_episodes = 1)",
        institutional_boundary="US pandemic reopening economy with ZLB Fed and global supply bottlenecks",
        counterfactual_baseline="Realized 2021-2022 historical inflation path",
        minimum_identifying_evidence="Requires FULLY identified structural model (both M6 demand-capacity and M7 expectation channels + structural invariance under Lucas critique); highest rung of causal hierarchy.",
        school_affiliations=["Policy evaluation (MMT vs FTPL vs NK dispute)"],
    ),
]


def compare_estimands(id_a: str, id_b: str) -> dict:
    """Explicitly diagnose why two informal questions mapped to different CausalEstimandSpecs
    are NOT interchangeable and cannot be answered by the same empirical test."""
    by_id = {q.estimand_id: q for q in DISAMBIGUATED_FISCAL_INFLATION_QUESTIONS}
    qa, qb = by_id[id_a], by_id[id_b]
    diffs = {}
    for fld in (
        "estimand_type",
        "treatment_operational_var",
        "outcome_operational_var",
        "intervention_definition",
        "horizon_quarters",
        "aggregation_level",
        "institutional_boundary",
        "counterfactual_baseline",
    ):
        va, vb = getattr(qa, fld), getattr(qb, fld)
        if va != vb:
            diffs[fld] = {"A": va, "B": vb}
    return {
        "estimand_a": id_a,
        "estimand_b": id_b,
        "interchangeable": len(diffs) == 0,
        "shared_informal_question": qa.informal_question == qb.informal_question,
        "structural_divergences": diffs,
        "epistemic_warning": (
            "These two questions share informal language ('Does government spending cause inflation?') "
            f"but differ on {len(diffs)} formal dimensions ({', '.join(diffs.keys())}). "
            "Empirical evidence answering one CANNOT be automatically transferred to the other."
        ) if diffs else "Estimands are formally identical.",
    }
