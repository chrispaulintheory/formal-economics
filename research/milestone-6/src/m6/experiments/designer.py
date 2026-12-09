"""Bayesian Optimal Experimental Design (BOED) for Economic Model Discrimination (Milestone 6 §§9–10).

Implements a bounded, coherent, quantitative model-discrimination algorithm based on
Lindley (1956) / Box & Hill (1967) Expected Information Gain (EIG):
  EIG(e) = I(H; Y_e | D_obs) in bits
computed via Monte Carlo integration over BOTH:
  - structural parameter uncertainty theta ~ p(theta | H_k)
  - finite-sample sampling uncertainty (sample size N_e)
  - measurement error / proxy attenuation (reliability lambda_e)
  - contamination by additional mechanisms (contamination_sd)

Key epistemic invariants:
  1. Never relies on point-prediction differences alone: measures distributional overlap
     (Jensen-Shannon divergence & posterior discrimination power) across uncertain draws.
  2. Explicitly separates hypothetical scientific informativeness from practical feasibility
     and additional identification assumptions required.
  3. Can conclude `NO_SUFFICIENTLY_INFORMATIVE_EXPERIMENT` when no available experiment
     exceeds the informativeness/power bar.
  4. Sequential evidence updating checks BOTH relative Bayes posteriors AND absolute
     goodness-of-fit (Mahalanobis/log-likelihood predictive check) to flag when the true
     mechanism is ABSENT from the candidate hypothesis library!
"""
from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
from scipy.special import logsumexp
from scipy.stats import chi2

from ..assumptions.epistemology import Assumption
from ..hypotheses.representation import EconomicHypothesis, classify_hypothesis_pair, gaussian_kl_divergence


class ExperimentKind(str, Enum):
    ADDITIONAL_OBSERVABLE = "ADDITIONAL_OBSERVABLE"
    HIGHER_FREQUENCY = "HIGHER_FREQUENCY"
    DIFFERENT_AGGREGATION = "DIFFERENT_AGGREGATION"
    EXOGENOUS_INTERVENTION = "EXOGENOUS_INTERVENTION"
    NATURAL_EXPERIMENT_IV = "NATURAL_EXPERIMENT_IV"
    INSTITUTIONAL_VARIATION = "INSTITUTIONAL_VARIATION"
    ALTERNATIVE_MEASUREMENT = "ALTERNATIVE_MEASUREMENT"
    CROSS_SECTIONAL_VARIATION = "CROSS_SECTIONAL_VARIATION"
    POLICY_REGIME_CHANGE = "POLICY_REGIME_CHANGE"
    MORE_OBSERVATIONAL_DATA = "MORE_OBSERVATIONAL_DATA"


class ExperimentFeasibility(str, Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    HYPOTHETICAL_ONLY = "HYPOTHETICAL_ONLY"


@dataclass
class CandidateExperiment:
    """Formal specification of a candidate observation, instrument, measurement, or intervention."""
    experiment_id: str
    name: str
    kind: ExperimentKind
    description: str
    observed_variables_after: List[str]
    sample_size_n: int = 80
    do_interventions: Optional[Dict[str, Tuple[float, float]]] = None
    noise_sd_overrides: Optional[Dict[str, float]] = None
    measurement_reliability: Optional[Dict[str, float]] = None  # var -> lambda in (0, 1]
    contamination_sd: Optional[Dict[str, float]] = None
    feasibility: ExperimentFeasibility = ExperimentFeasibility.MEDIUM
    cost_score: float = 0.5  # 0 (cheap) to 1 (very costly)
    required_assumptions: List[str] = field(default_factory=list)
    potential_confounders: List[str] = field(default_factory=list)
    failure_modes: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "experiment_id": self.experiment_id,
            "name": self.name,
            "kind": self.kind.value,
            "description": self.description,
            "observed_variables_after": list(self.observed_variables_after),
            "sample_size_n": int(self.sample_size_n),
            "do_interventions": {k: list(v) for k, v in self.do_interventions.items()} if self.do_interventions else None,
            "measurement_reliability": dict(self.measurement_reliability) if self.measurement_reliability else None,
            "contamination_sd": dict(self.contamination_sd) if self.contamination_sd else None,
            "feasibility": self.feasibility.value,
            "cost_score": round(float(self.cost_score), 3),
            "required_assumptions": list(self.required_assumptions),
            "potential_confounders": list(self.potential_confounders),
            "failure_modes": list(self.failure_modes),
        }


