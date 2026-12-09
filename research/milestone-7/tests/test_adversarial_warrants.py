"""Adversarial Warrant & Epistemic Invariant Tests (Milestone 7 §§4–6)."""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import pytest

M7_SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(M7_SRC))

from m7.epistemology import (
    Assumption,
    AssumptionCategory,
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
)


def _base_scope(**kw) -> Scope:
    defaults = dict(
        population_or_economy="US_macro",
        time_period="1990-2025",
        institutional_regime="sovereign_fiat_us",
        data_provenance="empirical_observed",
    )
    defaults.update(kw)
    return Scope(**defaults)


def _valid_ident(**kw) -> IdentificationResult:
    defaults = dict(
        certificate_id="CERT_TEST",
        graph_name="G_VALID",
        graph_hash="abcd1234",
        treatment="x",
        outcome="y",
        design_regime="instrumental_variable",
        identification_method="iv",
        identified_conditionally=True,
        graph_validity_holds=True,
        symbolic_check_graph_dependent=True,
        symbolic_check_passed=True,
        graph_reality_verified=False,
        verified_instruments=("z",),
        unverified_load_bearing_assumptions=("Exclusion restriction for z -> y assumed.",),
    )
    defaults.update(kw)
    return IdentificationResult(**defaults)


def _valid_est(**kw) -> EstimationResult:
    defaults = dict(
        ok=True,
        estimator="iv_2sls_HC1_debiased",
        estimand="tau(x->y)",
        n=400,
        beta=0.45,
        se=0.08,
        p_value=0.0001,
        ci95=(0.29, 0.61),
        ci90=(0.32, 0.58),
        ar_ci95=(0.28, 0.63),
        ar_bounded=True,
        ar_excludes_zero=True,
        first_stage_f_conv=42.0,
        first_stage_f_robust=38.5,
        weak_identification=False,
        sesoi_raw=0.10,
        sesoi_source="user_supplied_raw",
        tost_passed=False,
        statistically_significant=True,
        measurement_valid_for_estimator=True,
        interference_detected=False,
        timing_valid=True,
    )
    defaults.update(kw)
    return EstimationResult(**defaults)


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
    w = Warrant(
        claim=claim,
        derivation=Derivation("D1", "Sectoral balances sum to zero", "accounting_balance", ("NIPA_def",), True),
    )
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
    w = Warrant(claim=claim, assumptions=[_valid_excl_assumption()], identification=None, estimation=_valid_est(estimator="ols_HC3"))
    with pytest.raises(WarrantViolationError, match="IdentificationResult"):
        issue_scientific_verdict(VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY, w)


def test_adversarial_2_valid_graph_without_empirical_estimation_rejected():
    claim = ScientificClaim("C_GRAPH_ONLY", ClaimType.CAUSAL_EFFECT, "X causes Y", KnowledgeTier.T4_CAUSAL_IDENTIFIED, _base_scope())
    w = Warrant(claim=claim, assumptions=[_valid_excl_assumption()], identification=_valid_ident(), estimation=None)
    with pytest.raises(WarrantViolationError, match="without valid empirical statistical estimation"):
        issue_scientific_verdict(VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY, w)


def test_adversarial_3_strong_first_stage_with_violated_exclusion_rejected():
    claim = ScientificClaim("C_BAD_IV", ClaimType.CAUSAL_EFFECT, "X causes Y", KnowledgeTier.T4_CAUSAL_IDENTIFIED, _base_scope())
    w = Warrant(
        claim=claim,
        assumptions=[_valid_excl_assumption(contradicted=True)],
        identification=_valid_ident(),
        estimation=_valid_est(first_stage_f_robust=120.0),
    )
    with pytest.raises(WarrantViolationError, match="contradicted"):
        issue_scientific_verdict(VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY, w)


def test_adversarial_4_randomized_intervention_with_interference_rejected():
    claim = ScientificClaim("C_RCT_INTERF", ClaimType.CAUSAL_EFFECT, "do(X) causes Y", KnowledgeTier.T4_CAUSAL_IDENTIFIED, _base_scope())
    w = Warrant(
        claim=claim,
        assumptions=[_valid_excl_assumption()],
        identification=_valid_ident(design_regime="controlled_intervention", identification_method="intervention_do"),
        estimation=_valid_est(interference_detected=True),
    )
    with pytest.raises(WarrantViolationError, match="interference"):
        issue_scientific_verdict(VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY, w)


def test_adversarial_5_precise_association_with_invalid_measurement_rejected():
    claim = ScientificClaim("C_BAD_MEAS", ClaimType.PREDICTIVE_ASSOCIATION, "X predicts Y", KnowledgeTier.T5_EMPIRICAL_REGULARITY, _base_scope())
    w = Warrant(claim=claim, estimation=_valid_est(measurement_valid_for_estimator=False))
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
    # Issuing the properly qualified verdict succeeds!
    v_ok = issue_scientific_verdict(VerdictStatus.MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED, w)
    assert v_ok.status == VerdictStatus.MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED


