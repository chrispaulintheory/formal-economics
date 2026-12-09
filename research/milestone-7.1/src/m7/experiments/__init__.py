"""Competing hypotheses, unbiased assumption-aware BOED, lineage deduplication, and sequential learning."""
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
from .lineage import (
    EvidenceLineageMetadata,
    build_dataset_evidence_summary,
    check_evidence_dependence_and_regime_shift,
    compute_order_invariant_content_hash,
    deduplicate_within_dataset,
)

__all__ = [
    "VARIABLE_SYNONYM_MAP",
    "CandidateExperiment",
    "CausalEstimand",
    "CompositeCycleError",
    "EconomicHypothesis",
    "EvidenceLineageMetadata",
    "ExperimentAssumptionItem",
    "ExperimentFeasibility",
    "ExperimentKind",
    "LinearGaussianSCM",
    "build_composite_hypothesis",
    "build_dataset_evidence_summary",
    "canonicalize_variable_name",
    "check_evidence_dependence_and_regime_shift",
    "compare_causal_estimands",
    "compute_order_invariant_content_hash",
    "compute_unbiased_eig",
    "deduplicate_within_dataset",
    "design_assumption_aware_experiments",
    "gaussian_kl_divergence",
    "update_hypotheses_sequentially",
]