@dataclass
class ExperimentEvaluation:
    """Quantitative evaluation of one candidate experiment's discriminatory value."""
    experiment: CandidateExperiment
    expected_information_gain_bits: float
    normalized_eig_fraction_of_entropy: float
    discrimination_power_post80: float
    mean_predictive_js_divergence_bits: float
    predicted_outcomes_by_hypothesis: Dict[str, Dict[str, Any]]
    robustness_under_proxy_degradation_eig: float
    sufficiently_informative: bool
    informativeness_rank: int = 0
    feasibility_adjusted_score: float = 0.0
    interpretation_of_outcomes: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "experiment": self.experiment.to_dict(),
            "expected_information_gain_bits": round(float(self.expected_information_gain_bits), 4),
            "normalized_eig_fraction_of_entropy": round(float(self.normalized_eig_fraction_of_entropy), 4),
            "discrimination_power_post80": round(float(self.discrimination_power_post80), 4),
            "mean_predictive_js_divergence_bits": round(float(self.mean_predictive_js_divergence_bits), 4),
            "predicted_outcomes_by_hypothesis": self.predicted_outcomes_by_hypothesis,
            "robustness_under_proxy_degradation_eig": round(float(self.robustness_under_proxy_degradation_eig), 4),
            "sufficiently_informative": bool(self.sufficiently_informative),
            "informativeness_rank": int(self.informativeness_rank),
            "feasibility_adjusted_score": round(float(self.feasibility_adjusted_score), 4),
            "interpretation_of_outcomes": list(self.interpretation_of_outcomes),
        }


@dataclass
class ExperimentDesignReport:
    """Complete machine-readable experimental-design report (Directive §10)."""
    phenomenon: str
    competing_hypotheses: List[str]
    current_observed_variables: List[str]
    existing_evidence_summary: Dict[str, Any]
    current_identification_status: str
    current_hypothesis_posteriors: Dict[str, float]
    current_entropy_bits: float
    pairwise_relationships: List[Dict[str, Any]]
    evaluated_experiments: List[ExperimentEvaluation]
    recommended_experiment_id: Optional[str]
    most_informative_hypothetical_id: Optional[str]
    most_informative_feasible_id: Optional[str]
    recommendation_status: str  # "RECOMMENDED_INFORMATIVE_EXPERIMENT" | "HYPOTHETICAL_ONLY_NO_FEASIBLE_EXPERIMENT" | "NO_SUFFICIENTLY_INFORMATIVE_EXPERIMENT"
    why_current_data_insufficient: List[str]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "phenomenon": self.phenomenon,
            "competing_hypotheses": list(self.competing_hypotheses),
            "current_observed_variables": list(self.current_observed_variables),
            "existing_evidence_summary": self.existing_evidence_summary,
            "current_identification_status": self.current_identification_status,
            "current_hypothesis_posteriors": {k: round(float(v), 5) for k, v in self.current_hypothesis_posteriors.items()},
            "current_entropy_bits": round(float(self.current_entropy_bits), 4),
            "pairwise_relationships": self.pairwise_relationships,
            "evaluated_experiments": [e.to_dict() for e in self.evaluated_experiments],
            "recommended_experiment_id": self.recommended_experiment_id,
            "most_informative_hypothetical_id": self.most_informative_hypothetical_id,
            "most_informative_feasible_id": self.most_informative_feasible_id,
            "recommendation_status": self.recommendation_status,
            "why_current_data_insufficient": list(self.why_current_data_insufficient),
        }


@dataclass
class SequentialEvidenceUpdate:
    """Result of updating competing hypotheses after receiving new experimental evidence."""
    experiment_id: str
    prior_posteriors: Dict[str, float]
    updated_posteriors: Dict[str, float]
    prior_entropy_bits: float
    posterior_entropy_bits: float
    actual_information_gain_bits: float
    log_marginal_likelihoods: Dict[str, float]
    top_hypothesis_id: str
    top_hypothesis_posterior: float
    goodness_of_fit_by_hypothesis: Dict[str, Dict[str, Any]]
    true_mechanism_likely_outside_library: bool
    update_verdict: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "experiment_id": self.experiment_id,
            "prior_posteriors": {k: round(float(v), 5) for k, v in self.prior_posteriors.items()},
            "updated_posteriors": {k: round(float(v), 5) for k, v in self.updated_posteriors.items()},
            "prior_entropy_bits": round(float(self.prior_entropy_bits), 4),
            "posterior_entropy_bits": round(float(self.posterior_entropy_bits), 4),
            "actual_information_gain_bits": round(float(self.actual_information_gain_bits), 4),
            "log_marginal_likelihoods": {k: round(float(v), 3) for k, v in self.log_marginal_likelihoods.items()},
            "top_hypothesis_id": self.top_hypothesis_id,
            "top_hypothesis_posterior": round(float(self.top_hypothesis_posterior), 5),
            "goodness_of_fit_by_hypothesis": self.goodness_of_fit_by_hypothesis,
            "true_mechanism_likely_outside_library": bool(self.true_mechanism_likely_outside_library),
            "update_verdict": self.update_verdict,
        }


# ---------------------------------------------------------------------------
# 1. Marginal Log-Likelihood & Predictive Goodness-of-Fit Helpers
# ---------------------------------------------------------------------------

