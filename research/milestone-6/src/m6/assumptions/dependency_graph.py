"""Machine-Readable Assumption Dependency Graph (Milestone 6 §4).

Connects Definitions, Observations, Measurements, Assumptions, Mathematical
Propositions, Identification Strategies, Empirical Estimates, and Scientific
Conclusions via an AND/OR derivation hypergraph (backed by NetworkX + Z3).

Supports all 7 required epistemic queries:
  1. Which assumptions are required for conclusion C?
  2. Which assumptions have actually been verified?
  3. Which assumptions are empirically testable?
  4. Which assumptions remain unsupported?
  5. Which assumptions are contradicted?
  6. Which conclusions survive if assumption(s) A are removed?
  7. Which minimal sufficient assumption sets derive C, and which alternative
     assumptions produce different conclusions?
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any, Dict, FrozenSet, Iterable, List, Optional, Sequence, Set, Tuple

import networkx as nx
import z3

from .epistemology import Assumption, EpistemicStatus


class EpistemicNodeType(str, Enum):
    DEFINITION = "DEFINITION"
    OBSERVATION = "OBSERVATION"
    MEASUREMENT = "MEASUREMENT"
    ASSUMPTION = "ASSUMPTION"
    MATHEMATICAL_PROPOSITION = "MATHEMATICAL_PROPOSITION"
    IDENTIFICATION_STRATEGY = "IDENTIFICATION_STRATEGY"
    EMPIRICAL_ESTIMATE = "EMPIRICAL_ESTIMATE"
    SCIENTIFIC_CONCLUSION = "SCIENTIFIC_CONCLUSION"


@dataclass
class EpistemicNode:
    node_id: str
    node_type: EpistemicNodeType
    description: str
    assumption: Optional[Assumption] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        d = {
            "node_id": self.node_id,
            "node_type": self.node_type.value,
            "description": self.description,
            "metadata": self.metadata,
        }
        if self.assumption is not None:
            d["assumption"] = self.assumption.to_dict()
        return d


@dataclass
class DerivationRule:
    """Conjunctive derivation step: ALL `premises` together establish `target`.

    Multiple DerivationRules targeting the same `target` represent ALTERNATIVE
    derivation paths (disjunctive OR across rules, conjunctive AND within a rule).
    """
    rule_id: str
    target: str
    premises: List[str]
    justification: str
    conclusion_variant: Optional[str] = None  # optional tag linking competing conclusions

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class AssumptionDependencyGraph:
    """AND/OR epistemic dependency graph with minimal-assumption-set extraction and Z3 consistency."""

    def __init__(self) -> None:
        self.nodes: Dict[str, EpistemicNode] = {}
        self.rules: Dict[str, DerivationRule] = {}
        self.rules_by_target: Dict[str, List[DerivationRule]] = {}
        self.nx_graph: nx.DiGraph = nx.DiGraph()
        # Optional mutually exclusive assumption pairs / logical clauses checked via Z3
        self.exclusivity_constraints: List[Tuple[str, str, str]] = []  # (aid1, aid2, reason)

    def add_node(self, node: EpistemicNode) -> None:
        self.nodes[node.node_id] = node
        self.nx_graph.add_node(node.node_id, node_type=node.node_type.value)

    def add_assumption(self, assumption: Assumption) -> None:
        self.add_node(EpistemicNode(
            node_id=assumption.assumption_id,
            node_type=EpistemicNodeType.ASSUMPTION,
            description=assumption.statement,
            assumption=assumption,
        ))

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
        """Declare that two assumptions cannot simultaneously hold (checked via Z3)."""
        self.exclusivity_constraints.append((assumption_a, assumption_b, reason))

    def get_assumption(self, node_id: str) -> Optional[Assumption]:
        node = self.nodes.get(node_id)
        return node.assumption if node else None

    def _minimal_sets_for_node(
        self,
        node_id: str,
        visiting: FrozenSet[str],
        max_sets: int = 32,
    ) -> List[FrozenSet[str]]:
        """Compute minimal sufficient sets of ASSUMPTION IDs establishing `node_id`.

        - If `node_id` is an ASSUMPTION node (leaf): returns [{node_id}].
        - If `node_id` is a non-assumption leaf (DEFINITION/OBSERVATION/MEASUREMENT with no incoming rules): returns [set()].
        - If `node_id` has incoming DerivationRules: union across rules of Cartesian products across premises,
          pruned to inclusion-minimal sets (antichain minimization).
        """
        if node_id in visiting:
            return []  # Break cycles cleanly
        node = self.nodes[node_id]
        incoming = self.rules_by_target.get(node_id, [])

        if node.node_type == EpistemicNodeType.ASSUMPTION and not incoming:
            return [frozenset({node_id})]
        if not incoming:
            return [frozenset()]

        next_visiting = visiting | {node_id}
        candidate_sets: List[FrozenSet[str]] = []

        # Also allow an assumption node itself to count directly if assumed directly
        if node.node_type == EpistemicNodeType.ASSUMPTION:
            candidate_sets.append(frozenset({node_id}))

        for rule in incoming:
            # Start with [frozenset()] and take Cartesian union over premises
            rule_sets: List[FrozenSet[str]] = [frozenset()]
            feasible = True
            for prem in rule.premises:
                prem_sets = self._minimal_sets_for_node(prem, next_visiting, max_sets=max_sets)
                if not prem_sets:
                    feasible = False
                    break
                combined: List[FrozenSet[str]] = []
                for s1 in rule_sets:
                    for s2 in prem_sets:
                        combined.append(s1 | s2)
                rule_sets = _prune_to_minimal(combined)[:max_sets]
            if feasible:
                candidate_sets.extend(rule_sets)

        return _prune_to_minimal(candidate_sets)[:max_sets]

    def minimal_sufficient_assumption_sets(self, conclusion_id: str) -> List[List[str]]:
        """Return all inclusion-minimal sets of assumption IDs sufficient to derive `conclusion_id`."""
        if conclusion_id not in self.nodes:
            raise KeyError(f"Unknown node '{conclusion_id}'.")
        sets = self._minimal_sets_for_node(conclusion_id, frozenset())
        return [sorted(s) for s in sorted(sets, key=lambda x: (len(x), sorted(x)))]

    def required_assumptions(self, conclusion_id: str) -> Dict[str, List[str]]:
        """Return both:
          - `essential_across_all_paths`: assumptions present in EVERY minimal derivation path (strictly necessary)
          - `any_path_assumptions`: assumptions appearing in AT LEAST ONE minimal derivation path
        """
        min_sets = [set(s) for s in self.minimal_sufficient_assumption_sets(conclusion_id)]
        if not min_sets:
            return {"essential_across_all_paths": [], "any_path_assumptions": []}
        essential = set.intersection(*min_sets)
        any_path = set.union(*min_sets)
        return {
            "essential_across_all_paths": sorted(essential),
            "any_path_assumptions": sorted(any_path),
        }

    def check_logical_consistency(self, active_assumption_ids: Sequence[str]) -> Dict[str, Any]:
        """Use Z3 SAT to check whether a set of assumptions violates declared mutual-exclusivity constraints."""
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

        consistent = (s.check() == z3.sat)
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
        """Exact AND/OR fixed-point reachability after removing `removed_assumption_ids`.

        Returns which SCIENTIFIC_CONCLUSION nodes survive (have at least one intact
        derivation path with all premises satisfied) and which collapse.
        """
        removed = set(removed_assumption_ids)
        if treat_contradicted_as_removed:
            for nid, node in self.nodes.items():
                if node.assumption is not None and node.assumption.is_contradicted:
                    removed.add(nid)

        # Base established nodes: all leaf nodes NOT in `removed`
        established: Set[str] = set()
        for nid, node in self.nodes.items():
            if nid in removed:
                continue
            if not self.rules_by_target.get(nid):
                established.add(nid)

        # Monotone fixed-point propagation over AND/OR rules
        changed = True
        while changed:
            changed = False
            for target, rule_list in self.rules_by_target.items():
                if target in established or target in removed:
                    continue
                for rule in rule_list:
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

    def audit_conclusion(self, conclusion_id: str) -> Dict[str, Any]:
        """Answer all 7 Directive §4 questions for a specific scientific conclusion."""
        if conclusion_id not in self.nodes:
            raise KeyError(f"Unknown conclusion '{conclusion_id}'.")

        min_sets = self.minimal_sufficient_assumption_sets(conclusion_id)
        req = self.required_assumptions(conclusion_id)
        any_aids = req["any_path_assumptions"]
        assumptions = [self.nodes[aid].assumption for aid in any_aids if self.nodes[aid].assumption is not None]

        verified = sorted(a.assumption_id for a in assumptions if a.is_verified)
        testable = sorted(
            a.assumption_id for a in assumptions
            if a.is_testable_with_current_data or a.status == EpistemicStatus.TESTABLE_NOT_TESTED
        )
        unsupported = sorted(a.assumption_id for a in assumptions if a.is_unsupported)
        contradicted = sorted(a.assumption_id for a in assumptions if a.is_contradicted)
        untestable = sorted(
            a.assumption_id for a in assumptions
            if a.status == EpistemicStatus.UNTESTABLE_WITH_AVAILABLE_EVIDENCE
        )

        # Check which minimal paths remain free of contradicted assumptions & logically consistent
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

        # Single-assumption ablation: which conclusions survive if each required assumption is removed?
        ablation: Dict[str, Dict[str, Any]] = {}
        for aid in any_aids:
            surv = self.conclusions_surviving_removal([aid])
            ablation[aid] = {
                "conclusion_survives_if_removed": conclusion_id in surv["surviving_conclusions"],
                "surviving_conclusions": surv["surviving_conclusions"],
                "collapsed_conclusions": surv["collapsed_conclusions"],
            }

        # Alternative conclusions in the graph and the differing assumptions that produce them
        alternatives: List[Dict[str, Any]] = []
        focal_union = set(any_aids)
        for nid, node in self.nodes.items():
            if nid == conclusion_id or node.node_type != EpistemicNodeType.SCIENTIFIC_CONCLUSION:
                continue
            alt_sets = self.minimal_sufficient_assumption_sets(nid)
            alt_union = set().union(*[set(s) for s in alt_sets]) if alt_sets else set()
            alternatives.append({
                "alternative_conclusion_id": nid,
                "description": node.description,
                "minimal_assumption_sets": alt_sets,
                "assumptions_unique_to_alternative": sorted(alt_union - focal_union),
                "assumptions_unique_to_focal": sorted(focal_union - alt_union),
            })

        return {
            "conclusion_id": conclusion_id,
            "conclusion_description": self.nodes[conclusion_id].description,
            "minimal_sufficient_assumption_sets": min_sets,
            "intact_consistent_paths": intact_paths,
            "essential_assumptions_all_paths": req["essential_across_all_paths"],
            "all_candidate_path_assumptions": any_aids,
            "verified_assumptions": verified,
            "empirically_testable_assumptions": testable,
            "unsupported_assumptions": unsupported,
            "untestable_assumptions": untestable,
            "contradicted_assumptions": contradicted,
            "path_consistency_checks": consistency_by_path,
            "single_assumption_ablation": ablation,
            "alternative_conclusions": alternatives,
            "has_intact_derivation": len(intact_paths) > 0,
            "is_unconditionally_verified": len(intact_paths) > 0 and any(
                all(aid in verified for aid in p) for p in intact_paths
            ),
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "nodes": {nid: n.to_dict() for nid, n in self.nodes.items()},
            "rules": {rid: r.to_dict() for rid, r in self.rules.items()},
            "exclusivity_constraints": [
                {"assumption_a": a, "assumption_b": b, "reason": r}
                for a, b, r in self.exclusivity_constraints
            ],
        }


def _prune_to_minimal(sets: List[FrozenSet[str]]) -> List[FrozenSet[str]]:
    """Keep only inclusion-minimal frozensets (antichain reduction)."""
    unique = sorted(set(sets), key=lambda s: (len(s), sorted(s)))
    minimal: List[FrozenSet[str]] = []
    for cand in unique:
        if not any(m.issubset(cand) for m in minimal):
            minimal.append(cand)
    return minimal
