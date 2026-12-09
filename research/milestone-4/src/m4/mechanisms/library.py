"""Composable quantitative mechanism library for Milestone 4 (8 core mechanisms).

Every mechanism separates:
  - Accounting identities (enforced by the shared substrate, never behavioral)
  - Behavioral / policy equations (contributed by mechanisms)
  - Parameter sign/domain restrictions & dimensional units
  - Institutional prerequisites & latent constructs
  - Observable implications & falsifiers
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Dict, List, Tuple


@dataclass(frozen=True)
class ParameterSpec:
    name: str
    lower: float
    upper: float
    default: float
    unit: str
    description: str


@dataclass(frozen=True)
class MechanismSpec:
    id: str
    name: str
    slot: str
    mathematical_representation: str
    required_inputs: List[str]
    outputs: List[str]
    state_variables: List[str]
    parameters: List[ParameterSpec]
    time_horizon: str
    institutional_prerequisites: List[str]
    requires_sovereign_fiat: bool
    accounting_implications: str
    behavioral_assumptions: str
    observable_implications: str
    latent_quantities: List[str]
    potential_falsifiers: str
    supporting_literature: List[str]
    known_limitations: str


# Shared accounting substrate (present in EVERY structural model; never optional)
SHARED_ACCOUNTING_SUBSTRATE = {
    "gov_debt_law_of_motion": {
        "equation": "b_t = ((1 + i_eff_{t-1}/400) / ((1 + g_t/400) * (1 + pi_t/400))) * b_{t-1} - s_prim_t / 4",
        "kind": "accounting_identity",
        "unit": "% GDP",
        "denominator_guard": "(1 + g_t/400) * (1 + pi_t/400) > 0",
        "note": "Exact quarterly stock-flow government debt ratio law of motion; inflation automatically erodes real debt/GDP.",
    },
    "fiscal_balance_decomposition": {
        "equation": "s_total_t = s_prim_t - (i_eff_{t-1} / 100) * b_{t-1}",
        "kind": "accounting_identity",
        "unit": "% GDP/yr",
        "note": "Exact separation of primary fiscal balance from nominal debt interest outlays.",
    },
    "nominal_gdp_identity": {
        "equation": "g_nom_t = g_t + pi_t",
        "kind": "accounting_identity",
        "unit": "%/yr",
        "note": "Nominal GDP growth decomposes into real output growth plus price inflation.",
    },
    "okun_activity_bridge": {
        "equation": "u_t - u_{t-1} = -theta_u * (g_t - g_bar)",
        "kind": "behavioral_bridge",
        "unit": "pp",
        "note": "Dynamic link between real GDP growth and unemployment rate inside multi-step unconditional simulations.",
    },
    "sectoral_disposable_income_consistency": {
        "equation": "Y_d_t = Y_t - T_t + Tr_t + i_eff_{t-1} * B_{t-1} / P_t",
        "kind": "accounting_constraint",
        "unit": "real_output",
        "note": "Any fiscal demand injection enters identically in government primary outlays and private disposable income.",
    },
}


MECHANISMS: Dict[str, MechanismSpec] = {
    "M1_DEMAND_SLACK": MechanismSpec(
        id="M1_DEMAND_SLACK",
        name="Demand-Driven Price Pressure (Linear Phillips Curve)",
        slot="demand_pricing",
        mathematical_representation="Delta_pi_M1(t) = kappa_lin * slack_{t-1}",
        required_inputs=["slack_{t-1}"],
        outputs=["pi_t"],
        state_variables=["slack", "pi"],
        parameters=[
            ParameterSpec("kappa_lin", 0.0, 2.5, 0.25, "(%/yr)/pp", "Linear slope of inflation on labor/output tightness"),
        ],
        time_horizon="1-8 quarters",
        institutional_prerequisites=["Market-mediated wage/price setting responding to resource utilization"],
        requires_sovereign_fiat=False,
        accounting_implications="Couples aggregate goods/labor utilization to nominal price adjustment without breaking nominal-real accounting.",
        behavioral_assumptions="Firms raise prices gradually when utilization exceeds non-inflationary trend (slack > 0).",
        observable_implications="Tighter labor markets (u < u*) predict higher subsequent inflation across horizons.",
        latent_quantities=["Non-inflationary capacity/NAIRU (u*_t|t or Y*_t|t, operationalized via strictly one-sided causal filters)"],
        potential_falsifiers="Out-of-sample forecast accuracy degrades or kappa_lin collapses to zero across tight-labor episodes.",
        supporting_literature=["Phillips (1958)", "Blanchard (2016)", "Galí (2015)"],
        known_limitations="Assumes symmetric linear response; misses nonlinear capacity bottlenecks near full employment.",
    ),
    "M2_CAPACITY_NONLINEAR": MechanismSpec(
        id="M2_CAPACITY_NONLINEAR",
        name="Nonlinear Capacity Constraints / Reverse-L Bottleneck Pricing",
        slot="capacity_nonlinear",
        mathematical_representation="Delta_pi_M2(t) = kappa_nl * max(0, slack_{t-1})^2",
        required_inputs=["slack_{t-1}"],
        outputs=["pi_t"],
        state_variables=["slack", "pi"],
        parameters=[
            ParameterSpec("kappa_nl", 0.0, 1.5, 0.10, "(%/yr)/pp^2", "Convex bottleneck slope when slack > 0 (above capacity)"),
        ],
        time_horizon="1-6 quarters",
        institutional_prerequisites=["Physical or labor capacity limits creating asymmetric supply bottlenecks"],
        requires_sovereign_fiat=False,
        accounting_implications="Preserves goods-market accounting; smoothly operationalizes MMT reverse-L capacity limit (Y <= Y*).",
        behavioral_assumptions="Below capacity (slack <= 0), excess demand mostly raises output; above capacity (slack > 0), inflation accelerates convexly.",
        observable_implications="Sharp inflation surges occur specifically when unemployment drops well below trend or capacity utilization exceeds historical highs.",
        latent_quantities=["Capacity threshold (operationalized via one-sided trailing median of UNRATE or TCU)"],
        potential_falsifiers="Inflation surges equally under high slack or convex term hurts out-of-sample RMSE during 2021-2023 boom.",
        supporting_literature=["Mitchell, Wray & Watts (2019, §8.4, MMT-07)", "Benigno & Eggertsson (2023)"],
        known_limitations="Quadratic hinge is a smooth approximation to sectoral bottlenecks; sensitive to threshold measurement.",
    ),
    "M3_ENERGY_IMPORT_SUPPLY": MechanismSpec(
        id="M3_ENERGY_IMPORT_SUPPLY",
        name="Energy & Import Cost-Push Supply Transmission",
        slot="supply_cost_push",
        mathematical_representation="Delta_pi_M3(t) = beta_oil * pi_oil_t + beta_oil_lag * pi_oil_{t-1} + beta_imp * pi_import_{t-1}",
        required_inputs=["pi_oil_t", "pi_oil_{t-1}", "pi_import_{t-1}"],
        outputs=["pi_t"],
        state_variables=["pi_oil", "pi_import", "pi"],
        parameters=[
            ParameterSpec("beta_oil", 0.0, 0.15, 0.02, "dimensionless", "Contemporaneous energy pass-through to CPI"),
            ParameterSpec("beta_oil_lag", 0.0, 0.10, 0.01, "dimensionless", "1-quarter lagged energy pass-through"),
            ParameterSpec("beta_imp", 0.0, 0.50, 0.05, "dimensionless", "Import price / exchange-rate pass-through"),
        ],
        time_horizon="1-4 quarters",
        institutional_prerequisites=["Open or energy-consuming economy with pass-through from input costs to consumer prices"],
        requires_sovereign_fiat=False,
        accounting_implications="External terms-of-trade / energy price changes shift CPI relative to domestic GDP deflator.",
        behavioral_assumptions="Firms pass energy and imported input cost shocks into consumer prices via mark-up pricing.",
        observable_implications="Global oil spikes and currency depreciations predict immediate 1-4Q inflation spikes across economies.",
        latent_quantities=[],
        potential_falsifiers="Including oil and import pass-through fails to improve conditional or 1Q-4Q forecasts.",
        supporting_literature=["Gordon (2013)", "Nersisyan & Wray (2022, MMT-31)", "Ball, Leigh & Mishra (2022)"],
        known_limitations="Oil and FX are partly endogenous to global demand; in unconditional forecasts oil reverts via AR(1) and cannot foresee geopolitical shocks (e.g. Ukraine 2022).",
    ),
    "M4_WAGE_CONFLICT": MechanismSpec(
        id="M4_WAGE_CONFLICT",
        name="Wage-Price Interaction & Distributional Conflict",
        slot="wage_conflict",
        mathematical_representation=(
            "pi_w_t = c_w + alpha_w * pi_{t-1} + gamma_w * slack_{t-1} - theta_w * omega_gap_{t-1}; "
            "Delta_pi_M4(t) = lam_w * (pi_w_{t-1} - g_prod_bar) + theta_f * omega_gap_{t-1}; "
            "omega_gap_t = omega_gap_{t-1} + (pi_w_t - pi_t - g_prod_bar) / 4"
        ),
        required_inputs=["pi_w_{t-1}", "omega_gap_{t-1}", "pi_{t-1}", "slack_{t-1}"],
        outputs=["pi_t", "pi_w_t", "omega_gap_t"],
        state_variables=["pi_w", "omega_gap", "pi"],
        parameters=[
            ParameterSpec("lam_w", 0.0, 0.8, 0.15, "dimensionless", "Pass-through of lagged nominal wage/ULC growth to prices"),
            ParameterSpec("theta_f", 0.0, 0.8, 0.10, "(%/yr)/pp", "Firm mark-up defence response to excess labor share"),
            ParameterSpec("alpha_w", 0.0, 1.0, 0.40, "dimensionless", "Wage catch-up indexation to lagged price inflation"),
            ParameterSpec("gamma_w", 0.0, 1.5, 0.30, "(%/yr)/pp", "Wage Phillips sensitivity to labor market tightness"),
            ParameterSpec("theta_w", 0.0, 0.8, 0.10, "(%/yr)/pp", "Worker resistance response when labor share is below target"),
        ],
        time_horizon="2-8 quarters",
        institutional_prerequisites=["Decentralized or collective nominal wage bargaining and mark-up pricing"],
        requires_sovereign_fiat=False,
        accounting_implications="Enforces exact labor-share accounting identity Delta omega_t = (pi_w_t - pi_t - g_prod)/4.",
        behavioral_assumptions="Workers bargain to restore real wage share; firms defend mark-ups against rising unit labor costs.",
        observable_implications="Elevated wage/ULC growth and compressed margins predict persistent second-round inflation.",
        latent_quantities=["Target wage share omega_w and accepted wage share omega_f (approximated by one-sided historical labor-share trend)"],
        potential_falsifiers="Wage/ULC and labor-share gap add zero or negative predictive accuracy out-of-sample.",
        supporting_literature=["Rowthorn (1977)", "Mitchell, Wray & Watts (2019, MMT-04/26)", "Lorenzoni & Werning (2023)"],
        known_limitations="Target income shares are unobservable; AHE contains workforce composition noise during pandemic shocks; unavailable harmonized for CAN/EA.",
    ),
    "M5_EXPECTATIONS_ANCHORED": MechanismSpec(
        id="M5_EXPECTATIONS_ANCHORED",
        name="Inflation Expectations Channel (Anchored Survey / Adaptive)",
        slot="expectations",
        mathematical_representation=(
            "pi_base_t = psi * pi_e_t + (1 - psi) * pi_{t-1}; "
            "pi_e_{t+1} = (1 - lam_e - anc_e) * pi_e_t + lam_e * pi_t + anc_e * pi_star"
        ),
        required_inputs=["pi_e_t", "pi_{t-1}"],
        outputs=["pi_t", "pi_e_{t+1}"],
        state_variables=["pi_e", "pi"],
        parameters=[
            ParameterSpec("psi", 0.0, 1.0, 0.50, "dimensionless", "Weight on inflation expectations vs purely backward lag"),
            ParameterSpec("lam_e", 0.02, 0.50, 0.15, "dimensionless", "Expectations updating sensitivity to realized inflation"),
            ParameterSpec("anc_e", 0.02, 0.60, 0.20, "dimensionless", "Re-anchoring pull toward central bank target pi*"),
        ],
        time_horizon="1-8 quarters",
        institutional_prerequisites=["Credible inflation-targeting central bank anchoring medium-run expectations"],
        requires_sovereign_fiat=False,
        accounting_implications="Pure behavioral expectations block; interacts with real interest rate i_t - pi_e_t in IS equation.",
        behavioral_assumptions="Price setters anchor partly to expected inflation (survey or target-anchored adaptive) rather than extrapolating 1-quarter noise.",
        observable_implications="Pulls inflation back toward anchored expectations after temporary cost shocks; prevents permanent random-walk drift.",
        latent_quantities=["True subjective expectations (operationalized via MICH/SPF survey for US, causal adaptive anchor cross-country)"],
        potential_falsifiers="Pure backward lag (psi=0) consistently beats expectations-anchored models across horizons.",
        supporting_literature=["Friedman (1968)", "Clarida, Galí & Gertler (1999)", "Coibion & Gorodnichenko (2015)"],
        known_limitations="Survey expectations (MICH) have upward level bias and fuel salience; market TIPS contain liquidity premia.",
    ),
    "M6_FISCAL_TRANSFER_DEMAND": MechanismSpec(
        id="M6_FISCAL_TRANSFER_DEMAND",
        name="SFC Fiscal-Transfer & Disposable-Income Demand Channel",
        slot="fiscal_demand",
        mathematical_representation=(
            "slack_t = rho_s * slack_{t-1} - sigma_r * (i_{t-1} - pi_e_{t-1} - r_star) + phi_fis * (-s_prim_{t-1} - d_bar) + phi_w * d_b_{t-1}; "
            "s_prim_t = s_bar + tau_y * slack_t + gamma_b * (b_{t-1} - b_bar)"
        ),
        required_inputs=["s_prim_{t-1}", "b_{t-1}", "slack_{t-1}"],
        outputs=["slack_t", "s_prim_t", "b_t"],
        state_variables=["slack", "s_prim", "b"],
        parameters=[
            ParameterSpec("phi_fis", 0.0, 0.50, 0.05, "pp/(% GDP)", "Aggregate demand multiplier of primary fiscal deficit on slack"),
            ParameterSpec("phi_w", 0.0, 0.25, 0.01, "pp/(% GDP)", "SFC private financial-wealth effect of debt accumulation on demand"),
            ParameterSpec("tau_y", 0.0, 2.50, 0.50, "(% GDP)/pp", "Automatic-stabilizer tax/transfer response of primary surplus to slack"),
        ],
        time_horizon="1-8 quarters",
        institutional_prerequisites=["Non-Ricardian households (MPC > 0) spending out of disposable income and government transfers"],
        requires_sovereign_fiat=False,
        accounting_implications="Respects exact government flow budget identity and private-public sectoral balance identity (public deficit = private net financial wealth flow).",
        behavioral_assumptions="Fiscal deficits and transfers raise private disposable income and real activity; inflation arises ONLY indirectly via demand/capacity (M1/M2).",
        observable_implications="Large primary deficits raise subsequent output/tightness (slack) and indirectly raise inflation when capacity tightens; debt evolves endogenously.",
        latent_quantities=["Equilibrium structural deficit d_bar (approximated by training-window mean)"],
        potential_falsifiers="Primary deficits fail to predict subsequent real slack or indirect inflation improvement.",
        supporting_literature=["Godley & Lavoie (2007)", "Mitchell, Wray & Watts (2019, ch. 5)", "Auclert, Rognlie & Straub (2024)"],
        known_limitations="Aggregate primary deficit aggregates tax cuts, purchases, and household transfers with different micro MPCs (US sensitivity checks direct transfers A084RC1Q027SBEA).",
    ),
    "M7_FISCAL_VALUATION_FTPL": MechanismSpec(
        id="M7_FISCAL_VALUATION_FTPL",
        name="Fiscal Backing & Debt Valuation Channel (FTPL Operational Proxy)",
        slot="fiscal_valuation",
        mathematical_representation=(
            "unfunded_t = max(0, (-s_prim_{t-1} - d_bar) - gamma_pass * (b_{t-1} - b_bar)) + 0.25 * max(0, d_b_{t-1}); "
            "Delta_pi_M7(t) = phi_ftpl * unfunded_t"
        ),
        required_inputs=["s_prim_{t-1}", "b_{t-1}", "d_b_{t-1}"],
        outputs=["pi_t", "b_t"],
        state_variables=["b", "s_prim", "pi"],
        parameters=[
            ParameterSpec("phi_ftpl", 0.0, 0.80, 0.08, "(%/yr)/(% GDP)", "Direct inflation valuation response to unfunded fiscal/debt impulse"),
            ParameterSpec("gamma_pass", 0.0, 0.15, 0.02, "dimensionless", "Estimated passive debt-stabilization feedback in primary surplus rule"),
        ],
        time_horizon="1-8 quarters",
        institutional_prerequisites=[
            "Sovereign fiat currency issuer borrowing in nominal own-currency debt (NOT directly applicable in Euro Area monetary union without fiscal-union backing)"
        ],
        requires_sovereign_fiat=True,
        accounting_implications="Operates directly through the intertemporal government debt valuation identity; higher inflation erodes b_t = ((1+i)/(1+g+pi)) b_{t-1} - s_prim/4.",
        behavioral_assumptions="When deficits/debt jumps are perceived as unbacked by future surpluses (active fiscal regime), excess nominal wealth drives direct price-level adjustment beyond current output slack.",
        observable_implications="Large unfunded fiscal/debt expansions predict higher inflation directly (even controlling for current unemployment slack) in sovereign fiat issuers, but should differ structurally in the Euro Area monetary union.",
        latent_quantities=["Expected present value of future primary surpluses E_t[PV(s)] and discount factor (fundamentally unobserved; proxied by bounded unfunded-deficit residual)"],
        potential_falsifiers="Unfunded fiscal proxy fails to improve inflation forecasts beyond demand slack and supply shocks, or shows no sovereign-vs-monetary-union distinction.",
        supporting_literature=["Leeper (1991)", "Sims (1994)", "Cochrane (2023, The Fiscal Theory of the Price Level, FTPL-01..32)"],
        known_limitations="CRITICAL IDENTIFICATION CAVEAT (Lean active_passive_same_path): expected future surpluses are unobservable; current unfunded-deficit proxy can conflate active-fiscal valuation with direct demand effects or expectations.",
    ),
    "M8_MONETARY_CREDIT": MechanismSpec(
        id="M8_MONETARY_CREDIT",
        name="Monetary Policy Transmission & Private Credit / Debt-Service Channel",
        slot="monetary_credit",
        mathematical_representation=(
            "i_t = max(i_floor, rho_i * i_{t-1} + (1 - rho_i) * (r_star + pi_star + phi_pi * (pi_t - pi_star) + phi_y * slack_t)); "
            "Delta_slack_M8(t) = -sigma_r * (i_{t-1} - pi_e_{t-1} - r_star) + delta_cr * d_cr_{t-1} - delta_ds * (ds_{t-1} - ds_bar)"
        ),
        required_inputs=["i_{t-1}", "pi_e_{t-1}", "d_cr_{t-1}", "ds_{t-1}"],
        outputs=["i_t", "slack_t"],
        state_variables=["i", "slack", "cr"],
        parameters=[
            ParameterSpec("rho_i", 0.30, 0.95, 0.75, "dimensionless", "Policy rate inertia/smoothing"),
            ParameterSpec("phi_pi", 0.0, 3.0, 1.50, "dimensionless", "Taylor rule inflation response"),
            ParameterSpec("phi_y", 0.0, 2.0, 0.50, "pp/pp", "Taylor rule output/slack response"),
            ParameterSpec("sigma_r", 0.0, 0.60, 0.10, "pp/(%/yr)", "IS real interest-rate contraction sensitivity"),
            ParameterSpec("delta_cr", 0.0, 0.40, 0.05, "pp/(% GDP)", "Private credit expansion boost to demand slack"),
            ParameterSpec("delta_ds", 0.0, 0.40, 0.04, "pp/(% GDP)", "Private debt-service burden drag on demand slack"),
        ],
        time_horizon="2-8 quarters",
        institutional_prerequisites=["Central bank setting short-term policy rate; commercial banking system extending private credit"],
        requires_sovereign_fiat=False,
        accounting_implications="Policy rate enters government debt interest outlays in exact debt law of motion AND private debt service (i * cr / 100).",
        behavioral_assumptions="Higher real policy rates and heavier private debt service dampen aggregate demand; private credit booms expand demand.",
        observable_implications="Monetary tightening lowers slack with a 2-6Q lag and slows inflation; credit-to-GDP surges precede overheating.",
        latent_quantities=["Natural real interest rate r* (operationalized via training-window mean of real policy rate)"],
        potential_falsifiers="Real rate and private credit/debt-service terms fail to predict slack or degrade multi-step inflation forecasts.",
        supporting_literature=["Taylor (1993)", "Woodford (2003)", "Borio (2014)", "Mian, Sufi & Verner (2017)"],
        known_limitations="Effective lower bound (ZLB) censors policy rates (notably Japan 1999-2024, EA 2014-2022, US 2009-2015); omits QE balance-sheet channel.",
    ),
}


def library_as_dict() -> dict:
    return {
        "shared_accounting_substrate": SHARED_ACCOUNTING_SUBSTRATE,
        "mechanisms": {k: asdict(v) for k, v in MECHANISMS.items()},
    }