def test_adversarial_7_math_proof_with_unverified_institutional_premises_rejected_for_empirical_claim():
    claim = ScientificClaim("C_THEOREM", ClaimType.DEFINITION_OR_MATH_THEOREM, "Sovereign issuer cannot face asset shortage", KnowledgeTier.T3_INSTITUTIONAL_RULE, _base_scope(data_provenance="empirical_observed"))
    deriv = Derivation(
        derivation_id="LEAN_T1",
        proposition="no_assetShortage_of_hasCapacity",
        verification_method="lean4_kernel",
        premises=("fiat_sovereignty", "no_debt_ceiling"),
        derivation_valid=True,
        premise_institution_match_verified=False,
    )
    w = Warrant(claim=claim, derivation=deriv)
    with pytest.raises(WarrantViolationError, match="premises have not been verified to describe the target institution"):
        issue_scientific_verdict(VerdictStatus.FORMALLY_DERIVED_CONDITIONAL_ON_PREMISES, w)
    # As an abstract conditional theorem (non-empirical provenance), derivation alone is valid!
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
    w_insig = Warrant(
        claim=claim,
        assumptions=[_valid_excl_assumption()],
        identification=_valid_ident(),
        estimation=_valid_est(beta=0.02, se=0.15, p_value=0.89, ci95=(-0.28, 0.32), statistically_significant=False, tost_passed=False),
    )
    with pytest.raises(WarrantViolationError, match="TOST"):
        issue_scientific_verdict(VerdictStatus.PRACTICALLY_NEGLIGIBLE_EFFECT_SUPPORTED_CONDITIONALLY, w_insig)

    # (c) Assumed graph marked verified reality -> blocked
    with pytest.raises(WarrantViolationError, match="graph_reality_verified"):
        issue_scientific_verdict(
            VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY,
            Warrant(claim=claim, assumptions=[_valid_excl_assumption()], identification=_valid_ident(graph_reality_verified=True), estimation=_valid_est()),
        )

    # (d) Developer self-test marked independent validation -> blocked
    with pytest.raises(WarrantViolationError, match="is_independent_validation"):
        issue_scientific_verdict(
            VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY,
            Warrant(
                claim=ScientificClaim("C_DEV", ClaimType.CAUSAL_EFFECT, "X->Y", KnowledgeTier.T4_CAUSAL_IDENTIFIED, _base_scope(is_developer_self_test=True, is_independent_validation=True)),
                assumptions=[_valid_excl_assumption()],
                identification=_valid_ident(),
                estimation=_valid_est(),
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
    claim = ScientificClaim("C_OK", ClaimType.CAUSAL_EFFECT, "X->Y", KnowledgeTier.T4_CAUSAL_IDENTIFIED, _base_scope())
    w = Warrant(claim=claim, assumptions=[_valid_excl_assumption()], identification=_valid_ident(), estimation=_valid_est())
    v = issue_scientific_verdict(VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY, w)

    # Valid roundtrip succeeds
    raw = v.to_json()
    v2 = ScientificVerdict.from_json(raw)
    assert v2.status == v.status
    assert v2.warrant_digest == v.warrant_digest

    # Tampering 1: flip status on an OLS predictive JSON to CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY
    pred_claim = ScientificClaim("C_PRED", ClaimType.PREDICTIVE_ASSOCIATION, "X predicts Y", KnowledgeTier.T5_EMPIRICAL_REGULARITY, _base_scope())
    v_pred = issue_scientific_verdict(VerdictStatus.PREDICTIVE_ASSOCIATION_SUPPORTED, Warrant(claim=pred_claim, estimation=_valid_est()))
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
    # Accounting identity needs no causal ID
    c_acct = ScientificClaim("C_ACCT", ClaimType.ACCOUNTING_IDENTITY, "GDP = C + I + G + NX", KnowledgeTier.T1_DEFINITION_OR_IDENTITY, _base_scope())
    v_acct = issue_scientific_verdict(
        VerdictStatus.ESTABLISHED_BY_DEFINITION_OR_IDENTITY,
        Warrant(claim=c_acct, derivation=Derivation("D_GDP", "GDP expenditure identity", "accounting_balance", ("NIPA",), True)),
    )
    assert v_acct.status == VerdictStatus.ESTABLISHED_BY_DEFINITION_OR_IDENTITY

    # Predictive claim needs no causal ID
    c_pred = ScientificClaim("C_PRED2", ClaimType.PREDICTIVE_ASSOCIATION, "Oil predicts CPI", KnowledgeTier.T5_EMPIRICAL_REGULARITY, _base_scope())
    v_pred = issue_scientific_verdict(
        VerdictStatus.PREDICTIVE_ASSOCIATION_SUPPORTED,
        Warrant(claim=c_pred, estimation=_valid_est(estimator="ols_HC3")),
    )
    assert v_pred.status == VerdictStatus.PREDICTIVE_ASSOCIATION_SUPPORTED
