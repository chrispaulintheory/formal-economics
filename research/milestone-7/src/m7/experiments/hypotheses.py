"""Competing Economic Hypotheses, Synonym-Aware Causal Estimands & Repaired Composites (Milestone 7 §§12, 13, 20).

Repairs over Milestone 6:
  1. `build_composite_hypothesis()` no longer halves unique mechanism edges! Shared edges
     can be blended while unique pathways preserve full strength (configurable `unique_edge_scale=1.0`),
     and opposite-direction cycles raise a clear structured `CompositeCycleError` rather than an
     unhandled crash.
  2. Minimal semantic integration (§20): ontology-backed variable synonym normalizer
     (`oil_price` <-> `p_oil`, `headline_cpi` <-> `cpi`, etc.), mechanism-label agnostic
     total-effect comparison, and required-field checker preventing underspecified causal claims.
  3. Deterministic ordering (`sorted()` on all node/edge sets — zero `PYTHONHASHSEED` drift!).
  4. Provides `fit_free_dag_correlation()` so nuisance-robust model inadequacy diagnosis can
     distinguish incorrect parameter values from genuinely omitted structural paths.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import Any, Dict, FrozenSet, List, Optional, Sequence, Tuple

import networkx as nx
import numpy as np
import pandas as pd
from scipy.optimize import minimize

from ..epistemology.schema import Assumption
from ..identification.certificates import CausalGraphSpec


class CompositeCycleError(ValueError):
    """Raised gracefully when combining two hypotheses introduces a directed cycle."""


# Minimal ontology-backed synonym table (Directive §20 minimum semantic integration)
VARIABLE_SYNONYM_MAP: Dict[str, str] = {
    "p_oil": "oil_price",
    "poil": "oil_price",
    "real_oil_price": "oil_price",
    "crude_oil_price": "oil_price",
    "ln_real_oil": "oil_price",
    "cpi": "headline_cpi",
    "us_cpi": "headline_cpi",
    "cpi_headline": "headline_cpi",
    "ip": "us_industrial_production",
    "indpro": "us_industrial_production",
    "us_ip": "us_industrial_production",
    "worldip": "world_industrial_production",
    "world_ip": "world_industrial_production",
    "global_activity": "world_industrial_production",
    "global_demand": "world_industrial_production",
    "oilprod": "world_oil_production",
    "oil_prod": "world_oil_production",
    "oil_supply": "world_oil_production",
    "oilstocks": "world_oil_inventories",
    "oil_stocks": "world_oil_inventories",
    "inventories": "world_oil_inventories",
    "z_opec_hf": "opec_supply_news_proxy",
    "z_kaenzig": "opec_supply_news_proxy",
}


def canonicalize_variable_name(name: str) -> str:
    tok = re.sub(r"\s+", "_", name.strip().lower())
    return VARIABLE_SYNONYM_MAP.get(tok, tok)


def _normalize_text_token(s: str) -> str:
    s = s.strip().lower()
    s = s.replace("percent", "%").replace("pct", "%")
    s = re.sub(r"\bquarters?\b", "q", s)
    s = s.replace("–", "-").replace("—", "-")
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"\s*%\s*of\s*", "% ", s)
    s = re.sub(r"\s*%\s*", "% ", s)
    return s.strip()


def _parse_horizon(h: Tuple[int, int] | str) -> Tuple[int, int]:
    if isinstance(h, (tuple, list)) and len(h) == 2:
        return (int(h[0]), int(h[1]))
    s = _normalize_text_token(str(h))
    nums = [int(x) for x in re.findall(r"\d+", s)]
    if len(nums) >= 2:
        return (nums[0], nums[1])
    if len(nums) == 1:
        return (nums[0], nums[0])
    raise ValueError(f"Cannot parse horizon '{h}'.")


def _parse_intervention(defn: str) -> Tuple[float, str]:
    norm = _normalize_text_token(defn)
    m = re.search(r"([+-]?\d+(?:\.\d+)?)", norm)
    mag = float(m.group(1)) if m else 1.0
    if "% gdp" in norm:
        u = "pct_gdp"
    elif "%" in norm:
        u = "pct"
    elif "bp" in norm or "basis point" in norm:
        u = "bp"
    elif "pp" in norm:
        u = "pp"
    elif "sd" in norm:
        u = "sd"
    else:
        u = "unit"
    return round(mag, 6), u


@dataclass(frozen=True)
class CausalEstimand:
    estimand_id: str
    informal_claim: str
    estimand_type: str
    treatment_node: str
    outcome_node: str
    intervention_magnitude: float
    intervention_unit: str
    anticipation_status: str = "unanticipated"
    horizon_range: Tuple[int, int] = (0, 4)
    conditioning_set: FrozenSet[str] = frozenset()
    controlled_mediators: FrozenSet[str] = frozenset()
    mechanism_tag: str = "unspecified"
    aggregation_level: str = "us_aggregate"
    institutional_boundary: str = "sovereign_fiat_us"
    counterfactual_baseline: str = "no_shock_endogenous_policy"

    @staticmethod
    def from_flexible(
        estimand_id: str,
        informal_claim: str,
        estimand_type: str,
        treatment_node: str,
        outcome_node: str,
        intervention_text: str = "+1 unit",
        horizon: Tuple[int, int] | str = (0, 4),
        conditioning_set: Sequence[str] = (),
        controlled_mediators: Sequence[str] = (),
        anticipation_status: str = "unanticipated",
        mechanism_tag: str = "unspecified",
        aggregation_level: str = "us_aggregate",
        institutional_boundary: str = "sovereign_fiat_us",
        counterfactual_baseline: str = "no_shock_endogenous_policy",
    ) -> "CausalEstimand":
        if not treatment_node.strip() or not outcome_node.strip():
            raise ValueError("CausalEstimand requires explicit treatment_node and outcome_node.")
        if estimand_type in ("total_causal_effect", "controlled_direct_effect") and not counterfactual_baseline.strip():
            raise ValueError("Causal estimands require an explicit counterfactual_baseline.")
        mag, unit = _parse_intervention(intervention_text)
        h_range = _parse_horizon(horizon)
        eff_type = "controlled_direct_effect" if (controlled_mediators and estimand_type == "total_causal_effect") else estimand_type
        return CausalEstimand(
            estimand_id=estimand_id,
            informal_claim=informal_claim,
            estimand_type=eff_type,
            treatment_node=canonicalize_variable_name(treatment_node),
            outcome_node=canonicalize_variable_name(outcome_node),
            intervention_magnitude=mag,
            intervention_unit=unit,
            anticipation_status=anticipation_status.strip().lower(),
            horizon_range=h_range,
            conditioning_set=frozenset(canonicalize_variable_name(c) for c in conditioning_set),
            controlled_mediators=frozenset(canonicalize_variable_name(m) for m in controlled_mediators),
            mechanism_tag=mechanism_tag.strip().lower(),
            aggregation_level=aggregation_level.strip().lower(),
            institutional_boundary=institutional_boundary.strip().lower(),
            counterfactual_baseline=counterfactual_baseline.strip().lower(),
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "estimand_id": self.estimand_id,
            "informal_claim": self.informal_claim,
            "estimand_type": self.estimand_type,
            "treatment_node": self.treatment_node,
            "outcome_node": self.outcome_node,
            "intervention_magnitude": self.intervention_magnitude,
            "intervention_unit": self.intervention_unit,
            "anticipation_status": self.anticipation_status,
            "horizon_range": list(self.horizon_range),
            "conditioning_set": sorted(self.conditioning_set),
            "controlled_mediators": sorted(self.controlled_mediators),
            "mechanism_tag": self.mechanism_tag,
            "aggregation_level": self.aggregation_level,
            "institutional_boundary": self.institutional_boundary,
            "counterfactual_baseline": self.counterfactual_baseline,
        }


def compare_causal_estimands(e1: CausalEstimand, e2: CausalEstimand) -> Dict[str, Any]:
    """Compare two structured estimands with synonym canonicalization.
    For total causal effects, mechanism_tag is NOT part of the estimand definition itself!
    """
    divergences: Dict[str, Any] = {}
    fields = [
        ("estimand_type", e1.estimand_type, e2.estimand_type),
        ("treatment_node", canonicalize_variable_name(e1.treatment_node), canonicalize_variable_name(e2.treatment_node)),
        ("outcome_node", canonicalize_variable_name(e1.outcome_node), canonicalize_variable_name(e2.outcome_node)),
        ("intervention_magnitude", e1.intervention_magnitude, e2.intervention_magnitude),
        ("intervention_unit", e1.intervention_unit, e2.intervention_unit),
        ("anticipation_status", e1.anticipation_status, e2.anticipation_status),
        ("horizon_range", e1.horizon_range, e2.horizon_range),
        ("conditioning_set", sorted(e1.conditioning_set), sorted(e2.conditioning_set)),
        ("controlled_mediators", sorted(e1.controlled_mediators), sorted(e2.controlled_mediators)),
        ("aggregation_level", e1.aggregation_level, e2.aggregation_level),
        ("institutional_boundary", e1.institutional_boundary, e2.institutional_boundary),
        ("counterfactual_baseline", e1.counterfactual_baseline, e2.counterfactual_baseline),
    ]
    # Mechanism tag matters only when comparing mechanism-specific / controlled-direct estimands
    if e1.estimand_type != "total_causal_effect" or e2.estimand_type != "total_causal_effect":
        fields.append(("mechanism_tag", e1.mechanism_tag, e2.mechanism_tag))
    for fname, v1, v2 in fields:
        if v1 != v2:
            divergences[fname] = {"estimand_1": v1, "estimand_2": v2}
    return {
        "estimand_1": e1.estimand_id,
        "estimand_2": e2.estimand_id,
        "interchangeable": len(divergences) == 0,
        "divergences": divergences,
    }


@dataclass
class LinearGaussianSCM:
    """Deterministic Linear-Gaussian SCM with exact moments and free-DAG correlation fitting."""
    nodes: List[str]
    edges: Dict[Tuple[str, str], float]
    noise_sd: Dict[str, float]
    intercepts: Dict[str, float] = field(default_factory=dict)
    edge_prior_sd: Dict[Tuple[str, str], float] = field(default_factory=dict)

    def __post_init__(self) -> None:
        G = nx.DiGraph()
        G.add_nodes_from(sorted(self.nodes))
        G.add_edges_from(sorted(self.edges.keys()))
        if not nx.is_directed_acyclic_graph(G):
            raise ValueError("LinearGaussianSCM must be a DAG.")
        self._topo_order = list(nx.lexicographical_topological_sort(G))
        self._idx = {n: i for i, n in enumerate(self._topo_order)}
        self._sorted_edges = sorted(self.edges.keys())

    @property
    def topo_order(self) -> List[str]:
        return list(self._topo_order)

    def canonical_signature(self) -> Tuple[Any, ...]:
        """Deterministic structural + parameter signature for exact identity detection."""
        return (
            tuple(self._topo_order),
            tuple((e, round(float(self.edges[e]), 8)) for e in self._sorted_edges),
            tuple((n, round(float(self.noise_sd.get(n, 1.0)), 8)) for n in self._topo_order),
            tuple((n, round(float(self.intercepts.get(n, 0.0)), 8)) for n in self._topo_order),
            tuple((e, round(float(self.edge_prior_sd.get(e, 0.0)), 8)) for e in self._sorted_edges),
        )

    def _matrices(
        self,
        edge_overrides: Optional[Dict[Tuple[str, str], float]] = None,
        do_interventions: Optional[Dict[str, Tuple[float, float]]] = None,
        noise_sd_overrides: Optional[Dict[str, float]] = None,
        extra_edges: Optional[Dict[Tuple[str, str], float]] = None,
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        k = len(self._topo_order)
        B = np.zeros((k, k), dtype=float)
        c = np.zeros(k, dtype=float)
        d = np.zeros(k, dtype=float)

        eff_edges = dict(self.edges)
        if edge_overrides:
            eff_edges.update(edge_overrides)
        if extra_edges:
            eff_edges.update(extra_edges)
        eff_noise = dict(self.noise_sd)
        if noise_sd_overrides:
            eff_noise.update(noise_sd_overrides)

        for i, n in enumerate(self._topo_order):
            c[i] = float(self.intercepts.get(n, 0.0))
            d[i] = float(eff_noise.get(n, 1.0)) ** 2

        for (u, v), coef in sorted(eff_edges.items()):
            if u in self._idx and v in self._idx:
                B[self._idx[v], self._idx[u]] = float(coef)

        if do_interventions:
            for target, (mean_val, sd_val) in sorted(do_interventions.items()):
                if target in self._idx:
                    ti = self._idx[target]
                    B[ti, :] = 0.0
                    c[ti] = float(mean_val)
                    d[ti] = float(sd_val) ** 2

        return B, c, d

    def moments(
        self,
        observed_vars: Optional[Sequence[str]] = None,
        edge_overrides: Optional[Dict[Tuple[str, str], float]] = None,
        do_interventions: Optional[Dict[str, Tuple[float, float]]] = None,
        noise_sd_overrides: Optional[Dict[str, float]] = None,
        extra_edges: Optional[Dict[Tuple[str, str], float]] = None,
    ) -> Tuple[List[str], np.ndarray, np.ndarray]:
        B, c, d = self._matrices(edge_overrides, do_interventions, noise_sd_overrides, extra_edges)
        k = len(self._topo_order)
        inv = np.linalg.inv(np.eye(k) - B)
        mu_full = inv @ c
        sigma_full = inv @ np.diag(d) @ inv.T
        sigma_full = 0.5 * (sigma_full + sigma_full.T)

        vars_out = list(observed_vars) if observed_vars is not None else list(self._topo_order)
        idxs = [self._idx[v] for v in vars_out]
        return vars_out, mu_full[idxs], sigma_full[np.ix_(idxs, idxs)]

    def sample_parameter_draws(self, n_draws: int, rng: np.random.Generator) -> List[Dict[Tuple[str, str], float]]:
        draws: List[Dict[Tuple[str, str], float]] = []
        for _ in range(n_draws):
            ov: Dict[Tuple[str, str], float] = {}
            for edge in self._sorted_edges:
                val = self.edges[edge]
                psd = self.edge_prior_sd.get(edge, 0.0)
                ov[edge] = float(val + rng.normal(0.0, psd)) if psd > 0 else float(val)
            draws.append(ov)
        return draws

    def simulate(
        self,
        n: int,
        rng: np.random.Generator,
        observed_vars: Optional[Sequence[str]] = None,
        edge_overrides: Optional[Dict[Tuple[str, str], float]] = None,
        do_interventions: Optional[Dict[str, Tuple[float, float]]] = None,
        noise_sd_overrides: Optional[Dict[str, float]] = None,
        extra_edges: Optional[Dict[Tuple[str, str], float]] = None,
        measurement_reliability: Optional[Dict[str, float]] = None,
        contamination_sd: Optional[Dict[str, float]] = None,
    ) -> pd.DataFrame:
        vars_out, mu, sigma = self.moments(
            observed_vars=observed_vars,
            edge_overrides=edge_overrides,
            do_interventions=do_interventions,
            noise_sd_overrides=noise_sd_overrides,
            extra_edges=extra_edges,
        )
        eigvals = np.linalg.eigvalsh(sigma)
        if np.min(eigvals) < 1e-10:
            sigma = sigma + (1e-8 - min(0.0, float(np.min(eigvals)))) * np.eye(len(vars_out))
        X = rng.multivariate_normal(mu, sigma, size=n)
        df = pd.DataFrame(X, columns=vars_out)
        if measurement_reliability:
            for col, lam in sorted(measurement_reliability.items()):
                if col in df.columns and 0.0 < lam < 1.0:
                    var_true = float(df[col].var())
                    noise_var = var_true * (1.0 - lam) / lam
                    df[col] = df[col] + rng.normal(0.0, math.sqrt(max(noise_var, 1e-12)), size=n)
        if contamination_sd:
            for col, csd in sorted(contamination_sd.items()):
                if col in df.columns and csd > 0:
                    df[col] = df[col] + rng.normal(0.0, float(csd), size=n)
        return df

    def fit_free_dag_correlation(
        self,
        X: np.ndarray,
        observed_vars: Sequence[str],
        do_interventions: Optional[Dict[str, Tuple[float, float]]] = None,
    ) -> Optional[np.ndarray]:
        """Optimize edge weights within THIS SCM's declared DAG structure to match empirical
        correlation matrix of X (separates wrong parameter values from missing edges!)."""
        obs_list = list(observed_vars)
        d = len(obs_list)
        if d < 2 or not self._sorted_edges:
            return None
        R_hat = np.corrcoef(X, rowvar=False)
        R_hat = np.nan_to_num(R_hat, nan=0.0)
        x0 = np.array([float(self.edges[e]) for e in self._sorted_edges], dtype=float)

        def _obj(vec: np.ndarray) -> float:
            ov = {e: float(v) for e, v in zip(self._sorted_edges, vec)}
            _, _, S = self.moments(observed_vars=obs_list, edge_overrides=ov, do_interventions=do_interventions)
            sd = np.sqrt(np.maximum(np.diag(S), 1e-10))
            Rm = S / np.outer(sd, sd)
            return float(np.sum((Rm - R_hat) ** 2)) + 1e-4 * float(np.sum((vec - x0) ** 2))

        res = minimize(_obj, x0, method="BFGS", options={"maxiter": 40})
        ov_best = {e: float(v) for e, v in zip(self._sorted_edges, res.x)}
        _, _, S_best = self.moments(observed_vars=obs_list, edge_overrides=ov_best, do_interventions=do_interventions)
        sd = np.sqrt(np.maximum(np.diag(S_best), 1e-10))
        R_best = S_best / np.outer(sd, sd)
        np.fill_diagonal(R_best, 1.0)
        return 0.5 * (R_best + R_best.T)


@dataclass
class EconomicHypothesis:
    hypothesis_id: str
    name: str
    phenomenon: str
    causal_estimand: CausalEstimand
    mechanism: str
    actors_and_institutions: List[str]
    graph: CausalGraphSpec
    scm: LinearGaussianSCM
    observable_variables: List[str]
    latent_variables: List[str]
    necessary_assumptions: List[Assumption]
    scope_conditions: List[str] = field(default_factory=list)
    potential_falsifiers: List[str] = field(default_factory=list)
    is_composite: bool = False
    component_hypothesis_ids: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "hypothesis_id": self.hypothesis_id,
            "name": self.name,
            "phenomenon": self.phenomenon,
            "causal_estimand": self.causal_estimand.to_dict(),
            "mechanism": self.mechanism,
            "actors_and_institutions": list(self.actors_and_institutions),
            "observable_variables": list(self.observable_variables),
            "latent_variables": list(self.latent_variables),
            "necessary_assumptions": [a.to_dict() for a in self.necessary_assumptions],
            "scope_conditions": list(self.scope_conditions),
            "potential_falsifiers": list(self.potential_falsifiers),
            "is_composite": self.is_composite,
            "component_hypothesis_ids": list(self.component_hypothesis_ids),
            "scm_edges": {f"{u}->{v}": w for (u, v), w in sorted(self.scm.edges.items())},
            "scm_noise_sd": {k: self.scm.noise_sd[k] for k in sorted(self.scm.noise_sd.keys())},
        }


def gaussian_kl_divergence(mu1: np.ndarray, cov1: np.ndarray, mu2: np.ndarray, cov2: np.ndarray) -> float:
    k = len(mu1)
    c1 = 0.5 * (cov1 + cov1.T) + 1e-10 * np.eye(k)
    c2 = 0.5 * (cov2 + cov2.T) + 1e-10 * np.eye(k)
    inv2 = np.linalg.inv(c2)
    diff = mu2 - mu1
    sign1, logdet1 = np.linalg.slogdet(c1)
    sign2, logdet2 = np.linalg.slogdet(c2)
    if sign1 <= 0 or sign2 <= 0:
        return float("inf")
    kl = 0.5 * (np.trace(inv2 @ c1) + float(diff.T @ inv2 @ diff) - k + (logdet2 - logdet1))
    return max(0.0, float(kl))


def build_composite_hypothesis(
    h1: EconomicHypothesis,
    h2: EconomicHypothesis,
    shared_edge_weight_1: float = 0.5,
    shared_edge_weight_2: float = 0.5,
    unique_edge_scale: float = 1.0,
    composite_id: Optional[str] = None,
) -> EconomicHypothesis:
    """Repaired multi-mechanism composite builder (fixes M6 T12 edge-halving & cycle crash!).

    - Shared edges present in BOTH H1 and H2 are blended by `(shared_edge_weight_1, shared_edge_weight_2)`.
    - Unique mechanism edges present in ONLY H1 or ONLY H2 are preserved at `unique_edge_scale`
      (default `1.0`, NOT halved to 0.5!).
    - Opposite-direction edges that would form a directed cycle raise `CompositeCycleError` cleanly.
    """
    nodes = list(dict.fromkeys(h1.scm.nodes + h2.scm.nodes))
    all_edges = sorted(set(h1.scm.edges.keys()) | set(h2.scm.edges.keys()))

    G_test = nx.DiGraph()
    G_test.add_nodes_from(nodes)
    G_test.add_edges_from(all_edges)
    if not nx.is_directed_acyclic_graph(G_test):
        cycles = list(nx.simple_cycles(G_test))[:3]
        raise CompositeCycleError(
            f"Cannot form acyclic composite of '{h1.hypothesis_id}' and '{h2.hypothesis_id}': "
            f"opposing edges induce cycle(s) {cycles}."
        )

    merged_edges: Dict[Tuple[str, str], float] = {}
    merged_priors: Dict[Tuple[str, str], float] = {}
    for e in all_edges:
        in1, in2 = e in h1.scm.edges, e in h2.scm.edges
        if in1 and in2:
            merged_edges[e] = round(shared_edge_weight_1 * h1.scm.edges[e] + shared_edge_weight_2 * h2.scm.edges[e], 6)
            p1, p2 = h1.scm.edge_prior_sd.get(e, 0.0), h2.scm.edge_prior_sd.get(e, 0.0)
            merged_priors[e] = round(math.sqrt((shared_edge_weight_1 * p1) ** 2 + (shared_edge_weight_2 * p2) ** 2 + 0.05 ** 2), 6)
        elif in1:
            merged_edges[e] = round(unique_edge_scale * h1.scm.edges[e], 6)
            merged_priors[e] = round(max(0.05, h1.scm.edge_prior_sd.get(e, 0.0)), 6)
        else:
            merged_edges[e] = round(unique_edge_scale * h2.scm.edges[e], 6)
            merged_priors[e] = round(max(0.05, h2.scm.edge_prior_sd.get(e, 0.0)), 6)

    merged_noise: Dict[str, float] = {}
    for n in nodes:
        s1 = h1.scm.noise_sd.get(n)
        s2 = h2.scm.noise_sd.get(n)
        if s1 is not None and s2 is not None:
            merged_noise[n] = round(0.5 * (s1 + s2), 6)
        else:
            merged_noise[n] = round(float(s1 if s1 is not None else (s2 if s2 is not None else 0.5)), 6)

    obs_vars = list(dict.fromkeys(h1.observable_variables + h2.observable_variables))
    lat_vars = [n for n in nodes if n not in obs_vars]
    cid = composite_id or f"COMPOSITE_{h1.hypothesis_id}_PLUS_{h2.hypothesis_id}"
    merged_graph = CausalGraphSpec(
        name=cid,
        treatment=h1.graph.treatment,
        outcome=h1.graph.outcome,
        observed_nodes=obs_vars,
        unobserved_nodes=lat_vars,
        directed_edges=all_edges,
        instruments=list(dict.fromkeys(h1.graph.instruments + h2.graph.instruments)),
    )
    return EconomicHypothesis(
        hypothesis_id=cid,
        name=f"Simultaneous {h1.name} + {h2.name}",
        phenomenon=h1.phenomenon,
        causal_estimand=h1.causal_estimand,
        mechanism=f"Simultaneously operative mechanisms: ({h1.mechanism}) AND ({h2.mechanism})",
        actors_and_institutions=list(dict.fromkeys(h1.actors_and_institutions + h2.actors_and_institutions)),
        graph=merged_graph,
        scm=LinearGaussianSCM(nodes=nodes, edges=merged_edges, noise_sd=merged_noise, edge_prior_sd=merged_priors),
        observable_variables=obs_vars,
        latent_variables=lat_vars,
        necessary_assumptions=list(h1.necessary_assumptions) + list(h2.necessary_assumptions),
        scope_conditions=list(dict.fromkeys(h1.scope_conditions + h2.scope_conditions)),
        potential_falsifiers=list(dict.fromkeys(h1.potential_falsifiers + h2.potential_falsifiers)),
        is_composite=True,
        component_hypothesis_ids=[h1.hypothesis_id, h2.hypothesis_id],
    )
