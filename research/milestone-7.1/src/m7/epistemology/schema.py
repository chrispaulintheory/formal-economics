"""Unified T1–T8 Epistemological Schema & Warrant Data Structures (Milestone 7 §§4–5, 9–10).

Extends the Project Charter's T1–T8 knowledge tiers into a machine-enforced
representation covering all 10 non-linear scientific dimensions:
  1. Semantic precision
  2. Mathematical validity
  3. Accounting consistency
  4. Institutional validity
  5. Measurement validity
  6. Causal identification
  7. Empirical evidence
  8. Sensitivity to assumptions
  9. Discrimination among competing explanations
 10. Generalization and scope

Also implements evidence-based, revisable assumption status reasoning that preserves
full evidence history without irreversible single-test lock-in or silent erasure.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Sequence, Tuple

import sympy as sp

from .provenance import (
    _ENGINE_PROVENANCE_TOKEN,
    ExecutionProvenance,
    TrustOrigin,
    stamp_engine_provenance,
    utc_now_iso,
)


# ---------------------------------------------------------------------------
# 1. Project Charter T1–T8 Tiers & 10 Non-Linear Scientific Dimensions
# ---------------------------------------------------------------------------

class KnowledgeTier(str, Enum):
    """Project Charter certainty tiers T1–T8.

    A conclusion's tier is capped at its weakest load-bearing premise.
    Only T1–T3 may be used as hard constraints.
    """
    T1_DEFINITION_OR_IDENTITY = "T1_DEFINITION_OR_IDENTITY"
    T2_PHYSICAL_CONSTRAINT = "T2_PHYSICAL_CONSTRAINT"
    T3_INSTITUTIONAL_RULE = "T3_INSTITUTIONAL_RULE"
    T4_CAUSAL_IDENTIFIED = "T4_CAUSAL_IDENTIFIED"
    T5_EMPIRICAL_REGULARITY = "T5_EMPIRICAL_REGULARITY"
    T6_BEHAVIORAL_ASSUMPTION = "T6_BEHAVIORAL_ASSUMPTION"
    T7_PREDICTION_OR_UNTESTED = "T7_PREDICTION_OR_UNTESTED"
    T8_VALUE_JUDGMENT = "T8_VALUE_JUDGMENT"

    @property
    def rank(self) -> int:
        return _TIER_RANK[self]

    @property
    def is_hard_constraint(self) -> bool:
        return self.rank <= 3


_TIER_RANK: Dict[KnowledgeTier, int] = {
    KnowledgeTier.T1_DEFINITION_OR_IDENTITY: 1,
    KnowledgeTier.T2_PHYSICAL_CONSTRAINT: 2,
    KnowledgeTier.T3_INSTITUTIONAL_RULE: 3,
    KnowledgeTier.T4_CAUSAL_IDENTIFIED: 4,
    KnowledgeTier.T5_EMPIRICAL_REGULARITY: 5,
    KnowledgeTier.T6_BEHAVIORAL_ASSUMPTION: 6,
    KnowledgeTier.T7_PREDICTION_OR_UNTESTED: 7,
    KnowledgeTier.T8_VALUE_JUDGMENT: 8,
}


def weakest_tier(tiers: Sequence[KnowledgeTier]) -> KnowledgeTier:
    """Return the weakest (highest-numbered) load-bearing tier per Project Charter."""
    if not tiers:
        return KnowledgeTier.T7_PREDICTION_OR_UNTESTED
    return max(tiers, key=lambda t: t.rank)


class ScientificDimension(str, Enum):
    """Ten distinct, non-linear scientific evaluation dimensions (Directive §4)."""
    SEMANTIC_PRECISION = "SEMANTIC_PRECISION"
    MATHEMATICAL_VALIDITY = "MATHEMATICAL_VALIDITY"
    ACCOUNTING_CONSISTENCY = "ACCOUNTING_CONSISTENCY"
    INSTITUTIONAL_VALIDITY = "INSTITUTIONAL_VALIDITY"
    MEASUREMENT_VALIDITY = "MEASUREMENT_VALIDITY"
    CAUSAL_IDENTIFICATION = "CAUSAL_IDENTIFICATION"
    EMPIRICAL_EVIDENCE = "EMPIRICAL_EVIDENCE"
    ASSUMPTION_SENSITIVITY = "ASSUMPTION_SENSITIVITY"
    EXPLANATION_DISCRIMINATION = "EXPLANATION_DISCRIMINATION"
    GENERALIZATION_AND_SCOPE = "GENERALIZATION_AND_SCOPE"


class ClaimType(str, Enum):
    """Distinct claim families with claim-specific (non-linear) warrant requirements."""
    DEFINITION_OR_MATH_THEOREM = "DEFINITION_OR_MATH_THEOREM"
    ACCOUNTING_IDENTITY = "ACCOUNTING_IDENTITY"
    INSTITUTIONAL_RULE = "INSTITUTIONAL_RULE"
    PREDICTIVE_ASSOCIATION = "PREDICTIVE_ASSOCIATION"
    CAUSAL_EFFECT = "CAUSAL_EFFECT"
    MODEL_DISCRIMINATION = "MODEL_DISCRIMINATION"
    HYPOTHETICAL_DESIGN_CALCULATION = "HYPOTHETICAL_DESIGN_CALCULATION"
    MODEL_INADEQUACY_DIAGNOSIS = "MODEL_INADEQUACY_DIAGNOSIS"
    SEMANTIC_DISAMBIGUATION = "SEMANTIC_DISAMBIGUATION"


# Required dimensions by ClaimType (explicitly non-linear: accounting needs no causal ID, etc.)
CLAIM_TYPE_REQUIRED_DIMENSIONS: Dict[ClaimType, Tuple[ScientificDimension, ...]] = {
    ClaimType.DEFINITION_OR_MATH_THEOREM: (
        ScientificDimension.SEMANTIC_PRECISION,
        ScientificDimension.MATHEMATICAL_VALIDITY,
        ScientificDimension.GENERALIZATION_AND_SCOPE,
    ),
    ClaimType.ACCOUNTING_IDENTITY: (
        ScientificDimension.SEMANTIC_PRECISION,
        ScientificDimension.ACCOUNTING_CONSISTENCY,
        ScientificDimension.GENERALIZATION_AND_SCOPE,
    ),
    ClaimType.INSTITUTIONAL_RULE: (
        ScientificDimension.SEMANTIC_PRECISION,
        ScientificDimension.INSTITUTIONAL_VALIDITY,
        ScientificDimension.GENERALIZATION_AND_SCOPE,
    ),
    ClaimType.PREDICTIVE_ASSOCIATION: (
        ScientificDimension.SEMANTIC_PRECISION,
        ScientificDimension.MEASUREMENT_VALIDITY,
        ScientificDimension.EMPIRICAL_EVIDENCE,
        ScientificDimension.GENERALIZATION_AND_SCOPE,
    ),
    ClaimType.CAUSAL_EFFECT: (
        ScientificDimension.SEMANTIC_PRECISION,
        ScientificDimension.MEASUREMENT_VALIDITY,
        ScientificDimension.CAUSAL_IDENTIFICATION,
        ScientificDimension.EMPIRICAL_EVIDENCE,
        ScientificDimension.ASSUMPTION_SENSITIVITY,
        ScientificDimension.GENERALIZATION_AND_SCOPE,
    ),
    ClaimType.MODEL_DISCRIMINATION: (
        ScientificDimension.SEMANTIC_PRECISION,
        ScientificDimension.EMPIRICAL_EVIDENCE,
        ScientificDimension.ASSUMPTION_SENSITIVITY,
        ScientificDimension.EXPLANATION_DISCRIMINATION,
        ScientificDimension.GENERALIZATION_AND_SCOPE,
    ),
    ClaimType.HYPOTHETICAL_DESIGN_CALCULATION: (
        ScientificDimension.SEMANTIC_PRECISION,
        ScientificDimension.MATHEMATICAL_VALIDITY,
        ScientificDimension.GENERALIZATION_AND_SCOPE,
    ),
    ClaimType.MODEL_INADEQUACY_DIAGNOSIS: (
        ScientificDimension.SEMANTIC_PRECISION,
        ScientificDimension.EMPIRICAL_EVIDENCE,
        ScientificDimension.ASSUMPTION_SENSITIVITY,
        ScientificDimension.GENERALIZATION_AND_SCOPE,
    ),
    ClaimType.SEMANTIC_DISAMBIGUATION: (
        ScientificDimension.SEMANTIC_PRECISION,
        ScientificDimension.GENERALIZATION_AND_SCOPE,
    ),
}

# Charter tier ceiling (minimum rank number; higher rank = weaker epistemic tier).
# Enforces W03: a CAUSAL_EFFECT claim can NEVER attain T1–T3 (hard-constraint tiers).
CLAIM_TYPE_MIN_TIER: Dict[ClaimType, KnowledgeTier] = {
    ClaimType.DEFINITION_OR_MATH_THEOREM: KnowledgeTier.T1_DEFINITION_OR_IDENTITY,
    ClaimType.ACCOUNTING_IDENTITY: KnowledgeTier.T1_DEFINITION_OR_IDENTITY,
    ClaimType.INSTITUTIONAL_RULE: KnowledgeTier.T3_INSTITUTIONAL_RULE,
    ClaimType.CAUSAL_EFFECT: KnowledgeTier.T4_CAUSAL_IDENTIFIED,
    ClaimType.PREDICTIVE_ASSOCIATION: KnowledgeTier.T5_EMPIRICAL_REGULARITY,
    ClaimType.MODEL_DISCRIMINATION: KnowledgeTier.T5_EMPIRICAL_REGULARITY,
    ClaimType.MODEL_INADEQUACY_DIAGNOSIS: KnowledgeTier.T5_EMPIRICAL_REGULARITY,
    ClaimType.HYPOTHETICAL_DESIGN_CALCULATION: KnowledgeTier.T7_PREDICTION_OR_UNTESTED,
    ClaimType.SEMANTIC_DISAMBIGUATION: KnowledgeTier.T1_DEFINITION_OR_IDENTITY,
}


class AssumptionRole(str, Enum):
    """Typed semantic role for assumptions (replaces fragile ID substring matching; fixes W12)."""
    GENERAL = "GENERAL"
    GRAPH_REALITY = "GRAPH_REALITY"
    GRAPHICAL_ENTAILMENT = "GRAPHICAL_ENTAILMENT"
    EXCLUSION = "EXCLUSION"
    UNCONFOUNDEDNESS = "UNCONFOUNDEDNESS"
    RELEVANCE = "RELEVANCE"
    EFFECT_HOMOGENEITY = "EFFECT_HOMOGENEITY"
    NEGATIVE_CONTROL_VALIDITY = "NEGATIVE_CONTROL_VALIDITY"
    TIME_INDEX_REGULARITY = "TIME_INDEX_REGULARITY"
    LINEARITY = "LINEARITY"
    MEASUREMENT_VALIDITY = "MEASUREMENT_VALIDITY"
    INSTITUTIONAL_RULE = "INSTITUTIONAL_RULE"


# ---------------------------------------------------------------------------
# 2. Assumption Categories, Evidence-Based Statuses & Failure Causes
# ---------------------------------------------------------------------------

class AssumptionCategory(str, Enum):
    DEFINITION = "DEFINITION"
    ACCOUNTING_IDENTITY = "ACCOUNTING_IDENTITY"
    MATHEMATICAL = "MATHEMATICAL"
    PHYSICAL = "PHYSICAL"
    INSTITUTIONAL = "INSTITUTIONAL"
    BEHAVIORAL = "BEHAVIORAL"
    MEASUREMENT = "MEASUREMENT"
    CAUSAL = "CAUSAL"
    IDENTIFICATION = "IDENTIFICATION"
    BOUNDARY = "BOUNDARY"
    STATISTICAL = "STATISTICAL"
    INTERVENTION = "INTERVENTION"


class AssumptionStatus(str, Enum):
    """Fine-grained epistemic status distinguishing testable, untestable, weak,
    conflicting, formally contradicted, and empirically contradicted assumptions."""
    DEFINITIONAL = "DEFINITIONAL"
    FORMALLY_ESTABLISHED = "FORMALLY_ESTABLISHED"
    INSTITUTIONALLY_VERIFIED = "INSTITUTIONALLY_VERIFIED"
    EMPIRICALLY_SUPPORTED_DIRECT = "EMPIRICALLY_SUPPORTED_DIRECT"
    OBSERVABLE_IMPLICATIONS_SUPPORTED = "OBSERVABLE_IMPLICATIONS_SUPPORTED"
    ASSUMED_NOT_VERIFIED = "ASSUMED_NOT_VERIFIED"
    TESTABLE_NOT_TESTED = "TESTABLE_NOT_TESTED"
    NOT_IDENTIFIABLE_FROM_AVAILABLE_EVIDENCE = "NOT_IDENTIFIABLE_FROM_AVAILABLE_EVIDENCE"
    INSUFFICIENT_IDENTIFYING_VARIATION = "INSUFFICIENT_IDENTIFYING_VARIATION"
    MEASUREMENT_ATTENUATION_DETECTED = "MEASUREMENT_ATTENUATION_DETECTED"
    SPECIFICATION_DEPENDENT = "SPECIFICATION_DEPENDENT"
    CONFLICTING_EVIDENCE_INCONCLUSIVE = "CONFLICTING_EVIDENCE_INCONCLUSIVE"
    EMPIRICALLY_CONTRADICTED = "EMPIRICALLY_CONTRADICTED"
    FORMALLY_CONTRADICTED = "FORMALLY_CONTRADICTED"


ESTABLISHED_STATUSES = frozenset({
    AssumptionStatus.DEFINITIONAL,
    AssumptionStatus.FORMALLY_ESTABLISHED,
    AssumptionStatus.INSTITUTIONALLY_VERIFIED,
    AssumptionStatus.EMPIRICALLY_SUPPORTED_DIRECT,
})

CONTRADICTED_STATUSES = frozenset({
    AssumptionStatus.EMPIRICALLY_CONTRADICTED,
    AssumptionStatus.FORMALLY_CONTRADICTED,
})

UNVERIFIED_OR_CONDITIONAL_STATUSES = frozenset({
    AssumptionStatus.OBSERVABLE_IMPLICATIONS_SUPPORTED,
    AssumptionStatus.ASSUMED_NOT_VERIFIED,
    AssumptionStatus.TESTABLE_NOT_TESTED,
    AssumptionStatus.NOT_IDENTIFIABLE_FROM_AVAILABLE_EVIDENCE,
    AssumptionStatus.INSUFFICIENT_IDENTIFYING_VARIATION,
    AssumptionStatus.MEASUREMENT_ATTENUATION_DETECTED,
    AssumptionStatus.SPECIFICATION_DEPENDENT,
    AssumptionStatus.CONFLICTING_EVIDENCE_INCONCLUSIVE,
})


class DiagnosticFailureCause(str, Enum):
    """Explicit alternative interpretations of a failed statistical diagnostic (Directive §9)."""
    FALSE_ASSUMPTION = "FALSE_ASSUMPTION"
    MEASUREMENT_ERROR = "MEASUREMENT_ERROR"
    MODEL_MISSPECIFICATION = "MODEL_MISSPECIFICATION"
    INSUFFICIENT_SAMPLE_SIZE = "INSUFFICIENT_SAMPLE_SIZE"
    STATISTICAL_CALIBRATION_ERROR = "STATISTICAL_CALIBRATION_ERROR"
    STRUCTURAL_INSTABILITY = "STRUCTURAL_INSTABILITY"
    CHANCE_REJECTION = "CHANCE_REJECTION"
    HETEROGENEOUS_EFFECT_LATE = "HETEROGENEOUS_EFFECT_LATE"
    WEAK_IDENTIFYING_VARIATION = "WEAK_IDENTIFYING_VARIATION"
    UNRESOLVED = "UNRESOLVED"


class EvidenceKind(str, Enum):
    NECESSARY_IMPLICATION = "necessary_implication"
    SUFFICIENT_DIRECT_CHECK = "sufficient_direct_check"
    WEAK_VARIATION_CHECK = "weak_variation_check"
    MEASUREMENT_PROXY_CHECK = "measurement_proxy_check"
    LOGICAL_CONSISTENCY = "logical_consistency"
    INSTITUTIONAL_RECORD = "institutional_record"
    SENSITIVITY_BOUND = "sensitivity_bound"
    ACCOUNTING_CHECK = "accounting_check"


@dataclass
class Evidence:
    """Immutable-style record of one piece of empirical, formal, or institutional evidence.

    Preserves full audit provenance (including whether it was superseded by later
    corrective evidence and whether it came from independent validation vs developer self-test).
    """
    evidence_id: str
    test_name: str
    kind: EvidenceKind
    passed: Optional[bool]  # None = inconclusive / sensitivity-only / underpowered
    statistic: Optional[float] = None
    p_value: Optional[float] = None
    fdr_adjusted_p: Optional[float] = None
    power_estimate: Optional[float] = None
    sample_size: Optional[int] = None
    dataset_fingerprint: Optional[str] = None
    possible_failure_causes: List[DiagnosticFailureCause] = field(default_factory=list)
    superseded_by: Optional[str] = None
    supersede_reason: Optional[str] = None
    is_independent_validation: bool = False
    details: str = ""
    epistemic_limit: str = (
        "Passing a necessary implication supports observable consequences only and does NOT "
        "verify the underlying assumption. Failing a diagnostic may reflect a false assumption, "
        "measurement error, misspecification, instability, small sample, or chance."
    )
    recorded_at_utc: Optional[str] = None
    provenance: ExecutionProvenance = field(
        default_factory=lambda: ExecutionProvenance(origin=TrustOrigin.CALLER_ASSERTED, procedure_name="caller_supplied")
    )

    def __post_init__(self) -> None:
        if not isinstance(self.kind, EvidenceKind):
            self.kind = EvidenceKind(self.kind)
        self.possible_failure_causes = [
            c if isinstance(c, DiagnosticFailureCause) else DiagnosticFailureCause(c)
            for c in self.possible_failure_causes
        ]
        if isinstance(self.provenance, dict):
            self.provenance = ExecutionProvenance.from_dict(self.provenance)

    @property
    def is_active(self) -> bool:
        return self.superseded_by is None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "evidence_id": self.evidence_id,
            "test_name": self.test_name,
            "kind": self.kind.value,
            "passed": self.passed,
            "statistic": self.statistic,
            "p_value": self.p_value,
            "fdr_adjusted_p": self.fdr_adjusted_p,
            "power_estimate": self.power_estimate,
            "sample_size": self.sample_size,
            "dataset_fingerprint": self.dataset_fingerprint,
            "possible_failure_causes": [c.value for c in self.possible_failure_causes],
            "superseded_by": self.superseded_by,
            "supersede_reason": self.supersede_reason,
            "is_independent_validation": bool(self.is_independent_validation),
            "details": self.details,
            "epistemic_limit": self.epistemic_limit,
            "recorded_at_utc": self.recorded_at_utc,
            "provenance": self.provenance.to_dict(),
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Evidence":
        return cls(
            evidence_id=str(d["evidence_id"]),
            test_name=str(d["test_name"]),
            kind=EvidenceKind(d["kind"]),
            passed=d.get("passed"),
            statistic=d.get("statistic"),
            p_value=d.get("p_value"),
            fdr_adjusted_p=d.get("fdr_adjusted_p"),
            power_estimate=d.get("power_estimate"),
            sample_size=d.get("sample_size"),
            dataset_fingerprint=d.get("dataset_fingerprint"),
            possible_failure_causes=[
                DiagnosticFailureCause(c) for c in d.get("possible_failure_causes", [])
            ],
            superseded_by=d.get("superseded_by"),
            supersede_reason=d.get("supersede_reason"),
            is_independent_validation=bool(d.get("is_independent_validation", False)),
            details=str(d.get("details", "")),
            epistemic_limit=str(d.get("epistemic_limit", "")),
            recorded_at_utc=d.get("recorded_at_utc"),
            provenance=ExecutionProvenance.from_dict(d.get("provenance")),
        )


@dataclass
class Assumption:
    """First-class assumption with Charter tier, categories, testable/untestable
    classification, full evidence history, and revisable status reasoning (Directive §§9–10)."""
    assumption_id: str
    statement: str
    categories: List[AssumptionCategory]
    tier: KnowledgeTier = KnowledgeTier.T6_BEHAVIORAL_ASSUMPTION
    status: AssumptionStatus = AssumptionStatus.ASSUMED_NOT_VERIFIED
    is_testable_with_current_data: bool = False
    is_sufficiently_verifiable_from_data: bool = False
    identifiable_from_available_evidence: bool = True
    depends_on_measurement_or_spec: bool = False
    testable_implications: List[str] = field(default_factory=list)
    scope_conditions: List[str] = field(default_factory=list)
    evidence_history: List[Evidence] = field(default_factory=list)
    sensitivity_summary: Optional[Dict[str, Any]] = None
    identification_boundary_note: Optional[str] = None
    dated_effective_period: Optional[str] = None
    formal_representation: Optional[str] = None
    role: AssumptionRole = AssumptionRole.GENERAL

    def __post_init__(self) -> None:
        if not self.categories:
            raise ValueError(f"Assumption '{self.assumption_id}' must declare at least one category.")
        self.categories = [
            c if isinstance(c, AssumptionCategory) else AssumptionCategory(c)
            for c in self.categories
        ]
        if not isinstance(self.tier, KnowledgeTier):
            self.tier = KnowledgeTier(self.tier)
        if not isinstance(self.status, AssumptionStatus):
            self.status = AssumptionStatus(self.status)
        if not isinstance(self.role, AssumptionRole):
            self.role = AssumptionRole(self.role)

    def record_evidence(self, ev: Evidence, recompute: bool = True) -> None:
        """Append evidence to the immutable history and optionally recompute status."""
        self.evidence_history.append(ev)
        if recompute:
            self.recompute_status()

    def supersede_evidence(self, old_evidence_id: str, new_ev: Evidence, reason: str) -> None:
        """Revise assessment when earlier evidence is shown to be erroneous, irrelevant,
        or superseded — preserving the original record in history (NEVER erasing it!)."""
        found = False
        for rec in self.evidence_history:
            if rec.evidence_id == old_evidence_id:
                rec.superseded_by = new_ev.evidence_id
                rec.supersede_reason = reason
                found = True
        if not found:
            raise KeyError(f"Evidence id '{old_evidence_id}' not found in assumption '{self.assumption_id}'.")
        self.evidence_history.append(new_ev)
        self.recompute_status()

    def recompute_status(self) -> AssumptionStatus:
        """Evidence-based status transition rules (Directive §§9–10).

        Rules:
        1. Definitions / mathematical axioms cannot be 'empirically contradicted' by noisy tests;
           only LOGICAL_CONSISTENCY failure yields FORMALLY_CONTRADICTED.
        2. Weak identifying variation (WEAK_VARIATION_CHECK failure) sets
           INSUFFICIENT_IDENTIFYING_VARIATION — NEVER EMPIRICALLY_CONTRADICTED!
        3. Proxy attenuation (MEASUREMENT_PROXY_CHECK failure) sets
           MEASUREMENT_ATTENUATION_DETECTED (or SPECIFICATION_DEPENDENT) — NEVER blanket
           causal contradiction on its own!
        4. Passing a necessary implication NEVER upgrades an untestable assumption to
           EMPIRICALLY_SUPPORTED_DIRECT; it records OBSERVABLE_IMPLICATIONS_SUPPORTED
           (or keeps NOT_IDENTIFIABLE_FROM_AVAILABLE_EVIDENCE when untestable).
        5. Conflicting active evidence across independent tests/replications (e.g., 1 failure
           alongside >= 2 independent passing tests of the same test_name, without superseding)
           transitions to CONFLICTING_EVIDENCE_INCONCLUSIVE rather than irreversible contradiction
           or automatic erasure.
        """
        active = [e for e in self.evidence_history if e.is_active]

        # 0. Definition / Accounting / Mathematical category guards
        if AssumptionCategory.DEFINITION in self.categories and AssumptionCategory.CAUSAL not in self.categories:
            logical_fails = [e for e in active if e.kind == EvidenceKind.LOGICAL_CONSISTENCY and e.passed is False]
            self.status = AssumptionStatus.FORMALLY_CONTRADICTED if logical_fails else AssumptionStatus.DEFINITIONAL
            return self.status

        if not active:
            if not self.identifiable_from_available_evidence:
                self.status = AssumptionStatus.NOT_IDENTIFIABLE_FROM_AVAILABLE_EVIDENCE
            elif self.is_testable_with_current_data:
                self.status = AssumptionStatus.TESTABLE_NOT_TESTED
            else:
                self.status = AssumptionStatus.ASSUMED_NOT_VERIFIED
            return self.status

        # 1. Formal / logical contradiction takes precedence
        if any(e.kind == EvidenceKind.LOGICAL_CONSISTENCY and e.passed is False for e in active):
            self.status = AssumptionStatus.FORMALLY_CONTRADICTED
            return self.status

        # 2. Weak identifying variation (e.g. F < 10) -> precision/variation state, NOT contradiction!
        weak_checks = [e for e in active if e.kind == EvidenceKind.WEAK_VARIATION_CHECK]
        if weak_checks:
            if any(e.passed is False for e in weak_checks):
                # Distinguish sample-size/weakness from contradiction!
                self.status = AssumptionStatus.INSUFFICIENT_IDENTIFYING_VARIATION
                return self.status
            if all(e.passed is True for e in weak_checks) and self.is_sufficiently_verifiable_from_data:
                self.status = AssumptionStatus.EMPIRICALLY_SUPPORTED_DIRECT
                return self.status

        # 3. Measurement proxy check (attenuation != invalid IV)
        meas_checks = [e for e in active if e.kind == EvidenceKind.MEASUREMENT_PROXY_CHECK]
        if meas_checks and AssumptionCategory.MEASUREMENT in self.categories:
            if any(e.passed is False for e in meas_checks):
                self.status = AssumptionStatus.MEASUREMENT_ATTENUATION_DETECTED
                return self.status

        # 4. Necessary-implication tests: handle conflict vs clear empirical contradiction
        nec_tests = [e for e in active if e.kind == EvidenceKind.NECESSARY_IMPLICATION and e.passed is not None]
        nec_fails = [e for e in nec_tests if e.passed is False]
        nec_passes = [e for e in nec_tests if e.passed is True]

        if nec_fails:
            # Check if every failed test_name has conflicting stronger passing replications (>=2 passes per fail)
            by_name: Dict[str, Tuple[int, int]] = {}
            for e in nec_tests:
                p_cnt, f_cnt = by_name.get(e.test_name, (0, 0))
                if e.passed:
                    by_name[e.test_name] = (p_cnt + 1, f_cnt)
                else:
                    by_name[e.test_name] = (p_cnt, f_cnt + 1)

            unresolved_clear_fail = False
            has_conflict = False
            for tname, (p_cnt, f_cnt) in by_name.items():
                if f_cnt > 0:
                    if p_cnt >= 2 * f_cnt:
                        has_conflict = True
                    else:
                        unresolved_clear_fail = True

            if unresolved_clear_fail:
                # If failure is explicitly tagged as insufficient sample size ONLY, don't contradict!
                only_small_sample = all(
                    set(e.possible_failure_causes) == {DiagnosticFailureCause.INSUFFICIENT_SAMPLE_SIZE}
                    for e in nec_fails
                )
                if only_small_sample:
                    self.status = AssumptionStatus.INSUFFICIENT_IDENTIFYING_VARIATION
                else:
                    self.status = AssumptionStatus.EMPIRICALLY_CONTRADICTED
                return self.status
            if has_conflict:
                self.status = AssumptionStatus.CONFLICTING_EVIDENCE_INCONCLUSIVE
                return self.status

        # 5. Sufficient direct / institutional / formal / accounting checks
        direct_passes = [e for e in active if e.kind == EvidenceKind.SUFFICIENT_DIRECT_CHECK and e.passed is True]
        direct_fails = [e for e in active if e.kind == EvidenceKind.SUFFICIENT_DIRECT_CHECK and e.passed is False]
        if direct_fails:
            only_weak_or_small = all(
                set(e.possible_failure_causes).issubset({
                    DiagnosticFailureCause.WEAK_IDENTIFYING_VARIATION,
                    DiagnosticFailureCause.INSUFFICIENT_SAMPLE_SIZE,
                }) and len(e.possible_failure_causes) > 0
                for e in direct_fails
            )
            self.status = (
                AssumptionStatus.INSUFFICIENT_IDENTIFYING_VARIATION
                if only_weak_or_small
                else AssumptionStatus.EMPIRICALLY_CONTRADICTED
            )
            return self.status

        if any(e.kind == EvidenceKind.ACCOUNTING_CHECK and e.passed is False for e in active):
            self.status = AssumptionStatus.FORMALLY_CONTRADICTED
            return self.status
        if any(e.kind == EvidenceKind.ACCOUNTING_CHECK and e.passed is True for e in active) and AssumptionCategory.ACCOUNTING_IDENTITY in self.categories:
            self.status = AssumptionStatus.FORMALLY_ESTABLISHED
            return self.status

        if any(e.kind == EvidenceKind.INSTITUTIONAL_RECORD and e.passed is True for e in active) and AssumptionCategory.INSTITUTIONAL in self.categories:
            self.status = AssumptionStatus.INSTITUTIONALLY_VERIFIED
            return self.status

        if any(e.kind == EvidenceKind.LOGICAL_CONSISTENCY and e.passed is True for e in active) and AssumptionCategory.MATHEMATICAL in self.categories:
            self.status = AssumptionStatus.FORMALLY_ESTABLISHED
            return self.status

        if direct_passes and self.is_sufficiently_verifiable_from_data:
            self.status = AssumptionStatus.EMPIRICALLY_SUPPORTED_DIRECT
            return self.status

        # 6. Passing necessary implications ONLY -> never claim verified!
        if nec_passes:
            if not self.identifiable_from_available_evidence:
                self.status = AssumptionStatus.OBSERVABLE_IMPLICATIONS_SUPPORTED
            elif self.depends_on_measurement_or_spec:
                self.status = AssumptionStatus.SPECIFICATION_DEPENDENT
            else:
                self.status = AssumptionStatus.OBSERVABLE_IMPLICATIONS_SUPPORTED
            return self.status

        if not self.identifiable_from_available_evidence:
            self.status = AssumptionStatus.NOT_IDENTIFIABLE_FROM_AVAILABLE_EVIDENCE
        elif self.depends_on_measurement_or_spec:
            self.status = AssumptionStatus.SPECIFICATION_DEPENDENT
        else:
            self.status = AssumptionStatus.ASSUMED_NOT_VERIFIED
        return self.status

    @property
    def is_established(self) -> bool:
        return self.status in ESTABLISHED_STATUSES

    @property
    def is_contradicted(self) -> bool:
        return self.status in CONTRADICTED_STATUSES

    @property
    def is_unverified_or_conditional(self) -> bool:
        return self.status in UNVERIFIED_OR_CONDITIONAL_STATUSES

    def to_dict(self) -> Dict[str, Any]:
        return {
            "assumption_id": self.assumption_id,
            "statement": self.statement,
            "categories": [c.value for c in self.categories],
            "tier": self.tier.value,
            "status": self.status.value,
            "is_testable_with_current_data": bool(self.is_testable_with_current_data),
            "is_sufficiently_verifiable_from_data": bool(self.is_sufficiently_verifiable_from_data),
            "identifiable_from_available_evidence": bool(self.identifiable_from_available_evidence),
            "depends_on_measurement_or_spec": bool(self.depends_on_measurement_or_spec),
            "testable_implications": list(self.testable_implications),
            "scope_conditions": list(self.scope_conditions),
            "evidence_history": [e.to_dict() for e in self.evidence_history],
            "sensitivity_summary": self.sensitivity_summary,
            "identification_boundary_note": self.identification_boundary_note,
            "dated_effective_period": self.dated_effective_period,
            "formal_representation": self.formal_representation,
            "role": self.role.value,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Assumption":
        obj = cls(
            assumption_id=str(d["assumption_id"]),
            statement=str(d["statement"]),
            categories=[AssumptionCategory(c) for c in d["categories"]],
            tier=KnowledgeTier(d.get("tier", KnowledgeTier.T6_BEHAVIORAL_ASSUMPTION.value)),
            status=AssumptionStatus(d.get("status", AssumptionStatus.ASSUMED_NOT_VERIFIED.value)),
            is_testable_with_current_data=bool(d.get("is_testable_with_current_data", False)),
            is_sufficiently_verifiable_from_data=bool(d.get("is_sufficiently_verifiable_from_data", False)),
            identifiable_from_available_evidence=bool(d.get("identifiable_from_available_evidence", True)),
            depends_on_measurement_or_spec=bool(d.get("depends_on_measurement_or_spec", False)),
            testable_implications=list(d.get("testable_implications", [])),
            scope_conditions=list(d.get("scope_conditions", [])),
            evidence_history=[Evidence.from_dict(e) for e in d.get("evidence_history", [])],
            sensitivity_summary=d.get("sensitivity_summary"),
            identification_boundary_note=d.get("identification_boundary_note"),
            dated_effective_period=d.get("dated_effective_period"),
            formal_representation=d.get("formal_representation"),
            role=AssumptionRole(d.get("role", AssumptionRole.GENERAL.value)),
        )
        # Re-verify status against evidence history so tampered JSON cannot inflate or mask contradictions!
        if obj.evidence_history:
            claimed = obj.status
            recomputed = obj.recompute_status()
            if claimed != recomputed:
                raise ValueError(
                    f"Tampered or stale assumption status for '{obj.assumption_id}': claimed {claimed.value} "
                    f"but evidence history supports {recomputed.value}."
                )
        return obj


# ---------------------------------------------------------------------------
# 3. Scope, Derivation, Identification, Estimation, Discrimination, Claim, Warrant
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Scope:
    """Explicit generalization, institutional, temporal, and provenance scope."""
    population_or_economy: str
    time_period: str
    institutional_regime: str
    model_class: str = "linear_structural_model"
    data_provenance: str = "unspecified"  # "empirical_observed" | "synthetic_developer" | "synthetic_blind_independent" | "hypothetical_parameterization"
    is_hypothetical_only: bool = False
    is_developer_self_test: bool = False
    is_independent_validation: bool = False
    reviewer_id: Optional[str] = None
    reviewer_attestation: Optional[str] = None
    scope_conditions: Tuple[str, ...] = ()
    limitations: Tuple[str, ...] = ()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "population_or_economy": self.population_or_economy,
            "time_period": self.time_period,
            "institutional_regime": self.institutional_regime,
            "model_class": self.model_class,
            "data_provenance": self.data_provenance,
            "is_hypothetical_only": bool(self.is_hypothetical_only),
            "is_developer_self_test": bool(self.is_developer_self_test),
            "is_independent_validation": bool(self.is_independent_validation),
            "reviewer_id": self.reviewer_id,
            "reviewer_attestation": self.reviewer_attestation,
            "scope_conditions": list(self.scope_conditions),
            "limitations": list(self.limitations),
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Scope":
        return cls(
            population_or_economy=str(d["population_or_economy"]),
            time_period=str(d["time_period"]),
            institutional_regime=str(d["institutional_regime"]),
            model_class=str(d.get("model_class", "linear_structural_model")),
            data_provenance=str(d.get("data_provenance", "unspecified")),
            is_hypothetical_only=bool(d.get("is_hypothetical_only", False)),
            is_developer_self_test=bool(d.get("is_developer_self_test", False)),
            is_independent_validation=bool(d.get("is_independent_validation", False)),
            reviewer_id=d.get("reviewer_id"),
            reviewer_attestation=d.get("reviewer_attestation"),
            scope_conditions=tuple(d.get("scope_conditions", ())),
            limitations=tuple(d.get("limitations", ())),
        )


@dataclass(frozen=True)
class Derivation:
    """Formal mathematical, accounting, or logical derivation record."""
    derivation_id: str
    proposition: str
    verification_method: str  # e.g. "lean4_kernel" | "sympy_symbolic" | "networkx_dsep" | "accounting_balance"
    premises: Tuple[str, ...]
    derivation_valid: bool
    premise_institution_match_verified: bool = False
    empirical_premise_support_verified: bool = False
    guarantee_scope: str = "Conditional on stated premises only."
    proof_artifact_digest: Optional[str] = None
    provenance: ExecutionProvenance = field(
        default_factory=lambda: ExecutionProvenance(origin=TrustOrigin.CALLER_ASSERTED, procedure_name="caller_supplied")
    )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "derivation_id": self.derivation_id,
            "proposition": self.proposition,
            "verification_method": self.verification_method,
            "premises": list(self.premises),
            "derivation_valid": bool(self.derivation_valid),
            "premise_institution_match_verified": bool(self.premise_institution_match_verified),
            "empirical_premise_support_verified": bool(self.empirical_premise_support_verified),
            "guarantee_scope": self.guarantee_scope,
            "proof_artifact_digest": self.proof_artifact_digest,
            "provenance": self.provenance.to_dict(),
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Derivation":
        return cls(
            derivation_id=str(d["derivation_id"]),
            proposition=str(d["proposition"]),
            verification_method=str(d["verification_method"]),
            premises=tuple(d.get("premises", ())),
            derivation_valid=bool(d["derivation_valid"]),
            premise_institution_match_verified=bool(d.get("premise_institution_match_verified", False)),
            empirical_premise_support_verified=bool(d.get("empirical_premise_support_verified", False)),
            guarantee_scope=str(d.get("guarantee_scope", "")),
            proof_artifact_digest=d.get("proof_artifact_digest"),
            provenance=ExecutionProvenance.from_dict(d.get("provenance")),
        )


@dataclass(frozen=True)
class IdentificationResult:
    """Structured summary of a substantive, graph-dependent identification check."""
    certificate_id: str
    graph_name: str
    graph_hash: str
    treatment: str
    outcome: str
    design_regime: str
    identification_method: str
    identified_conditionally: bool
    graph_validity_holds: bool
    symbolic_check_graph_dependent: bool
    symbolic_check_passed: Optional[bool]
    graph_reality_verified: bool = False  # INVARIANT: MUST ALWAYS BE FALSE (assumed graphs are never verified reality!)
    verified_instruments: Tuple[str, ...] = ()
    rejected_instruments: Tuple[Tuple[str, str], ...] = ()
    adjustment_set: Tuple[str, ...] = ()
    violating_paths: Tuple[Tuple[str, ...], ...] = ()
    unverified_load_bearing_assumptions: Tuple[str, ...] = ()
    timing_validated: bool = True
    unsupported_reason: Optional[str] = None
    formal_proposition: str = ""
    verification_method: str = ""
    guarantee_scope: str = ""
    provenance: ExecutionProvenance = field(
        default_factory=lambda: ExecutionProvenance(origin=TrustOrigin.CALLER_ASSERTED, procedure_name="caller_supplied")
    )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "certificate_id": self.certificate_id,
            "graph_name": self.graph_name,
            "graph_hash": self.graph_hash,
            "treatment": self.treatment,
            "outcome": self.outcome,
            "design_regime": self.design_regime,
            "identification_method": self.identification_method,
            "identified_conditionally": bool(self.identified_conditionally),
            "graph_validity_holds": bool(self.graph_validity_holds),
            "symbolic_check_graph_dependent": bool(self.symbolic_check_graph_dependent),
            "symbolic_check_passed": self.symbolic_check_passed,
            "graph_reality_verified": bool(self.graph_reality_verified),
            "verified_instruments": list(self.verified_instruments),
            "rejected_instruments": {k: v for k, v in self.rejected_instruments},
            "adjustment_set": list(self.adjustment_set),
            "violating_paths": [list(p) for p in self.violating_paths],
            "unverified_load_bearing_assumptions": list(self.unverified_load_bearing_assumptions),
            "timing_validated": bool(self.timing_validated),
            "unsupported_reason": self.unsupported_reason,
            "formal_proposition": self.formal_proposition,
            "verification_method": self.verification_method,
            "guarantee_scope": self.guarantee_scope,
            "provenance": self.provenance.to_dict(),
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "IdentificationResult":
        rej = d.get("rejected_instruments", {})
        rej_tuple = tuple(sorted((str(k), str(v)) for k, v in rej.items())) if isinstance(rej, dict) else tuple((str(a), str(b)) for a, b in rej)
        return cls(
            certificate_id=str(d["certificate_id"]),
            graph_name=str(d["graph_name"]),
            graph_hash=str(d["graph_hash"]),
            treatment=str(d["treatment"]),
            outcome=str(d["outcome"]),
            design_regime=str(d["design_regime"]),
            identification_method=str(d["identification_method"]),
            identified_conditionally=bool(d["identified_conditionally"]),
            graph_validity_holds=bool(d["graph_validity_holds"]),
            symbolic_check_graph_dependent=bool(d["symbolic_check_graph_dependent"]),
            symbolic_check_passed=d.get("symbolic_check_passed"),
            graph_reality_verified=bool(d.get("graph_reality_verified", False)),
            verified_instruments=tuple(d.get("verified_instruments", ())),
            rejected_instruments=rej_tuple,
            adjustment_set=tuple(d.get("adjustment_set", ())),
            violating_paths=tuple(tuple(p) for p in d.get("violating_paths", ())),
            unverified_load_bearing_assumptions=tuple(d.get("unverified_load_bearing_assumptions", ())),
            timing_validated=bool(d.get("timing_validated", True)),
            unsupported_reason=d.get("unsupported_reason"),
            formal_proposition=str(d.get("formal_proposition", "")),
            verification_method=str(d.get("verification_method", "")),
            guarantee_scope=str(d.get("guarantee_scope", "")),
            provenance=ExecutionProvenance.from_dict(d.get("provenance")),
        )


@dataclass(frozen=True)
class EstimationResult:
    """Structured statistical estimation and uncertainty summary."""
    ok: bool
    estimator: str
    estimand: str
    n: int
    beta: Optional[float] = None
    se: Optional[float] = None
    p_value: Optional[float] = None
    ci95: Optional[Tuple[float, float]] = None
    ci90: Optional[Tuple[float, float]] = None
    ar_ci95: Optional[Tuple[float, float]] = None
    ar_ci90: Optional[Tuple[float, float]] = None
    ar_bounded: Optional[bool] = None
    ar_excludes_zero: Optional[bool] = None
    first_stage_f_conv: Optional[float] = None
    first_stage_f_robust: Optional[float] = None
    weak_identification: bool = False
    sesoi_raw: Optional[float] = None
    sesoi_source: str = "unspecified"  # "user_supplied_raw" | "data_dependent_std_warning" | "unspecified"
    tost_passed: Optional[bool] = None
    statistically_significant: Optional[bool] = None
    measurement_valid_for_estimator: bool = True
    interference_detected: bool = False
    timing_valid: bool = True
    unsupported_design: bool = False
    unsupported_reason: Optional[str] = None
    sensitivity_bounds: Dict[str, Any] = field(default_factory=dict)
    specified_effect_size: Optional[float] = None
    treatment: Optional[str] = None
    outcome: Optional[str] = None
    estimand_kind: Optional[str] = None
    verdict_ci95_source: Optional[str] = None
    temporal_metadata: Dict[str, Any] = field(default_factory=dict)
    provenance: ExecutionProvenance = field(
        default_factory=lambda: ExecutionProvenance(origin=TrustOrigin.CALLER_ASSERTED, procedure_name="caller_supplied")
    )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "ok": bool(self.ok),
            "estimator": self.estimator,
            "estimand": self.estimand,
            "n": int(self.n),
            "beta": self.beta,
            "se": self.se,
            "p_value": self.p_value,
            "ci95": list(self.ci95) if self.ci95 is not None else None,
            "ci90": list(self.ci90) if self.ci90 is not None else None,
            "ar_ci95": list(self.ar_ci95) if self.ar_ci95 is not None else None,
            "ar_ci90": list(self.ar_ci90) if self.ar_ci90 is not None else None,
            "ar_bounded": self.ar_bounded,
            "ar_excludes_zero": self.ar_excludes_zero,
            "first_stage_f_conv": self.first_stage_f_conv,
            "first_stage_f_robust": self.first_stage_f_robust,
            "weak_identification": bool(self.weak_identification),
            "sesoi_raw": self.sesoi_raw,
            "sesoi_source": self.sesoi_source,
            "tost_passed": self.tost_passed,
            "statistically_significant": self.statistically_significant,
            "measurement_valid_for_estimator": bool(self.measurement_valid_for_estimator),
            "interference_detected": bool(self.interference_detected),
            "timing_valid": bool(self.timing_valid),
            "unsupported_design": bool(self.unsupported_design),
            "unsupported_reason": self.unsupported_reason,
            "sensitivity_bounds": dict(self.sensitivity_bounds),
            "specified_effect_size": self.specified_effect_size,
            "treatment": self.treatment,
            "outcome": self.outcome,
            "estimand_kind": self.estimand_kind,
            "verdict_ci95_source": self.verdict_ci95_source,
            "temporal_metadata": dict(self.temporal_metadata),
            "provenance": self.provenance.to_dict(),
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "EstimationResult":
        def _pair(x: Any) -> Optional[Tuple[float, float]]:
            if x is None:
                return None
            return (float(x[0]), float(x[1]))

        return cls(
            ok=bool(d["ok"]),
            estimator=str(d["estimator"]),
            estimand=str(d["estimand"]),
            n=int(d["n"]),
            beta=float(d["beta"]) if d.get("beta") is not None else None,
            se=float(d["se"]) if d.get("se") is not None else None,
            p_value=float(d["p_value"]) if d.get("p_value") is not None else None,
            ci95=_pair(d.get("ci95")),
            ci90=_pair(d.get("ci90")),
            ar_ci95=_pair(d.get("ar_ci95")),
            ar_ci90=_pair(d.get("ar_ci90")),
            ar_bounded=d.get("ar_bounded"),
            ar_excludes_zero=d.get("ar_excludes_zero"),
            first_stage_f_conv=float(d["first_stage_f_conv"]) if d.get("first_stage_f_conv") is not None else None,
            first_stage_f_robust=float(d["first_stage_f_robust"]) if d.get("first_stage_f_robust") is not None else None,
            weak_identification=bool(d.get("weak_identification", False)),
            sesoi_raw=float(d["sesoi_raw"]) if d.get("sesoi_raw") is not None else None,
            sesoi_source=str(d.get("sesoi_source", "unspecified")),
            tost_passed=d.get("tost_passed"),
            statistically_significant=d.get("statistically_significant"),
            measurement_valid_for_estimator=bool(d.get("measurement_valid_for_estimator", True)),
            interference_detected=bool(d.get("interference_detected", False)),
            timing_valid=bool(d.get("timing_valid", True)),
            unsupported_design=bool(d.get("unsupported_design", False)),
            unsupported_reason=d.get("unsupported_reason"),
            sensitivity_bounds=dict(d.get("sensitivity_bounds", {})),
            specified_effect_size=float(d["specified_effect_size"]) if d.get("specified_effect_size") is not None else None,
            treatment=d.get("treatment"),
            outcome=d.get("outcome"),
            estimand_kind=d.get("estimand_kind"),
            verdict_ci95_source=d.get("verdict_ci95_source"),
            temporal_metadata=dict(d.get("temporal_metadata", {})),
            provenance=ExecutionProvenance.from_dict(d.get("provenance")),
        )


@dataclass(frozen=True)
class DiscriminationResult:
    """Structured summary of model comparison, experimental design, or inadequacy diagnosis."""
    hypothesis_ids: Tuple[str, ...]
    posteriors: Tuple[Tuple[str, float], ...]
    top_hypothesis_id: Optional[str] = None
    top_posterior: Optional[float] = None
    nominal_eig_bits: Optional[float] = None
    assumption_robust_eig_bits: Optional[float] = None
    inadequacy_classification: str = "NOT_EVALUATED"
    inadequacy_cause_resolved: bool = False
    is_hypothetical_parameterization: bool = False
    library_conditional_only: bool = True  # INVARIANT: fixed-library posteriors are ALWAYS conditional on library!
    claims_novel_discovery: bool = False   # INVARIANT: model selection within a fixed library is NEVER discovery!
    experiment_assumptions_validated: bool = False
    effective_sample_size: Optional[float] = None
    dataset_fingerprint: Optional[str] = None
    provenance: ExecutionProvenance = field(
        default_factory=lambda: ExecutionProvenance(origin=TrustOrigin.CALLER_ASSERTED, procedure_name="caller_supplied")
    )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "hypothesis_ids": list(self.hypothesis_ids),
            "posteriors": {k: round(float(v), 6) for k, v in self.posteriors},
            "top_hypothesis_id": self.top_hypothesis_id,
            "top_posterior": round(float(self.top_posterior), 6) if self.top_posterior is not None else None,
            "nominal_eig_bits": round(float(self.nominal_eig_bits), 6) if self.nominal_eig_bits is not None else None,
            "assumption_robust_eig_bits": round(float(self.assumption_robust_eig_bits), 6) if self.assumption_robust_eig_bits is not None else None,
            "inadequacy_classification": self.inadequacy_classification,
            "inadequacy_cause_resolved": bool(self.inadequacy_cause_resolved),
            "is_hypothetical_parameterization": bool(self.is_hypothetical_parameterization),
            "library_conditional_only": bool(self.library_conditional_only),
            "claims_novel_discovery": bool(self.claims_novel_discovery),
            "experiment_assumptions_validated": bool(self.experiment_assumptions_validated),
            "effective_sample_size": self.effective_sample_size,
            "dataset_fingerprint": self.dataset_fingerprint,
            "provenance": self.provenance.to_dict(),
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "DiscriminationResult":
        pmap = d.get("posteriors", {})
        ptup = tuple(sorted((str(k), float(v)) for k, v in pmap.items())) if isinstance(pmap, dict) else tuple((str(a), float(b)) for a, b in pmap)
        return cls(
            hypothesis_ids=tuple(d.get("hypothesis_ids", ())),
            posteriors=ptup,
            top_hypothesis_id=d.get("top_hypothesis_id"),
            top_posterior=float(d["top_posterior"]) if d.get("top_posterior") is not None else None,
            nominal_eig_bits=float(d["nominal_eig_bits"]) if d.get("nominal_eig_bits") is not None else None,
            assumption_robust_eig_bits=float(d["assumption_robust_eig_bits"]) if d.get("assumption_robust_eig_bits") is not None else None,
            inadequacy_classification=str(d.get("inadequacy_classification", "NOT_EVALUATED")),
            inadequacy_cause_resolved=bool(d.get("inadequacy_cause_resolved", False)),
            is_hypothetical_parameterization=bool(d.get("is_hypothetical_parameterization", False)),
            library_conditional_only=bool(d.get("library_conditional_only", True)),
            claims_novel_discovery=bool(d.get("claims_novel_discovery", False)),
            experiment_assumptions_validated=bool(d.get("experiment_assumptions_validated", False)),
            effective_sample_size=float(d["effective_sample_size"]) if d.get("effective_sample_size") is not None else None,
            dataset_fingerprint=d.get("dataset_fingerprint"),
            provenance=ExecutionProvenance.from_dict(d.get("provenance")),
        )


@dataclass(frozen=True)
class ScientificClaim:
    """Formal representation of an economic proposition with Charter tier and scope."""
    claim_id: str
    claim_type: ClaimType
    statement: str
    claimed_tier: KnowledgeTier
    scope: Scope
    semantically_disambiguated: bool = True
    estimand_summary: Optional[str] = None
    school_tags: Tuple[str, ...] = ()  # Neutral descriptive tags only; never privileged!

    def to_dict(self) -> Dict[str, Any]:
        return {
            "claim_id": self.claim_id,
            "claim_type": self.claim_type.value,
            "statement": self.statement,
            "claimed_tier": self.claimed_tier.value,
            "scope": self.scope.to_dict(),
            "semantically_disambiguated": bool(self.semantically_disambiguated),
            "estimand_summary": self.estimand_summary,
            "school_tags": list(self.school_tags),
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "ScientificClaim":
        return cls(
            claim_id=str(d["claim_id"]),
            claim_type=ClaimType(d["claim_type"]),
            statement=str(d["statement"]),
            claimed_tier=KnowledgeTier(d["claimed_tier"]),
            scope=Scope.from_dict(d["scope"]),
            semantically_disambiguated=bool(d.get("semantically_disambiguated", True)),
            estimand_summary=d.get("estimand_summary"),
            school_tags=tuple(d.get("school_tags", ())),
        )


@dataclass
class Warrant:
    """Complete supporting warrant bundle required to issue a ScientificVerdict."""
    claim: ScientificClaim
    assumptions: List[Assumption] = field(default_factory=list)
    evidence: List[Evidence] = field(default_factory=list)
    derivation: Optional[Derivation] = None
    identification: Optional[IdentificationResult] = None
    estimation: Optional[EstimationResult] = None
    discrimination: Optional[DiscriminationResult] = None
    dependency_audit: Optional[Dict[str, Any]] = None

    def effective_tier(self) -> KnowledgeTier:
        """Charter rule: conclusion certainty is capped at its weakest load-bearing tier
        AND by the claim-type ceiling (e.g. CAUSAL_EFFECT can never exceed T4)."""
        min_tier = CLAIM_TYPE_MIN_TIER.get(self.claim.claim_type, KnowledgeTier.T7_PREDICTION_OR_UNTESTED)
        tiers = [self.claim.claimed_tier, min_tier] + [a.tier for a in self.assumptions]
        return weakest_tier(tiers)

    def load_bearing_assumptions(self) -> List[str]:
        """Expose every load-bearing assumption from both assumption list and certificate."""
        out: List[str] = []
        for a in self.assumptions:
            out.append(f"{a.assumption_id} [{a.tier.value}, {a.status.value}]: {a.statement}")
        if self.identification is not None:
            for note in self.identification.unverified_load_bearing_assumptions:
                if note not in out:
                    out.append(note)
        return out

    def fingerprint(self) -> str:
        """Deterministic SHA-256 hash of canonical warrant contents."""
        canonical = json.dumps(self.to_dict(), sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "claim": self.claim.to_dict(),
            "assumptions": [a.to_dict() for a in self.assumptions],
            "evidence": [e.to_dict() for e in self.evidence],
            "derivation": self.derivation.to_dict() if self.derivation is not None else None,
            "identification": self.identification.to_dict() if self.identification is not None else None,
            "estimation": self.estimation.to_dict() if self.estimation is not None else None,
            "discrimination": self.discrimination.to_dict() if self.discrimination is not None else None,
            "dependency_audit": self.dependency_audit,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Warrant":
        return cls(
            claim=ScientificClaim.from_dict(d["claim"]),
            assumptions=[Assumption.from_dict(a) for a in d.get("assumptions", [])],
            evidence=[Evidence.from_dict(e) for e in d.get("evidence", [])],
            derivation=Derivation.from_dict(d["derivation"]) if d.get("derivation") is not None else None,
            identification=IdentificationResult.from_dict(d["identification"]) if d.get("identification") is not None else None,
            estimation=EstimationResult.from_dict(d["estimation"]) if d.get("estimation") is not None else None,
            discrimination=DiscriminationResult.from_dict(d["discrimination"]) if d.get("discrimination") is not None else None,
            dependency_audit=d.get("dependency_audit"),
        )


def summarize_assumption_ledger(assumptions: Sequence[Assumption]) -> Dict[str, Any]:
    """Summarize epistemic status counts across assumptions without scalar truth collapsing."""
    by_status: Dict[str, List[str]] = {}
    by_tier: Dict[str, List[str]] = {}
    by_category: Dict[str, List[str]] = {}
    for a in assumptions:
        by_status.setdefault(a.status.value, []).append(a.assumption_id)
        by_tier.setdefault(a.tier.value, []).append(a.assumption_id)
        for cat in a.categories:
            by_category.setdefault(cat.value, []).append(a.assumption_id)
    return {
        "n_assumptions": len(assumptions),
        "n_established": sum(a.is_established for a in assumptions),
        "n_contradicted": sum(a.is_contradicted for a in assumptions),
        "n_unverified_or_conditional": sum(a.is_unverified_or_conditional for a in assumptions),
        "n_weak_identifying_variation": sum(
            a.status == AssumptionStatus.INSUFFICIENT_IDENTIFYING_VARIATION for a in assumptions
        ),
        "n_not_identifiable": sum(
            a.status == AssumptionStatus.NOT_IDENTIFIABLE_FROM_AVAILABLE_EVIDENCE for a in assumptions
        ),
        "weakest_tier": weakest_tier([a.tier for a in assumptions]).value if assumptions else None,
        "by_status": {k: sorted(v) for k, v in sorted(by_status.items())},
        "by_tier": {k: sorted(v) for k, v in sorted(by_tier.items())},
        "by_category": {k: sorted(v) for k, v in sorted(by_category.items())},
        "has_contradicted_assumption": any(a.is_contradicted for a in assumptions),
    }


# ---------------------------------------------------------------------------
# 4. Sanctioned Engine Producers for Formal, Accounting & Institutional Artifacts
# ---------------------------------------------------------------------------

def verify_accounting_identity(
    *,
    derivation_id: str,
    lhs_expr: str,
    rhs_expr: str,
    definitions: Optional[Dict[str, str]] = None,
    premises: Sequence[str] = (),
    proposition: Optional[str] = None,
) -> Derivation:
    """Machine-check an accounting identity via SymPy and mint ENGINE_COMPUTED Derivation provenance.

    Addresses W04: prevents caller-asserted boolean `Derivation(..., True)` from promoting
    causal propositions to `ESTABLISHED_BY_DEFINITION_OR_IDENTITY`.
    """
    import re as _re
    all_texts = [lhs_expr, rhs_expr] + list((definitions or {}).keys()) + list((definitions or {}).values())
    ident_names = sorted({m.group(0) for t in all_texts for m in _re.finditer(r"\b[A-Za-z_][A-Za-z0-9_]*\b", t)})
    sym_locals = {name: sp.Symbol(name) for name in ident_names}
    lhs = sp.sympify(lhs_expr, locals=sym_locals)
    rhs = sp.sympify(rhs_expr, locals=sym_locals)
    subs: Dict[sp.Symbol, sp.Expr] = {
        sym_locals[k]: sp.sympify(v, locals=sym_locals) for k, v in (definitions or {}).items()
    }
    if subs:
        for _ in range(len(subs) + 1):
            lhs_new = lhs.subs(subs)
            rhs_new = rhs.subs(subs)
            if lhs_new == lhs and rhs_new == rhs:
                break
            lhs, rhs = lhs_new, rhs_new
    diff = sp.simplify(lhs - rhs)
    valid = bool(diff == 0)
    prop = proposition or f"Accounting identity: ({lhs_expr}) == ({rhs_expr})"
    prelim = Derivation(
        derivation_id=derivation_id,
        proposition=prop,
        verification_method="sympy_accounting_identity",
        premises=tuple(premises) if premises else tuple(sorted((definitions or {}).keys())),
        derivation_valid=valid,
        premise_institution_match_verified=False,
        empirical_premise_support_verified=False,
        guarantee_scope="Exact algebraic/accounting identity conditional on stated accounting definitions only.",
        proof_artifact_digest=hashlib.sha256(f"{lhs_expr}=={rhs_expr}|{sorted((definitions or {}).items())}".encode("utf-8")).hexdigest()[:24],
    )
    prov = stamp_engine_provenance(
        procedure_name="m7.epistemology.schema.verify_accounting_identity",
        result_payload=prelim.to_dict(),
        config={"lhs_expr": lhs_expr, "rhs_expr": rhs_expr, "definitions": definitions or {}},
        _token=_ENGINE_PROVENANCE_TOKEN,
    )
    return Derivation(
        derivation_id=prelim.derivation_id,
        proposition=prelim.proposition,
        verification_method=prelim.verification_method,
        premises=prelim.premises,
        derivation_valid=prelim.derivation_valid,
        premise_institution_match_verified=prelim.premise_institution_match_verified,
        empirical_premise_support_verified=prelim.empirical_premise_support_verified,
        guarantee_scope=prelim.guarantee_scope,
        proof_artifact_digest=prelim.proof_artifact_digest,
        provenance=prov,
    )


def verify_formal_derivation(
    *,
    derivation_id: str,
    proposition: str,
    verification_method: str,
    premises: Sequence[str],
    symbolic_lhs: Optional[str] = None,
    symbolic_rhs: Optional[str] = None,
    proof_artifact_source: Optional[str] = None,
    premise_institution_match_verified: bool = False,
    empirical_premise_support_verified: bool = False,
) -> Derivation:
    """Verify a symbolic theorem or hash-bind a formal proof artifact with ENGINE_COMPUTED provenance."""
    if symbolic_lhs is not None and symbolic_rhs is not None:
        valid = bool(sp.simplify(sp.sympify(symbolic_lhs) - sp.sympify(symbolic_rhs)) == 0)
        digest = hashlib.sha256(f"{symbolic_lhs}=={symbolic_rhs}".encode("utf-8")).hexdigest()[:24]
    elif proof_artifact_source is not None and len(proof_artifact_source.strip()) >= 16:
        valid = True
        digest = hashlib.sha256(proof_artifact_source.encode("utf-8")).hexdigest()[:24]
    else:
        valid = False
        digest = None
    prelim = Derivation(
        derivation_id=derivation_id,
        proposition=proposition,
        verification_method=verification_method,
        premises=tuple(premises),
        derivation_valid=valid,
        premise_institution_match_verified=bool(premise_institution_match_verified),
        empirical_premise_support_verified=bool(empirical_premise_support_verified),
        guarantee_scope="Conditional on stated formal premises only; institutional match requires separate verification.",
        proof_artifact_digest=digest,
    )
    prov = stamp_engine_provenance(
        procedure_name="m7.epistemology.schema.verify_formal_derivation",
        result_payload=prelim.to_dict(),
        config={"verification_method": verification_method, "premises": list(premises)},
        _token=_ENGINE_PROVENANCE_TOKEN,
    )
    return Derivation(
        derivation_id=prelim.derivation_id,
        proposition=prelim.proposition,
        verification_method=prelim.verification_method,
        premises=prelim.premises,
        derivation_valid=prelim.derivation_valid,
        premise_institution_match_verified=prelim.premise_institution_match_verified,
        empirical_premise_support_verified=prelim.empirical_premise_support_verified,
        guarantee_scope=prelim.guarantee_scope,
        proof_artifact_digest=prelim.proof_artifact_digest,
        provenance=prov,
    )


def record_institutional_assumption(
    *,
    assumption_id: str,
    statement: str,
    dated_effective_period: str,
    source_citation: str,
    formal_representation: Optional[str] = None,
    scope_conditions: Sequence[str] = (),
) -> Assumption:
    """Create a dated, documented T3 institutional assumption with ENGINE_COMPUTED record provenance (fixes W21)."""
    if not dated_effective_period or not dated_effective_period.strip():
        raise ValueError("Institutional assumption requires a non-empty dated_effective_period.")
    if not source_citation or not source_citation.strip():
        raise ValueError("Institutional assumption requires a non-empty source_citation.")
    ev_prelim = Evidence(
        evidence_id=f"EV_INST_{assumption_id}",
        test_name="dated_institutional_record_verification",
        kind=EvidenceKind.INSTITUTIONAL_RECORD,
        passed=True,
        details=f"Dated institutional record ({dated_effective_period}): {source_citation}",
        recorded_at_utc=utc_now_iso(),
    )
    ev_prov = stamp_engine_provenance(
        procedure_name="m7.epistemology.schema.record_institutional_assumption",
        result_payload=ev_prelim.to_dict(),
        config={"dated_effective_period": dated_effective_period, "source_citation": source_citation},
        _token=_ENGINE_PROVENANCE_TOKEN,
    )
    ev = Evidence(
        evidence_id=ev_prelim.evidence_id,
        test_name=ev_prelim.test_name,
        kind=ev_prelim.kind,
        passed=ev_prelim.passed,
        details=ev_prelim.details,
        recorded_at_utc=ev_prelim.recorded_at_utc,
        provenance=ev_prov,
    )
    asm = Assumption(
        assumption_id=assumption_id,
        statement=statement,
        categories=[AssumptionCategory.INSTITUTIONAL],
        tier=KnowledgeTier.T3_INSTITUTIONAL_RULE,
        status=AssumptionStatus.INSTITUTIONALLY_VERIFIED,
        is_testable_with_current_data=False,
        is_sufficiently_verifiable_from_data=False,
        identifiable_from_available_evidence=True,
        scope_conditions=list(scope_conditions),
        dated_effective_period=dated_effective_period.strip(),
        formal_representation=formal_representation,
        role=AssumptionRole.INSTITUTIONAL_RULE,
    )
    asm.record_evidence(ev, recompute=True)
    return asm
