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

import numpy as np
import pandas as pd


class EstimandKind(str, Enum):
    """Explicitly distinguished economic estimands (Milestone 7.1 — Repair C).

    The engine NEVER silently substitutes contemporaneous impact OLS for a dynamic,
    cumulative, long-run, or direct estimand.
    """
    TOTAL_CAUSAL_EFFECT = "total_causal_effect"
    CONTEMPORANEOUS_IMPACT = "contemporaneous_impact"
    HORIZON_IMPULSE_RESPONSE = "horizon_impulse_response"
    CUMULATIVE_IMPULSE_RESPONSE = "cumulative_impulse_response"
    LONG_RUN_MULTIPLIER = "long_run_multiplier"
    CONTROLLED_DIRECT_EFFECT = "controlled_direct_effect"
    DYNAMIC_IMPULSE_RESPONSE = "dynamic_impulse_response"  # underspecified unless horizon+aggregation given


@dataclass(frozen=True)
class EstimandSpec:
    """Complete structured estimand contract (intervention, outcome, timing, horizon, aggregation)."""
    estimand_kind: EstimandKind = EstimandKind.TOTAL_CAUSAL_EFFECT
    treatment: Optional[str] = None
    outcome: Optional[str] = None
    horizon_start: int = 0
    horizon_end: int = 0
    aggregation: str = "point_h"  # "point_h" | "cumulative_sum" | "long_run_ratio"
    effect_type: str = "total"    # "total" | "direct"

    def __post_init__(self) -> None:
        if not isinstance(self.estimand_kind, EstimandKind):
            object.__setattr__(self, "estimand_kind", EstimandKind(self.estimand_kind))
        if int(self.horizon_start) < 0 or int(self.horizon_end) < int(self.horizon_start):
            raise ValueError(
                f"Invalid horizon range [{self.horizon_start}, {self.horizon_end}]: require 0 <= horizon_start <= horizon_end."
            )

    def describe(self, treatment: str, outcome: str) -> str:
        t_name = self.treatment or treatment
        y_name = self.outcome or outcome
        if self.estimand_kind == EstimandKind.CUMULATIVE_IMPULSE_RESPONSE:
            return (
                f"cumulative_impulse_response[h={self.horizon_start}..{self.horizon_end}, "
                f"agg={self.aggregation}, type={self.effect_type}]({t_name} -> {y_name})"
            )
        if self.estimand_kind == EstimandKind.HORIZON_IMPULSE_RESPONSE:
            return (
                f"horizon_impulse_response[h={self.horizon_start}, "
                f"agg={self.aggregation}, type={self.effect_type}]({t_name} -> {y_name})"
            )
        return (
            f"{self.estimand_kind.value}[h={self.horizon_start}..{self.horizon_end}, "
            f"agg={self.aggregation}, type={self.effect_type}]({t_name} -> {y_name})"
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "estimand_kind": self.estimand_kind.value,
            "treatment": self.treatment,
            "outcome": self.outcome,
            "horizon_start": int(self.horizon_start),
            "horizon_end": int(self.horizon_end),
            "aggregation": self.aggregation,
            "effect_type": self.effect_type,
        }

    @classmethod
    def from_dict(cls, d: Optional[Dict[str, Any]]) -> Optional["EstimandSpec"]:
        if not d:
            return None
        return cls(
            estimand_kind=EstimandKind(d.get("estimand_kind", EstimandKind.TOTAL_CAUSAL_EFFECT.value)),
            treatment=d.get("treatment"),
            outcome=d.get("outcome"),
            horizon_start=int(d.get("horizon_start", 0)),
            horizon_end=int(d.get("horizon_end", d.get("horizon_start", 0))),
            aggregation=str(d.get("aggregation", "point_h")),
            effect_type=str(d.get("effect_type", "total")),
        )


