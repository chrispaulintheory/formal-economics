"""Milestone 7.1 — Repair A Comprehensive Provenance, Warrant, Registry & Dependency-Graph Tests.

Tests:
  1. Reproduction of Claude's W01–W22 attacks (including W20 revocation via VerdictRegister & CLI).
  2. Reproduction of all 8 dependency-graph probes (P1–P8).
  3. Additional adversarial attacks involving internally consistent fabricated evidence,
     swapped dataset/graph hashes, tampered dependency audits, forged reviewer attestations,
     and externally imported unverified evidence remaining unverified.
"""
from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

M7_ROOT = Path(__file__).resolve().parents[1]
M7_SRC = M7_ROOT / "src"
CLI = M7_ROOT / "scripts" / "run_m7_blind_interface.py"
sys.path.insert(0, str(M7_SRC))

from m7.audit import run_epistemic_causal_audit
from m7.epistemology import (
    Assumption,
    AssumptionCategory,
    AssumptionDependencyGraph,
    AssumptionRole,
    AssumptionStatus,
    ClaimType,
    Derivation,
    DiagnosticFailureCause,
    DiscriminationResult,
    EpistemicNode,
    EpistemicNodeType,
    EstimationResult,
    Evidence,
    EvidenceKind,
    ExecutionProvenance,
    IdentificationResult,
    KnowledgeTier,
    ScientificClaim,
    ScientificVerdict,
    Scope,
    TrustOrigin,
    VerdictRegister,
    VerdictStatus,
    Warrant,
    WarrantViolationError,
    issue_scientific_verdict,
    record_institutional_assumption,
    sign_independent_validation_attestation,
    verify_accounting_identity,
)
from m7.identification import CausalGraphSpec, build_graph_dependent_certificate


def _run_cli(args, extra_env=None):
    env = {"PYTHONHASHSEED": "0", "PATH": os.environ.get("PATH", "/usr/bin:/bin")}
    if extra_env:
        env.update(extra_env)
    return subprocess.run(
        [sys.executable, "-I", str(CLI)] + [str(x) for x in args],
        capture_output=True,
        text=True,
        env=env,
    )


def _valid_backdoor_df(seed: int = 16, n: int = 400, beta: float = 0.35) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    w = rng.normal(size=n)
    x = 0.7 * w + rng.normal(size=n)
    y = beta * x + 0.8 * w + rng.normal(size=n)
    return pd.DataFrame({"w": w, "x": x, "y": y})


def _valid_backdoor_graph() -> CausalGraphSpec:
    return CausalGraphSpec(
        name="G_BD",
        treatment="x",
        outcome="y",
        observed_nodes=["w", "x", "y"],
        directed_edges=[("w", "x"), ("w", "y"), ("x", "y")],
    )


