"""Repaired Machine-Readable Assumption Dependency Graph (Milestone 7 §4, §8, §9).

Fixes all three defects identified in Claude's Milestone 6 audit:
  1. Silent truncation bug: `max_sets=32` corrupted `essential_assumptions_all_paths`.
     Now:
       - `essential_assumptions_all_paths` is ALWAYS computed via exact polynomial-time
         single-assumption ablation (`conclusions_surviving_removal`), which is NEVER
         affected by set-count truncation!
       - `minimal_sets_truncated` explicitly reports whether enumeration hit `max_sets`.
  2. Derived-assumption leaf inconsistency (T7):
     An assumption node with an incoming DerivationRule is handled consistently across
     BOTH minimal-set extraction AND ablation: `allow_direct_assumption_bypass=False`
     by default for derived nodes (or explicitly marked `can_be_directly_assumed=True`
     when both procedures allow direct assumption).
  3. Verdict integration:
     Exposes `derive_conclusion_support_status()` so `issue_scientific_verdict()`
     actually consumes the dependency graph rather than decorating a pre-computed verdict.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any, Dict, FrozenSet, Iterable, List, Optional, Sequence, Set, Tuple

import networkx as nx
import z3

from .provenance import _ENGINE_PROVENANCE_TOKEN, stamp_engine_provenance
from .schema import Assumption, AssumptionStatus, KnowledgeTier, weakest_tier


class EpistemicNodeType(str, Enum):
    DEFINITION = "DEFINITION"
    OBSERVATION = "OBSERVATION"
    MEASUREMENT = "MEASUREMENT"
    ASSUMPTION = "ASSUMPTION"
    MATHEMATICAL_PROPOSITION = "MATHEMATICAL_PROPOSITION"
    IDENTIFICATION_STRATEGY = "IDENTIFICATION_STRATEGY"
    EMPIRICAL_ESTIMATE = "EMPIRICAL_ESTIMATE"
    SCIENTIFIC_CONCLUSION = "SCIENTIFIC_CONCLUSION"


# Conclusions MUST have at least one incoming derivation rule (fixes P3: orphan conclusions are never established).
_REQUIRES_DERIVATION_NODE_TYPES = frozenset({
    EpistemicNodeType.SCIENTIFIC_CONCLUSION,
})


@dataclass
class EpistemicNode:
    node_id: str
    node_type: EpistemicNodeType
    description: str
    assumption: Optional[Assumption] = None
    # None = auto: leaf assumptions may be directly assumed, derived assumptions (with incoming rules)
    # CANNOT be directly bypassed unless caller explicitly sets can_be_directly_assumed=True (fixes P4).
    can_be_directly_assumed: Optional[bool] = None
    retracted: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def is_retracted(self) -> bool:
        if self.retracted:
            return True
        if bool(self.metadata.get("retracted", False)):
            return True
        st = str(self.metadata.get("status", "")).upper()
        return st in ("RETRACTED", "INVALIDATED", "CONTRADICTED")

    def to_dict(self) -> Dict[str, Any]:
        d: Dict[str, Any] = {
            "node_id": self.node_id,
            "node_type": self.node_type.value,
            "description": self.description,
            "can_be_directly_assumed": self.can_be_directly_assumed,
            "retracted": bool(self.is_retracted),
            "metadata": dict(self.metadata),
        }
        if self.assumption is not None:
            d["assumption"] = self.assumption.to_dict()
        return d


@dataclass
class DerivationRule:
    rule_id: str
    target: str
    premises: List[str]
    justification: str
    conclusion_variant: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class AssumptionDependencyGraph:
    """AND/OR epistemic dependency graph with exact ablation-based essentiality
    and consistent derived-node semantics."""

    def __init__(self) -> None:
        self.nodes: Dict[str, EpistemicNode] = {}
        self.rules: Dict[str, DerivationRule] = {}
        self.rules_by_target: Dict[str, List[DerivationRule]] = {}
        self.nx_graph: nx.DiGraph = nx.DiGraph()
        self.exclusivity_constraints: List[Tuple[str, str, str]] = []

    def add_node(self, node: EpistemicNode) -> None:
        self.nodes[node.node_id] = node
        self.nx_graph.add_node(node.node_id, node_type=node.node_type.value)

    def add_assumption(self, assumption: Assumption, can_be_directly_assumed: Optional[bool] = None) -> None:
        self.add_node(EpistemicNode(
            node_id=assumption.assumption_id,
            node_type=EpistemicNodeType.ASSUMPTION,
            description=assumption.statement,
            assumption=assumption,
            can_be_directly_assumed=can_be_directly_assumed,
        ))

    def retract_node(self, node_id: str, reason: str = "") -> None:
        """Mark any node (including non-assumption observations/estimates) as retracted (fixes P7)."""
        if node_id not in self.nodes:
            raise KeyError(f"Unknown node '{node_id}'.")
        self.nodes[node_id].retracted = True
        self.nodes[node_id].metadata["retracted"] = True
        if reason:
            self.nodes[node_id].metadata["retraction_reason"] = reason

    def _allows_direct_assumption(self, node_id: str) -> bool:
        node = self.nodes[node_id]
        if node.node_type != EpistemicNodeType.ASSUMPTION or node.is_retracted:
            return False
        has_incoming = bool(self.rules_by_target.get(node_id))
        if node.can_be_directly_assumed is not None:
            return bool(node.can_be_directly_assumed)
        # Default (None): leaf assumptions can be assumed directly; derived assumptions CANNOT bypass premises!
        return not has_incoming

    def add_derivation(
        self,
        rule_id: str,
        target: str,
        premises: Sequence[str],
        justification: str,
        conclusion_variant: Optional[str] = None,
    ) -> None:
        if target not in self.nodes:
            raise KeyError(f"Target node '{target}' not in dependency graph.")
        for p in premises:
            if p not in self.nodes:
                raise KeyError(f"Premise node '{p}' not in dependency graph.")
        rule = DerivationRule(
            rule_id=rule_id,
            target=target,
            premises=list(dict.fromkeys(premises)),
            justification=justification,
            conclusion_variant=conclusion_variant,
        )
        self.rules[rule_id] = rule
        self.rules_by_target.setdefault(target, []).append(rule)
        for p in rule.premises:
            self.nx_graph.add_edge(p, target, rule_id=rule_id)

    def add_mutual_exclusivity(self, assumption_a: str, assumption_b: str, reason: str) -> None:
        self.exclusivity_constraints.append((assumption_a, assumption_b, reason))

    def get_assumption(self, node_id: str) -> Optional[Assumption]:
        node = self.nodes.get(node_id)
        return node.assumption if node else None

    def _minimal_sets_for_node(
        self,
        node_id: str,
        visiting: FrozenSet[str],
        max_sets: int,
        trunc_flag: List[bool],
    ) -> List[FrozenSet[str]]:
        if node_id in visiting:
            return []
        node = self.nodes[node_id]
        if node.is_retracted:
            return []
        incoming = self.rules_by_target.get(node_id, [])

        if node.node_type == EpistemicNodeType.ASSUMPTION and not incoming:
            return [frozenset({node_id})] if self._allows_direct_assumption(node_id) else []
        if not incoming:
            if node.node_type in _REQUIRES_DERIVATION_NODE_TYPES:
                return []
            return [frozenset()]

        next_visiting = visiting | {node_id}
        candidate_sets: List[FrozenSet[str]] = []

        # Consistent semantics with ablation: derived assumptions default to NO direct bypass!
        if node.node_type == EpistemicNodeType.ASSUMPTION and self._allows_direct_assumption(node_id):
            candidate_sets.append(frozenset({node_id}))

        for rule in incoming:
            rule_sets: List[FrozenSet[str]] = [frozenset()]
            feasible = True
            for prem in rule.premises:
                prem_sets = self._minimal_sets_for_node(prem, next_visiting, max_sets=max_sets, trunc_flag=trunc_flag)
                if not prem_sets:
                    feasible = False
                    break
                combined: List[FrozenSet[str]] = []
                for s1 in rule_sets:
                    for s2 in prem_sets:
                        combined.append(s1 | s2)
                pruned = _prune_to_minimal(combined)
                if len(pruned) > max_sets:
                    trunc_flag[0] = True
                    pruned = pruned[:max_sets]
                rule_sets = pruned
            if feasible:
                candidate_sets.extend(rule_sets)

        final_pruned = _prune_to_minimal(candidate_sets)
        if len(final_pruned) > max_sets:
            trunc_flag[0] = True
            final_pruned = final_pruned[:max_sets]
        return final_pruned

    def minimal_sufficient_assumption_sets(
        self,
        conclusion_id: str,
        max_sets: int = 256,
    ) -> Tuple[List[List[str]], bool]:
        """Return (minimal_sets, was_truncated) with explicit truncation reporting."""
        if conclusion_id not in self.nodes:
            raise KeyError(f"Unknown node '{conclusion_id}'.")
        trunc_flag = [False]
        sets = self._minimal_sets_for_node(conclusion_id, frozenset(), max_sets=max_sets, trunc_flag=trunc_flag)
        ordered = [sorted(s) for s in sorted(sets, key=lambda x: (len(x), sorted(x)))]
        return ordered, trunc_flag[0]

    def _reachable_ancestors(self, conclusion_id: str) -> Set[str]:
        return set(nx.ancestors(self.nx_graph, conclusion_id)) | {conclusion_id}

    def check_logical_consistency(self, active_assumption_ids: Sequence[str]) -> Dict[str, Any]:
        active_set = set(active_assumption_ids)
        s = z3.Solver()
        bvars: Dict[str, z3.BoolRef] = {}
        for aid in sorted(active_set):
            bvars[aid] = z3.Bool(aid)
            s.add(bvars[aid])
        conflicts: List[Dict[str, str]] = []
        for a, b, reason in self.exclusivity_constraints:
            if a in bvars and b in bvars:
                s.add(z3.Not(z3.And(bvars[a], bvars[b])))
                conflicts.append({"assumption_a": a, "assumption_b": b, "reason": reason})
        consistent = s.check() == z3.sat
        return {
            "logically_consistent": bool(consistent),
            "z3_status": "SAT" if consistent else "UNSAT",
            "conflicts": [] if consistent else conflicts,
        }

    def conclusions_surviving_removal(
        self,
        removed_assumption_ids: Iterable[str],
        treat_contradicted_as_removed: bool = False,
    ) -> Dict[str, Any]:
        """Exact AND/OR fixed-point reachability consistent with derived-assumption semantics.

        If an ASSUMPTION node has `can_be_directly_assumed=True` AND is not in `removed`,
        it can be established directly (matching `_minimal_sets_for_node`!).
        If an ASSUMPTION node is in `removed`, it CANNOT be established directly OR via
        derivation rules (if we remove that assumption, we remove the node).
        Wait: if node A has an incoming rule B -> A and `can_be_directly_assumed=True`,
        removing B still lets A stand directly; removing A removes A!
        And if `can_be_directly_assumed=False`, A is established ONLY via its incoming rule B -> A,
        so removing B collapses A too!
        """
        removed = set(removed_assumption_ids)
        # Always propagate retraction of ANY node (including non-assumption estimates/observations; fixes P7).
        for nid, node in self.nodes.items():
            if node.is_retracted:
                removed.add(nid)
        if treat_contradicted_as_removed:
            for nid, node in self.nodes.items():
                if node.assumption is not None and node.assumption.is_contradicted:
                    removed.add(nid)

        established: Set[str] = set()
        for nid, node in self.nodes.items():
            if nid in removed:
                continue
            has_incoming = bool(self.rules_by_target.get(nid))
            if not has_incoming:
                if node.node_type in _REQUIRES_DERIVATION_NODE_TYPES:
                    # Orphan conclusions with no incoming derivation rule are NEVER established (fixes P3).
                    continue
                if node.node_type == EpistemicNodeType.ASSUMPTION:
                    if self._allows_direct_assumption(nid):
                        established.add(nid)
                else:
                    established.add(nid)
            elif node.node_type == EpistemicNodeType.ASSUMPTION and self._allows_direct_assumption(nid):
                established.add(nid)

        changed = True
        while changed:
            changed = False
            for target in sorted(self.rules_by_target.keys()):
                if target in established or target in removed:
                    continue
                for rule in self.rules_by_target[target]:
                    if all(p in established for p in rule.premises):
                        established.add(target)
                        changed = True
                        break

        all_conclusions = sorted(
            nid for nid, n in self.nodes.items()
            if n.node_type == EpistemicNodeType.SCIENTIFIC_CONCLUSION
        )
        surviving = [c for c in all_conclusions if c in established]
        collapsed = [c for c in all_conclusions if c not in established]
        return {
            "removed_assumptions": sorted(removed),
            "surviving_conclusions": surviving,
            "collapsed_conclusions": collapsed,
            "established_nodes": sorted(established),
        }

    def exact_essential_assumptions(self, conclusion_id: str) -> List[str]:
        """Compute EXACT essential assumptions via single-node ablation — NEVER corrupted by truncation!

        An assumption A is strictly essential to conclusion C iff:
          1. C is derivable when nothing is removed, AND
          2. Removing A causes C to collapse (no remaining derivation path without A).
        """
        base = self.conclusions_surviving_removal([])
        if conclusion_id not in base["established_nodes"]:
            return []
        ancestors = self._reachable_ancestors(conclusion_id)
        cand_assumps = sorted(
            nid for nid in ancestors
            if self.nodes[nid].node_type == EpistemicNodeType.ASSUMPTION
        )
        essential: List[str] = []
        for aid in cand_assumps:
            res = self.conclusions_surviving_removal([aid])
            if conclusion_id not in res["established_nodes"]:
                essential.append(aid)
        return essential

    def audit_conclusion(self, conclusion_id: str, max_sets: int = 256) -> Dict[str, Any]:
        if conclusion_id not in self.nodes:
            raise KeyError(f"Unknown conclusion '{conclusion_id}'.")

        min_sets, truncated = self.minimal_sufficient_assumption_sets(conclusion_id, max_sets=max_sets)
        essential_exact = self.exact_essential_assumptions(conclusion_id)

        # Collect all candidate assumptions appearing in reachable ancestors (not truncated!)
        ancestors = self._reachable_ancestors(conclusion_id)
        any_aids = sorted(
            nid for nid in ancestors
            if self.nodes[nid].node_type == EpistemicNodeType.ASSUMPTION
        )
        assumptions = [self.nodes[aid].assumption for aid in any_aids if self.nodes[aid].assumption is not None]

        established = sorted(a.assumption_id for a in assumptions if a.is_established)
        testable = sorted(
            a.assumption_id for a in assumptions
            if a.is_testable_with_current_data or a.status == AssumptionStatus.TESTABLE_NOT_TESTED
        )
        unverified = sorted(a.assumption_id for a in assumptions if a.is_unverified_or_conditional)
        contradicted = sorted(a.assumption_id for a in assumptions if a.is_contradicted)
        not_identifiable = sorted(
            a.assumption_id for a in assumptions
            if a.status == AssumptionStatus.NOT_IDENTIFIABLE_FROM_AVAILABLE_EVIDENCE
        )
        weak_variation = sorted(
            a.assumption_id for a in assumptions
            if a.status == AssumptionStatus.INSUFFICIENT_IDENTIFYING_VARIATION
        )

        # Check intact consistent paths (and also check exact reachability without contradicted assumptions!)
        intact_paths: List[List[str]] = []
        consistency_by_path: List[Dict[str, Any]] = []
        for path in min_sets:
            cons = self.check_logical_consistency(path)
            has_contra = any(aid in contradicted for aid in path)
            consistency_by_path.append({
                "assumption_set": path,
                "logically_consistent": cons["logically_consistent"],
                "has_contradicted_assumption": has_contra,
                "conflicts": cons["conflicts"],
            })
            if cons["logically_consistent"] and not has_contra:
                intact_paths.append(path)

        # Exact reachability after removing contradicted assumptions (exact even if minimal_sets truncated!)
        surv_after_contra = self.conclusions_surviving_removal([], treat_contradicted_as_removed=True)
        reachable_without_contradicted = conclusion_id in surv_after_contra["established_nodes"]
        if self.exclusivity_constraints and not truncated:
            has_intact_derivation = len(intact_paths) > 0
        else:
            has_intact_derivation = bool(reachable_without_contradicted and (len(intact_paths) > 0 or truncated))

        ablation: Dict[str, Dict[str, Any]] = {}
        for aid in any_aids:
            surv = self.conclusions_surviving_removal([aid])
            ablation[aid] = {
                "conclusion_survives_if_removed": conclusion_id in surv["established_nodes"],
                "surviving_conclusions": surv["surviving_conclusions"],
                "collapsed_conclusions": surv["collapsed_conclusions"],
            }

        # Compute weakest_assumption_tier over the STRONGEST INTACT consistent path (fixes P5:
        # unused contradicted OR branches must not drag down the tier of an intact derivation!).
        if intact_paths:
            path_weakest_tiers: List[KnowledgeTier] = []
            for p in intact_paths:
                p_tiers = [
                    self.nodes[aid].assumption.tier
                    for aid in p
                    if aid in self.nodes and self.nodes[aid].assumption is not None
                ]
                path_weakest_tiers.append(
                    weakest_tier(p_tiers) if p_tiers else KnowledgeTier.T1_DEFINITION_OR_IDENTITY
                )
            weakest = min(path_weakest_tiers, key=lambda t: t.rank).value
        else:
            weakest = None

        retracted_nodes = sorted(nid for nid in ancestors if self.nodes[nid].is_retracted)

        result: Dict[str, Any] = {
            "conclusion_id": conclusion_id,
            "conclusion_description": self.nodes[conclusion_id].description,
            "minimal_sufficient_assumption_sets": min_sets,
            "minimal_sets_truncated": bool(truncated),
            "intact_consistent_paths": intact_paths,
            "essential_assumptions_all_paths": essential_exact,
            "all_candidate_path_assumptions": any_aids,
            "established_assumptions": established,
            "empirically_testable_assumptions": testable,
            "unverified_or_conditional_assumptions": unverified,
            "not_identifiable_assumptions": not_identifiable,
            "weak_variation_assumptions": weak_variation,
            "contradicted_assumptions": contradicted,
            "retracted_nodes": retracted_nodes,
            "weakest_assumption_tier": weakest,
            "path_consistency_checks": consistency_by_path,
            "single_assumption_ablation": ablation,
            "has_intact_derivation": has_intact_derivation,
            "all_intact_path_assumptions_established": (
                len(intact_paths) > 0 and any(all(aid in established for aid in p) for p in intact_paths)
            ),
        }
        result["provenance"] = stamp_engine_provenance(
            procedure_name="m7.epistemology.dependency_graph.AssumptionDependencyGraph.audit_conclusion",
            result_payload=result,
            config={"conclusion_id": conclusion_id, "max_sets": max_sets},
            _token=_ENGINE_PROVENANCE_TOKEN,
        ).to_dict()
        return result

    def derive_conclusion_support_status(self, conclusion_id: str, max_sets: int = 256) -> Dict[str, Any]:
        """Derive structured conclusion support status directly consumed by issue_scientific_verdict() (fixes P8)."""
        audit = self.audit_conclusion(conclusion_id, max_sets=max_sets)
        if not audit["minimal_sufficient_assumption_sets"] and not audit["has_intact_derivation"]:
            support_status = "NOT_DERIVABLE"
        elif not audit["has_intact_derivation"]:
            support_status = "BLOCKED_CONTRADICTED_OR_INCONSISTENT"
        elif audit["all_intact_path_assumptions_established"]:
            support_status = "INTACT_ALL_ESTABLISHED"
        else:
            support_status = "INTACT_CONDITIONAL_ON_UNVERIFIED"
        return {
            "conclusion_id": conclusion_id,
            "support_status": support_status,
            "has_intact_derivation": audit["has_intact_derivation"],
            "intact_consistent_paths": audit["intact_consistent_paths"],
            "contradicted_assumptions": audit["contradicted_assumptions"],
            "retracted_nodes": audit["retracted_nodes"],
            "weakest_assumption_tier": audit["weakest_assumption_tier"],
            "essential_assumptions_all_paths": audit["essential_assumptions_all_paths"],
            "audit": audit,
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "nodes": {nid: self.nodes[nid].to_dict() for nid in sorted(self.nodes.keys())},
            "rules": {rid: self.rules[rid].to_dict() for rid in sorted(self.rules.keys())},
            "exclusivity_constraints": [
                {"assumption_a": a, "assumption_b": b, "reason": r}
                for a, b, r in self.exclusivity_constraints
            ],
        }


def _prune_to_minimal(sets: List[FrozenSet[str]]) -> List[FrozenSet[str]]:
    unique = sorted(set(sets), key=lambda s: (len(s), sorted(s)))
    minimal: List[FrozenSet[str]] = []
    for cand in unique:
        if not any(m.issubset(cand) for m in minimal):
            minimal.append(cand)
    return minimal