# Estimator capability registry by design_regime (Repair C: hard refusal outside declared support!)
DESIGN_SUPPORTED_ESTIMAND_KINDS: Dict[str, frozenset] = {
    "observational_only": frozenset({
        EstimandKind.TOTAL_CAUSAL_EFFECT.value,
        EstimandKind.CONTEMPORANEOUS_IMPACT.value,
        EstimandKind.HORIZON_IMPULSE_RESPONSE.value,
        EstimandKind.CUMULATIVE_IMPULSE_RESPONSE.value,
    }),
    "instrumental_variable": frozenset({
        EstimandKind.TOTAL_CAUSAL_EFFECT.value,
        EstimandKind.CONTEMPORANEOUS_IMPACT.value,
        EstimandKind.HORIZON_IMPULSE_RESPONSE.value,
    }),
    "local_projection_external_shock": frozenset({
        EstimandKind.TOTAL_CAUSAL_EFFECT.value,
        EstimandKind.CONTEMPORANEOUS_IMPACT.value,
        EstimandKind.HORIZON_IMPULSE_RESPONSE.value,
    }),
    "controlled_intervention": frozenset({
        EstimandKind.TOTAL_CAUSAL_EFFECT.value,
        EstimandKind.CONTEMPORANEOUS_IMPACT.value,
    }),
}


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
    estimand_kind: str = "total_causal_effect"
    dynamic_treatment_regime: bool = False
    # Repair C: explicit horizon & aggregation fields (optional EstimandSpec overrides defaults)
    horizon_start: Optional[int] = None
    horizon_end: Optional[int] = None
    aggregation: Optional[str] = None
    effect_type: str = "total"
    estimand_spec: Optional[EstimandSpec] = None
    # Repair D: explicit time indexing & sampling frequency contract
    time_index_col: Optional[str] = None
    sampling_frequency: str = "integer_step"  # "integer_step" | "monthly" | "quarterly" | "annual" | "daily"
    period_step: int = 1
    strict_regular_grid: bool = False

    def requires_time_index(self, control_cols: Sequence[str] = ()) -> bool:
        """Return True whenever any temporal lag/lead/dynamic operation requires an explicit time index."""
        if self.is_time_series:
            return True
        if int(self.treatment_lag) != 0:
            return True
        if self.outcome_lags or self.treatment_lags_controls:
            return True
        espec = self.resolved_estimand_spec()
        if espec.estimand_kind in (
            EstimandKind.HORIZON_IMPULSE_RESPONSE,
            EstimandKind.CUMULATIVE_IMPULSE_RESPONSE,
        ):
            return True
        for col in set(control_cols) | set(self.variables.keys()):
            if self.control_shift(col) != 0:
                return True
        return False

    def resolved_estimand_spec(self, treatment: Optional[str] = None, outcome: Optional[str] = None) -> EstimandSpec:
        """Return canonical EstimandSpec reconciling explicit estimand_spec and flat TimingSpec fields."""
        if self.estimand_spec is not None:
            return self.estimand_spec
        raw_kind = str(self.estimand_kind or "total_causal_effect")
        try:
            ek = EstimandKind(raw_kind)
        except ValueError:
            ek = EstimandKind.DYNAMIC_IMPULSE_RESPONSE
        h0 = int(self.horizon_start) if self.horizon_start is not None else int(self.treatment_lag)
        h1 = int(self.horizon_end) if self.horizon_end is not None else h0
        if self.aggregation is not None:
            agg = self.aggregation
        elif ek == EstimandKind.CUMULATIVE_IMPULSE_RESPONSE:
            agg = "cumulative_sum"
        elif ek == EstimandKind.LONG_RUN_MULTIPLIER:
            agg = "long_run_ratio"
        else:
            agg = "point_h"
        eff_t = "direct" if ek == EstimandKind.CONTROLLED_DIRECT_EFFECT else self.effect_type
        return EstimandSpec(
            estimand_kind=ek,
            treatment=treatment,
            outcome=outcome,
            horizon_start=h0,
            horizon_end=h1,
            aggregation=agg,
            effect_type=eff_t,
        )

    def check_estimand_support(self, design_regime: str) -> Tuple[bool, Optional[str]]:
        """Verify whether the declared estimand is honestly supported by the chosen design/estimator (Repair C).

        Never silently substitutes impact OLS for dynamic, cumulative, long-run, or direct estimands!
        """
        raw_kind = str(self.estimand_kind or "total_causal_effect")
        if self.estimand_spec is not None:
            raw_kind = self.estimand_spec.estimand_kind.value
        known_values = {e.value for e in EstimandKind}
        if raw_kind not in known_values:
            return (
                False,
                f"Unsupported/unrecognized estimand_kind '{raw_kind}': refusing rather than silently "
                "substituting contemporaneous impact estimation.",
            )
        if raw_kind == EstimandKind.DYNAMIC_IMPULSE_RESPONSE.value:
            return (
                False,
                "Underspecified estimand_kind='dynamic_impulse_response': specify an explicit "
                "horizon_impulse_response (with horizon_start==horizon_end) or cumulative_impulse_response "
                "(with horizon_start..horizon_end and aggregation='cumulative_sum'). Refusing rather than "
                "silently substituting contemporaneous impact OLS.",
            )
        if raw_kind == EstimandKind.CONTROLLED_DIRECT_EFFECT.value:
            return (
                False,
                "Estimand 'controlled_direct_effect' is not supported by static total-effect estimators "
                "(requires explicit mediator-outcome unconfoundedness and sequential g-estimation).",
            )
        if raw_kind == EstimandKind.LONG_RUN_MULTIPLIER.value:
            return (
                False,
                "Estimand 'long_run_multiplier' is not supported by static/finite-horizon estimators "
                "(requires explicit ARDL/error-correction dynamic ratio specification).",
            )

        supported = DESIGN_SUPPORTED_ESTIMAND_KINDS.get(design_regime, frozenset())
        if raw_kind not in supported:
            return (
                False,
                f"Estimand '{raw_kind}' is not supported for design_regime='{design_regime}' "
                f"(supported={sorted(supported)}). Refusing rather than silently substituting another estimand.",
            )

        spec = self.resolved_estimand_spec()
        if raw_kind == EstimandKind.CUMULATIVE_IMPULSE_RESPONSE.value:
            if not self.is_time_series:
                return (
                    False,
                    "Estimand 'cumulative_impulse_response' requires is_time_series=True with explicit dynamic horizons.",
                )
            if self.estimand_spec is None and self.horizon_end is None:
                return (
                    False,
                    "Estimand 'cumulative_impulse_response' requires an explicit horizon_end (or EstimandSpec); "
                    "refusing rather than guessing the cumulative horizon.",
                )
            if spec.horizon_end < spec.horizon_start:
                return False, f"Invalid cumulative horizon [{spec.horizon_start}, {spec.horizon_end}]."
        elif raw_kind == EstimandKind.HORIZON_IMPULSE_RESPONSE.value:
            if not self.is_time_series:
                return (
                    False,
                    "Estimand 'horizon_impulse_response' requires is_time_series=True with explicit horizon.",
                )
            if spec.horizon_start != spec.horizon_end:
                return (
                    False,
                    f"Estimand 'horizon_impulse_response' requires a single horizon (horizon_start==horizon_end), "
                    f"got [{spec.horizon_start}, {spec.horizon_end}]. Use 'cumulative_impulse_response' for ranges.",
                )
            if design_regime in ("instrumental_variable", "local_projection_external_shock") and spec.horizon_start != int(self.treatment_lag):
                return (
                    False,
                    f"IV horizon_impulse_response at h={spec.horizon_start} must match treatment_lag={self.treatment_lag} "
                    "(or set treatment_lag=h explicitly).",
                )
        return True, None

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

        # Repair C: Check estimand support BEFORE proceeding (never silently substitute impact OLS!)
        est_ok, est_reason = self.check_estimand_support(design_regime)
        if not est_ok:
            unsupported_design = True
            unsupported_reason = est_reason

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
            "horizon_start": self.horizon_start,
            "horizon_end": self.horizon_end,
            "aggregation": self.aggregation,
            "effect_type": self.effect_type,
            "estimand_spec": self.estimand_spec.to_dict() if self.estimand_spec is not None else None,
            "time_index_col": self.time_index_col,
            "sampling_frequency": self.sampling_frequency,
            "period_step": int(self.period_step),
            "strict_regular_grid": bool(self.strict_regular_grid),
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
        espec = EstimandSpec.from_dict(d.get("estimand_spec"))
        ek_str = str(d.get("estimand_kind", espec.estimand_kind.value if espec else "total_causal_effect"))
        return cls(
            treatment_lag=int(d.get("treatment_lag", 0)),
            outcome_lags=tuple(int(x) for x in d.get("outcome_lags", ())),
            treatment_lags_controls=tuple(int(x) for x in d.get("treatment_lags_controls", ())),
            variables=vars_map,
            is_time_series=bool(d.get("is_time_series", False)),
            dynamic_feedback_present=bool(d.get("dynamic_feedback_present", False)),
            estimand_kind=ek_str,
            dynamic_treatment_regime=bool(d.get("dynamic_treatment_regime", False)),
            horizon_start=int(d["horizon_start"]) if d.get("horizon_start") is not None else None,
            horizon_end=int(d["horizon_end"]) if d.get("horizon_end") is not None else None,
            aggregation=d.get("aggregation"),
            effect_type=str(d.get("effect_type", "total")),
            estimand_spec=espec,
            time_index_col=d.get("time_index_col"),
            sampling_frequency=str(d.get("sampling_frequency", "integer_step")),
            period_step=int(d.get("period_step", 1)),
            strict_regular_grid=bool(d.get("strict_regular_grid", False)),
        )


