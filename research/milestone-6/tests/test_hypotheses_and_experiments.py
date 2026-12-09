"""Unit and integration tests for Milestone 6 §§8–10 and M5-R10:
  - Semantic CausalEstimand comparator (fixes P1–P5 5/5!)
  - Competing & simultaneously operative composite hypotheses
  - Observational equivalence detection, BOED EIG experiment ranking,
    weak/measurement-degraded abstention, hypothetical vs feasible separation,
    sequential updating (true in library vs true absent from library)
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

M6_SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(M6_SRC))

from m6.assumptions import Assumption, AssumptionCategory, EpistemicStatus
from m6.experiments import (
    CandidateExperiment,
    ExperimentFeasibility,
    ExperimentKind,
    design_discriminating_experiments,
    update_hypotheses_with_evidence,
)
from m6.formal import CausalGraphSpec
from m6.hypotheses import (
    CausalEstimand,
    EconomicHypothesis,
    HypothesisRelationship,
    LinearGaussianSCM,
    build_composite_hypothesis,
    classify_hypothesis_pair,
    compare_causal_estimands,
)


def test_semantic_estimand_comparator_fixes_all_5_adversarial_pairs():
    base = CausalEstimand.from_flexible(
        "Q_BASE", "Does spending cause inflation?", "total_causal_effect",
        "primary_deficit_gdp", "pi_cpi",
        intervention_text="+1% GDP", horizon="0-12Q",
        anticipation_status="unanticipated",
        mechanism_tag="fiscal_demand",
    )
    # P1: "+1% GDP" rewritten as "+1 percent of GDP" -> SHOULD be interchangeable!
    p1 = CausalEstimand.from_flexible(
        "Q_P1", "Does spending cause inflation?", "total_causal_effect",
        "primary_deficit_gdp", "pi_cpi",
        intervention_text="+1 percent of GDP", horizon="0-12Q",
        anticipation_status="unanticipated",
        mechanism_tag="fiscal_demand",
    )
    assert compare_causal_estimands(base, p1)["interchangeable"] is True

    # P2: "0-12Q" rewritten as "0–12 quarters" -> SHOULD be interchangeable!
    p2 = CausalEstimand.from_flexible(
        "Q_P2", "Does spending cause inflation?", "total_causal_effect",
        "primary_deficit_gdp", "pi_cpi",
        intervention_text="+1% GDP", horizon="0–12 quarters",
        anticipation_status="unanticipated",
        mechanism_tag="fiscal_demand",
    )
    assert compare_causal_estimands(base, p2)["interchangeable"] is True

    # P3: conditioning on a post-shock mediator (total -> controlled direct effect) -> NOT interchangeable!
    p3 = CausalEstimand.from_flexible(
        "Q_P3", "Does spending cause inflation?", "total_causal_effect",
        "primary_deficit_gdp", "pi_cpi",
        intervention_text="+1% GDP", horizon="0-12Q",
        controlled_mediators=["output_gap"],
        anticipation_status="unanticipated",
        mechanism_tag="fiscal_demand",
    )
    assert compare_causal_estimands(base, p3)["interchangeable"] is False

    # P4: unanticipated shock -> anticipated legislated news -> NOT interchangeable!
    p4 = CausalEstimand.from_flexible(
        "Q_P4", "Does spending cause inflation?", "total_causal_effect",
        "primary_deficit_gdp", "pi_cpi",
        intervention_text="+1% GDP", horizon="0-12Q",
        anticipation_status="anticipated_news",
        mechanism_tag="fiscal_demand",
    )
    assert compare_causal_estimands(base, p4)["interchangeable"] is False

    # P5: +1% -> -1% sign flip -> NOT interchangeable!
    p5 = CausalEstimand.from_flexible(
        "Q_P5", "Does spending cause inflation?", "total_causal_effect",
        "primary_deficit_gdp", "pi_cpi",
        intervention_text="-1% GDP", horizon="0-12Q",
        anticipation_status="unanticipated",
        mechanism_tag="fiscal_demand",
    )
    cmp5 = compare_causal_estimands(base, p5)
    assert cmp5["interchangeable"] is False
    assert cmp5["linearly_rescalable_only"] is True


def _make_obs_equiv_pair():
    """Two SCMs with EXACT SAME observational distribution on (X, Y):
       Sigma_XX = 2, Sigma_XY = 1, Sigma_YY = 2!
       H_CAUSAL:     X = 0.8*Z + e_x (Var(X)=2), Y = 0.5*X + e_y (Var(e_y)=1.5) -> beta = 0.5, Cov(Z,Y)=0.4
       H_CONFOUNDED: X = 0.8*Z + 1.0*U + e_x (Var(X)=2), Y = 1.0*U + e_y (Var(e_y)=1.0) -> beta = 0.0, Cov(Z,Y)=0.0!
    """
    est = CausalEstimand.from_flexible("EST_XY", "Does X cause Y?", "total_causal_effect", "X", "Y")
    # Check exact variances:
    # H_CAUSAL: Z ~ N(0,1), U ~ N(0,1), X = 0.8*Z + e_x with Var(e_x)=2 - 0.64 = 1.36 -> Var(X)=2
    #           Y = 0.5*X + e_y with Var(e_y)=2 - 0.25*2 = 1.5 -> Cov(X,Y)=1, Var(Y)=2
    scm_c = LinearGaussianSCM(
        nodes=["Z", "U", "X", "Y"],
        edges={("Z", "X"): 0.8, ("X", "Y"): 0.5},
        noise_sd={"Z": 1.0, "U": 1.0, "X": math.sqrt(1.36), "Y": math.sqrt(1.5)},
        edge_prior_sd={("X", "Y"): 0.05},
    )
    # H_CONFOUNDED: Z ~ N(0,1), U ~ N(0,1), X = 0.8*Z + 1.0*U + e_x with Var(e_x)=2 - 0.64 - 1.0 = 0.36 -> Var(X)=2
    #               Y = 1.0*U + e_y with Var(e_y)=1.0 -> Cov(X,Y)=1, Var(Y)=2!
    scm_u = LinearGaussianSCM(
        nodes=["Z", "U", "X", "Y"],
        edges={("Z", "X"): 0.8, ("U", "X"): 1.0, ("U", "Y"): 1.0},
        noise_sd={"Z": 1.0, "U": 1.0, "X": math.sqrt(0.36), "Y": 1.0},
        edge_prior_sd={("U", "Y"): 0.05},
    )
    h_c = EconomicHypothesis(
        hypothesis_id="H_CAUSAL",
        name="Direct Causal X -> Y",
        phenomenon="X-Y co-movement",
        causal_estimand=est,
        mechanism="Direct causal transmission X -> Y",
        actors_and_institutions=["firms"],
        graph=CausalGraphSpec("G_C", "X", "Y", ["Z", "X", "Y"], ["U"], [("Z", "X"), ("X", "Y")], instruments=["Z"]),
        scm=scm_c,
        observable_variables=["X", "Y"],
        latent_variables=["Z", "U"],
        necessary_assumptions=[Assumption("A1", "X causes Y directly", [AssumptionCategory.CAUSAL], EpistemicStatus.ASSUMED_NOT_VERIFIED)],
    )
    h_u = EconomicHypothesis(
        hypothesis_id="H_CONFOUNDED",
        name="Pure Confounding U -> (X, Y)",
        phenomenon="X-Y co-movement",
        causal_estimand=est,
        mechanism="Common latent shock U drives both X and Y",
        actors_and_institutions=["firms", "global_cycle"],
        graph=CausalGraphSpec("G_U", "X", "Y", ["Z", "X", "Y"], ["U"], [("Z", "X"), ("U", "X"), ("U", "Y")], instruments=["Z"]),
        scm=scm_u,
        observable_variables=["X", "Y"],
        latent_variables=["Z", "U"],
        necessary_assumptions=[Assumption("A2", "No direct X->Y; U confounds", [AssumptionCategory.CAUSAL], EpistemicStatus.ASSUMED_NOT_VERIFIED)],
    )
    return h_c, h_u


def test_boed_separates_observational_equivalence_and_updates_sequentially():
    h_c, h_u = _make_obs_equiv_pair()
    rel = classify_hypothesis_pair(h_c, h_u, ["X", "Y"], candidate_additional_vars=["Z"], candidate_intervention_targets=["X"])
    assert rel["observationally_equivalent_on_current_vars"] is True
    assert HypothesisRelationship.DISTINGUISHABLE_UNDER_INTERVENTION.value in rel["relationships"]
    assert HypothesisRelationship.DISTINGUISHABLE_WITH_ADDITIONAL_MEASUREMENTS.value in rel["relationships"]

    rng = np.random.default_rng(77)
    obs_df = h_c.scm.simulate(120, rng, observed_vars=["X", "Y"])
    report = design_discriminating_experiments([h_c, h_u], ["X", "Y"], observational_data=obs_df, sample_size_n=90, seed=77)
    assert report.current_identification_status == "OBSERVATIONALLY_EQUIVALENT_OR_UNIDENTIFIED"
    assert report.recommendation_status == "RECOMMENDED_INFORMATIVE_EXPERIMENT"

    by_id = {e.experiment.experiment_id: e for e in report.evaluated_experiments}
    # More observational data on (X, Y) MUST have near-zero EIG!
    assert by_id["EXP_MORE_OBS_DATA"].expected_information_gain_bits < 0.10
    # Observing Z or intervening do(X) MUST have high EIG (> 0.50 bits) and outrank more-obs-data!
    assert by_id["EXP_OBS_Z"].expected_information_gain_bits > 0.50
    assert by_id["EXP_DO_X"].expected_information_gain_bits > 0.50
    assert by_id["EXP_OBS_Z"].informativeness_rank < by_id["EXP_MORE_OBS_DATA"].informativeness_rank

    # Sequential evidence delivery: generate true data from H_CAUSAL under EXP_OBS_Z -> posterior converges to H_CAUSAL!
    chosen = by_id["EXP_OBS_Z"].experiment
    new_df = h_c.scm.simulate(90, np.random.default_rng(88), observed_vars=chosen.observed_variables_after)
    upd = update_hypotheses_with_evidence([h_c, h_u], report.current_hypothesis_posteriors, chosen, new_df)
    assert upd.top_hypothesis_id == "H_CAUSAL"
    assert upd.top_hypothesis_posterior > 0.90
    assert upd.actual_information_gain_bits > 0.40
    assert upd.true_mechanism_likely_outside_library is False


def test_weak_and_hypothetical_only_and_absent_truth_behaviors():
    h_c, h_u = _make_obs_equiv_pair()
    # 1. Menu with only an uninformative (heavy proxy noise + tiny N) experiment -> NO_SUFFICIENTLY_INFORMATIVE_EXPERIMENT!
    bad_menu = [
        CandidateExperiment(
            "EXP_BAD_PROXY", "Severely attenuated Z proxy", ExperimentKind.ALTERNATIVE_MEASUREMENT,
            "Very noisy proxy of Z", ["X", "Y", "Z"], sample_size_n=25,
            measurement_reliability={"Z": 0.04}, contamination_sd={"Y": 2.0},
            feasibility=ExperimentFeasibility.HIGH,
        )
    ]
    rep_bad = design_discriminating_experiments([h_c, h_u], ["X", "Y"], candidate_experiments=bad_menu, seed=11)
    assert rep_bad.recommendation_status == "NO_SUFFICIENTLY_INFORMATIVE_EXPERIMENT"
    assert rep_bad.recommended_experiment_id is None

    # 2. Menu with only a HYPOTHETICAL_ONLY intervention -> must NOT recommend it as feasible!
    hyp_menu = [
        CandidateExperiment(
            "EXP_HYP_DO", "Hypothetical surgical do(X)", ExperimentKind.EXOGENOUS_INTERVENTION,
            "Infeasible macro randomization", ["X", "Y"], sample_size_n=100,
            do_interventions={"X": (0.0, 1.5)},
            feasibility=ExperimentFeasibility.HYPOTHETICAL_ONLY,
        )
    ]
    rep_hyp = design_discriminating_experiments([h_c, h_u], ["X", "Y"], candidate_experiments=hyp_menu, seed=12)
    assert rep_hyp.recommendation_status == "HYPOTHETICAL_ONLY_NO_FEASIBLE_EXPERIMENT"
    assert rep_hyp.recommended_experiment_id is None
    assert rep_hyp.most_informative_hypothetical_id == "EXP_HYP_DO"

    # 3. True mechanism ABSENT from hypothesis library (e.g. strong NEGATIVE causal effect beta = -0.9!)
    scm_absent = LinearGaussianSCM(
        nodes=["Z", "U", "X", "Y"],
        edges={("Z", "X"): 0.8, ("X", "Y"): -0.9},
        noise_sd={"Z": 1.0, "U": 1.0, "X": math.sqrt(1.36), "Y": 0.6},
    )
    exp_z = CandidateExperiment("EXP_Z", "Observe Z", ExperimentKind.NATURAL_EXPERIMENT_IV, "Observe Z", ["X", "Y", "Z"], sample_size_n=120)
    absent_df = scm_absent.simulate(120, np.random.default_rng(99), observed_vars=["X", "Y", "Z"])
    upd_absent = update_hypotheses_with_evidence([h_c, h_u], {"H_CAUSAL": 0.5, "H_CONFOUNDED": 0.5}, exp_z, absent_df)
    assert upd_absent.true_mechanism_likely_outside_library is True
    assert "OUTSIDE_LIBRARY" in upd_absent.update_verdict

    # 4. Composite simultaneously operative hypothesis construction
    h_comp = build_composite_hypothesis(h_c, h_u, weight_1=0.5, weight_2=0.5)
    assert h_comp.is_composite is True
    assert h_comp.component_hypothesis_ids == ["H_CAUSAL", "H_CONFOUNDED"]
    assert 0.20 < h_comp.scm.total_causal_effect("X", "Y") < 0.30
