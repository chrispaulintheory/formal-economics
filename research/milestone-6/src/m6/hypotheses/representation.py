"""Competing Economic Hypotheses & Structured Causal Estimands (Milestone 6 §8, fixes M5-R10).

Provides:
  1. `CausalEstimand` + `compare_causal_estimands`: semantic structural comparison
     (normalizes wording/notation, compares treatment/outcome/intervention functional/
     horizon integer range/conditioning & mediator set/anticipation/mechanism/institutions).
     Resolves all 5 adversarial cases P1–P5 from ECONOMIC_DISAGREEMENT_AND_EXPERIMENT_DESIGN_AUDIT.md.
  2. `LinearGaussianSCM`: exact closed-form observational, interventional do(X),
     soft-shift, and noisy-proxy distributions + parameter-uncertainty sampling.
  3. `EconomicHypothesis` + `classify_hypothesis_pair` + `build_composite_hypothesis`:
     represents competing AND simultaneously operative (non-mutually-exclusive) explanations,
     classifying incompatibility, observational equivalence, intervention-distinguishability,
     measurement-distinguishability, and institutional-regime distinguishability.
"""
from __future__ import annotations

import math
import re
from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any, Dict, FrozenSet, List, Optional, Sequence, Set, Tuple

import networkx as nx
import numpy as np
import pandas as pd

from ..assumptions.epistemology import Assumption
from ..formal.certificates import CausalGraphSpec


# ---------------------------------------------------------------------------
# 1. Structured Semantic Causal Estimand (fixes M5-R10 P1–P5!)
# ---------------------------------------------------------------------------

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
    raise ValueError(f"Cannot parse horizon '{h}' into integer range (h_start, h_end).")


def _parse_intervention_signature(defn: str, magnitude: Optional[float] = None, unit: Optional[str] = None) -> Tuple[float, str, str]:
    """Normalize intervention string/fields to (signed_magnitude, canonical_unit, canonical_phrase)."""
    norm = _normalize_text_token(defn)
    if magnitude is None:
        m = re.search(r"([+-]?\d+(?:\.\d+)?)", norm)
        mag = float(m.group(1)) if m else 1.0
    else:
        mag = float(magnitude)
    if unit is None:
        if "% gdp" in norm:
            u = "pct_gdp"
        elif "% oil" in norm or "%" in norm:
            u = "pct"
        elif "bp" in norm or "basis point" in norm:
            u = "bp"
        elif "pp" in norm:
            u = "pp"
        else:
            u = "unit"
    else:
        u = _normalize_text_token(unit)
    # Strip magnitude and unit synonyms for semantic residue
    residue = re.sub(r"[+-]?\d+(?:\.\d+)?", "", norm)
    residue = re.sub(r"%\s*gdp|%|quarters?|q\b", "", residue)
    residue = re.sub(r"\s+", " ", residue).strip()
    return (round(mag, 6), u, residue)


