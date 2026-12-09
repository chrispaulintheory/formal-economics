"""Substantive, Genuinely Graph-Dependent Identification Certificates (Milestone 7 §8).

Replaces Milestone 6's vacuous `_graph_specific_linear_z3_check` (which solved the
same graph-independent tautology UNSAT for every graph) with:
  1. Exact canonical graph hash & edge signature.
  2. Exact unbounded graphical identification checks (NetworkX d-separation,
     backdoor admissibility, IV relevance & exclusion in G_{\\underline{X}},
     collider/mediator rejection, simultaneous feedback handling).
  3. Genuinely graph-dependent symbolic algebraic verification using SymPy over
     the ACTUAL adjacency matrix B(G) and error covariance Omega(G) of the supplied
     graph:
       Sigma(G) = (I - B(G))^{-1} Omega(G) (I - B(G))^{-T}
     Directly derives the exact rational-function expression of the proposed
     estimator's probability limit under G and verifies whether:
       simplify(estimand_plim(G) - target_causal_effect(G)) == 0
     If a direct Z->Y edge, latent U->(Z,Y), omitted confounder U->(X,Y), or
     collider W is present in G, SymPy computes the EXACT non-zero symbolic bias
     term and rejects identification!
  4. Explicit separation of five distinct properties:
       - graphical_validity
       - logical_consistency
       - conditional_identification
       - empirical_credibility (NOT established by certificate!)
       - graph_reality_match (ALWAYS False / ASSUMED_NOT_VERIFIED!)
  5. Weak instruments NEVER cause the certificate to label identification
     "contradicted" — weak empirical relevance is separated from graphical validity!
"""
from __future__ import annotations

import hashlib
import json
from collections import deque
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

import networkx as nx
import numpy as np
import pandas as pd
import sympy as sp
import z3

from ..epistemology.provenance import (
    _ENGINE_PROVENANCE_TOKEN,
    ExecutionProvenance,
    TrustOrigin,
    stamp_engine_provenance,
)
from ..epistemology.schema import (
    AssumptionCategory,
    AssumptionStatus,
    IdentificationResult,
)
from .timing import TimingSpec


class CertificateStatus(str, Enum):
    IDENTIFIED_CONDITIONALLY_UNDER_STATED_GRAPH = "IDENTIFIED_CONDITIONALLY_UNDER_STATED_GRAPH"
    IDENTIFIED_CONDITIONALLY_WEAK_EMPIRICAL_VARIATION = "IDENTIFIED_CONDITIONALLY_WEAK_EMPIRICAL_VARIATION"
    NOT_IDENTIFIED_UNDER_STATED_GRAPH = "NOT_IDENTIFIED_UNDER_STATED_GRAPH"
    INVALID_OR_INCONSISTENT_SPECIFICATION = "INVALID_OR_INCONSISTENT_SPECIFICATION"
    UNSUPPORTED_DESIGN = "UNSUPPORTED_DESIGN"


@dataclass
class CausalGraphSpec:
    name: str
    treatment: str
    outcome: str
    observed_nodes: List[str]
    unobserved_nodes: List[str] = field(default_factory=list)
    directed_edges: List[Tuple[str, str]] = field(default_factory=list)
    instruments: List[str] = field(default_factory=list)
    environment_nodes: List[str] = field(default_factory=list)
    intervention_nodes: List[str] = field(default_factory=list)
    feedback_pairs: List[Tuple[str, str]] = field(default_factory=list)
    institutional_assumptions: List[str] = field(default_factory=list)
    institutional_incompatibilities: List[Tuple[str, str, str]] = field(default_factory=list)

    def all_nodes(self) -> Set[str]:
        return set(self.observed_nodes) | set(self.unobserved_nodes)

    def canonical_hash(self) -> str:
        payload = {
            "treatment": self.treatment,
            "outcome": self.outcome,
            "observed_nodes": sorted(set(self.observed_nodes)),
            "unobserved_nodes": sorted(set(self.unobserved_nodes)),
            "directed_edges": sorted((u, v) for u, v in set(self.directed_edges)),
            "instruments": sorted(set(self.instruments)),
            "environment_nodes": sorted(set(self.environment_nodes)),
            "intervention_nodes": sorted(set(self.intervention_nodes)),
            "feedback_pairs": sorted((u, v) for u, v in set(self.feedback_pairs)),
            "institutional_assumptions": sorted(set(self.institutional_assumptions)),
        }
        return hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()[:16]


@dataclass
class CertificateClause:
    clause_id: str
    statement: str
    category: AssumptionCategory
    status: AssumptionStatus
    passed: Optional[bool]
    checked_by: str
    details: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "clause_id": self.clause_id,
            "statement": self.statement,
            "category": self.category.value,
            "status": self.status.value,
            "passed": self.passed,
            "checked_by": self.checked_by,
            "details": self.details,
        }


