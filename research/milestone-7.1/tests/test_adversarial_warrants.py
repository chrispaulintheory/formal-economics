"""Adversarial Warrant & Epistemic Invariant Tests (Milestone 7.1 — updated for Repair A provenance)."""
from __future__ import annotations

import copy
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

M7_SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(M7_SRC))

from m7.audit import run_epistemic_causal_audit, run_predictive_association_audit
from m7.epistemology import (
    Assumption,
    AssumptionCategory,
    AssumptionRole,
    AssumptionStatus,
    ClaimType,
    Derivation,
    DiagnosticFailureCause,
    DiscriminationResult,
    EstimationResult,
    Evidence,
    EvidenceKind,
    IdentificationResult,
    KnowledgeTier,
    ScientificClaim,
    ScientificVerdict,
    Scope,
    VerdictStatus,
    Warrant,
    WarrantViolationError,
    issue_scientific_verdict,
    verify_accounting_identity,
    verify_formal_derivation,
)
from m7.identification import CausalGraphSpec, build_graph_dependent_certificate


def _base_scope(**kw) -> Scope:
    defaults = dict(
        population_or_economy="US_macro",
        time_period="1990-2025",
        institutional_regime="sovereign_fiat_us",
        data_provenance="empirical_observed",
    )
    defaults.update(kw)
    return Scope(**defaults)


def _engine_iv_ident() -> IdentificationResult:
    g = CausalGraphSpec(
        name="G_VALID_IV",
        treatment="x",
        outcome="y",
        observed_nodes=["z", "x", "y"],
        unobserved_nodes=["u"],
        directed_edges=[("z", "x"), ("u", "x"), ("u", "y"), ("x", "y")],
        instruments=["z"],
    )
    return build_graph_dependent_certificate(
        certificate_id="CERT_TEST",
        causal_claim="x -> y via IV z",
        graph_spec=g,
        design_regime="instrumental_variable",
        proposed_instruments=["z"],
    ).to_identification_result()


def _engine_audit_objects(seed: int = 101, beta_true: float = 0.45, interference: bool = False):
    rng = np.random.default_rng(seed)
    n = 400
    z = rng.normal(size=n)
    u = rng.normal(size=n)
    x = 0.8 * z + 0.6 * u + rng.normal(scale=0.5, size=n)
    y = beta_true * x + 0.6 * u + rng.normal(scale=0.5, size=n)
    df = pd.DataFrame({"z": z, "x": x, "y": y})
    g = CausalGraphSpec(
        name="G_VALID_IV",
        treatment="x",
        outcome="y",
        observed_nodes=["z", "x", "y"],
        unobserved_nodes=["u"],
        directed_edges=[("z", "x"), ("u", "x"), ("u", "y"), ("x", "y")],
        instruments=["z"],
    )
    return run_epistemic_causal_audit(
        df=df,
        outcome_col="y",
        treatment_col="x",
        graph_spec=g,
        design_regime="instrumental_variable",
        instrument_cols=["z"],
        sesoi_raw=0.10,
        scope=_base_scope(),
        interference_detected=interference,
    )


def _valid_excl_assumption(contradicted: bool = False) -> Assumption:
    a = Assumption(
        assumption_id="A_IV_EXCLUSION",
        statement="Instrument z satisfies exclusion.",
        categories=[AssumptionCategory.CAUSAL, AssumptionCategory.IDENTIFICATION],
        tier=KnowledgeTier.T4_CAUSAL_IDENTIFIED,
        status=AssumptionStatus.NOT_IDENTIFIABLE_FROM_AVAILABLE_EVIDENCE,
    )
    if contradicted:
        a.record_evidence(Evidence(
            evidence_id="EV_BAD_EXCL",
            test_name="overidentification_j",
            kind=EvidenceKind.NECESSARY_IMPLICATION,
            passed=False,
            p_value=0.0001,
            possible_failure_causes=[DiagnosticFailureCause.FALSE_ASSUMPTION],
        ))
    return a


