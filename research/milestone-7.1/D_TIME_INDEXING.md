# Repair D — Explicit Time Indexing & Missing Observations

**Status:** Developer-tested (pending independent sealed validation by Claude).  
**Addresses:** Claude Milestone 7 Review Failure **F4** (`TS_IRREGULAR_MISSING_ROWS_LAGGED`, CW = 95% from `.shift(1)` taking the previous observed row instead of the previous economic period).  
**Pre-Registered Criteria:** [REPAIR_ACCEPTANCE_CRITERIA.md](file:///Volumes/projects/formal_economics/research/milestone-7.1/REPAIR_ACCEPTANCE_CRITERIA.md)

---

## 1. What Was Wrong & Why It Happened

In frozen Milestone 7 (`56ef107`), `estimators.py` and `auditor.py` constructed every lag and lead via pandas `.shift(k)` on raw DataFrame row positions without any `time_index_col` or `sampling_frequency` parameter. When 30% of time periods were missing, `w.shift(1)` silently matched observation $t$ against $w_{t-2}$ or $w_{t-3}$, failing to control for the true lagged confounder $w_{t-1}$ and producing a 95% confident-wrong rate.

---

## 2. What Changed

1. **Explicit Time-Index Contract & Exact Period Lookup — [timing.py](file:///Volumes/projects/formal_economics/research/milestone-7.1/src/m7/identification/timing.py):**
   - Added `time_index_col`, `sampling_frequency` (`integer_step`, `monthly`, `quarterly`, `annual`, `daily`), `period_step`, and `strict_regular_grid` to `TimingSpec`.
   - Added `TimingSpec.requires_time_index()`, `resolve_time_index()`, and `period_shift_series()`.
   - Whenever `is_time_series=True` or any non-zero lag/lead/dynamic estimand is requested, an explicit `time_index_col` is **mandatory**. Missing `time_index_col`, unparseable/NaN timestamps, duplicate periods, off-grid/continuous irregular timestamps, or missing periods under `strict_regular_grid=True` all return `VerdictStatus.UNSUPPORTED_DESIGN_OR_ESTIMAND` rather than silently shifting by row order.
   - `period_shift_series()` maps each observation's period key $t$ to the exact period $t - k \cdot \text{step}$ via `Series.reindex(keys - k * step)`, yielding `NaN` across any missing period (zero row compression, zero silent interpolation, invariant to row shuffling).
2. **Estimator, Diagnostic & Warrant Integration — [estimators.py](file:///Volumes/projects/formal_economics/research/milestone-7.1/src/m7/estimation/estimators.py), [auditor.py](file:///Volumes/projects/formal_economics/research/milestone-7.1/src/m7/audit/auditor.py), [run_m7_blind_interface.py](file:///Volumes/projects/formal_economics/research/milestone-7.1/scripts/run_m7_blind_interface.py):**
   - Replaced all `.shift(...)` calls in `_build_aligned_frame()`, `_estimate_distributed_lag_backdoor_ols()`, `_lead_placebo_test()`, and `_negative_control_test()` with `period_shift_series()`.
   - Recorded `temporal_metadata` (`time_index_col`, `sampling_frequency`, `period_step`, `is_regular_grid`, `missing_periods_count`, `missing_period_fraction`, `n_complete_period_transitions`, `was_unsorted`) directly in `EstimationResult.temporal_metadata`.
   - Automatically exposes `A_TIME_INDEX_REGULARITY` and (whenever gaps exist) `A_MISSING_PERIOD_HANDLING` in the warrant.

---

## 3. Developer Verification Results ([test_repair_d_time_indexing.py](file:///Volumes/projects/formal_economics/research/milestone-7.1/tests/test_repair_d_time_indexing.py))

- **30%-missing-period lagged confounder (40 reps, reproducing F4):** Exact period lookup recovers true $\beta = 0.30$ with bias $< 0.03$, coverage $\ge 88\%$, and exposes `missing_periods_count`, `is_regular_grid=False`, and `A_MISSING_PERIOD_HANDLING` in the warrant.
- **Refusal checks:** Missing `time_index_col` (with `is_time_series=True` or `lag > 0`), continuous irregular timestamps, duplicate periods, and missing periods under `strict_regular_grid=True` all return `UNSUPPORTED_DESIGN_OR_ESTIMAND` **100%** of the time.
- **Multi-frequency & row-shuffle invariance:** Monthly (`YYYY-MM-DD`), quarterly (`YYYY-Q#`), and annual (`YYYY`) series with 20% missing periods AND shuffled rows all recover exact period lags cleanly.

---

## 4. Guarantees & Remaining Limitations

- **Enforceable Guarantees:** No lag or lead operation can silently compress missing periods across row positions or interpolate unobserved periods; missing-period handling is strictly exact-period drop-incomplete-transitions with explicit warrant disclosure.
- **Remaining Limitations:** Dropping incomplete transitions assumes missingness is ignorable conditional on observed controls (MNAR missingness is not modeled; exposed via `A_MISSING_PERIOD_HANDLING`). Continuous-time irregular SDEs or mixed-frequency MIDAS regressions are refused rather than approximated. Independent sealed validation by Claude is pending.