@dataclass
class GraphDependentCertificate:
    """Complete, genuinely graph-dependent identification certificate (Directive §8)."""
    certificate_id: str
    causal_claim: str
    graph_name: str
    graph_hash: str
    design_regime: str
    treatment: str
    outcome: str
    causal_estimand: str
    timing_summary: Dict[str, Any]
    status: CertificateStatus
    # Explicit 5-way separation (Directive §8)
    graphical_validity: bool
    logical_consistency: bool
    conditional_identification: bool
    empirical_credibility: str
    graph_reality_match: str  # ALWAYS "ASSUMED_NOT_VERIFIED"
    identification_method: str
    formal_proposition: str
    verification_method: str
    guarantee_scope: str
    clauses: List[CertificateClause]
    verified_instruments: List[str]
    rejected_instruments: Dict[str, str]
    proposed_adjustment_set: List[str]
    adjustment_set_valid: Optional[bool]
    relevant_causal_paths: List[List[str]]
    violating_paths: List[List[str]]
    unverified_identification_assumptions: List[str]
    symbolic_algebraic_check: Dict[str, Any]
    unsupported_reason: Optional[str] = None
    _engine_built: bool = field(default=False, repr=False)

    def to_identification_result(self) -> IdentificationResult:
        prelim = IdentificationResult(
            certificate_id=self.certificate_id,
            graph_name=self.graph_name,
            graph_hash=self.graph_hash,
            treatment=self.treatment,
            outcome=self.outcome,
            design_regime=self.design_regime,
            identification_method=self.identification_method,
            identified_conditionally=self.conditional_identification,
            graph_validity_holds=self.graphical_validity,
            symbolic_check_graph_dependent=bool(self.symbolic_algebraic_check.get("graph_dependent", False)),
            symbolic_check_passed=self.symbolic_algebraic_check.get("identifies_target_effect"),
            graph_reality_verified=False,  # INVARIANT: never True!
            verified_instruments=tuple(self.verified_instruments),
            rejected_instruments=tuple(sorted(self.rejected_instruments.items())),
            adjustment_set=tuple(self.proposed_adjustment_set),
            violating_paths=tuple(tuple(p) for p in self.violating_paths),
            unverified_load_bearing_assumptions=tuple(self.unverified_identification_assumptions),
            timing_validated=bool(self.timing_summary.get("valid", True)),
            unsupported_reason=self.unsupported_reason,
            formal_proposition=self.formal_proposition,
            verification_method=self.verification_method,
            guarantee_scope=self.guarantee_scope,
        )
        if not self._engine_built:
            return prelim
        prov = stamp_engine_provenance(
            procedure_name="m7.identification.certificates.build_graph_dependent_certificate",
            result_payload=prelim.to_dict(),
            model_or_graph_hash=self.graph_hash,
            estimand_summary=self.causal_estimand,
            config={
                "design_regime": self.design_regime,
                "treatment": self.treatment,
                "outcome": self.outcome,
                "adjustment_set": list(self.proposed_adjustment_set),
                "verified_instruments": list(self.verified_instruments),
            },
            _token=_ENGINE_PROVENANCE_TOKEN,
        )
        return IdentificationResult(
            certificate_id=prelim.certificate_id,
            graph_name=prelim.graph_name,
            graph_hash=prelim.graph_hash,
            treatment=prelim.treatment,
            outcome=prelim.outcome,
            design_regime=prelim.design_regime,
            identification_method=prelim.identification_method,
            identified_conditionally=prelim.identified_conditionally,
            graph_validity_holds=prelim.graph_validity_holds,
            symbolic_check_graph_dependent=prelim.symbolic_check_graph_dependent,
            symbolic_check_passed=prelim.symbolic_check_passed,
            graph_reality_verified=False,
            verified_instruments=prelim.verified_instruments,
            rejected_instruments=prelim.rejected_instruments,
            adjustment_set=prelim.adjustment_set,
            violating_paths=prelim.violating_paths,
            unverified_load_bearing_assumptions=prelim.unverified_load_bearing_assumptions,
            timing_validated=prelim.timing_validated,
            unsupported_reason=prelim.unsupported_reason,
            formal_proposition=prelim.formal_proposition,
            verification_method=prelim.verification_method,
            guarantee_scope=prelim.guarantee_scope,
            provenance=prov,
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "certificate_id": self.certificate_id,
            "causal_claim": self.causal_claim,
            "graph_name": self.graph_name,
            "graph_hash": self.graph_hash,
            "design_regime": self.design_regime,
            "treatment": self.treatment,
            "outcome": self.outcome,
            "causal_estimand": self.causal_estimand,
            "timing_summary": self.timing_summary,
            "status": self.status.value,
            "five_property_separation": {
                "graphical_validity": bool(self.graphical_validity),
                "logical_consistency": bool(self.logical_consistency),
                "conditional_identification": bool(self.conditional_identification),
                "empirical_credibility": self.empirical_credibility,
                "graph_reality_match": self.graph_reality_match,
            },
            "identification_method": self.identification_method,
            "formal_proposition": self.formal_proposition,
            "verification_method": self.verification_method,
            "guarantee_scope": self.guarantee_scope,
            "clauses": [c.to_dict() for c in self.clauses],
            "verified_instruments": list(self.verified_instruments),
            "rejected_instruments": dict(sorted(self.rejected_instruments.items())),
            "proposed_adjustment_set": list(self.proposed_adjustment_set),
            "adjustment_set_valid": self.adjustment_set_valid,
            "relevant_causal_paths": [list(p) for p in self.relevant_causal_paths],
            "violating_paths": [list(p) for p in self.violating_paths],
            "unverified_identification_assumptions": list(self.unverified_identification_assumptions),
            "symbolic_algebraic_check": self.symbolic_algebraic_check,
            "unsupported_reason": self.unsupported_reason,
        }


DEFAULT_INSTITUTIONAL_INCOMPATIBILITIES: List[Tuple[str, str, str]] = [
    (
        "sovereign_fiat_currency_issuer",
        "currency_union_member_without_monetary_sovereignty",
        "Cannot simultaneously issue a sovereign floating fiat currency and lack monetary sovereignty in a currency union.",
    ),
    (
        "fixed_exchange_rate_hard_peg",
        "independent_floating_taylor_rule",
        "Hard exchange-rate peg under free capital mobility is incompatible with an independent Taylor rule.",
    ),
    (
        "active_fiscal_ftpl_regime",
        "ricardian_fully_backed_fiscal_regime",
        "Active unbacked fiscal valuation (FTPL) and Ricardian fully backed primary surpluses are mutually exclusive.",
    ),
    (
        "zero_lower_bound_binding",
        "unconstrained_interior_policy_rate",
        "Effective lower bound cannot be simultaneously binding and unconstrained.",
    ),
]


def _check_institutional_consistency_z3(
    assumptions: Sequence[str],
    extra_incompatibilities: Sequence[Tuple[str, str, str]] = (),
) -> Tuple[bool, List[str]]:
    aset = set(assumptions)
    if not aset:
        return True, []
    incompat = list(DEFAULT_INSTITUTIONAL_INCOMPATIBILITIES) + list(extra_incompatibilities)
    s = z3.Solver()
    bmap = {a: z3.Bool(a) for a in sorted(aset)}
    for a in sorted(aset):
        s.add(bmap[a])
    triggered: List[str] = []
    for a, b, msg in incompat:
        if a in bmap and b in bmap:
            s.add(z3.Not(z3.And(bmap[a], bmap[b])))
            triggered.append(f"{a} vs {b}: {msg}")
    ok = s.check() == z3.sat
    return ok, ([] if ok else triggered)


