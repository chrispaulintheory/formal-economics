"""Deferred Fiscal Discrimination Experiment-Design Exercise (Milestone 6 §21).

STRICT SCOPE: This is an EXPERIMENTAL-DESIGN EXERCISE ONLY — NOT an empirical fiscal
event study (explicitly deferred per Directive §21 and Claude's MILESTONE_6_RECOMMENDATION.md §2).

Applies Milestone 6's BOED framework to FTPL fiscal valuation vs. capacity-constrained
aggregate demand to diagnose quantitatively:
  1. Why currently proposed public-data CBO/deficit designs FAIL the informativeness bar;
  2. What first-stage relevance test (1-day yield/breakeven move around CBO releases)
     must precede any discrimination study;
  3. What additional (currently unavailable / hypothetical) evidence would be required
     to genuinely separate FTPL from capacity-constrained demand.
"""
from __future__ import annotations

from typing import Any, Dict, List

from ..assumptions import Assumption, AssumptionCategory, EpistemicStatus
from ..experiments import (
    CandidateExperiment,
    ExperimentFeasibility,
    ExperimentKind,
    design_discriminating_experiments,
)
from ..formal import CausalGraphSpec
from ..hypotheses import (
    CausalEstimand,
    EconomicHypothesis,
    LinearGaussianSCM,
    build_composite_hypothesis,
)


