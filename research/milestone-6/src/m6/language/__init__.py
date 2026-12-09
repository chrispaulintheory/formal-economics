"""Economic Language Disambiguation & Competing Claim Decomposition (Milestone 6 §20)."""
from __future__ import annotations

from .disambiguation import (
    ClaimEpistemicRequirement,
    DisambiguatedClaim,
    build_oil_inflation_disambiguation,
    disambiguate_economic_statement,
)

__all__ = [
    "ClaimEpistemicRequirement",
    "DisambiguatedClaim",
    "build_oil_inflation_disambiguation",
    "disambiguate_economic_statement",
]
