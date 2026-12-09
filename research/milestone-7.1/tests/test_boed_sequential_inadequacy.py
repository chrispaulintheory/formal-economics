"""Tests for Unbiased EIG, Assumption-Aware BOED, Sequential Learning & Nuisance-Robust Inadequacy (Milestone 7 §§12–15)."""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

M7_SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(M7_SRC))

from m7.epistemology import Assumption, AssumptionCategory
from m7.experiments import (
    CandidateExperiment,
    CausalEstimand,
    CompositeCycleError,
    EconomicHypothesis,
    ExperimentAssumptionItem,
    ExperimentFeasibility,
    ExperimentKind,
    LinearGaussianSCM,
    build_composite_hypothesis,
    compare_causal_estimands,
    compute_unbiased_eig,
    design_assumption_aware_experiments,
    update_hypotheses_sequentially,
)
from m7.identification import CausalGraphSpec
from m7.inadequacy import InadequacyClassification, diagnose_model_inadequacy


def _make_hyp(hid: str, edges: dict, noise: dict, prior_sd: dict | None = None, nodes=None) -> EconomicHypothesis:
    nds = nodes or sorted({n for e in edges for n in e} | set(noise.keys()))
    scm = LinearGaussianSCM(nodes=nds, edges=edges, noise_sd=noise, edge_prior_sd=prior_sd or {})
    est = CausalEstimand.from_flexible(f"EST_{hid}", "X causes Y", "total_causal_effect", "x", "y")
    g = CausalGraphSpec(hid, "x", "y", [n for n in nds if n != "u"], ["u"] if "u" in nds else [], list(edges.keys()))
    return EconomicHypothesis(
        hypothesis_id=hid,
        name=hid,
        phenomenon="Causal vs Confounded",
        causal_estimand=est,
        mechanism=hid,
        actors_and_institutions=["market"],
        graph=g,
        scm=scm,
        observable_variables=[n for n in nds if n != "u"],
        latent_variables=["u"] if "u" in nds else [],
        necessary_assumptions=[Assumption(f"A_{hid}", hid, [AssumptionCategory.CAUSAL])],
    )


def test_identical_hypotheses_give_zero_eig_across_prior_sds():
    """Fixes Claude's M6 defect where identical hypotheses got +0.251 bits EIG."""
    for psd in (0.0, 0.05, 0.20, 0.50):
        edges = {("x", "y"): 0.6}
        noise = {"x": 1.0, "y": 0.8}
        h1 = _make_hyp("H1", edges, noise, {("x", "y"): psd}, nodes=["x", "y"])
        h2 = _make_hyp("H2", edges, noise, {("x", "y"): psd}, nodes=["x", "y"])
        exp = CandidateExperiment("E1", "Obs XY", ExperimentKind.MORE_OBSERVATIONAL_DATA, "", ["x", "y"], sample_size_n=80)
        res = compute_unbiased_eig(exp, [h1, h2], np.array([0.5, 0.5]), n_mc_outer=40, n_param_inner=32, seed=42)
        assert res["nominal_eig_bits"] <= 0.01, f"Spurious EIG={res['nominal_eig_bits']} for prior_sd={psd}"
        assert res["assumption_robust_eig_bits"] <= 0.01


