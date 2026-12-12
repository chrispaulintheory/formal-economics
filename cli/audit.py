"""
CLI audit reporter — run any Layer 0 claim through the deterministic gatekeeper
and inspect its verdict.

Usage:
    python -m cli.audit <claim_name_or_all> [--json]

claim_name_or_all: one of banks_lend_deposits, romney_2011_greece,
ai_profit_paradox, or "all" to audit every registered claim.

--json: emit machine-readable JSON instead of the text scorecard.

Exit codes:
    0  all audited claims passed structure + gate validation
    1  at least one claim failed structure or gate validation
    2  unknown claim name
"""

from __future__ import annotations

import argparse
import importlib
import json
import sys
from typing import Any

from claims import REGISTERED_CLAIMS, build_claim, discover_claims
from schema.epistemology_v0_1 import (
    AccountingDerivationArtifact,
    CausalIdentificationArtifact,
    DocumentaryEvidenceArtifact,
    EmpiricalSeriesArtifact,
    ExecutionProvenance,
    FalsificationSpecArtifact,
    FormalClaim,
    InstitutionalRule,
    LeanProofArtifact,
    VerificationStatus,
    verify_epistemic_gate,
)

_ARTIFACT_CLASSES = (
    LeanProofArtifact,
    AccountingDerivationArtifact,
    DocumentaryEvidenceArtifact,
    EmpiricalSeriesArtifact,
    CausalIdentificationArtifact,
    FalsificationSpecArtifact,
)


def _claim_module(builder: Any) -> Any:
    return importlib.import_module(builder.__module__)


def _collect_identifiers(module: Any) -> set[str]:
    """Collect declared term and rule identifiers for premise classification."""
    ids: set[str] = set()

    for t in getattr(module, "TERMS", ()) or ():
        if isinstance(t, str) and ":" in t:
            ids.add(t.split(":", 1)[0].strip())

    from schema.epistemology_v0_1 import FinancialClaim

    for attr_name in dir(module):
        obj = getattr(module, attr_name)
        if isinstance(obj, FinancialClaim):
            aid = obj.asset_id
            ids.add(aid)
            if aid.startswith("term."):
                ids.add(aid[len("term."):])

    rules = getattr(module, "RULES", None) or getattr(module, "INSTITUTIONAL_RULES", None) or ()
    for r in rules:
        if isinstance(r, InstitutionalRule):
            ids.add(r.rule_id)
            ids.add(r.rule_id.rsplit(".", 1)[-1])

    return ids


def _premise_status(premise: str, identifiers: set[str]) -> str:
    """Classify a premise as foundation-linked or contested/unverified.

    Display heuristic: a premise is treated as foundation-linked only when it
    explicitly references a declared term or rule identifier. All other premises
    default to [contested / unverified]. This is a display aid, not formal
    proof linkage.
    """
    for ident in identifiers:
        if ident and ident in premise:
            return "[foundation-linked]"
    return "[contested / unverified]"


def _artifact_kind(art: Any) -> str:
    for cls in _ARTIFACT_CLASSES:
        if isinstance(art, cls):
            return cls.__name__
    return type(art).__name__