def _apply_noise_to_cov(
    vars_list: List[str],
    sigma: np.ndarray,
    measurement_reliability: Optional[Dict[str, float]] = None,
    contamination_sd: Optional[Dict[str, float]] = None,
) -> np.ndarray:
    """Inflate diagonal variances of `sigma` to account for measurement attenuation and contamination."""
    S = sigma.copy()
    for i, v in enumerate(vars_list):
        if measurement_reliability and v in measurement_reliability:
            lam = float(measurement_reliability[v])
            if 0.0 < lam < 1.0:
                S[i, i] = S[i, i] / lam  # adds Var_true * (1 - lam)/lam!
        if contamination_sd and v in contamination_sd:
            csd = float(contamination_sd[v])
            if csd > 0:
                S[i, i] += csd ** 2
    # Numerical stability floor
    eigmin = float(np.min(np.linalg.eigvalsh(0.5 * (S + S.T))))
    if eigmin < 1e-8:
        S = S + (1e-6 - min(0.0, eigmin)) * np.eye(len(vars_list))
    return 0.5 * (S + S.T)


def _gaussian_dataset_loglik(X: np.ndarray, mu: np.ndarray, sigma: np.ndarray) -> float:
    """Exact multivariate Gaussian log-likelihood of an (n, d) matrix X under N(mu, sigma)."""
    n, d = X.shape
    sign, logdet = np.linalg.slogdet(sigma)
    if sign <= 0:
        return -1e12
    inv_s = np.linalg.inv(sigma)
    diff = X - mu[None, :]
    # Exact sufficient-statistic computation: sum_i diff_i^T inv_s diff_i = tr(inv_s @ diff^T @ diff)
    quad = float(np.trace(inv_s @ (diff.T @ diff)))
    return float(-0.5 * (n * d * math.log(2.0 * math.pi) + n * logdet + quad))


def _marginal_loglik_and_gof(
    df: pd.DataFrame,
    hyp: EconomicHypothesis,
    vars_list: List[str],
    do_interventions: Optional[Dict[str, Tuple[float, float]]] = None,
    noise_sd_overrides: Optional[Dict[str, float]] = None,
    measurement_reliability: Optional[Dict[str, float]] = None,
    contamination_sd: Optional[Dict[str, float]] = None,
    n_param_draws: int = 24,
    seed: int = 12345,
) -> Tuple[float, Dict[str, Any]]:
    """Compute Monte Carlo marginal log-likelihood log p(D | H) over parameter uncertainty
    AND a multivariate covariance/mean goodness-of-fit test (detects out-of-library truth!)."""
    present = [v for v in vars_list if v in df.columns and v in hyp.scm.topo_order]
    if not present:
        return -1e12, {"ok": False, "misspecified": True, "reason": "no_overlapping_variables"}
    sub = df[present].apply(pd.to_numeric, errors="coerce").dropna()
    X = sub.values.astype(float)
    n, d = X.shape
    if n < 5:
        return -1e12, {"ok": False, "misspecified": True, "reason": "too_few_rows"}

    rng = np.random.default_rng(seed)
    draws = [dict(hyp.scm.edges)] + hyp.scm.sample_parameter_draws(max(1, n_param_draws - 1), rng)

    logliks = []
    best_ll = -1e18
    best_mu = None
    best_cov = None
    for ov in draws:
        _, mu, sig = hyp.scm.moments(
            observed_vars=present,
            edge_overrides=ov,
            do_interventions=do_interventions,
            noise_sd_overrides=noise_sd_overrides,
        )
        sig_eff = _apply_noise_to_cov(present, sig, measurement_reliability, contamination_sd)
        ll = _gaussian_dataset_loglik(X, mu, sig_eff)
        logliks.append(ll)
        if ll > best_ll:
            best_ll = ll
            best_mu = mu
            best_cov = sig_eff

    marg_ll = float(logsumexp(logliks) - math.log(len(logliks)))

    # Absolute Goodness-of-Fit check (Box-M / Wishart LRT comparing empirical (m_hat, S_hat) vs best_mu, best_cov):
    # Under H_k (at best parameter draw), 2 * (ll_saturated - best_ll) ~ chi2(df = d + d*(d+1)/2) asymptotically!
    # We use a conservative threshold (p < 1e-4 AND normalized excess KL > 0.12) to flag out-of-library misspecification
    # without falsely triggering on minor parameter uncertainty!
    m_hat = np.mean(X, axis=0)
    S_hat = np.cov(X, rowvar=False, bias=True)
    if S_hat.ndim == 0:
        S_hat = np.array([[float(S_hat)]])
    S_hat = 0.5 * (S_hat + S_hat.T) + 1e-8 * np.eye(d)
    ll_sat = _gaussian_dataset_loglik(X, m_hat, S_hat)
    lrt_stat = max(0.0, 2.0 * (ll_sat - best_ll))
    df_lrt = d + d * (d + 1) // 2
    p_gof = float(chi2.sf(lrt_stat, df=df_lrt))
    kl_gap = float((ll_sat - best_ll) / max(n, 1))
    # Also compute standardized slope/correlation residual max z-score
    corr_hat = np.corrcoef(X, rowvar=False) if d > 1 else np.array([[1.0]])
    sd_b = np.sqrt(np.maximum(np.diag(best_cov), 1e-12))
    corr_best = best_cov / np.outer(sd_b, sd_b)
    max_corr_gap = float(np.max(np.abs(corr_hat - corr_best))) if d > 1 else 0.0
    misspecified = bool((p_gof < 1e-4 and kl_gap > 0.12) or (p_gof < 1e-6 and max_corr_gap > 0.25))

    return marg_ll, {
        "ok": True,
        "n": int(n),
        "d": int(d),
        "lrt_stat": round(lrt_stat, 3),
        "df": int(df_lrt),
        "p_gof": round(p_gof, 6),
        "kl_gap_per_obs": round(kl_gap, 4),
        "max_corr_gap": round(max_corr_gap, 4),
        "misspecified": misspecified,
    }


