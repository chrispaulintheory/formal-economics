"""Structural check of the Milestone 2 claim and comparison records.

Usage (from research/milestone-2):  python3 -I tools/check_claims.py

This checks form, not truth. It verifies that:
  * every claim has the required fields;
  * every premise has a role and an epistemic status from the fixed vocabularies;
  * every derived premise names the premises it is derived from, and they exist;
  * every quote id resolves to corpus_quotes.yaml;
  * every comparison references existing claims and existing premise ids;
  * disagreement types are drawn from Chris's list of 13, and aspects and
    verdicts from the fixed vocabularies;
  * every Lean name cited exists as a theorem in the experimental Lean files.
Milestone 3 additions (review SA-2):
  * disagreement types, verdicts and term senses are looked up in taxonomy.yaml;
  * shared[] entries' Lean names are checked too, and quote ids in shared[] must resolve;
  * a 'derived' premise must cite a Lean theorem ('lean:') or an informal derivation
    ('derivation:'), otherwise it is reported as unsupported; non-deductive inferences
    must use status asserted with 'inference: non_deductive' and list missing_premises;
  * every claim needs abstraction_level and a mechanism block; mechanism edges and
    invariance entries must reference existing premises;
  * conditionally_compatible / logically_incompatible / observationally_equivalent verdicts
    must cite evidence (a Lean theorem or a verdict_basis_m3 note);
  * 'unclear' senses are counted and reported as warnings.
It prints a summary table of premise roles by status, so a reviewer can see at
a glance how much of each claim is asserted, assumed, derived or observed.
"""
import re
import sys
from collections import Counter
from pathlib import Path

import yaml

import os
ROOT = Path(os.environ.get("CHECK_CLAIMS_ROOT") or Path(__file__).resolve().parent.parent)
LEAN_DIR = Path(__file__).resolve().parents[3] / "lean/FormalEconomics/Experimental"
LEAN_FILES = {"Disagreement.lean": "", "JointModel.lean": "JointModel."}

ROLES = {"definition", "accounting_identity", "equilibrium_condition", "boundary_condition",
         "policy_rule", "behavioural_assumption", "institutional_fact", "causal_claim",
         "empirical_claim", "normative_judgment", "scope_condition"}
STATUS = {"asserted", "assumed", "derived", "observed"}
BASIS = {"stated", "reconstructed", "added_for_testability"}
TIMING = {"general", "ex_ante", "during", "retro"}
QTYPES = {"initiating_cause", "necessary_condition", "largest_contribution",
          "transmission_mechanism", "equilibrium_determinant", "predictive_power",
          "policy_lever"}
ASPECTS = {"semantic", "ontological", "institutional", "mathematical", "behavioural",
           "causal", "empirical", "normative"}
VERDICTS = {"logically_equivalent", "compatible_but_different", "complementary",
            "conditionally_compatible", "logically_incompatible", "empirically_distinguishable",
            "observationally_equivalent", "insufficiently_specified_to_compare"}
REQUIRED_CLAIM = ["id", "kind", "title", "timing", "sources", "readings", "explanandum",
                  "question_type", "premises", "predictions"]

errors: list[str] = []
warnings: list[str] = []
TAX = yaml.safe_load((ROOT / "taxonomy.yaml").read_text())
TYPE_IDS = {x["id"] for x in TAX["types"]}
VERDICTS = set(TAX["verdicts"])
SENSES = set(TAX["senses"])
LEVELS = set(TAX["abstraction_levels"])
QUOTE_RE = re.compile(r"\b(?:FTPL|MMT)-\d+\b")

def err(where: str, msg: str) -> None:
    errors.append(f"{where}: {msg}")

def as_list(x):
    if x is None:
        return []
    return x if isinstance(x, list) else [x]