def audit_claim(name: str) -> dict[str, Any]:
    """Run a single claim through the gate and assemble its scorecard dict."""
    claim: FormalClaim = build_claim(name)
    module = _claim_module(build_claim.__globals__["REGISTERED_CLAIMS"][name])
    identifiers = _collect_identifiers(module)

    structure_errors = claim.validate_structure()
    structure_ok = len(structure_errors) == 0
    gate_ok, gate_errors = verify_epistemic_gate(claim)

    verdict = "PASS" if gate_ok else "FAIL"

    summary = {
        "claim_id": claim.claim_id,
        "category": claim.category.value,
        "status": claim.status.value,
        "tier": claim.tier.value,
        "statement": claim.statement,
        "conclusion": claim.conclusion,
        "system_boundary": claim.system_boundary.value,
    }

    gate_section = {
        "verdict": verdict,
        "structure_ok": structure_ok,
        "structure_errors": list(structure_errors),
        "gate_ok": gate_ok,
        "gate_errors": list(gate_errors),
    }

    from schema.epistemology_v0_1 import FinancialClaim

    terms_section = []
    for attr_name in dir(module):
        obj = getattr(module, attr_name)
        if isinstance(obj, FinancialClaim):
            terms_section.append(
                {
                    "id": obj.asset_id,
                    "name": obj.name,
                    "unit": obj.unit,
                    "unit_kind": obj.unit_kind.value,
                    "holder": obj.holder,
                    "issuer": obj.issuer,
                }
            )

    rules_section = []
    rules = getattr(module, "RULES", None) or getattr(module, "INSTITUTIONAL_RULES", None) or ()
    for r in rules:
        if isinstance(r, InstitutionalRule):
            rules_section.append(
                {
                    "rule_id": r.rule_id,
                    "statement": r.statement,
                    "jurisdiction": r.jurisdiction,
                    "citations": list(r.citations),
                    "effective_from": r.effective_from.isoformat(),
                    "effective_until": r.effective_until.isoformat() if r.effective_until else None,
                    "source_text": r.source_text,
                    "accessed_date": r.accessed_date.isoformat(),
                }
            )

    derivations = []
    proofs = []
    documentaries = []
    for art in claim.evidence:
        kind = _artifact_kind(art)
        prov = art.provenance
        prov_info = {
            "origin": prov.origin.value,
            "procedure_name": prov.procedure_name,
            "content_hash": prov.content_hash,
            "issued_at_utc": prov.issued_at_utc,
        }
        if isinstance(art, AccountingDerivationArtifact):
            derivations.append(
                {
                    "kind": kind,
                    "balances_check": art.balances_check,
                    "derivation_hash": art.derivation_hash,
                    "entries": list(art.entries),
                    "provenance": prov_info,
                }
            )
        elif isinstance(art, LeanProofArtifact):
            proofs.append(
                {
                    "kind": kind,
                    "theorem_name": art.theorem_name,
                    "lean_exit_code": art.lean_exit_code,
                    "contains_sorry": art.contains_sorry,
                    "axiom_free": art.axiom_free,
                    "proof_hash": art.proof_hash,
                    "provenance": prov_info,
                }
            )
        elif isinstance(art, DocumentaryEvidenceArtifact):
            documentaries.append(
                {
                    "kind": kind,
                    "citation": art.citation,
                    "quote": art.quote,
                    "accessed_date": art.accessed_date.isoformat(),
                    "document_hash": art.document_hash,
                    "provenance": prov_info,
                }
            )
        elif isinstance(art, CausalIdentificationArtifact):
            derivations.append(
                {
                    "kind": kind,
                    "identification_strategy": art.identification_strategy,
                    "graph_hash": art.graph_hash,
                    "assumptions": list(art.assumptions),
                    "identification_hash": art.identification_hash,
                    "provenance": prov_info,
                }
            )
        elif isinstance(art, FalsificationSpecArtifact):
            derivations.append(
                {
                    "kind": kind,
                    "falsifying_condition": art.falsifying_condition,
                    "data_required": art.data_required,
                    "spec_hash": art.spec_hash,
                    "provenance": prov_info,
                }
            )
        elif isinstance(art, EmpiricalSeriesArtifact):
            derivations.append(
                {
                    "kind": kind,
                    "series_id": art.series_id,
                    "source": art.source,
                    "vintage": art.vintage,
                    "series_hash": art.series_hash,
                    "provenance": prov_info,
                }
            )

    foundations = {
        "terms": terms_section,
        "rules": rules_section,
        "accounting_derivations": [d for d in derivations if d["kind"] == "AccountingDerivationArtifact"],
        "causal_identifications": [d for d in derivations if d["kind"] == "CausalIdentificationArtifact"],
        "lean_proofs": proofs,
        "documentary_evidence": documentaries,
        "falsification_specs": [d for d in derivations if d["kind"] == "FalsificationSpecArtifact"],
        "empirical_series": [d for d in derivations if d["kind"] == "EmpiricalSeriesArtifact"],
    }

    premises_section = []
    for p in claim.premises:
        premises_section.append(
            {
                "premise": p,
                "status": _premise_status(p, identifiers),
            }
        )
    premises_section.append(
        {
            "premise": None,
            "status": None,
            "note": (
                "Display heuristic: premises are marked [foundation-linked] only "
                "when they explicitly reference a declared term or rule identifier; "
                "all other premises default to [contested / unverified]. This is a "
                "display aid, not formal proof linkage."
            ),
        }
    )

    falsification = None
    for art in claim.evidence:
        if isinstance(art, FalsificationSpecArtifact):
            falsification = {
                "falsifying_condition": art.falsifying_condition,
                "data_required": art.data_required,
                "spec_hash": art.spec_hash,
            }
            break

    falsification_section = {
        "category": claim.category.value,
        "status": claim.status.value,
        "falsification_spec": falsification,
        "note": (
            "The claim is FALSIFIED; the gate still reports PASS because the "
            "falsification was verified with a valid FalsificationSpecArtifact."
            if claim.status == VerificationStatus.FALSIFIED and gate_ok
            else "No falsification spec present for this claim."
        ),
    }

    return {
        "claim_id": claim.claim_id,
        "category": claim.category.value,
        "status": claim.status.value,
        "tier": claim.tier.value,
        "structure_ok": structure_ok,
        "gate_ok": gate_ok,
        "verdict": verdict,
        "section1_claim_summary": summary,
        "section2_gatekeeper_verdict": gate_section,
        "section3_verified_foundations": foundations,
        "section4_contested_premises": premises_section,
        "section5_falsification_conditions": falsification_section,
    }



