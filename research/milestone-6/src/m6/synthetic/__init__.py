"""Controlled Synthetic Evaluation Scenarios & Metrics (Milestone 6 §§11–13)."""
from __future__ import annotations

from .scenarios import (
    AUDIT_SCENARIOS,
    DESIGN_WORLDS,
    cluster_bootstrap_ci95,
    generate_audit_scenario,
    generate_design_world,
    wilson_ci95,
)

__all__ = [
    "AUDIT_SCENARIOS",
    "DESIGN_WORLDS",
    "cluster_bootstrap_ci95",
    "generate_audit_scenario",
    "generate_design_world",
    "wilson_ci95",
]
