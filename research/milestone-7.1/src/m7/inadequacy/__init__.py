"""Nuisance-robust model inadequacy diagnostics."""
from .diagnostics import (
    InadequacyClassification,
    diagnose_model_inadequacy,
    estimate_effective_sample_size,
)

__all__ = [
    "InadequacyClassification",
    "diagnose_model_inadequacy",
    "estimate_effective_sample_size",
]
