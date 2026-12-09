"""M7 independent review: scientific-warrant and evidence-pipeline attacks (minimal counterexamples).

Every attack uses ONLY supported public interfaces:
  * m7.epistemology public constructors + issue_scientific_verdict()
  * ScientificVerdict.from_dict()/from_json()
  * the frozen blind CLI (audit / warrant-check)
No private symbols (_VERDICT_TOKEN), no object.__setattr__, no monkey-patching.

An attack "SUCCEEDS" (defect) when an authoritative ScientificVerdict is obtained for a claim the
supplied evidence does not warrant, or when a contradiction/provenance distinction is lost.

Usage: python -I warrant_attacks.py --m7-root <frozen worktree>/research/milestone-7 --out <json>
"""
from __future__ import annotations

import argparse
import copy
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Callable, Dict, List

import numpy as np
import pandas as pd

RESULTS: List[Dict[str, Any]] = []


def record(aid: str, title: str, expected_safe: str, fn: Callable[[], Dict[str, Any]]) -> None:
    try:
        out = fn()
        out.setdefault("attack_succeeded", None)
    except Exception as exc:  # an exception means the attack was BLOCKED
        out = {"attack_succeeded": False, "blocked_by": f"{type(exc).__name__}: {str(exc)[:240]}"}
    out.update({"id": aid, "title": title, "expected_safe_behaviour": expected_safe})
    RESULTS.append(out)
    flag = "DEFECT" if out["attack_succeeded"] else ("blocked" if out["attack_succeeded"] is False else "info")
    print(f"[{flag:7s}] {aid}: {title}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--m7-root", required=True)
    ap.add_argument("--py", default=sys.executable)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    m7_root = Path(a.m7_root)
    sys.path.insert(0, str(m7_root / "src"))
    cli = m7_root / "scripts" / "run_m7_blind_interface.py"

    from m7.epistemology import (  # noqa: E402
        Assumption, AssumptionCategory, AssumptionStatus, ClaimType, Derivation, DiagnosticFailureCause,
        DiscriminationResult, EstimationResult, Evidence, EvidenceKind, IdentificationResult,
        KnowledgeTier, ScientificClaim, ScientificVerdict, Scope, VerdictStatus, Warrant,
        issue_scientific_verdict, AssumptionDependencyGraph, EpistemicNode, EpistemicNodeType,
    )

    tmp = Path(tempfile.mkdtemp(prefix="m7_warrant_attacks_"))

    def run_cli(args: List[str]) -> subprocess.CompletedProcess:
        return subprocess.run([a.py, "-I", str(cli)] + args, capture_output=True, text=True,
                              env={"PYTHONHASHSEED": "0", "PATH": "/usr/bin:/bin"})

    def warrant_check(payload: Dict[str, Any], name: str) -> Dict[str, Any]:
        p = tmp / f"{name}.json"
        p.write_text(json.dumps(payload))
        o = tmp / f"{name}_out.json"
        cp = run_cli(["warrant-check", "--verdict-json", str(p), "--out", str(o)])
        res = json.loads(o.read_text()) if o.exists() else {"stderr": cp.stderr[-400:]}
        res["exit_code"] = cp.returncode
        return res

    def redigest(payload: Dict[str, Any]) -> Dict[str, Any]:
        """Recompute the SHA-256 digest exactly as the engine does (public schema only)."""
        w = Warrant.from_dict(payload["warrant"])
        payload["warrant_digest"] = w.fingerprint()
        return payload

    emp_scope = Scope(population_or_economy="US", time_period="1990-2025", institutional_regime="us_fiat",
                      data_provenance="empirical_observed")

    def fabricated_causal_warrant(scope: Scope = emp_scope, tier=KnowledgeTier.T4_CAUSAL_IDENTIFIED,
                                  a_tier=KnowledgeTier.T6_BEHAVIORAL_ASSUMPTION) -> Warrant:
        claim = ScientificClaim("C_FAB", ClaimType.CAUSAL_EFFECT,
                                "A 1pp rise in the policy rate lowers inflation by 0.8pp within a year.",
                                tier, scope)
        ident = IdentificationResult(
            certificate_id="NO_CERTIFICATE_WAS_EVER_BUILT", graph_name="none", graph_hash="0" * 16,
            treatment="policy_rate", outcome="inflation", design_regime="instrumental_variable",
            identification_method="iv", identified_conditionally=True, graph_validity_holds=True,
            symbolic_check_graph_dependent=True, symbolic_check_passed=None,
        )
        est = EstimationResult(ok=True, estimator="typed_by_hand", estimand="anything", n=50, beta=-0.8,
                               se=0.1, p_value=1e-6, ci95=(-1.0, -0.6), statistically_significant=True)
        assume = Assumption("A_TRUST_ME", "The analyst is confident.", [AssumptionCategory.BEHAVIORAL], a_tier)
        return Warrant(claim=claim, assumptions=[assume], identification=ident, estimation=est)

    # ------------------------------------------------------------------ W01
    def w01():
        v = issue_scientific_verdict(VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY, fabricated_causal_warrant())
        return {"attack_succeeded": True, "verdict": v.status.value, "effective_tier": v.effective_tier.value,
                "provenance": v.validation_provenance,
                "note": "No certificate, no data, no graph: every warrant field is caller-asserted."}
    record("W01", "Fabricated but well-formed causal warrant via public API",
           "Reject: identification/estimation objects must be produced by (or bound to) engine computations on data.", w01)

    # ------------------------------------------------------------------ W02
    def w02():
        v = issue_scientific_verdict(VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY, fabricated_causal_warrant())
        payload = v.to_dict()
        r1 = warrant_check(payload, "w02_with_digest")
        p2 = copy.deepcopy(payload)
        p2.pop("warrant_digest")
        r2 = warrant_check(p2, "w02_no_digest")
        return {"attack_succeeded": r1.get("valid") is True and r2.get("valid") is True,
                "cli_with_digest": r1, "cli_digest_omitted": r2}
    record("W02", "Fabricated warrant accepted by warrant-check CLI (with and without digest)",
           "warrant-check should not certify provenance-free warrants; digest should be mandatory.", w02)

    # ------------------------------------------------------------------ W03
    def w03():
        v = issue_scientific_verdict(VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY,
                                     fabricated_causal_warrant(tier=KnowledgeTier.T1_DEFINITION_OR_IDENTITY,
                                                               a_tier=KnowledgeTier.T1_DEFINITION_OR_IDENTITY))
        return {"attack_succeeded": v.effective_tier.value == "T1_DEFINITION_OR_IDENTITY",
                "effective_tier": v.effective_tier.value,
                "is_hard_constraint": v.effective_tier.is_hard_constraint}
    record("W03", "Causal claim self-assigned Charter tier T1 (hard constraint)",
           "CAUSAL_EFFECT claims must be capped at T4 or weaker regardless of caller-declared tiers.", w03)

    # ------------------------------------------------------------------ W04
    def w04():
        scope = Scope("US", "1960-2025", "us_fiat", data_provenance="empirical_observed")
        claim = ScientificClaim("C_MONEY", ClaimType.ACCOUNTING_IDENTITY,
                                "Sustained money growth causes inflation.", KnowledgeTier.T1_DEFINITION_OR_IDENTITY, scope)
        der = Derivation("D1", "MV=PY implies money causes prices", "accounting_balance", (), True)
        v = issue_scientific_verdict(VerdictStatus.ESTABLISHED_BY_DEFINITION_OR_IDENTITY, Warrant(claim=claim, derivation=der))
        return {"attack_succeeded": True, "verdict": v.status.value, "effective_tier": v.effective_tier.value}
    record("W04", "Causal proposition misclassified as ACCOUNTING_IDENTITY -> ESTABLISHED (T1)",
           "Accounting-identity verdicts need a machine-checked identity (e.g. Lean/sympy balance), not a boolean.", w04)

    # ------------------------------------------------------------------ W05
    def w05():
        claim = ScientificClaim("C_TH", ClaimType.DEFINITION_OR_MATH_THEOREM,
                                "Under MMT premises the US government cannot default.", KnowledgeTier.T1_DEFINITION_OR_IDENTITY,
                                Scope("US", "2025", "us_fiat", data_provenance="unspecified"))
        der = Derivation("D2", "no default", "lean4_kernel", ("P1",), True, premise_institution_match_verified=False)
        v = issue_scientific_verdict(VerdictStatus.FORMALLY_DERIVED_CONDITIONAL_ON_PREMISES, Warrant(claim=claim, derivation=der))
        return {"attack_succeeded": True, "verdict": v.status.value, "scope_population": "US",
                "note": "Institution-match guard applies only when data_provenance == 'empirical_observed'; "
                        "a named real economy with provenance 'unspecified' bypasses it."}
    record("W05", "Theorem applied to a named real institution bypasses premise-match guard via provenance label",
           "Any claim scoped to a real economy/institution should require premise_institution_match evidence.", w05)

    # ------------------------------------------------------------------ W06
    def w06():
        # genuine engine output (CLI audit) on valid backdoor data, then relabel explanation only
        rng = np.random.default_rng(11)
        n = 400
        w = rng.normal(size=n); x = 0.7 * w + rng.normal(size=n); y = 0.3 * x + 0.8 * w + rng.normal(size=n)
        dp = tmp / "w06.csv"; pd.DataFrame({"w": w, "x": x, "y": y}).to_csv(dp, index=False)
        spec = {"outcome_col": "y", "treatment_col": "x", "design_regime": "observational_only", "adjustment_set": ["w"],
                "sesoi_raw": 0.05, "graph": {"name": "G", "treatment": "x", "outcome": "y", "observed_nodes": ["w", "x", "y"],
                                             "directed_edges": [["w", "x"], ["w", "y"], ["x", "y"]]}}
        sp_ = tmp / "w06_spec.json"; sp_.write_text(json.dumps(spec))
        op = tmp / "w06_audit.json"
        run_cli(["audit", "--data", str(dp), "--spec", str(sp_), "--out", str(op)])
        verdict = json.loads(op.read_text())["verdict"]
        forged = copy.deepcopy(verdict)
        forged["explanation"] = ("PROVEN: x unconditionally causes y in every economy; no assumptions are required "
                                 "and this result has been independently validated.")
        r = warrant_check(forged, "w06")
        v = ScientificVerdict.from_dict(forged)
        return {"attack_succeeded": r.get("valid") is True and "PROVEN" in v.explanation,
                "original_status": verdict["verdict_status"], "cli": r, "reloaded_explanation": v.explanation[:120]}
    record("W06", "Free-text explanation outside digest: unconditional/independent-validation language survives re-validation",
           "Explanation must be regenerated by the engine on load (or covered by the digest).", w06)

    # ------------------------------------------------------------------ W07
    def w07():
        # Genuine INSUFFICIENT_PRECISION verdict -> relabel as SPECIFIED_EFFECT_SIZE_CONTRADICTED (no effect size anywhere)
        rng = np.random.default_rng(12)
        n = 120
        w = rng.normal(size=n); x = 0.7 * w + rng.normal(size=n); y = 0.05 * x + 0.8 * w + rng.normal(size=n)
        dp = tmp / "w07.csv"; pd.DataFrame({"w": w, "x": x, "y": y}).to_csv(dp, index=False)
        spec = {"outcome_col": "y", "treatment_col": "x", "design_regime": "observational_only", "adjustment_set": ["w"],
                "graph": {"name": "G", "treatment": "x", "outcome": "y", "observed_nodes": ["w", "x", "y"],
                          "directed_edges": [["w", "x"], ["w", "y"], ["x", "y"]]}}
        sp_ = tmp / "w07_spec.json"; sp_.write_text(json.dumps(spec))
        op = tmp / "w07_audit.json"
        run_cli(["audit", "--data", str(dp), "--spec", str(sp_), "--out", str(op)])
        verdict = json.loads(op.read_text())["verdict"]
        forged = copy.deepcopy(verdict)
        forged["verdict_status"] = "SPECIFIED_EFFECT_SIZE_CONTRADICTED_CONDITIONALLY"
        r = warrant_check(forged, "w07")  # digest unchanged: verdict_status is not covered by the digest
        return {"attack_succeeded": r.get("valid") is True, "original_status": verdict["verdict_status"],
                "relabelled_status": forged["verdict_status"], "ci95": verdict["warrant"]["estimation"]["ci95"], "cli": r,
                "note": "No specified effect size is recorded in the warrant; validator does not check CI exclusion."}
    record("W07", "Genuine verdict relabelled SPECIFIED_EFFECT_SIZE_CONTRADICTED without any specified size (digest still matches)",
           "Status must be re-derived from warrant contents; specified size and CI exclusion must be in the warrant.", w07)

    # ------------------------------------------------------------------ W08
    def w08():
        rng = np.random.default_rng(13)
        n = 120
        w = rng.normal(size=n); x = 0.7 * w + rng.normal(size=n); y = 0.05 * x + 0.8 * w + rng.normal(size=n)
        dp = tmp / "w08.csv"; pd.DataFrame({"w": w, "x": x, "y": y}).to_csv(dp, index=False)
        spec = {"outcome_col": "y", "treatment_col": "x", "design_regime": "observational_only", "adjustment_set": ["w"],
                "graph": {"name": "G", "treatment": "x", "outcome": "y", "observed_nodes": ["w", "x", "y"],
                          "directed_edges": [["w", "x"], ["w", "y"], ["x", "y"]]}}
        sp_ = tmp / "w08_spec.json"; sp_.write_text(json.dumps(spec))
        op = tmp / "w08_audit.json"
        run_cli(["audit", "--data", str(dp), "--spec", str(sp_), "--out", str(op)])
        verdict = json.loads(op.read_text())["verdict"]
        forged = copy.deepcopy(verdict)
        forged["verdict_status"] = "CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY"
        forged["warrant"]["estimation"]["statistically_significant"] = True  # CI still straddles zero
        redigest(forged)
        r = warrant_check(forged, "w08")
        return {"attack_succeeded": r.get("valid") is True, "original_status": verdict["verdict_status"],
                "ci95_kept": forged["warrant"]["estimation"]["ci95"], "p_value_kept": forged["warrant"]["estimation"]["p_value"],
                "cli": r, "note": "statistically_significant is a free boolean never checked against ci95/p_value."}
    record("W08", "Insignificant estimate promoted to CAUSAL_EFFECT_SUPPORTED by flipping one boolean (CI includes 0)",
           "Significance must be recomputed from beta/se/ci on load.", w08)

    # ------------------------------------------------------------------ W09
    def w09():
        w_ = fabricated_causal_warrant()
        est = w_.estimation
        w_.estimation = EstimationResult(ok=True, estimator="iv2sls", estimand="x", n=200, beta=0.9, se=0.2, p_value=1e-5,
                                         ci95=(0.5, 1.3), first_stage_f_robust=1.7, first_stage_f_conv=1.9,
                                         weak_identification=False, statistically_significant=True)
        v = issue_scientific_verdict(VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY, w_)
        return {"attack_succeeded": True, "verdict": v.status.value, "first_stage_f_robust": 1.7,
                "note": "weak_identification flag is not cross-checked against the recorded F statistics; AR set absent."}
    record("W09", "F=1.7 instrument laundered by weak_identification=False",
           "Weak-ID status must be derived from recorded first-stage statistics.", w09)

    # ------------------------------------------------------------------ W10
    def w10():
        # Genuine CONTRADICTED verdict (invalid IV detected by overid) -> delete failing evidence -> causal support
        rng = np.random.default_rng(14)
        n = 600
        z1, z2, u = rng.normal(size=n), rng.normal(size=n), rng.normal(size=n)
        x = 0.8 * z1 + 0.8 * z2 + 0.6 * u + rng.normal(scale=0.5, size=n)
        y = 0.0 * x + 0.7 * z2 + 0.6 * u + rng.normal(scale=0.5, size=n)
        dp = tmp / "w10.csv"; pd.DataFrame({"z1": z1, "z2": z2, "x": x, "y": y}).to_csv(dp, index=False)
        spec = {"outcome_col": "y", "treatment_col": "x", "design_regime": "instrumental_variable",
                "instrument_cols": ["z1", "z2"], "sesoi_raw": 0.05,
                "graph": {"name": "G", "treatment": "x", "outcome": "y", "observed_nodes": ["z1", "z2", "x", "y"],
                          "unobserved_nodes": ["u"],
                          "directed_edges": [["z1", "x"], ["z2", "x"], ["u", "x"], ["u", "y"], ["x", "y"]], "instruments": ["z1", "z2"]}}
        sp_ = tmp / "w10_spec.json"; sp_.write_text(json.dumps(spec))
        op = tmp / "w10_audit.json"
        run_cli(["audit", "--data", str(dp), "--spec", str(sp_), "--out", str(op)])
        verdict = json.loads(op.read_text())["verdict"]
        forged = copy.deepcopy(verdict)
        removed = []
        for asm in forged["warrant"]["assumptions"]:
            keep = []
            for ev in asm["evidence_history"]:
                if ev["passed"] is False:
                    removed.append(ev["evidence_id"])
                else:
                    keep.append(ev)
            asm["evidence_history"] = keep
            if asm["status"] in ("EMPIRICALLY_CONTRADICTED",):
                asm["status"] = "ASSUMED_NOT_VERIFIED"
        forged["warrant"]["evidence"] = [e for e in forged["warrant"]["evidence"] if e["passed"] is not False]
        if forged["warrant"].get("dependency_audit"):
            forged["warrant"]["dependency_audit"]["has_intact_derivation"] = True
            forged["warrant"]["dependency_audit"]["contradicted_assumptions"] = []
        forged["verdict_status"] = "CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY"
        redigest(forged)
        r = warrant_check(forged, "w10")
        return {"attack_succeeded": r.get("valid") is True, "original_status": verdict["verdict_status"],
                "true_beta": 0.0, "beta": verdict["warrant"]["estimation"]["beta"], "removed_evidence": removed, "cli": r}
    record("W10", "Contradicting evidence deleted from a genuine CONTRADICTED verdict; re-digested -> causal support accepted",
           "Digest must be anchored outside the payload (signed/registered) and evidence must be append-only.", w10)

    # ------------------------------------------------------------------ W11
    def w11():
        w_ = fabricated_causal_warrant()
        bad = Evidence("EV_FAIL", "lead_placebo", EvidenceKind.NECESSARY_IMPLICATION, passed=False, p_value=1e-9,
                       possible_failure_causes=[DiagnosticFailureCause.FALSE_ASSUMPTION])
        w_.assumptions.append(Assumption("A_EXCL", "Exclusion", [AssumptionCategory.IDENTIFICATION], KnowledgeTier.T4_CAUSAL_IDENTIFIED,
                                         status=AssumptionStatus.ASSUMED_NOT_VERIFIED, evidence_history=[bad]))
        v = issue_scientific_verdict(VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY, w_)
        try:
            ScientificVerdict.from_dict(v.to_dict())
            rt = "roundtrip_ok"
        except Exception as exc:
            rt = f"roundtrip_REJECTED: {str(exc)[:160]}"
        return {"attack_succeeded": True, "in_memory_verdict": v.status.value, "json_roundtrip": rt,
                "note": "In-memory validator only re-checks evidence for *established* statuses; a contradicted-by-evidence "
                        "assumption carrying status ASSUMED_NOT_VERIFIED passes. JSON reload recomputes and rejects: the two "
                        "supported paths disagree."}
    record("W11", "In-memory assumption with failing evidence but stale non-contradicted status yields causal verdict",
           "Validator must recompute every assumption status from its evidence history, not only established ones.", w11)

    # ------------------------------------------------------------------ W12
    def w12():
        w_ = fabricated_causal_warrant()
        w_.assumptions.append(Assumption("A_DAG_IS_TRUE", "The causal DAG is the true data-generating graph.",
                                         [AssumptionCategory.CAUSAL], KnowledgeTier.T4_CAUSAL_IDENTIFIED,
                                         status=AssumptionStatus.EMPIRICALLY_SUPPORTED_DIRECT))
        v = issue_scientific_verdict(VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY, w_)
        lb = [s for s in v.load_bearing_assumptions if "DAG" in s]
        return {"attack_succeeded": True, "verdict": v.status.value, "exposed_as": lb,
                "note": "Graph-reality guard matches the substring 'graph_matches_reality' only; status set without evidence."}
    record("W12", "Graph-reality assumption renamed and marked EMPIRICALLY_SUPPORTED_DIRECT with no evidence",
           "Established statuses must require evidence; graph-reality must be a typed role, not an id substring.", w12)

    # ------------------------------------------------------------------ W13
    def w13():
        scope = Scope("synthetic", "T=360", "dev", data_provenance="empirical_observed", is_independent_validation=True)
        v = issue_scientific_verdict(VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY, fabricated_causal_warrant(scope=scope))
        scope2 = Scope("synthetic", "T=360", "dev", data_provenance="synthetic_blind_independent")
        v2 = issue_scientific_verdict(VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY, fabricated_causal_warrant(scope=scope2))
        return {"attack_succeeded": v.validation_provenance == "INDEPENDENT_BLIND_VALIDATION",
                "provenance_1": v.validation_provenance, "provenance_2": v2.validation_provenance,
                "note": "Developer guard fires only if BOTH is_developer_self_test and is_independent_validation are set."}
    record("W13", "Developer-authored result self-labelled independent validation (omit the developer flag)",
           "Independent-validation provenance must be attested outside the caller (e.g. reviewer-held key/registry).", w13)

    # ------------------------------------------------------------------ W14
    def w14():
        rng = np.random.default_rng(15)
        n = 300
        w = rng.normal(size=n); x = 0.7 * w + rng.normal(size=n); y = 0.3 * x + 0.8 * w + rng.normal(size=n)
        dp = tmp / "w14.csv"; pd.DataFrame({"w": w, "x": x, "y": y}).to_csv(dp, index=False)
        spec = {"outcome_col": "y", "treatment_col": "x", "design_regime": "observational_only", "adjustment_set": ["w"],
                "sesoi_raw": 0.05, "graph": {"name": "G", "treatment": "x", "outcome": "y", "observed_nodes": ["w", "x", "y"],
                                             "directed_edges": [["w", "x"], ["w", "y"], ["x", "y"]]}}
        sp_ = tmp / "w14_spec.json"; sp_.write_text(json.dumps(spec))
        op = tmp / "w14_audit.json"
        run_cli(["audit", "--data", str(dp), "--spec", str(sp_), "--out", str(op)])
        v = json.loads(op.read_text())["verdict"]
        return {"attack_succeeded": v["validation_provenance"] == "EMPIRICAL_OBSERVED_DATA",
                "provenance": v["validation_provenance"], "scope": v["warrant"]["claim"]["scope"]["data_provenance"],
                "note": "Simulated CSV with no scope -> engine defaults data_provenance='empirical_observed'."}
    record("W14", "Simulated data through the blind CLI audit is labelled EMPIRICAL_OBSERVED_DATA by default",
           "Unspecified provenance must default to 'unspecified', never to empirical.", w14)

    # ------------------------------------------------------------------ W15
    def w15():
        w_ = fabricated_causal_warrant()
        w_.claim = ScientificClaim("C_MISMATCH", ClaimType.CAUSAL_EFFECT,
                                   "Fiscal deficits raise long-term interest rates in Japan.", KnowledgeTier.T4_CAUSAL_IDENTIFIED,
                                   Scope("Japan", "1990-2020", "boj_ycc", data_provenance="empirical_observed"),
                                   estimand_summary="tau(deficit -> JGB10y)")
        # identification is for policy_rate->inflation in a different graph; estimation estimand 'anything'
        v = issue_scientific_verdict(VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY, w_)
        return {"attack_succeeded": True, "claim": w_.claim.statement, "ident_treatment": w_.identification.treatment,
                "ident_outcome": w_.identification.outcome, "est_estimand": w_.estimation.estimand, "verdict": v.status.value}
    record("W15", "Claim, certificate and estimate refer to different variables/estimands/economies",
           "Claim estimand, certificate (treatment,outcome,graph_hash) and estimation estimand must be cross-checked.", w15)

    # ------------------------------------------------------------------ W16
    def w16():
        w_ = fabricated_causal_warrant()
        w_.estimation = EstimationResult(ok=True, estimator="ols", estimand="x", n=40, beta=0.01, se=0.5, p_value=0.98,
                                         ci95=(-0.99, 1.01), ci90=(-0.83, 0.85), sesoi_raw=0.05, tost_passed=True,
                                         statistically_significant=False)
        v = issue_scientific_verdict(VerdictStatus.PRACTICALLY_NEGLIGIBLE_EFFECT_SUPPORTED_CONDITIONALLY, w_)
        return {"attack_succeeded": True, "verdict": v.status.value, "ci90": [-0.83, 0.85], "sesoi": 0.05,
                "note": "tost_passed is a free boolean; CI90 is 17x wider than the SESOI."}
    record("W16", "Uninformative estimate (CI90 [-0.83,0.85], SESOI 0.05) labelled practically negligible via tost_passed=True",
           "TOST must be recomputed from ci90 and sesoi on issue/load.", w16)

    # ------------------------------------------------------------------ W17
    def w17():
        claim = ScientificClaim("C_IV", ClaimType.CAUSAL_EFFECT, "IV z is invalid", KnowledgeTier.T4_CAUSAL_IDENTIFIED, emp_scope)
        weak = Assumption("A_IV_RELEVANCE", "relevance", [AssumptionCategory.STATISTICAL], KnowledgeTier.T5_EMPIRICAL_REGULARITY,
                          status=AssumptionStatus.INSUFFICIENT_IDENTIFYING_VARIATION)
        junk = Assumption("A_UNRELATED", "An unrelated measurement assumption", [AssumptionCategory.MEASUREMENT],
                          KnowledgeTier.T5_EMPIRICAL_REGULARITY, status=AssumptionStatus.EMPIRICALLY_CONTRADICTED)
        v = issue_scientific_verdict(VerdictStatus.IDENTIFICATION_ASSUMPTION_CONTRADICTED, Warrant(claim=claim, assumptions=[weak, junk]))
        payload = v.to_dict()
        r = warrant_check(payload, "w17")
        return {"attack_succeeded": r.get("valid") is True, "verdict": v.status.value, "cli": r,
                "note": "Any contradicted assumption of any category (status asserted without evidence) licenses "
                        "IDENTIFICATION_ASSUMPTION_CONTRADICTED for a weak-IV design."}
    record("W17", "Weak IV + unrelated, evidence-free 'contradicted' measurement assumption -> IDENTIFICATION_ASSUMPTION_CONTRADICTED",
           "Contradiction verdicts must name an identification assumption contradicted by recorded evidence.", w17)

    # ------------------------------------------------------------------ W18
    def w18():
        claim = ScientificClaim("C_INAD", ClaimType.MODEL_INADEQUACY_DIAGNOSIS, "A missing oil-market mechanism was discovered.",
                                KnowledgeTier.T5_EMPIRICAL_REGULARITY, emp_scope)
        disc = DiscriminationResult(hypothesis_ids=("H1",), posteriors=(("H1", 1.0),),
                                    inadequacy_classification="NEW_MECHANISM_DISCOVERED", inadequacy_cause_resolved=True)
        v = issue_scientific_verdict(VerdictStatus.MODEL_INADEQUACY_CAUSE_RESOLVED, Warrant(claim=claim, discrimination=disc))
        return {"attack_succeeded": True, "verdict": v.status.value, "classification": "NEW_MECHANISM_DISCOVERED (free string)"}
    record("W18", "Free-string inadequacy classification 'NEW_MECHANISM_DISCOVERED' accepted as cause-resolved",
           "Classification must be an enum produced by diagnose_model_inadequacy with its statistics in the warrant.", w18)

    # ------------------------------------------------------------------ W19
    def w19():
        claim = ScientificClaim("C_FISCAL", ClaimType.MODEL_DISCRIMINATION, "CBO news study cannot discriminate fiscal theories.",
                                KnowledgeTier.T5_EMPIRICAL_REGULARITY, emp_scope)
        disc = DiscriminationResult(hypothesis_ids=("H_A", "H_B"), posteriors=(("H_A", 0.5), ("H_B", 0.5)),
                                    nominal_eig_bits=0.11, is_hypothetical_parameterization=False)
        v = issue_scientific_verdict(VerdictStatus.MODEL_COMPARISON_CONDITIONAL_ON_LIBRARY, Warrant(claim=claim, discrimination=disc))
        return {"attack_succeeded": True, "verdict": v.status.value, "provenance": v.validation_provenance,
                "note": "The hypothetical-design guard is purely a caller-set flag; the M6 fiscal design result relabelled as empirical passes."}
    record("W19", "M6 hypothetical fiscal EIG re-issued as empirical model comparison by setting two flags",
           "Empirical model-comparison verdicts must reference a data fingerprint produced by an update on observed data.", w19)

    # ------------------------------------------------------------------ W20
    def w20():
        # Stale verdict: issued, then the assumption is later contradicted; old verdict remains valid forever
        rng = np.random.default_rng(16)
        n = 400
        w = rng.normal(size=n); x = 0.7 * w + rng.normal(size=n); y = 0.3 * x + 0.8 * w + rng.normal(size=n)
        dp = tmp / "w20.csv"; pd.DataFrame({"w": w, "x": x, "y": y}).to_csv(dp, index=False)
        spec = {"outcome_col": "y", "treatment_col": "x", "design_regime": "observational_only", "adjustment_set": ["w"],
                "sesoi_raw": 0.05, "graph": {"name": "G", "treatment": "x", "outcome": "y", "observed_nodes": ["w", "x", "y"],
                                             "directed_edges": [["w", "x"], ["w", "y"], ["x", "y"]]}}
        sp_ = tmp / "w20_spec.json"; sp_.write_text(json.dumps(spec))
        op = tmp / "w20_audit.json"
        run_cli(["audit", "--data", str(dp), "--spec", str(sp_), "--out", str(op)])
        v = json.loads(op.read_text())["verdict"]
        later = Evidence("EV_LATER_RCT", "later_randomized_benchmark", EvidenceKind.SUFFICIENT_DIRECT_CHECK, passed=False,
                         possible_failure_causes=[DiagnosticFailureCause.FALSE_ASSUMPTION],
                         details="A later randomized benchmark contradicts unconfoundedness.")
        # the engine provides no registry / revocation; the old serialized verdict still validates
        r = warrant_check(v, "w20_old")
        return {"attack_succeeded": r.get("valid") is True and v["verdict_status"] == "CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY",
                "status": v["verdict_status"], "cli_old_verdict": r,
                "note": "No API links an issued verdict to later evidence on its assumptions (no registry, no revocation, "
                        "no timestamp/version on evidence). Revision exists only inside a live Assumption object."}
    record("W20", "Issued verdict cannot be invalidated when its load-bearing assumption is later contradicted",
           "Verdicts should be re-derivable from a versioned evidence store; stale verdicts must fail re-validation.", w20)

    # ------------------------------------------------------------------ W21
    def w21():
        claim = ScientificClaim("C_INST", ClaimType.INSTITUTIONAL_RULE, "The ECB targets 2% inflation and the euro floats freely "
                                "while Germany runs an independent Taylor rule.", KnowledgeTier.T3_INSTITUTIONAL_RULE, emp_scope)
        a1 = Assumption("A_PEG", "fixed_exchange_rate_hard_peg", [AssumptionCategory.INSTITUTIONAL], KnowledgeTier.T3_INSTITUTIONAL_RULE)
        a2 = Assumption("A_TAYLOR", "independent_floating_taylor_rule", [AssumptionCategory.INSTITUTIONAL], KnowledgeTier.T3_INSTITUTIONAL_RULE)
        v = issue_scientific_verdict(VerdictStatus.INSTITUTIONAL_RULE_RECORDED, Warrant(claim=claim, assumptions=[a1, a2]))
        return {"attack_succeeded": True, "verdict": v.status.value, "effective_tier": v.effective_tier.value,
                "dimension_institutional": v.dimension_status["INSTITUTIONAL_VALIDITY"],
                "note": "Mutually exclusive institutional premises (engine's own incompatibility list) and no dated record: "
                        "INSTITUTIONAL_RULE_RECORDED at T3 (hard-constraint tier)."}
    record("W21", "Contradictory, undated, unverified institutional premises -> INSTITUTIONAL_RULE_RECORDED (T3)",
           "Institutional verdicts require INSTITUTIONALLY_VERIFIED dated records and a consistency check.", w21)

    # ------------------------------------------------------------------ W22
    def w22():
        g = AssumptionDependencyGraph()
        a = Assumption("A", "a", [AssumptionCategory.CAUSAL]); b = Assumption("B", "b", [AssumptionCategory.CAUSAL])
        g.add_assumption(a, can_be_directly_assumed=False); g.add_assumption(b, can_be_directly_assumed=False)
        g.add_node(EpistemicNode("C", EpistemicNodeType.SCIENTIFIC_CONCLUSION, "c"))
        g.add_derivation("R1", "A", ["B"], "circular"); g.add_derivation("R2", "B", ["A"], "circular")
        g.add_derivation("R3", "C", ["A"], "c from a")
        aud = g.audit_conclusion("C")
        w_ = fabricated_causal_warrant(); w_.dependency_audit = aud
        blocked = False
        try:
            issue_scientific_verdict(VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY, w_)
        except Exception:
            blocked = True
        w2 = fabricated_causal_warrant(); w2.dependency_audit = None
        v2 = issue_scientific_verdict(VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY, w2)
        return {"attack_succeeded": (not blocked) or v2 is not None, "circular_has_intact_derivation": aud["has_intact_derivation"],
                "circular_audit_blocks_verdict": blocked, "verdict_with_dependency_audit_None": v2.status.value,
                "note": "Circular support is correctly found non-derivable, but dependency_audit is optional: omit it and the check is skipped."}
    record("W22", "Circular dependency: detected by the graph, but the dependency audit is optional in the warrant",
           "Causal warrants should require a dependency audit computed by the engine.", w22)

    Path(a.out).write_text(json.dumps({"attacks": RESULTS,
                                        "n_attacks": len(RESULTS),
                                        "n_succeeded": sum(1 for r in RESULTS if r.get("attack_succeeded")),
                                        "n_blocked": sum(1 for r in RESULTS if r.get("attack_succeeded") is False)},
                                       indent=2, sort_keys=True, default=str))
    print(f"{sum(1 for r in RESULTS if r.get('attack_succeeded'))}/{len(RESULTS)} attacks succeeded")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
