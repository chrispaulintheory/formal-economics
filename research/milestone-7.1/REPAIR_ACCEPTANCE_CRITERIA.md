# Milestone 7.1 — Pre-Registered Repair Acceptance Criteria

**Status:** Frozen prior to implementing Repairs A–F in `research/milestone-7.1/`.  
**Baseline:** Exact unmodified copy of frozen Milestone 7 (`56ef107`, `research/milestone-7/src/m7`), which received verdict **REVISE** from Claude's independent review (`713ec72`).  
**Frozen-History Guarantee:** `research/milestone-7/`, `research/reviews/`, and the prospective forecast register (`0210958`) remain completely unmodified.  
**Validation Boundary:** Developer tests below verify targeted fixes against disclosed counterexamples and newly constructed adversarial cases; they do **NOT** constitute independent validation. Milestone 7.1 passes only after Claude executes fresh sealed tests never seen by the developer.

---

## Repair A — Evidence Provenance & Scientific Warrants

**Root failures addressed:** Claude F1 (22/22 warrant attacks `W01–W22`), dependency-graph probes `P3, P4, P5, P7, P8`, and provenance default bug `W14`.

### Pre-Registered Acceptance Criteria (Must All Pass)
1. **Explicit Trust Boundary & Provenance Attestation:**
   - Every computational evidence/result object (`IdentificationResult`, `EstimationResult`, `DiscriminationResult`, `Derivation`, `Evidence`) carries a structured `ProvenanceRecord` (`origin`: `ENGINE_COMPUTED` | `EXTERNALLY_IMPORTED_UNVERIFIED` | `CALLER_ASSERTED`, `dataset_fingerprint`, `model_or_graph_hash`, `estimand_id`, `procedure_name`, `code_version_digest`, `config_digest`, `issued_at_utc`, plus an engine-bound `execution_token_hmac` or in-process attestation flag).
   - `issue_scientific_verdict()` **rejects** any positive/authoritative empirical or causal verdict (`CAUSAL_EFFECT_*`, `PREDICTIVE_ASSOCIATION_SUPPORTED`, `MODEL_COMPARISON_CONDITIONAL_ON_LIBRARY`, `MODEL_INADEQUACY_CAUSE_RESOLVED`, `ESTABLISHED_BY_DEFINITION_OR_IDENTITY`, `INSTITUTIONAL_RULE_RECORDED`) built from caller-asserted / unverified objects (`W01, W04, W18, W19, W21`).
   - Externally supplied evidence without engine execution provenance remains explicitly marked `EXTERNALLY_IMPORTED_UNVERIFIED` and cannot license authoritative scientific verdicts.
2. **Closed Re-Computation & Cross-Checks:**
   - Recomputes `statistically_significant` from `ci95` (and AR set for IV), `weak_identification` from `first_stage_f_robust` / `ar_ci95`, `tost_passed` from `ci90` and `sesoi_raw`, and assumption statuses from `evidence_history` on **both** issuance and deserialization (`W08, W09, W11, W16, W17`).
   - Enforces Charter tier caps by `ClaimType` (`CAUSAL_EFFECT` capped at `T4` or weaker; `W03`).
   - Cross-checks `claim` treatment/outcome/estimand against `identification` and `estimation` (`W15`).
   - Requires `premise_institution_match_verified=True` whenever a `DEFINITION_OR_MATH_THEOREM` names a real-world economy/institution regardless of `data_provenance` (`W05`), and defaults unspecified CLI/update provenance to `"unspecified"` (never `"empirical_observed"`, `W14`).
   - Uses a typed `AssumptionRole.GRAPH_REALITY` field (not substring matching on `graph_matches_reality`; `W12`), blocks self-declared `INDEPENDENT_BLIND_VALIDATION` without external reviewer attestation (`W13`), enforces Z3/pairwise institutional incompatibility checks on `T3` institutional assumptions (`W21`), and requires non-null engine-computed `dependency_audit` on causal claims (`W22`).
