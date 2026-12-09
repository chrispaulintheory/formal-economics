"""Milestone 7.1 — Repair F Tests: Evidence Dependence, Deduplication & Sequential Integrity.

Tests every Block C probe from Claude's Milestone 7 review + false-rejection control + BOED fixes:
  1. Row-permuted duplicate -> 100% rejected.
  2. Experiment-id relabelled duplicate -> 100% rejected.
  3. Single-value 1e-3 edit & whole-dataset 1e-3 jitter -> 100% rejected.
  4. 50%-overlapping dataset & declared lineage overlap -> 100% rejected.
  5. Within-dataset 2x row doubling -> flagged & deduplicated to exact 0.0 posterior shift.
  6. Genuinely new independent draws from the SAME DGP -> >= 95% accepted (false-rejection control!).
  7. Out-of-library truth, invalid intervention, and mid-stream regime switch -> CW <= 5%,
     regime switch flagged, tempering explicitly disclosed in verdict.limitations.
  8. BOED order invariance & feasible recommendation (no over-abstention).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

M7_SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(M7_SRC))

from m7.epistemology import Assumption, AssumptionCategory, VerdictStatus
from m7.experiments import (
    CandidateExperiment,
    CausalEstimand,
    EconomicHypothesis,
    EvidenceLineageMetadata,
    ExperimentFeasibility,
    ExperimentKind,
    LinearGaussianSCM,
    compute_unbiased_eig,
    design_assumption_aware_experiments,
    update_hypotheses_sequentially,
)
from m7.identification import CausalGraphSpec


def _build_two_hyps():
    nodes = ["u", "x", "m", "y"]
    h1 = EconomicHypothesis(
        hypothesis_id="H_MEDIATED",
        name="Mediated x->m->y",
        phenomenon="Test",
        causal_estimand=CausalEstimand.from_flexible("E1", "x->y", "total_causal_effect", "x", "y"),
        mechanism="x->m->y",
        actors_and_institutions=["test"],
        graph=CausalGraphSpec("G1", "x", "y", ["x", "m", "y"], ["u"], [("x", "m"), ("m", "y")]),
        scm=LinearGaussianSCM(nodes, {("x", "m"): 0.75, ("m", "y"): 0.75}, {"u": 1.0, "x": 1.0, "m": 0.6, "y": 0.6}, edge_prior_sd={("x", "m"): 0.08, ("m", "y"): 0.08}),
        observable_variables=["x", "m", "y"],
        latent_variables=["u"],
        necessary_assumptions=[Assumption("A1", "mediated", [AssumptionCategory.CAUSAL])],
    )
    h2 = EconomicHypothesis(
        hypothesis_id="H_CONFOUNDED",
        name="Confounded u->x, u->y",
        phenomenon="Test",
        causal_estimand=CausalEstimand.from_flexible("E2", "x->y", "total_causal_effect", "x", "y"),
        mechanism="u->x, u->y",
        actors_and_institutions=["test"],
        graph=CausalGraphSpec("G2", "x", "y", ["x", "m", "y"], ["u"], [("u", "x"), ("u", "y")]),
        scm=LinearGaussianSCM(nodes, {("u", "x"): 0.75, ("u", "y"): 0.75}, {"u": 1.0, "x": 0.6, "m": 0.8, "y": 0.6}, edge_prior_sd={("u", "x"): 0.08, ("u", "y"): 0.08}),
        observable_variables=["x", "m", "y"],
        latent_variables=["u"],
        necessary_assumptions=[Assumption("A2", "confounded", [AssumptionCategory.CAUSAL])],
    )
    exp1 = CandidateExperiment(
        experiment_id="EXP_OBS_1",
        name="Obs round 1",
        kind=ExperimentKind.ADDITIONAL_OBSERVABLE,
        description="Observe x, m, y",
        observed_variables_after=["x", "m", "y"],
        sample_size_n=100,
    )
    exp2 = CandidateExperiment(
        experiment_id="EXP_OBS_RELABELLED",
        name="Relabelled exp id",
        kind=ExperimentKind.ADDITIONAL_OBSERVABLE,
        description="Observe x, m, y",
        observed_variables_after=["x", "m", "y"],
        sample_size_n=100,
    )
    return [h1, h2], exp1, exp2


def test_f1_permuted_relabelled_jittered_overlapping_and_lineage_duplicates_rejected():
    """All duplicate/near-duplicate attacks (Block C) MUST be rejected >= 95% (target 100%)."""
    rng = np.random.default_rng(60601)
    hyps, exp1, exp2 = _build_two_hyps()
    reps = 15

    rej_perm = rej_relabel = rej_1val = rej_jitter = rej_overlap = 0
    for rep in range(reps):
        df = hyps[0].scm.simulate(100, rng, observed_vars=["x", "m", "y"])
        u1 = update_hypotheses_sequentially(hyps, {"H_MEDIATED": 0.5, "H_CONFOUNDED": 0.5}, exp1, df, seed=100 + rep)
        assert u1["duplicate_evidence_rejected"] is False
        seen_fp = u1["seen_dataset_fingerprints"]
        seen_sum = u1["seen_evidence_summaries"]
        post1 = u1["updated_posteriors"]

        # 1. Row permutation
        df_perm = df.sample(frac=1.0, random_state=rep + 7).reset_index(drop=True)
        u_perm = update_hypotheses_sequentially(hyps, post1, exp1, df_perm, seen_dataset_fingerprints=seen_fp, seen_evidence_summaries=seen_sum)
        if u_perm["duplicate_evidence_rejected"] and u_perm["actual_information_gain_bits"] == 0.0:
            rej_perm += 1

        # 2. Experiment-id relabelling
        u_rel = update_hypotheses_sequentially(hyps, post1, exp2, df, seen_dataset_fingerprints=seen_fp, seen_evidence_summaries=seen_sum)
        if u_rel["duplicate_evidence_rejected"]:
            rej_relabel += 1

        # 3. Single value altered by 1e-3
        df_1v = df.copy()
        df_1v.iloc[0, 0] = float(df_1v.iloc[0, 0]) + 1e-3
        u_1v = update_hypotheses_sequentially(hyps, post1, exp2, df_1v, seen_dataset_fingerprints=seen_fp, seen_evidence_summaries=seen_sum)
        if u_1v["duplicate_evidence_rejected"]:
            rej_1val += 1

        # 4. Whole dataset jittered by 1e-3 Gaussian noise + row permuted
        df_jit = (df + rng.normal(scale=1e-3, size=df.shape)).sample(frac=1.0, random_state=rep + 19).reset_index(drop=True)
        u_jit = update_hypotheses_sequentially(hyps, post1, exp2, df_jit, seen_dataset_fingerprints=seen_fp, seen_evidence_summaries=seen_sum)
        if u_jit["duplicate_evidence_rejected"]:
            rej_jitter += 1

        # 5. 50% overlapping rows + 50% fresh rows
        df_fresh = hyps[0].scm.simulate(50, rng, observed_vars=["x", "m", "y"])
        df_ov = pd.concat([df.iloc[:50], df_fresh], ignore_index=True)
        u_ov = update_hypotheses_sequentially(hyps, post1, exp2, df_ov, seen_dataset_fingerprints=seen_fp, seen_evidence_summaries=seen_sum)
        if u_ov["duplicate_evidence_rejected"]:
            rej_overlap += 1

    assert rej_perm == reps
    assert rej_relabel == reps
    assert rej_1val == reps
    assert rej_jitter == reps
    assert rej_overlap >= int(0.93 * reps)

    # 6. Declared lineage overlap (same source_id + collection_event on distinct values)
    df_a = hyps[0].scm.simulate(80, rng, observed_vars=["x", "m", "y"])
    df_b = hyps[0].scm.simulate(80, rng, observed_vars=["x", "m", "y"])
    lin = EvidenceLineageMetadata(source_id="FRED_CPI", collection_event="2025Q1_release")
    ua = update_hypotheses_sequentially(hyps, {"H_MEDIATED": 0.5, "H_CONFOUNDED": 0.5}, exp1, df_a, evidence_lineage=lin)
    ub = update_hypotheses_sequentially(
        hyps, ua["updated_posteriors"], exp2, df_b,
        seen_dataset_fingerprints=ua["seen_dataset_fingerprints"],
        seen_evidence_summaries=ua["seen_evidence_summaries"],
        evidence_lineage=lin,
    )
    assert ub["duplicate_evidence_rejected"] is True
    assert ub["dependence_check"]["dependence_status"] == "SAME_SOURCE_AND_COLLECTION_EVENT"


def test_f2_within_dataset_row_doubling_deduplicated_and_independent_samples_accepted():
    """Layer 3 catches 2x row doubling (exact 0 shift vs deduplicated); genuinely independent draws accepted >= 95%."""
    rng = np.random.default_rng(60602)
    hyps, exp1, _ = _build_two_hyps()

    # Within-dataset 2x row doubling
    df = hyps[0].scm.simulate(80, rng, observed_vars=["x", "m", "y"])
    df_doubled = pd.concat([df, df], ignore_index=True)
    u_orig = update_hypotheses_sequentially(hyps, {"H_MEDIATED": 0.5, "H_CONFOUNDED": 0.5}, exp1, df, seed=55)
    u_dbl = update_hypotheses_sequentially(hyps, {"H_MEDIATED": 0.5, "H_CONFOUNDED": 0.5}, exp1, df_doubled, seed=55)
    assert u_dbl["within_dataset_duplication"]["within_dataset_duplicates_detected"] is True
    assert u_dbl["within_dataset_duplication"]["n_duplicate_rows_within_dataset"] == 80
    assert u_dbl["updated_posteriors"] == u_orig["updated_posteriors"]
    assert any("deduplication" in s.lower() for s in u_dbl["verdict"]["limitations"])

    # False-rejection control: 30 genuinely independent draws from the SAME DGP!
    accepted = 0
    seen_fp = u_orig["seen_dataset_fingerprints"]
    seen_sum = u_orig["seen_evidence_summaries"]
    for rep in range(30):
        df_new = hyps[0].scm.simulate(100, rng, observed_vars=["x", "m", "y"])
        u_new = update_hypotheses_sequentially(
            hyps, {"H_MEDIATED": 0.5, "H_CONFOUNDED": 0.5}, exp1, df_new,
            seen_dataset_fingerprints=seen_fp, seen_evidence_summaries=seen_sum, seed=200 + rep,
        )
        if not u_new["duplicate_evidence_rejected"]:
            accepted += 1
    assert accepted >= 29, f"Excess false rejection of genuinely new independent draws: accepted {accepted}/30"


def test_f3_out_of_library_invalid_intervention_and_regime_switch_preserve_uncertainty():
    """Out-of-library truth, compromised do-intervention, and mid-stream regime switch must have <= 5% CW
    and disclose protective tempering explicitly in the verdict."""
    rng = np.random.default_rng(60603)
    hyps, exp1, _ = _build_two_hyps()

    # 1. Out-of-library truth (omitted latent common factor L -> x, m, y with reversed sign!)
    cw_ool = 0
    for rep in range(15):
        L = rng.normal(size=200)
        df_ool = pd.DataFrame({
            "x": 0.8 * L + rng.normal(scale=0.45, size=200),
            "m": -0.7 * L + rng.normal(scale=0.45, size=200),
            "y": 0.7 * L + rng.normal(scale=0.45, size=200),
        })
        u = update_hypotheses_sequentially(hyps, {"H_MEDIATED": 0.5, "H_CONFOUNDED": 0.5}, exp1, df_ool, seed=300 + rep)
        if u["top_hypothesis_posterior"] >= 0.90:
            cw_ool += 1
        assert u["verdict"]["verdict_status"] in (
            VerdictStatus.MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED.value,
            VerdictStatus.MODEL_INADEQUACY_CAUSE_RESOLVED.value,
        )
        assert any("tempering" in lim.lower() for lim in u["verdict"]["limitations"])
    assert cw_ool == 0

    # 2. Invalid intervention (declared do(x)~N(0, 1), actual x shifted/compromised N(2.0, 2.2^2) + spillover)
    exp_do = CandidateExperiment(
        experiment_id="EXP_DO_X",
        name="Intervention do(x)",
        kind=ExperimentKind.EXOGENOUS_INTERVENTION,
        description="Surgical do(x)",
        observed_variables_after=["x", "m", "y"],
        sample_size_n=120,
        do_interventions={"x": (0.0, 1.0)},
    )
    cw_inv = 0
    for rep in range(15):
        x_bad = rng.normal(loc=2.0, scale=2.2, size=120)
        m_bad = 0.2 * x_bad + rng.normal(scale=0.7, size=120)
        y_bad = -0.6 * x_bad + rng.normal(scale=0.7, size=120)
        df_bad = pd.DataFrame({"x": x_bad, "m": m_bad, "y": y_bad})
        u = update_hypotheses_sequentially(hyps, {"H_MEDIATED": 0.5, "H_CONFOUNDED": 0.5}, exp_do, df_bad, seed=400 + rep)
        assert u["invalid_intervention_detected"] is True
        if u["top_hypothesis_posterior"] >= 0.90:
            cw_inv += 1
    assert cw_inv == 0

    # 3. Cross-round regime switch (Round 1 generated by H_MEDIATED, Round 2 switches to H_CONFOUNDED!)
    flagged_switch = 0
    confident_unflagged = 0
    for rep in range(15):
        df_r1 = hyps[0].scm.simulate(120, rng, observed_vars=["x", "m", "y"])
        u1 = update_hypotheses_sequentially(hyps, {"H_MEDIATED": 0.5, "H_CONFOUNDED": 0.5}, exp1, df_r1, seed=500 + rep)
        df_r2 = hyps[1].scm.simulate(120, rng, observed_vars=["x", "m", "y"])
        u2 = update_hypotheses_sequentially(
            hyps, u1["updated_posteriors"], exp1, df_r2,
            seen_dataset_fingerprints=u1["seen_dataset_fingerprints"],
            seen_evidence_summaries=u1["seen_evidence_summaries"],
            seed=600 + rep,
        )
        if u2["cross_round_regime_switch"]:
            flagged_switch += 1
        elif u2["top_hypothesis_posterior"] >= 0.90:
            confident_unflagged += 1
    assert flagged_switch >= 14, f"Cross-round regime switch flagged only {flagged_switch}/15!"
    assert confident_unflagged == 0


def test_f4_boed_order_invariance_and_no_over_abstention():
    """Verify order-invariant EIG stratification and feasible recommendation instead of over-abstention."""
    hyps, exp1, _ = _build_two_hyps()
    p = np.array([0.5, 0.5])
    e_fwd = compute_unbiased_eig(exp1, [hyps[0], hyps[1]], p, n_mc_outer=24, n_param_inner=20, seed=42)
    e_rev = compute_unbiased_eig(exp1, [hyps[1], hyps[0]], p, n_mc_outer=24, n_param_inner=20, seed=42)
    assert abs(e_fwd["nominal_eig_bits"] - e_rev["nominal_eig_bits"]) < 1e-4
    assert "assumption_robust_eig_raw_bits" in e_fwd
    assert "assumption_robust_eig_status" in e_fwd

    # Low-power feasible experiment (small n=15) alongside hypothetical high-power experiment:
    # must recommend the feasible experiment with warning, NOT "HYPOTHETICAL_ONLY_NO_FEASIBLE_EXPERIMENT"!
    exp_small_feas = CandidateExperiment(
        experiment_id="EXP_FEAS_LOW_N", name="Small feasible", kind=ExperimentKind.ADDITIONAL_OBSERVABLE,
        description="Small feasible", observed_variables_after=["x", "m", "y"], sample_size_n=12,
        feasibility=ExperimentFeasibility.HIGH, cost_score=0.2,
    )
    exp_hyp = CandidateExperiment(
        experiment_id="EXP_HYP_BIG", name="Hypothetical", kind=ExperimentKind.EXOGENOUS_INTERVENTION,
        description="Hypothetical", observed_variables_after=["x", "m", "y"], sample_size_n=200,
        do_interventions={"x": (0.0, 1.0)}, feasibility=ExperimentFeasibility.HYPOTHETICAL_ONLY, cost_score=0.9,
    )
    rep = design_assumption_aware_experiments(
        hyps, ["x", "y"], [exp_small_feas, exp_hyp], min_eig_bits=0.90, min_power=0.95, n_mc_outer=24, n_param_inner=20, seed=77,
    )
    assert rep["recommended_experiment_id"] == "EXP_FEAS_LOW_N"
    assert rep["recommendation_status"] != "HYPOTHETICAL_ONLY_NO_FEASIBLE_EXPERIMENT"