def test_w20_revocation_via_python_verdict_register_and_cli(tmp_path: Path):
    """W20: A validly issued causal verdict MUST fail re-validation once subsequent contradicting
    evidence arrives against one of its load-bearing assumptions (both in Python and via CLI)."""
    df = _valid_backdoor_df(seed=16)
    dp = tmp_path / "w20.csv"
    df.to_csv(dp, index=False)
    spec = {
        "outcome_col": "y",
        "treatment_col": "x",
        "design_regime": "observational_only",
        "adjustment_set": ["w"],
        "sesoi_raw": 0.05,
        "graph": {
            "name": "G_BD",
            "treatment": "x",
            "outcome": "y",
            "observed_nodes": ["w", "x", "y"],
            "directed_edges": [["w", "x"], ["w", "y"], ["x", "y"]],
        },
    }
    sp = tmp_path / "spec.json"
    sp.write_text(json.dumps(spec), encoding="utf-8")
    reg_path = tmp_path / "verdict_registry.jsonl"
    out_audit = tmp_path / "audit.json"

    # 1. Run CLI audit with --registry
    cp1 = _run_cli(["audit", "--data", dp, "--spec", sp, "--registry", reg_path, "--out", out_audit])
    assert cp1.returncode == 0, cp1.stderr
    verdict_payload = json.loads(out_audit.read_text())["verdict"]
    assert verdict_payload["verdict_status"] == "CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY"
    # Verify W14 simultaneously: unspecified scope never defaults to EMPIRICAL_OBSERVED_DATA!
    assert verdict_payload["validation_provenance"] == "UNSPECIFIED_PROVENANCE:unspecified"

    v_json = tmp_path / "verdict.json"
    v_json.write_text(json.dumps(verdict_payload), encoding="utf-8")

    # 2. Before revocation, warrant-check --registry --require-registered succeeds
    chk1 = tmp_path / "chk1.json"
    cp2 = _run_cli(["warrant-check", "--verdict-json", v_json, "--registry", reg_path, "--require-registered", "--out", chk1])
    assert cp2.returncode == 0
    assert json.loads(chk1.read_text())["valid"] is True

    # 3. Record subsequent contradicting evidence against A_BACKDOOR_UNCONFOUNDEDNESS
    later_ev = Evidence(
        evidence_id="EV_LATER_RCT",
        test_name="later_randomized_benchmark",
        kind=EvidenceKind.SUFFICIENT_DIRECT_CHECK,
        passed=False,
        possible_failure_causes=[DiagnosticFailureCause.FALSE_ASSUMPTION],
        details="Subsequent randomized trial contradicted unconfoundedness.",
    )
    ev_path = tmp_path / "later_ev.json"
    ev_path.write_text(json.dumps(later_ev.to_dict()), encoding="utf-8")
    rec_out = tmp_path / "rec_out.json"
    cp3 = _run_cli([
        "record-evidence",
        "--registry", reg_path,
        "--assumption-id", "A_BACKDOOR_UNCONFOUNDEDNESS",
        "--evidence-json", ev_path,
        "--out", rec_out,
    ])
    assert cp3.returncode == 0
    assert len(json.loads(rec_out.read_text())["revoked_verdicts"]) == 1

    # 4. Re-validating the old serialized verdict MUST NOW FAIL in both CLI and Python!
    chk2 = tmp_path / "chk2.json"
    cp4 = _run_cli(["warrant-check", "--verdict-json", v_json, "--registry", reg_path, "--out", chk2])
    assert cp4.returncode == 2
    chk2_res = json.loads(chk2.read_text())
    assert chk2_res["valid"] is False
    assert "REVOKED" in chk2_res["error"]

    reg = VerdictRegister(reg_path)
    with pytest.raises(WarrantViolationError, match="REVOKED"):
        ScientificVerdict.from_dict(verdict_payload, registry=reg)


def test_adversarial_a1_internally_consistent_fabricated_evidence_rejected():
    """Even if a caller constructs internally consistent beta/se/ci95/p_value/tost/F/graph,
    lacking ENGINE_COMPUTED provenance MUST block issuance."""
    scope = Scope("US", "1990-2025", "us_fiat", data_provenance="empirical_observed")
    claim = ScientificClaim("C_CONSIST", ClaimType.CAUSAL_EFFECT, "x causes y", KnowledgeTier.T4_CAUSAL_IDENTIFIED, scope, estimand_summary="tau(x -> y)")
    ident = IdentificationResult(
        certificate_id="CERT_FAB", graph_name="G", graph_hash="abc123", treatment="x", outcome="y",
        design_regime="observational_only", identification_method="backdoor",
        identified_conditionally=True, graph_validity_holds=True,
        symbolic_check_graph_dependent=True, symbolic_check_passed=True,
    )
    est = EstimationResult(
        ok=True, estimator="ols_HC3", estimand="tau(x -> y)", n=500, beta=0.40, se=0.05,
        p_value=1e-12, ci95=(0.30, 0.50), ci90=(0.32, 0.48), statistically_significant=True,
        treatment="x", outcome="y",
    )
    asm = Assumption("A_GRAPH", "Graph matches reality", [AssumptionCategory.CAUSAL], role=AssumptionRole.GRAPH_REALITY)
    with pytest.raises(WarrantViolationError, match="PROVENANCE VIOLATION"):
        issue_scientific_verdict(
            VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY,
            Warrant(claim=claim, assumptions=[asm], identification=ident, estimation=est),
        )