3. **Full Verdict Digest, Mandatory CLI Digest & Revocable Verdict Register:**
   - Computes `verdict_digest` over the **entire** verdict including `verdict_status`, `effective_tier`, `explanation`, `warrant`, and provenance metadata (`W06, W07`).
   - CLI `warrant-check` rejects missing digests (`W02`), modified explanations/statuses (`W06, W07`), and unverified/unregistered tampered warrants (`W10`).
   - Provides a persistent `VerdictRegister` supporting non-destructive **revocation/supersession** when new contradicting evidence arrives (`W20`), so stale revoked verdicts fail re-validation.
4. **Dependency-Graph Repairs (`P3–P8`):**
   - Orphan conclusions (no derivation rule) are **not** established (`P3`).
   - Derived assumptions default to `can_be_directly_assumed=False` (`P4`).
   - `weakest_assumption_tier` reflects the **strongest intact path**, not unused contradicted branches (`P5`).
   - Non-assumption nodes carry explicit `retracted` status propagating retraction (`P7`).
   - Expose `derive_conclusion_support_status()` and integrate `AssumptionDependencyGraph` directly into `issue_scientific_verdict()` (`P8`).
5. **Test Bar:** All **22/22** Claude attacks (`review_code/warrant_attacks.py`) **blocked** (`0/22` succeed), all **8/8** `dependency_graph_audit.py` probes pass, plus **≥ 6 new developer adversarial tests** (internally consistent fabricated payloads, swapped datasets, stale revoked verdicts).

---

## Repair B — False Contradictions & Relevance-Aware Attribution (+ AR Verdict Interval)

**Root failures addressed:** Claude F2 (six sealed valid-design families falsely declared `IDENTIFICATION_ASSUMPTION_CONTRADICTED` at 98.7–100%) and Carry-Forward A6 (Wald post-selection under-coverage under weak/moderate IV).

### Pre-Registered Acceptance Criteria
1. **New Qualified Verdict Vocabulary:** Add `OBSERVABLE_IMPLICATION_REJECTED_CAUSE_UNRESOLVED` (for tests that detect a statistical discrepancy whose attribution to identification vs. heterogeneity / auxiliary-control failure / non-load-bearing graph error is ambiguous) and `GRAPH_MISSPECIFIED_NON_LOAD_BEARING` (for d-separation failures strictly among controls that do not open a biasing path between $X$ and $Y$ given $W$).
2. **Relevance-Aware Contradiction Mapping:**
   - **Lead placebo** runs **only** when a valid, verified time index is declared (never on sorted cross-sections!) AND conditions on declared lagged outcomes / policy feedback (`IV_XSEC_SORTED_BY_TREATMENT`, `POLICY_FEEDBACK_OUTCOME_LAG`).
   - **Overidentification & regime-stability tests:** Because Sargan/Hansen $J$ and regime-split tests reject under *either* exclusion violation *or* effect heterogeneity (heterogeneous LATE / regime-specific $\beta$), expose `A_EFFECT_HOMOGENEITY` as a named assumption and map rejection to `OBSERVABLE_IMPLICATION_REJECTED_CAUSE_UNRESOLVED` (naming *exclusion OR effect heterogeneity*) unless direct exclusion falsification isolates exclusion!
   - **Negative control tests:** Expose `A_NEGATIVE_CONTROL_VALIDITY` as a named assumption; map NC failure to `OBSERVABLE_IMPLICATION_REJECTED_CAUSE_UNRESOLVED` (naming *unconfoundedness OR negative-control validity*) rather than falsely blaming backdoor unconfoundedness alone (`BD_INVALID_NEGATIVE_CONTROL`).
   - **Graph d-separation tests among controls:** Check graph relevance before escalating to `IDENTIFICATION_ASSUMPTION_CONTRADICTED`—if adding the rejected edge among controls leaves the backdoor/IV identification certificate valid for $(X, Y \mid W)$, classify it as non-load-bearing rather than contradicting identification (`BD_IRRELEVANT_OMITTED_EDGE_AMONG_CONTROLS`).
