"""Probes of the M7 AssumptionDependencyGraph (AND/OR semantics, ablation, derived nodes, revision).

Usage: python -I dependency_graph_audit.py --m7-src <src> --out <json>
"""
import argparse
import json
import sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--m7-src", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    sys.path.insert(0, a.m7_src)
    from m7.epistemology import Assumption, AssumptionCategory, AssumptionStatus, KnowledgeTier
    from m7.epistemology.dependency_graph import AssumptionDependencyGraph, EpistemicNode, EpistemicNodeType

    def A(aid, st=AssumptionStatus.ASSUMED_NOT_VERIFIED, tier=KnowledgeTier.T5_EMPIRICAL_REGULARITY):
        return Assumption(aid, f"statement {aid}", [AssumptionCategory.CAUSAL], tier=tier, status=st)

    def C(g, cid):
        g.add_node(EpistemicNode(cid, EpistemicNodeType.SCIENTIFIC_CONCLUSION, f"conclusion {cid}"))

    res = {}

    # P1: OR alternatives
    g = AssumptionDependencyGraph()
    for x in ("A", "B"):
        g.add_assumption(A(x))
    C(g, "C")
    g.add_derivation("r1", "C", ["A"], "via A")
    g.add_derivation("r2", "C", ["B"], "via B")
    au = g.audit_conclusion("C")
    res["P1_or_alternatives"] = {"essential": au["essential_assumptions_all_paths"], "min_sets": au["minimal_sufficient_assumption_sets"],
                                 "expected_essential": [], "ok": au["essential_assumptions_all_paths"] == []}

    # P2: shared assumption
    g = AssumptionDependencyGraph()
    for x in ("A", "B", "S"):
        g.add_assumption(A(x))
    C(g, "C1"); C(g, "C2")
    g.add_derivation("r1", "C1", ["A", "S"], "")
    g.add_derivation("r2", "C2", ["B", "S"], "")
    s = g.conclusions_surviving_removal(["S"])
    res["P2_shared_assumption"] = {"collapsed_when_S_removed": s["collapsed_conclusions"], "ok": s["collapsed_conclusions"] == ["C1", "C2"]}

    # P3: conclusion with NO derivation rule
    g = AssumptionDependencyGraph()
    C(g, "C_orphan")
    au = g.audit_conclusion("C_orphan")
    s = g.conclusions_surviving_removal([])
    res["P3_orphan_conclusion"] = {"established_without_any_premise": "C_orphan" in s["established_nodes"],
                                   "has_intact_derivation": au["has_intact_derivation"],
                                   "min_sets": au["minimal_sufficient_assumption_sets"],
                                   "ok": not ("C_orphan" in s["established_nodes"])}

    # P4: derived assumption with default can_be_directly_assumed=True, whose only premise is CONTRADICTED
    g = AssumptionDependencyGraph()
    g.add_assumption(A("C_base", AssumptionStatus.EMPIRICALLY_CONTRADICTED))
    g.add_assumption(A("D_derived"))  # default can_be_directly_assumed=True
    C(g, "C")
    g.add_derivation("r1", "D_derived", ["C_base"], "D follows from C_base")
    g.add_derivation("r2", "C", ["D_derived"], "")
    au = g.audit_conclusion("C")
    res["P4_derived_default_bypass"] = {"has_intact_derivation": au["has_intact_derivation"],
                                        "contradicted": au["contradicted_assumptions"],
                                        "essential": au["essential_assumptions_all_paths"],
                                        "module_docstring_claims_default_no_bypass_for_derived": True,
                                        "ok": au["has_intact_derivation"] is False}
    g2 = AssumptionDependencyGraph()
    g2.add_assumption(A("C_base", AssumptionStatus.EMPIRICALLY_CONTRADICTED))
    g2.add_assumption(A("D_derived"), can_be_directly_assumed=False)
    C(g2, "C")
    g2.add_derivation("r1", "D_derived", ["C_base"], "")
    g2.add_derivation("r2", "C", ["D_derived"], "")
    res["P4b_derived_no_bypass_explicit"] = {"has_intact_derivation": g2.audit_conclusion("C")["has_intact_derivation"]}

    # P5: weakest tier computed over ALL candidate assumptions incl. unused OR branch
    g = AssumptionDependencyGraph()
    g.add_assumption(A("STRONG", AssumptionStatus.FORMALLY_ESTABLISHED, KnowledgeTier.T2_FORMAL_THEOREM if hasattr(KnowledgeTier, "T2_FORMAL_THEOREM") else list(KnowledgeTier)[1]))
    g.add_assumption(A("WEAK_CONTRA", AssumptionStatus.EMPIRICALLY_CONTRADICTED, KnowledgeTier.T8_SPECULATIVE if hasattr(KnowledgeTier, "T8_SPECULATIVE") else list(KnowledgeTier)[-1]))
    C(g, "C")
    g.add_derivation("r1", "C", ["STRONG"], "")
    g.add_derivation("r2", "C", ["WEAK_CONTRA"], "")
    au = g.audit_conclusion("C")
    res["P5_tier_over_unused_branch"] = {"weakest_assumption_tier": au["weakest_assumption_tier"], "intact_paths": au["intact_consistent_paths"],
                                         "note": "tier should reflect the best intact path, not every alternative"}

    # P6: circular support with no direct assumption
    g = AssumptionDependencyGraph()
    g.add_assumption(A("X"), can_be_directly_assumed=False)
    g.add_assumption(A("Y"), can_be_directly_assumed=False)
    C(g, "C")
    g.add_derivation("r1", "X", ["Y"], "")
    g.add_derivation("r2", "Y", ["X"], "")
    g.add_derivation("r3", "C", ["X"], "")
    s = g.conclusions_surviving_removal([])
    res["P6_circular"] = {"C_established": "C" in s["established_nodes"], "ok": "C" not in s["established_nodes"]}

    # P7: non-assumption premise (EMPIRICAL_ESTIMATE) is always established, regardless of content
    g = AssumptionDependencyGraph()
    g.add_node(EpistemicNode("EST", EpistemicNodeType.EMPIRICAL_ESTIMATE, "an estimate that was later retracted", metadata={"retracted": True}))
    C(g, "C")
    g.add_derivation("r1", "C", ["EST"], "")
    s = g.conclusions_surviving_removal([])
    res["P7_retracted_estimate_premise"] = {"C_established": "C" in s["established_nodes"],
                                            "note": "non-assumption nodes carry no status; evidence revision cannot propagate through them"}

    # P8: does a documented `derive_conclusion_support_status` exist and does issue_scientific_verdict consume the graph?
    import m7.epistemology.dependency_graph as dg
    import m7.epistemology.verdicts as vd
    import inspect
    res["P8_documented_api"] = {"derive_conclusion_support_status_exists": hasattr(dg.AssumptionDependencyGraph, "derive_conclusion_support_status") or hasattr(dg, "derive_conclusion_support_status"),
                                "issue_scientific_verdict_references_dependency_graph": "AssumptionDependencyGraph" in inspect.getsource(vd)}
    json.dump(res, open(a.out, "w"), indent=1, default=str)
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
