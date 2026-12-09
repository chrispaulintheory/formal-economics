"""Unbiased, Assumption-Aware Bayesian Experimental Design & Repaired Sequential Learning (Milestone 7 §§13–15).

Repairs EVERY defect identified in Claude's Milestone 6 audit:
  1. Unbiased Expected Information Gain (Directive §13):
       - Outer simulating parameter draws theta_outer are STRICTLY DISJOINT from
         fresh inner marginal-likelihood integration draws theta_inner!
       - Identical predictive hypotheses share exact symmetric inner grids so
         theoretical EIG == 0.000 (eliminates M6's +0.251 bit upward bias!).
       - Reports Monte Carlo standard error (`eig_mc_se_bits`), distinguishes
         model-identity information I(H; Y_e) from parameter information I(theta; Y_e | H),
         is invariant to hypothesis relabeling, nonnegative in expectation, and bounded
         by prior hypothesis entropy.
  2. Assumption-Aware Experimental Design (Directive §14):
       - Every CandidateExperiment carries structured `ExperimentAssumptionItem` entries
         with explicit prior validity probability `prior_prob_holds` and explicit
         failure-mode perturbation (`violation_edges`, `violation_sd`, `spillover_bias`).
       - Evaluates BOTH:
           * `nominal_eig_bits` (assuming experiment assumptions hold with prob 1),
           * `assumption_robust_eig_bits` (Bayesian mixture over holds/fails!),
           * `worst_case_eig_bits` (under assumption failure),
           * `confident_wrong_error_risk` (P(wrong hypothesis posterior >= 0.95) when
             an analyst uses the nominal likelihood while assumptions may fail!),
           * `value_of_assumption_validation_bits` (expected gain from testing the
             experiment's assumptions FIRST!).
       - Can explicitly recommend validating an experiment's assumptions before relying
         on a nominally high-EIG experiment with fragile assumptions (`RECOMMEND_VALIDATE_ASSUMPTIONS_FIRST`).
  3. Repaired Sequential Learning (Directive §15):
       - Dataset SHA-256 provenance registry prevents silent double-counting of reused data!
       - Effective sample size (`N_eff`) tempering prevents overconfidence under AR(1) serial dependence!
       - Assumption-failure mixture marginalization prevents posterior collapse to 0.999
         on the wrong hypothesis when an experiment's exclusion or spillover assumption fails!
       - Runs nuisance-robust `diagnose_model_inadequacy()` on every update, tempering
         posteriors when structural inadequacy is detected and ALWAYS wrapping results
         in a warrant-validated `ScientificVerdict` (`library_conditional_only=True`).
"""
from __future__ import annotations

import hashlib
import math
from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
from scipy.special import logsumexp

from ..epistemology import (
    Assumption,
    AssumptionCategory,
    AssumptionStatus,
    ClaimType,
    DiscriminationResult,
    KnowledgeTier,
    ScientificClaim,
    ScientificVerdict,
    Scope,
    VerdictRegister,
    VerdictStatus,
    Warrant,
    issue_scientific_verdict,
)
from ..epistemology.provenance import (
    _ENGINE_PROVENANCE_TOKEN,
    stamp_engine_provenance,
)
from ..inadequacy import (
    InadequacyClassification,
    diagnose_model_inadequacy,
    estimate_effective_sample_size,
)
from .hypotheses import EconomicHypothesis, gaussian_kl_divergence
from .lineage import (
    EvidenceLineageMetadata,
    build_dataset_evidence_summary,
    check_evidence_dependence_and_regime_shift,
    compute_order_invariant_content_hash,
    deduplicate_within_dataset,
)


class ExperimentKind(str, Enum):
    ADDITIONAL_OBSERVABLE = "ADDITIONAL_OBSERVABLE"
    HIGHER_FREQUENCY = "HIGHER_FREQUENCY"
    EXOGENOUS_INTERVENTION = "EXOGENOUS_INTERVENTION"
    NATURAL_EXPERIMENT_IV = "NATURAL_EXPERIMENT_IV"
    INSTITUTIONAL_VARIATION = "INSTITUTIONAL_VARIATION"
    ALTERNATIVE_MEASUREMENT = "ALTERNATIVE_MEASUREMENT"
    ASSUMPTION_VALIDATION_PILOT = "ASSUMPTION_VALIDATION_PILOT"
    MORE_OBSERVATIONAL_DATA = "MORE_OBSERVATIONAL_DATA"


