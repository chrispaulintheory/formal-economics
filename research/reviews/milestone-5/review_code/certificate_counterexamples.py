"""Counterexamples to the Milestone 5 identification certificates (formal/identification_verifier.py).

Each case builds a causal graph in which the claimed effect is NOT identified (or the certificate's
claim is otherwise false) and records what the developer's certify_identification() returns.
The developer's code is imported read-only.

Run: research/milestone-5/.venv/bin/python research/reviews/milestone-5/review_code/certificate_counterexamples.py
Writes research/reviews/milestone-5/outputs/certificate_counterexamples.json
"""
from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path

import numpy as np

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "research" / "milestone-5" / "src"))

from m5.formal.identification_verifier import certify_identification  # noqa: E402
from m5.mechanisms.spec import CausalGraphSpec  # noqa: E402

OUT = ROOT / "research" / "reviews" / "milestone-5" / "outputs" / "certificate_counterexamples.json"


def cert(name, g, regime, ivs=None):
    c = certify_identification(name, "X causes Y", g, design_regime=regime, available_instruments=ivs)
    d = c.__dict__ if hasattr(c, "__dict__") else dict(c)
    return {k: d.get(k) for k in ("identified_under_stated_assumptions", "identification_method",
                                   "z3_formal_result", "z3_proof_witness", "valid_instruments", "open_backdoor_paths") if k in d} | {
        "all_fields": sorted(d.keys())}


def main():
    cases = {}

    # 1. Instrument that violates exclusion (Z -> Y) AND exogeneity (U -> Z): not identified.
    g1 = CausalGraphSpec("bad_iv", "X", "Y", ["X", "Y", "Z"], ["U"],
                         [("Z", "X"), ("Z", "Y"), ("U", "Z"), ("U", "X"), ("U", "Y"), ("X", "Y")], instruments=["Z"])
    cases["iv_with_direct_effect_and_confounded_instrument"] = {
        "truth": "NOT identified: Z->Y violates exclusion and U->Z violates exogeneity",
        "certificate": cert("CX1", g1, "instrumental_variable", ["Z"])}

    # 2. Instrument name that does not exist in the graph at all.
    g2 = CausalGraphSpec("phantom_iv", "X", "Y", ["X", "Y"], ["U"], [("U", "X"), ("U", "Y"), ("X", "Y")])
    cases["instrument_not_in_graph"] = {
        "truth": "NOT identified: the graph has no instrument; the named one is a phantom",
        "certificate": cert("CX2", g2, "instrumental_variable", ["NOT_A_VARIABLE"])}

    # 3. 'Controlled intervention' on an unobserved treatment node.
    g3 = CausalGraphSpec("unobs_treat", "X", "Y", ["Y"], ["X", "U"], [("U", "X"), ("U", "Y"), ("X", "Y")])
    cases["intervention_on_unobserved_treatment"] = {
        "truth": "Not certifiable: X is not measured, so no do(X) experiment can be analysed",
        "certificate": cert("CX3", g3, "controlled_intervention")}

    # 4. Multi-environment design where the environment directly shifts Y (invariance violated).
    g4 = CausalGraphSpec("env_direct", "X", "Y", ["X", "Y", "E"], ["U"],
                         [("E", "X"), ("E", "Y"), ("U", "X"), ("U", "Y"), ("X", "Y")])
    cases["environment_with_direct_effect_on_outcome"] = {
        "truth": "NOT identified: E->Y breaks invariance; E is an invalid instrument",
        "certificate": cert("CX4", g4, "multi_environment_invariance")}

    # 5. Back-door path longer than the path-search cutoff (6) through an unobserved chain.
    chain = [f"U{i}" for i in range(7)]
    edges = [("X", "Y"), (chain[0], "X")] + [(chain[i + 1], chain[i]) for i in range(6)]
    edges += [(chain[6], "W1"), ("W1", "Y")]
    g5 = CausalGraphSpec("long_backdoor", "X", "Y", ["X", "Y"], chain + ["W1"], edges)
    cases["backdoor_longer_than_cutoff"] = {
        "truth": "NOT identified: open back-door X<-U0<-...<-U6->W1->Y entirely unobserved (length 10)",
        "certificate": cert("CX5", g5, "observational_only")}
    import networkx as nx
    from m5.formal import identification_verifier as iv
    G5 = nx.DiGraph(edges)
    cases["backdoor_longer_than_cutoff"]["networkx_path_search_open_paths"] = len(
        iv._find_open_backdoor_paths(G5, "X", "Y", set(chain + ["W1"]))[0])
    cases["backdoor_longer_than_cutoff"]["networkx_true_d_separated_given_empty_after_removing_X_out"] = bool(
        nx.is_d_separator(nx.DiGraph([e for e in edges if e[0] != "X"]), {"X"}, {"Y"}, set()))

    # 6. Z3 witness constancy: two unrelated worlds receive byte-identical 'proofs'.
    ga = CausalGraphSpec("a", "X", "Y", ["X", "Y"], ["U"], [("U", "X"), ("U", "Y")])
    gb = CausalGraphSpec("b", "P", "Q", ["P", "Q"], ["V"], [("V", "P"), ("V", "Q"), ("P", "Q")])
    wa, wb = cert("CXa", ga, "observational_only")["z3_proof_witness"], cert("CXb", gb, "observational_only")["z3_proof_witness"]
    cases["z3_witness_is_world_independent"] = {
        "truth": "A proof about a specific world should depend on that world",
        "witness_world_a": wa, "witness_world_b": wb, "identical": json.dumps(wa, sort_keys=True, default=str) ==
        json.dumps(wb, sort_keys=True, default=str)}

    # 7. 'PROVEN_OBSERVATIONALLY_EQUIVALENT' under feedback, but with non-Gaussian errors the direction is
    #    identified (Shimizu et al. 2006 LiNGAM). Simulate X->Y with skewed (exponential) noise and recover the
    #    direction with the Hyvarinen & Smith (2013) skewness measure.
    g7 = CausalGraphSpec("feedback", "X", "Y", ["X", "Y"], [], [("X", "Y")], feedback_pairs=[("X", "Y")])
    rng = np.random.default_rng(20261208)
    hits = 0
    for _ in range(200):
        x = rng.exponential(1, 300) - 1
        y = 0.6 * x + (rng.exponential(1, 300) - 1)
        xs, ys = (x - x.mean()) / x.std(), (y - y.mean()) / y.std()
        rho = np.mean(xs * ys)
        r = rho * np.mean(xs ** 2 * ys - xs * ys ** 2)
        hits += r > 0  # positive => X -> Y
    cases["nongaussian_direction_identifiable"] = {
        "truth": "Under non-Gaussian independent errors the causal direction is identified from observational data",
        "certificate": cert("CX7", g7, "observational_only"),
        "skewness_direction_test_correct_of_200": int(hits)}

    OUT.write_text(json.dumps(cases, indent=1, default=str))
    for k, v in cases.items():
        c = v.get("certificate", {})
        print(k, c.get("identified_under_stated_assumptions"), c.get("identification_method"),
              c.get("z3_formal_result"), {kk: vv for kk, vv in v.items() if kk not in ("certificate", "truth",
                                                                                       "witness_world_a", "witness_world_b")})


if __name__ == "__main__":
    main()
