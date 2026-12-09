"""Competing hypotheses, unbiased assumption-aware BOED, and repaired sequential learning."""
from .designer import (
    CandidateExperiment,
    ExperimentAssumptionItem,
    ExperimentFeasibility,
    ExperimentKind,
    compute_unbiased_eig,
    design_assumption_aware_experiments,
    update_hypotheses_sequentially,
)
from .hypotheses import (
    VARIABLE_SYNONYM_MAP,
    CausalEstimand,
    CompositeCycleError,
    EconomicHypothesis,
    LinearGaussianSCM,
    build_composite_hypothesis,
    canonicalize_variable_name,
    compare_causal_estimands,
    gaussian_kl_divergence,
)

__all__ = [
    "VARIABLE_SYNONYM_MAP",
    "CandidateExperiment",
    "CausalEstimand",
    "CompositeCycleError",
    "EconomicHypothesis",
    "ExperimentAssumptionItem",
    "ExperimentFeasibility",
    "ExperimentKind",
    "LinearGaussianSCM",
    "build_composite_hypothesis",
    "canonicalize_variable_name",
    "compare_causal_estimands",
    "compute_unbiased_eig",
    "design_assumption_aware_experiments",
    "gaussian_kl_divergence",
    "update_hypotheses_sequentially",
]