def test_direct_construction_and_mutation_blocked():
    claim = ScientificClaim("C1", ClaimType.ACCOUNTING_IDENTITY, "S - I = G - T + NX", KnowledgeTier.T1_DEFINITION_OR_IDENTITY, _base_scope())
    deriv = verify_accounting_identity(
        derivation_id="D1",
        lhs_expr="S - I",
        rhs_expr="G - T + NX",
        definitions={"S": "Y - T - C", "Y": "C + I + G + NX"},
        premises=("NIPA_def",),
        proposition="Sectoral balances sum to zero",
    )
    w = Warrant(claim=claim, derivation=deriv)
    with pytest.raises(WarrantViolationError):
        ScientificVerdict(
            status=VerdictStatus.ESTABLISHED_BY_DEFINITION_OR_IDENTITY,
            effective_tier=KnowledgeTier.T1_DEFINITION_OR_IDENTITY,
            warrant=w,
            dimension_status={},
            explanation="bypass",
            limitations=(),
            validation_provenance="bypass",
        )

    v = issue_scientific_verdict(VerdictStatus.ESTABLISHED_BY_DEFINITION_OR_IDENTITY, w)
    assert v.status == VerdictStatus.ESTABLISHED_BY_DEFINITION_OR_IDENTITY
    assert v.effective_tier == KnowledgeTier.T1_DEFINITION_OR_IDENTITY
    with pytest.raises(AttributeError):
        v.status = VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY  # type: ignore


def test_no_unconditional_causal_truth_status_exists():
    for status in VerdictStatus:
        assert "PROVEN" not in status.value
        assert "UNCONDITIONAL" not in status.value
        assert "ABSOLUTE" not in status.value


def test_adversarial_1_significant_regression_without_identification_rejected():
    claim = ScientificClaim("C_OLS", ClaimType.CAUSAL_EFFECT, "X causes Y", KnowledgeTier.T4_CAUSAL_IDENTIFIED, _base_scope())
    res = _engine_audit_objects()
    est = res["_objects"]["warrant"].estimation
    w = Warrant(claim=claim, assumptions=[_valid_excl_assumption()], identification=None, estimation=est)
    with pytest.raises(WarrantViolationError, match="IdentificationResult"):
        issue_scientific_verdict(VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY, w)


def test_adversarial_2_valid_graph_without_empirical_estimation_rejected():
    claim = ScientificClaim("C_GRAPH_ONLY", ClaimType.CAUSAL_EFFECT, "X causes Y", KnowledgeTier.T4_CAUSAL_IDENTIFIED, _base_scope())
    w = Warrant(claim=claim, assumptions=[_valid_excl_assumption()], identification=_engine_iv_ident(), estimation=None)
    with pytest.raises(WarrantViolationError, match="without valid empirical statistical estimation"):
        issue_scientific_verdict(VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY, w)


def test_adversarial_3_strong_first_stage_with_violated_exclusion_rejected():
    res = _engine_audit_objects()
    w = copy.deepcopy(res["_objects"]["warrant"])
    w.assumptions.append(_valid_excl_assumption(contradicted=True))
    with pytest.raises(WarrantViolationError, match="(contradicted|assumptions_digest)"):
        issue_scientific_verdict(VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY, w)


def test_adversarial_4_randomized_intervention_with_interference_rejected():
    with pytest.raises(WarrantViolationError, match="interference"):
        _engine_audit_objects(interference=True)


def test_adversarial_5_precise_association_with_invalid_measurement_rejected():
    claim = ScientificClaim("C_BAD_MEAS", ClaimType.PREDICTIVE_ASSOCIATION, "X predicts Y", KnowledgeTier.T5_EMPIRICAL_REGULARITY, _base_scope())
    est = EstimationResult(ok=True, estimator="ols_HC3", estimand="x->y", n=400, beta=0.45, se=0.08, p_value=1e-4, ci95=(0.29, 0.61), measurement_valid_for_estimator=False, statistically_significant=True)
    w = Warrant(claim=claim, estimation=est)
    with pytest.raises(WarrantViolationError, match="measurement"):
        issue_scientific_verdict(VerdictStatus.PREDICTIVE_ASSOCIATION_SUPPORTED, w)


def test_adversarial_6_raw_gof_rejection_promoted_to_cause_resolved_rejected():
    claim = ScientificClaim("C_GOF", ClaimType.MODEL_INADEQUACY_DIAGNOSIS, "Missing mechanism discovered", KnowledgeTier.T5_EMPIRICAL_REGULARITY, _base_scope())
    disc = DiscriminationResult(
        hypothesis_ids=("H1", "H2"),
        posteriors=(("H1", 0.5), ("H2", 0.5)),
        inadequacy_classification="MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED",
        inadequacy_cause_resolved=False,
    )
    w = Warrant(claim=claim, discrimination=disc)
    with pytest.raises(WarrantViolationError, match="MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED"):
        issue_scientific_verdict(VerdictStatus.MODEL_INADEQUACY_CAUSE_RESOLVED, w)
    v_ok = issue_scientific_verdict(VerdictStatus.MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED, w)
    assert v_ok.status == VerdictStatus.MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED


def test_adversarial_7_math_proof_with_unverified_institutional_premises_rejected_for_empirical_claim():
    claim = ScientificClaim("C_THEOREM", ClaimType.DEFINITION_OR_MATH_THEOREM, "Sovereign issuer cannot face asset shortage", KnowledgeTier.T3_INSTITUTIONAL_RULE, _base_scope(data_provenance="empirical_observed"))
    deriv = verify_formal_derivation(
        derivation_id="LEAN_T1",
        proposition="no_assetShortage_of_hasCapacity",
        verification_method="lean4_kernel",
        premises=("fiat_sovereignty", "no_debt_ceiling"),
        proof_artifact_source="theorem no_assetShortage_of_hasCapacity : True := trivial",
        premise_institution_match_verified=False,
    )
    w = Warrant(claim=claim, derivation=deriv)
    with pytest.raises(WarrantViolationError, match="premises have not been verified to describe the target institution"):
        issue_scientific_verdict(VerdictStatus.FORMALLY_DERIVED_CONDITIONAL_ON_PREMISES, w)
    # As an abstract conditional theorem (formal_model_only provenance), derivation alone is valid!
    claim_abs = ScientificClaim("C_THEOREM_ABS", ClaimType.DEFINITION_OR_MATH_THEOREM, "Conditional theorem", KnowledgeTier.T1_DEFINITION_OR_IDENTITY, _base_scope(data_provenance="formal_model_only"))
    v_abs = issue_scientific_verdict(VerdictStatus.FORMALLY_DERIVED_CONDITIONAL_ON_PREMISES, Warrant(claim=claim_abs, derivation=deriv))
    assert v_abs.status == VerdictStatus.FORMALLY_DERIVED_CONDITIONAL_ON_PREMISES


def test_adversarial_8_hypothetical_ranking_promoted_to_empirical_finding_rejected():
    claim = ScientificClaim(
        "C_FISCAL_HYP",
        ClaimType.MODEL_DISCRIMINATION,
        "Empirical CBO fiscal event study fails",
        KnowledgeTier.T5_EMPIRICAL_REGULARITY,
        _base_scope(data_provenance="hypothetical_parameterization", is_hypothetical_only=True),
    )
    disc = DiscriminationResult(
        hypothesis_ids=("H_FTPL", "H_CAP"),
        posteriors=(("H_FTPL", 0.5), ("H_CAP", 0.5)),
        nominal_eig_bits=0.11,
        is_hypothetical_parameterization=True,
    )
    w = Warrant(claim=claim, discrimination=disc)
    with pytest.raises(WarrantViolationError, match="hypothetical"):
        issue_scientific_verdict(VerdictStatus.MODEL_COMPARISON_CONDITIONAL_ON_LIBRARY, w)
    v_ok = issue_scientific_verdict(VerdictStatus.HYPOTHETICAL_DESIGN_CALCULATION_ONLY, w)
    assert v_ok.status == VerdictStatus.HYPOTHETICAL_DESIGN_CALCULATION_ONLY


def test_adversarial_9_weak_iv_contradiction_insignificant_zero_graph_verified_and_discovery_blocked():
    # (a) Weak IV cannot produce IDENTIFICATION_ASSUMPTION_CONTRADICTED
    a_weak = Assumption("A_IV_REL", "IV relevance", [AssumptionCategory.IDENTIFICATION], status=AssumptionStatus.INSUFFICIENT_IDENTIFYING_VARIATION)
    claim = ScientificClaim("C_WIV", ClaimType.CAUSAL_EFFECT, "X->Y", KnowledgeTier.T4_CAUSAL_IDENTIFIED, _base_scope())
    with pytest.raises(WarrantViolationError, match="Weak identifying variation"):
        issue_scientific_verdict(VerdictStatus.IDENTIFICATION_ASSUMPTION_CONTRADICTED, Warrant(claim=claim, assumptions=[a_weak]))

    # (b) Insignificant estimate without TOST cannot claim negligible/zero
    res_null = _engine_audit_objects(seed=202, beta_true=0.02)
    w_insig = res_null["_objects"]["warrant"]
    with pytest.raises(WarrantViolationError, match="TOST"):
        issue_scientific_verdict(VerdictStatus.PRACTICALLY_NEGLIGIBLE_EFFECT_SUPPORTED_CONDITIONALLY, w_insig)

    # (c) Assumed graph marked verified reality -> blocked
    ident_bad = IdentificationResult(
        certificate_id="CERT_BAD", graph_name="G", graph_hash="0000", treatment="x", outcome="y",
        design_regime="instrumental_variable", identification_method="iv",
        identified_conditionally=True, graph_validity_holds=True,
        symbolic_check_graph_dependent=True, symbolic_check_passed=True,
        graph_reality_verified=True,
    )
    with pytest.raises(WarrantViolationError, match="graph_reality_verified"):
        issue_scientific_verdict(
            VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY,
            Warrant(claim=claim, assumptions=[_valid_excl_assumption()], identification=ident_bad, estimation=w_insig.estimation),
        )

    # (d) Developer self-test marked independent validation -> blocked
    with pytest.raises(WarrantViolationError, match="is_independent_validation"):
        issue_scientific_verdict(
            VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY,
            Warrant(
                claim=ScientificClaim("C_DEV", ClaimType.CAUSAL_EFFECT, "X->Y", KnowledgeTier.T4_CAUSAL_IDENTIFIED, _base_scope(is_developer_self_test=True, is_independent_validation=True)),
                assumptions=[_valid_excl_assumption()],
                identification=_engine_iv_ident(),
                estimation=w_insig.estimation,
            ),
        )

    # (e) Fixed-library selection claiming novel discovery -> blocked
    disc_bad = DiscriminationResult(hypothesis_ids=("H1", "H2"), posteriors=(("H1", 0.99), ("H2", 0.01)), claims_novel_discovery=True)
    with pytest.raises(WarrantViolationError, match="discovery"):
        issue_scientific_verdict(
            VerdictStatus.MODEL_COMPARISON_CONDITIONAL_ON_LIBRARY,
            Warrant(claim=ScientificClaim("C_DISC", ClaimType.MODEL_DISCRIMINATION, "H1 wins", KnowledgeTier.T5_EMPIRICAL_REGULARITY, _base_scope()), discrimination=disc_bad),
        )


