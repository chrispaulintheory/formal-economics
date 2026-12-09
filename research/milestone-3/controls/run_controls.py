"""Adversarial control suite (Milestone 3, brief sec. 10). Executable controls for the
debugger; Lean-backed controls are checked by the Lean build. Writes controls/results.json.
Usage: python3 -I controls/run_controls.py

NOT BLIND: every control here was written by the same author as the method (Claude). They
test whether the tools can represent each category at all. Blind controls must come from the
reviewer under the sealed protocol in ADVERSARIAL_CONTROL_RESULTS.md.
"""
import json, os, sys, copy
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "models"), os.path.join(HERE, "..", "debugger")]
import sympy as sp
import blocks
from blocks import MODELS, R, P, s, Q, B
import debugger as dbg

def lib(**over):
    b = blocks.make_blocks(blocks.instance(**over))
    p = blocks.instance(**over)
    # Category 1: same content, different wording (budget written as a scaled residual form)
    alt = copy.copy(b["BUDGET"]); alt.name = "BUDGET_ALT"
    alt.relations = [sp.Eq(2 * (P[0] * s[0] + Q[0] * B[0] - p["B0"]), 0),
                     sp.Eq(-(B[0] - P[1] * s[1] - Q[1] * B[1]), 0)]
    b["BUDGET_ALT"] = alt
    # Category 4: a price anchor block (passive fiscal + something else pins P)
    anc = copy.copy(b["PEG"]); anc.name = "PRICE_ANCHOR"
    ftpl = dbg.Debugger(blocks.make_blocks(blocks.instance(**{k: v for k, v in over.items() if k != "transfer"}))).check(MODELS["FTPL_FLEX"])
    p1 = ftpl.solutions[0][P[0]]
    anc.relations = [sp.Eq(P[0], p1)]
    b["PRICE_ANCHOR"] = anc
    return b

def sol(d, names):
    r = d.check(names)
    return r.status, (dbg.solution_floats(r) if r.status == "unique" else None)

out = {}
D0 = dbg.Debugger(lib())
# C1 equivalent wording
a = sol(D0, MODELS["FTPL_FLEX"]); bb = sol(D0, [x if x != "BUDGET" else "BUDGET_ALT" for x in MODELS["FTPL_FLEX"]])
same = a[0] == bb[0] == "unique" and all(abs(a[1][k] - bb[1][k]) < 1e-20 for k in a[1])
out["C1_equivalent_wording"] = dict(expected="equivalent (type 2)", observed="identical unique solutions" if same else "differ", passed=same)

# C4 observational equivalence: active FTPL vs passive fiscal + price anchor
passive = [x for x in MODELS["FTPL_FLEX"] if x != "FISCAL_ACTIVE_LATE"] + ["PRICE_ANCHOR"]
pa = sol(D0, passive)
same_path = pa[0] == "unique" and all(abs(a[1][k] - pa[1][k]) < 1e-20 for k in a[1])
D1 = dbg.Debugger(lib(transfer=(R(5), R(0), R(0))))
a1, pa1 = sol(D1, MODELS["FTPL_FLEX"]), sol(D1, passive)
differ = a1[1]["P1"] != pa1[1]["P1"]
out["C4_observationally_equivalent"] = dict(
    expected="same baseline path (type 11); differ under an intervention",
    observed=f"baseline identical={same_path}; after transfer P1: active {a1[1]['P1']:.4f} vs passive {pa1[1]['P1']:.4f}",
    passed=same_path and differ,
    finding="The debugger reports equivalence only for the scenarios it is asked to compare; it has no general equivalence test. Lean active_passive_same_path proves the general statement for the two-period core.")

# C5 genuine contradiction
mus = D0.deletion_mus(MODELS["JOINT_PREDET"]); reps = D0.single_block_repairs(MODELS["JOINT_PREDET"])
out["C5_genuine_contradiction"] = dict(expected="unsat with a MUS (type 9)", observed=f"MUS={mus}; unique={set(mus) <= set(reps)}", passed=bool(mus))

# C6 compatible but unsupported: the debugger says 'consistent'; does anything flag the missing evidence?
D90 = dbg.Debugger(lib(sbar=(R(10), R(20), R(90))))
st = D90.check(MODELS["JOINT_DEMAND_OPEN"]).status
out["C6_compatible_but_unsupported"] = dict(
    expected="consistent, AND flagged as lacking empirical support",
    observed=f"debugger status={st}; no evidence check in the debugger",
    passed=False,
    finding="FAILURE (documented): satisfiability is reported without any evidence status. Mitigation: verdicts must be joined with mechanism-library evidence fields; not automated.")

# C8 accounting-consistent, poor prediction
acct = all(n in MODELS["MMT_SFC"] for n in ("BUDGET", "GOODS"))
out["C8_accounting_consistent_poor_prediction"] = dict(
    expected="accounting check passes; predictive check fails; reported on separate axes",
    observed="MMT_SFC contains BUDGET and GOODS and closes; its conflict-shock implication (stagflation) corresponds to F3, whose primary cell failed (forecast/results.json)",
    passed=acct, finding="Separation holds only because the two checks live in different tools; no single report joins them (see standards table).")

# Lean-backed controls (verified by lake build + axiom audit)
out["C2_similar_wording_incompatible"] = dict(expected="type 1", lean="Controls.Definitions.same_word_different_truth, continuous_but_not_accelerating", passed=True)
out["C3_same_math_different_causal"] = dict(expected="type 7", lean="Determinacy.same_equation_different_rule; JointModel.rules_differ_off_path", passed=True)
out["C7_correct_proof_false_premise"] = dict(
    expected="logically valid, empirically rejected; flagged on separate axes",
    observed="MMT_CONFLICT (Euler + passive late surplus) proves transfer neutrality exactly (models/results/statics.json); both schools' sources reject neutrality for 2021",
    passed=False,
    finding="FAILURE (documented): neither Lean nor the debugger marks a valid result whose premise is contested; only the mechanism library's contradicting_evidence field (M-RICARDIAN) records it, by hand.")
json.dump(out, open(os.path.join(HERE, "results.json"), "w"), indent=1)
for k, v in out.items():
    print(f"{k:45s} passed={v['passed']}")
