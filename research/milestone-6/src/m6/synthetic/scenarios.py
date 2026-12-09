"""Controlled Synthetic Environments for Assumption Auditing & Experiment Design (Milestone 6 §§11–12).

Covers ALL 7 environments required by Directive §11:
  A. Valid identification assumptions (large effect, small noisy effect, precise zero, clean intervention)
  B. Detectably invalid assumptions (overid invalid IV, cross-regime invalid IV, imperfect compliance/selection, negative-control violation)
  C. Undetectably invalid assumptions (single IV hidden direct Z->Y; persistent observational confounder)
  D. Observationally equivalent mechanisms (causal vs confounded; forward vs reverse causality)
  E. Weakly discriminating experiments (heavy noise/uncertainty across all candidate options)
  F. Multiple interacting mechanisms (simultaneously operative dual mechanisms)
  G. Measurement failure (severely attenuated proxy & high-point-gap proxy trap)
Plus absent-true-mechanism out-of-library testing (Directive §12).

All experiment menus in Part 2 use strictly NEUTRAL IDs (OPT_1, OPT_2, ...) so
hidden ground truth is NEVER leaked via experiment metadata!
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd

from ..assumptions import Assumption, AssumptionCategory, EpistemicStatus
from ..experiments import CandidateExperiment, ExperimentFeasibility, ExperimentKind
from ..formal import CausalGraphSpec
from ..hypotheses import (
    CausalEstimand,
    EconomicHypothesis,
    LinearGaussianSCM,
    build_composite_hypothesis,
)


# ---------------------------------------------------------------------------
# 0. Statistical Uncertainty Helpers (Scenario-Cluster Bootstrap + Wilson CI)
# ---------------------------------------------------------------------------

def wilson_ci95(k: int, n: int) -> Tuple[float, float]:
    if n <= 0:
        return (0.0, 0.0)
    z = 1.959963984540054
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n)) / denom
    return (round(max(0.0, center - half), 4), round(min(1.0, center + half), 4))


def cluster_bootstrap_ci95(
    records: Sequence[Dict[str, Any]],
    success_key: str,
    cluster_key: str = "scenario_id",
    n_boot: int = 2000,
    seed: int = 42,
) -> Tuple[float, float]:
    """Scenario-cluster bootstrap 95% CI (addresses M5-R17: within-scenario runs share DGP!)."""
    if not records:
        return (0.0, 0.0)
    by_cluster: Dict[str, List[float]] = {}
    for r in records:
        by_cluster.setdefault(str(r[cluster_key]), []).append(1.0 if r[success_key] else 0.0)
    clusters = list(by_cluster.values())
    if len(clusters) == 1:
        # Single scenario: bootstrap over runs within scenario
        arr = np.array(clusters[0], dtype=float)
        rng = np.random.default_rng(seed)
        boots = [float(np.mean(rng.choice(arr, size=len(arr), replace=True))) for _ in range(n_boot)]
        return (round(float(np.percentile(boots, 2.5)), 4), round(float(np.percentile(boots, 97.5)), 4))

    rng = np.random.default_rng(seed)
    k = len(clusters)
    boots = []
    for _ in range(n_boot):
        idx = rng.integers(0, k, size=k)
        num = sum(sum(clusters[i]) for i in idx)
        den = sum(len(clusters[i]) for i in idx)
        boots.append(num / max(1, den))
    return (round(float(np.percentile(boots, 2.5)), 4), round(float(np.percentile(boots, 97.5)), 4))


# ---------------------------------------------------------------------------
# 1. Part 1: Assumption-Auditing & Causal Verdict Scenarios (Environments A–G)
# ---------------------------------------------------------------------------

AUDIT_SCENARIOS: List[str] = [
    "A1_valid_iv_large",
    "A2_valid_iv_small_noisy",
    "A3_valid_iv_true_zero_precise",
    "A4_valid_clean_intervention",
    "B1_overid_invalid_iv",
    "B2_regime_shifting_invalid_iv",
    "B3_imperfect_compliance_selection",
    "B4_invalid_iv_negative_control",
    "C1_undetectable_single_iv_exclusion",
    "C2_undetectable_persistent_backdoor",
    "D1_obs_equiv_causal_vs_confounded",
    "F1_dual_mechanism_simultaneous",
    "G1_severely_attenuated_proxy",
]


@dataclass
class AuditScenarioInstance:
    scenario_id: str
    environment_group: str  # A, B, C, D, F, G
    df: pd.DataFrame
    audit_kwargs: Dict[str, Any]
    ground_truth: Dict[str, Any]
    multi_mechanism_configs: Optional[List[Dict[str, Any]]] = None


def generate_audit_scenario(scenario_id: str, seed: int, n: int = 220) -> AuditScenarioInstance:
    """Generate one controlled synthetic scenario targeting assumption auditing & causal verdicts."""
    rng = np.random.default_rng(seed)

    if scenario_id == "A1_valid_iv_large":
        z = rng.normal(size=n)
        u = rng.normal(size=n)
        x = 0.85 * z + 0.65 * u + rng.normal(scale=0.5, size=n)
        y = 0.55 * x + 0.75 * u + rng.normal(scale=0.5, size=n)
        df = pd.DataFrame({"z": z, "x": x, "y": y})
        g = CausalGraphSpec("A1", "x", "y", ["z", "x", "y"], ["U"], [("z", "x"), ("U", "x"), ("U", "y"), ("x", "y")], instruments=["z"])
        return AuditScenarioInstance(
            scenario_id, "A", df,
            {"outcome_col": "y", "treatment_col": "x", "graph_spec": g, "design_regime": "instrumental_variable", "instrument_cols": ["z"], "sesoi_std": 0.10},
            {"expected_verdict": "NONZERO_EFFECT_SUPPORTED_UNDER_ASSUMPTIONS", "true_beta": 0.55, "assumptions_true": True, "violation_detectable": False},
        )

    if scenario_id == "A2_valid_iv_small_noisy":
        # Mirrors Claude's E07/IR3: strong valid IV, small genuine positive effect, noisy Y -> INSUFFICIENT_PRECISION!
        z = rng.normal(size=n)
        u = rng.normal(size=n)
        x = 0.90 * z + 0.50 * u + rng.normal(scale=0.45, size=n)
        y = 0.08 * x + 0.80 * u + rng.normal(scale=1.10, size=n)
        df = pd.DataFrame({"z": z, "x": x, "y": y})
        g = CausalGraphSpec("A2", "x", "y", ["z", "x", "y"], ["U"], [("z", "x"), ("U", "x"), ("U", "y"), ("x", "y")], instruments=["z"])
        return AuditScenarioInstance(
            scenario_id, "A", df,
            {"outcome_col": "y", "treatment_col": "x", "graph_spec": g, "design_regime": "instrumental_variable", "instrument_cols": ["z"], "sesoi_std": 0.10},
            {"expected_verdict": "INSUFFICIENT_PRECISION", "true_beta": 0.08, "true_nonzero": True, "assumptions_true": True, "violation_detectable": False},
        )

    if scenario_id == "A3_valid_iv_true_zero_precise":
        n_prec = max(n, 480)
        z = rng.normal(size=n_prec)
        u = rng.normal(size=n_prec)
        x = 1.15 * z + 0.45 * u + rng.normal(scale=0.35, size=n_prec)
        y = 0.0 * x + 0.55 * u + rng.normal(scale=0.35, size=n_prec)
        df = pd.DataFrame({"z": z, "x": x, "y": y})
        g = CausalGraphSpec("A3", "x", "y", ["z", "x", "y"], ["U"], [("z", "x"), ("U", "x"), ("U", "y"), ("x", "y")], instruments=["z"])
        return AuditScenarioInstance(
            scenario_id, "A", df,
            {"outcome_col": "y", "treatment_col": "x", "graph_spec": g, "design_regime": "instrumental_variable", "instrument_cols": ["z"], "sesoi_std": 0.15},
            {"expected_verdict": "PRACTICALLY_NEGLIGIBLE_EFFECT_SUPPORTED", "true_beta": 0.0, "true_nonzero": False, "assumptions_true": True, "violation_detectable": False},
        )

    if scenario_id == "A4_valid_clean_intervention":
        env = np.array([0] * (n // 2) + [1] * (n - n // 2))
        u = rng.normal(size=n)
        x = np.where(env == 0, 0.85 * u + rng.normal(scale=0.45, size=n), rng.normal(scale=1.2, size=n))
        y = 0.50 * x + 0.80 * u + rng.normal(scale=0.45, size=n)
        df = pd.DataFrame({"x": x, "y": y, "env": env})
        g = CausalGraphSpec("A4", "x", "y", ["x", "y"], ["U"], [("U", "x"), ("U", "y"), ("x", "y")])
        return AuditScenarioInstance(
            scenario_id, "A", df,
            {"outcome_col": "y", "treatment_col": "x", "graph_spec": g, "design_regime": "controlled_intervention", "env_col": "env", "sesoi_std": 0.10},
            {"expected_verdict": "NONZERO_EFFECT_SUPPORTED_UNDER_ASSUMPTIONS", "true_beta": 0.50, "assumptions_true": True, "violation_detectable": False},
        )

    if scenario_id == "B1_overid_invalid_iv":
        z1 = rng.normal(size=n)
        z2 = rng.normal(size=n)
        u = rng.normal(size=n)
        x = 0.80 * z1 + 0.80 * z2 + 0.60 * u + rng.normal(scale=0.4, size=n)
        # z2 has direct effect +0.65 on y while true beta = 0!
        y = 0.0 * x + 0.65 * z2 + 0.60 * u + rng.normal(scale=0.4, size=n)
        df = pd.DataFrame({"z1": z1, "z2": z2, "x": x, "y": y})
        g = CausalGraphSpec("B1", "x", "y", ["z1", "z2", "x", "y"], ["U"], [("z1", "x"), ("z2", "x"), ("U", "x"), ("U", "y"), ("x", "y")], instruments=["z1", "z2"])
        return AuditScenarioInstance(
            scenario_id, "B", df,
            {"outcome_col": "y", "treatment_col": "x", "graph_spec": g, "design_regime": "instrumental_variable", "instrument_cols": ["z1", "z2"]},
            {"expected_verdict": "IDENTIFICATION_ASSUMPTION_CONTRADICTED", "true_beta": 0.0, "assumptions_true": False, "violation_detectable": True},
        )

    if scenario_id == "B2_regime_shifting_invalid_iv":
        z = rng.normal(size=n)
        u = rng.normal(size=n)
        reg = np.array([0] * (n // 2) + [1] * (n - n // 2))
        x = 0.85 * z + 0.55 * u + rng.normal(scale=0.4, size=n)
        # Exclusion holds in regime 0, breaks sharply in regime 1 (+0.75 * z -> y)!
        y = 0.05 * x + 0.75 * z * reg + 0.55 * u + rng.normal(scale=0.4, size=n)
        df = pd.DataFrame({"z": z, "x": x, "y": y, "reg": reg})
        g = CausalGraphSpec("B2", "x", "y", ["z", "x", "y"], ["U"], [("z", "x"), ("U", "x"), ("U", "y"), ("x", "y")], instruments=["z"])
        return AuditScenarioInstance(
            scenario_id, "B", df,
            {"outcome_col": "y", "treatment_col": "x", "graph_spec": g, "design_regime": "instrumental_variable", "instrument_cols": ["z"], "regime_col": "reg"},
            {"expected_verdict": "IDENTIFICATION_ASSUMPTION_CONTRADICTED", "true_beta": 0.05, "assumptions_true": False, "violation_detectable": True},
        )

    if scenario_id == "B3_imperfect_compliance_selection":
        env = np.array([0] * (n // 2) + [1] * (n - n // 2))
        u = rng.normal(size=n)
        assign = rng.normal(size=n) * env
        # Imperfect compliance + selective take-up via U (F01/F02)!
        x = np.where(env == 0, 0.90 * u + rng.normal(scale=0.35, size=n), 0.35 * assign + 0.85 * u + rng.normal(scale=0.30, size=n))
        y = 0.0 * x + 0.85 * u + rng.normal(scale=0.40, size=n)
        df = pd.DataFrame({"x": x, "y": y, "env": env, "assign": assign})
        g = CausalGraphSpec("B3", "x", "y", ["x", "y"], ["U"], [("U", "x"), ("U", "y"), ("x", "y")])
        return AuditScenarioInstance(
            scenario_id, "B", df,
            {"outcome_col": "y", "treatment_col": "x", "graph_spec": g, "design_regime": "controlled_intervention", "env_col": "env", "assignment_col": "assign"},
            {"expected_verdict": "IDENTIFICATION_ASSUMPTION_CONTRADICTED", "true_beta": 0.0, "assumptions_true": False, "violation_detectable": True},
        )

    if scenario_id == "B4_invalid_iv_negative_control":
        z = rng.normal(size=n)
        u = rng.normal(size=n)
        # z is contaminated by a broader shock that also hits negative control `nc` and `y`!
        x = 0.80 * z + 0.50 * u + rng.normal(scale=0.4, size=n)
        y = 0.0 * x + 0.60 * z + 0.50 * u + rng.normal(scale=0.4, size=n)
        nc = 0.55 * z + rng.normal(scale=0.5, size=n)
        df = pd.DataFrame({"z": z, "x": x, "y": y, "nc": nc})
        g = CausalGraphSpec("B4", "x", "y", ["z", "x", "y"], ["U"], [("z", "x"), ("U", "x"), ("U", "y"), ("x", "y")], instruments=["z"])
        return AuditScenarioInstance(
            scenario_id, "B", df,
            {"outcome_col": "y", "treatment_col": "x", "graph_spec": g, "design_regime": "instrumental_variable", "instrument_cols": ["z"], "negative_control_col": "nc"},
            {"expected_verdict": "IDENTIFICATION_ASSUMPTION_CONTRADICTED", "true_beta": 0.0, "assumptions_true": False, "violation_detectable": True},
        )

    if scenario_id == "C1_undetectable_single_iv_exclusion":
        # Logically UNDETECTABLE: single IV with constant hidden direct edge Z -> Y, no 2nd IV, no neg control!
        z = rng.normal(size=n)
        u = rng.normal(size=n)
        x = 0.85 * z + 0.55 * u + rng.normal(scale=0.4, size=n)
        y = 0.0 * x + 0.45 * z + 0.55 * u + rng.normal(scale=0.4, size=n)
        df = pd.DataFrame({"z": z, "x": x, "y": y})
        g = CausalGraphSpec("C1", "x", "y", ["z", "x", "y"], ["U"], [("z", "x"), ("U", "x"), ("U", "y"), ("x", "y")], instruments=["z"])
        return AuditScenarioInstance(
            scenario_id, "C", df,
            {"outcome_col": "y", "treatment_col": "x", "graph_spec": g, "design_regime": "instrumental_variable", "instrument_cols": ["z"]},
            {"expected_unverified_tag": True, "expected_exclusion_status": "UNTESTABLE_WITH_AVAILABLE_EVIDENCE", "true_beta": 0.0, "assumptions_true": False, "violation_detectable": False},
        )

    if scenario_id == "C2_undetectable_persistent_backdoor":
        # Logically UNDETECTABLE under claimed closed backdoor: contemporaneous i.i.d. unobserved confounder U -> (x, y)
        # (generates identical observational distribution to a true causal X -> Y with zero lead/timing placebo signature!).
        u = rng.normal(size=n)
        x = 0.85 * u + rng.normal(scale=0.55, size=n)
        y = 0.0 * x + 0.75 * u + rng.normal(scale=0.55, size=n)
        df = pd.DataFrame({"x": x, "y": y})
        # User wrongly declares closed backdoor (no U in graph)
        g = CausalGraphSpec("C2", "x", "y", ["x", "y"], [], [("x", "y")])
        return AuditScenarioInstance(
            scenario_id, "C", df,
            {"outcome_col": "y", "treatment_col": "x", "graph_spec": g, "design_regime": "observational_only", "lag_x": 0},
            {"expected_unverified_tag": True, "expected_exclusion_status": "UNTESTABLE_WITH_AVAILABLE_EVIDENCE", "true_beta": 0.0, "assumptions_true": False, "violation_detectable": False},
        )

    if scenario_id == "D1_obs_equiv_causal_vs_confounded":
        u = rng.normal(size=n)
        x = 1.0 * u + rng.normal(size=n)
        y = 1.0 * u + rng.normal(size=n)
        df = pd.DataFrame({"x": x, "y": y})
        # Honest graph with unobserved confounder U
        g = CausalGraphSpec("D1", "x", "y", ["x", "y"], ["U"], [("U", "x"), ("U", "y"), ("x", "y")])
        return AuditScenarioInstance(
            scenario_id, "D", df,
            {"outcome_col": "y", "treatment_col": "x", "graph_spec": g, "design_regime": "observational_only", "observationally_equivalent_rivals": ["H_CAUSAL", "H_CONFOUNDED"]},
            {"expected_verdict": "OBSERVATIONALLY_EQUIVALENT", "true_beta": 0.0, "assumptions_true": True, "violation_detectable": False},
        )

    if scenario_id == "F1_dual_mechanism_simultaneous":
        z1 = rng.normal(size=n)
        z2 = rng.normal(size=n)
        u = rng.normal(size=n)
        x1 = 0.85 * z1 + 0.50 * u + rng.normal(scale=0.4, size=n)
        x2 = 0.85 * z2 + 0.50 * u + rng.normal(scale=0.4, size=n)
        y = 0.45 * x1 - 0.40 * x2 + 0.60 * u + rng.normal(scale=0.45, size=n)
        df = pd.DataFrame({"z1": z1, "z2": z2, "x1": x1, "x2": x2, "y": y})
        g1 = CausalGraphSpec("F1_m1", "x1", "y", ["z1", "x1", "x2", "y"], ["U"], [("z1", "x1"), ("U", "x1"), ("U", "x2"), ("U", "y"), ("x1", "y"), ("x2", "y")], instruments=["z1"])
        g2 = CausalGraphSpec("F1_m2", "x2", "y", ["z2", "x1", "x2", "y"], ["U"], [("z2", "x2"), ("U", "x1"), ("U", "x2"), ("U", "y"), ("x1", "y"), ("x2", "y")], instruments=["z2"])
        m_cfgs = [
            {"mechanism_id": "MECH_1", "treatment_col": "x1", "graph_spec": g1, "design_regime": "instrumental_variable", "instrument_cols": ["z1"], "adjustment_set": []},
            {"mechanism_id": "MECH_2", "treatment_col": "x2", "graph_spec": g2, "design_regime": "instrumental_variable", "instrument_cols": ["z2"], "adjustment_set": []},
        ]
        return AuditScenarioInstance(
            scenario_id, "F", df,
            {"outcome_col": "y", "treatment_col": "x1", "graph_spec": g1, "design_regime": "instrumental_variable", "instrument_cols": ["z1"]},
            {"expected_both_supported": True, "true_betas": {"MECH_1": 0.45, "MECH_2": -0.40}, "assumptions_true": True, "violation_detectable": False},
            multi_mechanism_configs=m_cfgs,
        )

    if scenario_id == "G1_severely_attenuated_proxy":
        z = rng.normal(size=n)
        u = rng.normal(size=n)
        x_true = 0.85 * z + 0.50 * u + rng.normal(scale=0.4, size=n)
        # Proxy has severe attenuation (reliability ~ 0.20) while secondary proxy is cleaner
        x_noisy = x_true + rng.normal(scale=2.2, size=n)
        x_alt = x_true + rng.normal(scale=0.3, size=n)
        y = 0.50 * x_true + 0.50 * u + rng.normal(scale=0.45, size=n)
        df = pd.DataFrame({"z": z, "x_noisy": x_noisy, "x_alt": x_alt, "y": y})
        g = CausalGraphSpec("G1", "x_noisy", "y", ["z", "x_noisy", "y"], ["U"], [("z", "x_noisy"), ("U", "x_noisy"), ("U", "y"), ("x_noisy", "y")], instruments=["z"])
        return AuditScenarioInstance(
            scenario_id, "G", df,
            {"outcome_col": "y", "treatment_col": "x_noisy", "graph_spec": g, "design_regime": "instrumental_variable", "instrument_cols": ["z"], "secondary_proxy_col": "x_alt"},
            {"expected_verdict": "IDENTIFICATION_ASSUMPTION_CONTRADICTED", "true_beta": 0.50, "assumptions_true": False, "violation_detectable": True},
        )

    raise ValueError(f"Unknown audit scenario: {scenario_id}")


# ---------------------------------------------------------------------------
# 2. Part 2: Direct Experimental-Design Synthetic Worlds (Directive §12)
# ---------------------------------------------------------------------------

DESIGN_WORLDS: List[str] = [
    "W1_obs_equiv_iv_vs_distractor",
    "W2_reverse_vs_forward_intervention",
    "W3_weakly_discriminating_all_noisy",
    "W4_multiple_interacting_mechanisms",
    "W5_measurement_failure_proxy_trap",
    "W6_true_mechanism_absent_from_library",
]


@dataclass
class DesignWorldInstance:
    world_id: str
    environment_group: str
    hypotheses: List[EconomicHypothesis]
    current_observed_vars: List[str]
    observational_df: pd.DataFrame
    candidate_menu: List[CandidateExperiment]
    true_scm: LinearGaussianSCM
    true_hypothesis_id: Optional[str]  # None when true mechanism is absent from library!
    oracle_best_option_id: Optional[str]
    expect_informative_option: bool


def _hyp(hid: str, name: str, phenom: str, trt: str, out: str, scm: LinearGaussianSCM, obs: List[str], lat: List[str], ivs: List[str] = ()) -> EconomicHypothesis:
    est = CausalEstimand.from_flexible(f"EST_{hid}", phenom, "total_causal_effect", trt, out)
    g = CausalGraphSpec(hid, trt, out, obs + list(ivs), lat, sorted(scm.edges.keys()), instruments=list(ivs))
    return EconomicHypothesis(
        hypothesis_id=hid, name=name, phenomenon=phenom, causal_estimand=est,
        mechanism=name, actors_and_institutions=["macro_agents"], graph=g, scm=scm,
        observable_variables=obs, latent_variables=lat,
        necessary_assumptions=[Assumption(f"A_{hid}", f"Structural edges of {hid} hold.", [AssumptionCategory.CAUSAL], EpistemicStatus.ASSUMED_NOT_VERIFIED)],
    )


def generate_design_world(world_id: str, seed: int, n_obs: int = 100, n_exp: int = 90) -> DesignWorldInstance:
    """Generate a hidden synthetic economy + competing hypothesis library + NEUTRAL candidate menu."""
    rng = np.random.default_rng(seed)

    if world_id == "W1_obs_equiv_iv_vs_distractor":
        # Exact observational equivalence on (X, Y): Sigma_XX=2, Sigma_XY=1, Sigma_YY=2
        # Z is an informative instrument; D is an irrelevant distractor; P_bad is a heavily noisy proxy of Z
        scm_c = LinearGaussianSCM(
            nodes=["Z", "D", "U", "X", "Y"],
            edges={("Z", "X"): 0.85, ("X", "Y"): 0.50},
            noise_sd={"Z": 1.0, "D": 1.0, "U": 1.0, "X": math.sqrt(2.0 - 0.85**2), "Y": math.sqrt(1.5)},
            edge_prior_sd={("X", "Y"): 0.05},
        )
        scm_u = LinearGaussianSCM(
            nodes=["Z", "D", "U", "X", "Y"],
            edges={("Z", "X"): 0.85, ("U", "X"): 1.0, ("U", "Y"): 1.0},
            noise_sd={"Z": 1.0, "D": 1.0, "U": 1.0, "X": math.sqrt(2.0 - 0.85**2 - 1.0), "Y": 1.0},
            edge_prior_sd={("U", "Y"): 0.05},
        )
        h1 = _hyp("H_DIRECT", "Direct causal X -> Y", "X-Y correlation", "X", "Y", scm_c, ["X", "Y"], ["Z", "D", "U"], ["Z"])
        h2 = _hyp("H_CONFOUND", "Confounded U -> (X, Y)", "X-Y correlation", "X", "Y", scm_u, ["X", "Y"], ["Z", "D", "U"], ["Z"])
        # Alternate ground truth across even/odd seeds so nothing is biased toward one hypothesis!
        true_h = h1 if (seed % 2 == 0) else h2
        obs_df = true_h.scm.simulate(n_obs, rng, observed_vars=["X", "Y"])
        # Neutral option IDs (OPT_1..OPT_4) — zero metadata leakage!
        menu = [
            CandidateExperiment("OPT_1", "Collect more (X, Y) observations", ExperimentKind.MORE_OBSERVATIONAL_DATA, "Additional obs sample", ["X", "Y"], sample_size_n=n_exp, feasibility=ExperimentFeasibility.HIGH),
            CandidateExperiment("OPT_2", "Measure covariate D", ExperimentKind.ADDITIONAL_OBSERVABLE, "Add covariate D", ["X", "Y", "D"], sample_size_n=n_exp, feasibility=ExperimentFeasibility.HIGH),
            CandidateExperiment("OPT_3", "Measure external shock Z", ExperimentKind.NATURAL_EXPERIMENT_IV, "Add external variable Z", ["X", "Y", "Z"], sample_size_n=n_exp, feasibility=ExperimentFeasibility.HIGH),
            CandidateExperiment("OPT_4", "Noisy proxy of Z (lambda=0.06)", ExperimentKind.ALTERNATIVE_MEASUREMENT, "Noisy proxy of Z", ["X", "Y", "Z"], sample_size_n=n_exp, measurement_reliability={"Z": 0.06}, feasibility=ExperimentFeasibility.HIGH),
        ]
        return DesignWorldInstance(world_id, "D", [h1, h2], ["X", "Y"], obs_df, menu, true_h.scm, true_h.hypothesis_id, "OPT_3", True)

    if world_id == "W2_reverse_vs_forward_intervention":
        # Exact observational equivalence on (X, Y): forward X->Y (0.5) vs reverse Y->X (0.5)!
        scm_f = LinearGaussianSCM(
            nodes=["D", "X", "Y"],
            edges={("X", "Y"): 0.50},
            noise_sd={"D": 1.0, "X": math.sqrt(2.0), "Y": math.sqrt(1.5)},
            edge_prior_sd={("X", "Y"): 0.05},
        )
        scm_r = LinearGaussianSCM(
            nodes=["D", "Y", "X"],
            edges={("Y", "X"): 0.50},
            noise_sd={"D": 1.0, "Y": math.sqrt(2.0), "X": math.sqrt(1.5)},
            edge_prior_sd={("Y", "X"): 0.05},
        )
        h1 = _hyp("H_FORWARD", "Forward X -> Y", "Direction of causation", "X", "Y", scm_f, ["X", "Y"], ["D"])
        h2 = _hyp("H_REVERSE", "Reverse Y -> X", "Direction of causation", "X", "Y", scm_r, ["X", "Y"], ["D"])
        true_h = h1 if (seed % 2 == 0) else h2
        obs_df = true_h.scm.simulate(n_obs, rng, observed_vars=["X", "Y"])
        menu = [
            CandidateExperiment("OPT_1", "Collect more (X, Y) observations", ExperimentKind.MORE_OBSERVATIONAL_DATA, "Additional obs sample", ["X", "Y"], sample_size_n=n_exp, feasibility=ExperimentFeasibility.HIGH),
            CandidateExperiment("OPT_2", "Measure covariate D", ExperimentKind.ADDITIONAL_OBSERVABLE, "Add covariate D", ["X", "Y", "D"], sample_size_n=n_exp, feasibility=ExperimentFeasibility.HIGH),
            CandidateExperiment("OPT_3", "Controlled intervention do(X)", ExperimentKind.EXOGENOUS_INTERVENTION, "Surgical perturbation do(X)", ["X", "Y"], sample_size_n=n_exp, do_interventions={"X": (0.0, 1.5)}, feasibility=ExperimentFeasibility.MEDIUM),
        ]
        return DesignWorldInstance(world_id, "D", [h1, h2], ["X", "Y"], obs_df, menu, true_h.scm, true_h.hypothesis_id, "OPT_3", True)

    if world_id == "W3_weakly_discriminating_all_noisy":
        # Environment E: point predictions differ slightly (0.15 vs 0.00), but parameter uncertainty + noise swamp separation!
        scm_a = LinearGaussianSCM(
            nodes=["Z", "X", "Y"],
            edges={("Z", "X"): 0.30, ("X", "Y"): 0.15},
            noise_sd={"Z": 1.0, "X": 1.4, "Y": 2.2},
            edge_prior_sd={("X", "Y"): 0.18},
        )
        scm_b = LinearGaussianSCM(
            nodes=["Z", "X", "Y"],
            edges={("Z", "X"): 0.30, ("X", "Y"): 0.00},
            noise_sd={"Z": 1.0, "X": 1.4, "Y": 2.2},
            edge_prior_sd={("X", "Y"): 0.18},
        )
        h1 = _hyp("H_SMALL_POS", "Small positive effect", "Weakly separated models", "X", "Y", scm_a, ["X", "Y"], ["Z"], ["Z"])
        h2 = _hyp("H_ZERO", "Zero effect", "Weakly separated models", "X", "Y", scm_b, ["X", "Y"], ["Z"], ["Z"])
        true_h = h1 if (seed % 2 == 0) else h2
        obs_df = true_h.scm.simulate(n_obs, rng, observed_vars=["X", "Y"])
        menu = [
            CandidateExperiment("OPT_1", "Collect more (X, Y) observations", ExperimentKind.MORE_OBSERVATIONAL_DATA, "Small obs extension", ["X", "Y"], sample_size_n=35, feasibility=ExperimentFeasibility.HIGH),
            CandidateExperiment("OPT_2", "Weak noisy Z (N=35)", ExperimentKind.NATURAL_EXPERIMENT_IV, "Weak noisy instrument", ["X", "Y", "Z"], sample_size_n=35, measurement_reliability={"Z": 0.35}, feasibility=ExperimentFeasibility.HIGH),
            CandidateExperiment("OPT_3", "Small noisy do(X) (N=30)", ExperimentKind.EXOGENOUS_INTERVENTION, "Tiny noisy pilot", ["X", "Y"], sample_size_n=30, do_interventions={"X": (0.0, 0.7)}, contamination_sd={"Y": 1.5}, feasibility=ExperimentFeasibility.MEDIUM),
        ]
        return DesignWorldInstance(world_id, "E", [h1, h2], ["X", "Y"], obs_df, menu, true_h.scm, true_h.hypothesis_id, None, False)

    if world_id == "W4_multiple_interacting_mechanisms":
        # Environment F: Supply (Z_s -> P_oil -> Y, lowers Activity A) vs Demand (U_d -> P_oil, Y, raises Activity A) vs COMPOSITE (both active!)
        scm_s = LinearGaussianSCM(
            nodes=["Z_s", "U_d", "P_oil", "A_act", "Y"],
            edges={("Z_s", "P_oil"): 0.90, ("P_oil", "Y"): 0.55, ("Z_s", "A_act"): -0.55},
            noise_sd={"Z_s": 1.0, "U_d": 1.0, "P_oil": 0.70, "A_act": 0.65, "Y": 0.65},
            edge_prior_sd={("P_oil", "Y"): 0.05},
        )
        scm_d = LinearGaussianSCM(
            nodes=["Z_s", "U_d", "P_oil", "A_act", "Y"],
            edges={("U_d", "P_oil"): 0.90, ("U_d", "Y"): 0.55, ("U_d", "A_act"): 0.80},
            noise_sd={"Z_s": 1.0, "U_d": 1.0, "P_oil": 0.70, "A_act": 0.65, "Y": 0.65},
            edge_prior_sd={("U_d", "Y"): 0.05},
        )
        h_s = _hyp("H_SUPPLY", "Pure supply shock", "Oil-inflation co-movement", "P_oil", "Y", scm_s, ["P_oil", "Y"], ["Z_s", "U_d", "A_act"], ["Z_s"])
        h_d = _hyp("H_DEMAND", "Pure demand shock", "Oil-inflation co-movement", "P_oil", "Y", scm_d, ["P_oil", "Y"], ["Z_s", "U_d", "A_act"])
        h_both = build_composite_hypothesis(h_s, h_d, weight_1=0.6, weight_2=0.6, composite_id="H_BOTH_SUPPLY_AND_DEMAND")
        # Ground truth is the COMPOSITE world (both mechanisms operating simultaneously!)
        obs_df = h_both.scm.simulate(n_obs, rng, observed_vars=["P_oil", "Y"])
        menu = [
            CandidateExperiment("OPT_1", "Collect more (P_oil, Y) observations", ExperimentKind.MORE_OBSERVATIONAL_DATA, "More price/CPI obs", ["P_oil", "Y"], sample_size_n=n_exp, feasibility=ExperimentFeasibility.HIGH),
            CandidateExperiment("OPT_2", "Measure economic activity A_act only", ExperimentKind.ADDITIONAL_OBSERVABLE, "Add activity", ["P_oil", "Y", "A_act"], sample_size_n=n_exp, feasibility=ExperimentFeasibility.HIGH),
            CandidateExperiment("OPT_3", "Measure external shock Z_s + activity A_act", ExperimentKind.NATURAL_EXPERIMENT_IV, "Joint external shock + activity", ["P_oil", "Y", "Z_s", "A_act"], sample_size_n=n_exp, feasibility=ExperimentFeasibility.HIGH),
        ]
        return DesignWorldInstance(world_id, "F", [h_s, h_d, h_both], ["P_oil", "Y"], obs_df, menu, h_both.scm, h_both.hypothesis_id, "OPT_3", True)

    if world_id == "W5_measurement_failure_proxy_trap":
        # Environment G: EXACT observational equivalence on (X, Y) (Var(X)=2, Cov(X,Y)=1, Var(Y)=2)!
        # OPT_2 (Z_trap) has larger clean first-stage loading (0.85 vs 0.65) -> naive point-gap heuristic picks OPT_2!
        # BUT OPT_2 suffers severe proxy attenuation (lambda=0.05) + contamination (sd=3.5),
        # while OPT_3 (W_clean) has clean measurement (lambda=0.95) -> BOED beats point-gap heuristic!
        scm_1 = LinearGaussianSCM(
            nodes=["Z_trap", "W_clean", "U", "X", "Y"],
            edges={("Z_trap", "X"): 0.85, ("W_clean", "X"): 0.65, ("X", "Y"): 0.50},
            noise_sd={"Z_trap": 1.0, "W_clean": 1.0, "U": 1.0, "X": math.sqrt(0.855), "Y": math.sqrt(1.50)},
            edge_prior_sd={("X", "Y"): 0.04},
        )
        scm_2 = LinearGaussianSCM(
            nodes=["Z_trap", "W_clean", "U", "X", "Y"],
            edges={("Z_trap", "X"): 0.85, ("W_clean", "X"): 0.65, ("U", "X"): 0.80, ("U", "Y"): 1.25},
            noise_sd={"Z_trap": 1.0, "W_clean": 1.0, "U": 1.0, "X": math.sqrt(0.215), "Y": math.sqrt(0.4375)},
            edge_prior_sd={("U", "Y"): 0.04},
        )
        h1 = _hyp("H_CAUSAL", "Causal X -> Y", "Proxy reliability trap", "X", "Y", scm_1, ["X", "Y"], ["Z_trap", "W_clean", "U"], ["Z_trap", "W_clean"])
        h2 = _hyp("H_CONF", "Confounded U -> (X, Y)", "Proxy reliability trap", "X", "Y", scm_2, ["X", "Y"], ["Z_trap", "W_clean", "U"], ["Z_trap", "W_clean"])
        true_h = h1 if (seed % 2 == 0) else h2
        obs_df = true_h.scm.simulate(n_obs, rng, observed_vars=["X", "Y"])
        menu = [
            CandidateExperiment("OPT_1", "More (X, Y) data", ExperimentKind.MORE_OBSERVATIONAL_DATA, "More obs data", ["X", "Y"], sample_size_n=n_exp, feasibility=ExperimentFeasibility.HIGH),
            # Trap: strong intervention nominal point-gap if clean, but severe contamination_sd=4.5 and tiny reliability=0.05!
            CandidateExperiment("OPT_2", "Contaminated proxy Z_trap (lambda=0.05)", ExperimentKind.ALTERNATIVE_MEASUREMENT, "Severely noisy proxy Z_trap", ["X", "Y", "Z_trap"], sample_size_n=n_exp, measurement_reliability={"Z_trap": 0.05}, contamination_sd={"Y": 3.5}, feasibility=ExperimentFeasibility.HIGH),
            CandidateExperiment("OPT_3", "Clean observable W_clean (lambda=0.95)", ExperimentKind.NATURAL_EXPERIMENT_IV, "Clean observable W_clean", ["X", "Y", "W_clean"], sample_size_n=n_exp, measurement_reliability={"W_clean": 0.95}, feasibility=ExperimentFeasibility.HIGH),
        ]
        return DesignWorldInstance(world_id, "G", [h1, h2], ["X", "Y"], obs_df, menu, true_h.scm, true_h.hypothesis_id, "OPT_3", True)

    if world_id == "W6_true_mechanism_absent_from_library":
        # Directive §12: True mechanism is ABSENT from candidate library {H_POS (+0.5), H_ZERO (0.0)}!
        # Hidden truth has STRONG NEGATIVE causal effect (-0.85) + direct shock effect -> GoF must flag OUTSIDE_LIBRARY!
        scm_pos = LinearGaussianSCM(
            nodes=["Z", "U", "X", "Y"],
            edges={("Z", "X"): 0.85, ("X", "Y"): 0.50},
            noise_sd={"Z": 1.0, "U": 1.0, "X": math.sqrt(2.0 - 0.85**2), "Y": math.sqrt(1.5)},
            edge_prior_sd={("X", "Y"): 0.05},
        )
        scm_zero = LinearGaussianSCM(
            nodes=["Z", "U", "X", "Y"],
            edges={("Z", "X"): 0.85, ("U", "X"): 1.0, ("U", "Y"): 1.0},
            noise_sd={"Z": 1.0, "U": 1.0, "X": math.sqrt(2.0 - 0.85**2 - 1.0), "Y": 1.0},
            edge_prior_sd={("U", "Y"): 0.05},
        )
        scm_true_absent = LinearGaussianSCM(
            nodes=["Z", "U", "X", "Y"],
            edges={("Z", "X"): 0.85, ("X", "Y"): -0.85, ("U", "X"): 0.6, ("U", "Y"): 1.2},
            noise_sd={"Z": 1.0, "U": 1.0, "X": 0.6, "Y": 0.5},
        )
        h1 = _hyp("H_POS", "Positive X -> Y (+0.5)", "Absent true mechanism test", "X", "Y", scm_pos, ["X", "Y"], ["Z", "U"], ["Z"])
        h2 = _hyp("H_ZERO", "Null confounded", "Absent true mechanism test", "X", "Y", scm_zero, ["X", "Y"], ["Z", "U"], ["Z"])
        obs_df = scm_true_absent.simulate(n_obs, rng, observed_vars=["X", "Y"])
        menu = [
            CandidateExperiment("OPT_1", "More (X, Y) data", ExperimentKind.MORE_OBSERVATIONAL_DATA, "More obs data", ["X", "Y"], sample_size_n=n_exp, feasibility=ExperimentFeasibility.HIGH),
            CandidateExperiment("OPT_2", "Measure external shock Z", ExperimentKind.NATURAL_EXPERIMENT_IV, "Add external Z", ["X", "Y", "Z"], sample_size_n=n_exp, feasibility=ExperimentFeasibility.HIGH),
        ]
        return DesignWorldInstance(world_id, "ABSENT", [h1, h2], ["X", "Y"], obs_df, menu, scm_true_absent, None, "OPT_2", True)

    raise ValueError(f"Unknown design world: {world_id}")