def _shannon_entropy_bits(probs: Sequence[float]) -> float:
    return float(-sum(p * math.log2(p) for p in probs if p > 1e-15))


# ---------------------------------------------------------------------------
# 2. Automatic Candidate Experiment Generation
# ---------------------------------------------------------------------------

def generate_candidate_experiments(
    hypotheses: Sequence[EconomicHypothesis],
    current_observed_vars: Sequence[str],
    sample_size_n: int = 80,
    include_more_obs_baseline: bool = True,
) -> List[CandidateExperiment]:
    """Generate a structured menu of candidate experiments directly from competing hypothesis DAGs."""
    curr = list(dict.fromkeys(current_observed_vars))
    curr_set = set(curr)
    common_nodes = set.intersection(*[set(h.scm.topo_order) for h in hypotheses])
    unobs_candidates = sorted(common_nodes - curr_set)
    treatment = hypotheses[0].causal_estimand.treatment_node
    outcome = hypotheses[0].causal_estimand.outcome_node

    menu: List[CandidateExperiment] = []

    # 1. Baseline: simply collect MORE observational data on the exact same variables
    if include_more_obs_baseline:
        menu.append(CandidateExperiment(
            experiment_id="EXP_MORE_OBS_DATA",
            name="Collect additional observational sample (same variables)",
            kind=ExperimentKind.MORE_OBSERVATIONAL_DATA,
            description=f"Collect {sample_size_n} additional observational periods on existing variables {curr} without changing information structure.",
            observed_variables_after=curr,
            sample_size_n=sample_size_n,
            feasibility=ExperimentFeasibility.HIGH,
            cost_score=0.20,
            required_assumptions=["Stationarity of the observational regime across extended sample."],
            potential_confounders=["Preserves all existing unobserved confounding and observational equivalence."],
            failure_modes=["Zero information gain when competing hypotheses are observationally equivalent."],
        ))

    # 2. Additional observable / measurement variable candidates
    for v in unobs_candidates:
        is_inst = any(v in h.graph.instruments for h in hypotheses)
        menu.append(CandidateExperiment(
            experiment_id=f"EXP_OBS_{v}",
            name=f"Observe additional variable '{v}'" + (" (external instrument)" if is_inst else ""),
            kind=ExperimentKind.NATURAL_EXPERIMENT_IV if is_inst else ExperimentKind.ADDITIONAL_OBSERVABLE,
            description=f"Measure and add '{v}' alongside {curr} over N={sample_size_n} observations.",
            observed_variables_after=curr + [v],
            sample_size_n=sample_size_n,
            feasibility=ExperimentFeasibility.HIGH if not is_inst else ExperimentFeasibility.MEDIUM,
            cost_score=0.35 if not is_inst else 0.45,
            required_assumptions=[
                f"Construct validity of observable '{v}' (no severe attenuation or shared measurement error).",
            ] + ([f"Exclusion restriction for instrument '{v}' relative to '{outcome}'."] if is_inst else []),
            potential_confounders=[f"Omitted common causes linking '{v}' directly to '{outcome}'."],
            failure_modes=[f"Proxy '{v}' has low reliability or responds identically under competing mechanisms."],
        ))

    # 3. Exogenous intervention on treatment (and on other observed non-outcome drivers)
    int_targets = [v for v in curr if v != outcome]
    if treatment in int_targets:
        int_targets = [treatment] + [v for v in int_targets if v != treatment]
    for tgt in int_targets[:3]:
        menu.append(CandidateExperiment(
            experiment_id=f"EXP_DO_{tgt}",
            name=f"Exogenous intervention do({tgt})",
            kind=ExperimentKind.EXOGENOUS_INTERVENTION,
            description=f"Apply an exogenous surgical perturbation do({tgt} ~ N(0, 1.5^2)) severing incoming confounders over N={sample_size_n} observations.",
            observed_variables_after=curr,
            sample_size_n=sample_size_n,
            do_interventions={tgt: (0.0, 1.5)},
            feasibility=ExperimentFeasibility.LOW if tgt in ("pi_oil", "gdp", "primary_deficit_gdp") else ExperimentFeasibility.MEDIUM,
            cost_score=0.80,
            required_assumptions=[
                f"Intervention severs incoming confounders into '{tgt}' without shifting '{outcome}' equation (no Lucas-critique / spillover).",
                "Full compliance without selective take-up.",
            ],
            potential_confounders=["Imperfect compliance, anticipation effects, concurrent policy responses."],
            failure_modes=["Macroeconomic surgical interventions may be infeasible or trigger regime expectation shifts."],
        ))

    return menu