def _find_shortest_open_paths(
    G: nx.DiGraph,
    source: str,
    target: str,
    conditioning: Set[str],
    max_paths: int = 5,
) -> List[List[str]]:
    """Unbounded BFS over d-connecting trails (NO arbitrary cutoff)."""
    if source not in G or target not in G or source == target:
        return []
    if nx.is_d_separator(G, {source}, {target}, conditioning):
        return []

    anc_cond: Set[str] = set(conditioning)
    for c in sorted(conditioning):
        if c in G:
            anc_cond |= nx.ancestors(G, c)

    queue: deque = deque()
    visited_states: Set[Tuple[str, str]] = set()

    for nbr in sorted(G.successors(source)):
        if nbr == target:
            return [[source, target]]
        st = (nbr, "into")
        visited_states.add(st)
        queue.append((nbr, "into", [source, nbr]))
    for nbr in sorted(G.predecessors(source)):
        if nbr == target:
            return [[source, target]]
        st = (nbr, "out")
        visited_states.add(st)
        queue.append((nbr, "out", [source, nbr]))

    found: List[List[str]] = []
    while queue and len(found) < max_paths:
        curr, direction, path = queue.popleft()
        if curr == target:
            found.append(path)
            continue
        next_moves: List[Tuple[str, str]] = []
        if direction == "out":
            if curr not in conditioning:
                for nxt in sorted(G.successors(curr)):
                    next_moves.append((nxt, "into"))
                for nxt in sorted(G.predecessors(curr)):
                    next_moves.append((nxt, "out"))
        else:
            if curr not in conditioning:
                for nxt in sorted(G.successors(curr)):
                    next_moves.append((nxt, "into"))
            if curr in anc_cond:
                for nxt in sorted(G.predecessors(curr)):
                    next_moves.append((nxt, "out"))

        for nxt, nxt_dir in next_moves:
            if nxt in path:
                continue
            if nxt == target:
                found.append(path + [nxt])
                if len(found) >= max_paths:
                    break
                continue
            st = (nxt, nxt_dir)
            if st not in visited_states:
                visited_states.add(st)
                queue.append((nxt, nxt_dir, path + [nxt]))
    return found


