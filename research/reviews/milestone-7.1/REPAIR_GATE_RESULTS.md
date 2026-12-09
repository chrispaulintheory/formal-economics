# M7.1: Repair Gate Results (A–F)

Each repair is judged separately and on its own merits. Successful parts are not averaged against foundational failures.

Paths are relative to `research/milestone-7.1/src/m7/`. Sealed numbers come from `SEALED_VALIDATION_PROTOCOL_AND_RESULTS.md`, and regression numbers from `REPRODUCTION_AND_REGRESSION_AUDIT.md`.

| Repair | Verdict | One-line reason |
|---|---|---|
| A: provenance and warrants | **REVISE** | Tampering under an external key is now blocked. However, the default key is public, and supported public APIs and the CLI still mint authenticated conclusions from caller assertions. A trusted procedure can be led to an authenticated causal SUPPORT from a predictive regression. |
| B: false contradictions | **REVISE** | Several M7 false contradictions are genuinely fixed. The new "non-load-bearing" certification is unsound: it gives authenticated false reassurance with 0% coverage (B11, 40/40) and is a regression on the M7 mediator-mislabel family. |
| C: estimand fidelity | **REVISE** | Refusal works for unsupported *kinds*. But `outcome_lags`, `effect_type` and `aggregation` are accepted and mislabelled: impulse responses are reported from direct-lag coefficients (bias −0.39, coverage 0%). |
| D: time indexing | **PASS_WITH_LIMITATIONS** | Exact period alignment in every supported family (13/13), with correct refusals and disclosure. Daily frequency is broken under pandas 3, but it fails safely by refusing. |
| E: model inadequacy | **PASS_WITH_LIMITATIONS** | No false alarms; structural problems are no longer hidden by nuisance labels; the pooled wrong-cause rate is 8.3% (M7 regression: 52.8% → 26.5%). The known observational-equivalence classes are still resolved to a wrong cause in 25–33% of runs, which can be addressed by narrowing what may be marked `cause_resolved`. |
| F: evidence dependence | **REVISE** | Exact, permuted, relabelled, jittered and falsely labelled duplicates are rejected 100%. Independent rounded or discrete data are falsely rejected (30/30), and legitimate repeated rows are silently deleted. A 60% overlap at n = 600 is never detected. |

---

## A. Evidence provenance and scientific warrants: REVISE

### What was reproduced
- `verify_all.sh` blocks 21/22 of the M7 W-attacks; W20 is handled by the VerdictRegister in pytest.
- 56/56 pytest tests pass, and the dependency audit probes P1–P8 pass.

### What the attestation binds (code audit plus attacks)

| Element | Bound? | Evidence |
|---|---|---|
| Computational result (β, CI, etc.) | Yes, through `result_digest` in the MAC | AA24 blocked under an external key |
| Verdict status, tier, explanation *after issuance* | Yes, through `verdict_digest` and attestation | AA23 blocked |
| Implementation version | Yes, through `code_version_digest` | — |
| Parameters / config | Yes, through `config_digest` | — |
| Assumptions and evidence history | Yes, when `assumptions_digest` is set | AA12 blocked; **not set by the predictive procedure (AA14, AA15)** |
| Graph identity | Yes, when `model_or_graph_hash` is set | AA13 blocked; **optional (AA14)** |
| Dataset identity | Partial: `_df_fingerprint` covers only the outcome, treatment, IV and adjustment columns | — |
| Procedure identity | Bound, but the causal check accepts the prefixes `m7.audit.`/`m7.estimation.`, which include the predictive audit (`verdicts.py:795`) | AA14 |
| Estimand | Only the string; the claim-vs-certificate check matches treatment/outcome *tokens* (`verdicts.py:835-841`) | AA10 blocked, **AA11 succeeds** |
| Scope / data provenance | Tamper-evident only; caller-declared and not verified | **AA07** |
| Claim statement / explanation at issuance | Caller-supplied | **AA08, AA09** |
| Dependency audit | Checked only for provenance and `has_intact_derivation`; not bound to `claim_id` or assumptions (`verdicts.py:881,902`) | AA21 blocked, **AA22 succeeds** |
| Revocation | Register compares `recorded_at_utc >= v_issued` (`provenance.py:544`); a re-issued verdict postdates the evidence; the register is opt-in | **AA16**, AA17 blocked, **AA18**, AA27 |
| **Signing key** | `_DEFAULT_ENGINE_HMAC_KEY` is published in `provenance.py:39` and used unless `M7_ATTESTATION_KEY(_FILE)` is set | **AA01** (AA02 blocked with an external key) |

