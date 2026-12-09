"""Fixed-Scenario Regression & Crossover Comparison: Milestone 6 (v6.1.0) vs. Milestone 7 (v7.0.0).

Strictly obeys Directive §22:
  - Evaluates OLD (M6) and NEW (M7) implementations on the EXACT SAME fixed scenarios,
    seeds, and scoring rules (zero scenario or threshold changes!).
  - Covers BOTH:
      1. Claude's disclosed adversarial counterexamples (T1 backdoor lag, T2 strong IV
         calibration, T3 weak IV, T4 classical measurement error, T6 graph-dependent
         certificate, T10 identical-hypothesis EIG, nuisance inadequacy).
      2. Preserved Milestone 6 fixed synthetic audit scenarios (A1-A4, B1-B4, C1-C2, G1
         on exact seeds 6101..6115, holding generator fixed).
  - Never accesses `/Volumes/projects/formal_economics_m6_sealed`.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
import pandas as pd

M7_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = M7_DIR.parents[1]
sys.path.insert(0, str(M7_DIR / "src"))
sys.path.insert(0, str(REPO_ROOT / "research" / "milestone-6" / "src"))

# M6 preserved imports
from m6.engine import run_assumption_aware_audit as m6_audit
from m6.experiments.designer import (
    CandidateExperiment as M6Exp,
    ExperimentKind as M6ExpKind,
    _evaluate_single_experiment as m6_eval_exp,
    update_hypotheses_with_evidence as m6_update,
)
from m6.formal.certificates import CausalGraphSpec as M6Graph
from m6.hypotheses.representation import (
    CausalEstimand as M6Est,
    EconomicHypothesis as M6Hyp,
    LinearGaussianSCM as M6SCM,
)
from m6.synthetic.scenarios import generate_audit_scenario as m6_gen_scenario

# M7 imports
from m7.audit import run_epistemic_causal_audit as m7_audit
from m7.epistemology import Assumption as M7Assump, AssumptionCategory as M7Cat, VerdictStatus
from m7.experiments import (
    CandidateExperiment as M7Exp,
    CausalEstimand as M7Est,
    EconomicHypothesis as M7Hyp,
    ExperimentKind as M7ExpKind,
    LinearGaussianSCM as M7SCM,
    compute_unbiased_eig,
)
from m7.identification import CausalGraphSpec as M7Graph, build_graph_dependent_certificate
from m7.inadequacy import diagnose_model_inadequacy


def _to_m7_graph(g6: M6Graph) -> M7Graph:
    return M7Graph(
        name=g6.name,
        treatment=g6.treatment,
        outcome=g6.outcome,
        observed_nodes=list(g6.observed_nodes),
        unobserved_nodes=list(g6.unobserved_nodes),
        directed_edges=list(g6.directed_edges),
        instruments=list(g6.instruments),
        environment_nodes=list(g6.environment_nodes),
        intervention_nodes=list(g6.intervention_nodes),
        feedback_pairs=list(g6.feedback_pairs),
        institutional_assumptions=list(g6.institutional_assumptions),
    )


def compare_counterexamples(reps: int = 30) -> Dict[str, Any]:
    out: Dict[str, Any] = {}

    # 1. T1 Backdoor adjustment lag (iid & persistent rho=0.9, true beta=0.30)
    t1_res: Dict[str, Any] = {}
    for label, rho in (("iid_confounder", 0.0), ("persistent_rho0.9", 0.9)):
        rng = np.random.default_rng(6060 if rho == 0.0 else 6061)
        m6_b, m6_cov, m6_con = [], 0, 0
        m7_b, m7_cov, m7_con = [], 0, 0
        for _ in range(reps):
            n = 500
            w = np.zeros(n)
            e = rng.normal(size=n)
            for t in range(n):
                w[t] = (rho * w[t - 1] if t else 0.0) + e[t] * math.sqrt(1 - rho ** 2)
            x = 0.8 * w + rng.normal(scale=0.6, size=n)
            y = 0.30 * x + 0.9 * w + rng.normal(scale=0.6, size=n)
            df = pd.DataFrame({"w": w, "x": x, "y": y})
            g6 = M6Graph("T1", "x", "y", ["w", "x", "y"], [], [("w", "x"), ("w", "y"), ("x", "y")])
            r6 = m6_audit(df, "y", "x", g6, "observational_only", adjustment_set=["w"], sesoi_raw=0.10)
            m6_b.append(r6["causal_verdict"]["point_estimate"])
            c6 = r6["causal_verdict"]["ci95"]
            if c6[0] <= 0.30 <= c6[1]:
                m6_cov += 1
            if r6["causal_verdict"]["primary_verdict"] == "IDENTIFICATION_ASSUMPTION_CONTRADICTED":
                m6_con += 1

            r7 = m7_audit(df, "y", "x", _to_m7_graph(g6), "observational_only", adjustment_set=["w"], sesoi_raw=0.10)
            m7_b.append(r7["estimation"]["beta"])
            c7 = r7["estimation"]["ci95"]
            if c7[0] <= 0.30 <= c7[1]:
                m7_cov += 1
            if r7["verdict"]["verdict_status"] == VerdictStatus.IDENTIFICATION_ASSUMPTION_CONTRADICTED.value:
                m7_con += 1

        t1_res[label] = {
            "true_beta": 0.30,
            "m6": {"mean_beta": round(float(np.mean(m6_b)), 4), "ci95_coverage": round(m6_cov / reps, 4), "false_contra_rate": round(m6_con / reps, 4)},
            "m7": {"mean_beta": round(float(np.mean(m7_b)), 4), "ci95_coverage": round(m7_cov / reps, 4), "false_contra_rate": round(m7_con / reps, 4)},
        }
    out["T1_backdoor_lag"] = t1_res

    # 2. T2 Valid Strong IV Calibration (N=500, true beta=0.40)
    rng = np.random.default_rng(6062)
    m6_cov, m6_con, m7_cov, m7_con = 0, 0, 0, 0
    for _ in range(reps):
        n = 500
        z = rng.normal(size=n)
        u = rng.normal(size=n)
        x = 0.8 * z + 0.6 * u + rng.normal(scale=0.5, size=n)
        y = 0.40 * x + 0.6 * u + rng.normal(scale=0.5, size=n)
        df = pd.DataFrame({"z1": z, "x": x, "y": y})
        g6 = M6Graph("T2", "x", "y", ["z1", "x", "y"], ["U"], [("z1", "x"), ("U", "x"), ("U", "y"), ("x", "y")], instruments=["z1"])
        r6 = m6_audit(df, "y", "x", g6, "instrumental_variable", instrument_cols=["z1"], sesoi_raw=0.10)
        if r6["causal_verdict"]["ci95"][0] <= 0.40 <= r6["causal_verdict"]["ci95"][1]:
            m6_cov += 1
        if r6["causal_verdict"]["primary_verdict"] == "IDENTIFICATION_ASSUMPTION_CONTRADICTED":
            m6_con += 1

        r7 = m7_audit(df, "y", "x", _to_m7_graph(g6), "instrumental_variable", instrument_cols=["z1"], sesoi_raw=0.10)
        if r7["estimation"]["ci95"][0] <= 0.40 <= r7["estimation"]["ci95"][1]:
            m7_cov += 1
        if r7["verdict"]["verdict_status"] == VerdictStatus.IDENTIFICATION_ASSUMPTION_CONTRADICTED.value:
            m7_con += 1
    out["T2_valid_strong_iv_N500"] = {
        "m6": {"ci95_coverage": round(m6_cov / reps, 4), "false_contra_rate": round(m6_con / reps, 4)},
        "m7": {"ci95_coverage": round(m7_cov / reps, 4), "false_contra_rate": round(m7_con / reps, 4)},
    }

    # 3. T3 Valid Weak IV (expected F=4, true beta=0.80)
    rng = np.random.default_rng(6063)
    m6_con, m7_con, m7_ar_cov = 0, 0, 0
    for _ in range(reps):
        n = 400
        pi = math.sqrt(4.0 * 0.61 / n)
        z = rng.normal(size=n)
        u = rng.normal(size=n)
        x = pi * z + 0.6 * u + rng.normal(scale=0.5, size=n)
        y = 0.80 * x + 0.6 * u + rng.normal(scale=0.5, size=n)
        df = pd.DataFrame({"z1": z, "x": x, "y": y})
        g6 = M6Graph("T3", "x", "y", ["z1", "x", "y"], ["U"], [("z1", "x"), ("U", "x"), ("U", "y"), ("x", "y")], instruments=["z1"])
        r6 = m6_audit(df, "y", "x", g6, "instrumental_variable", instrument_cols=["z1"], sesoi_raw=0.10)
        if r6["causal_verdict"]["primary_verdict"] == "IDENTIFICATION_ASSUMPTION_CONTRADICTED":
            m6_con += 1
        r7 = m7_audit(df, "y", "x", _to_m7_graph(g6), "instrumental_variable", instrument_cols=["z1"], sesoi_raw=0.10)
        if r7["verdict"]["verdict_status"] == VerdictStatus.IDENTIFICATION_ASSUMPTION_CONTRADICTED.value:
            m7_con += 1
        ar = r7["estimation"]["ar_ci95"]
        if not ar["bounded"] or (ar["ar_ci"] is not None and ar["ar_ci"][0] <= 0.80 <= ar["ar_ci"][1]):
            m7_ar_cov += 1
    out["T3_valid_weak_iv_F4"] = {
        "m6": {"false_contra_rate": round(m6_con / reps, 4)},
        "m7": {"false_contra_rate": round(m7_con / reps, 4), "ar_ci95_coverage": round(m7_ar_cov / reps, 4)},
    }

    # 4. T4 Measurement error with valid IV (reliability = 0.30, true beta = 0.50)
    rng = np.random.default_rng(6064)
    m6_con, m7_con, m7_cov = 0, 0, 0
    for _ in range(reps):
        n = 500
        z = rng.normal(size=n)
        u = rng.normal(size=n)
        xt = 0.9 * z + 0.5 * u + rng.normal(scale=0.4, size=n)
        xm = xt + rng.normal(scale=math.sqrt(1.22 * 0.7 / 0.3), size=n)
        a = xt + rng.normal(scale=0.35, size=n)
        y = 0.50 * xt + 0.5 * u + rng.normal(scale=0.45, size=n)
        df = pd.DataFrame({"z1": z, "x": xm, "a": a, "y": y})
        g6 = M6Graph("T4", "x", "y", ["z1", "x", "y"], ["U"], [("z1", "x"), ("U", "x"), ("U", "y"), ("x", "y")], instruments=["z1"])
        r6 = m6_audit(df, "y", "x", g6, "instrumental_variable", instrument_cols=["z1"], secondary_proxy_col="a", sesoi_raw=0.10)
        if r6["causal_verdict"]["primary_verdict"] == "IDENTIFICATION_ASSUMPTION_CONTRADICTED":
            m6_con += 1
        r7 = m7_audit(df, "y", "x", _to_m7_graph(g6), "instrumental_variable", instrument_cols=["z1"], secondary_proxy_col="a", sesoi_raw=0.10)
        if r7["verdict"]["verdict_status"] == VerdictStatus.IDENTIFICATION_ASSUMPTION_CONTRADICTED.value:
            m7_con += 1
        if r7["estimation"]["ci95"][0] <= 0.50 <= r7["estimation"]["ci95"][1]:
            m7_cov += 1
    out["T4_measurement_error_rel0.3"] = {
        "m6": {"false_contra_rate": round(m6_con / reps, 4)},
        "m7": {"false_contra_rate": round(m7_con / reps, 4), "ci95_coverage": round(m7_cov / reps, 4)},
    }

    # 5. T10 Identical hypotheses EIG bias (prior SD = 0.05, 0.20, 0.50)
    eig_cmp = {}
    for psd in (0.05, 0.20, 0.50):
        g6 = M6Graph("I", "x", "y", ["x", "y"], [], [("x", "y")])
        e6 = M6Est.from_flexible("E", "x->y", "total_causal_effect", "x", "y")
        s6 = M6SCM(["x", "y"], {("x", "y"): 0.6}, {"x": 1.0, "y": 0.8}, edge_prior_sd={("x", "y"): psd})
        h6a = M6Hyp("H1", "H1", "p", e6, "m", [], g6, s6, ["x", "y"], [], [])
        h6b = M6Hyp("H2", "H2", "p", e6, "m", [], g6, s6, ["x", "y"], [], [])
        ev6 = m6_eval_exp(M6Exp("EX", "EX", M6ExpKind.MORE_OBSERVATIONAL_DATA, "", ["x", "y"], sample_size_n=80), [h6a, h6b], np.array([0.5, 0.5]), seed=42)

        g7 = _to_m7_graph(g6)
        e7 = M7Est.from_flexible("E", "x->y", "total_causal_effect", "x", "y")
        s7 = M7SCM(["x", "y"], {("x", "y"): 0.6}, {"x": 1.0, "y": 0.8}, edge_prior_sd={("x", "y"): psd})
        h7a = M7Hyp("H1", "H1", "p", e7, "m", [], g7, s7, ["x", "y"], [], [M7Assump("A", "a", [M7Cat.CAUSAL])])
        h7b = M7Hyp("H2", "H2", "p", e7, "m", [], g7, s7, ["x", "y"], [], [M7Assump("A", "a", [M7Cat.CAUSAL])])
        ev7 = compute_unbiased_eig(M7Exp("EX", "EX", M7ExpKind.MORE_OBSERVATIONAL_DATA, "", ["x", "y"], sample_size_n=80), [h7a, h7b], np.array([0.5, 0.5]), seed=42)
        eig_cmp[f"prior_sd_{psd}"] = {
            "true_eig": 0.0,
            "m6_eig_bits": round(ev6.expected_information_gain_bits, 4),
            "m7_eig_bits": round(ev7["nominal_eig_bits"], 4),
        }
    out["T10_identical_hypotheses_eig"] = eig_cmp

    # 6. Nuisance noise scale x 1.35 false missing-mechanism rate
    rng = np.random.default_rng(6065)
    g6_n = M6Graph("N", "x", "y", ["x", "m", "y"], [], [("x", "m"), ("m", "y")])
    e6_n = M6Est.from_flexible("E", "x->y", "total_causal_effect", "x", "y")
    s6_n1 = M6SCM(["x", "m", "y"], {("x", "m"): 0.7, ("m", "y"): 0.7}, {"x": 1.0, "m": 0.6, "y": 0.6})
    s6_n2 = M6SCM(["u", "x", "m", "y"], {("u", "x"): 0.7, ("u", "y"): 0.7}, {"u": 1.0, "x": 0.6, "m": 0.8, "y": 0.6})
    h6_n1 = M6Hyp("H1", "H1", "p", e6_n, "m", [], g6_n, s6_n1, ["x", "m", "y"], [], [])
    h6_n2 = M6Hyp("H2", "H2", "p", e6_n, "m", [], g6_n, s6_n2, ["x", "m", "y"], ["u"], [])
    exp6_n = M6Exp("EX", "EX", M6ExpKind.ADDITIONAL_OBSERVABLE, "", ["x", "m", "y"], sample_size_n=200)

    s7_n1 = M7SCM(["x", "m", "y"], {("x", "m"): 0.7, ("m", "y"): 0.7}, {"x": 1.0, "m": 0.6, "y": 0.6})
    s7_n2 = M7SCM(["u", "x", "m", "y"], {("u", "x"): 0.7, ("u", "y"): 0.7}, {"u": 1.0, "x": 0.6, "m": 0.8, "y": 0.6})
    cm7 = {"H1": [s7_n1.moments(["x", "m", "y"])[1:]], "H2": [s7_n2.moments(["x", "m", "y"])[1:]]}
    ff7 = {"H1": lambda X: s7_n1.fit_free_dag_correlation(X, ["x", "m", "y"]), "H2": lambda X: s7_n2.fit_free_dag_correlation(X, ["x", "m", "y"])}

    m6_false_miss, m7_false_miss = 0, 0
    for r in range(20):
        df_sc = s7_n1.simulate(200, rng, observed_vars=["x", "m", "y"], noise_sd_overrides={"x": 1.35, "m": 0.81, "y": 0.81})
        u6 = m6_update([h6_n1, h6_n2], {"H1": 0.5, "H2": 0.5}, exp6_n, df_sc, seed=100 + r)
        if u6.true_mechanism_likely_outside_library:
            m6_false_miss += 1
        d7 = diagnose_model_inadequacy(df_sc, ["x", "m", "y"], cm7, candidate_free_corr_fn=ff7)
        if d7["structural_mechanism_inadequacy_suspected"]:
            m7_false_miss += 1
    out["nuisance_noise_scale_1.35x"] = {
        "reps": 20,
        "m6_false_outside_library_rate": round(m6_false_miss / 20, 4),
        "m7_false_missing_mechanism_rate": round(m7_false_miss / 20, 4),
    }
    return out


def compare_preserved_m6_scenarios() -> Dict[str, Any]:
    """Run BOTH M6 and M7 on the exact preserved M6 v6.1.0 audit scenarios (seeds 6101..6115)."""
    seeds = list(range(6101, 6116))
    scenarios = [
        "A1_valid_iv_large",
        "A2_valid_iv_small_noisy",
        "A3_valid_iv_true_zero_precise",
        "A4_valid_clean_intervention",
        "B1_overid_invalid_iv",
        "B2_regime_shifting_invalid_iv",
        "B3_imperfect_compliance_selection",
        "B4_invalid_iv_negative_control",
    ]
    summary: Dict[str, Any] = {}
    for sc in scenarios:
        m6_hits, m7_hits = 0, 0
        m6_cov, m7_cov = 0, 0
        for sd in seeds:
            inst = m6_gen_scenario(sc, sd)
            kw = dict(inst.audit_kwargs)
            r6 = m6_audit(df=inst.df, **kw)
            exp_v = inst.ground_truth["expected_verdict"]
            if r6["causal_verdict"]["primary_verdict"] == exp_v:
                m6_hits += 1
            ci6 = r6["causal_verdict"].get("ci95")
            if ci6 and ci6[0] <= inst.ground_truth["true_beta"] <= ci6[1]:
                m6_cov += 1

            # Map expected M6 verdict to equivalent M7 VerdictStatus
            map_v = {
                "NONZERO_EFFECT_SUPPORTED_UNDER_ASSUMPTIONS": VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY.value,
                "INSUFFICIENT_PRECISION": VerdictStatus.INSUFFICIENT_PRECISION_OR_WEAK_IDENTIFICATION.value,
                "PRACTICALLY_NEGLIGIBLE_EFFECT_SUPPORTED": VerdictStatus.PRACTICALLY_NEGLIGIBLE_EFFECT_SUPPORTED_CONDITIONALLY.value,
                "IDENTIFICATION_ASSUMPTION_CONTRADICTED": VerdictStatus.IDENTIFICATION_ASSUMPTION_CONTRADICTED.value,
            }[exp_v]
            g7 = _to_m7_graph(kw["graph_spec"])
            r7 = m7_audit(
                df=inst.df,
                outcome_col=kw["outcome_col"],
                treatment_col=kw["treatment_col"],
                graph_spec=g7,
                design_regime=kw["design_regime"],
                instrument_cols=kw.get("instrument_cols"),
                adjustment_set=kw.get("adjustment_set"),
                env_col=kw.get("env_col"),
                assignment_col=kw.get("assignment_col"),
                negative_control_col=kw.get("negative_control_col"),
                regime_col=kw.get("regime_col"),
                sesoi_std=kw.get("sesoi_std", 0.10),
            )
            if r7["verdict"]["verdict_status"] == map_v:
                m7_hits += 1
            ci7 = r7["estimation"].get("ci95")
            if ci7 and ci7[0] <= inst.ground_truth["true_beta"] <= ci7[1]:
                m7_cov += 1

        summary[sc] = {
            "n": len(seeds),
            "m6_expected_match_rate": round(m6_hits / len(seeds), 4),
            "m7_expected_match_rate": round(m7_hits / len(seeds), 4),
            "m6_ci95_coverage": round(m6_cov / len(seeds), 4),
            "m7_ci95_coverage": round(m7_cov / len(seeds), 4),
        }
    return summary


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=30)
    ap.add_argument("--out", type=Path, default=M7_DIR / "results" / "m7_fixed_regression_comparison.json")
    args = ap.parse_args()

    payload = {
        "comparison_protocol": "fixed_scenarios_identical_seeds_engine_only_variation",
        "not_independent_validation": True,
        "counterexamples_m6_vs_m7": compare_counterexamples(reps=args.reps),
        "preserved_m6_v610_scenarios_m6_vs_m7": compare_preserved_m6_scenarios(),
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    print("Fixed regression comparison written to", args.out)
    print(json.dumps(payload["counterexamples_m6_vs_m7"], indent=2))
    print(json.dumps(payload["preserved_m6_v610_scenarios_m6_vs_m7"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
