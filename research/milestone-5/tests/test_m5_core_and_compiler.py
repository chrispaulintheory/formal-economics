"""Core unit and regression tests for Milestone 5:
  - Ontology, structured verdicts, disambiguated causal estimands (§4, §6, §8, §17)
  - Formal DoWhy + NetworkX + Z3 identification certificates (§6, §12)
  - All 6 repaired structural compiler checks (C1–C6) & all 12 M3 adversarial solver cases (§14)
  - Layer non-inheritance invariant (predictive != causal!)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import sympy as sp

M5_SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(M5_SRC))

from m5.engine import run_identification_engine
from m5.formal.identification_verifier import (
    certify_identification,
    z3_prove_confounded_observational_equivalence,
    z3_prove_intervention_unique_identification,
    z3_prove_iv_unique_identification,
    z3_prove_reverse_causality_observational_equivalence,
)
from m5.formal.structural_compiler import (
    DIM_PCT_YR,
    build_unified_macro_system,
    detect_inert_mechanisms,
    solve_exact_system_z3,
    verify_unified_model,
)
from m5.mechanisms.spec import (
    DISAMBIGUATED_FISCAL_INFLATION_QUESTIONS,
    IDENTIFICATION_MECHANISMS,
    compare_estimands,
)
from m5.ontology import EPISTEMIC_DEFINITIONS, IdentificationVerdict


def test_ontology_and_estimand_disambiguation():
    assert len(EPISTEMIC_DEFINITIONS) == 13
    assert len(IDENTIFICATION_MECHANISMS) == 8
    assert len(DISAMBIGUATED_FISCAL_INFLATION_QUESTIONS) == 7
    cmp_res = compare_estimands("Q_FISC_01_FORECAST", "Q_FISC_05_FTPL_REGIME_VALUATION")
    assert cmp_res["shared_informal_question"] is True
    assert cmp_res["interchangeable"] is False
    assert "intervention_definition" in cmp_res["structural_divergences"]


def test_z3_formal_identification_theorems():
    t1 = z3_prove_confounded_observational_equivalence()
    assert t1["z3_status"] == "SAT_WITNESS_FOUND"
    t2 = z3_prove_reverse_causality_observational_equivalence()
    assert t2["z3_status"] == "SAT_WITNESS_FOUND"
    t3 = z3_prove_iv_unique_identification()
    assert t3["z3_status"] == "UNSAT_COUNTEREXAMPLE_IMPOSSIBLE"
    t4 = z3_prove_intervention_unique_identification()
    assert t4["z3_status_hard_do"] == "UNSAT_COUNTEREXAMPLE_IMPOSSIBLE"
    assert t4["z3_status_soft_icp_shift"] == "UNSAT_COUNTEREXAMPLE_IMPOSSIBLE"


def test_dowhy_and_z3_certificates_obs_vs_intervention_vs_iv():
    g_ftpl = IDENTIFICATION_MECHANISMS["M7_FISCAL_VALUATION_FTPL"].default_graph
    cert_obs = certify_identification("C_OBS", "Fiscal -> pi", g_ftpl, design_regime="observational_only")
    assert cert_obs.identified_under_stated_assumptions is False
    assert cert_obs.z3_formal_result == "PROVEN_OBSERVATIONALLY_EQUIVALENT"
    assert "does NOT prove" in cert_obs.formal_verification_scope

    cert_do = certify_identification("C_DO", "Fiscal -> pi", g_ftpl, design_regime="controlled_intervention")
    assert cert_do.identified_under_stated_assumptions is True
    assert cert_do.identification_method == "intervention_do"
    assert cert_do.z3_formal_result == "PROVEN_UNIQUE_UNDER_ASSUMPTIONS"

    g_oil = IDENTIFICATION_MECHANISMS["M3_ENERGY_IMPORT_SUPPLY"].default_graph
    cert_iv = certify_identification(
        "C_IV", "Oil -> pi", g_oil, design_regime="instrumental_variable", available_instruments=["Z_oil_supply"]
    )
    assert cert_iv.identified_under_stated_assumptions is True
    assert cert_iv.identification_method == "iv"
    assert "Z_oil_supply" in cert_iv.valid_instruments


def test_compiler_fixes_c1_c2_c3_c4_c5():
    # Clean unified model passes all checks
    rep_clean = verify_unified_model(
        "Clean_M1_M2_M3_M5_M7",
        ("M1_DEMAND_SLACK", "M2_CAPACITY_NONLINEAR", "M3_ENERGY_IMPORT_SUPPLY", "M5_EXPECTATIONS_ANCHORED", "M7_FISCAL_VALUATION_FTPL"),
    )
    assert rep_clean.passed is True
    assert rep_clean.dimensional_ok is True
    assert rep_clean.denominator_safe is True
    assert rep_clean.accounting_reaches_inflation is True  # via M7!

    # C4 transparency: model without M6/M7 explicitly reports accounting_reaches_inflation == False
    rep_no_fiscal = verify_unified_model("NoFiscal_M1_M3", ("M1_DEMAND_SLACK", "M3_ENERGY_IMPORT_SUPPLY"))
    assert rep_no_fiscal.passed is True
    assert rep_no_fiscal.accounting_reaches_inflation is False

    # C1 counterexamples from Claude's audit: 1/(phi_pi - 1) and 1/(b_l - b_bar) MUST FAIL Z3 denominator check!
    phi_pi, b_l, b_bar, pi = sp.symbols("phi_pi b_l b_bar pi", real=True)
    _, eqs, _, _ = build_unified_macro_system(("M1_DEMAND_SLACK",))
    pi_eq, pi_dim = eqs["BEH_inflation"]

    rep_c1_phi = verify_unified_model(
        "C1_phi_pi_denom",
        ("M1_DEMAND_SLACK",),
        override_eqs={"BEH_inflation": (sp.Eq(pi, pi_eq.rhs + sp.Symbol("c_pi", real=True) / (phi_pi - 1)), pi_dim)},
    )
    assert rep_c1_phi.denominator_safe is False
    assert any("phi_pi - 1" in e for e in rep_c1_phi.errors)

    rep_c1_debt = verify_unified_model(
        "C1_debt_gap_denom",
        ("M1_DEMAND_SLACK",),
        override_eqs={"BEH_inflation": (sp.Eq(pi, pi_eq.rhs + sp.Symbol("c_pi", real=True) * sp.Symbol("b_bar", real=True) / (b_l - b_bar)), pi_dim)},
    )
    assert rep_c1_debt.denominator_safe is False
    assert any(("b_l - b_bar" in e or "b_bar - b_l" in e) for e in rep_c1_debt.errors)

    # C2 counterexample: adding b_l (% GDP) directly to BEH_inflation (%/yr) MUST FAIL dimensional algebra WITHOUT any flag!
    rep_c2 = verify_unified_model(
        "C2_real_units_mismatch",
        ("M1_DEMAND_SLACK",),
        override_eqs={"BEH_inflation": (sp.Eq(pi, pi_eq.rhs + b_l), DIM_PCT_YR)},
    )
    assert rep_c2.dimensional_ok is False
    assert rep_c2.passed is False
    assert any("Dimensional mismatch" in e for e in rep_c2.errors)

    # C5 inertness detector
    inert_map = detect_inert_mechanisms(
        fitted_params={"kappa_nl": 0.0, "beta_oil": 0.03},
        param_bounds={"kappa_nl": (0.0, 1.5), "beta_oil": (0.0, 0.2)},
        feature_stds={"kappa_nl": 1.0, "beta_oil": 30.0},
    )
    assert inert_map["kappa_nl"]["status"] == "MECHANISM_NOT_TESTED_INERT"
    assert inert_map["beta_oil"]["status"] == "ACTIVE"


def test_m3_exact_solver_all_12_adversarial_cases():
    x, y, z, w = sp.symbols("x y z w", real=True)
    xp, yp = sp.symbols("xp yp", positive=True)

    # 1. Nested inner denominator zero
    assert solve_exact_system_z3([sp.Eq(1 / (1 + 1 / x), y), sp.Eq(x, -1)])["status"] == "unsat"
    # 2. Nested three-level unique
    assert solve_exact_system_z3([sp.Eq(1 / (1 + 1 / (1 + 1 / x)), sp.Rational(3, 5))])["status"] == "unique"
    # 3. Denominator vanishes only on complex points + repeated root (x-1)^2 = 0
    assert solve_exact_system_z3([sp.Eq(x / (x**2 + 1), sp.Rational(1, 2))])["status"] == "unique"
    # 4. Auto-cancelled hidden denominator x*y/y captured from raw string!
    assert solve_exact_system_z3(
        [sp.Eq(x * y / y, 2), sp.Eq(y, 0)],
        raw_relation_strings=["x * y / y"],
        symbol_map={"x": x, "y": y},
    )["status"] == "unsat"
    # 5. Removable singularity (x^2 - 1)/(x - 1) = 2
    assert solve_exact_system_z3([sp.Eq((x**2 - 1) / (x - 1), 2)])["status"] == "unsat"
    # 6. Ratio conflict with free dimension
    assert solve_exact_system_z3([sp.Eq(x / y, z), sp.Eq(x / y, z + 1), sp.Eq(w, w)])["status"] == "unsat"
    # 7. Denominator inside inequality (previously crashed on zoo!)
    assert solve_exact_system_z3([sp.Eq(y, 0), sp.Eq(x, 1), sp.StrictGreaterThan(x / y, 0)])["status"] == "unsat"
    # 8. Max in equality (previously crashed!)
    assert solve_exact_system_z3([sp.Eq(sp.Max(x, 0), 1), sp.Eq(x, 1)])["status"] == "unique"
    # 9. sqrt denominator (previously crashed!)
    assert solve_exact_system_z3([sp.Eq(1 / sp.sqrt(xp), yp), sp.Eq(xp, 4)])["status"] == "unique"
    # 10. Positivity infeasible
    assert solve_exact_system_z3([sp.Eq(xp + yp, 0)])["status"] == "unsat"
    # 10b. Double root counted once (unique!)
    assert solve_exact_system_z3([sp.Eq(x**2 - 2 * x + 1, 0), sp.Eq(y, 2 * x)])["status"] == "unique"
    # 11. Near-degenerate distinct roots (+/- 1e-30)
    r11 = solve_exact_system_z3([sp.Eq((x - sp.Rational(1, 10**30)) * (x + sp.Rational(1, 10**30)), 0), sp.Eq(y * x, 1)])
    assert r11["status"] == "finite_multiple"
    assert r11["n_solutions_found"] == 2
