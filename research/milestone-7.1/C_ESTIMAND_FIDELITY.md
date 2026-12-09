# Repair C — Estimand Fidelity & Estimator Capability Enforcement

**Status:** Developer-tested (pending independent sealed validation by Claude).  
**Addresses:** Claude Milestone 7 Review Failure **F3** (`BD_DISTRIBUTED_CUMULATIVE_ESTIMAND`, CW = 83% from silently estimating contemporaneous impact OLS when `estimand_kind="dynamic_impulse_response"` was requested).  
**Pre-Registered Criteria:** [REPAIR_ACCEPTANCE_CRITERIA.md](file:///Volumes/projects/formal_economics/research/milestone-7.1/REPAIR_ACCEPTANCE_CRITERIA.md)

---

## 1. What Was Wrong & Why It Happened

In frozen Milestone 7 (`56ef107`), `TimingSpec.estimand_kind` accepted strings such as `"dynamic_impulse_response"` or `"controlled_direct_effect"`, yet neither `build_graph_dependent_certificate()` nor `estimate_backdoor_ols()` / `estimate_iv_2sls_and_ar()` checked whether the estimator actually implemented the requested estimand. Consequently, declaring a cumulative dynamic impulse-response estimand silently returned the contemporaneous impact slope $\hat{\beta}_0$, causing an 83% confident-wrong rate when the impact effect differed from the cumulative effect.

---

## 2. What Changed

1. **Structured Estimand Contract & Capability Registry — [timing.py](file:///Volumes/projects/formal_economics/research/milestone-7.1/src/m7/identification/timing.py):**
   - Added `EstimandKind` (`TOTAL_CAUSAL_EFFECT`, `CONTEMPORANEOUS_IMPACT`, `HORIZON_IMPULSE_RESPONSE`, `CUMULATIVE_IMPULSE_RESPONSE`, `LONG_RUN_MULTIPLIER`, `CONTROLLED_DIRECT_EFFECT`, `DYNAMIC_IMPULSE_RESPONSE`) and frozen `EstimandSpec` (`estimand_kind`, `treatment`, `outcome`, `horizon_start`, `horizon_end`, `aggregation`, `effect_type`).
   - Added `DESIGN_SUPPORTED_ESTIMAND_KINDS` and `TimingSpec.check_estimand_support(design_regime)` wired directly into `TimingSpec.validate_adjustment_set()`.
   - Any unsupported, unrecognized, or underspecified estimand (including bare `"dynamic_impulse_response"` without explicit horizon & aggregation, `"controlled_direct_effect"`, `"long_run_multiplier"`, or cumulative IV) is **refused immediately** with `VerdictStatus.UNSUPPORTED_DESIGN_OR_ESTIMAND`.
2. **Honored Distributed-Lag Backdoor Estimands — [estimators.py](file:///Volumes/projects/formal_economics/research/milestone-7.1/src/m7/estimation/estimators.py):**
   - Added `_estimate_distributed_lag_backdoor_ols()` inside `estimate_backdoor_ols()` to genuinely compute:
     - `HORIZON_IMPULSE_RESPONSE` at horizon $h$: $\hat{\beta}_h$ on $X_{t-h}$ controlling for $X_t, \dots, X_{t-M}$ and declared controls with Bartlett HAC Student-$t$ SEs.
     - `CUMULATIVE_IMPULSE_RESPONSE` over $[h_0, h_1]$: exact linear combination $\hat{\theta}_{\text{cum}} = \sum_{k=h_0}^{h_1} \hat{\beta}_k$ with exact HAC covariance SE $\sqrt{\mathbf{c}^\top \hat{\mathbf{V}}_{\text{HAC}} \mathbf{c}}$, plus `per_horizon_effects`.
3. **Verbatim Estimand Recording in Certificates & Warrants — [certificates.py](file:///Volumes/projects/formal_economics/research/milestone-7.1/src/m7/identification/certificates.py), [auditor.py](file:///Volumes/projects/formal_economics/research/milestone-7.1/src/m7/audit/auditor.py):**
   - `cert.causal_estimand`, `EstimationResult.estimand`, `ScientificClaim.estimand_summary`, and `verdict.explanation` all embed the exact `EstimandSpec.describe()` string (kind, horizon range, aggregation, effect type).
   - Updated `_lead_placebo_test()` to condition on all declared treatment lags (`treatment_lags_controls` and distributed lags $1 \dots h_1$) so distributed-lag treatments do not leak into the lead placebo.

---

## 3. Developer Verification Results ([test_repair_c_estimand_fidelity.py](file:///Volumes/projects/formal_economics/research/milestone-7.1/tests/test_repair_c_estimand_fidelity.py))

- On 40 Monte Carlo replications of an analytically solvable distributed-lag model ($Y_t = 0.20 X_t + 0.30 X_{t-1} + 0.7 W_t + \varepsilon_t$ with persistent $W_t$ and $X_t$):
  - `contemporaneous_impact` recovers $0.20$ (bias $< 0.03$, coverage $\ge 88\%$).
  - `horizon_impulse_response[h=1]` recovers $0.30$ (bias $< 0.03$, coverage $\ge 88\%$).
  - `cumulative_impulse_response[h=0..1, agg=cumulative_sum]` recovers $0.50$ (bias $< 0.03$, coverage $\ge 88\%$).
- All 7 unsupported/underspecified estimand cases (bare `dynamic_impulse_response`, `controlled_direct_effect`, `long_run_multiplier`, cumulative without `horizon_end`, cumulative on cross-section, unknown string, and cumulative IV) returned `UNSUPPORTED_DESIGN_OR_ESTIMAND` **100%** of the time.

---

## 4. Guarantees & Remaining Limitations

- **Enforceable Guarantees:** The declared estimand now strictly governs what is computed, is verified against the estimator's capability registry, is echoed verbatim in the warrant, and can no longer silently fall back to contemporaneous impact OLS.
- **Remaining Limitations:** Dynamic distributed-lag cumulative estimation is currently implemented for backdoor OLS only (not for 2SLS cumulative LP-IV, ARDL long-run ratios, or sequential g-estimation controlled direct effects, all of which are explicitly refused as `UNSUPPORTED_DESIGN_OR_ESTIMAND`). Distributed-lag partial slopes $\beta_k$ hold other treatment lags fixed; total reduced-form LP multipliers under persistent treatment feedback require a separate specification. Independent sealed validation by Claude is pending.
