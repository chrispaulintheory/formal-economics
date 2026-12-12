"""Reference vertical-slice claims for Protocol v0.1 Layer 0.

Claim registry: every registered claim exposes a ``build_*_claim() -> FormalClaim``
builder. The registry maps claim short-names to their builder functions so the
CLI audit reporter can discover and run claims without importing each module by
hand.
"""

from .ai_profit_paradox import build_ai_profit_paradox_claim
from .banks_lend_deposits import build_banks_lend_deposits_claim
from .romney_2011_greece import build_romney_2011_greece_claim

REGISTERED_CLAIMS: dict[str, callable] = {
    "banks_lend_deposits": build_banks_lend_deposits_claim,
    "romney_2011_greece": build_romney_2011_greece_claim,
    "ai_profit_paradox": build_ai_profit_paradox_claim,
}


def discover_claims() -> list[str]:
    """Return the sorted list of registered claim short-names."""
    return sorted(REGISTERED_CLAIMS)


def build_claim(name: str):
    """Build the FormalClaim for the given registered claim name.

    Raises ``KeyError`` for unknown names.
    """
    if name not in REGISTERED_CLAIMS:
        raise KeyError(f"Unknown claim: {name!r}. Registered: {discover_claims()}")
    return REGISTERED_CLAIMS[name]()


__all__ = [
    "build_banks_lend_deposits_claim",
    "build_romney_2011_greece_claim",
    "build_ai_profit_paradox_claim",
    "REGISTERED_CLAIMS",
    "discover_claims",
    "build_claim",
]