def main() -> int:
    quotes = {q["id"] for q in yaml.safe_load((ROOT / "corpus_quotes.yaml").read_text())}
    lean_names = set()
    for fn in LEAN_FILES:
        lean_names |= set(re.findall(r"^theorem (\w+)", (LEAN_DIR / fn).read_text(), re.M))
    docs = {p.name: yaml.safe_load(p.read_text()) for p in sorted((ROOT / "claims").glob("*.yaml"))}
    claims = {d["id"]: d for d in docs.values() if d.get("kind") == "claim"}
    tally: Counter = Counter()

    def check_lean(where, names):
        for n in as_list(names):
            if n.split(".")[-1] not in lean_names:
                err(where, f"Lean theorem not found: {n}")

    for name, c in docs.items():
        kind = c.get("kind")
        if kind == "claim":
            for f in REQUIRED_CLAIM:
                if f not in c:
                    err(name, f"missing field {f}")
            if c["timing"]["label"] not in TIMING:
                err(name, f"bad timing {c['timing']}")
            for s in c["sources"]:
                if s not in quotes:
                    err(name, f"unknown source quote {s}")
            for r in c["readings"]:
                if r["basis"] not in BASIS:
                    err(name, f"reading {r['id']} bad basis {r['basis']}")
            for q in c["question_type"]:
                if q not in QTYPES:
                    err(name, f"bad question_type {q}")
            ids = {p["id"] for p in c["premises"]}
            for p in c["premises"]:
                w = f"{name}:{p['id']}"
                if p.get("role") not in ROLES:
                    err(w, f"bad role {p.get('role')}")
                if p.get("status") not in STATUS:
                    err(w, f"bad status {p.get('status')}")
                if p.get("status") == "derived":
                    frm = as_list(p.get("from"))
                    if not frm:
                        err(w, "derived premise without 'from'")
                    for f in frm:
                        if f not in ids:
                            err(w, f"derived from unknown premise {f}")
                    if not (p.get("lean") or p.get("derivation")):
                        warnings.append(f"{w}: derived premise has no Lean theorem or written derivation")
                    check_lean(w, p.get("lean"))
                if p.get("inference") == "non_deductive":
                    if p.get("status") == "derived":
                        err(w, "non-deductive inference marked derived")
                    if not p.get("missing_premises"):
                        err(w, "non-deductive inference without missing_premises")
                for q in as_list(p.get("quote")):
                    if q not in quotes:
                        err(w, f"unknown quote {q}")
                tally[(p.get("role"), p.get("status"))] += 1
            for d in as_list(c.get("depends_on")):
                if d not in claims:
                    err(name, f"depends_on unknown claim {d}")
            if c.get("abstraction_level") not in LEVELS:
                err(name, f"bad or missing abstraction_level {c.get('abstraction_level')}")
            mech = c.get("mechanism")
            if not mech:
                err(name, "missing mechanism block")
            else:
                if mech.get("inherits") and mech["inherits"] not in claims:
                    err(name, f"mechanism inherits unknown claim {mech['inherits']}")
                for e in as_list(mech.get("edges")) + as_list(mech.get("episode_specific_edges")):
                    if e.get("premise") and e["premise"] not in ids:
                        err(name, f"mechanism edge cites unknown premise {e['premise']}")
                for inv in as_list(mech.get("invariant_under_intervention")):
                    if not isinstance(inv, dict) or inv.get("premise") not in ids:
                        err(name, f"invariance entry not indexed to a premise: {inv}")
            for tm in as_list(c.get("terms")):
                if tm.get("sense") not in SENSES:
                    err(name, f"unregistered sense {tm.get('sense')}")
            soi = c["explanandum"].get("sense_of_inflation")
            if soi == "unclear":
                warnings.append(f"{name}: sense_of_inflation is 'unclear'")
            elif soi not in SENSES:
                err(name, f"unregistered sense_of_inflation {soi}")
        elif kind == "comparison":
            for side in ("left", "right"):
                for cid in as_list(c[side]):
                    if cid not in claims:
                        err(name, f"{side} unknown claim {cid}")
            for d in c.get("disagreements", []):
                w = f"{name}:{d['id']}"
                if d["aspect"] not in ASPECTS:
                    err(w, f"bad aspect {d['aspect']}")
                for t in d["types"]:
                    if t not in TYPE_IDS:
                        err(w, f"type {t} not in taxonomy.yaml")
                for side in ("left", "right"):
                    ref = d[side]
                    if ref["claim"] not in claims:
                        err(w, f"{side} unknown claim {ref['claim']}")
                        continue
                    prem = ref.get("premise")
                    if prem and prem != "none":
                        pids = {p["id"] for p in claims[ref["claim"]]["premises"]}
                        if prem not in pids:
                            err(w, f"{side} premise {prem} not in {ref['claim']}")
                check_lean(w, d.get("lean"))
            for i, sh in enumerate(as_list(c.get("shared"))):
                ws = f"{name}:shared[{i}]"
                check_lean(ws, sh.get("lean"))
                for fld in ("left", "right"):
                    for q in QUOTE_RE.findall(str(sh.get(fld, ""))):
                        if q not in quotes:
                            err(ws, f"unknown quote {q}")
            comp = c["compatibility"]
            if comp["verdict"] not in VERDICTS:
                err(name, f"bad verdict {comp['verdict']}")
            if comp["verdict"] in {"conditionally_compatible", "logically_incompatible", "observationally_equivalent"}:
                if not (comp.get("lean") or comp.get("verdict_basis_m3")):
                    err(name, f"verdict {comp['verdict']} without cited evidence")
        elif kind == "control_set":
            for ctl in c["controls"]:
                w = f"{name}:{ctl['id']}"
                check_lean(w, ctl.get("lean"))
                for k in ("expected", "result"):
                    v = ctl[k].split(" ")[0]
                    if v not in VERDICTS:
                        err(w, f"{k} {v} not a verdict")
                if ctl["expected"].split(" ")[0] != ctl["result"]:
                    err(w, "control result differs from expected answer")
        else:
            err(name, f"unknown kind {kind}")

    print(f"records: {len(docs)} ({len(claims)} claims)")
    print("premises by role and status:")
    for (role, status), n in sorted(tally.items()):
        print(f"  {role:24s} {status:9s} {n}")
    for wmsg in warnings:
        print("  warning: " + wmsg)
    if errors:
        print(f"--- {len(errors)} problem(s):")
        for e in errors:
            print("  " + e)
        return 1
    print("--- 0 problems")
    return 0

if __name__ == "__main__":
    sys.exit(main())
