"""Automated test suite for the Economic Composition Proof-of-Concept."""
from pathlib import Path
import sys

POC_DIR = Path(__file__).resolve().parent
if str(POC_DIR) not in sys.path:
    sys.path.insert(0, str(POC_DIR))

from economic_composition_poc import (
    EconPort,
    build_baseline_and_mutations,
    check_port_compatibility,
    emit_econ_lean436_certificate,
    run_economic_fault_benchmark,
    run_m7_boed_discrimination_bridge,
    z3_joint_domain_screen,
)


def test_prefix_and_category_error_rejection():
    billions_q = EconPort("g", "gov_spending", "B_USD/quarter", "flow", "nominal", "quarterly", "consolidated_gov_cb")
    millions_q = EconPort("g", "gov_spending", "M_USD/quarter", "flow", "nominal", "quarterly", "consolidated_gov_cb")
    ok, errs = check_port_compatibility(billions_q, millions_q)
    assert not ok
    assert any("scale_prefix_mismatch" in e for e in errs)

    broad_money = EconPort("m", "money_broad", "B_USD", "stock", "nominal", "quarterly", "aggregate")
    base_money = EconPort("r", "money_base", "B_USD", "stock", "nominal", "quarterly", "aggregate")
    ok2, errs2 = check_port_compatibility(broad_money, base_money)
    assert not ok2
    assert any("concept_mismatch" in e for e in errs2)


def test_z3_joint_linear_feasibility():
    sat = z3_joint_domain_screen(["x >= 0", "x <= 10"], ["y >= 5", "y <= 20"], [("x", "y")])
    assert sat["feasible"] is True
    unsat = z3_joint_domain_screen(["x >= 0", "x <= 4"], ["y >= 5", "y <= 20"], [("x", "y")])
    assert unsat["feasible"] is False


def test_all_three_mutation_operators_verify_cleanly():
    models = build_baseline_and_mutations()
    assert models["parent"].verify_composition()["passed"]
    assert models["addition"][0].verify_composition()["passed"]
    assert models["substitution"][0].verify_composition()["passed"]
    assert models["crossover"][0].verify_composition()["passed"]
    assert models["addition"][1]["operator"] == "addition"
    assert models["substitution"][1]["operator"] == "substitution"
    assert models["crossover"][1]["operator"] == "crossover"
    assert "ctx_gap" in models["crossover"][1]["product_lift_context"]


def test_economic_fault_detection_catches_all_six_faults():
    models = build_baseline_and_mutations()
    bench = run_economic_fault_benchmark(models["parent"])
    assert bench["valid_baseline_passed"] is True
    assert bench["faults_tested"] == 6
    assert bench["faults_caught"] == 6
    assert bench["detection_rate"] == 1.0


def test_lean_436_certificate_emitter_mathlib_free_and_proof_reuse():
    models = build_baseline_and_mutations()
    code = emit_econ_lean436_certificate(models["parent"])
    assert "import Mathlib" not in code
    assert "sorry" not in code
    assert "admit" not in code
    assert "theorem chain_preserves_domain" in code
    assert "theorem sfc_row_net_fiscal_transfer" in code
    assert "theorem econ_assoc" in code


def test_live_m7_boed_bridge_picks_distinguishing_panel_and_preserves_t7_warrant():
    res = run_m7_boed_discrimination_bridge()
    assert res["verdict_status"] == "HYPOTHETICAL_DESIGN_CALCULATION_ONLY"
    assert res["verdict_effective_tier"] == "T7_PREDICTION_OR_UNTESTED"
    assert res["top_recommended_experiment"] == "EXP_WAGE_MARKUP_PANEL"
    eigs = {r["experiment_id"]: r["assumption_robust_eig_bits"] for r in res["ranked_experiments"]}
    assert eigs["EXP_WAGE_MARKUP_PANEL"] > eigs["EXP_MORE_AGGREGATE_MACRO"]


def test_hypothetical_composition_cannot_be_promoted_to_empirical_verdict():
    """Regression guard: hypothetical composition/BOED outputs cannot be promoted to empirical claims."""
    import pytest
    from m7.epistemology import (
        ClaimType,
        DiscriminationResult,
        KnowledgeTier,
        ScientificClaim,
        Scope,
        VerdictStatus,
        Warrant,
        WarrantViolationError,
        issue_scientific_verdict,
    )

    hyp_scope = Scope(
        population_or_economy="Hypothetical M9 PoC comparison",
        time_period="Pre-empirical",
        institutional_regime="sovereign_fiat_us",
        data_provenance="hypothetical_parameterization",
        is_hypothetical_only=True,
    )
    disc = DiscriminationResult(
        hypothesis_ids=("H_PARENT_DEMAND_SLACK", "H_CHILD_WAGE_PRICE_CONFLICT"),
        posteriors=(("H_PARENT_DEMAND_SLACK", 0.5), ("H_CHILD_WAGE_PRICE_CONFLICT", 0.5)),
        top_hypothesis_id="H_PARENT_DEMAND_SLACK",
        top_posterior=0.5,
        nominal_eig_bits=1.0,
        assumption_robust_eig_bits=1.0,
        is_hypothetical_parameterization=True,
        library_conditional_only=True,
        claims_novel_discovery=False,
    )
    claim = ScientificClaim(
        claim_id="CLAIM_BAD_PROMOTION",
        claim_type=ClaimType.MODEL_DISCRIMINATION,
        statement="Attempted promotion of hypothetical composition to empirical finding",
        claimed_tier=KnowledgeTier.T5_EMPIRICAL_REGULARITY,
        scope=hyp_scope,
    )
    warrant = Warrant(claim=claim, discrimination=disc)
    with pytest.raises(WarrantViolationError):
        issue_scientific_verdict(VerdictStatus.MODEL_COMPARISON_CONDITIONAL_ON_LIBRARY, warrant)
    with pytest.raises(WarrantViolationError):
        issue_scientific_verdict(VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY, warrant)