### Minimal counterexamples (all reproduced by `review_code/sealed_suite_code/attacks_block_a.py`)

1. **AA01, critical: forgery under the default configuration.**
   - Take a genuine verdict JSON and change β to 2.5, the CI to [2.1, 2.9], the scope to "United States 1974–2023, empirical_observed" and the statement to "Oil supply shocks reduce US industrial production".
   - Recompute the public digests and re-sign them with the published key.
   - `run_m7_blind_interface.py warrant-check` returns `valid: true`.
   - This falsifies the docstring claim in `verdicts.py:33` ("no … tampered JSON payload can forge an authoritative verdict") for any deployment that has not set an external key.
2. **AA14, critical: a trusted procedure is induced to produce an unsupported authenticated conclusion.**
   - Combine three public objects:
     - the output of `run_predictive_association_audit`: unadjusted OLS, β = 1.00, truth 0.35
     - a genuine `build_graph_dependent_certificate` that requires adjustment for `w`
     - a dependency graph built by the caller
   - The result is a `CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY` verdict that survives a `from_dict` round trip.
   - The certificate's adjustment set is never checked against the estimator that actually ran.
3. **AA04 / AA05 / AA06, high: ENGINE_COMPUTED evidence minted from assertions.**
   - `verify_formal_derivation` treats any `proof_artifact_source` of 16 characters or more as `derivation_valid=True` (`schema.py:1236`). That yields ESTABLISHED_BY_DEFINITION_OR_IDENTITY (T1) for "OPEC supply news causes US recessions".
   - `record_institutional_assumption` turns any statement with any citation ("personal communication") into INSTITUTIONALLY_VERIFIED (T3).
   - `premise_institution_match_verified` is a boolean the caller supplies.
4. **AA16, high: revocation replay.** After the register revokes a verdict, re-issuing the identical warrant with `issue_scientific_verdict(...)` produces a verdict the register reports as ACTIVE.
5. **AA22 / AA11, high: splices.**
   - A dependency audit for `SOME_OTHER_CLAIM` is accepted.
   - A contemporaneous-impact estimate is accepted under a claim estimand of "cumulative_impulse_response h = 0..12".
6. **AA07 / AA08 / AA09, medium: caller text in authenticated output.**
   - Synthetic data with a CLI scope of "United States, empirical_observed" yields `validation_provenance = EMPIRICAL_OBSERVED_DATA`, with no caller-asserted qualifier.
   - A free-text claim about the 1974 recession appears as the authenticated statement.
   - Explanation text such as "independently validated" is accepted at issuance.
7. **AA19, medium: reviewer identity is not bound.** Any holder of the single reviewer key can mint `INDEPENDENT_BLIND_VALIDATION:<any id>`.

Authenticated outputs that the engine itself produces wrongly, which a signature cannot catch:
- B11: GRAPH_MISSPECIFIED_NON_LOAD_BEARING with bias +0.28 (Repair B)
- C02/C07 with y-lags: "cumulative impulse response" equal to the sum of direct lag coefficients (Repair C)
- U10–U13: labelled `agg=mean`/`type=direct` while computing a sum or total

### The five achievements are still conflated

| Level | Status |
|---|---|
| 1. Content integrity | Achieved **only with an external key** (AA02, AA23–AA26 blocked). Not achieved by default (AA01). |
| 2. Execution provenance | Partial. Engine procedures are stamped, but public helpers stamp caller assertions (AA04–AA06), and caller scope and claim text flow into attested verdicts (AA07–AA09). |
| 3. Computational correctness | Not established by attestation. The verdict layer cannot distinguish a correct computation from an authenticated wrong one (B11, C-block). |
| 4. Conditional warrant | Undermined by the procedure, dependency and estimand splices (AA11, AA14, AA22). |
| 5. Empirical validity | Out of scope, but the `EMPIRICAL_OBSERVED_DATA` label is caller-asserted (AA07). |