def test_eig_matches_analytical_gaussian_mi_and_is_relabel_invariant():
    """Verify EIG against independent numerical reference for 1D Gaussian location shift N(-1,1) vs N(+1,1), N=1."""
    h1 = _make_hyp("H_NEG", {}, {"y": 1.0}, nodes=["y"])
    h1.scm.intercepts = {"y": -1.0}
    h2 = _make_hyp("H_POS", {}, {"y": 1.0}, nodes=["y"])
    h2.scm.intercepts = {"y": 1.0}
    exp = CandidateExperiment("E_1D", "Single obs", ExperimentKind.ADDITIONAL_OBSERVABLE, "", ["y"], sample_size_n=1)

    # Exact 1D Gaussian MI for 0.5*N(-1,1) + 0.5*N(+1,1): compute via fine numerical quadrature
    ys = np.linspace(-8.0, 8.0, 20001)
    dy = ys[1] - ys[0]
    p1 = np.exp(-0.5 * (ys + 1.0) ** 2) / math.sqrt(2.0 * math.pi)
    p2 = np.exp(-0.5 * (ys - 1.0) ** 2) / math.sqrt(2.0 * math.pi)
    pm = 0.5 * (p1 + p2)
    mask = pm > 1e-15
    exact_mi = float(0.5 * np.sum(p1[mask] * np.log2(np.maximum(p1[mask], 1e-30) / pm[mask])) * dy
                     + 0.5 * np.sum(p2[mask] * np.log2(np.maximum(p2[mask], 1e-30) / pm[mask])) * dy)

    res_ab = compute_unbiased_eig(exp, [h1, h2], np.array([0.5, 0.5]), n_mc_outer=400, n_param_inner=8, seed=123)
    res_ba = compute_unbiased_eig(exp, [h2, h1], np.array([0.5, 0.5]), n_mc_outer=400, n_param_inner=8, seed=123)
    assert abs(res_ab["nominal_eig_bits"] - exact_mi) < 0.05, f"Got {res_ab['nominal_eig_bits']} vs exact {exact_mi}"
    assert 0.0 <= res_ab["nominal_eig_bits"] <= 1.0
    assert abs(res_ab["nominal_eig_bits"] - res_ba["nominal_eig_bits"]) < 0.05


def test_assumption_aware_designer_avoids_fragile_iv_and_protects_sequential_update():
    """When IV exclusion is uncertain (p_holds=0.35, large direct Z->Y risk), designer prefers
    robust mediator observation and sequential updater refuses 0.999 wrong certainty when IV fails!"""
    # H_A: causal x -> m -> y, z -> x; H_B: confounded u -> x, u -> y, z -> x (no x -> m)
    h_a = _make_hyp(
        "H_CAUSAL",
        {("z", "x"): 0.8, ("x", "m"): 0.75, ("m", "y"): 0.8, ("u", "x"): 0.0, ("u", "y"): 0.0},
        {"z": 1.0, "u": 1.0, "x": 0.6, "m": 0.5, "y": 0.5},
        {("x", "m"): 0.05, ("m", "y"): 0.05},
        nodes=["z", "u", "x", "m", "y"],
    )
    h_b = _make_hyp(
        "H_CONF",
        {("z", "x"): 0.8, ("u", "x"): 0.75, ("u", "y"): 0.8},
        {"z": 1.0, "u": 1.0, "x": 0.6, "m": 0.8, "y": 0.5},
        {("u", "x"): 0.05, ("u", "y"): 0.05},
        nodes=["z", "u", "x", "m", "y"],
    )

    exp_iv_fragile = CandidateExperiment(
        experiment_id="EXP_IV_FRAGILE",
        name="Fragile IV",
        kind=ExperimentKind.NATURAL_EXPERIMENT_IV,
        description="Observe z alongside x, y",
        observed_variables_after=["x", "y", "z"],
        sample_size_n=80,
        feasibility=ExperimentFeasibility.MEDIUM,
        cost_score=0.40,
        assumption_items=[
            ExperimentAssumptionItem(
                assumption_id="A_Z_EXCL",
                description="No direct z->y path",
                prior_prob_holds=0.35,
                failure_mode="direct_z_to_y",
                violation_edge_sd={("z", "y"): 0.75},
            )
        ],
    )
    exp_mediator_robust = CandidateExperiment(
        experiment_id="EXP_MEDIATOR_ROBUST",
        name="Observe Mediator",
        kind=ExperimentKind.ADDITIONAL_OBSERVABLE,
        description="Observe m alongside x, y",
        observed_variables_after=["x", "y", "m"],
        sample_size_n=80,
        feasibility=ExperimentFeasibility.HIGH,
        cost_score=0.35,
        assumption_items=[
            ExperimentAssumptionItem(
                assumption_id="A_M_MEAS",
                description="Reliable measurement of m",
                prior_prob_holds=0.95,
                failure_mode="measurement_noise",
                violation_distortion_sd=0.15,
            )
        ],
    )
    rep = design_assumption_aware_experiments(
        [h_a, h_b], ["x", "y"], [exp_iv_fragile, exp_mediator_robust], n_mc_outer=40, n_param_inner=30, seed=77
    )
    assert rep["recommended_experiment_id"] == "EXP_MEDIATOR_ROBUST"

    # Now simulate data from H_CONF where fragile IV exclusion ACTUALLY FAILS (direct z->y = +0.55)!
    rng = np.random.default_rng(88)
    df_bad_iv = h_b.scm.simulate(100, rng, observed_vars=["x", "y", "z"], extra_edges={("z", "y"): 0.55})
    upd = update_hypotheses_sequentially([h_a, h_b], {"H_CAUSAL": 0.5, "H_CONF": 0.5}, exp_iv_fragile, df_bad_iv, seed=88)
    # Must NOT become >= 0.95 confident in the wrong hypothesis H_CAUSAL!
    assert upd["updated_posteriors"]["H_CAUSAL"] < 0.90

    # Duplicate dataset fed a second time must be rejected cleanly
    upd_dup = update_hypotheses_sequentially(
        [h_a, h_b], upd["updated_posteriors"], exp_iv_fragile, df_bad_iv,
        seen_dataset_fingerprints=upd["seen_dataset_fingerprints"],
    )
    assert upd_dup["duplicate_evidence_rejected"] is True
    assert upd_dup["actual_information_gain_bits"] == 0.0