# ---------------------------------------------------------------------------
# 3. BOED Expected Information Gain Evaluation & Ranking
# ---------------------------------------------------------------------------

def _evaluate_single_experiment(
    exp: CandidateExperiment,
    hypotheses: Sequence[EconomicHypothesis],
    priors: np.ndarray,
    n_mc_outer: int = 36,
    n_param_inner: int = 16,
    seed: int = 2026,
    min_eig_bits: float = 0.15,
    min_power: float = 0.55,
) -> ExperimentEvaluation:
    """Compute exact Monte Carlo Bayesian Expected Information Gain EIG(e) = I(H; Y_e)
    integrating over parameter uncertainty, finite sample size N_e, proxy attenuation,
    and contamination noise."""
    rng = np.random.default_rng(seed)
    K = len(hypotheses)
    obs_vars = list(exp.observed_variables_after)

    # Pre-draw parameter vectors for each hypothesis so inner marginal likelihoods are fast & low-variance
    param_draws: List[List[Tuple[np.ndarray, np.ndarray]]] = []
    predicted_summary: Dict[str, Dict[str, Any]] = {}

    for h in hypotheses:
        draws = [dict(h.scm.edges)] + h.scm.sample_parameter_draws(max(1, n_param_inner - 1), rng)
        moments_list = []
        slopes = []
        trt = h.causal_estimand.treatment_node
        out = h.causal_estimand.outcome_node
        for ov in draws:
            _, mu, sig = h.scm.moments(
                observed_vars=obs_vars,
                edge_overrides=ov,
                do_interventions=exp.do_interventions,
                noise_sd_overrides=exp.noise_sd_overrides,
            )
            sig_eff = _apply_noise_to_cov(obs_vars, sig, exp.measurement_reliability, exp.contamination_sd)
            moments_list.append((mu, sig_eff))
            if trt in obs_vars and out in obs_vars:
                it, io = obs_vars.index(trt), obs_vars.index(out)
                slopes.append(float(sig_eff[io, it] / max(sig_eff[it, it], 1e-10)))
        param_draws.append(moments_list)
        # Summarize predicted distribution (mean + predictive uncertainty interval!)
        mu0, sig0 = moments_list[0]
        predicted_summary[h.hypothesis_id] = {
            "observed_vars": obs_vars,
            "mean_regression_slope_y_on_x": round(float(np.mean(slopes)), 4) if slopes else None,
            "sd_regression_slope_across_param_prior": round(float(np.std(slopes)), 4) if slopes else None,
            "expected_outcome_sd": round(float(math.sqrt(sig0[obs_vars.index(out), obs_vars.index(out)])), 4) if out in obs_vars else None,
            "diag_variances": {v: round(float(sig0[i, i]), 4) for i, v in enumerate(obs_vars)},
        }

    # Outer Monte Carlo loop: draw true H_k ~ priors, draw theta ~ p(theta | H_k), simulate dataset X_sim of size N_e,
    # compute marginal log-likelihood under EVERY hypothesis H_j, and compute exact posterior p(H | X_sim)!
    log_priors = np.log(np.maximum(priors, 1e-15))
    ig_samples: List[float] = []
    hits_post80: List[float] = []
    # Allocate outer samples proportionally (with at least 6 per hypothesis with prior > 0.01)
    h_indices: List[int] = []
    for k in range(K):
        if priors[k] > 1e-4:
            cnt = max(6, int(round(n_mc_outer * priors[k])))
            h_indices.extend([k] * cnt)
    if not h_indices:
        h_indices = list(range(K)) * 6

    weights = []
    for k_true in h_indices:
        # Weight each sample to keep expectation unbiased wrt priors
        cnt_k = h_indices.count(k_true)
        weights.append(priors[k_true] / cnt_k)
        # Pick a random parameter draw from H_{k_true}
        mu_t, sig_t = param_draws[k_true][int(rng.integers(0, len(param_draws[k_true])))]
        X_sim = rng.multivariate_normal(mu_t, sig_t, size=exp.sample_size_n)

        # Compute marginal log-likelihood log p(X_sim | H_j) for each j = 0..K-1
        log_margs = np.zeros(K, dtype=float)
        for j in range(K):
            lls = [_gaussian_dataset_loglik(X_sim, mu_j, sig_j) for (mu_j, sig_j) in param_draws[j]]
            log_margs[j] = float(logsumexp(lls) - math.log(len(lls)))

        log_post = log_priors + log_margs
        log_post -= float(logsumexp(log_post))
        post = np.exp(log_post)

        # Information gain = log2(p(H_true | X_sim) / p(H_true)) -> expectation equals mutual information I(H; Y_e)!
        prior_k = max(float(priors[k_true]), 1e-15)
        post_k = max(float(post[k_true]), 1e-15)
        ig_samples.append(math.log2(post_k / prior_k))
        hits_post80.append(1.0 if post_k >= 0.80 else 0.0)

    w_arr = np.array(weights, dtype=float)
    w_arr = w_arr / np.sum(w_arr)
    prior_ent = _shannon_entropy_bits(priors)
    eig_bits = max(0.0, min(prior_ent, float(np.sum(w_arr * np.array(ig_samples)))))
    power_80 = float(np.sum(w_arr * np.array(hits_post80)))
    norm_eig = eig_bits / max(prior_ent, 1e-9) if prior_ent > 1e-9 else 0.0

    # Pairwise Gaussian JS-like symmetric divergence between nominal predictive distributions
    js_vals = []
    for i in range(K):
        for j in range(i + 1, K):
            m1, s1 = param_draws[i][0]
            m2, s2 = param_draws[j][0]
            m_mid = 0.5 * (m1 + m2)
            s_mid = 0.5 * (s1 + s2) + 0.25 * np.outer(m1 - m2, m1 - m2)
            js_nats = 0.5 * (gaussian_kl_divergence(m1, s1, m_mid, s_mid) + gaussian_kl_divergence(m2, s2, m_mid, s_mid))
            js_vals.append(js_nats / math.log(2.0))
    mean_js = float(np.mean(js_vals)) if js_vals else 0.0

    # Robustness under proxy degradation (apply 50% reliability attenuation to any newly observed variables)
    degraded_rel = dict(exp.measurement_reliability or {})
    for v in obs_vars:
        degraded_rel[v] = min(degraded_rel.get(v, 1.0), 0.50)
    # Fast analytical proxy-degraded EIG scaling via degraded JS ratio
    js_deg_vals = []
    for i in range(K):
        for j in range(i + 1, K):
            m1, s1 = param_draws[i][0]
            m2, s2 = param_draws[j][0]
            s1d = _apply_noise_to_cov(obs_vars, s1, degraded_rel, exp.contamination_sd)
            s2d = _apply_noise_to_cov(obs_vars, s2, degraded_rel, exp.contamination_sd)
            m_mid = 0.5 * (m1 + m2)
            s_mid = 0.5 * (s1d + s2d) + 0.25 * np.outer(m1 - m2, m1 - m2)
            js_d = 0.5 * (gaussian_kl_divergence(m1, s1d, m_mid, s_mid) + gaussian_kl_divergence(m2, s2d, m_mid, s_mid)) / math.log(2.0)
            js_deg_vals.append(js_d)
    mean_js_deg = float(np.mean(js_deg_vals)) if js_deg_vals else 0.0
    deg_ratio = min(1.0, mean_js_deg / max(mean_js, 1e-9)) if mean_js > 1e-9 else 0.0
    eig_degraded = eig_bits * deg_ratio

    sufficient = bool(eig_bits >= min_eig_bits and power_80 >= min_power)

    # Feasibility multiplier (strictly kept separate from scientific EIG!)
    feas_mult = {
        ExperimentFeasibility.HIGH: 1.0,
        ExperimentFeasibility.MEDIUM: 0.75,
        ExperimentFeasibility.LOW: 0.40,
        ExperimentFeasibility.HYPOTHETICAL_ONLY: 0.0,
    }[exp.feasibility]
    feas_adj = eig_bits * feas_mult * (1.0 - 0.35 * float(exp.cost_score))

    interp = []
    for h in hypotheses:
        ps = predicted_summary[h.hypothesis_id]
        interp.append(
            f"If {h.hypothesis_id} holds: expected slope(Y~X)={ps['mean_regression_slope_y_on_x']} "
            f"(prior SD={ps['sd_regression_slope_across_param_prior']}), outcome SD={ps['expected_outcome_sd']}."
        )

    return ExperimentEvaluation(
        experiment=exp,
        expected_information_gain_bits=eig_bits,
        normalized_eig_fraction_of_entropy=norm_eig,
        discrimination_power_post80=power_80,
        mean_predictive_js_divergence_bits=mean_js,
        predicted_outcomes_by_hypothesis=predicted_summary,
        robustness_under_proxy_degradation_eig=eig_degraded,
        sufficiently_informative=sufficient,
        feasibility_adjusted_score=feas_adj,
        interpretation_of_outcomes=interp,
    )