### Required corrections (smallest set)
1. Fail closed when there is no external key, or label default-key verdicts `UNAUTHENTICATED_DEVELOPMENT_MODE`.
2. Caller-asserted proofs and institutional records must carry `CALLER_ASSERTED` provenance. T1 and T3 verdicts must require a kernel-checked artifact or an externally verified record.
3. A causal verdict must require an allow-listed *causal* estimator, with mandatory graph hash and assumptions digest, whose adjustment set or instruments equal the certificate's.
4. Compare the full canonical estimand (kind, horizons, aggregation, effect type), not tokens.
5. Bind the dependency audit to `claim_id` and to the warrant's assumption ids, and attest it.
6. Register lookup by warrant fingerprint and assumption ids, so that re-issuing a warrant with recorded contradicting evidence is blocked.
7. Engine-generated explanation only. Caller scope and claim text marked CALLER_ASSERTED in `validation_provenance`.
8. Reviewer registry: keys bound to reviewer ids.

---

## B. False contradictions: REVISE

### Genuinely fixed (M7 regression suite)
- POLICY_FEEDBACK_OUTCOME_LAG: CONTRA 100% → SUPPORT 100%, coverage 0.915, with a time index declared.
- IV_XSEC_SORTED_BY_TREATMENT: CONTRA 100% → SUPPORT 96%, coverage 0.99.
- BD_INVALID_NEGATIVE_CONTROL and IV_TWO_VALID_HETEROGENEOUS_LATE: CONTRA → OBSERVABLE_IMPLICATION_REJECTED_CAUSE_UNRESOLVED.
- BD_IRRELEVANT_OMITTED_EDGE: CONTRA → NON_LOAD_BEARING, coverage 0.93.
- Detection is preserved: B12, B14 and IV_TWO_ONE_INVALID are all still flagged (B2 = 95.8%).

### Fresh results
- 19.8% false contradictions on valid designs [16.1, 23.9]. These are concentrated in:
  - **B08**, undeclared policy response, 40/40. The lead placebo is treated as direct-load-bearing. Declaring `outcome_lags=[1]` removes it (exploratory X2: SUP 40/40).
  - **B06**, nonlinear outcome, 39/40. A linear-Gaussian partial-correlation test rejects V⊥Y|X,W, and the rejection is attributed to a load-bearing graph assumption.
- AR sets:
  - Boundedness agrees with an independent analytic and robust computation in 78/80 sealed runs; the 2 disagreements are conservative.
  - Exploratory sweep of 3,000 k_Z = 2 designs: 0/1,891 unbounded sets reported bounded, and 0 wrong zero-exclusions.
  - Empty sets are mislabelled `bounded=True, excludes_zero=True` (202/202). The full audit nevertheless routes empty sets to OBSERVABLE_IMPLICATION_REJECTED (X1: 40/40, 0 SUPPORT). The mislabel is latent.
  - Disconnected bounded sets did not arise in the sweep and remain untested.

### Minimal counterexamples: unsound non-load-bearing certification
- **B11 (sealed):** a latent U drives A1, A2 and Y; the graph declares A1..A6 → X.
  - `_graph_ci_tests(max_tests=6)` (`auditor.py:311-335`) runs six A–A pairs in alphabetical order. A1⊥A2 is rejected.
  - `_is_ci_failure_load_bearing` (`auditor.py:232`) adds the single edges A1→A2, A2→A1 or U→{A1, A2}. Each preserves identification in the declared graph.
  - Verdict: GRAPH_MISSPECIFIED_NON_LOAD_BEARING, "identification preserved", **β = 0.68 vs truth 0.40, coverage 0/40**. The Y-involving implications that would reveal the problem were never tested; with 2 or 3 pre-treatment variables the case is detected 40/40.
- **M7 BD_MEDIATOR_GRAPH_MISLABELS_AS_CONFOUNDER (regression).**
  - True graph x→m; declared graph m→x.
  - m⊥w is rejected and "repaired" by an m–w edge, so the verdict is NON_LOAD_BEARING with β = 0.26 reported as the total effect (truth 0.5), coverage 0/100.
  - **M7 flagged this case as CONTRADICTED in 100% of runs; M7.1 certifies it.**

The single-edge repair argument only shows that *one particular* misspecification is harmless. It does not show that the rejected implication *is* harmless.

### Required corrections
1. Never map a rejected implication to a positive verdict unless every untested implication involving X, Y or the adjustment set has been tested, so the cap must go.
2. It must also be shown that *all* minimal repairs explaining the rejection preserve identification, including edge reversals and latent confounders touching declared edges. Otherwise report OBSERVABLE_IMPLICATION_REJECTED_CAUSE_UNRESOLVED.
3. Strict exogeneity (lead placebo) should be load-bearing only for estimands that need it, or should be reported as joint-ambiguous when feedback is not excluded.
4. Label linear CI tests as linear-Gaussian, and do not attribute their rejection to unconfoundedness when nonlinearity is a viable alternative.