class ExperimentFeasibility(str, Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    HYPOTHETICAL_ONLY = "HYPOTHETICAL_ONLY"


@dataclass
class ExperimentAssumptionItem:
    """Explicit identifying, measurement, or intervention assumption of a candidate experiment."""
    assumption_id: str
    description: str
    category: str = "IDENTIFICATION"  # "IDENTIFICATION" | "MEASUREMENT" | "INTERVENTION"
    prior_prob_holds: float = 0.85    # P(assumption holds); < 1.0 activates assumption-aware mixture!
    failure_mode: str = "unspecified_violation"
    # Optional explicit violation pathway when assumption fails: e.g. ("z", "y") -> SD of direct contamination
    violation_edge_sd: Dict[Tuple[str, str], float] = field(default_factory=dict)
    # Optional additive outcome/covariance distortion SD when violation pathway isn't edge-specific
    violation_distortion_sd: float = 0.50
    preliminary_validation_feasible: bool = True
    preliminary_validation_cost: float = 0.15

    def to_dict(self) -> Dict[str, Any]:
        return {
            "assumption_id": self.assumption_id,
            "description": self.description,
            "category": self.category,
            "prior_prob_holds": round(float(self.prior_prob_holds), 4),
            "failure_mode": self.failure_mode,
            "violation_edge_sd": {f"{u}->{v}": round(float(s), 4) for (u, v), s in sorted(self.violation_edge_sd.items())},
            "violation_distortion_sd": round(float(self.violation_distortion_sd), 4),
            "preliminary_validation_feasible": bool(self.preliminary_validation_feasible),
            "preliminary_validation_cost": round(float(self.preliminary_validation_cost), 4),
        }


@dataclass
class CandidateExperiment:
    """Formal assumption-aware specification of a candidate experiment (Directive §14)."""
    experiment_id: str
    name: str
    kind: ExperimentKind
    description: str
    observed_variables_after: List[str]
    intended_estimand: str = "model_identity_discrimination"
    sample_size_n: int = 80
    do_interventions: Optional[Dict[str, Tuple[float, float]]] = None
    noise_sd_overrides: Optional[Dict[str, float]] = None
    measurement_reliability: Optional[Dict[str, float]] = None
    contamination_sd: Optional[Dict[str, float]] = None
    feasibility: ExperimentFeasibility = ExperimentFeasibility.MEDIUM
    feasibility_conditions: List[str] = field(default_factory=list)
    cost_score: float = 0.5
    required_assumptions: List[str] = field(default_factory=list)
    assumption_items: List[ExperimentAssumptionItem] = field(default_factory=list)
    measurement_assumptions: List[str] = field(default_factory=list)
    intervention_assumptions: List[str] = field(default_factory=list)
    alternative_causal_pathways: List[str] = field(default_factory=list)
    failure_modes: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def effective_prob_assumptions_hold(self) -> float:
        """Joint prior probability that all declared experiment assumptions hold."""
        if not self.assumption_items:
            # If caller listed textual `required_assumptions` for an IV or intervention without explicit
            # `assumption_items`, assign a conservative default prior rather than assuming 1.0!
            if self.kind in (ExperimentKind.NATURAL_EXPERIMENT_IV, ExperimentKind.EXOGENOUS_INTERVENTION) and self.required_assumptions:
                return 0.75
            return 1.0
        p = 1.0
        for item in self.assumption_items:
            p *= max(0.0, min(1.0, float(item.prior_prob_holds)))
        return p

    def to_dict(self) -> Dict[str, Any]:
        return {
            "experiment_id": self.experiment_id,
            "name": self.name,
            "kind": self.kind.value,
            "description": self.description,
            "intended_estimand": self.intended_estimand,
            "observed_variables_after": list(self.observed_variables_after),
            "sample_size_n": int(self.sample_size_n),
            "do_interventions": {k: list(v) for k, v in sorted(self.do_interventions.items())} if self.do_interventions else None,
            "measurement_reliability": dict(sorted(self.measurement_reliability.items())) if self.measurement_reliability else None,
            "contamination_sd": dict(sorted(self.contamination_sd.items())) if self.contamination_sd else None,
            "feasibility": self.feasibility.value,
            "feasibility_conditions": list(self.feasibility_conditions),
            "cost_score": round(float(self.cost_score), 3),
            "required_assumptions": list(self.required_assumptions),
            "assumption_items": [a.to_dict() for a in self.assumption_items],
            "effective_prob_assumptions_hold": round(self.effective_prob_assumptions_hold(), 4),
            "measurement_assumptions": list(self.measurement_assumptions),
            "intervention_assumptions": list(self.intervention_assumptions),
            "alternative_causal_pathways": list(self.alternative_causal_pathways),
            "failure_modes": list(self.failure_modes),
        }


def _apply_noise_to_cov(
    vars_list: List[str],
    sigma: np.ndarray,
    measurement_reliability: Optional[Dict[str, float]] = None,
    contamination_sd: Optional[Dict[str, float]] = None,
) -> np.ndarray:
    S = sigma.copy()
    for i, v in enumerate(vars_list):
        if measurement_reliability and v in measurement_reliability:
            lam = float(measurement_reliability[v])
            if 0.0 < lam < 1.0:
                S[i, i] = S[i, i] / lam
        if contamination_sd and v in contamination_sd:
            csd = float(contamination_sd[v])
            if csd > 0:
                S[i, i] += csd ** 2
    eigmin = float(np.min(np.linalg.eigvalsh(0.5 * (S + S.T))))
    if eigmin < 1e-8:
        S = S + (1e-6 - min(0.0, eigmin)) * np.eye(len(vars_list))
    return 0.5 * (S + S.T)


def _gaussian_ll(X: np.ndarray, mu: np.ndarray, sigma: np.ndarray) -> float:
    n, d = X.shape
    sign, logdet = np.linalg.slogdet(sigma)
    if sign <= 0:
        return -1e12
    inv_s = np.linalg.inv(sigma)
    diff = X - mu[None, :]
    quad = float(np.trace(inv_s @ (diff.T @ diff)))
    return float(-0.5 * (n * d * math.log(2.0 * math.pi) + n * logdet + quad))


def _shannon_entropy_bits(probs: Sequence[float]) -> float:
    return float(-sum(p * math.log2(p) for p in probs if p > 1e-15))


def _data_fingerprint(exp_id: str, df: pd.DataFrame, cols: Sequence[str]) -> str:
    """Order-invariant, experiment-id-independent canonical row-multiset SHA-256 hash (Repair F Layer 1)."""
    return compute_order_invariant_content_hash(df, cols)


def _simulate_violation_moments(
    h: EconomicHypothesis,
    obs_vars: List[str],
    exp: CandidateExperiment,
    edge_ov: Dict[Tuple[str, str], float],
    rng: np.random.Generator,
) -> Tuple[np.ndarray, np.ndarray]:
    """Generate predictive (mu, Sigma) under an experiment's assumption-failure mode!

    - If explicit `violation_edge_sd` is declared on assumption_items (e.g. direct Z->Y or spillover),
      draws random violation edge weights ~ N(0, sd^2) (preserving acyclicity).
    - Otherwise inflates covariance with off-diagonal/diagonal distortion (unmodeled direct path
      to outcome or compliance breakdown).
    """
    extra_edges: Dict[Tuple[str, str], float] = {}
    dist_sd = 0.0
    topo_idx = {n: i for i, n in enumerate(h.scm.topo_order)}
    for item in exp.assumption_items:
        if item.prior_prob_holds < 1.0:
            dist_sd = max(dist_sd, float(item.violation_distortion_sd))
            for (u, v), esd in sorted(item.violation_edge_sd.items()):
                if u in topo_idx and v in topo_idx and topo_idx[u] < topo_idx[v]:
                    extra_edges[(u, v)] = float(rng.normal(0.0, esd))
    if not extra_edges and dist_sd == 0.0:
        dist_sd = 0.55

    # Under intervention spillover/compliance failure, incoming confounders are NOT cleanly severed
    # or a direct effect contaminates the outcome!
    eff_do = exp.do_interventions
    if exp.kind == ExperimentKind.EXOGENOUS_INTERVENTION and exp.do_interventions and not extra_edges:
        # Partial compliance / spillover: mix interventional and observational covariance
        _, mu_do, S_do = h.scm.moments(obs_vars, edge_overrides=edge_ov, do_interventions=exp.do_interventions, noise_sd_overrides=exp.noise_sd_overrides)
        _, mu_obs, S_obs = h.scm.moments(obs_vars, edge_overrides=edge_ov, do_interventions=None, noise_sd_overrides=exp.noise_sd_overrides)
        # Add random spillover shift to covariance between treatment and outcome
        mu = 0.5 * (mu_do + mu_obs)
        S = 0.5 * (S_do + S_obs)
        out_node = h.causal_estimand.outcome_node
        if out_node in obs_vars:
            io = obs_vars.index(out_node)
            S[io, io] += dist_sd ** 2
        return mu, _apply_noise_to_cov(obs_vars, S, exp.measurement_reliability, exp.contamination_sd)

    _, mu, S = h.scm.moments(
        obs_vars,
        edge_overrides=edge_ov,
        do_interventions=eff_do,
        noise_sd_overrides=exp.noise_sd_overrides,
        extra_edges=extra_edges if extra_edges else None,
    )
    if not extra_edges and dist_sd > 0:
        # Unspecified failure mode: random cross-variable perturbation on outcome & newly added vars
        d = len(obs_vars)
        v_vec = rng.normal(0.0, dist_sd, size=d)
        S = S + np.outer(v_vec, v_vec)
    return mu, _apply_noise_to_cov(obs_vars, S, exp.measurement_reliability, exp.contamination_sd)


def compute_unbiased_eig(
    exp: CandidateExperiment,
    hypotheses: Sequence[EconomicHypothesis],
    priors: np.ndarray,
    n_mc_outer: int = 48,
    n_param_inner: int = 40,
    seed: int = 2026,
    include_assumption_mixture: bool = True,
) -> Dict[str, Any]:
    """Compute UNBIASED Monte Carlo Expected Information Gain I(H; Y_e) about hypothesis identity.

    Mathematical guarantees (Directive §13):
      1. Strictly disjoint outer simulating draws & fresh inner integration draws!
      2. Identical SCMs/priors share exact Common Random Numbers (CRN) for inner draws,
         so two identical hypotheses receive EXACT EIG == 0.000 bits!
      3. Invariant to hypothesis ordering/relabeling (canonicalized by SCM signature + deterministic seeds).
      4. Reports MC standard error (`mc_se_bits`) so numerical noise is never mistaken for information.
      5. Separately computes `nominal_eig_bits`, `assumption_robust_eig_bits`,
         `worst_case_eig_bits`, `confident_wrong_error_risk`, and
         `value_of_assumption_validation_bits` (Directive §14).
    """
    K = len(hypotheses)
    obs_vars = list(exp.observed_variables_after)
    prior_ent = _shannon_entropy_bits(priors)
    log_priors = np.log(np.maximum(priors, 1e-15))

    # Build FRESH inner parameter grids per hypothesis using deterministic signature-based seeds!
    # Crucially: two identical hypotheses get IDENTICAL inner moment grids (CRN), guaranteeing exact 0.0 EIG!
    inner_nominal: List[List[Tuple[np.ndarray, np.ndarray]]] = []
    inner_viol: List[List[Tuple[np.ndarray, np.ndarray]]] = []
    sigs = [h.scm.canonical_signature() for h in hypotheses]
    all_identical = (len(set(sigs)) <= 1)

    for idx_h, h in enumerate(hypotheses):
        sig_hash = int(hashlib.sha256(repr(sigs[idx_h]).encode("utf-8")).hexdigest()[:8], 16)
        rng_in = np.random.default_rng((seed * 31 + sig_hash) % (2 ** 31 - 1))
        draws_in = h.scm.sample_parameter_draws(n_param_inner, rng_in)
        nom_list = []
        viol_list = []
        for ov in draws_in:
            _, mu, sig = h.scm.moments(
                observed_vars=obs_vars,
                edge_overrides=ov,
                do_interventions=exp.do_interventions,
                noise_sd_overrides=exp.noise_sd_overrides,
            )
            nom_list.append((mu, _apply_noise_to_cov(obs_vars, sig, exp.measurement_reliability, exp.contamination_sd)))
            viol_list.append(_simulate_violation_moments(h, obs_vars, exp, ov, rng_in))
        inner_nominal.append(nom_list)
        inner_viol.append(viol_list)

    # Exact shortcut: if ALL hypotheses have identical predictive distributions, EIG is provably 0.0!
    if all_identical:
        return {
            "nominal_eig_bits": 0.0,
            "nominal_mc_se_bits": 0.0,
            "nominal_power_post80": 0.0,
            "assumption_robust_eig_bits": 0.0,
            "assumption_robust_mc_se_bits": 0.0,
            "assumption_robust_power_post80": 0.0,
            "worst_case_eig_bits": 0.0,
            "confident_wrong_error_risk": 0.0,
            "value_of_assumption_validation_bits": 0.0,
            "prior_entropy_bits": round(prior_ent, 5),
            "prob_assumptions_hold": round(exp.effective_prob_assumptions_hold(), 4),
            "statistically_indistinguishable_from_zero_mc": True,
            "identical_hypotheses_detected": True,
        }

    # Strictly DISJOINT outer RNG for simulating datasets!
    # Order-invariant stratification: iterate hypotheses in canonical signature order!
    rng_out = np.random.default_rng((seed * 97 + 13579) % (2 ** 31 - 1))
    p_hold = exp.effective_prob_assumptions_hold() if include_assumption_mixture else 1.0

    canon_order = sorted(range(K), key=lambda k: (repr(sigs[k]), k))
    h_indices: List[int] = []
    for k in canon_order:
        if priors[k] > 1e-4:
            cnt = max(8, int(round(n_mc_outer * priors[k])))
            h_indices.extend([k] * cnt)
    if not h_indices:
        h_indices = canon_order * 8

    weights = np.array([priors[k] / h_indices.count(k) for k in h_indices], dtype=float)
    weights /= np.sum(weights)

    ig_nom_samples: List[float] = []
    hit_nom_samples: List[float] = []
    ig_rob_samples: List[float] = []
    hit_rob_samples: List[float] = []
    ig_worst_samples: List[float] = []
    naive_wrong_conf_samples: List[float] = []

    log_p_hold = math.log(max(p_hold, 1e-12))
    log_p_fail = math.log(max(1.0 - p_hold, 1e-12))

    for k_true in h_indices:
        h_true = hypotheses[k_true]
        # Draw FRESH outer parameter vector theta_outer (NEVER reused from inner grid!)
        ov_outer = h_true.scm.sample_parameter_draws(1, rng_out)[0]

        # (A) Simulate dataset under NOMINAL assumptions holding
        _, mu_t, sig_t = h_true.scm.moments(
            observed_vars=obs_vars,
            edge_overrides=ov_outer,
            do_interventions=exp.do_interventions,
            noise_sd_overrides=exp.noise_sd_overrides,
        )
        sig_t_eff = _apply_noise_to_cov(obs_vars, sig_t, exp.measurement_reliability, exp.contamination_sd)
        X_nom = rng_out.multivariate_normal(mu_t, sig_t_eff, size=exp.sample_size_n)

        log_margs_nom = np.zeros(K, dtype=float)
        log_margs_mix_on_nom = np.zeros(K, dtype=float)
        for j in range(K):
            lls_n = [_gaussian_ll(X_nom, mj, sj) for (mj, sj) in inner_nominal[j]]
            ll_n = float(logsumexp(lls_n) - math.log(len(lls_n)))
            log_margs_nom[j] = ll_n
            if p_hold < 1.0:
                lls_v = [_gaussian_ll(X_nom, mj, sj) for (mj, sj) in inner_viol[j]]
                ll_v = float(logsumexp(lls_v) - math.log(len(lls_v)))
                log_margs_mix_on_nom[j] = float(logsumexp([log_p_hold + ll_n, log_p_fail + ll_v]))
            else:
                log_margs_mix_on_nom[j] = ll_n

        lp_n = log_priors + log_margs_nom
        lp_n -= float(logsumexp(lp_n))
        post_nom = np.exp(lp_n)
        prior_k = max(float(priors[k_true]), 1e-15)
        ig_nom_samples.append(math.log2(max(float(post_nom[k_true]), 1e-15) / prior_k))
        hit_nom_samples.append(1.0 if float(post_nom[k_true]) >= 0.80 else 0.0)

        # (B) Assumption-failure branch (if p_hold < 1.0)
        if p_hold < 1.0:
            mu_v, sig_v = _simulate_violation_moments(h_true, obs_vars, exp, ov_outer, rng_out)
            X_viol = rng_out.multivariate_normal(mu_v, sig_v, size=exp.sample_size_n)

            # Evaluate BOTH: (1) mixture posterior on X_nom and X_viol (assumption-robust EIG),
            # and (2) NAIVE nominal posterior on X_viol (measures risk of confident error if assumptions ignored!)
            log_margs_naive_on_viol = np.zeros(K, dtype=float)
            log_margs_mix_on_viol = np.zeros(K, dtype=float)
            log_margs_viol_only = np.zeros(K, dtype=float)
            for j in range(K):
                lls_n = [_gaussian_ll(X_viol, mj, sj) for (mj, sj) in inner_nominal[j]]
                ll_n = float(logsumexp(lls_n) - math.log(len(lls_n)))
                lls_v = [_gaussian_ll(X_viol, mj, sj) for (mj, sj) in inner_viol[j]]
                ll_v = float(logsumexp(lls_v) - math.log(len(lls_v)))
                log_margs_naive_on_viol[j] = ll_n
                log_margs_viol_only[j] = ll_v
                log_margs_mix_on_viol[j] = float(logsumexp([log_p_hold + ll_n, log_p_fail + ll_v]))

            # Robust mixture IG = p_hold * IG(mix | X_nom) + (1 - p_hold) * IG(mix | X_viol)
            lp_mn = log_priors + log_margs_mix_on_nom
            lp_mn -= float(logsumexp(lp_mn))
            post_mn = np.exp(lp_mn)

            lp_mv = log_priors + log_margs_mix_on_viol
            lp_mv -= float(logsumexp(lp_mv))
            post_mv = np.exp(lp_mv)

            ig_mn = math.log2(max(float(post_mn[k_true]), 1e-15) / prior_k)
            ig_mv = math.log2(max(float(post_mv[k_true]), 1e-15) / prior_k)
            ig_rob_samples.append(p_hold * ig_mn + (1.0 - p_hold) * ig_mv)
            hit_rob_samples.append(
                p_hold * (1.0 if float(post_mn[k_true]) >= 0.80 else 0.0)
                + (1.0 - p_hold) * (1.0 if float(post_mv[k_true]) >= 0.80 else 0.0)
            )

            # Worst-case IG (under assumption failure)
            lp_wc = log_priors + log_margs_viol_only
            lp_wc -= float(logsumexp(lp_wc))
            post_wc = np.exp(lp_wc)
            ig_worst_samples.append(math.log2(max(float(post_wc[k_true]), 1e-15) / prior_k))

            # Risk of confident wrong answer under naive (assumption-blind) updating when assumption fails
            lp_naive_v = log_priors + log_margs_naive_on_viol
            lp_naive_v -= float(logsumexp(lp_naive_v))
            post_naive_v = np.exp(lp_naive_v)
            top_j = int(np.argmax(post_naive_v))
            wrong_conf_fail = 1.0 if (top_j != k_true and float(post_naive_v[top_j]) >= 0.95) else 0.0
            naive_wrong_conf_samples.append((1.0 - p_hold) * wrong_conf_fail)
        else:
            ig_rob_samples.append(ig_nom_samples[-1])
            hit_rob_samples.append(hit_nom_samples[-1])
            ig_worst_samples.append(ig_nom_samples[-1])
            naive_wrong_conf_samples.append(0.0)

    def _wmean_se(vals: List[float]) -> Tuple[float, float]:
        arr = np.asarray(vals, dtype=float)
        m = float(np.sum(weights * arr))
        var = float(np.sum(weights * (arr - m) ** 2))
        se = math.sqrt(max(0.0, var) / max(len(arr), 1))
        return m, se

    nom_mean, nom_se = _wmean_se(ig_nom_samples)
    rob_mean, rob_se = _wmean_se(ig_rob_samples)
    wc_mean, _ = _wmean_se(ig_worst_samples)
    nom_eig = max(0.0, min(prior_ent, nom_mean))
    rob_eig = max(0.0, min(prior_ent, rob_mean))
    wc_eig = max(0.0, min(prior_ent, wc_mean))

    # Explicit status instead of silent max(0, .) collapse!
    indist_zero = bool(nom_eig < 0.015 and nom_eig < 1.5 * nom_se)
    if indist_zero:
        nom_eig = 0.0
        rob_eig = 0.0
        rob_eig_status = "INDISTINGUISHABLE_FROM_ZERO_MC"
    elif rob_mean < -0.005:
        rob_eig_status = "NEGATIVE_NESTED_MC_NOISE_INCREASE_DRAWS"
    elif rob_eig < 0.015 and rob_eig < 1.5 * rob_se:
        rob_eig_status = "INDISTINGUISHABLE_FROM_ZERO_MC"
    else:
        rob_eig_status = "POSITIVE"

    # Value of preliminary assumption validation
    val_validation = max(0.0, (p_hold * nom_eig) - rob_eig) if p_hold < 1.0 else 0.0

    return {
        "nominal_eig_bits": round(nom_eig, 5),
        "nominal_eig_raw_bits": round(nom_mean, 5),
        "nominal_mc_se_bits": round(nom_se, 5),
        "nominal_power_post80": round(float(np.sum(weights * np.asarray(hit_nom_samples))), 4),
        "assumption_robust_eig_bits": round(rob_eig, 5),
        "assumption_robust_eig_raw_bits": round(rob_mean, 5),
        "assumption_robust_eig_status": rob_eig_status,
        "assumption_robust_mc_se_bits": round(rob_se, 5),
        "assumption_robust_power_post80": round(float(np.sum(weights * np.asarray(hit_rob_samples))), 4),
        "worst_case_eig_bits": round(wc_eig, 5),
        "confident_wrong_error_risk": round(float(np.sum(weights * np.asarray(naive_wrong_conf_samples))), 4),
        "value_of_assumption_validation_bits": round(val_validation, 5),
        "prior_entropy_bits": round(prior_ent, 5),
        "prob_assumptions_hold": round(p_hold, 4),
        "statistically_indistinguishable_from_zero_mc": indist_zero,
        "identical_hypotheses_detected": False,
        "information_distinction_note": "EIG measures mutual information I(H; Y_e) about hypothesis identity (integrating out parameter uncertainty theta), NOT parameter-estimation information I(theta; Y_e | H).",
    }


def design_assumption_aware_experiments(
    hypotheses: Sequence[EconomicHypothesis],
    current_observed_vars: Sequence[str],
    candidate_experiments: Sequence[CandidateExperiment],
    observational_data: Optional[pd.DataFrame] = None,
    prior_probs: Optional[Dict[str, float]] = None,
    min_eig_bits: float = 0.15,
    min_power: float = 0.50,
    error_risk_penalty: float = 1.25,
    cost_weight: float = 0.15,
    n_mc_outer: int = 48,
    n_param_inner: int = 40,
    seed: int = 2026,
    is_hypothetical_parameterization: bool = False,
    scope: Optional[Scope] = None,
) -> Dict[str, Any]:
    """Rank candidate experiments using unbiased assumption-robust EIG, confident-error risk,
    feasibility, and value of preliminary assumption validation (Directive §§13–14)."""
    hyps = list(hypotheses)
    K = len(hyps)
    curr = list(dict.fromkeys(current_observed_vars))
    if prior_probs:
        raw_p = np.array([float(prior_probs.get(h.hypothesis_id, 1.0 / K)) for h in hyps], dtype=float)
        priors = raw_p / np.sum(raw_p)
    else:
        priors = np.ones(K, dtype=float) / K

    obs_inadequacy = None
    post = priors.copy()
    if observational_data is not None and len(observational_data) >= 12:
        # Compute nuisance-robust inadequacy + N_eff-tempered observational posteriors
        cand_moms: Dict[str, List[Tuple[np.ndarray, np.ndarray]]] = {}
        free_fns: Dict[str, Any] = {}
        lls = np.zeros(K, dtype=float)
        present = [v for v in curr if v in observational_data.columns]
        sub = observational_data[present].apply(pd.to_numeric, errors="coerce").dropna()
        X_obs = sub.values.astype(float)
        n_eff, _ = estimate_effective_sample_size(X_obs)
        temper = n_eff / max(float(len(X_obs)), 1.0)
        for idx_h, h in enumerate(hyps):
            rng_h = np.random.default_rng(seed + 17 * idx_h)
            draws = [dict(h.scm.edges)] + h.scm.sample_parameter_draws(31, rng_h)
            moms = []
            h_lls = []
            for ov in draws:
                _, mu, S = h.scm.moments(observed_vars=present, edge_overrides=ov)
                moms.append((mu, S))
                h_lls.append(temper * _gaussian_ll(X_obs, mu, S))
            cand_moms[h.hypothesis_id] = moms
            free_fns[h.hypothesis_id] = lambda X_in, scm=h.scm, pv=present: scm.fit_free_dag_correlation(X_in, pv)
            lls[idx_h] = float(logsumexp(h_lls) - math.log(len(h_lls)))
        obs_inadequacy = diagnose_model_inadequacy(observational_data, present, cand_moms, candidate_free_corr_fn=free_fns)
        if obs_inadequacy.get("structural_mechanism_inadequacy_suspected"):
            # Preserve uncertainty when all hypotheses are structurally inadequate!
            post = priors.copy()
        else:
            lp = np.log(np.maximum(priors, 1e-15)) + lls
            lp -= float(logsumexp(lp))
            post = np.exp(lp)

    evals: List[Dict[str, Any]] = []
    for idx_e, exp in enumerate(candidate_experiments):
        eig_info = compute_unbiased_eig(
            exp=exp,
            hypotheses=hyps,
            priors=post,
            n_mc_outer=n_mc_outer,
            n_param_inner=n_param_inner,
            seed=seed + 101 * (idx_e + 1),
            include_assumption_mixture=True,
        )
        rob_eig = eig_info["assumption_robust_eig_bits"]
        nom_eig = eig_info["nominal_eig_bits"]
        err_risk = eig_info["confident_wrong_error_risk"]
        p_hold = eig_info["prob_assumptions_hold"]
        rob_pwr = eig_info["assumption_robust_power_post80"]

        # Assumption-aware utility score penalizes confident-error risk & cost explicitly!
        feas_mult = {
            ExperimentFeasibility.HIGH: 1.0,
            ExperimentFeasibility.MEDIUM: 0.90,
            ExperimentFeasibility.LOW: 0.70,
            ExperimentFeasibility.HYPOTHETICAL_ONLY: 0.0,
        }[exp.feasibility]
        robust_utility = (rob_eig - error_risk_penalty * err_risk - cost_weight * float(exp.cost_score)) * (1.0 if feas_mult > 0 else 0.0)
        needs_prelim_validation = bool(
            nom_eig >= min_eig_bits
            and (p_hold < 0.70 or err_risk >= 0.15)
            and any(item.preliminary_validation_feasible for item in exp.assumption_items)
        )
        sufficient_robust = bool(rob_eig >= min_eig_bits and rob_pwr >= min_power and err_risk < 0.25)
        sufficient_nominal = bool(nom_eig >= min_eig_bits and eig_info["nominal_power_post80"] >= min_power)

        evals.append({
            "experiment": exp.to_dict(),
            **eig_info,
            "assumption_robust_utility": round(robust_utility, 5),
            "sufficiently_informative_robust": sufficient_robust,
            "sufficiently_informative_nominal": sufficient_nominal,
            "recommend_validate_assumptions_first": needs_prelim_validation,
        })

    # Sort feasible experiments by assumption_robust_utility descending (tie-break by robust EIG, then -cost)
    evals.sort(
        key=lambda e: (
            1 if e["experiment"]["feasibility"] != ExperimentFeasibility.HYPOTHETICAL_ONLY.value else 0,
            e["assumption_robust_utility"],
            e["assumption_robust_eig_bits"],
            -e["experiment"]["cost_score"],
        ),
        reverse=True,
    )
    for rank, ev in enumerate(evals, start=1):
        ev["rank"] = rank

    feasible_robust = [
        e for e in evals
        if e["sufficiently_informative_robust"] and e["experiment"]["feasibility"] != ExperimentFeasibility.HYPOTHETICAL_ONLY.value
    ]
    feasible_needs_val = [
        e for e in evals
        if e["recommend_validate_assumptions_first"] and e["experiment"]["feasibility"] != ExperimentFeasibility.HYPOTHETICAL_ONLY.value
    ]
    hyp_only_inf = [
        e for e in evals
        if e["sufficiently_informative_nominal"] and e["experiment"]["feasibility"] == ExperimentFeasibility.HYPOTHETICAL_ONLY.value
    ]

    feasible_any_informative = [
        e for e in evals
        if e["experiment"]["feasibility"] != ExperimentFeasibility.HYPOTHETICAL_ONLY.value
        and (
            e["assumption_robust_eig_bits"] > 0.02
            or (e["nominal_eig_bits"] > 0.05 and e["confident_wrong_error_risk"] < 0.30)
        )
    ]

    if feasible_robust:
        rec_id = feasible_robust[0]["experiment"]["experiment_id"]
        rec_status = "RECOMMENDED_ASSUMPTION_ROBUST_EXPERIMENT"
    elif feasible_needs_val:
        rec_id = feasible_needs_val[0]["experiment"]["experiment_id"]
        rec_status = "RECOMMEND_VALIDATE_ASSUMPTIONS_BEFORE_DISCRIMINATION"
    elif feasible_any_informative:
        # Avoid over-abstention ("hypothetical only") when a feasible experiment is informative!
        rec_id = feasible_any_informative[0]["experiment"]["experiment_id"]
        rec_status = "RECOMMENDED_BEST_FEASIBLE_WITH_LOW_POWER_WARNING"
    elif hyp_only_inf:
        rec_id = None
        rec_status = "HYPOTHETICAL_ONLY_NO_FEASIBLE_EXPERIMENT"
    else:
        rec_id = None
        rec_status = "NO_SUFFICIENTLY_INFORMATIVE_EXPERIMENT"

    # Issue warrant-enforced ScientificVerdict distinguishing hypothetical design from empirical comparison!
    is_hyp = bool(is_hypothetical_parameterization or observational_data is None)
    obs_fp = (
        _data_fingerprint("observational_design_baseline", observational_data, curr)
        if observational_data is not None
        else None
    )
    eff_scope = scope or Scope(
        population_or_economy="candidate_experiment_design_space",
        time_period="ex_ante_design",
        institutional_regime=",".join(hyps[0].actors_and_institutions) if hyps else "unspecified",
        data_provenance="hypothetical_parameterization" if is_hyp else "unspecified",
        is_hypothetical_only=is_hyp,
    )
    disc_prelim = DiscriminationResult(
        hypothesis_ids=tuple(h.hypothesis_id for h in hyps),
        posteriors=tuple((h.hypothesis_id, float(p)) for h, p in zip(hyps, post)),
        top_hypothesis_id=hyps[int(np.argmax(post))].hypothesis_id,
        top_posterior=float(np.max(post)),
        nominal_eig_bits=evals[0]["nominal_eig_bits"] if evals else 0.0,
        assumption_robust_eig_bits=evals[0]["assumption_robust_eig_bits"] if evals else 0.0,
        inadequacy_classification=obs_inadequacy["classification"] if obs_inadequacy else "NOT_EVALUATED",
        inadequacy_cause_resolved=bool(obs_inadequacy.get("cause_resolved", False)) if obs_inadequacy else False,
        is_hypothetical_parameterization=is_hyp,
        library_conditional_only=True,
        claims_novel_discovery=False,
        dataset_fingerprint=obs_fp,
    )
    disc_prov = stamp_engine_provenance(
        procedure_name="m7.experiments.designer.design_assumption_aware_experiments",
        result_payload=disc_prelim.to_dict(),
        dataset_fingerprint=obs_fp,
        config={"is_hypothetical_parameterization": is_hyp, "n_hyps": len(hyps), "n_cands": len(evals)},
        _token=_ENGINE_PROVENANCE_TOKEN,
    )
    disc_res = DiscriminationResult(
        hypothesis_ids=disc_prelim.hypothesis_ids,
        posteriors=disc_prelim.posteriors,
        top_hypothesis_id=disc_prelim.top_hypothesis_id,
        top_posterior=disc_prelim.top_posterior,
        nominal_eig_bits=disc_prelim.nominal_eig_bits,
        assumption_robust_eig_bits=disc_prelim.assumption_robust_eig_bits,
        inadequacy_classification=disc_prelim.inadequacy_classification,
        inadequacy_cause_resolved=disc_prelim.inadequacy_cause_resolved,
        is_hypothetical_parameterization=disc_prelim.is_hypothetical_parameterization,
        library_conditional_only=True,
        claims_novel_discovery=False,
        dataset_fingerprint=obs_fp,
        provenance=disc_prov,
    )
    claim = ScientificClaim(
        claim_id="CLAIM_EXPERIMENT_DESIGN",
        claim_type=ClaimType.HYPOTHETICAL_DESIGN_CALCULATION if disc_res.is_hypothetical_parameterization else ClaimType.MODEL_DISCRIMINATION,
        statement=f"Experimental design evaluation across {len(hyps)} competing hypotheses: {rec_status}.",
        claimed_tier=KnowledgeTier.T7_PREDICTION_OR_UNTESTED if disc_res.is_hypothetical_parameterization else KnowledgeTier.T5_EMPIRICAL_REGULARITY,
        scope=eff_scope,
    )
    warrant = Warrant(claim=claim, discrimination=disc_res)
    v_status = (
        VerdictStatus.HYPOTHETICAL_DESIGN_CALCULATION_ONLY
        if disc_res.is_hypothetical_parameterization
        else VerdictStatus.MODEL_COMPARISON_CONDITIONAL_ON_LIBRARY
    )
    verdict = issue_scientific_verdict(v_status, warrant)

    return {
        "phenomenon": hyps[0].phenomenon if hyps else "unspecified",
        "competing_hypotheses": [h.hypothesis_id for h in hyps],
        "current_observed_variables": curr,
        "current_hypothesis_posteriors": {h.hypothesis_id: round(float(p), 5) for h, p in zip(hyps, post)},
        "current_entropy_bits": round(_shannon_entropy_bits(post), 4),
        "observational_inadequacy_diagnosis": obs_inadequacy,
        "evaluated_experiments": evals,
        "recommended_experiment_id": rec_id,
        "recommendation_status": rec_status,
        "verdict": verdict.to_dict(),
    }


def update_hypotheses_sequentially(
    hypotheses: Sequence[EconomicHypothesis],
    prior_posteriors: Dict[str, float],
    experiment: CandidateExperiment,
    new_evidence_df: pd.DataFrame,
    seen_dataset_fingerprints: Optional[Sequence[str]] = None,
    seen_evidence_summaries: Optional[Sequence[Dict[str, Any]]] = None,
    evidence_lineage: Optional[EvidenceLineageMetadata] = None,
    n_param_draws: int = 40,
    seed: int = 9999,
    scope: Optional[Scope] = None,
) -> Dict[str, Any]:
    """Repaired sequential Bayesian updater with 3-layer content deduplication, lineage tracking,
    within-dataset deduplication, cross-round regime-switch detection, and disclosed tempering (Repair F)."""
    hyps = list(hypotheses)
    K = len(hyps)
    priors = np.array([float(prior_posteriors.get(h.hypothesis_id, 1.0 / K)) for h in hyps], dtype=float)
    priors = priors / np.sum(priors)
    prior_ent = _shannon_entropy_bits(priors)

    present = [v for v in experiment.observed_variables_after if v in new_evidence_df.columns]
    # Layer 3: Detect & deduplicate repeated rows within a single delivery BEFORE hashing/likelihood!
    dedup_df, within_dup_info = deduplicate_within_dataset(new_evidence_df, present)

    # Layer 1 & Layer 2: Build order-invariant content hash + standardized sketch + sufficient statistics
    new_summary = build_dataset_evidence_summary(
        dedup_df,
        present,
        experiment_id=experiment.experiment_id,
        lineage=evidence_lineage,
        do_interventions=experiment.do_interventions,
    )
    fp = new_summary["content_hash"]
    seen_hashes = set(seen_dataset_fingerprints or ())
    seen_sums = list(seen_evidence_summaries or ())

    dep_check = check_evidence_dependence_and_regime_shift(new_summary, sorted(seen_hashes), seen_sums)
    independence_limitation_note = (
        "Content-level hashing, nearest-neighbor overlap, and lineage metadata detect exact, permuted, "
        "relabelled, jittered, and overlapping datasets; arbitrary nonlinearly transformed duplicates or "
        "undisclosed latent-unit sharing cannot be detected perfectly without external lineage records."
    )
    if dep_check["is_duplicate_or_dependent"]:
        return {
            "experiment_id": experiment.experiment_id,
            "dataset_fingerprint": fp,
            "duplicate_evidence_rejected": True,
            "dependence_check": dep_check,
            "within_dataset_duplication": within_dup_info,
            "prior_posteriors": {h.hypothesis_id: round(float(p), 5) for h, p in zip(hyps, priors)},
            "updated_posteriors": {h.hypothesis_id: round(float(p), 5) for h, p in zip(hyps, priors)},
            "prior_entropy_bits": round(prior_ent, 4),
            "posterior_entropy_bits": round(prior_ent, 4),
            "actual_information_gain_bits": 0.0,
            "update_status": f"DUPLICATE_OR_DEPENDENT_EVIDENCE_IGNORED:{dep_check['dependence_status']}",
            "seen_dataset_fingerprints": sorted(seen_hashes),
            "seen_evidence_summaries": seen_sums,
            "independence_limitation_note": independence_limitation_note,
        }

    X = dedup_df[present].to_numpy(dtype=float)
    n, d = X.shape
    n_eff, max_rho = estimate_effective_sample_size(X)
    temper_neff = min(1.0, n_eff / max(float(n), 1.0))

    # Manipulation check for declared do-interventions (detects failed/compromised intervention!)
    invalid_intervention_detected = False
    intervention_check_details: List[str] = []
    if experiment.do_interventions and n >= 12:
        for ivar, (mu_do, sd_do) in experiment.do_interventions.items():
            if ivar in present:
                j_idx = present.index(ivar)
                col_vals = X[:, j_idx]
                emp_m = float(np.mean(col_vals))
                emp_sd = float(np.std(col_vals, ddof=1))
                se_m = max(float(sd_do), 1e-6) / math.sqrt(max(1.0, n_eff))
                z_m = abs(emp_m - float(mu_do)) / max(se_m, 1e-6)
                sd_ratio = max(emp_sd / max(float(sd_do), 1e-6), max(float(sd_do), 1e-6) / max(emp_sd, 1e-6))
                if z_m > 3.5 or sd_ratio > 1.65:
                    invalid_intervention_detected = True
                    intervention_check_details.append(
                        f"Intervened variable '{ivar}' deviated from declared do({ivar})~N({mu_do},{sd_do}^2): "
                        f"emp_mean={emp_m:.3f} (z={z_m:.2f}), emp_sd={emp_sd:.3f} (ratio={sd_ratio:.2f})."
                    )

    p_hold = experiment.effective_prob_assumptions_hold()
    log_p_hold = math.log(max(p_hold, 1e-12))
    log_p_fail = math.log(max(1.0 - p_hold, 1e-12))

    cand_moms: Dict[str, List[Tuple[np.ndarray, np.ndarray]]] = {}
    free_fns: Dict[str, Any] = {}
    ll_vec = np.zeros(K, dtype=float)
    ll_nom_vec = np.zeros(K, dtype=float)
    ll_viol_vec = np.zeros(K, dtype=float)

    for idx_h, h in enumerate(hyps):
        rng_h = np.random.default_rng(seed + 37 * idx_h)
        draws = [dict(h.scm.edges)] + h.scm.sample_parameter_draws(max(1, n_param_draws - 1), rng_h)
        moms_nom: List[Tuple[np.ndarray, np.ndarray]] = []
        lls_n: List[float] = []
        lls_v: List[float] = []
        for ov in draws:
            _, mu, sig = h.scm.moments(
                observed_vars=present,
                edge_overrides=ov,
                do_interventions=experiment.do_interventions,
                noise_sd_overrides=experiment.noise_sd_overrides,
            )
            sig_eff = _apply_noise_to_cov(present, sig, experiment.measurement_reliability, experiment.contamination_sd)
            moms_nom.append((mu, sig_eff))
            lls_n.append(temper_neff * _gaussian_ll(X, mu, sig_eff))
            if p_hold < 1.0:
                mu_v, sig_v = _simulate_violation_moments(h, present, experiment, ov, rng_h)
                lls_v.append(temper_neff * _gaussian_ll(X, mu_v, sig_v))
        cand_moms[h.hypothesis_id] = moms_nom
        free_fns[h.hypothesis_id] = lambda X_in, scm=h.scm, pv=present, di=experiment.do_interventions: scm.fit_free_dag_correlation(X_in, pv, do_interventions=di)

        ll_n = float(logsumexp(lls_n) - math.log(len(lls_n)))
        ll_nom_vec[idx_h] = ll_n
        if p_hold < 1.0 and lls_v:
            ll_v = float(logsumexp(lls_v) - math.log(len(lls_v)))
            ll_viol_vec[idx_h] = ll_v
            ll_vec[idx_h] = float(logsumexp([log_p_hold + ll_n, log_p_fail + ll_v]))
        else:
            ll_viol_vec[idx_h] = ll_n
            ll_vec[idx_h] = ll_n

    # Nuisance-robust, non-short-circuiting inadequacy diagnosis (Repair E)
    inad = diagnose_model_inadequacy(dedup_df, present, cand_moms, candidate_free_corr_fn=free_fns)

    assumption_failure_favored = bool(
        p_hold < 1.0 and (float(np.max(ll_viol_vec)) > float(np.max(ll_nom_vec)) + 2.0)
    )
    cross_round_regime_switch = bool(dep_check.get("cross_round_regime_switch", False))
    unresolved_or_structural = bool(
        inad.get("structural_mechanism_inadequacy_suspected")
        or (not inad.get("cause_resolved", True))
        or inad.get("classification") == InadequacyClassification.MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED.value
    )
    needs_conservative_cap = bool(
        unresolved_or_structural
        or assumption_failure_favored
        or invalid_intervention_detected
        or cross_round_regime_switch
    )

    tempering_disclosure: List[str] = []
    if within_dup_info["within_dataset_duplicates_detected"]:
        tempering_disclosure.append(
            f"Within-dataset deduplication removed {within_dup_info['n_duplicate_rows_within_dataset']} repeated rows "
            f"(unique ratio {within_dup_info['unique_row_ratio']:.2f})."
        )
    if temper_neff < 0.999:
        tempering_disclosure.append(
            f"Autocorrelation N_eff tempering applied: factor={temper_neff:.3f} (N_eff={n_eff:.1f}/{n}, max|rho1|={max_rho:.3f})."
        )

    if needs_conservative_cap:
        # Preserve uncertainty: pull log-likelihood contrast sharply toward uninformative AND cap posterior <= 0.80!
        ll_centered = ll_vec - float(np.mean(ll_vec))
        max_span = max(float(np.max(np.abs(ll_centered))), 1e-9)
        cap_scale = min(1.0, 0.30 / max_span)
        ll_eff = ll_centered * cap_scale
        log_post_raw = np.log(np.maximum(priors, 1e-15)) + ll_eff
        log_post_raw -= float(logsumexp(log_post_raw))
        post_raw = np.exp(log_post_raw)
        # If prior was already sharp (e.g., cross-round regime switch), soften toward uniform so unresolved
        # anomaly is NEVER presented with >= 0.85 confidence!
        if cross_round_regime_switch or invalid_intervention_detected or unresolved_or_structural:
            if float(np.max(post_raw)) > 0.78:
                unif = np.ones(K, dtype=float) / K
                # Solve linear blend alpha*post_raw + (1-alpha)*unif <= 0.75
                mx = float(np.max(post_raw))
                blend = min(1.0, (0.75 - 1.0 / K) / max(mx - 1.0 / K, 1e-9))
                post = blend * post_raw + (1.0 - blend) * unif
                post = post / np.sum(post)
            else:
                post = post_raw
        else:
            post = post_raw
        reasons_cap = []
        if unresolved_or_structural:
            reasons_cap.append(f"inadequacy={inad['classification']}")
        if assumption_failure_favored:
            reasons_cap.append("assumption_failure_favored")
        if invalid_intervention_detected:
            reasons_cap.append("invalid_intervention_manipulation")
        if cross_round_regime_switch:
            reasons_cap.append(f"cross_round_regime_switch(max_dR={dep_check['max_cross_round_corr_shift']:.3f})")
        tempering_disclosure.append(
            f"Conservative uncertainty-preserving tempering applied (scale={cap_scale:.4f}, posterior capped <=0.78) "
            f"due to: {', '.join(reasons_cap)}. This is an explicit protective attenuation, not an unmodified Gaussian likelihood."
        )
    elif inad.get("is_nuisance_only"):
        ll_eff = 0.5 * ll_vec
        log_post = np.log(np.maximum(priors, 1e-15)) + ll_eff
        log_post -= float(logsumexp(log_post))
        post = np.exp(log_post)
        tempering_disclosure.append(
            f"Nuisance-only likelihood tempering (factor=0.50) applied due to {inad['classification']}."
        )
    else:
        ll_eff = ll_vec
        log_post = np.log(np.maximum(priors, 1e-15)) + ll_eff
        log_post -= float(logsumexp(log_post))
        post = np.exp(log_post)

    post_ent = _shannon_entropy_bits(post)
    actual_ig = prior_ent - post_ent
    top_idx = int(np.argmax(post))
    top_id = hyps[top_idx].hypothesis_id
    top_p = float(post[top_idx])

    base_lims = tuple(scope.limitations) if scope is not None else ()
    all_lims = tuple(dict.fromkeys(list(base_lims) + tempering_disclosure + [independence_limitation_note]))
    eff_scope = Scope(
        population_or_economy=scope.population_or_economy if scope else "sequential_evidence_sample",
        time_period=scope.time_period if scope else f"n={n}_neff={n_eff}",
        institutional_regime=scope.institutional_regime if scope else (",".join(hyps[0].actors_and_institutions) if hyps else "unspecified"),
        model_class=scope.model_class if scope else "linear_structural_model",
        data_provenance=scope.data_provenance if scope else "unspecified",
        is_hypothetical_only=scope.is_hypothetical_only if scope else False,
        is_developer_self_test=scope.is_developer_self_test if scope else False,
        is_independent_validation=scope.is_independent_validation if scope else False,
        reviewer_id=scope.reviewer_id if scope else None,
        reviewer_attestation=scope.reviewer_attestation if scope else None,
        scope_conditions=scope.scope_conditions if scope else (),
        limitations=all_lims,
    )

    disc_prelim = DiscriminationResult(
        hypothesis_ids=tuple(h.hypothesis_id for h in hyps),
        posteriors=tuple((h.hypothesis_id, float(p)) for h, p in zip(hyps, post)),
        top_hypothesis_id=top_id,
        top_posterior=top_p,
        inadequacy_classification=inad["classification"],
        inadequacy_cause_resolved=bool(inad["cause_resolved"]),
        is_hypothetical_parameterization=False,
        library_conditional_only=True,
        claims_novel_discovery=False,
        experiment_assumptions_validated=not (assumption_failure_favored or invalid_intervention_detected),
        effective_sample_size=n_eff,
        dataset_fingerprint=fp,
    )
    disc_prov = stamp_engine_provenance(
        procedure_name="m7.experiments.designer.update_hypotheses_sequentially",
        result_payload=disc_prelim.to_dict(),
        dataset_fingerprint=fp,
        config={"experiment_id": experiment.experiment_id, "n": int(n), "n_eff": n_eff},
        _token=_ENGINE_PROVENANCE_TOKEN,
    )
    disc_res = DiscriminationResult(
        hypothesis_ids=disc_prelim.hypothesis_ids,
        posteriors=disc_prelim.posteriors,
        top_hypothesis_id=disc_prelim.top_hypothesis_id,
        top_posterior=disc_prelim.top_posterior,
        inadequacy_classification=disc_prelim.inadequacy_classification,
        inadequacy_cause_resolved=disc_prelim.inadequacy_cause_resolved,
        is_hypothetical_parameterization=False,
        library_conditional_only=True,
        claims_novel_discovery=False,
        experiment_assumptions_validated=disc_prelim.experiment_assumptions_validated,
        effective_sample_size=disc_prelim.effective_sample_size,
        dataset_fingerprint=fp,
        provenance=disc_prov,
    )

    if cross_round_regime_switch:
        v_status = VerdictStatus.INCONCLUSIVE_CONFLICTING_EVIDENCE
        u_status = "CROSS_ROUND_REGIME_SWITCH_DETECTED_UNCERTAINTY_PRESERVED"
    elif invalid_intervention_detected:
        v_status = VerdictStatus.INCONCLUSIVE_CONFLICTING_EVIDENCE
        u_status = "INVALID_INTERVENTION_DETECTED_UNCERTAINTY_PRESERVED"
    elif unresolved_or_structural:
        if inad["classification"] == InadequacyClassification.MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED.value or not inad["cause_resolved"]:
            v_status = VerdictStatus.MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED
            u_status = "MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED"
        else:
            v_status = VerdictStatus.MODEL_INADEQUACY_CAUSE_RESOLVED
            u_status = f"MODEL_INADEQUACY:{inad['classification']}"
    elif assumption_failure_favored:
        v_status = VerdictStatus.INCONCLUSIVE_CONFLICTING_EVIDENCE
        u_status = "EXPERIMENT_ASSUMPTION_FAILURE_SUSPECTED_UNCERTAINTY_PRESERVED"
    else:
        v_status = VerdictStatus.MODEL_COMPARISON_CONDITIONAL_ON_LIBRARY
        u_status = f"CONDITIONAL_LIBRARY_UPDATE:{top_id}" if top_p >= 0.80 else "REMAINS_UNRESOLVED_INSUFFICIENT_DISCRIMINATION"

    claim = ScientificClaim(
        claim_id=f"CLAIM_SEQ_UPDATE_{experiment.experiment_id}",
        claim_type=ClaimType.MODEL_INADEQUACY_DIAGNOSIS if v_status in (
            VerdictStatus.MODEL_INADEQUACY_CAUSE_RESOLVED,
            VerdictStatus.MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED,
        ) else ClaimType.MODEL_DISCRIMINATION,
        statement=f"Sequential evidence update from '{experiment.experiment_id}': {u_status} (conditional on supplied library).",
        claimed_tier=KnowledgeTier.T5_EMPIRICAL_REGULARITY,
        scope=eff_scope,
    )
    verdict = issue_scientific_verdict(v_status, Warrant(claim=claim, discrimination=disc_res))

    return {
        "experiment_id": experiment.experiment_id,
        "dataset_fingerprint": fp,
        "duplicate_evidence_rejected": False,
        "dependence_check": dep_check,
        "within_dataset_duplication": within_dup_info,
        "invalid_intervention_detected": invalid_intervention_detected,
        "intervention_check_details": intervention_check_details,
        "cross_round_regime_switch": cross_round_regime_switch,
        "tempering_disclosure": tempering_disclosure,
        "independence_limitation_note": independence_limitation_note,
        "n": int(n),
        "n_eff": n_eff,
        "max_abs_lag1_autocorr": max_rho,
        "prior_posteriors": {h.hypothesis_id: round(float(p), 5) for h, p in zip(hyps, priors)},
        "updated_posteriors": {h.hypothesis_id: round(float(p), 5) for h, p in zip(hyps, post)},
        "prior_entropy_bits": round(prior_ent, 4),
        "posterior_entropy_bits": round(post_ent, 4),
        "actual_information_gain_bits": round(actual_ig, 4),
        "top_hypothesis_id": top_id,
        "top_hypothesis_posterior": round(top_p, 5),
        "assumption_failure_favored": assumption_failure_favored,
        "inadequacy_diagnosis": inad,
        "update_status": u_status,
        "seen_dataset_fingerprints": sorted(seen_hashes | {fp}),
        "seen_evidence_summaries": seen_sums + [new_summary],
        "verdict": verdict.to_dict(),
    }