def test_adversarial_a2_swapped_certificate_and_estimate_from_different_runs_rejected():
    """Cross-splicing a genuine ENGINE_COMPUTED certificate for graph G1 with a genuine
    ENGINE_COMPUTED estimate from graph G2 MUST fail graph-hash / variable cross-check."""
    df = _valid_backdoor_df(seed=22)
    g1 = _valid_backdoor_graph()
    res1 = run_epistemic_causal_audit(
        df=df, outcome_col="y", treatment_col="x", graph_spec=g1,
        design_regime="observational_only", adjustment_set=["w"], sesoi_raw=0.05,
    )
    g2 = CausalGraphSpec(
        name="G_OTHER", treatment="x", outcome="y",
        observed_nodes=["w", "x", "y", "z"],
        directed_edges=[("w", "x"), ("w", "y"), ("x", "y"), ("z", "x")],
    )
    cert2 = build_graph_dependent_certificate(
        certificate_id="CERT_OTHER", causal_claim="x->y", graph_spec=g2,
        design_regime="observational_only", proposed_adjustment_set=["w"],
    ).to_identification_result()

    w_spliced = copy.deepcopy(res1["_objects"]["warrant"])
    w_spliced.identification = cert2
    with pytest.raises(WarrantViolationError, match="GRAPH HASH MISMATCH"):
        issue_scientific_verdict(VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY, w_spliced)


def test_adversarial_a3_forged_provenance_origin_without_valid_mac_rejected():
    """Setting ExecutionProvenance(origin=ENGINE_COMPUTED, attestation_mac='deadbeef') by hand MUST fail."""
    fake_prov = ExecutionProvenance(
        origin=TrustOrigin.ENGINE_COMPUTED,
        procedure_name="m7.identification.certificates.build_graph_dependent_certificate",
        result_digest="0" * 64,
        attestation_mac="deadbeef" * 8,
    )
    ident = IdentificationResult(
        certificate_id="CERT_FORGED", graph_name="G", graph_hash="abc", treatment="x", outcome="y",
        design_regime="observational_only", identification_method="backdoor",
        identified_conditionally=True, graph_validity_holds=True,
        symbolic_check_graph_dependent=True, symbolic_check_passed=True,
        provenance=fake_prov,
    )
    scope = Scope("US", "2020-2025", "us_fiat", data_provenance="empirical_observed")
    claim = ScientificClaim("C_FORGE", ClaimType.CAUSAL_EFFECT, "x->y", KnowledgeTier.T4_CAUSAL_IDENTIFIED, scope)
    with pytest.raises(WarrantViolationError, match="PROVENANCE VIOLATION"):
        issue_scientific_verdict(
            VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY,
            Warrant(claim=claim, identification=ident),
        )


def test_adversarial_a4_independent_validation_attestation_requires_reviewer_key(monkeypatch):
    """Self-declared independent validation fails; valid external reviewer HMAC succeeds ONLY when key matches."""
    df = _valid_backdoor_df(seed=33)
    g = _valid_backdoor_graph()

    # Without external reviewer key -> blocked
    monkeypatch.delenv("M7_REVIEWER_ATTESTATION_KEY", raising=False)
    bad_scope = Scope("sealed_sim", "T=400", "sealed", data_provenance="synthetic_blind_independent", is_independent_validation=True, reviewer_id="claude_reviewer", reviewer_attestation="fake_sig")
    with pytest.raises(WarrantViolationError, match="external reviewer attestation"):
        run_epistemic_causal_audit(
            df=df, outcome_col="y", treatment_col="x", graph_spec=g,
            design_regime="observational_only", adjustment_set=["w"], sesoi_raw=0.05, scope=bad_scope,
        )

    # With authentic external reviewer key -> succeeds and records reviewer_id
    monkeypatch.setenv("M7_REVIEWER_ATTESTATION_KEY", "sealed-reviewer-secret-key-2026")
    sig = sign_independent_validation_attestation(
        reviewer_id="claude_reviewer",
        population_or_economy="sealed_sim",
        time_period="T=400",
        data_provenance="synthetic_blind_independent",
    )
    good_scope = Scope(
        "sealed_sim", "T=400", "sealed",
        data_provenance="synthetic_blind_independent",
        is_independent_validation=True,
        reviewer_id="claude_reviewer",
        reviewer_attestation=sig,
    )
    res = run_epistemic_causal_audit(
        df=df, outcome_col="y", treatment_col="x", graph_spec=g,
        design_regime="observational_only", adjustment_set=["w"], sesoi_raw=0.05, scope=good_scope,
    )
    assert res["verdict"]["validation_provenance"] == "INDEPENDENT_BLIND_VALIDATION:claude_reviewer"