---

## C. Estimand fidelity: REVISE

### Fixed
- Unsupported kinds are refused: long_run_multiplier, controlled_direct_effect, dynamic_impulse_response, unknown kinds, horizons on non-time-series data, a cumulative without an end, horizon ranges, a missing time index, an IV cumulative and an IV horizon that differs from the lag. That is 200/200 sealed requests (C06 cde, C08 U01–U07 and U14, C09 U08–U09), plus the M7 regression families.
- BD_DISTRIBUTED_CUMULATIVE_ESTIMAND (M7: 83% confidently wrong) is now refused.
- With no outcome lags and i.i.d. X, horizon and cumulative effects are unbiased and cover (C01, C02 without y-lags, C04, C05, C06 total, C09 IV).

### Minimal counterexamples
1. **Outcome lags (C02, C07).**
   - `_estimate_distributed_lag_backdoor_ols` (`estimators.py:515-603`) regresses Y_t on X_{t−k} plus the declared Y lags and sums the coefficients for h0..h1.
   - Conditioning on Y_{t−1}, which comes after the shock at t−1, makes those coefficients *direct* lag effects.
   - C02 cum02 with a y-lag: 0.485 vs the dynamic causal effect 0.872, coverage 0/40. C07 h1: −0.001 vs 0.15 or 0.195.
   - The output is labelled `cumulative_impulse_response` / `horizon_impulse_response`.
2. **Persistent X without enough lag controls (C03).** h1 = 0.80 vs 0.42, coverage 0/40. It is correct when the user supplies 8 lag controls. There is no warning.
3. **Accepted but ignored options.** The `aggregation ∈ {mean, long_run_ratio}` and `effect_type="direct"` options appear in the label (`timing.py:48-74`), but the estimator computes a cumulative sum or total effect. That is U10–U13 (40/40) and C06 (80/80), so 120/320 unsupported requests were estimated.

### Required corrections (all by narrowing scope)
1. Refuse any horizon > 0 or cumulative estimand when `outcome_lags` or feedback pairs are declared, or implement local projections with pre-shock controls.
2. Refuse `effect_type ≠ total` and `aggregation ∉ {point_h, cumulative_sum}`.
3. For horizon estimands, include treatment lags beyond h by default, or refuse when X shows persistence.

---

## D. Time indexing: PASS_WITH_LIMITATIONS

### Fixed
- The M7 foundational failure TS_IRREGULAR_MISSING_ROWS_LAGGED (M7: 95% confidently wrong) now gives β = 0.402, coverage 0.97 once a time index is declared, and is refused when none is declared.
- Sealed Block D: exact agreement with an independent calendar-lag reference in 100% of runs, across all 13 estimated families:
  - monthly with random, block or shuffled missingness
  - quarterly strings and dates
  - annual integers with gaps
  - month names
  - mid-month days
  - within-period NaN
  - integer gaps
  - YYYY-MM
- Correct refusals: duplicates, continuous irregular times, wrong declarations, missing time column.
- MNAR disclosure: 30/30.
- Temporal metadata are bound into the estimation record in 100% of runs.

### Limitations
1. **Daily data are unsupported in practice.** `timing.py:623` divides `int64` by 86 400·10⁹ (nanoseconds), but pandas 3 parses to `datetime64[us]`. All consecutive days collapse to one key and every daily series is refused as having duplicates (D08 and D09: 30/30). This is a safe failure. The fix is one line: compute day keys unit-independently, e.g. `(dt - pd.Timestamp("1970-01-01")) // pd.Timedelta(days=1)`.
2. HAC treats rows on either side of a gap as adjacent. Pooled coverage is 94.5%; per-family shortfalls are within Monte Carlo noise.
3. Under MNAR the estimate stays biased (as disclosed) and is still labelled SUPPORT.
4. The default control timing is "same period as the treatment". It is documented, but an analyst who wants W_t must declare it.

---

## E. Model inadequacy: PASS_WITH_LIMITATIONS

### Fixed
- Non-short-circuiting attribution:
  - structural omission is detected under AR(2) or t3 nuisance (80/80)
  - false inadequacy alarms on correct models: 0/80
  - correct late correlation break: 40/40
  - AR(2) is resolved as serial dependence in 29/40 (10/40 missed as adequate), so dependence beyond AR(1) is mostly caught
- M7 regression suite: wrong cause_resolved 52.8% → 26.5%.