@dataclass(frozen=True)
class CausalEstimand:
    """Structured formal causal estimand (never compared by raw string byte-equality)."""
    estimand_id: str
    informal_claim: str
    estimand_type: str  # "forecasting" | "total_causal_effect" | "controlled_direct_effect" | "state_dependent_effect" | "regime_expectation_effect" | "accounting_contribution" | "counterfactual_episode"
    treatment_node: str
    outcome_node: str
    intervention_magnitude: float
    intervention_unit: str
    anticipation_status: str = "unanticipated"  # "unanticipated" | "anticipated_news" | "persistent_regime"
    horizon_range_q: Tuple[int, int] = (0, 4)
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
        intervention_text: str = "+1% GDP",
        horizon: Tuple[int, int] | str = (0, 4),
        conditioning_set: Sequence[str] = (),
        controlled_mediators: Sequence[str] = (),
        anticipation_status: str = "unanticipated",
        mechanism_tag: str = "unspecified",
        aggregation_level: str = "us_aggregate",
        institutional_boundary: str = "sovereign_fiat_us",
        counterfactual_baseline: str = "no_shock_endogenous_policy",
    ) -> "CausalEstimand":
        mag, unit, _ = _parse_intervention_signature(intervention_text)
        h_range = _parse_horizon(horizon)
        # If mediators are conditioned on, a total causal effect becomes a controlled direct effect!
        eff_type = estimand_type
        if controlled_mediators and eff_type == "total_causal_effect":
            eff_type = "controlled_direct_effect"
        return CausalEstimand(
            estimand_id=estimand_id,
            informal_claim=informal_claim,
            estimand_type=eff_type,
            treatment_node=treatment_node.strip().lower(),
            outcome_node=outcome_node.strip().lower(),
            intervention_magnitude=mag,
            intervention_unit=unit,
            anticipation_status=anticipation_status.strip().lower(),
            horizon_range_q=h_range,
            conditioning_set=frozenset(c.strip().lower() for c in conditioning_set),
            controlled_mediators=frozenset(m.strip().lower() for m in controlled_mediators),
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
            "horizon_range_q": list(self.horizon_range_q),
            "conditioning_set": sorted(self.conditioning_set),
            "controlled_mediators": sorted(self.controlled_mediators),
            "mechanism_tag": self.mechanism_tag,
            "aggregation_level": self.aggregation_level,
            "institutional_boundary": self.institutional_boundary,
            "counterfactual_baseline": self.counterfactual_baseline,
        }


def compare_causal_estimands(e1: CausalEstimand, e2: CausalEstimand) -> Dict[str, Any]:
    """Semantically compare two structured `CausalEstimand` objects (fixes P1–P5 5/5!)."""
    divergences: Dict[str, Any] = {}
    fields_to_check = [
        ("estimand_type", e1.estimand_type, e2.estimand_type),
        ("treatment_node", e1.treatment_node, e2.treatment_node),
        ("outcome_node", e1.outcome_node, e2.outcome_node),
        ("intervention_magnitude", e1.intervention_magnitude, e2.intervention_magnitude),
        ("intervention_unit", e1.intervention_unit, e2.intervention_unit),
        ("anticipation_status", e1.anticipation_status, e2.anticipation_status),
        ("horizon_range_q", e1.horizon_range_q, e2.horizon_range_q),
        ("conditioning_set", sorted(e1.conditioning_set), sorted(e2.conditioning_set)),
        ("controlled_mediators", sorted(e1.controlled_mediators), sorted(e2.controlled_mediators)),
        ("mechanism_tag", e1.mechanism_tag, e2.mechanism_tag),
        ("aggregation_level", e1.aggregation_level, e2.aggregation_level),
        ("institutional_boundary", e1.institutional_boundary, e2.institutional_boundary),
        ("counterfactual_baseline", e1.counterfactual_baseline, e2.counterfactual_baseline),
    ]
    for fname, v1, v2 in fields_to_check:
        if v1 != v2:
            divergences[fname] = {"estimand_1": v1, "estimand_2": v2}

    interchangeable = len(divergences) == 0
    # Check whether one is simply a sign-flipped or scaled version of the same linear estimand
    same_except_scale = (
        set(divergences.keys()) == {"intervention_magnitude"}
        and e1.intervention_magnitude != 0
        and e2.intervention_magnitude != 0
    )
    return {
        "estimand_1": e1.estimand_id,
        "estimand_2": e2.estimand_id,
        "interchangeable": interchangeable,
        "linearly_rescalable_only": same_except_scale,
        "divergences": divergences,
    }


# ---------------------------------------------------------------------------
# 2. Executable Linear-Gaussian Structural Causal Model (SCM)
# ---------------------------------------------------------------------------

