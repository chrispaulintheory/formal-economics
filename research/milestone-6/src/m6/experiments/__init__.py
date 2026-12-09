"""Discriminating Experiment Designer (Milestone 6 §§9–10)."""
from __future__ import annotations

from .designer import (
    CandidateExperiment,
    ExperimentDesignReport,
    ExperimentEvaluation,
    ExperimentFeasibility,
    ExperimentKind,
    SequentialEvidenceUpdate,
    design_discriminating_experiments,
    generate_candidate_experiments,
    update_hypotheses_with_evidence,
)

__all__ = [
    "CandidateExperiment",
    "ExperimentDesignReport",
    "ExperimentEvaluation",
    "ExperimentFeasibility",
    "ExperimentKind",
    "SequentialEvidenceUpdate",
    "design_discriminating_experiments",
    "generate_candidate_experiments",
    "update_hypotheses_with_evidence",
]