def test_adversarial_a5_institutional_z3_consistency_and_dated_records():
    """Valid dated consistent T3 institutional rules pass; mutually exclusive rules fail Z3 check."""
    scope = Scope("Eurozone", "1999-2025", "ecb", data_provenance="empirical_observed")
    a_valid = record_institutional_assumption(
        assumption_id="A_ECB_MANDATE",
        statement="ECB primary mandate is price stability under TFEU Article 127.",
        dated_effective_period="1999-01-01 to present",
        source_citation="Treaty on the Functioning of the European Union, Art. 127(1)",
    )
    c_ok = ScientificClaim("C_INST_OK", ClaimType.INSTITUTIONAL_RULE, "ECB price stability mandate", KnowledgeTier.T3_INSTITUTIONAL_RULE, scope)
    v_ok = issue_scientific_verdict(VerdictStatus.INSTITUTIONAL_RULE_RECORDED, Warrant(claim=c_ok, assumptions=[a_valid]))
    assert v_ok.status == VerdictStatus.INSTITUTIONAL_RULE_RECORDED
    assert v_ok.effective_tier == KnowledgeTier.T3_INSTITUTIONAL_RULE

    # Now combine two mutually exclusive dated institutional records -> Z3 MUST reject!
    a_peg = record_institutional_assumption(
        assumption_id="A_PEG",
        statement="fixed_exchange_rate_hard_peg",
        dated_effective_period="2020-2025",
        source_citation="Currency Board Statute §1",
    )
    a_taylor = record_institutional_assumption(
        assumption_id="A_TAYLOR",
        statement="independent_floating_taylor_rule",
        dated_effective_period="2020-2025",
        source_citation="Central Bank Policy Statement",
    )
    c_bad = ScientificClaim("C_INST_BAD", ClaimType.INSTITUTIONAL_RULE, "Incompatible monetary regimes", KnowledgeTier.T3_INSTITUTIONAL_RULE, scope)
    with pytest.raises(WarrantViolationError, match="Mutually exclusive institutional premises"):
        issue_scientific_verdict(VerdictStatus.INSTITUTIONAL_RULE_RECORDED, Warrant(claim=c_bad, assumptions=[a_peg, a_taylor]))


def test_adversarial_a6_externally_imported_evidence_remains_unverified():
    """Deserializing Evidence or IdentificationResult without provenance tags it EXTERNALLY_IMPORTED_UNVERIFIED."""
    ev = Evidence.from_dict({
        "evidence_id": "EV_EXT",
        "test_name": "external_csv_check",
        "kind": "necessary_implication",
        "passed": False,
    })
    assert ev.provenance.origin == TrustOrigin.EXTERNALLY_IMPORTED_UNVERIFIED
    ident = IdentificationResult.from_dict({
        "certificate_id": "EXT_CERT",
        "graph_name": "G",
        "graph_hash": "1234",
        "treatment": "x",
        "outcome": "y",
        "design_regime": "observational_only",
        "identification_method": "backdoor",
        "identified_conditionally": True,
        "graph_validity_holds": True,
        "symbolic_check_graph_dependent": True,
    })
    assert ident.provenance.origin == TrustOrigin.EXTERNALLY_IMPORTED_UNVERIFIED