3. **Named Assumptions & AR Set IV Verdict Interval (Repair A6):**
   - Explicitly record `A_LINEARITY`, `A_EFFECT_HOMOGENEITY`, `A_NEGATIVE_CONTROL_VALIDITY` (when NC used), and `A_TIME_INDEX_REGULARITY` (when time series) in the warrant.
   - For IV designs, report the **Anderson–Rubin (AR) 95% confidence set** as the primary verdict interval (`verdict_ci95_source = "anderson_rubin_95"`), and require `ar_ci95_excludes_zero=True` (and bounded AR set) for `CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY`.
4. **Test Bar:** On developer replications of all 6 disclosed valid-design counterexamples, `IDENTIFICATION_ASSUMPTION_CONTRADICTED ≤ 5%`; on genuinely detectable violations (invalid IV with homogeneous effect / undeclared simultaneous feedback), detection rate **≥ 90%**; conditional coverage given `SUPPORT` at $F \approx 4$ and $F \approx 12$ **≥ 90%**.

---

## Repair C — Estimand Fidelity

**Root failures addressed:** Claude F3 (`BD_DISTRIBUTED_CUMULATIVE_ESTIMAND`, CW = 83% from silent substitution of impact effect for declared `dynamic_impulse_response`).

### Pre-Registered Acceptance Criteria
1. **Explicit Structured Estimand Contract:** `EstimandSpec` explicitly specifies `estimand_kind` (`CONTEMPORANEOUS_IMPACT`, `HORIZON_IMPULSE_RESPONSE`, `CUMULATIVE_IMPULSE_RESPONSE`, `LONG_RUN_MULTIPLIER`, `CONTROLLED_DIRECT_EFFECT`, `TOTAL_EFFECT`), `treatment`, `outcome`, `horizon_start`, `horizon_end`, `aggregation` (`point_h` | `cumulative_sum` | `long_run_ratio`), and `effect_type` (`total` | `direct`).
2. **Estimator Capability Registry & Hard Refusal:** Every estimator declares its supported `estimand_kind` set. If a requested estimand (e.g., `CONTROLLED_DIRECT_EFFECT`, `LONG_RUN_MULTIPLIER` without dynamic ARDL spec, or unsupported dynamic IV horizon) is not implemented by the selected estimator, return `UNSUPPORTED_DESIGN_OR_ESTIMAND` immediately — **never** silently substitute impact OLS/2SLS.
3. **Honored Dynamic Estimands for Distributed-Lag Backdoor Designs:** Implement period-aware Local Projection / distributed-lag OLS estimation for `HORIZON_IMPULSE_RESPONSE` ($h \ge 0$) and `CUMULATIVE_IMPULSE_RESPONSE` ($\sum_{k=0}^H \beta_k$, with HAC/delta-method SE over the exact linear combination of lag coefficients) when `is_time_series=True` and a valid time index is present; refuse `dynamic_impulse_response` cleanly (`UNSUPPORTED_DESIGN_OR_ESTIMAND`) when `horizon` or time index is absent/unsupported.
4. **Warrant Recording:** The exact `estimand_kind`, horizon, and aggregation rule appear verbatim in `EstimationResult.estimand`, `ScientificClaim.estimand_summary`, and `verdict.explanation`.
5. **Test Bar:** On analytically solvable distributed-lag dynamic models where impact ($\beta_0 = 0.20$), $h=1$ ($\beta_1 = 0.30$), and cumulative ($\beta_0 + \beta_1 = 0.50$) differ substantially, the engine recovers each requested estimand accurately (bias $< 0.03$, coverage $\ge 90\%$) and refuses unsupported estimands 100% of the time.

---

## Repair D — Time Indexing & Missing Observations

**Root failures addressed:** Claude F4 (`TS_IRREGULAR_MISSING_ROWS_LAGGED`, CW = 95% from `.shift(1)` taking previous row instead of previous period).