def design_discriminating_experiments(
    hypotheses: Sequence[EconomicHypothesis],
    current_observed_vars: Sequence[str],
    observational_data: Optional[pd.DataFrame] = None,
    candidate_experiments: Optional[Sequence[CandidateExperiment]] = None,
    prior_probs: Optional[Dict[str, float]] = None,
    sample_size_n: int = 80,
    min_eig_bits: float = 0.15,
    min_power: float = 0.55,
    n_mc_outer: int = 36,
    n_param_inner: int = 16,
    seed: int = 2026,
) -> ExperimentDesignReport:
    """Evaluate competing hypotheses on existing data, diagnose why current data fail to
    separate them, and rank candidate discriminating experiments by Expected Information Gain."""
    hyps = list(hypotheses)
    K = len(hyps)
    curr = list(dict.fromkeys(current_observed_vars))

    # 1. Compute current priors/posteriors from observational_data (if supplied)
    if prior_probs:
        raw_p = np.array([float(prior_probs.get(h.hypothesis_id, 1.0 / K)) for h in hyps], dtype=float)
        priors = raw_p / np.sum(raw_p)
    else:
        priors = np.ones(K, dtype=float) / K

    existing_summary: Dict[str, Any] = {"observational_data_supplied": observational_data is not None}
    if observational_data is not None and len(observational_data) >= 10:
        lls = []
        gofs = {}
        for idx, h in enumerate(hyps):
            ll, gof = _marginal_loglik_and_gof(observational_data, h, curr, seed=seed + idx)
            lls.append(ll)
            gofs[h.hypothesis_id] = gof
        log_p = np.log(np.maximum(priors, 1e-15)) + np.array(lls)
        log_p -= float(logsumexp(log_p))
        post = np.exp(log_p)
        existing_summary["n_obs"] = int(len(observational_data))
        existing_summary["log_marginal_likelihoods_obs"] = {h.hypothesis_id: round(float(ll), 3) for h, ll in zip(hyps, lls)}
        existing_summary["goodness_of_fit_obs"] = gofs
        existing_summary["all_hypotheses_misspecified_on_obs"] = all(g.get("misspecified", False) for g in gofs.values())
    else:
        post = priors.copy()

    curr_entropy = _shannon_entropy_bits(post)
    post_dict = {h.hypothesis_id: float(p) for h, p in zip(hyps, post)}
    # If ALL candidate hypotheses fail observational goodness-of-fit, do NOT let posterior collapse
    # onto a misspecified model before selecting an informative diagnostic experiment!
    design_priors = (np.ones(K, dtype=float) / K) if existing_summary.get("all_hypotheses_misspecified_on_obs") else post

    # 2. Pairwise structural & equivalence diagnostics
    pair_rels = []
    why_insufficient: List[str] = []
    for i in range(K):
        for j in range(i + 1, K):
            rel = classify_hypothesis_pair(hyps[i], hyps[j], curr)
            pair_rels.append(rel)
            if rel["observationally_equivalent_on_current_vars"]:
                why_insufficient.append(
                    f"{hyps[i].hypothesis_id} and {hyps[j].hypothesis_id} are observationally equivalent on {curr} (sym KL={rel['sym_kl_observational']})."
                )
    if existing_summary.get("all_hypotheses_misspecified_on_obs"):
        curr_id_status = "ALL_CANDIDATE_HYPOTHESES_MISSPECIFIED_ON_OBS"
        why_insufficient.append("All candidate hypotheses show poor goodness-of-fit on existing observational data (possible omitted mechanism).")
    elif any(r["observationally_equivalent_on_current_vars"] for r in pair_rels):
        curr_id_status = "OBSERVATIONALLY_EQUIVALENT_OR_UNIDENTIFIED"
    elif float(np.max(post)) >= 0.90:
        curr_id_status = "ALREADY_RESOLVED_CONDITIONALLY_BY_OBSERVATIONAL_DATA"
    else:
        curr_id_status = "UNDERIDENTIFIED_OR_INSUFFICIENT_PRECISION"
        why_insufficient.append(f"Current posterior entropy is {curr_entropy:.3f} bits across {K} hypotheses; additional evidence needed.")

    # 3. Generate or use supplied candidate experiments
    cands = (
        list(candidate_experiments)
        if candidate_experiments is not None
        else generate_candidate_experiments(hyps, curr, sample_size_n=sample_size_n)
    )

    # 4. Evaluate each candidate experiment via BOED EIG
    evals: List[ExperimentEvaluation] = []
    for idx, exp in enumerate(cands):
        ev = _evaluate_single_experiment(
            exp=exp,
            hypotheses=hyps,
            priors=design_priors,
            n_mc_outer=n_mc_outer,
            n_param_inner=n_param_inner,
            seed=seed + 100 * (idx + 1),
            min_eig_bits=min_eig_bits,
            min_power=min_power,
        )
        evals.append(ev)

    # Rank strictly by expected_information_gain_bits descending (ties broken by power, then feasibility score)
    evals.sort(
        key=lambda e: (e.expected_information_gain_bits, e.discrimination_power_post80, e.feasibility_adjusted_score),
        reverse=True,
    )
    for rank, ev in enumerate(evals, start=1):
        ev.informativeness_rank = rank

    # Separate hypothetical informativeness from practical feasibility!
    informative = [e for e in evals if e.sufficiently_informative]
    informative_feasible = [e for e in informative if e.experiment.feasibility != ExperimentFeasibility.HYPOTHETICAL_ONLY]

    most_inf_hyp = evals[0].experiment.experiment_id if evals else None
    most_inf_feas = informative_feasible[0].experiment.experiment_id if informative_feasible else None

    if informative_feasible:
        rec_id = most_inf_feas
        rec_status = "RECOMMENDED_INFORMATIVE_EXPERIMENT"
    elif informative:
        rec_id = None
        rec_status = "HYPOTHETICAL_ONLY_NO_FEASIBLE_EXPERIMENT"
    else:
        rec_id = None
        rec_status = "NO_SUFFICIENTLY_INFORMATIVE_EXPERIMENT"

    return ExperimentDesignReport(
        phenomenon=hyps[0].phenomenon,
        competing_hypotheses=[h.hypothesis_id for h in hyps],
        current_observed_variables=curr,
        existing_evidence_summary=existing_summary,
        current_identification_status=curr_id_status,
        current_hypothesis_posteriors=post_dict,
        current_entropy_bits=curr_entropy,
        pairwise_relationships=pair_rels,
        evaluated_experiments=evals,
        recommended_experiment_id=rec_id,
        most_informative_hypothetical_id=most_inf_hyp,
        most_informative_feasible_id=most_inf_feas,
        recommendation_status=rec_status,
        why_current_data_insufficient=why_insufficient,
    )