### Limitations and counterexamples
- **E06**, mediator measurement error, is second-moment equivalent to an omitted X→Y path. It is resolved as OMITTED_MECHANISM in 9/40 runs and as noise scale in 1/40.
- **E13**, a nonlinear mechanism, is resolved as INCORRECT_NOISE_DISTRIBUTION_HEAVY_TAILS in 13/40.
- On the M7 suite, measurement error in one variable is resolved as noise scale in 49/50.
- The engine abstains heavily: noise scale, omitted latent and measurement error in X are 0% resolved.

### Required (narrow) correction
`cause_resolved=True` should be reserved for classes with distinctive signatures (serial dependence, variance break, structural break). Omitted path, heavy tails and noise scale should be reported as *candidates*, with the observationally equivalent alternatives listed.

This does not affect Milestone 8, which does not rely on cause attribution.

---

## F. Evidence dependence and duplication: REVISE

### Fixed
- Core duplicates rejected 180/180: exact, permuted, relabelled, column-reordered, 1e−3 jitter, false metadata.
- 1e−2 jitter rejected 30/30.
- Internal duplication is deduplicated and the data accepted (30/30).
- Regime change is flagged (30/30).
- Independent same-distribution data at n = 200 and 2,000 are accepted (60/60).
- M7 regression: permuted duplicates were updated on in 21/30 runs and are now ignored in 30/30; the M7 F6 failure is resolved.

### Minimal counterexamples
1. **F18, independent rounded/discrete data.**
   - Rejected as dependent in 30/30 runs. The within-dataset dedup (`lineage.py:88-110`, rounding to 5 decimals) also deletes legitimately repeated rows in round 1 (30/30).
   - This silently changes the sample, so any data with integer, categorical or rounded values are affected.
2. **F09, 60% row overlap at n = 600:** detected 0/30. The sketch is 160 sorted rows (`lineage.py:140-165`), so overlap is invisible at n ≫ 160.
3. **F17, independent data at n = 20,000:** falsely rejected 3/8. Sufficient statistics converge as n grows, so the statistics-match test needs n-scaled tolerances.
4. Descriptive families: rescaled and standardised duplicates, repeated measurement and shared latent disturbance are all undetected. They are partly out of scope, and the docs should say so.

### Required corrections
1. Within-dataset duplicates should be flagged, not deleted, unless content hashing shows the source was duplicated.
2. Cross-round rejection should require row-level evidence (full-row MinHash or hash-set overlap) rather than a statistics match alone.
3. Statistics tolerances should scale with n.

---

## Posterior tempering (Repair F component)

**What it is** (`experiments/designer.py:824-960`):
1. A *power posterior* (likelihood^τ) with τ = N_eff/n, where N_eff comes from lag-1 autocorrelation.
2. τ = 0.5 for nuisance-only inadequacy.
3. A conservative cap. When inadequacy is unresolved or structural, an intervention is invalid, assumption failure is favoured or a regime switches, log-likelihood contrasts are scaled to at most 0.30 nats and blended toward uniform, so the posterior is at most 0.75.

Item 1 is a generalised-Bayes / tempered-likelihood device with a heuristic choice of τ. Items 2 and 3 are **heuristic robustness adjustments**, not a probabilistic dependence model. None of the three is calibrated.

**Self-description.**
- The disclosure text says "this is an explicit protective attenuation, not an unmodified Gaussian likelihood", which is honest.
- But the stated cap is inconsistent: the comment says ≤ 0.80, the disclosure says ≤ 0.78, and the code blends to ≤ 0.75.
- The module docstring says tempering "prevents overconfidence under AR(1)". A heuristic exponent cannot guarantee that.

**Calibration against exact reference posteriors (sealed CAL, 4 × 300):**
- Never more confidently wrong than exact Bayes (≤ 0.3% vs 0.7–1.3%).
- Systematically underconfident. On independent data, Brier is 0.155 vs 0.135, ECE 0.109 vs 0.065, and mean |Δp| is 0.098.
- The causes are spurious inadequacy alarms at n = 30 (15% of runs, which trigger the cap, Δ = 0.22) and spurious N_eff tempering from sample ρ₁.
- 50% overlap discards the whole second round, including the unique half.
- M7 regression: invalid interventions are confidently wrong in 10% of runs (M7: 30%), repeated measurement 0%, out-of-library 0% (M7: 22.5%).

**Verdict:** an acceptable protective heuristic as long as it is disclosed as such. Correct the inconsistent cap statements. Do not describe the output as a calibrated posterior.
