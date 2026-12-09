"""Formal Epistemology of Economic Assumptions (Milestone 6 §3).

Distinguishes 10 non-mutually-exclusive assumption categories and 10 explicit
epistemic statuses. Strictly prohibits collapsing scientific credibility into
a single scalar truth score.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Sequence


class AssumptionCategory(str, Enum):
    """Non-mutually-exclusive roles an economic assumption can play."""
    DEFINITION = "DEFINITION"
    ACCOUNTING_IDENTITY = "ACCOUNTING_IDENTITY"
    MATHEMATICAL = "MATHEMATICAL"
    INSTITUTIONAL = "INSTITUTIONAL"
    BEHAVIORAL = "BEHAVIORAL"
    MEASUREMENT = "MEASUREMENT"
    CAUSAL = "CAUSAL"
    IDENTIFICATION = "IDENTIFICATION"
    BOUNDARY = "BOUNDARY"
    STATISTICAL = "STATISTICAL"


class EpistemicStatus(str, Enum):
    """Explicit epistemic status of a substantive assumption (never a scalar score)."""
    DEFINITIONAL = "DEFINITIONAL"
    FORMALLY_ESTABLISHED = "FORMALLY_ESTABLISHED"
    INSTITUTIONALLY_VERIFIED = "INSTITUTIONALLY_VERIFIED"
    EMPIRICALLY_SUPPORTED = "EMPIRICALLY_SUPPORTED"
    EMPIRICALLY_CONTRADICTED = "EMPIRICALLY_CONTRADICTED"
    ASSUMED_NOT_VERIFIED = "ASSUMED_NOT_VERIFIED"
    TESTABLE_NOT_TESTED = "TESTABLE_NOT_TESTED"
    UNTESTABLE_WITH_AVAILABLE_EVIDENCE = "UNTESTABLE_WITH_AVAILABLE_EVIDENCE"
    SENSITIVE_TO_SPECIFICATION = "SENSITIVE_TO_SPECIFICATION"
    UNKNOWN = "UNKNOWN"


VERIFIED_STATUSES = frozenset({
    EpistemicStatus.DEFINITIONAL,
    EpistemicStatus.FORMALLY_ESTABLISHED,
    EpistemicStatus.INSTITUTIONALLY_VERIFIED,
    EpistemicStatus.EMPIRICALLY_SUPPORTED,
})

UNSUPPORTED_STATUSES = frozenset({
    EpistemicStatus.ASSUMED_NOT_VERIFIED,
    EpistemicStatus.TESTABLE_NOT_TESTED,
    EpistemicStatus.UNTESTABLE_WITH_AVAILABLE_EVIDENCE,
    EpistemicStatus.SENSITIVE_TO_SPECIFICATION,
    EpistemicStatus.UNKNOWN,
})


@dataclass
class AssumptionTestRecord:
    """Record of one empirical, logical, or institutional check applied to an assumption."""
    test_name: str
    test_kind: str  # "necessary_implication" | "sufficient_evidence" | "logical_consistency" | "sensitivity_bound" | "institutional_check"
    passed: Optional[bool]  # None when inconclusive or sensitivity-only
    statistic: Optional[float] = None
    p_value: Optional[float] = None
    details: str = ""
    epistemic_limit: str = (
        "Passing a necessary implication does NOT prove the assumption holds; "
        "failing a necessary implication contradicts the assumption (up to test size and auxiliary assumptions)."
    )

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class Assumption:
    """First-class formal representation of an economic assumption.

    Supports multiple categories (e.g., an exclusion restriction can be simultaneously
    CAUSAL, IDENTIFICATION, and INSTITUTIONAL) and tracks exact epistemic status
    plus test records without collapsing credibility into a numerical score.
    """
    assumption_id: str
    statement: str
    categories: List[AssumptionCategory]
    status: EpistemicStatus = EpistemicStatus.ASSUMED_NOT_VERIFIED
    formal_representation: Optional[str] = None
    is_testable_with_current_data: bool = False
    is_sufficiently_verifiable_from_data: bool = False
    testable_implications: List[str] = field(default_factory=list)
    scope_conditions: List[str] = field(default_factory=list)
    test_records: List[AssumptionTestRecord] = field(default_factory=list)
    sensitivity_summary: Optional[Dict[str, Any]] = None
    identification_boundary_note: Optional[str] = None
    propositional_tag: Optional[str] = None  # optional tag for Z3 institutional/logical consistency checks

    def __post_init__(self) -> None:
        if not self.categories:
            raise ValueError(f"Assumption '{self.assumption_id}' must belong to at least one AssumptionCategory.")
        # Normalize strings to enums if passed as raw strings
        self.categories = [
            c if isinstance(c, AssumptionCategory) else AssumptionCategory(c)
            for c in self.categories
        ]
        if not isinstance(self.status, EpistemicStatus):
            self.status = EpistemicStatus(self.status)

    def record_test(self, record: AssumptionTestRecord) -> None:
        """Attach a test result and update epistemic status strictly obeying necessary-vs-sufficient logic.

        EPISTEMIC GUARD:
          - Failing a necessary implication (or logical consistency) moves status to EMPIRICALLY_CONTRADICTED.
          - Passing a necessary-only implication (e.g. placebo, overidentification, strong first stage for exclusion)
            NEVER upgrades an untestable assumption to EMPIRICALLY_SUPPORTED; it remains ASSUMED_NOT_VERIFIED
            or UNTESTABLE_WITH_AVAILABLE_EVIDENCE (with the passed necessary check recorded).
          - Only a `sufficient_evidence` check (e.g., first-stage relevance F >= 10 for relevance itself,
            direct accounting check, or institutional verification) can upgrade status to EMPIRICALLY_SUPPORTED
            or INSTITUTIONALLY_VERIFIED.
        """
        self.test_records.append(record)
        if record.passed is False:
            self.status = EpistemicStatus.EMPIRICALLY_CONTRADICTED
            return

        if record.passed is True:
            # Never override an existing contradiction from another test
            if self.status == EpistemicStatus.EMPIRICALLY_CONTRADICTED:
                return
            if record.test_kind == "sufficient_evidence" and self.is_sufficiently_verifiable_from_data:
                self.status = EpistemicStatus.EMPIRICALLY_SUPPORTED
            elif record.test_kind == "institutional_check":
                self.status = EpistemicStatus.INSTITUTIONALLY_VERIFIED
            elif record.test_kind == "logical_consistency" and AssumptionCategory.MATHEMATICAL in self.categories:
                self.status = EpistemicStatus.FORMALLY_ESTABLISHED
            elif record.test_kind == "necessary_implication":
                # Crucial epistemic boundary: passing a necessary check does NOT prove the assumption!
                if self.status == EpistemicStatus.TESTABLE_NOT_TESTED:
                    self.status = (
                        EpistemicStatus.UNTESTABLE_WITH_AVAILABLE_EVIDENCE
                        if not self.is_sufficiently_verifiable_from_data
                        else EpistemicStatus.ASSUMED_NOT_VERIFIED
                    )

    @property
    def is_verified(self) -> bool:
        return self.status in VERIFIED_STATUSES

    @property
    def is_contradicted(self) -> bool:
        return self.status == EpistemicStatus.EMPIRICALLY_CONTRADICTED

    @property
    def is_unsupported(self) -> bool:
        return self.status in UNSUPPORTED_STATUSES

    def to_dict(self) -> Dict[str, Any]:
        return {
            "assumption_id": self.assumption_id,
            "statement": self.statement,
            "categories": [c.value for c in self.categories],
            "status": self.status.value,
            "formal_representation": self.formal_representation,
            "is_testable_with_current_data": self.is_testable_with_current_data,
            "is_sufficiently_verifiable_from_data": self.is_sufficiently_verifiable_from_data,
            "testable_implications": list(self.testable_implications),
            "scope_conditions": list(self.scope_conditions),
            "test_records": [r.to_dict() for r in self.test_records],
            "sensitivity_summary": self.sensitivity_summary,
            "identification_boundary_note": self.identification_boundary_note,
            "propositional_tag": self.propositional_tag,
        }


def summarize_assumption_ledger(assumptions: Sequence[Assumption]) -> Dict[str, Any]:
    """Summarize epistemic status counts across an assumption set WITHOUT scalar scoring."""
    by_status: Dict[str, List[str]] = {}
    by_category: Dict[str, List[str]] = {}
    for a in assumptions:
        by_status.setdefault(a.status.value, []).append(a.assumption_id)
        for cat in a.categories:
            by_category.setdefault(cat.value, []).append(a.assumption_id)
    return {
        "n_assumptions": len(assumptions),
        "n_verified": sum(a.is_verified for a in assumptions),
        "n_contradicted": sum(a.is_contradicted for a in assumptions),
        "n_unsupported": sum(a.is_unsupported for a in assumptions),
        "n_untestable_with_available_evidence": sum(
            a.status == EpistemicStatus.UNTESTABLE_WITH_AVAILABLE_EVIDENCE for a in assumptions
        ),
        "by_status": by_status,
        "by_category": by_category,
        "has_contradicted_assumption": any(a.is_contradicted for a in assumptions),
        "all_assumptions_verified": all(a.is_verified for a in assumptions) and len(assumptions) > 0,
    }