def _graph_dependent_symbolic_id_check(
    G: nx.DiGraph,
    treatment: str,
    outcome: str,
    design_regime: str,
    candidate_instruments: List[str],
    adjustment_set: List[str],
    feedback_pairs: Sequence[Tuple[str, str]] = (),
    intervention_node: Optional[str] = None,
) -> Dict[str, Any]:
    """GENUINELY graph-dependent symbolic algebraic identification verification (SymPy).

    Constructs the ACTUAL structural matrix B(G) and noise variance matrix Omega(G)
    directly from the edges of G (including any declared simultaneous feedback pairs!).
    Computes the exact closed-form symbolic covariance matrix:
        Sigma(G) = (I - B(G))^{-1} Omega(G) (I - B(G))^{-T}
    Then evaluates the exact symbolic probability limit of the proposed estimand:
      - Backdoor adjustment W: beta_plim = Cov(X, Y | W) / Var(X | W) via Schur complement
      - IV using Z given W:    beta_plim = Cov(Z, Y | W) / Cov(Z, X | W) via Schur complement
      - Clean do(X) / intervention: severs incoming edges to X (unless intervention_node
        has direct/confounded edge to Y, which is modeled explicitly!)
    Compares `beta_plim` symbolically against the true graph-implied structural total
    causal effect `tau_XY` (severing incoming edges to X in B(G)).

    Unlike Milestone 6's vacuous Z3 check, adding ANY direct Z->Y edge, latent U->(Z,Y),
    omitted confounder U->(X,Y), or M-bias collider W changes B(G) and yields an
    EXPLICIT NON-ZERO symbolic bias expression!
    """
    if treatment not in G or outcome not in G:
        return {
            "checked": False,
            "graph_dependent": True,
            "identifies_target_effect": False,
            "reason": "treatment_or_outcome_missing_from_graph",
        }

    # Build full edge list including feedback pairs
    edges_full: List[Tuple[str, str]] = sorted(set(G.edges()))
    fb_set = set(feedback_pairs)
    for u, v in sorted(fb_set):
        if u in G and v in G and (u, v) not in edges_full:
            edges_full.append((u, v))
    edges_full = sorted(set(edges_full))

    # Restrict to ancestors of {treatment, outcome} U adjustment_set U instruments U {intervention_node}
    # so large unrelated subgraphs stay fast while keeping every relevant path exact!
    G_full = nx.DiGraph()
    G_full.add_nodes_from(sorted(G.nodes()))
    G_full.add_edges_from(edges_full)

    focus = {treatment, outcome} | set(adjustment_set) | set(candidate_instruments)
    if intervention_node and intervention_node in G_full:
        focus.add(intervention_node)
    focus = {n for n in focus if n in G_full}

    relevant_nodes: Set[str] = set(focus)
    for n in sorted(focus):
        relevant_nodes |= nx.ancestors(G_full, n)
        # Include descendants on directed paths between treatment and outcome (mediators)
    if nx.has_path(G_full, treatment, outcome):
        for p in nx.all_simple_paths(G_full, treatment, outcome, cutoff=min(12, len(G_full))):
            relevant_nodes.update(p)

    nodes = sorted(relevant_nodes)
    if len(nodes) > 14:
        # Fallback for very large graphs: numeric multi-seed exact algebraic Jacobian/plim test
        # over the ACTUAL graph adjacency matrix B(G) (still 100% graph-dependent!).
        return _numeric_graph_matrix_id_check(
            G_full, nodes, treatment, outcome, design_regime, candidate_instruments, adjustment_set, intervention_node
        )

    idx = {n: i for i, n in enumerate(nodes)}
    k = len(nodes)
    B = sp.zeros(k, k)
    edge_syms: Dict[Tuple[str, str], sp.Symbol] = {}
    for u, v in edges_full:
        if u in idx and v in idx:
            sym = sp.Symbol(f"b_{u}_to_{v}", real=True)
            edge_syms[(u, v)] = sym
            B[idx[v], idx[u]] = sym

    omega_syms = [sp.Symbol(f"v_{n}", positive=True) for n in nodes]
    Omega = sp.diag(*omega_syms)

    I_mat = sp.eye(k)
    try:
        A_inv = (I_mat - B).inv()
    except Exception as exc:
        return {
            "checked": True,
            "graph_dependent": True,
            "identifies_target_effect": False,
            "method": "sympy_structural_matrix_inversion",
            "reason": f"singular_structural_matrix: {exc}",
        }

    # Exact target structural effect tau(X -> Y) in G:
    # Under surgical do(X), sever all incoming edges into X in B (row idx[treatment] = 0).
    # Note: if simultaneous feedback Y -> X exists, severing incoming edges to X isolates
    # the causal effect of X on Y (without feedback loop amplification), which equals the
    # structural coefficient b_{X->Y} (or sum of directed paths X->...->Y not re-entering X).
    B_do = B.copy()
    B_do[idx[treatment], :] = sp.zeros(1, k)
    try:
        A_do_inv = (I_mat - B_do).inv()
    except Exception:
        return {
            "checked": True,
            "graph_dependent": True,
            "identifies_target_effect": False,
            "method": "sympy_structural_matrix_inversion",
            "reason": "singular_interventional_matrix",
        }
    tau_xy = sp.simplify(A_do_inv[idx[outcome], idx[treatment]])

    # Exact observational covariance Sigma = A_inv * Omega * A_inv^T
    Sigma = A_inv * Omega * A_inv.T

    def _cond_cov(vars_a: List[str], cond_w: List[str]) -> sp.Matrix:
        ia = [idx[v] for v in vars_a]
        if not cond_w:
            return Sigma.extract(ia, ia)
        iw = [idx[w] for w in cond_w]
        S_aa = Sigma.extract(ia, ia)
        S_aw = Sigma.extract(ia, iw)
        S_ww = Sigma.extract(iw, iw)
        return S_aa - S_aw * S_ww.inv() * S_aw.T

    valid_w = [w for w in adjustment_set if w in idx and w not in (treatment, outcome)]

    if design_regime in ("instrumental_variable", "local_projection_external_shock"):
        if not candidate_instruments or candidate_instruments[0] not in idx:
            return {
                "checked": True,
                "graph_dependent": True,
                "identifies_target_effect": False,
                "method": "sympy_scm_schur_iv",
                "target_effect_expr": str(tau_xy),
                "reason": "no_instrument_in_graph",
            }
        # Check EVERY proposed instrument symbolically (not just one)!
        per_iv: Dict[str, Any] = {}
        all_ok = True
        for z in candidate_instruments:
            if z not in idx:
                per_iv[z] = {"identifies_target": False, "reason": "not_in_graph"}
                all_ok = False
                continue
            S_zxy = _cond_cov([z, treatment, outcome], valid_w)
            cov_zx = sp.cancel(S_zxy[0, 1])
            cov_zy = sp.cancel(S_zxy[0, 2])
            if cov_zx == 0:
                per_iv[z] = {
                    "identifies_target": False,
                    "cov_z_x_given_w": "0",
                    "bias_expr": "UNDEFINED_ZERO_FIRST_STAGE",
                }
                all_ok = False
            else:
                plim = sp.cancel(cov_zy / cov_zx)
                bias = sp.simplify(plim - tau_xy)
                ok_z = bool(bias == 0)
                if not ok_z:
                    all_ok = False
                per_iv[z] = {
                    "identifies_target": ok_z,
                    "estimand_plim_expr": str(plim)[:300],
                    "bias_expr": "0" if ok_z else str(bias)[:300],
                }
        return {
            "checked": True,
            "graph_dependent": True,
            "method": "sympy_scm_schur_iv",
            "n_nodes_analyzed": k,
            "n_edges_analyzed": len(edge_syms),
            "target_effect_expr": str(tau_xy),
            "adjustment_set": valid_w,
            "per_instrument": per_iv,
            "identifies_target_effect": bool(all_ok and len(per_iv) > 0),
        }

    if design_regime == "controlled_intervention":
        # If an intervention_node is present in G, model it via IV ratio Cov(I,Y|W)/Cov(I,X|W);
        # otherwise surgical do(X) severs incoming edges to X so Sigma_do = A_do_inv * Omega * A_do_inv^T!
        if intervention_node and intervention_node in idx:
            S_ixy = _cond_cov([intervention_node, treatment, outcome], valid_w)
            cov_ix = sp.cancel(S_ixy[0, 1])
            cov_iy = sp.cancel(S_ixy[0, 2])
            if cov_ix == 0:
                return {
                    "checked": True,
                    "graph_dependent": True,
                    "method": "sympy_scm_intervention_node",
                    "target_effect_expr": str(tau_xy),
                    "identifies_target_effect": False,
                    "bias_expr": "UNDEFINED_ZERO_INTERVENTION_EFFECT_ON_X",
                }
            plim = sp.cancel(cov_iy / cov_ix)
            bias = sp.simplify(plim - tau_xy)
            ok_int = bool(bias == 0)
            return {
                "checked": True,
                "graph_dependent": True,
                "method": "sympy_scm_intervention_node",
                "n_nodes_analyzed": k,
                "n_edges_analyzed": len(edge_syms),
                "target_effect_expr": str(tau_xy),
                "estimand_plim_expr": str(plim)[:300],
                "bias_expr": "0" if ok_int else str(bias)[:300],
                "identifies_target_effect": ok_int,
            }
        # Pure surgical do(X)
        Sigma_do = A_do_inv * Omega * A_do_inv.T
        ix, iy = idx[treatment], idx[outcome]
        if valid_w:
            iw = [idx[w] for w in valid_w]
            S_aa = Sigma_do.extract([ix, iy], [ix, iy])
            S_aw = Sigma_do.extract([ix, iy], iw)
            S_ww = Sigma_do.extract(iw, iw)
            S_xy = S_aa - S_aw * S_ww.inv() * S_aw.T
        else:
            S_xy = Sigma_do.extract([ix, iy], [ix, iy])
        plim = sp.cancel(S_xy[0, 1] / S_xy[0, 0])
        bias = sp.simplify(plim - tau_xy)
        ok_do = bool(bias == 0)
        return {
            "checked": True,
            "graph_dependent": True,
            "method": "sympy_scm_surgical_do",
            "n_nodes_analyzed": k,
            "n_edges_analyzed": len(edge_syms),
            "target_effect_expr": str(tau_xy),
            "estimand_plim_expr": str(plim)[:300],
            "bias_expr": "0" if ok_do else str(bias)[:300],
            "identifies_target_effect": ok_do,
        }

    # Default: observational backdoor OLS of Y on X controlling for W
    S_xy = _cond_cov([treatment, outcome], valid_w)
    var_x_w = sp.cancel(S_xy[0, 0])
    cov_xy_w = sp.cancel(S_xy[0, 1])
    if var_x_w == 0:
        return {
            "checked": True,
            "graph_dependent": True,
            "method": "sympy_scm_schur_backdoor",
            "target_effect_expr": str(tau_xy),
            "identifies_target_effect": False,
            "bias_expr": "UNDEFINED_ZERO_CONDITIONAL_VARIANCE",
        }
    plim = sp.cancel(cov_xy_w / var_x_w)
    bias = sp.simplify(plim - tau_xy)
    ok_bd = bool(bias == 0)
    return {
        "checked": True,
        "graph_dependent": True,
        "method": "sympy_scm_schur_backdoor",
        "n_nodes_analyzed": k,
        "n_edges_analyzed": len(edge_syms),
        "target_effect_expr": str(tau_xy),
        "adjustment_set": valid_w,
        "estimand_plim_expr": str(plim)[:300],
        "bias_expr": "0" if ok_bd else str(bias)[:300],
        "identifies_target_effect": ok_bd,
    }