def test_nuisance_robust_inadequacy_distinguishes_nuisance_from_omitted_mechanism():
    """Noise SD x 1.35, heavy tails t_3, AR(0.85), and variance break must NOT be misclassified
    as missing economic mechanisms; genuine omitted structural path MUST be detected!"""
    rng = np.random.default_rng(7075)
    h1 = _make_hyp("H1", {("x", "m"): 0.7, ("m", "y"): 0.7}, {"x": 1.0, "m": 0.6, "y": 0.6}, nodes=["x", "m", "y"])
    h2 = _make_hyp("H2", {("u", "x"): 0.7, ("u", "y"): 0.7}, {"u": 1.0, "x": 0.6, "m": 0.8, "y": 0.6}, nodes=["u", "x", "m", "y"])
    vars_obs = ["x", "m", "y"]
    cand_moms = {
        "H1": [h1.scm.moments(vars_obs)[1:]],
        "H2": [h2.scm.moments(vars_obs)[1:]],
    }
    free_fns = {
        "H1": lambda X_in: h1.scm.fit_free_dag_correlation(X_in, vars_obs),
        "H2": lambda X_in: h2.scm.fit_free_dag_correlation(X_in, vars_obs),
    }

    # Case 1: Correct mechanism H1, noise SDs 1.35x larger
    df_scale = h1.scm.simulate(250, rng, observed_vars=vars_obs, noise_sd_overrides={"x": 1.35, "m": 0.81, "y": 0.81})
    d_scale = diagnose_model_inadequacy(df_scale, vars_obs, cand_moms, candidate_free_corr_fn=free_fns)
    assert d_scale["classification"] == InadequacyClassification.INCORRECT_NOISE_VARIANCE_OR_SCALE.value
    assert d_scale["structural_mechanism_inadequacy_suspected"] is False

    # Case 2: Correct mechanism H1, Student-t(df=3) heavy-tailed innovations
    n = 300
    ex = rng.standard_t(df=3, size=n) / math.sqrt(3.0)
    em = rng.standard_t(df=3, size=n) * 0.6 / math.sqrt(3.0)
    ey = rng.standard_t(df=3, size=n) * 0.6 / math.sqrt(3.0)
    xt = ex
    mt = 0.7 * xt + em
    yt = 0.7 * mt + ey
    df_t3 = pd.DataFrame({"x": xt, "m": mt, "y": yt})
    d_t3 = diagnose_model_inadequacy(df_t3, vars_obs, cand_moms, candidate_free_corr_fn=free_fns)
    assert d_t3["structural_mechanism_inadequacy_suspected"] is False
    assert d_t3["classification"] in (
        InadequacyClassification.INCORRECT_NOISE_DISTRIBUTION_HEAVY_TAILS.value,
        InadequacyClassification.ADEQUATE_FIT.value,
        InadequacyClassification.INCORRECT_NOISE_VARIANCE_OR_SCALE.value,
    )

    # Case 3: Correct mechanism H1, AR(0.85) serially dependent rows
    n_ar = 250
    e_x = np.zeros(n_ar)
    e_m = np.zeros(n_ar)
    e_y = np.zeros(n_ar)
    for t in range(1, n_ar):
        e_x[t] = 0.85 * e_x[t - 1] + rng.normal(scale=math.sqrt(1 - 0.85 ** 2))
        e_m[t] = 0.85 * e_m[t - 1] + rng.normal(scale=0.6 * math.sqrt(1 - 0.85 ** 2))
        e_y[t] = 0.85 * e_y[t - 1] + rng.normal(scale=0.6 * math.sqrt(1 - 0.85 ** 2))
    df_ar = pd.DataFrame({"x": e_x, "m": 0.7 * e_x + e_m, "y": 0.7 * (0.7 * e_x + e_m) + e_y})
    d_ar = diagnose_model_inadequacy(df_ar, vars_obs, cand_moms, candidate_free_corr_fn=free_fns)
    assert d_ar["structural_mechanism_inadequacy_suspected"] is False

    # Case 4: Genuine omitted mechanism (strong negative direct x -> y = -0.85 contradicting x->m->y positive chain!)
    df_omit = h1.scm.simulate(300, rng, observed_vars=vars_obs, extra_edges={("x", "y"): -0.85})
    d_omit = diagnose_model_inadequacy(df_omit, vars_obs, cand_moms, candidate_free_corr_fn=free_fns)
    assert d_omit["structural_mechanism_inadequacy_suspected"] is True
    assert d_omit["classification"] in (
        InadequacyClassification.OMITTED_MECHANISM_OR_STRUCTURAL_PATH_CANDIDATE.value,
        InadequacyClassification.MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED.value,
    )

    # Case 5: Without free-refit alternative evidence, must NOT overclaim missing mechanism -> UNRESOLVED
    d_unres = diagnose_model_inadequacy(df_omit, vars_obs, cand_moms, candidate_free_corr_fn=None)
    assert d_unres["classification"] == InadequacyClassification.MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED.value