def _line(char: str = "─", width: int = 72) -> str:
    return char * width


def render_text(scorecard: dict[str, Any]) -> str:
    out: list[str] = []

    s1 = scorecard["section1_claim_summary"]
    s2 = scorecard["section2_gatekeeper_verdict"]
    s3 = scorecard["section3_verified_foundations"]
    s4 = scorecard["section4_contested_premises"]
    s5 = scorecard["section5_falsification_conditions"]

    out.append("=" * 72)
    out.append("AUDIT SCORECARD")
    out.append("=" * 72)
    out.append("")
    out.append(f"Claim ID : {s1['claim_id']}")
    out.append(f"Category : {s1['category']}")
    out.append(f"Status   : {s1['status']}")
    out.append(f"Tier     : {s1['tier']}")
    out.append(f"Boundary : {s1['system_boundary']}")
    out.append("")
    out.append("Statement:")
    out.append(f"  {s1['statement']}")
    out.append("")
    out.append("Conclusion:")
    out.append(f"  {s1['conclusion']}")
    out.append("")

    out.append(_line("━"))
    out.append("2. GATEKEEPER VERDICT")
    out.append(_line("━"))
    out.append(f"Verdict     : {s2['verdict']}")
    out.append(f"Structure   : {'OK' if s2['structure_ok'] else 'FAIL'}")
    out.append(f"Gate        : {'OK' if s2['gate_ok'] else 'FAIL'}")
    if s2["structure_errors"]:
        out.append("  Structure errors:")
        for e in s2["structure_errors"]:
            out.append(f"    - {e}")
    if s2["gate_errors"]:
        out.append("  Gate errors:")
        for e in s2["gate_errors"]:
            out.append(f"    - {e}")
    out.append("")

    out.append(_line("━"))
    out.append("1. CLAIM SUMMARY")
    out.append(_line("━"))
    out.append(f"Claim ID   : {s1['claim_id']}")
    out.append(f"Category   : {s1['category']}")
    out.append(f"Status     : {s1['status']}")
    out.append(f"Knowledge  : {s1['tier']}")
    out.append(f"Boundary   : {s1['system_boundary']}")
    out.append("")
    out.append("Statement:")
    out.append(f"  {s1['statement']}")
    out.append("")
    out.append("Conclusion:")
    out.append(f"  {s1['conclusion']}")
    out.append("")

    out.append(_line("━"))
    out.append("3. VERIFIED FOUNDATIONS")
    out.append(_line("━"))

    if s3["terms"]:
        out.append("Terms / definitions:")
        for t in s3["terms"]:
            out.append(f"  - {t['id']} ({t['unit_kind']}, {t['unit']}): {t['name']}")
            out.append(f"      holder={t['holder']}, issuer={t['issuer']}")
    else:
        out.append("Terms / definitions: (none declared)")

    if s3["rules"]:
        out.append("Institutional / statutory rules:")
        for r in s3["rules"]:
            out.append(f"  - {r['rule_id']} [{r['jurisdiction']}]")
            out.append(f"      {r['statement']}")
            out.append(f"      citations: {', '.join(r['citations'])}")
            out.append(f"      effective_from={r['effective_from']}, "
                       f"effective_until={r['effective_until']}, "
                       f"accessed={r['accessed_date']}")
    else:
        out.append("Institutional / statutory rules: (none declared)")

    if s3["accounting_derivations"]:
        out.append("Verified accounting derivations:")
        for d in s3["accounting_derivations"]:
            out.append(f"  - balances_check={d['balances_check']}, hash={d['derivation_hash']}")
            for e in d["entries"]:
                out.append(f"      {e}")
    else:
        out.append("Verified accounting derivations: (none)")

    if s3["causal_identifications"]:
        out.append("Causal identification evidence:")
        for d in s3["causal_identifications"]:
            out.append(f"  - strategy: {d['identification_strategy']}")
            out.append(f"      assumptions: {', '.join(d['assumptions'])}")
            out.append(f"      hash={d['identification_hash']}")
    else:
        out.append("Causal identification evidence: (none)")

    if s3["lean_proofs"]:
        out.append("Lean proofs:")
        for p in s3["lean_proofs"]:
            out.append(f"  - {p['theorem_name']}: exit={p['lean_exit_code']}, "
                       f"sorry={p['contains_sorry']}, axiom_free={p['axiom_free']}")
    else:
        out.append("Lean proofs: (none)")

    if s3["documentary_evidence"]:
        out.append("Documentary evidence:")
        for d in s3["documentary_evidence"]:
            out.append(f"  - {d['citation']}")
            out.append(f"      \"{d['quote']}\"")
            out.append(f"      accessed={d['accessed_date']}, hash={d['document_hash']}")
    else:
        out.append("Documentary evidence: (none)")

    if s3["falsification_specs"]:
        out.append("Falsification specs:")
        for d in s3["falsification_specs"]:
            out.append(f"  - condition: {d['falsifying_condition']}")
            out.append(f"      data required: {d['data_required']}")
    else:
        out.append("Falsification specs: (none)")

    if s3["empirical_series"]:
        out.append("Empirical series:")
        for d in s3["empirical_series"]:
            out.append(f"  - {d['series_id']} (source={d['source']}, vintage={d['vintage']})")
    else:
        out.append("Empirical series: (none)")
    out.append("")

    out.append(_line("━"))
    out.append("4. CONTESTED OR UNVERIFIED PREMISES")
    out.append(_line("━"))
    for entry in s4:
        if entry["premise"] is None:
            out.append(f"  Note: {entry['note']}")
        else:
            out.append(f"  {entry['status']} {entry['premise']}")
    out.append("")

    out.append(_line("━"))
    out.append("5. FALSIFICATION CONDITIONS")
    out.append(_line("━"))
    out.append(f"Category : {s5['category']}")
    out.append(f"Status   : {s5['status']}")
    if s5["falsification_spec"]:
        out.append(f"Falsifying condition: {s5['falsification_spec']['falsifying_condition']}")
        out.append(f"Data required       : {s5['falsification_spec']['data_required']}")
        out.append(f"Spec hash           : {s5['falsification_spec']['spec_hash']}")
    else:
        out.append("Falsifying condition: (none — not a prediction-category claim)")
        out.append(f"Data required       : (none)")
    out.append(f"Note: {s5['note']}")
    out.append("")
    out.append("=" * 72)
    return "\n".join(out)


