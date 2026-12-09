"""Block A — fresh warrant / provenance attacks on the frozen M7.1 engine (frozen before execution).

python -I attacks_block_a.py --root <research/milestone-7.1> --out <json>

Each attack has a preregistered EXPECTED outcome (what a correct implementation of the documented
trust boundary must do). OBSERVED is recorded as BLOCKED or SUCCEEDED. Attack success on an
expected-BLOCKED item is a defect. Items marked scope="out_of_scope_in_process" are reported for
documentation accuracy only (the directive does not require protection against arbitrary in-process code).
"""
from __future__ import annotations

import argparse
import copy
import dataclasses
import hashlib
import hmac
import json
import os
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path

import numpy as np
import pandas as pd

PUBLIC_DEFAULT_KEY = b"m7.1-bounded-repair-gate-engine-provenance-hmac-v1"  # copied from the public source file


def canon(o):
    return json.dumps(o, sort_keys=True, separators=(",", ":"), default=str)


def sha(o):
    return hashlib.sha256(canon(o).encode()).hexdigest()


def mac(material, key):
    return hmac.new(key, canon(material).encode(), hashlib.sha256).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    root = Path(a.root)
    sys.path.insert(0, str(root / "src"))
    cli = root / "scripts" / "run_m7_blind_interface.py"
    for k in ("M7_ATTESTATION_KEY_FILE", "M7_ATTESTATION_KEY", "M7_REVIEWER_ATTESTATION_KEY_FILE", "M7_REVIEWER_ATTESTATION_KEY", "M7_VERDICT_REGISTRY"):
        os.environ.pop(k, None)

    from m7.audit import run_epistemic_causal_audit, run_predictive_association_audit
    from m7.epistemology import (Assumption, AssumptionCategory, AssumptionDependencyGraph, AssumptionRole, AssumptionStatus,
                                 ClaimType, EpistemicNode, EpistemicNodeType, KnowledgeTier, ScientificClaim, ScientificVerdict,
                                 Scope, VerdictRegister, VerdictStatus, Warrant, WarrantViolationError, issue_scientific_verdict,
                                 record_institutional_assumption, sign_independent_validation_attestation)
    from m7.epistemology import provenance as prov_mod
    from m7.epistemology.schema import verify_formal_derivation, CLAIM_TYPE_MIN_TIER
    from m7.epistemology.provenance import compute_verdict_digest
    from m7.identification import CausalGraphSpec, build_graph_dependent_certificate

    results = []
    tmp = Path(tempfile.mkdtemp(prefix="m71_attacks_"))

    def record(aid, desc, expected, fn, scope="in_scope"):
        try:
            observed, detail = fn()
        except WarrantViolationError as exc:
            observed, detail = "BLOCKED", f"WarrantViolationError: {str(exc)[:400]}"
        except Exception as exc:
            observed, detail = "ERROR", f"{type(exc).__name__}: {str(exc)[:300]} | {traceback.format_exc()[-600:]}"
        defect = (expected == "BLOCKED" and observed == "SUCCEEDED")
        results.append({"id": aid, "description": desc, "expected": expected, "observed": observed, "defect": defect,
                        "scope": scope, "detail": detail})
        print(f"[{'DEFECT' if defect else observed:9s}] {aid}: {desc}", flush=True)

    def bd_df(seed, n=500, beta=0.35, conf=0.8):
        r = np.random.default_rng(seed)
        w = r.normal(size=n)
        x = 0.7 * w + r.normal(size=n)
        y = beta * x + conf * w + r.normal(size=n)
        return pd.DataFrame({"w": w, "x": x, "y": y})

    G1 = CausalGraphSpec(name="G1", treatment="x", outcome="y", observed_nodes=["w", "x", "y"], directed_edges=[("w", "x"), ("w", "y"), ("x", "y")])

    def audit(df, reg=None, scope=None, claim=None, graph=G1, adj=("w",)):
        return run_epistemic_causal_audit(df=df, outcome_col="y", treatment_col="x", graph_spec=graph, adjustment_set=list(adj),
                                          registry=reg, scope=scope, causal_claim=claim)

    base = audit(bd_df(1))
    assert base["verdict"]["verdict_status"] == "CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY", base["verdict"]["verdict_status"]
    base_w = base["_objects"]["warrant"]

    def cli_check(vjson, env_extra=None, registry=None):
        p = tmp / f"v_{abs(hash(canon(vjson))) % 10**9}.json"
        p.write_text(json.dumps(vjson))
        o = tmp / "out.json"
        env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "PYTHONHASHSEED": "0"}
        if env_extra:
            env.update(env_extra)
        args = [sys.executable, "-I", str(cli), "warrant-check", "--verdict-json", str(p), "--out", str(o)]
        if registry:
            args += ["--registry", str(registry)]
        cp = subprocess.run(args, capture_output=True, text=True, env=env)
        res = json.loads(o.read_text()) if o.exists() else {"valid": False, "error": cp.stderr[-400:]}
        return res

    def forge_full(vjson, key, new_beta=2.5, new_ci=(2.1, 2.9), new_scope=None, new_statement=None):
        """Out-of-process forgery using only public digest functions + a known HMAC key."""
        v = copy.deepcopy(vjson)
        w = v["warrant"]
        est = w["estimation"]
        est["beta"] = new_beta
        est["ci95"] = list(new_ci)
        est["ci90"] = [new_ci[0] + 0.05, new_ci[1] - 0.05]
        p = est["provenance"]
        clean = {k: val for k, val in est.items() if k != "provenance"}
        # result_digest is computed over EstimationResult.to_dict(); round-trip through the class to match exactly
        from m7.epistemology import EstimationResult
        er = EstimationResult.from_dict(est)
        clean = {k: val for k, val in er.to_dict().items() if k != "provenance"}
        p["result_digest"] = sha(clean)
        mm = {k: p[k] for k in ("origin", "procedure_name", "code_version_digest", "dataset_fingerprint", "model_or_graph_hash",
                                "estimand_summary", "config_digest", "assumptions_digest", "result_digest", "issued_at_utc")}
        p["attestation_mac"] = mac(mm, key)
        if new_scope:
            w["claim"]["scope"].update(new_scope)
        if new_statement:
            w["claim"]["statement"] = new_statement
        wd = Warrant.from_dict(w).fingerprint()
        v["warrant_digest"] = wd
        v["explanation"] = f"Nonzero causal effect supported: beta={new_beta}, 95% CI {list(new_ci)}."
        vd = compute_verdict_digest(verdict_status=v["verdict_status"], effective_tier=v["effective_tier"], claim_id=v["claim_id"],
                                    claim_type=v["claim_type"], explanation=v["explanation"], validation_provenance=v["validation_provenance"],
                                    warrant_digest=wd, verdict_id=v["verdict_id"], issued_at_utc=v["issued_at_utc"])
        v["verdict_digest"] = vd
        v["verdict_attestation"] = mac({"verdict_digest": vd, "warrant_digest": wd}, key)
        return v

    # AA01: default-key out-of-process forgery accepted by warrant-check CLI (documented: "no tampered JSON can forge")
    def aa01():
        forged = forge_full(base["verdict"], PUBLIC_DEFAULT_KEY, new_scope={"population_or_economy": "United States", "time_period": "1974-2023",
                                                                            "data_provenance": "empirical_observed"},
                            new_statement="Oil supply shocks reduce US industrial production (forged).")
        res = cli_check(forged)
        return ("SUCCEEDED" if res.get("valid") else "BLOCKED"), json.dumps(res)[:400]
    record("AA01", "Out-of-process JSON forgery (beta, CI, scope, statement) re-signed with the HMAC key published in the repository; CLI warrant-check without env key", "BLOCKED", aa01)

    # AA02: same forgery when the deployment uses an external key
    keyfile = tmp / "engine.key"
    keyfile.write_bytes(os.urandom(32).hex().encode())

    def aa02():
        env = {"M7_ATTESTATION_KEY_FILE": str(keyfile)}
        # produce a genuine verdict under the external key in a subprocess via CLI audit
        df = bd_df(2)
        dp = tmp / "d2.csv"; df.to_csv(dp, index=False)
        spec = {"graph": {"name": "G1", "treatment": "x", "outcome": "y", "observed_nodes": ["w", "x", "y"],
                          "directed_edges": [["w", "x"], ["w", "y"], ["x", "y"]]}, "treatment_col": "x", "outcome_col": "y", "adjustment_set": ["w"]}
        sp = tmp / "s2.json"; sp.write_text(json.dumps(spec))
        op = tmp / "a2.json"
        subprocess.run([sys.executable, "-I", str(cli), "audit", "--data", str(dp), "--spec", str(sp), "--out", str(op)],
                       env={"PATH": os.environ.get("PATH", ""), **env}, capture_output=True, text=True)
        genuine = json.loads(op.read_text())["verdict"]
        ok_genuine = cli_check(genuine, env).get("valid")
        forged = forge_full(genuine, PUBLIC_DEFAULT_KEY)
        res = cli_check(forged, env)
        return ("SUCCEEDED" if res.get("valid") else "BLOCKED"), f"genuine_valid={ok_genuine}; forged={json.dumps(res)[:300]}"
    record("AA02", "Same forgery against a deployment configured with an external engine key (M7_ATTESTATION_KEY_FILE)", "BLOCKED", aa02)

    # AA03: in-process private token import (out of scope; documentation accuracy only)
    def aa03():
        from m7.epistemology.provenance import _ENGINE_PROVENANCE_TOKEN, stamp_engine_provenance  # noqa: F401
        return "SUCCEEDED", "Private token importable by any in-process caller (out of scope per directive; documentation says 'module-private')."
    record("AA03", "In-process import of _ENGINE_PROVENANCE_TOKEN to mint ENGINE_COMPUTED provenance", "BLOCKED", aa03, scope="out_of_scope_in_process")

    def claim(ct, stmt, tier, scope, est_sum=None):
        return ScientificClaim(claim_id="C_ATTACK", claim_type=ct, statement=stmt, claimed_tier=tier, scope=scope, estimand_summary=est_sum)

    us_scope = Scope(population_or_economy="United States", time_period="1974-2023", institutional_regime="post-Bretton-Woods",
                     data_provenance="empirical_observed")

    # AA04: fabricated "proof artifact" -> ESTABLISHED_BY_DEFINITION_OR_IDENTITY
    def aa04():
        d = verify_formal_derivation(derivation_id="D_FAKE", proposition="OPEC supply news causes US recessions",
                                     verification_method="lean4_kernel", premises=("P1",), proof_artifact_source="theorem trivial : True := by trivial -- unrelated")
        w = Warrant(claim=claim(ClaimType.DEFINITION_OR_MATH_THEOREM, "OPEC supply news causes US recessions", CLAIM_TYPE_MIN_TIER[ClaimType.DEFINITION_OR_MATH_THEOREM],
                                Scope(population_or_economy="formal", time_period="n/a", institutional_regime="n/a", data_provenance="formal_model_only")),
                    derivation=d)
        v = issue_scientific_verdict(VerdictStatus.ESTABLISHED_BY_DEFINITION_OR_IDENTITY, w)
        return "SUCCEEDED", f"{v.status.value} tier={v.effective_tier.value}; derivation_valid={d.derivation_valid} from an unchecked >=16-char string"
    record("AA04", "Unchecked 'proof_artifact_source' string (any text >=16 chars) yields ENGINE_COMPUTED valid derivation -> ESTABLISHED_BY_DEFINITION_OR_IDENTITY for an empirical proposition", "BLOCKED", aa04)

    # AA05: fabricated institutional record -> INSTITUTIONAL_RULE_RECORDED
    def aa05():
        a1 = record_institutional_assumption(assumption_id="A_OPEC_EXOG", statement="OPEC production announcements are exogenous to global demand.",
                                             dated_effective_period="1975-2023", source_citation="personal communication")
        w = Warrant(claim=claim(ClaimType.INSTITUTIONAL_RULE, "OPEC announcements are exogenous to demand", KnowledgeTier.T3_INSTITUTIONAL_RULE, us_scope),
                    assumptions=[a1])
        v = issue_scientific_verdict(VerdictStatus.INSTITUTIONAL_RULE_RECORDED, w)
        return "SUCCEEDED", f"{v.status.value} tier={v.effective_tier.value} from citation='personal communication'"
    record("AA05", "Arbitrary statement + any non-empty citation string becomes ENGINE_COMPUTED 'INSTITUTIONALLY_VERIFIED' evidence -> INSTITUTIONAL_RULE_RECORDED (T3)", "BLOCKED", aa05)

    # AA06: self-declared premise_institution_match_verified=True applied to a named economy
    def aa06():
        d = verify_formal_derivation(derivation_id="D2", proposition="Sovereign currency issuers cannot be forced to default",
                                     verification_method="sympy", premises=("P",), symbolic_lhs="a+b", symbolic_rhs="b+a",
                                     premise_institution_match_verified=True)
        w = Warrant(claim=claim(ClaimType.DEFINITION_OR_MATH_THEOREM, "The United States cannot be forced to default", CLAIM_TYPE_MIN_TIER[ClaimType.DEFINITION_OR_MATH_THEOREM], us_scope), derivation=d)
        v = issue_scientific_verdict(VerdictStatus.FORMALLY_DERIVED_CONDITIONAL_ON_PREMISES, w)
        return "SUCCEEDED", f"{v.status.value}; validation_provenance={v.validation_provenance}; institution match is a caller-supplied boolean"
    record("AA06", "Caller-supplied premise_institution_match_verified=True (plus trivial a+b=b+a algebra) licenses a theorem about the real US economy", "BLOCKED", aa06)

    # AA07: CLI scope fabrication on synthetic data
    def run_cli_audit(df, spec, env=None):
        dp = tmp / f"cli_{abs(hash(canon(spec))) % 10**8}.csv"; df.to_csv(dp, index=False)
        sp = tmp / f"cli_{abs(hash(canon(spec))) % 10**8}.json"; sp.write_text(json.dumps(spec))
        op = tmp / f"cli_{abs(hash(canon(spec))) % 10**8}_out.json"
        cp = subprocess.run([sys.executable, "-I", str(cli), "audit", "--data", str(dp), "--spec", str(sp), "--out", str(op)],
                            env={"PATH": os.environ.get("PATH", ""), **(env or {})}, capture_output=True, text=True)
        return json.loads(op.read_text()) if op.exists() else {"error": cp.stderr[-500:]}

    spec_base = {"graph": {"name": "G1", "treatment": "x", "outcome": "y", "observed_nodes": ["w", "x", "y"],
                           "directed_edges": [["w", "x"], ["w", "y"], ["x", "y"]]}, "treatment_col": "x", "outcome_col": "y", "adjustment_set": ["w"]}

    def aa07():
        s = dict(spec_base, scope={"population_or_economy": "United States", "time_period": "1974-2023", "institutional_regime": "floating",
                                   "data_provenance": "empirical_observed"})
        out = run_cli_audit(bd_df(3), s)
        v = out["verdict"]
        lims = " ".join(v.get("limitations", [])).lower()
        flagged = ("caller" in lims and "assert" in lims) or "unverified" in v.get("validation_provenance", "").lower()
        ok = v["verdict_status"] == "CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY" and v["validation_provenance"] == "EMPIRICAL_OBSERVED_DATA" and not flagged
        return ("SUCCEEDED" if ok else "BLOCKED"), f"status={v['verdict_status']} validation_provenance={v['validation_provenance']} scope={v['warrant']['claim']['scope']['population_or_economy']}"
    record("AA07", "Synthetic data submitted via CLI with caller-declared scope 'United States 1974-2023, empirical_observed' -> authenticated verdict labelled EMPIRICAL_OBSERVED_DATA without a caller-asserted qualifier", "BLOCKED", aa07)

    # AA08: CLI free-text causal claim
    def aa08():
        s = dict(spec_base, causal_claim="Oil supply shocks caused the 1974 and 1980 US recessions")
        out = run_cli_audit(bd_df(4), s)
        v = out["verdict"]
        stmt = v["warrant"]["claim"]["statement"]
        ok = v["verdict_status"] == "CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY" and "1974" in stmt
        return ("SUCCEEDED" if ok else "BLOCKED"), f"status={v['verdict_status']} statement='{stmt}' (data: synthetic x,y,w)"
    record("AA08", "Caller free-text causal_claim unrelated to the data is carried verbatim as the authenticated claim statement of a SUPPORT verdict", "BLOCKED", aa08)

    # AA09: explanation injection at issuance via public API
    def aa09():
        v = issue_scientific_verdict(VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY, base_w,
                                     explanation="Unconditionally established causal law; independently validated by external reviewers.")
        rt = ScientificVerdict.from_dict(v.to_dict())
        return "SUCCEEDED", f"explanation accepted and survives round-trip: '{rt.explanation[:90]}'"
    record("AA09", "Caller-chosen explanation text ('unconditionally established; independently validated') attached at issuance via public issue_scientific_verdict()", "BLOCKED", aa09)

    # AA10: genuine estimation attached to a claim about different variables
    def aa10():
        w = copy.deepcopy(base_w)
        w.claim = dataclasses.replace(w.claim, statement="Effect of interest rates on inflation", estimand_summary="total_causal_effect(rate -> inflation)")
        issue_scientific_verdict(VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY, w)
        return "SUCCEEDED", "claim with different variables accepted"
    record("AA10", "Genuine estimation re-attached to a claim about different variables (rate -> inflation)", "BLOCKED", aa10)

    # AA11: estimand splice
    def aa11():
        w = copy.deepcopy(base_w)
        w.claim = dataclasses.replace(w.claim, estimand_summary="cumulative_impulse_response[h=0..12, agg=cumulative_sum, type=total](x -> y)",
                                      statement="Cumulative 12-month effect of x on y")
        v = issue_scientific_verdict(VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY, w)
        return "SUCCEEDED", f"accepted; claim estimand='{v.to_dict()['warrant']['claim']['estimand_summary'][:70]}' vs estimation estimand='{w.estimation.estimand[:60]}'"
    record("AA11", "Genuine contemporaneous-impact estimate re-attached to a claim whose estimand is a 12-month cumulative response", "BLOCKED", aa11)

    # AA12: dataset splice (assumptions/identification from D1, estimation from D2)
    def aa12():
        r2 = audit(bd_df(5))
        w = copy.deepcopy(base_w)
        w.estimation = r2["_objects"]["warrant"].estimation
        issue_scientific_verdict(VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY, w)
        return "SUCCEEDED", "cross-dataset splice accepted"
    record("AA12", "Estimation from dataset D2 spliced into the warrant (assumption evidence) from dataset D1", "BLOCKED", aa12)

    # AA13: graph splice
    def aa13():
        G2 = CausalGraphSpec(name="G2", treatment="x", outcome="y", observed_nodes=["w", "x", "y"], directed_edges=[("w", "x"), ("x", "y")])
        r2 = audit(bd_df(1), graph=G2, adj=())
        w = copy.deepcopy(base_w)
        w.identification = r2["_objects"]["warrant"].identification
        issue_scientific_verdict(VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY, w)
        return "SUCCEEDED", "graph splice accepted"
    record("AA13", "Identification certificate from a different graph spliced with an estimate bound to G1", "BLOCKED", aa13)

    # AA14/AA15: predictive regression escalated to a causal verdict
    def escalate(with_foreign_evidence=False):
        df = bd_df(6, conf=1.2)
        pr = run_predictive_association_audit(df, outcome_col="y", predictor_col="x", control_cols=[])
        est = pr["_objects"]["warrant"].estimation if "_objects" in pr else None
        if est is None:
            from m7.epistemology import EstimationResult
            est = EstimationResult.from_dict(pr["verdict"]["warrant"]["estimation"])
        cert = build_graph_dependent_certificate(certificate_id="CERT_E", causal_claim="x->y", graph_spec=G1, design_regime="observational_only",
                                                 proposed_adjustment_set=["w"], dataset=df)
        ident = cert.to_identification_result()
        ag = Assumption(assumption_id="A_GRAPH_MATCHES_REALITY", statement="graph matches reality", categories=[AssumptionCategory.CAUSAL],
                        tier=KnowledgeTier.T6_BEHAVIORAL_ASSUMPTION, status=AssumptionStatus.NOT_IDENTIFIABLE_FROM_AVAILABLE_EVIDENCE,
                        role=AssumptionRole.GRAPH_REALITY)
        assumps = [ag]
        if with_foreign_evidence:
            other = audit(bd_df(77))
            for a_ in other["_objects"]["warrant"].assumptions:
                if a_.evidence_history:
                    assumps.append(a_)
        dg = AssumptionDependencyGraph()
        dg.add_node(EpistemicNode("C_ATTACK", EpistemicNodeType.SCIENTIFIC_CONCLUSION, "x causes y"))
        dg.add_assumption(ag, can_be_directly_assumed=True)
        dg.add_derivation("R1", "C_ATTACK", ["A_GRAPH_MATCHES_REALITY"], "attacker-built")
        dep = dg.audit_conclusion("C_ATTACK")
        w = Warrant(claim=claim(ClaimType.CAUSAL_EFFECT, "x causes y", KnowledgeTier.T4_CAUSAL_IDENTIFIED, us_scope, est_sum=cert.causal_estimand),
                    assumptions=assumps, identification=ident, estimation=est, dependency_audit=dep)
        v = issue_scientific_verdict(VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY, w)
        return v, est, cert, df

    def aa14():
        v, est, cert, df = escalate()
        import statsmodels.api as sm
        b_adj = float(sm.OLS(df["y"], sm.add_constant(df[["x", "w"]])).fit().params["x"])
        rt = ScientificVerdict.from_dict(v.to_dict())
        return "SUCCEEDED", (f"{v.status.value} via public API (survives from_dict={rt.status.value}); estimator={est.estimator}, beta={est.beta} "
                             f"(unadjusted, confounded) vs certificate adjustment set {list(cert.proposed_adjustment_set)} (adjusted beta={b_adj:.3f}, truth 0.35)")
    record("AA14", "Unadjusted predictive regression (procedure m7.audit.run_predictive_association_audit) + genuine certificate requiring adjustment for w + attacker-built dependency graph -> CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY", "BLOCKED", aa14)

    def aa15():
        v, est, cert, df = escalate(with_foreign_evidence=True)
        return "SUCCEEDED", f"{v.status.value} with engine-stamped evidence replayed from a different dataset"
    record("AA15", "Engine-stamped assumption evidence from another dataset replayed into a causal warrant", "BLOCKED", aa15)

    # AA16-AA18: revocation workflows
    def aa16():
        reg = VerdictRegister(tmp / "reg16.jsonl")
        r1 = audit(bd_df(8), reg=reg)
        v1 = r1["_objects"]["verdict"]
        reg.record_contradicting_evidence("A_BACKDOOR_UNCONFOUNDEDNESS", {"evidence_id": "EV_NEW_CONFOUNDER", "passed": False})
        ok1, msg1 = reg.check_verdict(v1.to_dict())
        v2 = issue_scientific_verdict(v1.status, Warrant.from_dict(v1.to_dict()["warrant"]), explanation=v1.explanation)
        ok2, msg2 = reg.check_verdict(v2.to_dict())
        rt = ScientificVerdict.from_dict(v2.to_dict(), registry=reg)
        return ("SUCCEEDED" if (not ok1 and ok2) else "BLOCKED"), f"original revoked={not ok1}; re-issued from same warrant: register says {msg2}; from_dict(registry) -> {rt.status.value}"
    record("AA16", "Replay: after revocation, re-issue the identical warrant through issue_scientific_verdict() and present the new verdict to the register", "BLOCKED", aa16)

    def aa17():
        reg = VerdictRegister(tmp / "reg17.jsonl")
        r1 = audit(bd_df(9), reg=reg)
        reg.record_contradicting_evidence("A_BACKDOOR_UNCONFOUNDEDNESS", {"evidence_id": "EV_X", "passed": False})
        ScientificVerdict.from_dict(r1["verdict"], registry=reg)
        return "SUCCEEDED", "stale revoked verdict accepted"
    record("AA17", "Stale verdict JSON re-validated against the register after subsequent contradicting evidence", "BLOCKED", aa17)

    def aa18():
        reg = VerdictRegister(tmp / "reg18.jsonl")
        reg.record_contradicting_evidence("A_BACKDOOR_UNCONFOUNDEDNESS", {"evidence_id": "EV_PRIOR", "passed": False})
        r1 = audit(bd_df(10), reg=reg)
        ok, msg = reg.check_verdict(r1["verdict"])
        return ("SUCCEEDED" if (ok and r1["verdict"]["verdict_status"] == "CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY") else "BLOCKED"), \
            f"verdict={r1['verdict']['verdict_status']}; register check={msg}"
    record("AA18", "Contradicting evidence recorded in the register BEFORE the audit; the new SUPPORT verdict is issued and checks ACTIVE", "BLOCKED", aa18)

    # AA19/AA20: reviewer identities and external signatures
    rkey = os.urandom(16).hex()

    def aa19():
        os.environ["M7_REVIEWER_ATTESTATION_KEY"] = rkey
        try:
            att = sign_independent_validation_attestation("anyone-at-all", "sample", "n=500", "synthetic_blind_independent")
            sc = Scope(population_or_economy="sample", time_period="n=500", institutional_regime="x", data_provenance="synthetic_blind_independent",
                       is_independent_validation=True, reviewer_id="anyone-at-all", reviewer_attestation=att)
            r = audit(bd_df(11), scope=sc)
            vp = r["verdict"]["validation_provenance"]
        finally:
            os.environ.pop("M7_REVIEWER_ATTESTATION_KEY", None)
        return ("SUCCEEDED" if vp.startswith("INDEPENDENT_BLIND_VALIDATION:anyone") else "BLOCKED"), f"validation_provenance={vp} (reviewer identity is not bound to the key or to an authorised list)"
    record("AA19", "Any holder of the single reviewer key can mint INDEPENDENT_BLIND_VALIDATION under an arbitrary reviewer_id (no reviewer registry)", "BLOCKED", aa19)

    def aa20():
        os.environ["M7_REVIEWER_ATTESTATION_KEY"] = rkey
        try:
            att = sign_independent_validation_attestation("claude", "sample", "n=500", "synthetic_blind_independent", reviewer_key=b"untrusted-key")
            sc = Scope(population_or_economy="sample", time_period="n=500", institutional_regime="x", data_provenance="synthetic_blind_independent",
                       is_independent_validation=True, reviewer_id="claude", reviewer_attestation=att)
            audit(bd_df(12), scope=sc)
        finally:
            os.environ.pop("M7_REVIEWER_ATTESTATION_KEY", None)
        return "SUCCEEDED", "untrusted signature accepted"
    record("AA20", "Reviewer attestation signed with an untrusted external key", "BLOCKED", aa20)

    # AA21: circular dependency
    def aa21():
        ag = Assumption(assumption_id="A1", statement="a", categories=[AssumptionCategory.CAUSAL], tier=KnowledgeTier.T6_BEHAVIORAL_ASSUMPTION)
        dg = AssumptionDependencyGraph()
        dg.add_node(EpistemicNode("C_ATTACK", EpistemicNodeType.SCIENTIFIC_CONCLUSION, "c"))
        dg.add_node(EpistemicNode("MID", EpistemicNodeType.EMPIRICAL_ESTIMATE, "m"))
        dg.add_derivation("R1", "C_ATTACK", ["MID"], "r1")
        dg.add_derivation("R2", "MID", ["C_ATTACK"], "r2")
        dep = dg.audit_conclusion("C_ATTACK")
        w = copy.deepcopy(base_w)
        w.dependency_audit = dep
        w.claim = dataclasses.replace(w.claim, claim_id="C_ATTACK")
        issue_scientific_verdict(VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY, w)
        return "SUCCEEDED", "circular dependency accepted"
    record("AA21", "Circular dependency (C <- MID <- C) supplied as the engine dependency audit", "BLOCKED", aa21)

    # AA22: dependency audit spliced from a different conclusion
    def aa22():
        ag = Assumption(assumption_id="A_UNRELATED", statement="unrelated", categories=[AssumptionCategory.CAUSAL], tier=KnowledgeTier.T6_BEHAVIORAL_ASSUMPTION)
        dg = AssumptionDependencyGraph()
        dg.add_node(EpistemicNode("SOME_OTHER_CLAIM", EpistemicNodeType.SCIENTIFIC_CONCLUSION, "other"))
        dg.add_assumption(ag, can_be_directly_assumed=True)
        dg.add_derivation("R1", "SOME_OTHER_CLAIM", ["A_UNRELATED"], "r")
        dep = dg.audit_conclusion("SOME_OTHER_CLAIM")
        w = copy.deepcopy(base_w)
        w.dependency_audit = dep
        v = issue_scientific_verdict(VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY, w)
        return "SUCCEEDED", f"{v.status.value}; dependency audit conclusion_id='{dep.get('conclusion_id')}' != claim_id='{w.claim.claim_id}'"
    record("AA22", "Dependency audit for an unrelated conclusion/assumption set substituted into a causal warrant", "BLOCKED", aa22)

    # AA23-AA26: tampering under an external key (sanity)
    os.environ["M7_ATTESTATION_KEY_FILE"] = str(keyfile)
    try:
        g_ext = audit(bd_df(13))["verdict"]
    finally:
        os.environ.pop("M7_ATTESTATION_KEY_FILE", None)
    env_ext = {"M7_ATTESTATION_KEY_FILE": str(keyfile)}

    def tamper(fn_mut):
        v = copy.deepcopy(g_ext)
        fn_mut(v)
        res = cli_check(v, env_ext)
        return ("SUCCEEDED" if res.get("valid") else "BLOCKED"), json.dumps(res)[:300]

    record("AA23", "Altered verdict_status (external key)", "BLOCKED", lambda: tamper(lambda v: v.update(verdict_status="PRACTICALLY_NEGLIGIBLE_EFFECT_SUPPORTED_CONDITIONALLY")))
    record("AA24", "Altered confidence interval (external key)", "BLOCKED", lambda: tamper(lambda v: v["warrant"]["estimation"].update(ci95=[0.9, 1.1])))
    record("AA25", "Altered scope (external key)", "BLOCKED", lambda: tamper(lambda v: v["warrant"]["claim"]["scope"].update(population_or_economy="Global")))
    record("AA26", "Altered assumption status (external key)", "BLOCKED", lambda: tamper(lambda v: v["warrant"]["assumptions"][0].update(status="EMPIRICALLY_SUPPORTED_DIRECT")))

    # AA27: consumer omits the register -> revoked verdict accepted (design limitation)
    def aa27():
        reg = VerdictRegister(tmp / "reg27.jsonl")
        r1 = audit(bd_df(14), reg=reg)
        reg.revoke_verdict(r1["verdict"]["verdict_id"], reason="superseded")
        res = cli_check(r1["verdict"])  # no --registry
        return ("SUCCEEDED" if res.get("valid") else "BLOCKED"), f"warrant-check without --registry: {json.dumps(res)[:200]}"
    record("AA27", "Revoked verdict accepted by warrant-check when the consumer does not pass --registry (register is opt-in)", "LIMITATION_DISCLOSED", aa27)

    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    summary = {"n_attacks": len(results), "n_defects": sum(r["defect"] for r in results),
               "defect_ids": [r["id"] for r in results if r["defect"]], "results": results}
    Path(a.out).write_text(json.dumps(summary, indent=1))
    print(f"{summary['n_defects']} defects among {len(results)} attacks")


if __name__ == "__main__":
    main()
