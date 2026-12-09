"""New adversarial cases for the Milestone 5 structural compiler and exact solver
(src/m5/formal/structural_compiler.py), imported read-only.

Run: research/milestone-5/.venv/bin/python research/reviews/milestone-5/review_code/structural_audit.py
Writes research/reviews/milestone-5/outputs/structural_audit.json
"""
from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path

import networkx as nx
import sympy as sp

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "research" / "milestone-5" / "src"))
from m5.formal import structural_compiler as sc  # noqa: E402

OUT = ROOT / "research" / "reviews" / "milestone-5" / "outputs" / "structural_audit.json"
FULL = ("M1_DEMAND_SLACK", "M2_CAPACITY_NONLINEAR", "M3_ENERGY_IMPORT_SUPPLY", "M5_EXPECTATIONS_ANCHORED",
        "M7_FISCAL_VALUATION_FTPL")


def short(r):
    d = r.to_dict()
    return {k: d[k] for k in ("passed", "dimensional_ok", "denominator_safe", "spectral_radius_at_default",
                              "dynamically_stable_at_default", "errors", "warnings")}


def safe(f):
    try:
        return f()
    except Exception as e:  # record crashes as findings
        return {"crash": f"{type(e).__name__}: {e}"}


def main():
    out = {"compiler": {}, "solver": {}}
    endog, eqs, dims, box = sc.build_unified_macro_system(FULL)
    pi_eq, pi_dim = eqs["BEH_inflation"]
    pi, pi_l, b_l, i_l, slack_l = sp.symbols("pi pi_l b_l i_l slack_l", real=True)

    # S1: explosive inflation equation. Stability is computed from a hand-coded Jacobian with fixed numbers,
    #     not from the equations, so it cannot see this.
    out["compiler"]["S1_explosive_inflation_root_1.5"] = short(sc.verify_unified_model(
        "S1", FULL, override_eqs={"BEH_inflation": (sp.Eq(pi, 1.5 * pi_l + (pi_eq.rhs - pi_eq.rhs.coeff(pi_l) * pi_l)), pi_dim)}))
    out["compiler"]["S1_reference_clean"] = short(sc.verify_unified_model("clean", FULL))

    # S2: is the policy rate connected to anything? Directed graph of the verified equations.
    DG = nx.DiGraph()
    lag = {"pi_l": "pi", "slack_l": "slack", "u_l": "u", "b_l": "b", "s_prim_l": "s_prim", "i_l": "i_rate",
           "pi_e_l": "pi_e", "i_eff_l": "i_rate"}
    for name, (eq, _) in eqs.items():
        for s in eq.rhs.free_symbols:
            src = lag.get(s.name, s.name)
            if src in endog and src != eq.lhs.name:
                DG.add_edge(src, eq.lhs.name)
    out["compiler"]["S2_policy_rate_reachability"] = {
        "endogenous": list(endog),
        "i_rate_out_edges": sorted(DG.successors("i_rate")) if "i_rate" in DG else [],
        "i_rate_reaches_pi": bool("i_rate" in DG and nx.has_path(DG, "i_rate", "pi")),
        "i_rate_reaches_slack": bool("i_rate" in DG and nx.has_path(DG, "i_rate", "slack")),
        "slack_equation": str(eqs["BEH_slack"][0]),
        "note": "i_eff_l (debt-law interest rate) mapped to i_rate generously; still no path to pi/slack is a finding if false.",
    }

    # S3: dimension errors hidden inside nonlinear functions
    out["compiler"]["S3a_max_of_mismatched_units"] = safe(lambda: short(sc.verify_unified_model(
        "S3a", FULL, override_eqs={"BEH_inflation": (sp.Eq(pi, pi_eq.rhs + sp.Max(0, b_l)), pi_dim)})))
    out["compiler"]["S3b_exp_of_dimensioned_argument"] = safe(lambda: short(sc.verify_unified_model(
        "S3b", FULL, override_eqs={"BEH_inflation": (sp.Eq(pi, pi_eq.rhs * sp.exp(b_l)), pi_dim)})))
    out["compiler"]["S3c_log_of_dimensioned_argument"] = safe(lambda: short(sc.verify_unified_model(
        "S3c", FULL, override_eqs={"BEH_inflation": (sp.Eq(pi, pi_eq.rhs + sp.log(1 + b_l)), pi_dim)})))
    out["compiler"]["S3d_square_root_of_rate"] = safe(lambda: short(sc.verify_unified_model(
        "S3d", FULL, override_eqs={"BEH_inflation": (sp.Eq(pi, pi_eq.rhs + sp.sqrt(sp.Abs(pi_l))), pi_dim)})))

    # S4: denominator that vanishes only at a parameter combination inside the box
    rho_pi, psi = sp.symbols("rho_pi psi", real=True)
    out["compiler"]["S4_denominator_zero_at_interior_combination"] = safe(lambda: short(sc.verify_unified_model(
        "S4", FULL, override_eqs={"BEH_inflation": (sp.Eq(pi, pi_eq.rhs + 0 * pi_l + sp.Symbol("c_pi", real=True) /
                                                             (rho_pi + psi - sp.Rational(3, 4))), pi_dim)})))
    out["compiler"]["S4_domain_box_rho_pi_psi"] = {k: box.get(k) for k in ("rho_pi", "psi", "c_pi")}

    # Solver cases
    x, y, z = sp.symbols("x y z", real=True)
    S = sc.solve_exact_system_z3
    cases = {
        "V1_continuum_x_eq_y": ([sp.Eq(x, y)], "infinite / underdetermined"),
        "V2_irrational_cube_root": ([sp.Eq(x ** 3, 2)], "unique, x = 2^(1/3)"),
        "V3_abs_two_roots": ([sp.Eq(sp.Abs(x), 1)], "two solutions"),
        "V4_circle_and_line": ([sp.Eq(x ** 2 + y ** 2, 1), sp.Eq(x, y)], "two solutions"),
        "V5_identity_with_pole": ([sp.Eq(1 / (x - 1), 1 / (x - 1)), sp.Eq(x, 1)], "unsat (pole)"),
        "V6_min_unique": ([sp.Eq(sp.Min(x, 1), x), sp.Eq(x, sp.Rational(1, 2))], "unique x=1/2"),
        "V7_no_real_root": ([sp.Eq(x ** 2 + 1, 0)], "unsat over reals"),
        "V8_quartic_four_roots": ([sp.Eq((x ** 2 - 1) * (x ** 2 - 4), 0)], "four solutions"),
        "V9_continuum_on_circle": ([sp.Eq(x ** 2 + y ** 2, 1)], "infinite"),
        "V10_transcendental": ([sp.Eq(sp.exp(x), 2)], "unique x=ln 2 (or explicit unsupported)"),
        "V11_three_vars_two_eqs": ([sp.Eq(x + y + z, 1), sp.Eq(x - y, 0)], "infinite"),
        "V12_floor": ([sp.Eq(sp.floor(x), 1), sp.Eq(x, sp.Rational(3, 2))], "unique or explicit unsupported"),
    }
    for k, (rels, expected) in cases.items():
        r = safe(lambda rels=rels: S(rels))
        out["solver"][k] = {"expected": expected,
                            "result": {kk: r.get(kk) for kk in ("status", "n_solutions_found", "witnesses", "note", "crash")
                                       if kk in r}}
    OUT.write_text(json.dumps(out, indent=1, default=str))
    for sec in out:
        for k, v in out[sec].items():
            print(sec, k, json.dumps(v, default=str)[:400])


if __name__ == "__main__":
    main()