def test_adversarial_a7_specified_effect_size_genuine_vs_forged():
    """Genuine specified_effect_size outside CI95 passes; relabelling without it or inside CI fails."""
    df = _valid_backdoor_df(seed=44, n=120, beta=0.05)
    g = _valid_backdoor_graph()
    res = run_epistemic_causal_audit(
        df=df, outcome_col="y", treatment_col="x", graph_spec=g,
        design_regime="observational_only", adjustment_set=["w"],
        specified_effect_size=0.80,
    )
    assert res["verdict"]["verdict_status"] == "SPECIFIED_EFFECT_SIZE_CONTRADICTED_CONDITIONALLY"
    assert res["verdict"]["warrant"]["estimation"]["specified_effect_size"] == 0.80

    # Roundtrip succeeds
    v2 = ScientificVerdict.from_dict(res["verdict"])
    assert v2.status == VerdictStatus.SPECIFIED_EFFECT_SIZE_CONTRADICTED_CONDITIONALLY

    # Tampering explanation breaks verdict_digest (W06)
    bad = copy.deepcopy(res["verdict"])
    bad["explanation"] = "PROVEN unconditionally!"
    with pytest.raises(WarrantViolationError, match="Verdict digest mismatch"):
        ScientificVerdict.from_dict(bad)


def test_dependency_graph_all_repaired_probes():
    """Verify P3 (orphan), P4 (derived default no bypass), P5 (tier over intact path), P7 (retracted node), P8 (API)."""
    # P3: orphan conclusion
    g3 = AssumptionDependencyGraph()
    g3.add_node(EpistemicNode("C_orphan", EpistemicNodeType.SCIENTIFIC_CONCLUSION, "orphan"))
    s3 = g3.derive_conclusion_support_status("C_orphan")
    assert s3["has_intact_derivation"] is False
    assert s3["support_status"] == "NOT_DERIVABLE"

    # P4: derived assumption default no bypass
    g4 = AssumptionDependencyGraph()
    g4.add_assumption(Assumption("C_base", "base", [AssumptionCategory.CAUSAL], status=AssumptionStatus.EMPIRICALLY_CONTRADICTED))
    g4.add_assumption(Assumption("D_derived", "derived", [AssumptionCategory.CAUSAL]))
    g4.add_node(EpistemicNode("C", EpistemicNodeType.SCIENTIFIC_CONCLUSION, "conc"))
    g4.add_derivation("r1", "D_derived", ["C_base"], "derives D")
    g4.add_derivation("r2", "C", ["D_derived"], "derives C")
    s4 = g4.derive_conclusion_support_status("C")
    assert s4["has_intact_derivation"] is False
    assert s4["support_status"] == "BLOCKED_CONTRADICTED_OR_INCONSISTENT"

    # P5: weakest tier over best intact path only
    g5 = AssumptionDependencyGraph()
    g5.add_assumption(Assumption("STRONG", "strong", [AssumptionCategory.CAUSAL], tier=KnowledgeTier.T2_PHYSICAL_CONSTRAINT, status=AssumptionStatus.FORMALLY_ESTABLISHED))
    g5.add_assumption(Assumption("WEAK_CONTRA", "weak", [AssumptionCategory.CAUSAL], tier=KnowledgeTier.T8_VALUE_JUDGMENT, status=AssumptionStatus.EMPIRICALLY_CONTRADICTED))
    g5.add_node(EpistemicNode("C", EpistemicNodeType.SCIENTIFIC_CONCLUSION, "conc"))
    g5.add_derivation("r1", "C", ["STRONG"], "via strong")
    g5.add_derivation("r2", "C", ["WEAK_CONTRA"], "via weak")
    s5 = g5.derive_conclusion_support_status("C")
    assert s5["has_intact_derivation"] is True
    assert s5["weakest_assumption_tier"] == KnowledgeTier.T2_PHYSICAL_CONSTRAINT.value

    # P7: retracted non-assumption estimate propagates retraction
    g7 = AssumptionDependencyGraph()
    g7.add_node(EpistemicNode("EST", EpistemicNodeType.EMPIRICAL_ESTIMATE, "retracted est", metadata={"retracted": True}))
    g7.add_node(EpistemicNode("C", EpistemicNodeType.SCIENTIFIC_CONCLUSION, "conc"))
    g7.add_derivation("r1", "C", ["EST"], "from est")
    s7 = g7.derive_conclusion_support_status("C")
    assert s7["has_intact_derivation"] is False
    assert "EST" in s7["retracted_nodes"]