def test_json_deserialization_rejects_tampering_and_roundtrips_valid_verdict():
    res = _engine_audit_objects()
    v: ScientificVerdict = res["_objects"]["verdict"]
    assert v.status == VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY

    # Valid roundtrip succeeds
    raw = v.to_json()
    v2 = ScientificVerdict.from_json(raw)
    assert v2.status == v.status
    assert v2.warrant_digest == v.warrant_digest
    assert v2.verdict_digest == v.verdict_digest

    # Tampering 1: flip status on an OLS predictive JSON to CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY
    rng = np.random.default_rng(7)
    x = rng.normal(size=200)
    y = 0.6 * x + rng.normal(scale=0.5, size=200)
    v_pred = run_predictive_association_audit(pd.DataFrame({"x": x, "y": y}), "y", "x", scope=_base_scope())["_objects"]["verdict"]
    tampered = v_pred.to_dict()
    tampered["verdict_status"] = VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY.value
    with pytest.raises(WarrantViolationError):
        ScientificVerdict.from_dict(tampered)

    # Tampering 2: mutate warrant content without updating digest
    tampered2 = v.to_dict()
    tampered2["warrant"]["estimation"]["beta"] = 9.99
    with pytest.raises(WarrantViolationError, match="digest mismatch"):
        ScientificVerdict.from_dict(tampered2)

    # Tampering 3: remove digest and strip identification certificate
    tampered3 = v.to_dict()
    tampered3.pop("warrant_digest", None)
    tampered3["warrant"]["identification"] = None
    with pytest.raises(WarrantViolationError):
        ScientificVerdict.from_dict(tampered3)


def test_non_linear_dimensions_accounting_and_predictive_succeed_without_causal_id():
    # Accounting identity needs no causal ID (machine-checked via SymPy!)
    c_acct = ScientificClaim("C_ACCT", ClaimType.ACCOUNTING_IDENTITY, "GDP = C + I + G + NX", KnowledgeTier.T1_DEFINITION_OR_IDENTITY, _base_scope())
    deriv = verify_accounting_identity(
        derivation_id="D_GDP",
        lhs_expr="GDP",
        rhs_expr="C + I + G + NX",
        definitions={"GDP": "C + I + G + NX"},
        premises=("NIPA",),
        proposition="GDP expenditure identity",
    )
    v_acct = issue_scientific_verdict(
        VerdictStatus.ESTABLISHED_BY_DEFINITION_OR_IDENTITY,
        Warrant(claim=c_acct, derivation=deriv),
    )
    assert v_acct.status == VerdictStatus.ESTABLISHED_BY_DEFINITION_OR_IDENTITY

    # Predictive claim needs no causal ID (computed via sanctioned predictive OLS audit!)
    rng = np.random.default_rng(42)
    oil = rng.normal(size=250)
    cpi = 0.5 * oil + rng.normal(scale=0.6, size=250)
    out = run_predictive_association_audit(
        pd.DataFrame({"oil": oil, "cpi": cpi}),
        outcome_col="cpi",
        predictor_col="oil",
        scope=_base_scope(),
        statement="Oil predicts CPI (non-causal)",
    )
    assert out["_objects"]["verdict"].status == VerdictStatus.PREDICTIVE_ASSOCIATION_SUPPORTED
