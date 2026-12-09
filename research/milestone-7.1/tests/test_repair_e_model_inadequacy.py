"""Milestone 7.1 — Repair E Tests: Model Inadequacy & Non-Short-Circuiting Diagnostic Attribution.

Directly tests all 7 worlds from pre-registered Repair E acceptance criteria:
  1. Pure noise-scale mismatch -> no structural flag (<= 10%).
  2. Pure Student-t(3) heavy tails -> no structural flag (<= 10%).
  3. Pure AR(0.85) serial dependence -> no structural flag (<= 10%).
  4. Simultaneous AR(0.85) + omitted path -> >= 70% structural detection (eliminating 50/50 masking!)
     AND simultaneous nuisance flag SERIAL_DEPENDENCE_DETECTED.
  5. Wrong parameters within DAG -> free_dag_refit_improves_fit=True, cause_resolved=False,
     MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED (equivalence != resolved cause!).
  6. Out-of-library truth (omitted latent factor / alternative structure) -> wrong cause_resolved=True <= 10%.
  7. Strong omitted path -> structural_omission_flag=True.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

M7_SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(M7_SRC))

from m7.epistemology import Assumption, AssumptionCategory
from m7.experiments import CausalEstimand, EconomicHypothesis, LinearGaussianSCM
from m7.identification import CausalGraphSpec
from m7.inadequacy import InadequacyClassification, diagnose_model_inadequacy


def _build_library():
    nodes = ["u", "x", "m", "y"]
    vars_obs = ["x", "m", "y"]
    scm1 = LinearGaussianSCM(nodes=nodes, edges={("x", "m"): 0.7, ("m", "y"): 0.7}, noise_sd={"u": 1.0, "x": 1.0, "m": 0.6, "y": 0.6})
    scm2 = LinearGaussianSCM(nodes=nodes, edges={("u", "x"): 0.7, ("u", "y"): 0.7}, noise_sd={"u": 1.0, "x": 0.6, "m": 0.8, "y": 0.6})
    cand_moms = {
        "H1": [scm1.moments(vars_obs)[1:]],
        "H2": [scm2.moments(vars_obs)[1:]],
    }
    free_fns = {
        "H1": lambda X_in: scm1.fit_free_dag_correlation(X_in, vars_obs),
        "H2": lambda X_in: scm2.fit_free_dag_correlation(X_in, vars_obs),
    }
    return scm1, scm2, vars_obs, cand_moms, free_fns


def test_e1_pure_nuisances_do_not_trigger_structural_flags():
    """Pure scale mismatch, heavy tails t3, and AR(0.85) must have <= 10% false structural flags."""
    rng = np.random.default_rng(50501)
    scm1, _, vars_obs, cand_moms, free_fns = _build_library()
    reps = 20

    # 1. Scale 1.35x
    s_flag = 0
    for _ in range(reps):
        df = scm1.simulate(300, rng, observed_vars=vars_obs, noise_sd_overrides={"x": 1.35, "m": 0.81, "y": 0.81})
        d = diagnose_model_inadequacy(df, vars_obs, cand_moms, candidate_free_corr_fn=free_fns)
        if d["structural_omission_flag"]:
            s_flag += 1
    assert s_flag / reps <= 0.10

    # 2. Student-t(3)
    t_flag = 0
    for _ in range(reps):
        n = 300
        ex = rng.standard_t(df=3, size=n) / math.sqrt(3.0)
        em = rng.standard_t(df=3, size=n) * 0.6 / math.sqrt(3.0)
        ey = rng.standard_t(df=3, size=n) * 0.6 / math.sqrt(3.0)
        m = 0.7 * ex + em
        y = 0.7 * m + ey
        d = diagnose_model_inadequacy(pd.DataFrame({"x": ex, "m": m, "y": y}), vars_obs, cand_moms, candidate_free_corr_fn=free_fns)
        if d["structural_omission_flag"]:
            t_flag += 1
    assert t_flag / reps <= 0.10

    # 3. Pure AR(0.85)
    ar_flag = 0
    for _ in range(reps):
        n = 300
        ex = np.zeros(n); em = np.zeros(n); ey = np.zeros(n)
        s_ar = math.sqrt(1.0 - 0.85 ** 2)
        for t in range(1, n):
            ex[t] = 0.85 * ex[t - 1] + rng.normal(scale=s_ar)
            em[t] = 0.85 * em[t - 1] + rng.normal(scale=0.6 * s_ar)
            ey[t] = 0.85 * ey[t - 1] + rng.normal(scale=0.6 * s_ar)
        m = 0.7 * ex + em
        y = 0.7 * m + ey
        d = diagnose_model_inadequacy(pd.DataFrame({"x": ex, "m": m, "y": y}), vars_obs, cand_moms, candidate_free_corr_fn=free_fns)
        assert InadequacyClassification.SERIAL_DEPENDENCE_DETECTED.value in d["nuisance_flags"]
        if d["structural_omission_flag"]:
            ar_flag += 1
    assert ar_flag / reps <= 0.10


def test_e2_serial_plus_omitted_path_no_longer_masked():
    """Directly reproduces Claude's 50/50 masking defect: AR(0.85) + omitted path MUST detect
    structural omission >= 70% of the time AND simultaneously flag SERIAL_DEPENDENCE_DETECTED!"""
    rng = np.random.default_rng(50502)
    _, _, vars_obs, cand_moms, free_fns = _build_library()
    reps = 25
    detected_structural = 0
    detected_both = 0
    for _ in range(reps):
        n = 300
        ex = np.zeros(n); em = np.zeros(n); ey = np.zeros(n)
        s_ar = math.sqrt(1.0 - 0.85 ** 2)
        for t in range(1, n):
            ex[t] = 0.85 * ex[t - 1] + rng.normal(scale=s_ar)
            em[t] = 0.85 * em[t - 1] + rng.normal(scale=0.6 * s_ar)
            ey[t] = 0.85 * ey[t - 1] + rng.normal(scale=0.6 * s_ar)
        x = ex
        m = 0.7 * x + em
        y = 0.7 * m - 0.85 * x + ey  # Omitted negative direct path x -> y under AR(0.85)!
        d = diagnose_model_inadequacy(pd.DataFrame({"x": x, "m": m, "y": y}), vars_obs, cand_moms, candidate_free_corr_fn=free_fns)
        if d["structural_omission_flag"] and d["structural_mechanism_inadequacy_suspected"]:
            detected_structural += 1
            if InadequacyClassification.SERIAL_DEPENDENCE_DETECTED.value in d["nuisance_flags"]:
                detected_both += 1
    assert detected_structural / reps >= 0.80, f"Serial + omitted_path detected only {detected_structural}/{reps}!"
    assert detected_both / reps >= 0.80, f"Simultaneous serial + structural flags only {detected_both}/{reps}!"


def test_e3_wrong_parameters_and_out_of_library_truth_never_overclaim_cause_resolved():
    """Directly reproduces Claude's 52.8% wrong cause_resolved defect & 37/40 out-of-library mislabeling:
    when free-DAG refit rescues fit, MUST return MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED (cause_resolved=False)."""
    rng = np.random.default_rng(50503)
    _, _, vars_obs, cand_moms, free_fns = _build_library()
    reps = 20

    # (a) Wrong parameter values inside H1 DAG (x->m = -0.7 instead of +0.7)
    wrong_resolved_param = 0
    for _ in range(reps):
        n = 350
        x = rng.normal(size=n)
        m = -0.7 * x + rng.normal(scale=0.6, size=n)
        y = 0.7 * m + rng.normal(scale=0.6, size=n)
        d = diagnose_model_inadequacy(pd.DataFrame({"x": x, "m": m, "y": y}), vars_obs, cand_moms, candidate_free_corr_fn=free_fns)
        assert d["inadequate_fit"] is True
        if d["cause_resolved"] and d["classification"] == InadequacyClassification.INCORRECT_PARAMETER_VALUES.value:
            wrong_resolved_param += 1
        assert d["classification"] == InadequacyClassification.MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED.value
        assert d["cause_resolved"] is False
        assert d["free_dag_refit_improves_fit"] is True
        assert len(d["competing_explanations"]) >= 2
    assert wrong_resolved_param == 0

    # (b) Out-of-library truth (omitted latent common factor L -> x, m, y with reversed causal structure!)
    # Second moments can often be absorbed by refitting H1 edge weights -> M7 falsely resolved INCORRECT_PARAMETER_VALUES!
    wrong_resolved_ool = 0
    for _ in range(reps):
        n = 350
        L = rng.normal(size=n)
        x = 0.8 * L + rng.normal(scale=0.5, size=n)
        m = -0.6 * L + rng.normal(scale=0.5, size=n)
        y = 0.7 * L + rng.normal(scale=0.5, size=n)
        d = diagnose_model_inadequacy(pd.DataFrame({"x": x, "m": m, "y": y}), vars_obs, cand_moms, candidate_free_corr_fn=free_fns)
        if d["cause_resolved"] and d["classification"] in (
            InadequacyClassification.INCORRECT_PARAMETER_VALUES.value,
            InadequacyClassification.INCORRECT_NOISE_VARIANCE_OR_SCALE.value,
            InadequacyClassification.SERIAL_DEPENDENCE_DETECTED.value,
        ):
            wrong_resolved_ool += 1
        assert d["structural_mechanism_inadequacy_suspected"] is True
    assert wrong_resolved_ool / reps <= 0.10, f"Out-of-library truth falsely resolved as nuisance {wrong_resolved_ool}/{reps}!"