@dataclass
class LinearGaussianSCM:
    """Linear-Gaussian Structural Causal Model: V = B V + intercept + eps, eps ~ N(0, diag(noise_sd^2)).

    Supports:
      - Exact closed-form observational moments (mu, Sigma)
      - Exact surgical intervention do(X ~ N(m, v))
      - Exact soft shift / policy regime perturbation
      - Parameter uncertainty draws (prior over structural edge coefficients)
      - Synthetic data generation for controlled evaluation and BOED
    """
    nodes: List[str]
    edges: Dict[Tuple[str, str], float]  # (parent, child) -> structural coefficient
    noise_sd: Dict[str, float]
    intercepts: Dict[str, float] = field(default_factory=dict)
    edge_prior_sd: Dict[Tuple[str, str], float] = field(default_factory=dict)

    def __post_init__(self) -> None:
        G = nx.DiGraph()
        G.add_nodes_from(self.nodes)
        G.add_edges_from(self.edges.keys())
        if not nx.is_directed_acyclic_graph(G):
            raise ValueError("LinearGaussianSCM must be a DAG.")
        self._topo_order = list(nx.topological_sort(G))
        self._idx = {n: i for i, n in enumerate(self._topo_order)}

    @property
    def topo_order(self) -> List[str]:
        return list(self._topo_order)

    def _matrices(
        self,
        edge_overrides: Optional[Dict[Tuple[str, str], float]] = None,
        do_interventions: Optional[Dict[str, Tuple[float, float]]] = None,
        noise_sd_overrides: Optional[Dict[str, float]] = None,
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Return (B, c, D_diag) in topological order."""
        k = len(self._topo_order)
        B = np.zeros((k, k), dtype=float)
        c = np.zeros(k, dtype=float)
        d = np.zeros(k, dtype=float)

        eff_edges = dict(self.edges)
        if edge_overrides:
            eff_edges.update(edge_overrides)
        eff_noise = dict(self.noise_sd)
        if noise_sd_overrides:
            eff_noise.update(noise_sd_overrides)

        for i, n in enumerate(self._topo_order):
            c[i] = float(self.intercepts.get(n, 0.0))
            d[i] = float(eff_noise.get(n, 1.0)) ** 2

        for (u, v), coef in eff_edges.items():
            if u in self._idx and v in self._idx:
                B[self._idx[v], self._idx[u]] = float(coef)

        # Surgical do-intervention: sever incoming edges into target and set distribution N(mean, var)!
        if do_interventions:
            for target, (mean_val, sd_val) in do_interventions.items():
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
    ) -> Tuple[List[str], np.ndarray, np.ndarray]:
        """Exact closed-form (var_names, mu, Sigma) for `observed_vars`."""
        B, c, d = self._matrices(edge_overrides, do_interventions, noise_sd_overrides)
        k = len(self._topo_order)
        inv = np.linalg.inv(np.eye(k) - B)
        mu_full = inv @ c
        sigma_full = inv @ np.diag(d) @ inv.T
        sigma_full = 0.5 * (sigma_full + sigma_full.T)

        vars_out = list(observed_vars) if observed_vars is not None else list(self._topo_order)
        idxs = [self._idx[v] for v in vars_out]
        return vars_out, mu_full[idxs], sigma_full[np.ix_(idxs, idxs)]

    def total_causal_effect(self, treatment: str, outcome: str, edge_overrides: Optional[Dict[Tuple[str, str], float]] = None) -> float:
        """Exact total causal effect dE[outcome | do(treatment = x)] / dx."""
        if treatment not in self._idx or outcome not in self._idx:
            return 0.0
        B, _, _ = self._matrices(edge_overrides=edge_overrides)
        # Sever incoming edges into treatment so only outgoing causal paths count
        B_do = B.copy()
        B_do[self._idx[treatment], :] = 0.0
        inv = np.linalg.inv(np.eye(len(self._topo_order)) - B_do)
        return float(inv[self._idx[outcome], self._idx[treatment]])

    def sample_parameter_draws(self, n_draws: int, rng: np.random.Generator) -> List[Dict[Tuple[str, str], float]]:
        """Draw edge-coefficient vectors from parameter uncertainty priors (preserving sign when prior SD is small)."""
        draws: List[Dict[Tuple[str, str], float]] = []
        for _ in range(n_draws):
            ov: Dict[Tuple[str, str], float] = {}
            for edge, val in self.edges.items():
                psd = self.edge_prior_sd.get(edge, 0.0)
                if psd > 0:
                    ov[edge] = float(val + rng.normal(0.0, psd))
                else:
                    ov[edge] = float(val)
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
        measurement_reliability: Optional[Dict[str, float]] = None,
        contamination_sd: Optional[Dict[str, float]] = None,
    ) -> pd.DataFrame:
        """Simulate `n` i.i.d. observations from the SCM (optionally with proxy noise & contamination)."""
        vars_out, mu, sigma = self.moments(
            observed_vars=observed_vars,
            edge_overrides=edge_overrides,
            do_interventions=do_interventions,
            noise_sd_overrides=noise_sd_overrides,
        )
        # Regularize covariance for numerical safety
        eigvals = np.linalg.eigvalsh(sigma)
        if np.min(eigvals) < 1e-10:
            sigma = sigma + (1e-8 - min(0.0, float(np.min(eigvals)))) * np.eye(len(vars_out))
        X = rng.multivariate_normal(mu, sigma, size=n)
        df = pd.DataFrame(X, columns=vars_out)

        # Apply measurement error (attenuation reliability lambda = Var(true) / Var(proxy))
        if measurement_reliability:
            for col, lam in measurement_reliability.items():
                if col in df.columns and 0.0 < lam < 1.0:
                    var_true = float(df[col].var())
                    noise_var = var_true * (1.0 - lam) / lam
                    df[col] = df[col] + rng.normal(0.0, math.sqrt(max(noise_var, 1e-12)), size=n)

        # Apply contaminating mechanism noise
        if contamination_sd:
            for col, csd in contamination_sd.items():
                if col in df.columns and csd > 0:
                    df[col] = df[col] + rng.normal(0.0, float(csd), size=n)

        return df


# ---------------------------------------------------------------------------
# 3. Competing Economic Hypothesis Representation & Pairwise Classification
# ---------------------------------------------------------------------------

class HypothesisRelationship(str, Enum):
    MATHEMATICALLY_INCOMPATIBLE = "MATHEMATICALLY_INCOMPATIBLE"
    MATHEMATICALLY_COMPATIBLE_SIMULTANEOUS = "MATHEMATICALLY_COMPATIBLE_SIMULTANEOUS"
    OBSERVATIONALLY_EQUIVALENT_ON_CURRENT_VARS = "OBSERVATIONALLY_EQUIVALENT_ON_CURRENT_VARS"
    DISTINGUISHABLE_OBSERVATIONALLY = "DISTINGUISHABLE_OBSERVATIONALLY"
    DISTINGUISHABLE_UNDER_INTERVENTION = "DISTINGUISHABLE_UNDER_INTERVENTION"
    DISTINGUISHABLE_WITH_ADDITIONAL_MEASUREMENTS = "DISTINGUISHABLE_WITH_ADDITIONAL_MEASUREMENTS"
    DISTINGUISHABLE_UNDER_INSTITUTIONAL_VARIATION = "DISTINGUISHABLE_UNDER_INSTITUTIONAL_VARIATION"


@dataclass
class EconomicHypothesis:
    """Common structured representation for competing (or simultaneously operative) economic explanations."""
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
    predicted_observations: Dict[str, str] = field(default_factory=dict)
    predicted_interventions: Dict[str, str] = field(default_factory=dict)
    scope_conditions: List[str] = field(default_factory=list)
    potential_falsifiers: List[str] = field(default_factory=list)
    alternative_explanations: List[str] = field(default_factory=list)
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
            "predicted_observations": dict(self.predicted_observations),
            "predicted_interventions": dict(self.predicted_interventions),
            "scope_conditions": list(self.scope_conditions),
            "potential_falsifiers": list(self.potential_falsifiers),
            "alternative_explanations": list(self.alternative_explanations),
            "is_composite": self.is_composite,
            "component_hypothesis_ids": list(self.component_hypothesis_ids),
            "scm_edges": {f"{u}->{v}": w for (u, v), w in self.scm.edges.items()},
            "scm_noise_sd": dict(self.scm.noise_sd),
        }


def gaussian_kl_divergence(mu1: np.ndarray, cov1: np.ndarray, mu2: np.ndarray, cov2: np.ndarray) -> float:
    """Exact KL(N(mu1, cov1) || N(mu2, cov2)) in nats (non-negative)."""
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


def classify_hypothesis_pair(
    h1: EconomicHypothesis,
    h2: EconomicHypothesis,
    current_observed_vars: Sequence[str],
    candidate_additional_vars: Optional[Sequence[str]] = None,
    candidate_intervention_targets: Optional[Sequence[str]] = None,
    kl_equiv_tol: float = 1e-3,
) -> Dict[str, Any]:
    """Analyze the exact mathematical, observational, interventional, measurement,
    and institutional relationship between two competing hypotheses."""
    shared_curr = [v for v in current_observed_vars if v in h1.scm.topo_order and v in h2.scm.topo_order]
    relations: List[HypothesisRelationship] = []

    # 1. Mathematical compatibility vs incompatibility on shared causal edges
    incompatible_edges: List[str] = []
    for edge in set(h1.scm.edges.keys()) & set(h2.scm.edges.keys()):
        if h1.scm.edges[edge] * h2.scm.edges[edge] < 0:
            incompatible_edges.append(f"{edge[0]}->{edge[1]} ({h1.scm.edges[edge]:+.2f} vs {h2.scm.edges[edge]:+.2f})")
    if incompatible_edges and set(h1.scope_conditions) == set(h2.scope_conditions):
        relations.append(HypothesisRelationship.MATHEMATICALLY_INCOMPATIBLE)
    else:
        relations.append(HypothesisRelationship.MATHEMATICALLY_COMPATIBLE_SIMULTANEOUS)

    # 2. Observational equivalence on currently observed variables
    _, mu1, s1 = h1.scm.moments(shared_curr)
    _, mu2, s2 = h2.scm.moments(shared_curr)
    sym_kl_obs = 0.5 * (gaussian_kl_divergence(mu1, s1, mu2, s2) + gaussian_kl_divergence(mu2, s2, mu1, s1))
    obs_equiv = sym_kl_obs < kl_equiv_tol
    if obs_equiv:
        relations.append(HypothesisRelationship.OBSERVATIONALLY_EQUIVALENT_ON_CURRENT_VARS)
    else:
        relations.append(HypothesisRelationship.DISTINGUISHABLE_OBSERVATIONALLY)

    # 3. Intervention distinguishability
    int_divs: Dict[str, float] = {}
    targets = list(candidate_intervention_targets or [h1.causal_estimand.treatment_node])
    for tgt in targets:
        if tgt in h1.scm.topo_order and tgt in h2.scm.topo_order:
            _, m1i, s1i = h1.scm.moments(shared_curr, do_interventions={tgt: (0.0, 1.5)})
            _, m2i, s2i = h2.scm.moments(shared_curr, do_interventions={tgt: (0.0, 1.5)})
            kl_i = 0.5 * (gaussian_kl_divergence(m1i, s1i, m2i, s2i) + gaussian_kl_divergence(m2i, s2i, m1i, s1i))
            int_divs[tgt] = round(kl_i, 5)
    if obs_equiv and any(v > 0.02 for v in int_divs.values()):
        relations.append(HypothesisRelationship.DISTINGUISHABLE_UNDER_INTERVENTION)

    # 4. Additional-measurement distinguishability
    meas_divs: Dict[str, float] = {}
    extra_vars = list(candidate_additional_vars or sorted((set(h1.scm.topo_order) & set(h2.scm.topo_order)) - set(shared_curr)))
    for ev in extra_vars:
        if ev in h1.scm.topo_order and ev in h2.scm.topo_order:
            aug = list(dict.fromkeys(list(shared_curr) + [ev]))
            _, m1m, s1m = h1.scm.moments(aug)
            _, m2m, s2m = h2.scm.moments(aug)
            kl_m = 0.5 * (gaussian_kl_divergence(m1m, s1m, m2m, s2m) + gaussian_kl_divergence(m2m, s2m, m1m, s1m))
            meas_divs[ev] = round(kl_m, 5)
    if obs_equiv and any(v > 0.02 for v in meas_divs.values()):
        relations.append(HypothesisRelationship.DISTINGUISHABLE_WITH_ADDITIONAL_MEASUREMENTS)

    # 5. Institutional variation distinguishability
    inst_diff = sorted(set(h1.actors_and_institutions) ^ set(h2.actors_and_institutions))
    if inst_diff:
        relations.append(HypothesisRelationship.DISTINGUISHABLE_UNDER_INSTITUTIONAL_VARIATION)

    return {
        "hypothesis_1": h1.hypothesis_id,
        "hypothesis_2": h2.hypothesis_id,
        "relationships": [r.value for r in relations],
        "observationally_equivalent_on_current_vars": obs_equiv,
        "sym_kl_observational": round(sym_kl_obs, 6),
        "intervention_sym_kl": int_divs,
        "additional_measurement_sym_kl": meas_divs,
        "incompatible_edges": incompatible_edges,
        "institutional_differences": inst_diff,
    }


def build_composite_hypothesis(
    h1: EconomicHypothesis,
    h2: EconomicHypothesis,
    weight_1: float = 0.5,
    weight_2: float = 0.5,
    composite_id: Optional[str] = None,
) -> EconomicHypothesis:
    """Construct a simultaneously operative multi-mechanism composite hypothesis H_{1+2}.

    Supports Directive §8: economic mechanisms need NOT be mutually exclusive.
    Combines node sets, merges structural equations (blending shared edges while preserving
    unique mechanism pathways), and merges assumptions and graphs.
    """
    nodes = list(dict.fromkeys(h1.scm.nodes + h2.scm.nodes))
    all_edge_keys = set(h1.scm.edges.keys()) | set(h2.scm.edges.keys())
    merged_edges: Dict[Tuple[str, str], float] = {}
    merged_priors: Dict[Tuple[str, str], float] = {}
    for e in all_edge_keys:
        v1 = h1.scm.edges.get(e, 0.0)
        v2 = h2.scm.edges.get(e, 0.0)
        if e in h1.scm.edges and e in h2.scm.edges:
            merged_edges[e] = round(weight_1 * v1 + weight_2 * v2, 6)
        else:
            merged_edges[e] = round(weight_1 * v1 + weight_2 * v2, 6)
        p1 = h1.scm.edge_prior_sd.get(e, 0.0)
        p2 = h2.scm.edge_prior_sd.get(e, 0.0)
        merged_priors[e] = round(math.sqrt((weight_1 * p1) ** 2 + (weight_2 * p2) ** 2 + 0.05 ** 2), 6)

    merged_noise: Dict[str, float] = {}
    for n in nodes:
        s1 = h1.scm.noise_sd.get(n, 0.5)
        s2 = h2.scm.noise_sd.get(n, 0.5)
        merged_noise[n] = round(math.sqrt(weight_1 * s1 ** 2 + weight_2 * s2 ** 2), 6)

    obs_vars = list(dict.fromkeys(h1.observable_variables + h2.observable_variables))
    lat_vars = [n for n in nodes if n not in obs_vars]
    cid = composite_id or f"COMPOSITE_{h1.hypothesis_id}_PLUS_{h2.hypothesis_id}"
    merged_graph = CausalGraphSpec(
        name=cid,
        treatment=h1.graph.treatment,
        outcome=h1.graph.outcome,
        observed_nodes=obs_vars,
        unobserved_nodes=lat_vars,
        directed_edges=sorted(merged_edges.keys()),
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
        alternative_explanations=[h1.hypothesis_id, h2.hypothesis_id],
        is_composite=True,
        component_hypothesis_ids=[h1.hypothesis_id, h2.hypothesis_id],
    )
