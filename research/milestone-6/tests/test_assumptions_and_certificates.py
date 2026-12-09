"""Unit and negative regression tests for Milestone 6 §§3–5 and M5-R05/R09:
  - Formal epistemology of economic assumptions (multi-role, necessary-vs-sufficient guard)
  - Assumption dependency graph (all 7 queries, AND/OR minimal sets, Z3 consistency)
  - Substantive identification certificates (all 12+ negative regression cases from §5)
  - Repaired structural compiler & Z3 exact solver (S1, S2, V3, V5)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import sympy as sp

M6_SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(M6_SRC))

from m6.assumptions import (
    Assumption,
    AssumptionCategory,
    AssumptionDependencyGraph,
    AssumptionTestRecord,
    EpistemicNode,
    EpistemicNodeType,
    EpistemicStatus,
    summarize_assumption_ledger,
)
from m6.formal import (
    CausalGraphSpec,
    CertificateStatus,
    DIM_PCT_YR,
    build_identification_certificate,
    build_unified_macro_system,
    solve_exact_system_z3,
    verify_unified_model,
)


def test_assumption_epistemology_necessary_vs_sufficient_guard():
    a_excl = Assumption(
        assumption_id="A_EXCL",
        statement="OPEC futures surprise Z affects US CPI only through oil prices.",
        categories=[AssumptionCategory.CAUSAL, AssumptionCategory.IDENTIFICATION, AssumptionCategory.INSTITUTIONAL],
        status=EpistemicStatus.TESTABLE_NOT_TESTED,
        is_testable_with_current_data=True,
        is_sufficiently_verifiable_from_data=False,
    )
    # Passing a necessary-only placebo MUST NOT upgrade status to EMPIRICALLY_SUPPORTED!
    a_excl.record_test(AssumptionTestRecord(
        test_name="lead_placebo",
        test_kind="necessary_implication",
        passed=True,
        p_value=0.42,
    ))
    assert a_excl.status == EpistemicStatus.UNTESTABLE_WITH_AVAILABLE_EVIDENCE
    assert not a_excl.is_verified

    # Failing a necessary implication DOES contradict the assumption!
    a_excl.record_test(AssumptionTestRecord(
        test_name="overid_hansen_j",
        test_kind="necessary_implication",
        passed=False,
        p_value=0.002,
    ))
    assert a_excl.status == EpistemicStatus.EMPIRICALLY_CONTRADICTED
    assert a_excl.is_contradicted

    # Sufficiently verifiable assumption (e.g., first-stage relevance) CAN become EMPIRICALLY_SUPPORTED
    a_rel = Assumption(
        assumption_id="A_REL",
        statement="First-stage F >= 10 for Z -> oil_price.",
        categories=[AssumptionCategory.STATISTICAL, AssumptionCategory.IDENTIFICATION],
        status=EpistemicStatus.TESTABLE_NOT_TESTED,
        is_testable_with_current_data=True,
        is_sufficiently_verifiable_from_data=True,
    )
    a_rel.record_test(AssumptionTestRecord(
        test_name="first_stage_f",
        test_kind="sufficient_evidence",
        passed=True,
        statistic=28.5,
        p_value=1e-6,
    ))
    assert a_rel.status == EpistemicStatus.EMPIRICALLY_SUPPORTED
    assert a_rel.is_verified

    summary = summarize_assumption_ledger([a_excl, a_rel])
    assert summary["n_verified"] == 1
    assert summary["n_contradicted"] == 1
    assert "truth_score" not in summary


def test_assumption_dependency_graph_all_seven_queries():
    g = AssumptionDependencyGraph()
    g.add_node(EpistemicNode("DEF_CPI", EpistemicNodeType.DEFINITION, "Headline CPI definition"))
    g.add_node(EpistemicNode("OBS_DATA", EpistemicNodeType.OBSERVATION, "Quarterly US macro panel"))

    a_rel = Assumption("A_FS_REL", "Instrument Z is relevant (F >= 10)", [AssumptionCategory.STATISTICAL, AssumptionCategory.IDENTIFICATION], EpistemicStatus.EMPIRICALLY_SUPPORTED, is_testable_with_current_data=True, is_sufficiently_verifiable_from_data=True)
    a_excl = Assumption("A_IV_EXCL", "Instrument Z satisfies exclusion restriction", [AssumptionCategory.CAUSAL, AssumptionCategory.IDENTIFICATION], EpistemicStatus.UNTESTABLE_WITH_AVAILABLE_EVIDENCE)
    a_bd = Assumption("A_BACKDOOR", "No unobserved global demand confounder", [AssumptionCategory.CAUSAL, AssumptionCategory.IDENTIFICATION], EpistemicStatus.EMPIRICALLY_CONTRADICTED, is_testable_with_current_data=True)
    a_alt = Assumption("A_GLOBAL_DEMAND", "Global demand drives both oil and CPI", [AssumptionCategory.CAUSAL], EpistemicStatus.ASSUMED_NOT_VERIFIED)
    for a in (a_rel, a_excl, a_bd, a_alt):
        g.add_assumption(a)

    g.add_node(EpistemicNode("ID_IV", EpistemicNodeType.IDENTIFICATION_STRATEGY, "LP-IV identification"))
    g.add_node(EpistemicNode("ID_OLS", EpistemicNodeType.IDENTIFICATION_STRATEGY, "Backdoor OLS identification"))
    g.add_node(EpistemicNode("CONC_SUPPLY", EpistemicNodeType.SCIENTIFIC_CONCLUSION, "Oil supply shock raises headline CPI"))
    g.add_node(EpistemicNode("CONC_DEMAND", EpistemicNodeType.SCIENTIFIC_CONCLUSION, "Observed oil-CPI correlation reflects global demand"))

    # Two alternative derivation paths to CONC_SUPPLY: (IV path) OR (Backdoor OLS path)
    g.add_derivation("R_IV", "ID_IV", ["OBS_DATA", "A_FS_REL", "A_IV_EXCL"], "IV identification")
    g.add_derivation("R_OLS", "ID_OLS", ["OBS_DATA", "A_BACKDOOR"], "Backdoor OLS identification")
    g.add_derivation("R_C_IV", "CONC_SUPPLY", ["DEF_CPI", "ID_IV"], "Supply conclusion via IV")
    g.add_derivation("R_C_OLS", "CONC_SUPPLY", ["DEF_CPI", "ID_OLS"], "Supply conclusion via OLS")
    g.add_derivation("R_C_DEM", "CONC_DEMAND", ["OBS_DATA", "A_GLOBAL_DEMAND"], "Demand conclusion")
    g.add_mutual_exclusivity("A_BACKDOOR", "A_GLOBAL_DEMAND", "Cannot simultaneously have zero global demand confounding and global-demand-driven confounding.")

    audit = g.audit_conclusion("CONC_SUPPLY")
    assert audit["minimal_sufficient_assumption_sets"] == [["A_BACKDOOR"], ["A_FS_REL", "A_IV_EXCL"]]
    assert audit["verified_assumptions"] == ["A_FS_REL"]
    assert "A_BACKDOOR" in audit["contradicted_assumptions"]
    assert "A_IV_EXCL" in audit["unsupported_assumptions"]
    assert audit["intact_consistent_paths"] == [["A_FS_REL", "A_IV_EXCL"]]
    assert audit["has_intact_derivation"] is True
    assert audit["is_unconditionally_verified"] is False

    # Removing A_BACKDOOR alone: CONC_SUPPLY STILL SURVIVES via IV path!
    assert audit["single_assumption_ablation"]["A_BACKDOOR"]["conclusion_survives_if_removed"] is True
    # Removing BOTH A_BACKDOOR and A_IV_EXCL: CONC_SUPPLY collapses!
    both_removed = g.conclusions_surviving_removal(["A_BACKDOOR", "A_IV_EXCL"])
    assert "CONC_SUPPLY" in both_removed["collapsed_conclusions"]
    assert "CONC_DEMAND" in both_removed["surviving_conclusions"]
    # Z3 mutual exclusivity check
    cons = g.check_logical_consistency(["A_BACKDOOR", "A_GLOBAL_DEMAND"])
    assert cons["logically_consistent"] is False and cons["z3_status"] == "UNSAT"


def test_negative_certificates_all_12_plus_cases():
    # Helper dataframe
    rng = np.random.default_rng(42)
    n = 120
    z_strong = rng.normal(size=n)
    z_weak = rng.normal(size=n)
    u = rng.normal(size=n)
    x = 0.8 * z_strong + 0.7 * u + rng.normal(scale=0.5, size=n)
    y = 0.5 * x + 0.8 * u + rng.normal(scale=0.5, size=n)
    df = pd.DataFrame({"Z": z_strong, "Z_weak": z_weak, "X": x, "Y": y, "W": rng.normal(size=n)})

    # 1. Missing instrument (absent from graph)
    g1 = CausalGraphSpec("G1", "X", "Y", ["X", "Y"], ["U"], [("U", "X"), ("U", "Y"), ("X", "Y")])
    c1 = build_identification_certificate("C1", "X->Y", g1, "instrumental_variable", proposed_instruments=["NOT_A_VAR"])
    assert c1.identified_conditionally is False
    assert c1.status == CertificateStatus.INVALID_OR_INCONSISTENT_SPECIFICATION
    assert "NOT_A_VAR" in c1.rejected_instruments

    # 1b. Instrument in graph but missing from supplied dataset
    g1b = CausalGraphSpec("G1b", "X", "Y", ["Z_missing_col", "X", "Y"], ["U"], [("Z_missing_col", "X"), ("U", "X"), ("U", "Y"), ("X", "Y")])
    c1b = build_identification_certificate("C1b", "X->Y", g1b, "instrumental_variable", proposed_instruments=["Z_missing_col"], dataset=df)
    assert c1b.identified_conditionally is False
    assert c1b.rejected_instruments["Z_missing_col"] == "instrument_not_in_dataset"

    # 2. Missing / unobserved treatment
    g2 = CausalGraphSpec("G2", "X", "Y", ["Y"], ["X", "U"], [("U", "X"), ("U", "Y"), ("X", "Y")])
    c2 = build_identification_certificate("C2", "X->Y", g2, "controlled_intervention")
    assert c2.identified_conditionally is False
    assert c2.status == CertificateStatus.INVALID_OR_INCONSISTENT_SPECIFICATION

    # 3. Invalid adjustment set (post-treatment mediator M)
    g3 = CausalGraphSpec("G3", "X", "Y", ["X", "M", "Y"], [], [("X", "M"), ("M", "Y")])
    c3 = build_identification_certificate("C3", "X->Y", g3, "observational_only", proposed_adjustment_set=["M"])
    assert c3.identified_conditionally is False
    assert c3.adjustment_set_valid is False

    # 4. Collider in adjustment set opening Z -> C <- U -> Y
    g4 = CausalGraphSpec("G4", "X", "Y", ["Z", "X", "Y", "C"], ["U"], [("Z", "X"), ("X", "Y"), ("U", "X"), ("U", "Y"), ("Z", "C"), ("U", "C")])
    c4 = build_identification_certificate("C4", "X->Y", g4, "instrumental_variable", proposed_instruments=["Z"], proposed_adjustment_set=["C"])
    assert c4.identified_conditionally is False
    assert "Z" in c4.rejected_instruments

    # 5. Bypassing exclusion violation (Z -> M -> Y)
    g5 = CausalGraphSpec("G5", "X", "Y", ["Z", "X", "M", "Y"], ["U"], [("Z", "X"), ("Z", "M"), ("M", "Y"), ("U", "X"), ("U", "Y"), ("X", "Y")])
    c5 = build_identification_certificate("C5", "X->Y", g5, "instrumental_variable", proposed_instruments=["Z"])
    assert c5.identified_conditionally is False
    assert len(c5.violating_paths) > 0

    # 6. Direct instrument-to-outcome path (Z -> Y) & latent U -> Z
    g6 = CausalGraphSpec("G6", "X", "Y", ["Z", "X", "Y"], ["U"], [("Z", "X"), ("Z", "Y"), ("U", "Z"), ("U", "X"), ("U", "Y"), ("X", "Y")])
    c6 = build_identification_certificate("C6", "X->Y", g6, "instrumental_variable", proposed_instruments=["Z"])
    assert c6.identified_conditionally is False
    assert c6.status == CertificateStatus.NOT_IDENTIFIED_UNDER_STATED_GRAPH

    # 7. Length-10 unobserved backdoor path (catches M5's cutoff=6 defect!)
    unobs_chain = [f"U{i}" for i in range(9)]
    edges_10 = [("U0", "X"), ("U8", "Y"), ("X", "Y")] + [(f"U{i}", f"U{i+1}") for i in range(8)]
    g7 = CausalGraphSpec("G7_len10", "X", "Y", ["X", "Y"], unobs_chain, edges_10)
    c7 = build_identification_certificate("C7", "X->Y", g7, "observational_only")
    assert c7.identified_conditionally is False
    assert len(c7.violating_paths) >= 1 and len(c7.violating_paths[0]) == 11

    # 8. Weak instrument with dataset (F < 10)
    g8 = CausalGraphSpec("G8", "X", "Y", ["Z_weak", "X", "Y"], ["U"], [("Z_weak", "X"), ("U", "X"), ("U", "Y"), ("X", "Y")])
    c8 = build_identification_certificate("C8", "X->Y", g8, "instrumental_variable", proposed_instruments=["Z_weak"], dataset=df)
    assert c8.identified_conditionally is False
    assert c8.status == CertificateStatus.EMPIRICALLY_UNSUPPORTED_DESIGN

    # 9. Simultaneous feedback in observational regime
    g9 = CausalGraphSpec("G9", "X", "Y", ["X", "Y"], [], [("X", "Y")], feedback_pairs=[("X", "Y")])
    c9 = build_identification_certificate("C9", "X->Y", g9, "observational_only")
    assert c9.identified_conditionally is False

    # 10. Unsupported intervention metadata (spillover edge I -> Y)
    g10 = CausalGraphSpec("G10", "X", "Y", ["I_pol", "X", "Y"], ["U"], [("I_pol", "X"), ("I_pol", "Y"), ("U", "X"), ("U", "Y"), ("X", "Y")])
    c10 = build_identification_certificate("C10", "X->Y", g10, "controlled_intervention", intervention_node="I_pol")
    assert c10.identified_conditionally is False

    # 11. Inconsistent cyclic graph
    g11 = CausalGraphSpec("G11", "X", "Y", ["X", "Y"], [], [("X", "Y"), ("Y", "X")])
    c11 = build_identification_certificate("C11", "X->Y", g11, "observational_only")
    assert c11.identified_conditionally is False
    assert c11.status == CertificateStatus.INVALID_OR_INCONSISTENT_SPECIFICATION

    # 12. Contradictory institutional assumptions (Z3 UNSAT)
    g12 = CausalGraphSpec(
        "G12", "X", "Y", ["Z", "X", "Y"], ["U"], [("Z", "X"), ("U", "X"), ("U", "Y"), ("X", "Y")],
        institutional_assumptions=["sovereign_fiat_currency_issuer", "currency_union_member_without_monetary_sovereignty"],
    )
    c12 = build_identification_certificate("C12", "X->Y", g12, "instrumental_variable", proposed_instruments=["Z"], dataset=df)
    assert c12.identified_conditionally is False
    assert c12.status == CertificateStatus.INVALID_OR_INCONSISTENT_SPECIFICATION

    # 13. ICP environment with direct effect E -> Y
    g13 = CausalGraphSpec("G13", "X", "Y", ["E", "X", "Y"], ["U"], [("E", "X"), ("E", "Y"), ("U", "X"), ("U", "Y"), ("X", "Y")], environment_nodes=["E"])
    c13 = build_identification_certificate("C13", "X->Y", g13, "multi_environment_invariance", environment_node="E")
    assert c13.identified_conditionally is False

    # 14. Valid IV with strong empirical first stage: conditionally identified, exclusion remains UNTESTABLE/ASSUMED, NO "PROVEN"!
    g14 = CausalGraphSpec("G14", "X", "Y", ["Z", "X", "Y"], ["U"], [("Z", "X"), ("U", "X"), ("U", "Y"), ("X", "Y")])
    c14 = build_identification_certificate("C14", "X->Y", g14, "instrumental_variable", proposed_instruments=["Z"], dataset=df)
    assert c14.identified_conditionally is True
    assert c14.status == CertificateStatus.IDENTIFIED_CONDITIONALLY_WITH_EMPIRICAL_FIRST_STAGE
    cmap = c14.clause_map()
    assert cmap["first_stage_empirically_supported"].epistemic_status == EpistemicStatus.EMPIRICALLY_SUPPORTED
    assert cmap["exclusion_restriction_empirical_status"].epistemic_status == EpistemicStatus.UNTESTABLE_WITH_AVAILABLE_EVIDENCE
    assert "PROVEN" not in str(c14.to_dict())


def test_repaired_structural_compiler_fixes_s1_s2_v5():
    # S1: Explosive inflation equation pi = 1.5 * pi_l MUST FAIL stability and passed=False!
    pi, pi_l = sp.symbols("pi pi_l", real=True)
    rep_exp = verify_unified_model(
        "S1_explosive_test",
        ("M1_DEMAND_SLACK", "M5_EXPECTATIONS_ANCHORED", "M8_MONETARY_CREDIT"),
        override_eqs={"BEH_inflation": (sp.Eq(pi, sp.Rational(3, 2) * pi_l), DIM_PCT_YR)},
    )
    assert rep_exp.jacobian_derived_symbolically is True
    assert rep_exp.spectral_radius_at_default >= 1.5
    assert rep_exp.dynamically_stable_at_default is False
    assert rep_exp.passed is False

    # S2: Policy rate reaches slack iff M8_MONETARY_CREDIT is included
    rep_no_m8 = verify_unified_model("S2_no_m8", ("M1_DEMAND_SLACK", "M5_EXPECTATIONS_ANCHORED"))
    rep_with_m8 = verify_unified_model("S2_with_m8", ("M1_DEMAND_SLACK", "M5_EXPECTATIONS_ANCHORED", "M8_MONETARY_CREDIT"))
    assert rep_no_m8.policy_rate_reaches_slack is False
    assert rep_with_m8.policy_rate_reaches_slack is True
    assert rep_with_m8.passed is True and rep_with_m8.dynamically_stable_at_default is True

    # V5: Pole identity 1/(x-1) = 1/(x-1) with x = 1 caught via evaluate=False AND raw_relation_strings AND folded guard!
    x = sp.Symbol("x", real=True)
    r_v5_eval_false = solve_exact_system_z3([sp.Eq(1 / (x - 1), 1 / (x - 1), evaluate=False), sp.Eq(x, 1)])
    assert r_v5_eval_false["status"] == "unsat"

    r_v5_folded_guard = solve_exact_system_z3([sp.Eq(1 / (x - 1), 1 / (x - 1)), sp.Eq(x, 1)], reject_folded_boolean_true=True)
    assert r_v5_folded_guard["status"] == "unsupported_folded_identity"

    # V3: Abs(x) = 1 now solved cleanly (2 distinct solutions: -1 and +1)
    r_v3 = solve_exact_system_z3([sp.Eq(sp.Abs(x), 1)])
    assert r_v3["status"] == "finite_multiple" and r_v3["n_solutions_found"] == 2