def run_fiscal_experiment_design_exercise() -> Dict[str, Any]:
    """Run BOED design audit on FTPL vs Capacity-Constrained Demand (design exercise ONLY!)."""
    nodes = [
        "z_cbo_news", "z_unbacked_exante", "u_crisis", "u_capacity_tight",
        "deficit_priv_debt", "long_yield_maturity_spread", "tips_breakeven_1d",
        "sectoral_cpi_tight_minus_slack", "cpi_q",
    ]
    est = CausalEstimand.from_flexible(
        "EST_FISC_DISC", "Does unbacked fiscal news cause inflation via FTPL or via capacity-constrained demand?",
        "regime_expectation_effect", "deficit_priv_debt", "cpi_q",
        intervention_text="+1% GDP", horizon=(0, 8),
        institutional_boundary="sovereign_fiat_consolidated_treasury_fed_FYGFDPUN_minus_FDHBFRBN",
    )

    # H_FTPL: Unbacked expected primary-surplus news revalues long-maturity nominal debt (FYGFDPUN - FDHBFRBN),
    # moving maturity-weighted long yields & breakevens even when sectoral capacity is slack!
    scm_ftpl = LinearGaussianSCM(
        nodes=nodes,
        edges={
            ("z_cbo_news", "deficit_priv_debt"): 0.45,
            ("z_unbacked_exante", "deficit_priv_debt"): 0.70,
            ("z_unbacked_exante", "long_yield_maturity_spread"): 0.85,
            ("z_unbacked_exante", "tips_breakeven_1d"): 0.65,
            ("z_cbo_news", "tips_breakeven_1d"): 0.25,
            ("u_crisis", "deficit_priv_debt"): 0.70,
            ("u_crisis", "cpi_q"): 0.45,
            ("deficit_priv_debt", "cpi_q"): 0.35,
            ("z_unbacked_exante", "cpi_q"): 0.40,
            ("u_capacity_tight", "sectoral_cpi_tight_minus_slack"): 0.30,
        },
        noise_sd={n: 0.75 for n in nodes} | {"cpi_q": 1.15, "long_yield_maturity_spread": 0.45, "sectoral_cpi_tight_minus_slack": 0.55},
        edge_prior_sd={("deficit_priv_debt", "cpi_q"): 0.12, ("z_unbacked_exante", "long_yield_maturity_spread"): 0.10},
    )

    # H_CAPACITY: Fiscal transfers/purchases raise inflation strictly through tight sectoral capacity
    # (sectoral_cpi_tight_minus_slack rises strongly), WITHOUT maturity-weighted FTPL debt revaluation!
    scm_cap = LinearGaussianSCM(
        nodes=nodes,
        edges={
            ("z_cbo_news", "deficit_priv_debt"): 0.45,
            ("z_unbacked_exante", "deficit_priv_debt"): 0.70,
            ("z_cbo_news", "tips_breakeven_1d"): 0.25,
            ("z_unbacked_exante", "tips_breakeven_1d"): 0.55,
            ("u_crisis", "deficit_priv_debt"): 0.70,
            ("u_crisis", "cpi_q"): 0.45,
            ("deficit_priv_debt", "cpi_q"): 0.35,
            ("deficit_priv_debt", "sectoral_cpi_tight_minus_slack"): 0.80,
            ("u_capacity_tight", "sectoral_cpi_tight_minus_slack"): 0.50,
            ("z_unbacked_exante", "long_yield_maturity_spread"): 0.10,
        },
        noise_sd={n: 0.75 for n in nodes} | {"cpi_q": 1.15, "long_yield_maturity_spread": 0.45, "sectoral_cpi_tight_minus_slack": 0.55},
        edge_prior_sd={("deficit_priv_debt", "cpi_q"): 0.12, ("deficit_priv_debt", "sectoral_cpi_tight_minus_slack"): 0.10},
    )

    h_ftpl = EconomicHypothesis(
        "H_FTPL_VALUATION", "FTPL Direct Fiscal Valuation (Active Fiscal / Passive Monetary)",
        "Fiscal deficits and inflation", est, "Unbacked PV surplus news revalues consolidated private-sector nominal debt",
        ["Treasury", "Federal Reserve", "Bond Markets"],
        CausalGraphSpec("G_FTPL", "deficit_priv_debt", "cpi_q", ["deficit_priv_debt", "cpi_q"], ["u_crisis", "z_unbacked_exante"], list(scm_ftpl.edges.keys())),
        scm_ftpl, ["deficit_priv_debt", "cpi_q"], [n for n in nodes if n not in ("deficit_priv_debt", "cpi_q")],
        [Assumption("A_FTPL_UNBACKED", "Fiscal news is independently classified as unbacked without using bond prices.", [AssumptionCategory.MEASUREMENT, AssumptionCategory.INSTITUTIONAL], EpistemicStatus.UNTESTABLE_WITH_AVAILABLE_EVIDENCE)],
    )
    h_cap = EconomicHypothesis(
        "H_CAPACITY_DEMAND", "Capacity-Constrained Aggregate Demand (Keynesian / MMT)",
        "Fiscal deficits and inflation", est, "Fiscal outlays raise nominal demand and prices proportionally to sectoral capacity tightness",
        ["Households", "Goods/Services Sectors", "Treasury"],
        CausalGraphSpec("G_CAP", "deficit_priv_debt", "cpi_q", ["deficit_priv_debt", "cpi_q"], ["u_crisis", "u_capacity_tight"], list(scm_cap.edges.keys())),
        scm_cap, ["deficit_priv_debt", "cpi_q"], [n for n in nodes if n not in ("deficit_priv_debt", "cpi_q")],
        [Assumption("A_CAP_SLACK", "Sectoral capacity utilization accurately measures binding physical supply constraints.", [AssumptionCategory.MEASUREMENT, AssumptionCategory.BEHAVIORAL], EpistemicStatus.ASSUMED_NOT_VERIFIED)],
    )
    h_both = build_composite_hypothesis(h_ftpl, h_cap, 0.5, 0.5, composite_id="H_FISCAL_BOTH_ACTIVE")
    hyps = [h_ftpl, h_cap, h_both]
    curr = ["deficit_priv_debt", "cpi_q"]

    # Candidate menu separating currently FEASIBLE public-data designs from HYPOTHETICAL_ONLY designs!
    menu = [
        CandidateExperiment(
            "FISC_EXP_1_QUARTERLY_OBS_DEFICIT_CPI",
            "Existing quarterly observational deficit + CPI (M4/M5 baseline)",
            ExperimentKind.MORE_OBSERVATIONAL_DATA,
            "Collect more quarterly aggregate deficit and CPI observations without exogenous fiscal news or maturity/sectoral splits.",
            ["deficit_priv_debt", "cpi_q"], sample_size_n=40,
            feasibility=ExperimentFeasibility.HIGH, cost_score=0.10,
            required_assumptions=["No crisis confounding (violated in 2020-2022)."],
            failure_modes=["Both FTPL and capacity demand predict higher CPI after deficit shocks; observational equivalence (Cochrane 2011)."],
        ),
        CandidateExperiment(
            "FISC_EXP_2_M5_PROPOSED_CBO_QUARTERLY_EVENT_STUDY",
            "M5-proposed CBO baseline + quarterly CPI & aggregate breakeven event study (N=30, bundled shocks)",
            ExperimentKind.NATURAL_EXPERIMENT_IV,
            "Use ~30 discrete CBO projection revisions (current-law convention, low reliability for private expectations) + aggregate quarterly CPI and breakevens.",
            ["deficit_priv_debt", "cpi_q", "z_cbo_news", "tips_breakeven_1d"], sample_size_n=30,
            measurement_reliability={"z_cbo_news": 0.25, "tips_breakeven_1d": 0.45},
            contamination_sd={"cpi_q": 1.4, "tips_breakeven_1d": 0.85},
            feasibility=ExperimentFeasibility.HIGH, cost_score=0.35,
            required_assumptions=[
                "CBO current-law projections equal private expectations (FALSE per Claude M5 review).",
                "Legislative events do not bundle spending, growth, and expected Fed reactions (FALSE).",
                "TIPS breakevens are uncontaminated by liquidity & inflation-risk premia (FALSE in 2008/2020).",
            ],
            failure_modes=[
                "Low event count (N~30) + noisy quarterly CPI -> low power.",
                "Both FTPL and capacity predict higher aggregate breakevens and CPI -> cannot discriminate!",
            ],
        ),
        CandidateExperiment(
            "FISC_EXP_3_HYPOTHETICAL_INDEP_UNBACKED_MATURITY_X_SECTORAL",
            "HYPOTHETICAL: Independent ex-ante backed-vs-unbacked fiscal news + maturity yield spread + sectoral capacity-CPI split (N=120)",
            ExperimentKind.INSTITUTIONAL_VARIATION,
            "Requires (i) an ex-ante measure of unbacked fiscal news constructed strictly WITHOUT bond prices, (ii) consolidated Treasury-minus-Fed maturity-weighted debt (FYGFDPUN - FDHBFRBN), (iii) high-frequency long-vs-short maturity yield revaluation, AND (iv) disaggregated sectoral tight-vs-slack CPI responses.",
            ["deficit_priv_debt", "cpi_q", "z_unbacked_exante", "long_yield_maturity_spread", "sectoral_cpi_tight_minus_slack"],
            sample_size_n=120,
            feasibility=ExperimentFeasibility.HYPOTHETICAL_ONLY, cost_score=0.95,
            required_assumptions=[
                "Ex-ante classification of backed vs unbacked fiscal expectations independent of market bond prices (NOT currently available in public data!).",
                "Sufficient cross-event variation in both maturity structure and sectoral slack.",
            ],
            failure_modes=["Circularity if 'unbacked' is inferred from bond yields; Cochrane (2011) equilibrium regime equivalence."],
        ),
    ]

    rep = design_discriminating_experiments(
        hypotheses=hyps,
        current_observed_vars=curr,
        observational_data=None,
        candidate_experiments=menu,
        min_eig_bits=0.30,
        min_power=0.65,
        n_mc_outer=48,
        n_param_inner=16,
        seed=202621,
    )
    out = rep.to_dict()
    out["prerequisite_first_step_before_m7"] = (
        "PREREQUISITE RELEVANCE TEST (Claude MILESTONE_6_RECOMMENDATION.md §2): Before attempting "
        "any FTPL-vs-capacity discrimination study, test 1-day relevance around CBO baseline releases "
        "and major legislative scoring events on 10Y/30Y nominal & real yields and TIPS breakevens "
        "(controlling for liquidity premia). If there is no 1-day yield first stage, CBO releases "
        "cannot serve as an instrument at all."
    )
    out["consolidated_debt_note"] = (
        "FTPL requires consolidated Treasury + Federal Reserve nominal liabilities held by the "
        "private sector (FYGFDPUN - FDHBFRBN) plus maturity weights from the Monthly Statement "
        "of the Public Debt — NOT gross debt (GFDEGDQ188S) or unadjusted FYGFDPUN alone."
    )
    return out
