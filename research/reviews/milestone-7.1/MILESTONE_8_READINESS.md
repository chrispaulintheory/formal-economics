# Milestone 8 Readiness: Känzig OPEC Surprise Discrimination

**Question:** Does the Känzig OPEC oil-price surprise mainly reflect (a) an external oil-supply disturbance, (b) anticipation of future demand, or (c) a mixture that the available evidence cannot distinguish?

**Assessment:** **The study can proceed in a restricted, explicitly documented mode.** The M7.1 engine as a whole is not accepted (verdict REVISE). The study must not route its headline inference through the defective components, and its conclusion must not be presented as an engine-certified verdict until the Repair A–C corrections are made.

## 1. Capabilities the experiment actually needs

| # | Capability | Status in M7.1 | Classification |
|---|---|---|---|
| 1 | Align the monthly surprise series with oil price, production, inventories, world and US IP and CPI, using exact period lags and explicit handling of gaps | **Validated** (Repair D: exact on monthly, YYYY-MM, gaps and shuffled rows; correct refusals) | usable |
| 2 | Dynamic causal effects h = 0…24 to an external instrument (proxy-SVAR and/or LP-IV) | `oil_dynamic._estimate_proxy_svar_spec` (6-variable VAR(12), external instrument, impact normalisation) is **byte-identical to M7**, whose Känzig approximate replication was independently confirmed | usable |
| 2′ | The engine's own `horizon_impulse_response` / `cumulative_impulse_response` | **Wrong when `outcome_lags` or feedback are declared** (direct-lag coefficients labelled as IRFs: C02 and C07 with y-lags, coverage 0–48%), and when X is persistent without lag controls. Correct for an approximately i.i.d. shock with no outcome lags (C01, C02 without y-lags). | **exclude** outcome-lag, feedback, `effect_type` and `aggregation` options; a foundational defect if used |
| 3 | IRF uncertainty bands | The proxy-SVAR moving-block bootstrap resamples (u, z) blocks but **keeps the VAR coefficients fixed** (`fit.ma_rep` is computed once), so it omits lag-coefficient uncertainty | limitation; fix with an established method (re-estimating MBB, Jentsch & Lunsford 2019; or LP-IV with HAC) |
| 4 | Robustness to weak instruments for the proxy | HC1 first-stage F is reported. The engine's k_Z = 1 Anderson–Rubin set is exact and validated (B02: 40/40 agreement). | addressable: report AR / Montiel Olea–Stock–Watson-type intervals per horizon |
| 5 | Preregistered discrimination of the (a)/(b)/(c) sign-and-shape patterns across five or more outcomes and multiple horizons, with joint (sup-t) bands and a valid "indistinguishable" outcome | Not an engine capability. It must be written as a frozen M8 protocol. | required protocol work, outside the engine |
| 6 | Evidence bookkeeping and claim integrity | Content integrity holds **only with an external key**. Caller-asserted scope, claim text, proofs and institutional records can be authenticated (AA01, AA04–AA09). | restrict: set `M7_ATTESTATION_KEY_FILE`; treat attestations as tamper-evidence only; human review of the claim text |
| 7 | Graph-CI "non-load-bearing" certification | Unsound (B11, mediator mislabel) | **exclude**: treat any `GRAPH_MISSPECIFIED_NON_LOAD_BEARING` as unresolved |
| 8 | Inadequacy cause attribution, sequential deduplication, tempered posteriors | Heuristic, or wrong on known classes (E06, E13, F18, CAL underconfidence) | not needed; defer. If the oil hypothesis-library update is reported, label it auxiliary and heuristic. |

## 2. Classification

- **Foundational defects that would invalidate the experiment if used:**
  - the engine's dynamic estimand under outcome lags or feedback (C)
  - non-load-bearing certification (B)
  - default-key attestation presented as authentication (A)

  All three can be excluded without loss, because the study does not need them.
- **Limitations addressable with established external methods:**
  - a bootstrap that re-estimates the VAR
  - weak-proxy-robust intervals
  - LP-IV cross-checks with pre-shock controls
  - sup-t joint bands
- **Unsupported functionality to exclude explicitly:**
  - `outcome_lags` with horizon > 0
  - feedback-pair dynamic estimands
  - `effect_type="direct"`
  - `aggregation ∉ {point_h, cumulative_sum}`
  - daily frequency
  - T1/T3 verdict paths
  - INDEPENDENT_BLIND_VALIDATION scope
- **Broader capabilities that can stay deferred:**
  - nonparametric or nonlinear identification
  - inadequacy cause resolution
  - transformed-duplicate detection
  - calibrated dependence models
  - FormalGen/M9 composition

## 3. Conditions for proceeding (restricted mode)

1. **Freeze an M8 protocol before looking at results.** It must fix:
   - samples
   - lag length
   - the proxy
   - normalisation
   - outcomes
   - horizons
   - candidate sign and shape implications for (a) and (b), stated as *hypotheses to be tested*
   - the decision rule, including when to declare (c) "cannot distinguish"
   - multiplicity control
2. **Estimate the IRFs** with the preserved proxy-SVAR, plus an LP-IV cross-check with pre-shock controls computed by standard libraries. Do not use the engine's dynamic estimand with outcome lags.
3. **Inference:** a re-estimating block bootstrap or HAC LP-IV, AR-type weak-proxy-robust intervals, and joint bands across horizons.
4. **Time handling:** explicit monthly `time_index_col` and frequency; report missing periods.
5. **Warrants:** an external attestation key. Report the conclusion at most as a conditional empirical finding (T5/T6), and do not issue an engine-certified SUPPORT verdict.
6. **Recommended in parallel** (small M7.2 patch, no new capability needed):
   - refuse the C options listed above
   - disable the non-load-bearing positive mapping
   - fail closed without an external key

   This prevents accidental misuse of the restricted features.

## 4. Recommendation

**Proceed with the bounded Milestone 8 investigation in restricted mode under conditions 1–5.**
- The capabilities the question needs are either validated (time indexing, AR sets, the preserved proxy-SVAR and replication), or available through established external methods (re-estimating bootstrap, LP-IV, sup-t bands).
- None of the M7.1 defects lies on that path, provided the exclusions are enforced.
- "Cannot distinguish" must be kept as an acceptable, publishable outcome.
