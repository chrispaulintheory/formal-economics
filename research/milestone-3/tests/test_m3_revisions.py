"""Milestone 3 post-review regression test suite.

Verifies every required technical and scientific fix from Gemini's Milestone 3
independent review (research/reviews/milestone-3/):
  1. Rabinowitsch denominator saturation in debugger/solver.py (eq_consistent & check).
  2. Gemini Counterexample 1: Backward-looking SFC households with consistent terminal
     wealth liquidation (CONSFN_T12 + TERMINAL) close uniquely under active FTPL
     (with ENDOWMENT, STICKY_PC, and PRICES_CONFLICT_DEMAND).
  3. Gemini Counterexample 2: Full 3-period CONSFN + active FTPL without artificial
     TERMINAL (B_3 = 0) closes uniquely (Patinkin real-balance FTPL).
  4. Gemini Counterexample 3: 50% hand-to-mouth TANK households + 50% bond-pricing
     intermediaries close uniquely under active FTPL with identical P path to FTPL_FLEX.
  5. Finite-horizon equation-counting audit on discovery/closures.json (52/56
     overdetermined models have 20 or 21 equations in 19 unknowns; non-active
     tax_rule_terminal + sfc triggers identical Rule 5 overdetermination).
  6. Lean vs Python MUS granularity audit: Python JOINT_PREDET 7-block MUS contains
     14 scalar equations in 13 unknowns (full JOINT_PREDET has 20 in 19).
  7. SPF vintage-alignment regression test: F5 (29 Apr 2022) benchmarked against
     information-matched SPF 2022Q2 (NOT pre-war SPF 2022Q1); SPF 2022Q2 passes F5-a;
     zero comparative wins; full latest-vintage robustness across F1-F6.
  8. Mechanism library attribution check: M-CONFLICT does not cite F3 as contradicting
     evidence.

Usage: python3 -I research/milestone-3/tests/test_m3_revisions.py
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import sympy as sp
import yaml

M3 = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(M3 / "models"), str(M3 / "debugger")]

import blocks
import debugger as dbg
import solver


def _sol_dict(res):
    assert res.status == "unique", f"Expected unique solution, got {res.status}: {res.note}"
    return {str(k): float(sp.re(sp.N(v, 30))) for k, v in res.solutions[0].items()}


def test_rabinowitsch_saturation():
    x, y, u, v = sp.symbols("x y u v", positive=True)
    xr, yr = sp.symbols("xr yr", real=True)

    # 1. Gemini's direct soundness counterexample: x/y = 2 and x/y = 3
    rel1 = [sp.Eq(x / y, 2), sp.Eq(x / y, 3)]
    assert solver.eq_consistent(rel1) is False, "eq_consistent failed on x/y=2, x/y=3"
    r1 = solver.check(rel1)
    assert r1.status == "unsat", f"check() should return unsat, got {r1.status}"

    # 2. Spurious zero-denominator with free dimension (would look positive-dim without saturation)
    rel2 = [sp.Eq(x / y, 2), sp.Eq(x / y, 3), sp.Eq(u, v)]
    assert solver.eq_consistent(rel2) is False
    r2 = solver.check(rel2)
    assert r2.status == "unsat", f"check() should return unsat (not unsat_sampled), got {r2.status}"

    # 3. Removable singularity at x = 1: x/(x-1) - 1/(x-1) = 1 AND x = 1
    rel3 = [sp.Eq(xr / (xr - 1) - 1 / (xr - 1), 1), sp.Eq(xr, 1)]
    assert solver.eq_consistent(rel3) is False, "Failed to catch removable singularity denom=0"
    assert solver.check(rel3).status == "unsat"

    # 4. Mixed valid root (2, 1) and spurious zero-denominator root (0, 0) with real symbols
    rel4 = [sp.Eq(xr / yr, 2), sp.Eq(yr * (yr - 1), 0)]
    assert solver.eq_consistent(rel4) is True
    r4 = solver.check(rel4)
    assert r4.status == "unique", f"Spurious (0,0) root leaked into check(): {r4}"
    s4 = _sol_dict(r4)
    assert math.isclose(s4["xr"], 2.0, abs_tol=1e-9) and math.isclose(s4["yr"], 1.0, abs_tol=1e-9)

    # 5a. SymPy-folded False equality (1 / (1 + 1/xr) == 1 folds to BooleanFalse)
    rel5a = [sp.Eq(1 / (1 + 1 / xr), 1), sp.Eq(xr, 0)]
    assert solver.eq_consistent(rel5a) is False
    assert solver.check(rel5a).status == "unsat"

    # 5b. Non-collapsing nested fraction with zero inner denominator: 1 / (1 + 1/xr) = xr at xr = 0
    rel5b = [sp.Eq(1 / (1 + 1 / xr), xr), sp.Eq(xr, 0)]
    assert solver.eq_consistent(rel5b) is False
    assert solver.check(rel5b).status == "unsat"

    # 6. Legitimate rational system still solves cleanly
    rel6 = [sp.Eq(x / y, 2), sp.Eq(x + y, 6)]
    assert solver.eq_consistent(rel6) is True
    s6 = _sol_dict(solver.check(rel6))
    assert math.isclose(s6["x"], 4.0, abs_tol=1e-9) and math.isclose(s6["y"], 2.0, abs_tol=1e-9)

    # 7. Repeated root (M4 review adversarial audit): x / (x^2 + 1) = 1/2 -> (x - 1)^2 = 0 must be 'unique'
    rel7 = [sp.Eq(xr / (xr**2 + 1), sp.Rational(1, 2))]
    r7 = solver.check(rel7)
    assert r7.status == "unique", f"Repeated root misclassified as {r7.status}: {r7.solutions}"
    assert math.isclose(float(sp.re(sp.N(r7.solutions[0][xr], 30))), 1.0, abs_tol=1e-9)


def test_counterexample_1_consfn_t12_with_terminal():
    """Backward-looking SFC households at t=1,2 + TERMINAL (B_3 = 0) + active FTPL -> unique."""
    p = blocks.PARAMS
    B = blocks.make_blocks(p)
    consfn_t12 = blocks.Block(
        "CONSFN_T12",
        "behavioural",
        "SFC consumption function at t=1,2 only; t=3 liquidates terminal wealth so B_3=0.",
        ["M3 review counterexample 1"],
        lambda p: [
            sp.Eq(
                blocks.C[t] * blocks.P[t],
                p["alpha1"] * ((1 - p["tau"]) * blocks.Y[t] + p["transfer"][t]) * blocks.P[t]
                + p["alpha2"] * (p["B0"] if t == 0 else blocks.B[t - 1]),
            )
            for t in range(2)
        ],
    )
    consfn_t12.relations = consfn_t12.build(p)
    B["CONSFN_T12"] = consfn_t12
    D = dbg.Debugger(B)

    base_active = ["BUDGET", "GOODS", "FISCAL_ACTIVE_EARLY", "FISCAL_ACTIVE_LATE", "TERMINAL", "PEG", "CONSFN_T12"]

    # Case 1a: ENDOWMENT
    names_endow = base_active + ["ENDOWMENT", "WAGES_FIXED"]
    st = D.structure(names_endow)
    assert st["equations"] == 19 and st["unknowns"] == 19
    s1 = _sol_dict(D.check(names_endow))
    assert math.isclose(s1["P1"], 0.6000, abs_tol=1e-3)
    assert math.isclose(s1["P2"], 0.5984, abs_tol=1e-3)
    assert math.isclose(s1["P3"], 1.2732, abs_tol=1e-3)

    # Case 1b: STICKY_PC
    names_sticky = base_active + ["STICKY_PC", "WAGES_FIXED"]
    s2 = _sol_dict(D.check(names_sticky))
    assert math.isclose(s2["P1"], 0.9584, abs_tol=1e-3)
    assert math.isclose(s2["P2"], 0.9186, abs_tol=1e-3)
    assert math.isclose(s2["P3"], 1.1179, abs_tol=1e-3)

    # Case 1c: PRICES_CONFLICT_DEMAND
    names_conf = base_active + ["PRICES_CONFLICT_DEMAND", "WAGES_CONFLICT"]
    s3 = _sol_dict(D.check(names_conf))
    assert math.isclose(s3["P1"], 0.9223, abs_tol=1e-3)
    assert math.isclose(s3["P2"], 0.8822, abs_tol=1e-3)
    assert math.isclose(s3["P3"], 1.1348, abs_tol=1e-3)


def test_counterexample_2_patinkin_sfc_no_terminal():
    """Full 3-period CONSFN + active surpluses WITHOUT artificial TERMINAL (B_3=0) -> unique."""
    B = blocks.make_blocks()
    D = dbg.Debugger(B)
    names = [
        "BUDGET", "GOODS", "FISCAL_ACTIVE_EARLY", "FISCAL_ACTIVE_LATE",
        "PEG", "CONSFN", "ENDOWMENT", "WAGES_FIXED",
    ]
    st = D.structure(names)
    assert st["equations"] == 19 and st["unknowns"] == 19
    s = _sol_dict(D.check(names))
    assert math.isclose(s["P1"], 0.6000, abs_tol=1e-3)
    assert math.isclose(s["P2"], 0.5984, abs_tol=1e-3)
    assert math.isclose(s["P3"], 0.5570, abs_tol=1e-3)
    assert math.isclose(s["B1"], 95.74, abs_tol=1e-2)
    assert math.isclose(s["B2"], 89.12, abs_tol=1e-2)


def test_counterexample_3_tank_households_and_intermediaries():
    """50% static hand-to-mouth households + 50% bond-pricing savers/intermediaries under active FTPL."""
    p = blocks.PARAMS
    B = blocks.make_blocks(p)
    CH = sp.symbols("CH1:4", positive=True)
    CS = sp.symbols("CS1:4", positive=True)
    lam = sp.Rational(1, 2)

    tank_block = blocks.Block(
        "TANK",
        "behavioural",
        "50% hand-to-mouth (C_t^H = (1-tau) Y_t + transfer_t), 50% bond-pricing savers obeying Euler.",
        ["M3 review counterexample 3"],
        lambda p: (
            [sp.Eq(CH[t], (1 - p["tau"]) * blocks.Y[t] + p["transfer"][t]) for t in range(3)]
            + [sp.Eq(blocks.C[t], lam * CH[t] + (1 - lam) * CS[t]) for t in range(3)]
            + [sp.Eq(blocks.Q[t] * blocks.P[t + 1] * CS[t + 1], p["beta"] * blocks.P[t] * CS[t]) for t in range(2)]
        ),
    )
    tank_block.relations = tank_block.build(p)
    B["TANK"] = tank_block
    D = dbg.Debugger(B)

    tank_names = [
        "BUDGET", "TERMINAL", "FISCAL_ACTIVE_EARLY", "FISCAL_ACTIVE_LATE",
        "PEG", "TANK", "GOODS", "ENDOWMENT", "WAGES_FIXED",
    ]
    st = D.structure(tank_names)
    assert st["equations"] == 25 and st["unknowns"] == 25
    s_tank = _sol_dict(D.check(tank_names))
    s_ftpl = _sol_dict(D.check(blocks.MODELS["FTPL_FLEX"]))
    for k in ("P1", "P2", "P3", "B1", "B2", "Y1", "Y2", "Y3"):
        assert math.isclose(s_tank[k], s_ftpl[k], abs_tol=1e-6), f"Mismatch on {k}: {s_tank[k]} vs {s_ftpl[k]}"
    assert math.isclose(s_tank["P1"], 1.0244, abs_tol=1e-3)
    assert math.isclose(s_tank["P2"], 1.0462, abs_tol=1e-3)
    assert math.isclose(s_tank["P3"], 1.0685, abs_tol=1e-3)


def test_finite_horizon_equation_counting_audit():
    """Verify the 52/56 equation-counting breakdown in closures.json and Rule 5 (non-active tax_rule_terminal)."""
    B = blocks.make_blocks()
    D = dbg.Debugger(B)
    closures = json.loads((M3 / "discovery" / "closures.json").read_text())
    assert len(closures) == 112
    over_gt19 = 0
    over_total = 0
    for row in closures:
        st = D.structure(row["blocks"])
        assert st["unknowns"] == 19
        if row["cls"] == "overdetermined":
            over_total += 1
            if st["equations"] >= 20:
                over_gt19 += 1
    assert over_total == 56
    assert over_gt19 == 52, f"Expected 52/56 overdetermined models with >=20 eqs, got {over_gt19}/{over_total}"

    rules = json.loads((M3 / "discovery" / "rules.json").read_text())
    rule_set = {(tuple(tuple(c) for c in r["conditions"]), r["cls"], r["support"]) for r in rules}
    assert ((("fiscal", "tax_rule_terminal"), ("households", "sfc")), "overdetermined", 14) in rule_set


def test_python_mus_equation_count_granularity():
    """Verify JOINT_PREDET full model is 20 eqs in 19 unknowns, while its 7-block MUS is 14 eqs in 13 unknowns."""
    B = blocks.make_blocks()
    D = dbg.Debugger(B)
    st_full = D.structure(blocks.MODELS["JOINT_PREDET"])
    assert st_full["equations"] == 20 and st_full["unknowns"] == 19

    mus_blocks = [
        "BUDGET", "TERMINAL", "FISCAL_ACTIVE_EARLY", "FISCAL_ACTIVE_LATE",
        "PEG", "PRICES_CONFLICT", "WAGES_CONFLICT",
    ]
    st_mus = D.structure(mus_blocks)
    assert st_mus["equations"] == 14 and st_mus["unknowns"] == 13
    assert D.eq_sat(mus_blocks) is False
    for b in mus_blocks:
        assert D.eq_sat([x for x in mus_blocks if x != b]) is True


def test_spf_vintage_alignment_and_latest_robustness():
    """Verify F5 is benchmarked against information-matched SPF 2022Q2 (which passes F5-a)
    and that latest-vintage robustness is populated for all F1-F6 cells without verdict flips."""
    res = json.loads((M3 / "forecast" / "results.json").read_text())

    # SPF 2022Q1 explicitly marked NOT information-matched for F5
    assert res["SPF-2022Q1"]["information_matched_for_F5"] is False

    # SPF 2022Q2 information-matched for F5 and passes F5-a
    s22q2 = res["SPF-2022Q2"]
    assert s22q2["information_matched_for_F5"] is True
    assert abs(s22q2["implied_4q_cpi_2022Q2_to_2023Q1"] - 4.61) < 0.02
    assert abs(s22q2["F5a_threshold"] - 4.27) < 0.02
    assert s22q2["SPF_passes_F5a"] is True
    assert s22q2["SPF_passes_F5b_level"] is True

    # F3 definition-dependent: F3-a fails (+0.6 pp < +1.0 pp), F3-b passes (+0.6 pp >= +0.5 pp)
    assert res["F3-a"]["passes"] is False
    assert res["F3-b"]["passes"] is True
    assert abs(res["F3-a"]["max_rise_pp"] - 0.6) < 1e-6
    assert abs(res["F3-a"]["latest_vintage_max_rise_pp"] - 0.6) < 1e-6

    # Latest-vintage robustness present and non-flipping across F1-F6
    for cell in ("F1-a", "F1-b", "F1-c", "F1-d"):
        assert res[cell]["latest_vintage_passes"] is True
    for cell in ("F2-a", "F2-b", "F3-a", "F3-b", "F3-c", "F3-d", "F4-a", "F4-c", "F5-a", "F5-b", "F5-c", "F6-proxy"):
        assert "latest_vintage_passes" in res[cell], f"Missing latest_vintage_passes in {cell}"
        assert res[cell]["latest_vintage_passes"] == res[cell]["passes"], f"Unexpected vintage flip in {cell}"


def test_library_m_conflict_attribution():
    """Verify M-CONFLICT no longer cites F3 stagflation failure as contradicting evidence."""
    lib = yaml.safe_load((M3 / "mechanisms" / "library.yaml").read_text())
    m_conflict = [e for e in lib["entries"] if e["id"] == "M-CONFLICT"][0]
    for item in m_conflict.get("contradicting_evidence", []):
        assert "F3" not in str(item), f"Unsupported F3 attribution remains in M-CONFLICT: {item}"


TESTS = [
    test_rabinowitsch_saturation,
    test_counterexample_1_consfn_t12_with_terminal,
    test_counterexample_2_patinkin_sfc_no_terminal,
    test_counterexample_3_tank_households_and_intermediaries,
    test_finite_horizon_equation_counting_audit,
    test_python_mus_equation_count_granularity,
    test_spf_vintage_alignment_and_latest_robustness,
    test_library_m_conflict_attribution,
]


def main():
    for fn in TESTS:
        fn()
        print(f"PASS  {fn.__name__}")
    print(f"\nAll {len(TESTS)}/{len(TESTS)} Milestone 3 revision regression tests passed.")


if __name__ == "__main__":
    main()