SUPPORTED_SAMPLING_FREQUENCIES = frozenset({
    "integer_step",
    "monthly",
    "quarterly",
    "annual",
    "daily",
})


def resolve_time_index(
    df: pd.DataFrame,
    timing_spec: TimingSpec,
    control_cols: Sequence[str] = (),
) -> Dict[str, Any]:
    """Validate and parse an explicit period index from `df` (Milestone 7.1 — Repair D).

    Never silently falls back to DataFrame row position `.shift(1)` when a time series or
    lag/lead operation is requested! Distinguishes:
      - observation order vs calendar/model period index
      - missing periods on a regular discrete grid (handled via exact `t - k` lookup -> NaN)
      - non-grid irregular timestamps, duplicates, or missing time_index_col (REFUSED cleanly)
    """
    needs_ti = timing_spec.requires_time_index(control_cols)
    if not needs_ti and not timing_spec.time_index_col:
        return {
            "ok": True,
            "uses_period_index": False,
            "time_index_col": None,
            "sampling_frequency": "cross_sectional_unordered",
            "is_regular_grid": None,
            "missing_periods_count": 0,
            "missing_period_fraction": 0.0,
            "n_observed_periods": int(len(df)),
            "period_keys": None,
            "sorted_df": df,
            "period_step": 1,
            "was_unsorted": False,
        }

    col = timing_spec.time_index_col
    if not col or col not in df.columns:
        return {
            "ok": False,
            "unsupported_design": True,
            "unsupported_reason": (
                f"Explicit `time_index_col` is required whenever is_time_series=True or lags/leads are used "
                f"(got time_index_col={col!r}). Refusing rather than silently shifting by raw row position (Repair D)."
            ),
            "time_index_col": col,
            "sampling_frequency": timing_spec.sampling_frequency,
        }

    freq = str(timing_spec.sampling_frequency or "integer_step").lower()
    if freq not in SUPPORTED_SAMPLING_FREQUENCIES:
        return {
            "ok": False,
            "unsupported_design": True,
            "unsupported_reason": (
                f"Unsupported sampling_frequency '{freq}' (supported: {sorted(SUPPORTED_SAMPLING_FREQUENCIES)})."
            ),
            "time_index_col": col,
            "sampling_frequency": freq,
        }

    step = int(timing_spec.period_step)
    if step <= 0:
        return {
            "ok": False,
            "unsupported_design": True,
            "unsupported_reason": f"Invalid period_step={step}: must be >= 1.",
            "time_index_col": col,
            "sampling_frequency": freq,
        }

    raw = df[col]
    if raw.isna().any():
        return {
            "ok": False,
            "unsupported_design": True,
            "unsupported_reason": f"Time index column '{col}' contains missing/NaN timestamps; refusing silent row shifting.",
            "time_index_col": col,
            "sampling_frequency": freq,
        }

    try:
        if freq == "integer_step":
            num = pd.to_numeric(raw, errors="coerce")
            if num.isna().any():
                return {
                    "ok": False,
                    "unsupported_design": True,
                    "unsupported_reason": f"Time index column '{col}' contains non-numeric values under sampling_frequency='integer_step'.",
                    "time_index_col": col,
                    "sampling_frequency": freq,
                }
            vals = num.to_numpy(dtype=float)
            rounded = np.rint(vals)
            if not np.allclose(vals, rounded, atol=1e-9, rtol=0.0):
                return {
                    "ok": False,
                    "unsupported_design": True,
                    "unsupported_reason": (
                        f"Irregular non-integer/continuous timestamps detected in '{col}' under 'integer_step'; "
                        "cannot construct discrete period lags without silent interpolation or time compression."
                    ),
                    "time_index_col": col,
                    "sampling_frequency": freq,
                }
            period_keys = rounded.astype(np.int64)
        elif freq == "annual":
            num = pd.to_numeric(raw, errors="coerce")
            if not num.isna().any() and np.allclose(num.to_numpy(dtype=float), np.rint(num.to_numpy(dtype=float)), atol=1e-9):
                period_keys = np.rint(num.to_numpy(dtype=float)).astype(np.int64)
            else:
                dt = pd.to_datetime(raw, errors="coerce")
                if dt.isna().any():
                    return {
                        "ok": False,
                        "unsupported_design": True,
                        "unsupported_reason": f"Unparseable annual dates in '{col}'.",
                        "time_index_col": col,
                        "sampling_frequency": freq,
                    }
                period_keys = dt.dt.year.to_numpy(dtype=np.int64)
        elif freq == "monthly":
            dt = pd.to_datetime(raw, errors="coerce")
            if dt.isna().any():
                return {
                    "ok": False,
                    "unsupported_design": True,
                    "unsupported_reason": f"Unparseable monthly timestamps in '{col}'.",
                    "time_index_col": col,
                    "sampling_frequency": freq,
                }
            period_keys = (dt.dt.year * 12 + (dt.dt.month - 1)).to_numpy(dtype=np.int64)
        elif freq == "quarterly":
            raw_str = raw.astype(str).str.strip()
            if raw_str.str.match(r"^\d{4}[- ]?[Qq][1-4]$").all():
                years = raw_str.str.slice(0, 4).astype(int).to_numpy(dtype=np.int64)
                qs = raw_str.str.slice(-1).astype(int).to_numpy(dtype=np.int64)
                period_keys = years * 4 + (qs - 1)
            else:
                dt = pd.to_datetime(raw, errors="coerce")
                if dt.isna().any():
                    return {
                        "ok": False,
                        "unsupported_design": True,
                        "unsupported_reason": f"Unparseable quarterly timestamps in '{col}'.",
                        "time_index_col": col,
                        "sampling_frequency": freq,
                    }
                period_keys = (dt.dt.year * 4 + (dt.dt.quarter - 1)).to_numpy(dtype=np.int64)
        elif freq == "daily":
            dt = pd.to_datetime(raw, errors="coerce")
            if dt.isna().any():
                return {
                    "ok": False,
                    "unsupported_design": True,
                    "unsupported_reason": f"Unparseable daily timestamps in '{col}'.",
                    "time_index_col": col,
                    "sampling_frequency": freq,
                }
            period_keys = (dt.astype("int64") // (86400 * 10**9)).to_numpy(dtype=np.int64)
        else:
            raise ValueError(f"Unsupported frequency {freq}")
    except Exception as exc:
        return {
            "ok": False,
            "unsupported_design": True,
            "unsupported_reason": f"Failed parsing time index '{col}' ({freq}): {exc}",
            "time_index_col": col,
            "sampling_frequency": freq,
        }

    if len(np.unique(period_keys)) != len(period_keys):
        return {
            "ok": False,
            "unsupported_design": True,
            "unsupported_reason": (
                f"Duplicate time periods detected in '{col}' under frequency='{freq}'; "
                "refusing ambiguous period-level lag construction."
            ),
            "time_index_col": col,
            "sampling_frequency": freq,
        }

    # Sort chronologically by period key
    was_unsorted = bool(np.any(np.diff(period_keys) < 0))
    order = np.argsort(period_keys, kind="mergesort")
    sorted_keys = period_keys[order]
    sorted_df = df.iloc[order].copy()

    # Check discrete grid alignment against period_step
    min_p = int(sorted_keys[0])
    max_p = int(sorted_keys[-1])
    offsets = sorted_keys - min_p
    if step > 1 and np.any((offsets % step) != 0):
        return {
            "ok": False,
            "unsupported_design": True,
            "unsupported_reason": (
                f"Off-grid irregular spacing in '{col}' relative to period_step={step}; "
                "cannot construct discrete period lags without silent interpolation."
            ),
            "time_index_col": col,
            "sampling_frequency": freq,
        }

    # For daily/date timestamps with irregular non-uniform fractional spacing check:
    expected_total = int((max_p - min_p) // step + 1)
    n_obs = int(len(sorted_keys))
    missing_count = int(max(0, expected_total - n_obs))
    missing_frac = float(missing_count / max(1, expected_total))
    is_regular = bool(missing_count == 0)

    if timing_spec.strict_regular_grid and not is_regular:
        return {
            "ok": False,
            "unsupported_design": True,
            "unsupported_reason": (
                f"Missing periods detected ({missing_count}/{expected_total}, {missing_frac:.1%}) "
                f"in '{col}' while strict_regular_grid=True."
            ),
            "time_index_col": col,
            "sampling_frequency": freq,
            "missing_periods_count": missing_count,
            "is_regular_grid": False,
        }

    return {
        "ok": True,
        "uses_period_index": True,
        "time_index_col": col,
        "sampling_frequency": freq,
        "period_step": step,
        "is_regular_grid": is_regular,
        "n_observed_periods": n_obs,
        "expected_total_periods": expected_total,
        "missing_periods_count": missing_count,
        "missing_period_fraction": round(missing_frac, 4),
        "was_unsorted": was_unsorted,
        "period_keys": sorted_keys,
        "sorted_df": sorted_df,
    }


def period_shift_series(
    values: pd.Series,
    lag_periods: int,
    time_info: Dict[str, Any],
) -> pd.Series:
    """Exact period-aware lag/lead lookup (lag_periods > 0 = past t - k; < 0 = lead t + |k|).

    When `time_info['uses_period_index']` is True, looks up the exact value at period
    `t - lag_periods * step`, returning NaN whenever that exact period is missing
    (NEVER compressing across missing rows and NEVER interpolating!).
    """
    num = pd.to_numeric(values, errors="coerce")
    k = int(lag_periods)
    if k == 0:
        return num
    if not time_info.get("uses_period_index"):
        raise ValueError(
            "Attempted non-zero lag/lead shift without a verified period index (Repair D invariant)."
        )
    keys = np.asarray(time_info["period_keys"], dtype=np.int64)
    step = int(time_info.get("period_step", 1))
    indexed = pd.Series(num.to_numpy(dtype=float), index=keys)
    shifted_vals = indexed.reindex(keys - k * step).to_numpy(dtype=float)
    return pd.Series(shifted_vals, index=num.index)