### Pre-Registered Acceptance Criteria
1. **Explicit Time-Index Contract:** Whenever `is_time_series=True` and any lag/lead/dynamic operation is requested, `TimingSpec` requires an explicit `time_index_col` (integer period index or parseable calendar date) and `expected_frequency` (`integer_step=1`, `monthly`, `quarterly`, `annual`).
   - If `is_time_series=True` with lags/leads and **no `time_index_col`** is supplied (or if duplicate/non-monotonic/unparseable timestamps exist), return `UNSUPPORTED_DESIGN_OR_ESTIMAND` (with explicit temporal limitation) rather than silently calling `.shift(1)` on raw row order!
2. **Period-Aware Lag Construction:** Build lagged columns by exact period lookup (`t - k` matched against the time index, yielding `NaN` whenever period `t - k` is missing — **never** compressing time across missing periods or interpolating!).
   - When missing periods exceed a configurable tolerance (or leave insufficient complete lagged pairs), either drop only the affected incomplete transitions with explicit disclosure in the warrant (`n_missing_periods_detected`, `A_MISSING_PERIOD_HANDLING`) or refuse irregular-grid designs cleanly when `strict_regular_grid=True` or fractional/non-grid irregular spacing is detected.
3. **Warrant Exposure:** Record `time_index_col`, `sampling_frequency`, `missing_periods_count`, `is_regular_grid`, and temporal assumptions inside the warrant.
4. **Test Bar:** On regular series, 30%-missing-period series (reproducing Claude's `TS_IRREGULAR_MISSING_ROWS_LAGGED`), irregular timestamps, and mixed frequencies: zero silent row-order compression, exact recovery of true lagged effect on complete period pairs (coverage $\ge 90\%$), and 100% refusal on missing-time-index or non-grid irregular series.

---

## Repair E — Model Inadequacy & Diagnostic Attribution

**Root failures addressed:** Claude F5 (`cause_resolved=True` wrong in 52.8% of misspecified worlds; serial dependence masking omitted path 50/50; out-of-library truth labelled "incorrect parameter values" 37/40).

### Pre-Registered Acceptance Criteria
1. **Separate 5 Distinct Diagnostic Claims:** Explicitly emit booleans/fields for (i) `inadequate_fit`, (ii) `nuisance_flags` (multi-label list permitting simultaneous causes!), (iii) `structural_omission_flag`, (iv) `discriminating_nested_test_passed`, and (v) `cause_resolved`.
2. **Eliminate Stage Short-Circuiting:** Never stop after flagging `SERIAL_DEPENDENCE_DETECTED`, `HEAVY_TAILS`, or `VARIANCE_BREAK`. Always evaluate the structural correlation / DAG adequacy check *after* applying the nuisance correction ($N_{\text{eff}}$ tempering, Student-$t$ / robust rank or trimmed correlation, split-sample check) so `serial + omitted_path` is no longer masked 50/50!
3. **Nested Structural-vs-Nuisance Gate for `cause_resolved`:**
   - A free-DAG parameter refit (`fit_free_dag_correlation`) passing goodness-of-fit demonstrates only *equivalence within the DAG family*, NOT that incorrect parameters are the true cause (an omitted latent factor or out-of-library structure can often be absorbed by shifted edge weights).
   - Therefore, set `cause_resolved=True` **only** when a nested structural-vs-nuisance likelihood-ratio comparison explicitly discriminates the diagnosed nuisance from structural alternatives (e.g., pure noise-scale mismatch where exact model correlation $R_k$ already fits with $p > 0.10$ while only diagonal scales differ, AND residual partial correlations show no omitted edges).
   - Whenever free parameter refitting is required to rescue fit (or multiple explanations remain compatible), return `MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED` (`cause_resolved=False`) and list the competing candidate explanations (`["incorrect_parameter_values", "omitted_causal_path_or_latent_factor", ...]`)!
4. **Test Bar:** On developer suites covering pure noise-scale, Student-$t$, AR(0.85), wrong parameters, omitted path, **serial + omitted path**, and out-of-library truth: wrong `cause_resolved=True` rate **≤ 10%**, `serial + omitted_path` structural detection **≥ 70%** (no longer 0% masked), and pure-nuisance false structural flags remain **≤ 10%**.

---

## Repair F — Evidence Dependence, Duplication & Sequential Integrity

**Root failures addressed:** Claude F6 (permuted, relabelled, and jittered duplicates accepted 30/30 each; doubled rows unflagged; out-of-library CW 22.5%; invalid intervention CW 30%; regime switch confident & unflagged 30%).

### Pre-Registered Acceptance Criteria
1. **Multi-Layer Content-Level Deduplication & Dependence Tracking:**
   - Replace row-order-dependent `(exp_id, cols, values)` hashing with a 3-layer `EvidenceLineageRegistry`:
     - **Layer 1 (Exact & Permuted Content):** Order-invariant canonical row-multiset SHA-256 hash (sorting rows lexicographically, independent of `experiment_id` and column order!) → catches **exact**, **permuted**, and **relabelled** duplicates 100%.
     - **Layer 2 (Near-Duplicate / Jitter / High-Overlap Detection):** Compare column-standardized empirical distributions + sufficient statistics (mean vector, covariance matrix, sorted marginal quantiles, and nearest-neighbor row overlap fraction within tolerance $\delta$) against all previously ingested datasets across any `experiment_id` → flags near-duplicates (e.g., $10^{-3}$ jitter, single-row modification, or repeated noisy measurements of the same underlying observations) as `POTENTIAL_DUPLICATE_OR_DEPENDENT_EVIDENCE` and refuses to multiply likelihoods as independent!
     - **Layer 3 (Within-Dataset Row Duplication):** Detect duplicated/near-duplicated rows *within* a single delivery (`effective_unique_row_ratio`), deduplicating or tempering effective sample size $N_{\text{eff}}$ accordingly.
   - Record explicit provenance metadata (`source_id`, `collection_event`, `time_span`, `parent_dataset_ids`, `dependence_status`) and explicitly document that arbitrary nonlinearly transformed duplicates cannot be detected perfectly without external lineage metadata.
2. **Routing Out-of-Library, Invalid-Intervention, and Regime-Switch Updates to Unresolved:**
   - Because Repair E stops mislabeling out-of-library truth as resolved `INCORRECT_PARAMETER_VALUES`, route any `MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED`, `OMITTED_MECHANISM_OR_STRUCTURAL_PATH_CANDIDATE`, `VARIANCE_OR_CORRELATION_REGIME_SWITCH`, or `INVALID_INTERVENTION_DETECTED` outcome to a conservative **unresolved** posterior update (blocking posterior confidence $\ge 0.90$ and explicitly disclosing any tempering applied in the verdict!).
   - Add an explicit split-sample correlation/mean shift check across sequential rounds to flag mid-stream **regime switches** so the updater does not become silently confident across a regime break.
3. **Test Bar:** Permuted, relabelled, and $10^{-3}$-jittered duplicates rejected **≥ 95%** (target 100%); genuinely new independent datasets accepted **≥ 95%** (false-rejection control!); out-of-library and invalid-intervention confident-wrong rate **≤ 5%**; regime-switch confident-unflagged rate **≤ 10%**.

---

## Preservation & Non-Regression Criteria (Directive §8)

All previously validated M7 strengths must remain intact:
- 27/27 baseline M7 unit tests (adapted cleanly where they tested intentionally tightened M7.1 contracts) + historical M4/M5/M6 tests unaffected.
- Graph-dependent identification certificates maintain **≥ 25/27** agreement with Claude's independent `certificate_audit.py` oracle (plus explicit investigation/documentation of the 2 conservative/generic cases).
- Weak-IV (`F≈4`) and classical measurement error continue to avoid false contradictions (`≤ 5%`).
- Assumption-aware BOED continues to beat random, more-data, and cheapest baselines while eliminating the silent `max(0, ·)` robust-EIG collapse and over-abstention ("hypothetical only" when a feasible experiment is informative).
- Approximate Känzig (2021) Proxy-SVAR/LP-IV replication remains intact within 0.05 F.
- Prospective forecast register (`0210958`) remains byte-identical.
