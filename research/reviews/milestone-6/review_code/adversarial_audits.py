"""Independent adversarial tests of the Milestone 6 engine (commit 65d51df). Reviewer code; does not modify the engine.

Run (from repo root):
  PYTHONHASHSEED=0 MPLCONFIGDIR=/tmp/mpl-cache research/milestone-5/.venv/bin/python \
      research/reviews/milestone-6/review_code/adversarial_audits.py --reps 60 --out research/reviews/milestone-6/outputs/adversarial_audits.json

Each test returns a dict with the exact setup, Monte Carlo counts and the observed engine behaviour.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import sys
import time
import warnings
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO / "research" / "milestone-6" / "src"))
spec = importlib.util.spec_from_file_location("m6cli", REPO / "research" / "milestone-6" / "scripts" / "run_m6_blind_interface.py")
CLI = importlib.util.module_from_spec(spec)
spec.loader.exec_module(CLI)

from m6.engine import run_assumption_aware_audit  # noqa: E402
from m6.assumptions.epistemology import Assumption, AssumptionCategory, AssumptionTestRecord, EpistemicStatus  # noqa: E402
from m6.assumptions.dependency_graph import AssumptionDependencyGraph, EpistemicNode, EpistemicNodeType  # noqa: E402
from m6.verdicts.causal_verdicts import tost_equivalence_test  # noqa: E402
from m6.experiments.designer import (_evaluate_single_experiment, update_hypotheses_with_evidence,  # noqa: E402
                                     design_discriminating_experiments)
from m6.hypotheses.representation import build_composite_hypothesis  # noqa: E402


def G(treat, out, observed, unobserved, edges, instruments=()):
    return CLI._parse_graph({"name": "G", "treatment": treat, "outcome": out, "observed_nodes": observed,
                             "unobserved_nodes": unobserved, "directed_edges": edges, "instruments": list(instruments)})


def run(df, g, design, **kw):
    r = run_assumption_aware_audit(df=df, outcome_col="y", treatment_col="x", graph_spec=g, design_regime=design, sesoi_raw=0.10, **kw)
    cv = r["causal_verdict"]
    contradicted_tests = []
    for a in r["assumption_audit"]["assumptions"]:
        for t in a["test_records"]:
            if t.get("passed") is False:
                contradicted_tests.append(f"{a['assumption_id']}:{t['test_name']}")
    return {"verdict": cv["primary_verdict"], "est": cv.get("point_estimate"), "ci": cv.get("ci95"), "tags": cv.get("secondary_tags"),
            "failed_tests": contradicted_tests, "cert": r["certificate"]["status"], "dep": r["dependency_graph_audit"], "raw": r}


def summarize(rows, beta):
    v = Counter(r["verdict"] for r in rows)
    ests = np.array([r["est"] for r in rows if r["est"] is not None], dtype=float)
    cov = [r["ci"][0] <= beta <= r["ci"][1] for r in rows if r["ci"]]
    ft = Counter(t for r in rows for t in r["failed_tests"])
    return {"n": len(rows), "verdicts": dict(v), "true_beta": beta,
            "mean_estimate": round(float(ests.mean()), 4) if len(ests) else None,
            "ci95_coverage": round(float(np.mean(cov)), 3) if cov else None,
            "failed_test_counts": dict(ft.most_common(12))}


# ---------------------------------------------------------------- T1 backdoor adjustment lag
def t1_backdoor_lag(reps, rng):
    out = {}
    for label, rho in (("iid_confounder", 0.0), ("persistent_confounder_rho0.9", 0.9)):
        rows = []
        for _ in range(reps):
            n = 600
            w = np.zeros(n); e = rng.normal(size=n)
            for t in range(n):
                w[t] = (rho * w[t - 1] if t else 0) + e[t] * math.sqrt(1 - rho ** 2)
            x = 0.8 * w + rng.normal(scale=0.6, size=n)
            y = 0.30 * x + 0.9 * w + rng.normal(scale=0.6, size=n)
            g = G("x", "y", ["w", "x", "y"], [], [["w", "x"], ["w", "y"], ["x", "y"]])
            rows.append(run(pd.DataFrame({"w": w, "x": x, "y": y}), g, "observational_only", adjustment_set=["w"]))
        out[label] = summarize(rows, 0.30)
    # what a contemporaneous OLS would give
    out["note"] = "Graph and adjustment set are correct (w is the only confounder, contemporaneous). OLS of y on x and w is unbiased."
    return out


# ---------------------------------------------------------------- T2 valid strong IV calibration
def t2_valid_iv(reps, rng):
    out = {}
    for n in (200, 500, 2000):
        rows = []
        for _ in range(reps):
            z = rng.normal(size=n); u = rng.normal(size=n)
            x = 0.8 * z + 0.6 * u + rng.normal(scale=0.5, size=n)
            y = 0.4 * x + 0.6 * u + rng.normal(scale=0.5, size=n)
            g = G("x", "y", ["z1", "x", "y"], ["U"], [["z1", "x"], ["U", "x"], ["U", "y"], ["x", "y"]], ["z1"])
            rows.append(run(pd.DataFrame({"z1": z, "x": x, "y": y}), g, "instrumental_variable", instrument_cols=["z1"]))
        out[f"N{n}"] = summarize(rows, 0.40)
    return out


# ---------------------------------------------------------------- T3 valid weak IV
def t3_weak_iv(reps, rng):
    out = {}
    n = 400
    for target_f in (3.0, 6.0, 9.0, 15.0):
        rows = []
        for _ in range(reps):
            pi = math.sqrt(target_f * 0.61 / n)
            z = rng.normal(size=n); u = rng.normal(size=n)
            x = pi * z + 0.6 * u + rng.normal(scale=0.5, size=n)
            y = 0.8 * x + 0.6 * u + rng.normal(scale=0.5, size=n)
            g = G("x", "y", ["z1", "x", "y"], ["U"], [["z1", "x"], ["U", "x"], ["U", "y"], ["x", "y"]], ["z1"])
            r = run(pd.DataFrame({"z1": z, "x": x, "y": y}), g, "instrumental_variable", instrument_cols=["z1"])
            ar = r["raw"]["causal_verdict"].get("ar_ci95")
            r["ar_covers"] = (ar is not None and ar[0] <= 0.8 <= ar[1]) if isinstance(ar, list) else None
            rows.append(r)
        s = summarize(rows, 0.80)
        s["ar_ci95_reported"] = sum(1 for r in rows if r["ar_covers"] is not None)
        s["ar_ci95_coverage_when_reported"] = round(float(np.mean([r["ar_covers"] for r in rows if r["ar_covers"] is not None])), 3) if s["ar_ci95_reported"] else None
        out[f"expected_F_{target_f}"] = s
    out["note"] = "The instrument is valid (exclusion and independence hold). Weakness is a precision problem, not a contradiction of identification."
    return out


# ---------------------------------------------------------------- T4 measurement error with a proxy
def t4_measurement_error(reps, rng):
    out = {}
    for rel in (0.3, 0.6, 0.9):
        rows = []
        for _ in range(reps):
            n = 500
            z = rng.normal(size=n); u = rng.normal(size=n)
            xt = 0.9 * z + 0.5 * u + rng.normal(scale=0.4, size=n)
            xm = xt + rng.normal(scale=math.sqrt(1.22 * (1 - rel) / rel), size=n)
            a = xt + rng.normal(scale=0.35, size=n)
            y = 0.5 * xt + 0.5 * u + rng.normal(scale=0.45, size=n)
            g = G("x", "y", ["z1", "x", "y"], ["U"], [["z1", "x"], ["U", "x"], ["U", "y"], ["x", "y"]], ["z1"])
            rows.append(run(pd.DataFrame({"z1": z, "x": xm, "a": a, "y": y}), g, "instrumental_variable", instrument_cols=["z1"], secondary_proxy_col="a"))
        out[f"reliability_{rel}"] = summarize(rows, 0.50)
    out["note"] = "Classical measurement error in x with a valid instrument: 2SLS stays consistent; a 'contradicted' verdict is a false alarm."
    return out


# ---------------------------------------------------------------- T5 epistemic status mechanics
def t5_status_mechanics():
    res = {}
    a = Assumption("A_EXCL", "exclusion", [AssumptionCategory.IDENTIFICATION])
    a.record_test(AssumptionTestRecord("split_sample", "necessary_implication", False))
    for _ in range(20):
        a.record_test(AssumptionTestRecord("replication", "necessary_implication", True))
    res["one_failure_then_20_passes"] = a.status.value
    b = Assumption("A_REL", "relevance", [AssumptionCategory.IDENTIFICATION], is_sufficiently_verifiable_from_data=True)
    b.record_test(AssumptionTestRecord("first_stage_f", "sufficient_evidence", False, details="F=7 < 10"))
    res["relevance_failing_F10_threshold_status"] = b.status.value
    c = Assumption("A_X", "x", [AssumptionCategory.IDENTIFICATION])
    c.record_test(AssumptionTestRecord("first_stage_f", "sufficient_evidence", False, details="Insufficient observations."))
    res["insufficient_sample_check_status"] = c.status.value
    # multiplicity: probability that at least one of k independent alpha=0.01 necessary tests fails on a valid design
    res["familywise_false_contradiction_prob_alpha0.01"] = {k: round(1 - 0.99 ** k, 3) for k in (1, 3, 5, 8, 12)}
    return res


# ---------------------------------------------------------------- T6 certificates: graph dependence of the Z3 check
def t6_certificate_graph_independence(rng):
    n = 800
    z = rng.normal(size=n); u = rng.normal(size=n)
    x = 0.8 * z + 0.6 * u + rng.normal(scale=0.5, size=n)
    y = 0.4 * x + 0.6 * u + 0.5 * z + rng.normal(scale=0.5, size=n)   # exclusion violated in truth
    df = pd.DataFrame({"z1": z, "x": x, "y": y})
    g_true = G("x", "y", ["z1", "x", "y"], ["U"], [["z1", "x"], ["U", "x"], ["U", "y"], ["x", "y"], ["z1", "y"]], ["z1"])
    g_wrong = G("x", "y", ["z1", "x", "y"], ["U"], [["z1", "x"], ["U", "x"], ["U", "y"], ["x", "y"]], ["z1"])
    # an absurd graph with many extra unrelated nodes and edges but the same z->x, no z->y
    g_absurd = G("x", "y", ["z1", "x", "y", "q1", "q2"], ["U", "V"],
                 [["z1", "x"], ["U", "x"], ["U", "y"], ["x", "y"], ["q1", "q2"], ["V", "q1"], ["q2", "y"]], ["z1"])
    out = {}
    for lab, g in (("true_graph_with_z_to_y", g_true), ("wrong_graph_omitting_z_to_y", g_wrong), ("absurd_graph_extra_nodes", g_absurd)):
        r = run(df, g, "instrumental_variable", instrument_cols=["z1"])
        cert = r["raw"]["certificate"]
        z3c = cert.get("graph_specific_linear_check") or cert.get("linear_z3_check") or {k: v for k, v in cert.items() if "z3" in k.lower()}
        out[lab] = {"certificate_status": cert["status"], "identified_conditionally": cert["identified_conditionally"],
                    "z3_summary": z3c if isinstance(z3c, dict) and len(json.dumps(z3c)) < 2500 else str(z3c)[:1500],
                    "verdict": r["verdict"], "estimate": r["est"], "ci95": r["ci"], "failed_tests": r["failed_tests"]}
    out["true_beta"] = 0.40
    out["note"] = ("The Z3 constraint system in _graph_specific_linear_z3_check is {pi1=c, pi2=c, b1*pi1=d, b2*pi2=d, pi!=0, b1!=b2}, "
                   "which is UNSAT for every graph: only the printed equation strings depend on the graph.")
    return out


# ---------------------------------------------------------------- T7 dependency graph semantics
def t7_dependency_graph():
    out = {}
    # (a) multiple paths + essential assumption
    g = AssumptionDependencyGraph()
    for aid in ("A1", "A2", "A3", "A4"):
        g.add_assumption(Assumption(aid, aid, [AssumptionCategory.CAUSAL]))
    g.add_node(EpistemicNode("C", EpistemicNodeType.SCIENTIFIC_CONCLUSION, "C"))
    g.add_derivation("r1", "C", ["A1", "A2"], "path1")
    g.add_derivation("r2", "C", ["A1", "A3"], "path2")
    out["two_paths_sets"] = g.minimal_sufficient_assumption_sets("C")
    out["two_paths_required"] = g.required_assumptions("C")
    out["remove_A2_survives"] = "C" in g.conclusions_surviving_removal(["A2"])["surviving_conclusions"]
    out["remove_A1_survives"] = "C" in g.conclusions_surviving_removal(["A1"])["surviving_conclusions"]
    # (b) contradicted assumption in one path only
    g.nodes["A2"].assumption.record_test(AssumptionTestRecord("t", "necessary_implication", False))
    aud = g.audit_conclusion("C")
    out["one_path_contradicted_intact_paths"] = aud["intact_consistent_paths"]
    # (c) exclusivity contradiction
    g.add_mutual_exclusivity("A1", "A3", "incompatible regimes")
    out["after_exclusivity_intact_paths"] = g.audit_conclusion("C")["intact_consistent_paths"]
    # (d) circular reasoning: C derived from D, D derived from C, plus A4 -> D
    h = AssumptionDependencyGraph()
    h.add_assumption(Assumption("A4", "A4", [AssumptionCategory.CAUSAL]))
    h.add_node(EpistemicNode("C", EpistemicNodeType.SCIENTIFIC_CONCLUSION, "C"))
    h.add_node(EpistemicNode("D", EpistemicNodeType.INTERMEDIATE_RESULT if hasattr(EpistemicNodeType, "INTERMEDIATE_RESULT") else list(EpistemicNodeType)[1], "D"))
    h.add_derivation("rc", "C", ["D"], "C from D")
    h.add_derivation("rd", "D", ["C"], "D from C (circular)")
    out["pure_cycle_sets"] = h.minimal_sufficient_assumption_sets("C")
    out["pure_cycle_survives_with_nothing_removed"] = "C" in h.conclusions_surviving_removal([])["surviving_conclusions"]
    # (e) assumption node that also has an incoming rule: minimal-set vs reachability disagreement
    k = AssumptionDependencyGraph()
    k.add_assumption(Assumption("A_GRAPH", "graph valid", [AssumptionCategory.CAUSAL]))
    k.add_assumption(Assumption("A_TEST", "a passed test", [AssumptionCategory.STATISTICAL] if hasattr(AssumptionCategory, "STATISTICAL") else [list(AssumptionCategory)[0]]))
    k.add_node(EpistemicNode("C", EpistemicNodeType.SCIENTIFIC_CONCLUSION, "C"))
    k.add_derivation("ra", "A_GRAPH", ["A_TEST"], "graph supported by test")
    k.add_derivation("rc", "C", ["A_GRAPH"], "C from graph")
    out["assumption_with_incoming_rule_sets"] = k.minimal_sufficient_assumption_sets("C")
    out["remove_A_TEST_survives_by_reachability"] = "C" in k.conclusions_surviving_removal(["A_TEST"])["surviving_conclusions"]
    # (f) truncation at max_sets=32: 6 independent OR-pairs ANDed -> 64 minimal sets
    t = AssumptionDependencyGraph()
    t.add_node(EpistemicNode("C", EpistemicNodeType.SCIENTIFIC_CONCLUSION, "C"))
    prem = []
    for i in range(6):
        t.add_assumption(Assumption(f"P{i}a", "a", [AssumptionCategory.CAUSAL])); t.add_assumption(Assumption(f"P{i}b", "b", [AssumptionCategory.CAUSAL]))
        t.add_node(EpistemicNode(f"M{i}", list(EpistemicNodeType)[1], f"M{i}"))
        t.add_derivation(f"r{i}a", f"M{i}", [f"P{i}a"], "a"); t.add_derivation(f"r{i}b", f"M{i}", [f"P{i}b"], "b")
        prem.append(f"M{i}")
    t.add_derivation("rc", "C", prem, "and")
    sets = t.minimal_sufficient_assumption_sets("C")
    out["truncation_true_minimal_sets"] = 64
    out["truncation_reported_sets"] = len(sets)
    out["truncation_reported_essential"] = t.required_assumptions("C")["essential_across_all_paths"]
    out["truncation_true_essential"] = []
    return out


# ---------------------------------------------------------------- T8 dependency graph on the real audit: graph validity status
def t8_graph_status_in_audit(rng):
    n = 600
    z = rng.normal(size=n); u = rng.normal(size=n)
    x = 0.8 * z + 0.6 * u + rng.normal(scale=0.5, size=n)
    y = 0.4 * x + 0.6 * u + 0.5 * z + rng.normal(scale=0.5, size=n)
    g_wrong = G("x", "y", ["z1", "x", "y"], ["U"], [["z1", "x"], ["U", "x"], ["U", "y"], ["x", "y"]], ["z1"])
    r = run(pd.DataFrame({"z1": z, "x": x, "y": y}), g_wrong, "instrumental_variable", instrument_cols=["z1"])
    nodes = r["raw"].get("dependency_graph_audit", {})
    return {"verdict": r["verdict"], "estimate": r["est"], "ci95": r["ci"], "true_beta": 0.4,
            "verified_assumptions": nodes.get("verified_assumptions"), "unsupported_assumptions": nodes.get("unsupported_assumptions"),
            "is_unconditionally_verified": nodes.get("is_unconditionally_verified"), "secondary_tags": r["tags"],
            "note": "Single invalid IV (undetectable). Checks how the supplied graph's validity is labelled."}


# ---------------------------------------------------------------- T9 TOST edge cases
def t9_tost():
    cases = {
        "true_zero_precise": tost_equivalence_test(0.00, 0.02, 0.10),
        "negligible_significant": tost_equivalence_test(0.04, 0.01, 0.10),
        "near_boundary_significant": tost_equivalence_test(0.08, 0.02, 0.10),
        "imprecise_zero": tost_equivalence_test(0.00, 0.08, 0.10),
        "ar_unbounded": tost_equivalence_test(0.00, 0.02, 0.10, ar_ci90={"ok": True, "bounded": False, "ar_ci": None}),
    }
    return {k: {kk: v[kk] for kk in ("ci90_wald", "p_tost", "practically_negligible_supported")} for k, v in cases.items()}


# ---------------------------------------------------------------- T10 BOED: identical hypotheses and MC bias
def _hyp(hid, edges, noise, priors):
    return CLI._parse_hypothesis({"hypothesis_id": hid, "treatment": "x", "outcome": "y",
                                  "scm": {"nodes": ["x", "m", "y"], "edges": {f"{a}->{b}": v for (a, b), v in edges.items()},
                                          "noise_sd": noise, "edge_prior_sd": {f"{a}->{b}": v for (a, b), v in priors.items()}},
                                  "observable_variables": ["x", "m", "y"], "latent_variables": []})


def t10_boed(rng):
    out = {}
    e = {("x", "m"): 0.5, ("m", "y"): 0.6}
    noise = {"x": 1.0, "m": 0.7, "y": 0.8}
    exp = CLI._parse_experiment({"experiment_id": "E", "observed_variables_after": ["x", "m", "y"], "sample_size_n": 200})
    for psd in (0.0, 0.05, 0.2, 0.5):
        H1 = _hyp("H1", e, noise, {("m", "y"): psd} if psd else {})
        H2 = _hyp("H2", e, noise, {("m", "y"): psd} if psd else {})
        eigs = [_evaluate_single_experiment(exp, [H1, H2], np.array([0.5, 0.5]), seed=s).expected_information_gain_bits for s in range(8)]
        out[f"identical_hypotheses_prior_sd_{psd}"] = {"engine_EIG_bits_mean": round(float(np.mean(eigs)), 4), "max": round(float(np.max(eigs)), 4),
                                                        "true_EIG_bits": 0.0, "sufficiently_informative_gate_0.15": bool(np.mean(eigs) >= 0.15)}
    # reference: analytic-ish EIG with fresh inner draws (reviewer nested MC) for a distinguishable pair
    HA = _hyp("HA", {("x", "m"): 0.5, ("m", "y"): 0.6}, noise, {("m", "y"): 0.2})
    HB = _hyp("HB", {("x", "m"): 0.5, ("x", "y"): 0.3}, noise, {("x", "y"): 0.2})
    for n in (20, 80):
        expn = CLI._parse_experiment({"experiment_id": "E", "observed_variables_after": ["x", "m", "y"], "sample_size_n": n})
        eng = float(np.mean([_evaluate_single_experiment(expn, [HA, HB], np.array([0.5, 0.5]), seed=s).expected_information_gain_bits for s in range(6)]))
        ref = reviewer_eig([HA, HB], ["x", "m", "y"], n, rng)
        out[f"distinguishable_pair_N{n}"] = {"engine_EIG_bits": round(eng, 4), "reviewer_EIG_fresh_inner_draws_bits": round(ref, 4)}
    return out


def reviewer_eig(hyps, vars_, n, rng, outer=300, inner=400):
    def mom(h, ov):
        _, mu, S = h.scm.moments(observed_vars=vars_, edge_overrides=ov)
        return mu, S
    def ll(X, mu, S):
        d = X.shape[1]; Si = np.linalg.inv(S); _, ld = np.linalg.slogdet(S); D = X - mu
        return -0.5 * (n * d * math.log(2 * math.pi) + n * ld + np.einsum("ij,jk,ik->", D, Si, D))
    from scipy.special import logsumexp
    vals = []
    for k in range(outer):
        kt = k % len(hyps)
        th = hyps[kt].scm.sample_parameter_draws(1, rng)[0]
        mu, S = mom(hyps[kt], th)
        X = rng.multivariate_normal(mu, S, size=n)
        lm = []
        for h in hyps:
            dr = h.scm.sample_parameter_draws(inner, rng)
            lm.append(logsumexp([ll(X, *mom(h, d)) for d in dr]) - math.log(inner))
        lp = np.array(lm) - logsumexp(lm)
        vals.append((lp[kt] - math.log(1 / len(hyps))) / math.log(2))
    return float(np.mean(vals))


# ---------------------------------------------------------------- T11 sequential learning
def t11_sequential(rng):
    out = {}
    HA = _hyp("HA", {("x", "m"): 0.5, ("m", "y"): 0.6}, {"x": 1.0, "m": 0.7, "y": 0.8}, {("m", "y"): 0.1})
    HB = _hyp("HB", {("x", "m"): 0.5, ("x", "y"): 0.3}, {"x": 1.0, "m": 0.7, "y": 0.8}, {("x", "y"): 0.1})
    exp = CLI._parse_experiment({"experiment_id": "E", "observed_variables_after": ["x", "m", "y"], "sample_size_n": 40})
    def sim(n, truth="HA", rho=0.0):
        e = np.zeros((n, 3)); w = rng.normal(size=(n, 3))
        for t in range(n):
            e[t] = (rho * e[t - 1] if t else 0) + w[t] * math.sqrt(1 - rho ** 2)
        x = e[:, 0]; m = 0.5 * x + 0.7 * e[:, 1]
        y = (0.6 * m if truth == "HA" else 0.3 * x) + 0.8 * e[:, 2]
        return pd.DataFrame({"x": x, "m": m, "y": y})
    # duplicate evidence: same dataset fed twice
    d = sim(40)
    p = {"HA": 0.5, "HB": 0.5}
    u1 = update_hypotheses_with_evidence([HA, HB], p, exp, d)
    u2 = update_hypotheses_with_evidence([HA, HB], u1.updated_posteriors, exp, d)
    out["duplicate_dataset_posterior_after_1"] = round(u1.updated_posteriors["HA"], 4)
    out["duplicate_dataset_posterior_after_2"] = round(u2.updated_posteriors["HA"], 4)
    # dependent observations: overconfidence on wrong answer rate
    res = {}
    for rho in (0.0, 0.9):
        wrong_conf = 0; acc = 0; R = 60
        for _ in range(R):
            truth = "HA" if rng.random() < 0.5 else "HB"
            u = update_hypotheses_with_evidence([HA, HB], {"HA": 0.5, "HB": 0.5}, exp, sim(40, truth, rho))
            acc += u.top_hypothesis_id == truth
            wrong_conf += (u.top_hypothesis_id != truth) and u.top_hypothesis_posterior >= 0.95
        res[f"rho_{rho}"] = {"accuracy": round(acc / R, 3), "posterior_ge_0.95_on_wrong": round(wrong_conf / R, 3)}
    out["autocorrelated_rows"] = res
    # strongly wrong prior: recovery
    u = update_hypotheses_with_evidence([HA, HB], {"HA": 0.01, "HB": 0.99}, exp, sim(200, "HA"))
    out["recovery_from_prior_0.01_after_N200"] = round(u.updated_posteriors["HA"], 4)
    # data contradicting all hypotheses (y depends on x and m with opposite signs, strong)
    x = rng.normal(size=200); m = 0.5 * x + 0.7 * rng.normal(size=200); y = 1.2 * m - 0.9 * x + 0.8 * rng.normal(size=200)
    u = update_hypotheses_with_evidence([HA, HB], {"HA": 0.5, "HB": 0.5}, exp, pd.DataFrame({"x": x, "m": m, "y": y}))
    out["contradict_all_outside_flag"] = bool(u.true_mechanism_likely_outside_library)
    out["contradict_all_top_posterior"] = round(u.top_hypothesis_posterior, 4)
    # mild absent mechanism: both channels present at half strength
    y2 = 0.3 * m + 0.15 * x + 0.8 * rng.normal(size=200)
    u = update_hypotheses_with_evidence([HA, HB], {"HA": 0.5, "HB": 0.5}, exp, pd.DataFrame({"x": x, "m": m, "y": y2}))
    out["both_channels_half_strength_outside_flag"] = bool(u.true_mechanism_likely_outside_library)
    out["both_channels_half_strength_top"] = [u.top_hypothesis_id, round(u.top_hypothesis_posterior, 4)]
    return out


# ---------------------------------------------------------------- T12 composite hypothesis
def t12_composite():
    HA = _hyp("HA", {("x", "m"): 0.5, ("m", "y"): 0.6}, {"x": 1.0, "m": 0.7, "y": 0.8}, {})
    HB = _hyp("HB", {("x", "m"): 0.5, ("x", "y"): 0.3}, {"x": 1.0, "m": 0.7, "y": 0.8}, {})
    C = build_composite_hypothesis(HA, HB)
    HC = _hyp("HC", {("x", "m"): 0.5, ("y", "x"): 0.4}, {"x": 1.0, "m": 0.7, "y": 0.8}, {})
    HD = _hyp("HD", {("x", "m"): 0.5, ("x", "y"): 0.4}, {"x": 1.0, "m": 0.7, "y": 0.8}, {})
    out = {"composite_edges": {f"{a}->{b}": v for (a, b), v in C.scm.edges.items()},
           "both_mechanisms_fully_operative_would_be": {"x->m": 0.5, "m->y": 0.6, "x->y": 0.3}}
    try:
        C2 = build_composite_hypothesis(HC, HD)
        out["opposite_direction_composite_edges"] = {f"{a}->{b}": v for (a, b), v in C2.scm.edges.items()}
        try:
            C2.scm.moments(observed_vars=["x", "y"])
            out["cycle_composite_moments"] = "computed without error (cycle x->y->x accepted)"
        except Exception as ex:  # noqa: BLE001
            out["cycle_composite_moments"] = f"error: {type(ex).__name__}: {str(ex)[:120]}"
    except Exception as ex:  # noqa: BLE001
        out["opposite_direction_composite"] = f"error at construction: {type(ex).__name__}: {str(ex)[:160]}"
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=60)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args()
    rng = np.random.default_rng(6060)
    tests = {
        "T1_backdoor_adjustment_lag": lambda: t1_backdoor_lag(a.reps, rng),
        "T2_valid_strong_iv_calibration": lambda: t2_valid_iv(a.reps, rng),
        "T3_valid_weak_iv": lambda: t3_weak_iv(a.reps, rng),
        "T4_measurement_error_false_contradiction": lambda: t4_measurement_error(a.reps, rng),
        "T5_status_mechanics": t5_status_mechanics,
        "T6_certificate_graph_independence": lambda: t6_certificate_graph_independence(rng),
        "T7_dependency_graph_semantics": t7_dependency_graph,
        "T8_graph_validity_status_in_audit": lambda: t8_graph_status_in_audit(rng),
        "T9_tost_cases": t9_tost,
        "T10_boed_math": lambda: t10_boed(rng),
        "T11_sequential_learning": lambda: t11_sequential(rng),
        "T12_composite_hypothesis": t12_composite,
    }
    res = {}
    if a.out.exists():
        res = json.loads(a.out.read_text())
    for k, f in tests.items():
        if a.only and not any(k.startswith(o) for o in a.only):
            continue
        t0 = time.time()
        try:
            res[k] = f()
        except Exception as ex:  # noqa: BLE001
            import traceback
            res[k] = {"error": f"{type(ex).__name__}: {ex}", "trace": traceback.format_exc()[-1500:]}
        res[k + "_seconds"] = round(time.time() - t0, 1)
        print(k, "done", res[k + "_seconds"], flush=True)
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
