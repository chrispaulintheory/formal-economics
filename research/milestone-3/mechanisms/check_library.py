"""Validate mechanisms/library.yaml: required fields by kind, blocks exist in models/blocks.py,
and report which mechanisms are independently testable (falsifier uses no latent variable).
Usage: python3 -I mechanisms/check_library.py   (from research/milestone-3)"""
import os, sys, yaml
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "models"))
import blocks
REQ = ["actors", "inputs", "outputs", "state", "units", "horizon", "prerequisites", "accounting_constraints",
       "behavioural_assumptions", "causal_relationships", "parameters", "scope", "observable_implications",
       "falsifiers", "independently_testable", "supporting_evidence", "contradicting_evidence", "blocks", "sources"]
KINDS = {"mechanism", "identity", "equilibrium_condition", "statistical_relationship", "narrative"}
lib = yaml.safe_load(open(os.path.join(HERE, "library.yaml")))["entries"]
known = set(blocks.make_blocks())
errs = []
for e in lib:
    if e["kind"] not in KINDS:
        errs.append(f"{e['id']}: bad kind")
    for b in e.get("blocks", []):
        if b not in known:
            errs.append(f"{e['id']}: unknown block {b}")
    if e["kind"] == "mechanism":
        errs += [f"{e['id']}: missing {f}" for f in REQ if f not in e]
    elif e.get("behavioural_assumptions"):
        errs.append(f"{e['id']}: a {e['kind']} must not carry behavioural assumptions")
mech = [e for e in lib if e["kind"] == "mechanism"]
print(f"{len(lib)} entries, {len(mech)} mechanisms")
for e in mech:
    print(f"  {e['id']:22s} independently testable: {e['independently_testable']}")
for x in errs:
    print("  ERROR " + x)
sys.exit(1 if errs else 0)