def update_hypotheses_with_evidence(
    hypotheses: Sequence[EconomicHypothesis],
    prior_posteriors: Dict[str, float],
    experiment: CandidateExperiment,
    new_evidence_df: pd.DataFrame,
    n_param_draws: int = 32,
    seed: int = 9999,
) -> SequentialEvidenceUpdate:
    """Update posterior probabilities over competing hypotheses after receiving realized
    experimental data, AND check absolute goodness-of-fit to detect absent true mechanisms!"""
    hyps = list(hypotheses)
    K = len(hyps)
    priors = np.array([float(prior_posteriors.get(h.hypothesis_id, 1.0 / K)) for h in hyps], dtype=float)
    priors = priors / np.sum(priors)
    prior_ent = _shannon_entropy_bits(priors)

    log_margs: Dict[str, float] = {}
    gofs: Dict[str, Dict[str, Any]] = {}
    ll_vec = np.zeros(K, dtype=float)
    for idx, h in enumerate(hyps):
        ll, gof = _marginal_loglik_and_gof(
            df=new_evidence_df,
            hyp=h,
            vars_list=experiment.observed_variables_after,
            do_interventions=experiment.do_interventions,
            noise_sd_overrides=experiment.noise_sd_overrides,
            measurement_reliability=experiment.measurement_reliability,
            contamination_sd=experiment.contamination_sd,
            n_param_draws=n_param_draws,
            seed=seed + idx,
        )
        ll_vec[idx] = ll
        log_margs[h.hypothesis_id] = ll
        gofs[h.hypothesis_id] = gof

    log_post = np.log(np.maximum(priors, 1e-15)) + ll_vec
    log_post -= float(logsumexp(log_post))
    post = np.exp(log_post)
    post_ent = _shannon_entropy_bits(post)
    actual_ig = prior_ent - post_ent

    top_idx = int(np.argmax(post))
    top_id = hyps[top_idx].hypothesis_id
    top_p = float(post[top_idx])

    # Out-of-library misspecification detection: if EVERY hypothesis in the library fails absolute GoF!
    outside_library = all(g.get("misspecified", False) for g in gofs.values())

    if outside_library:
        verdict = "MODEL_MISSPECIFICATION_DETECTED_TRUE_MECHANISM_LIKELY_OUTSIDE_LIBRARY"
    elif top_p >= 0.85:
        verdict = f"HYPOTHESIS_SUPPORTED_CONDITIONALLY:{top_id}"
    elif top_p >= 0.65:
        verdict = f"MODERATE_EVIDENCE_FOR:{top_id}_ADDITIONAL_DISCRIMINATION_NEEDED"
    else:
        verdict = "REMAINS_UNRESOLVED_INSUFFICIENT_DISCRIMINATION"

    return SequentialEvidenceUpdate(
        experiment_id=experiment.experiment_id,
        prior_posteriors={h.hypothesis_id: float(p) for h, p in zip(hyps, priors)},
        updated_posteriors={h.hypothesis_id: float(p) for h, p in zip(hyps, post)},
        prior_entropy_bits=prior_ent,
        posterior_entropy_bits=post_ent,
        actual_information_gain_bits=actual_ig,
        log_marginal_likelihoods=log_margs,
        top_hypothesis_id=top_id,
        top_hypothesis_posterior=top_p,
        goodness_of_fit_by_hypothesis=gofs,
        true_mechanism_likely_outside_library=outside_library,
        update_verdict=verdict,
    )
