"""Empirical Oil-Supply vs Global-Demand Replication, Audit, and Experiment Design (Milestone 6 §§15–19)."""
from __future__ import annotations

from .oil_discrimination import (
    build_kaenzig_monthly_dataset,
    build_oil_competing_hypotheses,
    build_oil_data_manifest,
    run_full_oil_discrimination_study,
    run_oil_experiment_design_analysis,
)

__all__ = [
    "build_kaenzig_monthly_dataset",
    "build_oil_competing_hypotheses",
    "build_oil_data_manifest",
    "run_full_oil_discrimination_study",
    "run_oil_experiment_design_analysis",
]