def _numeric_graph_matrix_id_check(
    G_full: nx.DiGraph,
    nodes: List[str],
    treatment: str,
    outcome: str,
    design_regime: str,
    candidate_instruments: List[str],
    adjustment_set: List[str],
    intervention_node: Optional[str],
) -> Dict[str, Any]:
    """Graph-dependent multi-draw numerical structural-matrix test for large graphs (>14 nodes).

    Draws 5 deterministic generic parameterizations of B(G) and Omega(G) from G's ACTUAL edges
    and tests whether the probability limit matches tau_XY to machine precision across all 5!
    """
    idx = {n: i for i, n in enumerate(nodes)}
    k = len(nodes)
    edges = sorted((u, v) for u, v in G_full.edges() if u in idx and v in idx)
    rng = np.random.default_rng(7777)
    valid_w = [w for w in adjustment_set if w in idx and w not in (treatment, outcome)]
    max_abs_bias = 0.0
    for _ in range(5):
        B = np.zeros((k, k), dtype=float)
        for u, v in edges:
            B[idx[v], idx[u]] = float(rng.uniform(0.25, 0.75) * rng.choice([-1.0, 1.0]))
        omega = np.diag(rng.uniform(0.5, 1.5, size=k))
        A_inv = np.linalg.inv(np.eye(k) - B)
        B_do = B.copy()
        B_do[idx[treatment], :] = 0.0
        tau = float(np.linalg.inv(np.eye(k) - B_do)[idx[outcome], idx[treatment]])
        Sigma = A_inv @ omega @ A_inv.T

        def _cc(vs: List[str]) -> np.ndarray:
            ia = [idx[v] for v in vs]
            if not valid_w:
                return Sigma[np.ix_(ia, ia)]
            iw = [idx[w] for w in valid_w]
            return Sigma[np.ix_(ia, ia)] - Sigma[np.ix_(ia, iw)] @ np.linalg.inv(Sigma[np.ix_(iw, iw)]) @ Sigma[np.ix_(iw, ia)]

        if design_regime in ("instrumental_variable", "local_projection_external_shock") and candidate_instruments:
            for z in candidate_instruments:
                if z not in idx:
                    return {"checked": True, "graph_dependent": True, "identifies_target_effect": False, "method": "numeric_scm_matrix_check"}
                S = _cc([z, treatment, outcome])
                if abs(S[0, 1]) < 1e-10:
                    max_abs_bias = float("inf")
                else:
                    max_abs_bias = max(max_abs_bias, abs(S[0, 2] / S[0, 1] - tau))
        elif design_regime == "controlled_intervention" and intervention_node and intervention_node in idx:
            S = _cc([intervention_node, treatment, outcome])
            max_abs_bias = max(max_abs_bias, float("inf") if abs(S[0, 1]) < 1e-10 else abs(S[0, 2] / S[0, 1] - tau))
        elif design_regime == "controlled_intervention":
            A_do = np.linalg.inv(np.eye(k) - B_do)
            S_do = A_do @ omega @ A_do.T
            plim = S_do[idx[treatment], idx[outcome]] / S_do[idx[treatment], idx[treatment]]
            max_abs_bias = max(max_abs_bias, abs(plim - tau))
        else:
            S = _cc([treatment, outcome])
            max_abs_bias = max(max_abs_bias, abs(S[0, 1] / S[0, 0] - tau))

    ok = bool(np.isfinite(max_abs_bias) and max_abs_bias < 1e-8)
    return {
        "checked": True,
        "graph_dependent": True,
        "method": "numeric_scm_matrix_check_5_draws",
        "n_nodes_analyzed": k,
        "n_edges_analyzed": len(edges),
        "max_abs_bias_across_generic_params": round(float(max_abs_bias), 8) if np.isfinite(max_abs_bias) else "inf",
        "identifies_target_effect": ok,
    }


