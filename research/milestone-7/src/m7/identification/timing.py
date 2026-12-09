"""Explicit Variable Timing Specification for Causal Models (Milestone 7 §7).

Eliminates Milestone 6's blanket `.shift(1)` control-variable lag defect.
Explicitly distinguishes:
  - contemporaneous controls (default lag 0 relative to treatment)
  - lagged controls (explicit lag >= 1 relative to treatment)
  - pretreatment variables
  - post-treatment variables (REJECTED as controls for total causal effect)
  - mediators (REJECTED as controls for total causal effect)
  - colliders (REJECTED as controls)
  - time-varying confounders (flagged UNSUPPORTED_DESIGN under static adjustment
    when affected by prior treatment)
  - feedback relationships (simultaneous or dynamic feedback)
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Sequence, Tuple


class VariableTimingRole(str, Enum):
    TREATMENT = "TREATMENT"
    OUTCOME = "OUTCOME"
    INSTRUMENT = "INSTRUMENT"
    CONTEMPORANEOUS_CONTROL = "CONTEMPORANEOUS_CONTROL"
    LAGGED_CONTROL = "LAGGED_CONTROL"
    PRETREATMENT = "PRETREATMENT"
    POST_TREATMENT = "POST_TREATMENT"
    MEDIATOR = "MEDIATOR"
    COLLIDER = "COLLIDER"
    TIME_VARYING_CONFOUNDER = "TIME_VARYING_CONFOUNDER"
    FEEDBACK_VARIABLE = "FEEDBACK_VARIABLE"


FORBIDDEN_TOTAL_EFFECT_CONTROL_ROLES = frozenset({
    VariableTimingRole.POST_TREATMENT,
    VariableTimingRole.MEDIATOR,
    VariableTimingRole.COLLIDER,
})


@dataclass(frozen=True)
class VariableTimingEntry:
    """Explicit timing metadata for one variable in a causal model."""
    name: str
    role: VariableTimingRole
    lag_relative_to_treatment: int = 0  # 0 = contemporaneous with treatment; >0 = lagged prior to treatment
    affected_by_prior_treatment: bool = False
    feedback_with: Optional[str] = None

    def __post_init__(self) -> None:
        if not isinstance(self.role, VariableTimingRole):
            object.__setattr__(self, "role", VariableTimingRole(self.role))
        if self.role == VariableTimingRole.LAGGED_CONTROL and self.lag_relative_to_treatment <= 0:
            raise ValueError(
                f"Variable '{self.name}' declared LAGGED_CONTROL must have lag_relative_to_treatment >= 1."
            )
        if self.role == VariableTimingRole.CONTEMPORANEOUS_CONTROL and self.lag_relative_to_treatment != 0:
            raise ValueError(
                f"Variable '{self.name}' declared CONTEMPORANEOUS_CONTROL must have lag_relative_to_treatment == 0."
            )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "role": self.role.value,
            "lag_relative_to_treatment": int(self.lag_relative_to_treatment),
            "affected_by_prior_treatment": bool(self.affected_by_prior_treatment),
            "feedback_with": self.feedback_with,
        }


@dataclass
class TimingSpec:
    """Complete timing specification for an identification & estimation problem.

    CRITICAL INVARIANT:
      - No blanket `.shift(1)` is ever applied to controls!
      - Unless a variable is explicitly declared `LAGGED_CONTROL` with lag L >= 1,
        controls are aligned contemporaneously with treatment (`shift = treatment_lag`).
      - Lagged outcome controls (`outcome_lags`) are included ONLY when explicitly
        requested (e.g., dynamic time-series models), NEVER blindly injected into
        static/cross-sectional regressions.
    """
    treatment_lag: int = 0
    outcome_lags: Tuple[int, ...] = ()
    treatment_lags_controls: Tuple[int, ...] = ()
    variables: Dict[str, VariableTimingEntry] = field(default_factory=dict)
    is_time_series: bool = False
    dynamic_feedback_present: bool = False
    estimand_kind: str = "total_causal_effect"  # "total_causal_effect" | "controlled_direct_effect" | "dynamic_impulse_response"
    dynamic_treatment_regime: bool = False

    def control_shift(self, col_name: str) -> int:
        """Exact DataFrame `.shift()` offset for a control variable (0 = contemporaneous with Y when treatment_lag=0)."""
        entry = self.variables.get(col_name)
        if entry is None:
            # Default: contemporaneous with treatment (NEVER blind .shift(1)!)
            return int(self.treatment_lag)
        if entry.role == VariableTimingRole.LAGGED_CONTROL:
            return int(self.treatment_lag) + int(entry.lag_relative_to_treatment)
        if entry.role == VariableTimingRole.PRETREATMENT:
            return int(self.treatment_lag) + max(0, int(entry.lag_relative_to_treatment))
        return int(self.treatment_lag) + int(entry.lag_relative_to_treatment)

    def validate_adjustment_set(
        self,
        adjustment_set: Sequence[str],
        design_regime: str,
    ) -> Dict[str, Any]:
        """Validate proposed adjustment controls against explicit timing roles.

        Returns:
          - valid: bool
          - unsupported_design: bool
          - violations: list of human-readable errors
          - unsupported_reason: optional reason when estimand is not supported by available static estimators
        """
        violations: List[str] = []
        unsupported_design = False
        unsupported_reason: Optional[str] = None

        for w in adjustment_set:
            entry = self.variables.get(w)
            if entry is None:
                continue
            if self.estimand_kind == "total_causal_effect" and entry.role in FORBIDDEN_TOTAL_EFFECT_CONTROL_ROLES:
                violations.append(
                    f"Control '{w}' has role {entry.role.value}, which biases a total causal effect estimate."
                )
            elif entry.role == VariableTimingRole.COLLIDER:
                violations.append(f"Control '{w}' is declared a COLLIDER; conditioning opens a spurious path.")
            elif entry.role == VariableTimingRole.POST_TREATMENT and self.estimand_kind != "controlled_direct_effect":
                violations.append(f"Control '{w}' is declared POST_TREATMENT; conditioning induces post-treatment bias.")
            elif entry.role == VariableTimingRole.TIME_VARYING_CONFOUNDER:
                if entry.affected_by_prior_treatment and (self.dynamic_treatment_regime or design_regime == "observational_only"):
                    unsupported_design = True
                    unsupported_reason = (
                        f"Time-varying confounder '{w}' affected by prior treatment induces treatment-confounder "
                        "feedback; standard regression adjustment is biased (requires g-estimation/MSM/IPW, "
                        "not silently substituted)."
                    )

        return {
            "valid": len(violations) == 0 and not unsupported_design,
            "unsupported_design": unsupported_design,
            "unsupported_reason": unsupported_reason,
            "violations": violations,
            "resolved_control_shifts": {w: self.control_shift(w) for w in adjustment_set},
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "treatment_lag": int(self.treatment_lag),
            "outcome_lags": list(self.outcome_lags),
            "treatment_lags_controls": list(self.treatment_lags_controls),
            "variables": {k: self.variables[k].to_dict() for k in sorted(self.variables.keys())},
            "is_time_series": bool(self.is_time_series),
            "dynamic_feedback_present": bool(self.dynamic_feedback_present),
            "estimand_kind": self.estimand_kind,
            "dynamic_treatment_regime": bool(self.dynamic_treatment_regime),
        }

    @classmethod
    def from_dict(cls, d: Optional[Dict[str, Any]]) -> "TimingSpec":
        if not d:
            return cls()
        vars_map: Dict[str, VariableTimingEntry] = {}
        for k, v in d.get("variables", {}).items():
            vars_map[str(k)] = VariableTimingEntry(
                name=str(v.get("name", k)),
                role=VariableTimingRole(v["role"]),
                lag_relative_to_treatment=int(v.get("lag_relative_to_treatment", 0)),
                affected_by_prior_treatment=bool(v.get("affected_by_prior_treatment", False)),
                feedback_with=v.get("feedback_with"),
            )
        return cls(
            treatment_lag=int(d.get("treatment_lag", 0)),
            outcome_lags=tuple(int(x) for x in d.get("outcome_lags", ())),
            treatment_lags_controls=tuple(int(x) for x in d.get("treatment_lags_controls", ())),
            variables=vars_map,
            is_time_series=bool(d.get("is_time_series", False)),
            dynamic_feedback_present=bool(d.get("dynamic_feedback_present", False)),
            estimand_kind=str(d.get("estimand_kind", "total_causal_effect")),
            dynamic_treatment_regime=bool(d.get("dynamic_treatment_regime", False)),
        )