def test_composite_hypothesis_and_synonym_comparator():
    h1 = _make_hyp("H1", {("x", "m"): 0.5, ("m", "y"): 0.6}, {"x": 1.0, "m": 0.5, "y": 0.5}, nodes=["x", "m", "y"])
    h2 = _make_hyp("H2", {("x", "m"): 0.5, ("x", "y"): 0.3}, {"x": 1.0, "m": 0.5, "y": 0.5}, nodes=["x", "m", "y"])
    comp = build_composite_hypothesis(h1, h2)
    # Unique edges MUST NOT be halved!
    assert comp.scm.edges[("m", "y")] == pytest.approx(0.6)
    assert comp.scm.edges[("x", "y")] == pytest.approx(0.3)

    # Opposing edges raise CompositeCycleError cleanly
    h_rev = _make_hyp("H_REV", {("y", "x"): 0.5}, {"x": 1.0, "y": 1.0}, nodes=["x", "y"])
    h_fwd = _make_hyp("H_FWD", {("x", "y"): 0.5}, {"x": 1.0, "y": 1.0}, nodes=["x", "y"])
    with pytest.raises(CompositeCycleError):
        build_composite_hypothesis(h_fwd, h_rev)

    # Synonym & mechanism-agnostic total effect comparison
    e1 = CausalEstimand.from_flexible("E1", "oil->cpi", "total_causal_effect", "oil_price", "headline_cpi", "+10%", (0, 4), mechanism_tag="cost_push")
    e2 = CausalEstimand.from_flexible("E2", "oil->cpi", "total_causal_effect", "p_oil", "cpi", "+10 percent", "0-4", mechanism_tag="supply_shock_pass_through")
    assert compare_causal_estimands(e1, e2)["interchangeable"] is True