def build_graph_dependent_certificate(
    certificate_id: str,
    causal_claim: str,
    graph_spec: CausalGraphSpec,
    design_regime: str = "observational_only",
    proposed_instruments: Optional[Sequence[str]] = None,
    proposed_adjustment_set: Optional[Sequence[str]] = None,
    environment_node: Optional[str] = None,
    intervention_node: Optional[str] = None,
    dataset: Optional[pd.DataFrame] = None,
    timing_spec: Optional[TimingSpec] = None,
) -> GraphDependentCertificate:
    """Build a substantive, genuinely graph-dependent identification certificate.

    NEVER uses a vacuous Z3 tautology and NEVER marks the supplied graph as verified reality.
    """
    tspec = timing_spec or TimingSpec()
    clauses: List[CertificateClause] = []
    obs_set = set(graph_spec.observed_nodes)
    unobs_set = set(graph_spec.unobserved_nodes)
    all_nodes = obs_set | unobs_set
    data_cols = set(dataset.columns) if dataset is not None else None
    prop_ivs = list(proposed_instruments or [])
    prop_adj = list(proposed_adjustment_set or [])
    graph_hash = graph_spec.canonical_hash()

    spec_invalid = False
    unsupported_design = False
    unsupported_reason: Optional[str] = None
    violating_paths: List[List[str]] = []
    unverified_assumps: List[str] = [
        f"GRAPH_REALITY_MATCH: The supplied causal graph '{graph_spec.name}' (hash={graph_hash}) "
        "omits no real-world confounders, direct edges, or selection mechanisms (ASSUMED, NOT VERIFIED)."
    ]

    # 0. Explicit timing validation (Directive §7)
    timing_check = tspec.validate_adjustment_set(prop_adj, design_regime)
    if timing_check["unsupported_design"]:
        unsupported_design = True
        unsupported_reason = timing_check["unsupported_reason"]
        clauses.append(CertificateClause(
            clause_id="timing_estimand_supported",
            statement="Declared variable timing and dynamic estimand are supported by available estimators.",
            category=AssumptionCategory.IDENTIFICATION,
            status=AssumptionStatus.SPECIFICATION_DEPENDENT,
            passed=False,
            checked_by="timing_spec_validator",
            details=str(unsupported_reason),
        ))
    elif not timing_check["valid"]:
        spec_invalid = True
        clauses.append(CertificateClause(
            clause_id="timing_adjustment_admissible",
            statement="Proposed controls obey declared temporal ordering (no post-treatment/mediator/collider conditioning).",
            category=AssumptionCategory.IDENTIFICATION,
            status=AssumptionStatus.FORMALLY_CONTRADICTED,
            passed=False,
            checked_by="timing_spec_validator",
            details="; ".join(timing_check["violations"]),
        ))
    else:
        clauses.append(CertificateClause(
            clause_id="timing_adjustment_admissible",
            statement="Proposed controls obey declared temporal ordering (no blanket lagging; no forbidden post-treatment roles).",
            category=AssumptionCategory.IDENTIFICATION,
            status=AssumptionStatus.FORMALLY_ESTABLISHED,
            passed=True,
            checked_by="timing_spec_validator",
            details=f"Resolved control shifts: {timing_check['resolved_control_shifts']}",
        ))

    # 1. Graph schema integrity
    undeclared = sorted({n for u, v in graph_spec.directed_edges for n in (u, v) if n not in all_nodes})
    overlap = sorted(obs_set & unobs_set)
    schema_ok = (len(undeclared) == 0) and (len(overlap) == 0)
    if not schema_ok:
        spec_invalid = True
    clauses.append(CertificateClause(
        clause_id="graph_schema_consistent",
        statement="All edge endpoints are declared and observed/unobserved node sets are disjoint.",
        category=AssumptionCategory.MATHEMATICAL,
        status=AssumptionStatus.FORMALLY_ESTABLISHED if schema_ok else AssumptionStatus.FORMALLY_CONTRADICTED,
        passed=schema_ok,
        checked_by="graph_schema_validator",
        details="Consistent." if schema_ok else f"undeclared={undeclared}, overlap={overlap}",
    ))

    # Build DiGraph
    G = nx.DiGraph(name=graph_spec.name)
    G.add_nodes_from(sorted(all_nodes))
    for u, v in sorted(set(graph_spec.directed_edges)):
        if u in all_nodes and v in all_nodes:
            G.add_edge(u, v)

    # Check acyclicity vs declared simultaneous feedback
    is_dag = nx.is_directed_acyclic_graph(G)
    declared_fb = set(graph_spec.feedback_pairs)
    G_no_fb = G.copy()
    for u, v in declared_fb:
        if G_no_fb.has_edge(u, v):
            G_no_fb.remove_edge(u, v)
    acyclic_modulo_fb = is_dag or (len(declared_fb) > 0 and nx.is_directed_acyclic_graph(G_no_fb))
    if not acyclic_modulo_fb:
        spec_invalid = True
    clauses.append(CertificateClause(
        clause_id="graph_acyclic_or_declared_feedback",
        statement="Supplied graph is acyclic (or cycles are explicitly declared in feedback_pairs).",
        category=AssumptionCategory.CAUSAL,
        status=AssumptionStatus.FORMALLY_ESTABLISHED if acyclic_modulo_fb else AssumptionStatus.FORMALLY_CONTRADICTED,
        passed=acyclic_modulo_fb,
        checked_by="networkx.is_directed_acyclic_graph",
        details="Acyclic DAG." if is_dag else (f"Declared simultaneous feedback: {sorted(declared_fb)}" if acyclic_modulo_fb else "Undeclared cycle(s)."),
    ))

    # 2. Institutional consistency (Z3 SAT)
    inst_ok, inst_conflicts = _check_institutional_consistency_z3(
        graph_spec.institutional_assumptions,
        graph_spec.institutional_incompatibilities,
    )
    if not inst_ok:
        spec_invalid = True
    clauses.append(CertificateClause(
        clause_id="institutional_assumptions_consistent",
        statement="Declared institutional assumptions contain no mutual logical contradiction.",
        category=AssumptionCategory.INSTITUTIONAL,
        status=AssumptionStatus.FORMALLY_ESTABLISHED if inst_ok else AssumptionStatus.FORMALLY_CONTRADICTED,
        passed=inst_ok,
        checked_by="z3_institutional_sat",
        details="Consistent." if inst_ok else f"Conflicts: {inst_conflicts}",
    ))

    # 3. Treatment & outcome existence/observability
    t_ok = (graph_spec.treatment in obs_set) and (data_cols is None or graph_spec.treatment in data_cols)
    o_ok = (graph_spec.outcome in obs_set) and (data_cols is None or graph_spec.outcome in data_cols)
    to_distinct = graph_spec.treatment != graph_spec.outcome
    if not (t_ok and o_ok and to_distinct):
        spec_invalid = True
    clauses.append(CertificateClause(
        clause_id="treatment_outcome_observed",
        statement=f"Treatment '{graph_spec.treatment}' and outcome '{graph_spec.outcome}' are distinct, observed, and in dataset.",
        category=AssumptionCategory.MEASUREMENT,
        status=AssumptionStatus.FORMALLY_ESTABLISHED if (t_ok and o_ok and to_distinct) else AssumptionStatus.FORMALLY_CONTRADICTED,
        passed=bool(t_ok and o_ok and to_distinct),
        checked_by="graph_and_dataset_membership",
        details=f"t_ok={t_ok}, o_ok={o_ok}, distinct={to_distinct}",
    ))

    # Relevant directed causal paths X -> ... -> Y in G
    relevant_paths: List[List[str]] = []
    if t_ok and o_ok and graph_spec.treatment in G and graph_spec.outcome in G:
        relevant_paths = [
            list(p) for p in nx.all_simple_paths(G, graph_spec.treatment, graph_spec.outcome, cutoff=min(12, len(G)))
        ][:10]

    # 4. Adjustment set admissibility (observed non-descendants of treatment)
    G_dag_base = G_no_fb if (not is_dag and acyclic_modulo_fb) else G
    adj_valid: Optional[bool] = True
    adj_reasons: List[str] = []
    desc_x = (nx.descendants(G_dag_base, graph_spec.treatment) | {graph_spec.treatment, graph_spec.outcome}) if graph_spec.treatment in G_dag_base else set()
    for w in prop_adj:
        if w not in all_nodes:
            adj_valid = False
            adj_reasons.append(f"'{w}' not in graph")
        elif w not in obs_set:
            adj_valid = False
            adj_reasons.append(f"'{w}' unobserved")
        elif data_cols is not None and w not in data_cols:
            adj_valid = False
            adj_reasons.append(f"'{w}' not in dataset")
        elif w in desc_x:
            adj_valid = False
            adj_reasons.append(f"'{w}' is a descendant of treatment (mediator/collider bias)")
    if not adj_valid:
        spec_invalid = True
    if prop_adj or design_regime == "observational_only":
        clauses.append(CertificateClause(
            clause_id="adjustment_set_admissible",
            statement=f"Proposed adjustment set {prop_adj} contains only observed non-descendants of treatment.",
            category=AssumptionCategory.IDENTIFICATION,
            status=AssumptionStatus.FORMALLY_ESTABLISHED if adj_valid else AssumptionStatus.FORMALLY_CONTRADICTED,
            passed=adj_valid,
            checked_by="graph_descendant_and_observability_check",
            details="Admissible." if adj_valid else "; ".join(adj_reasons),
        ))

    # G_{\underline{X}} (outgoing edges from X removed; for feedback Y->X we keep G_no_fb)
    G_under_x = G_dag_base.copy()
    if graph_spec.treatment in G_under_x:
        G_under_x.remove_edges_from(list(G_under_x.out_edges(graph_spec.treatment)))

    verified_ivs: List[str] = []
    rejected_ivs: Dict[str, str] = {}
    graphical_ok = False
    method = "none_unidentified"

    if not spec_invalid and not unsupported_design:
        if design_regime in ("instrumental_variable", "local_projection_external_shock"):
            if not prop_ivs:
                spec_invalid = True
            else:
                adj_set = set(prop_adj)
                for z in prop_ivs:
                    if z not in all_nodes:
                        rejected_ivs[z] = "instrument_not_in_graph"
                        continue
                    if z not in obs_set:
                        rejected_ivs[z] = "instrument_unobserved"
                        continue
                    if data_cols is not None and z not in data_cols:
                        rejected_ivs[z] = "instrument_not_in_dataset"
                        continue
                    if z in (graph_spec.treatment, graph_spec.outcome) or z in adj_set:
                        rejected_ivs[z] = "instrument_collides_with_treatment_outcome_or_adjustment"
                        continue
                    if not nx.has_path(G_dag_base, z, graph_spec.treatment):
                        rejected_ivs[z] = f"no_directed_path_{z}_to_{graph_spec.treatment}"
                        continue
                    if not nx.is_d_separator(G_under_x, {z}, {graph_spec.outcome}, adj_set):
                        bad_p = _find_shortest_open_paths(G_under_x, z, graph_spec.outcome, adj_set)
                        violating_paths.extend(bad_p)
                        rejected_ivs[z] = f"graphical_exclusion_or_exogeneity_violated: {bad_p[:2]}"
                        continue
                    verified_ivs.append(z)

                graphical_ok = len(verified_ivs) > 0
                if graphical_ok:
                    method = "iv_simultaneous_shifter" if declared_fb else "iv"
                clauses.append(CertificateClause(
                    clause_id="graphical_iv_conditions",
                    statement=f"Verified instrument(s) {verified_ivs} have directed path to '{graph_spec.treatment}' and are d-separated from '{graph_spec.outcome}' given {prop_adj} in G_under_X.",
                    category=AssumptionCategory.IDENTIFICATION,
                    status=AssumptionStatus.FORMALLY_ESTABLISHED if graphical_ok else AssumptionStatus.FORMALLY_CONTRADICTED,
                    passed=graphical_ok,
                    checked_by="networkx.is_d_separator_unbounded",
                    details=f"verified={verified_ivs}, rejected={rejected_ivs}",
                ))
                unverified_assumps.append(
                    f"EXCLUSION_AND_EXOGENEITY: Instrument(s) {verified_ivs or prop_ivs} affect '{graph_spec.outcome}' "
                    f"only through '{graph_spec.treatment}' and share no omitted common cause with '{graph_spec.outcome}'."
                )

        elif design_regime == "controlled_intervention":
            int_ok = True
            int_det = "Clean surgical intervention do(X) assumed on observed treatment."
            if intervention_node is not None:
                if intervention_node not in all_nodes:
                    int_ok = False
                    spec_invalid = True
                    int_det = f"intervention_node '{intervention_node}' not in graph."
                elif not nx.has_path(G_dag_base, intervention_node, graph_spec.treatment):
                    int_ok = False
                    spec_invalid = True
                    int_det = f"intervention_node '{intervention_node}' has no directed path to '{graph_spec.treatment}'."
                elif not nx.is_d_separator(G_under_x, {intervention_node}, {graph_spec.outcome}, set(prop_adj)):
                    int_ok = False
                    bad_p = _find_shortest_open_paths(G_under_x, intervention_node, graph_spec.outcome, set(prop_adj))
                    violating_paths.extend(bad_p)
                    int_det = f"Intervention '{intervention_node}' bypasses treatment to outcome: {bad_p[:2]}"
            graphical_ok = int_ok
            if graphical_ok:
                method = "intervention_do"
            clauses.append(CertificateClause(
                clause_id="graphical_intervention_valid",
                statement=f"Controlled intervention targets '{graph_spec.treatment}' without direct spillover to '{graph_spec.outcome}' in supplied graph.",
                category=AssumptionCategory.INTERVENTION,
                status=AssumptionStatus.FORMALLY_ESTABLISHED if int_ok else AssumptionStatus.FORMALLY_CONTRADICTED,
                passed=int_ok,
                checked_by="graphical_intervention_audit",
                details=int_det,
            ))
            unverified_assumps.append(
                f"INTERVENTION_SUTVA_AND_COMPLIANCE: Real-world intervention on '{graph_spec.treatment}' has full compliance, "
                "no interference/spillover, and no Lucas-critique parameter shift."
            )

        elif design_regime == "multi_environment_invariance":
            env_cands = [environment_node] if environment_node else list(graph_spec.environment_nodes)
            env_ok = False
            env_det = "No environment_node declared."
            if env_cands:
                env = env_cands[0]
                if env not in all_nodes:
                    spec_invalid = True
                    env_det = f"Environment node '{env}' not in graph."
                elif not nx.has_path(G_dag_base, env, graph_spec.treatment):
                    env_det = f"Environment node '{env}' has no directed path to '{graph_spec.treatment}'."
                elif not nx.is_d_separator(G_under_x, {env}, {graph_spec.outcome}, set(prop_adj)):
                    bad_p = _find_shortest_open_paths(G_under_x, env, graph_spec.outcome, set(prop_adj))
                    violating_paths.extend(bad_p)
                    env_det = f"Environment node '{env}' has open path to '{graph_spec.outcome}': {bad_p[:2]}"
                else:
                    env_ok = True
                    env_det = f"Environment '{env}' shifts '{graph_spec.treatment}' and is d-separated from '{graph_spec.outcome}' in G_under_X."
            graphical_ok = env_ok
            if graphical_ok:
                method = "invariance_icp"
            clauses.append(CertificateClause(
                clause_id="graphical_environment_invariance",
                statement="Environment node enters treatment without directly shifting or confounding outcome in supplied graph.",
                category=AssumptionCategory.IDENTIFICATION,
                status=AssumptionStatus.FORMALLY_ESTABLISHED if env_ok else AssumptionStatus.FORMALLY_CONTRADICTED,
                passed=env_ok,
                checked_by="networkx.is_d_separator_unbounded",
                details=env_det,
            ))
            unverified_assumps.append("CROSS_ENVIRONMENT_INVARIANCE: Outcome structural mechanism is invariant across environments.")

        else:
            # Observational backdoor adjustment
            has_fb = len(declared_fb) > 0
            if has_fb:
                clauses.append(CertificateClause(
                    clause_id="no_simultaneous_feedback_in_backdoor",
                    statement="No simultaneous feedback between treatment and outcome in observational backdoor design.",
                    category=AssumptionCategory.CAUSAL,
                    status=AssumptionStatus.FORMALLY_CONTRADICTED,
                    passed=False,
                    checked_by="graph_feedback_check",
                    details=f"Simultaneous feedback pairs {sorted(declared_fb)} invalidate observational backdoor adjustment.",
                ))
            adj_set = set(prop_adj)
            bd_ok = nx.is_d_separator(G_under_x, {graph_spec.treatment}, {graph_spec.outcome}, adj_set)
            if not bd_ok:
                bad_p = _find_shortest_open_paths(G_under_x, graph_spec.treatment, graph_spec.outcome, adj_set)
                violating_paths.extend(bad_p)
                adj_valid = False
            clauses.append(CertificateClause(
                clause_id="graphical_backdoor_criterion",
                statement=f"Adjustment set {prop_adj} blocks all backdoor paths between '{graph_spec.treatment}' and '{graph_spec.outcome}' in supplied graph.",
                category=AssumptionCategory.IDENTIFICATION,
                status=AssumptionStatus.FORMALLY_ESTABLISHED if (bd_ok and not has_fb) else AssumptionStatus.FORMALLY_CONTRADICTED,
                passed=bool(bd_ok and not has_fb),
                checked_by="networkx.is_d_separator_unbounded",
                details="All backdoor paths blocked." if (bd_ok and not has_fb) else f"Open backdoor/feedback: {violating_paths[:3]}",
            ))
            if bd_ok and not has_fb:
                graphical_ok = True
                method = "backdoor"
                unverified_assumps.append(
                    f"NO_OMITTED_CONFOUNDERS: No unobserved common cause outside '{graph_spec.name}' "
                    f"affects both '{graph_spec.treatment}' and '{graph_spec.outcome}'."
                )

    # 5. Genuinely graph-dependent symbolic algebraic check directly from B(G) and Omega(G)!
    # For IV, pass verified_ivs if any, else prop_ivs so the algebraic check explicitly exposes bias for invalid IVs!
    sym_ivs = verified_ivs if verified_ivs else prop_ivs
    sym_check = _graph_dependent_symbolic_id_check(
        G=G,
        treatment=graph_spec.treatment,
        outcome=graph_spec.outcome,
        design_regime=design_regime,
        candidate_instruments=sym_ivs,
        adjustment_set=prop_adj,
        feedback_pairs=graph_spec.feedback_pairs,
        intervention_node=intervention_node,
    )
    clauses.append(CertificateClause(
        clause_id="symbolic_scm_algebraic_identification",
        statement="Exact symbolic probability limit derived from supplied graph adjacency matrix B(G) equals target causal effect tau(X->Y).",
        category=AssumptionCategory.MATHEMATICAL,
        status=(
            AssumptionStatus.FORMALLY_ESTABLISHED
            if sym_check.get("identifies_target_effect")
            else AssumptionStatus.FORMALLY_CONTRADICTED
        ),
        passed=bool(sym_check.get("identifies_target_effect")),
        checked_by=str(sym_check.get("method", "sympy_scm")),
        details=f"target={sym_check.get('target_effect_expr')}, bias={sym_check.get('bias_expr', sym_check.get('per_instrument'))}",
    ))

    # Final conditional identification requires BOTH graphical validity AND symbolic matrix agreement!
    cond_id = bool((not spec_invalid) and (not unsupported_design) and graphical_ok and sym_check.get("identifies_target_effect", False))
    if unsupported_design:
        cert_status = CertificateStatus.UNSUPPORTED_DESIGN
        method = "unsupported_design"
    elif spec_invalid:
        cert_status = CertificateStatus.INVALID_OR_INCONSISTENT_SPECIFICATION
        method = "invalid_specification"
    elif cond_id:
        cert_status = CertificateStatus.IDENTIFIED_CONDITIONALLY_UNDER_STATED_GRAPH
    else:
        cert_status = CertificateStatus.NOT_IDENTIFIED_UNDER_STATED_GRAPH

    espec = tspec.resolved_estimand_spec(graph_spec.treatment, graph_spec.outcome)
    estimand_str = (
        f"{espec.describe(graph_spec.treatment, graph_spec.outcome)} "
        f"[design={design_regime}, W={prop_adj}, Z={verified_ivs or prop_ivs}, lag_x={tspec.treatment_lag}]"
    )
    formal_prop = (
        f"IF the true linear structural causal model has directed structure '{graph_spec.name}' (hash={graph_hash}) "
        f"and timing shifts {timing_check['resolved_control_shifts']}, THEN {estimand_str} is "
        + ("algebraically and graphically identified." if cond_id else "NOT identified.")
    )

    return GraphDependentCertificate(
        certificate_id=certificate_id,
        causal_claim=causal_claim,
        graph_name=graph_spec.name,
        graph_hash=graph_hash,
        design_regime=design_regime,
        treatment=graph_spec.treatment,
        outcome=graph_spec.outcome,
        causal_estimand=estimand_str,
        timing_summary=timing_check,
        status=cert_status,
        graphical_validity=bool(graphical_ok),
        logical_consistency=bool(schema_ok and inst_ok and acyclic_modulo_fb),
        conditional_identification=cond_id,
        empirical_credibility="NOT_ESTABLISHED_BY_CERTIFICATE_REQUIRES_EMPIRICAL_AUDIT",
        graph_reality_match="ASSUMED_NOT_VERIFIED",
        identification_method=method,
        formal_proposition=formal_prop,
        verification_method=f"networkx.is_d_separator_unbounded + {sym_check.get('method', 'sympy')} + z3_institutional_sat",
        guarantee_scope=(
            "Certifies ONLY graphical and linear-SCM algebraic entailment conditional on the supplied graph and "
            "timing specification. Does NOT verify that the graph describes reality, does NOT establish empirical "
            "precision, and does NOT rule out identification via non-Gaussian higher-order moments."
        ),
        clauses=clauses,
        verified_instruments=verified_ivs,
        rejected_instruments=rejected_ivs,
        proposed_adjustment_set=prop_adj,
        adjustment_set_valid=adj_valid,
        relevant_causal_paths=relevant_paths,
        violating_paths=violating_paths,
        unverified_identification_assumptions=unverified_assumps,
        symbolic_algebraic_check=sym_check,
        unsupported_reason=unsupported_reason,
        _engine_built=True,
    )