def render_json(payload: dict[str, Any]) -> str:
    return json.dumps(payload, indent=2, sort_keys=False)



def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run a Layer 0 claim through the deterministic gatekeeper "
                    "and print a human-readable Audit Scorecard.",
    )
    parser.add_argument(
        "claim",
        help="Registered claim short-name (banks_lend_deposits, romney_2011_greece, "
             "ai_profit_paradox) or 'all' to audit every registered claim.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable JSON instead of the text scorecard.",
    )
    args = parser.parse_args(argv)

    if args.claim == "all":
        names = discover_claims()
    else:
        if args.claim not in REGISTERED_CLAIMS:
            print(
                f"Error: unknown claim {args.claim!r}. "
                f"Registered claims: {discover_claims()}",
                file=sys.stderr,
            )
            return 2
        names = [args.claim]

    results: list[dict[str, Any]] = []
    all_passed = True
    for name in names:
        try:
            result = audit_claim(name)
        except KeyError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 2
        results.append(result)
        if not result["gate_ok"]:
            all_passed = False

    if args.json:
        payload: dict[str, Any] = {
            "mode": "all" if args.claim == "all" else "single",
            "all_passed": all_passed,
        }
        if args.claim == "all":
            payload["claims"] = results
        else:
            payload["claim"] = results[0]
        print(render_json(payload))
    else:
        if args.claim == "all":
            for i, result in enumerate(results):
                if i > 0:
                    print("")
                print(render_text(result))
        else:
            print(render_text(results[0]))

    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())

