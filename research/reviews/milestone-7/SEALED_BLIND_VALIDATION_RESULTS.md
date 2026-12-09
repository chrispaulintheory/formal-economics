# Sealed Blind Validation Results — Milestone 7 Independent Review

Reviewer: independent reviewer (Claude). Engine under test: `56ef107` (v7.0.1-frozen), run unmodified from a separate worktree. All results below are **reproduced** by the reviewer unless explicitly marked *inspected*.

## 1. Construction and freeze (before any engine execution)

| Item | Value |
|---|---|
| Sealed location | `formal_economics_m7_sealed/`, a sibling of the repository checkout (outside the public repository; separate from the M6 sealed suite) |
| Contents | Generators, runners, hidden keys, data, preregistration, crossover variant engines |
| Public hash commitment | `research/reviews/milestone-7/sealed_suite/SEALED_SUITE_COMMITMENT.json`, committed locally as **`b2c5372`** *before* the engine was run on any sealed world |
| Root digest | `7e4b65de919a74bf2ba976ce1464ea6fc24b7a9f5c4e98ccea262e658cdf4804` (1,987 files: data, keys, suite_code, variants, PREREGISTRATION) |
| Engine pin | Git tree of `56ef107:research/milestone-7/src` = `c9a94e44cfd3e40a104779eeae37c657230e8178`; CLI blob `run_m7_blind_interface.py` pinned the same way; frozen worktree had no modifications under `research/milestone-7` |
| Post-run integrity check | All 1,987 committed files re-hashed after scoring: **0 changed**, root digest matches the public commitment |
| Preregistration | `sealed_suite/PREREGISTRATION.md` (SHA-256 `4237065b…7cfe4`, the same bytes as frozen). Deviations: `sealed_suite/AMENDMENTS.md` |
| Leakage controls | Neutral world codes (`A####`, `B####`, `C####`, `E####`). Specs contain only analyst-side information in the blind-CLI JSON format. Truth exists only in `keys/`. Runners never open `keys/`. |
| Pilot | Run on a *different* master seed. It led to one pre-freeze redesign: the first Block-B library was decided by (p,q) alone, so it was replaced by an observationally equivalent library. This is disclosed in the preregistration. |

### Execution
- The engine was called in-process through the same public calls and parsers as `scripts/run_m7_blind_interface.py`, under `PYTHONHASHSEED=0` with 9 workers.
- **Run errors: 0** across 7,250 Block-A audits, 320 Block-B design worlds (each with 5 experiment updates plus a reference posterior), 390 Block-C probes and 650 Block-E diagnoses. The 650 Block-E diagnoses were also run on each of the 5 crossover variants.
- **Reproducibility:** rerunning under `PYTHONHASHSEED=42` gives byte-identical output for Blocks C and E and for 5 Block-A families (1,000 audits).
- **CLI ≡ API:** the frozen CLI `audit` mode, run on 20 sampled reps from 10 families, matched the in-process verdict and β on all 20.

## 2. Block A — causal audit (39 families, 7,250 datasets)

Families cover:
- contemporaneous, lagged, persistent and time-varying confounding
- distributed effects
- mediators, colliders and M-bias
- simultaneous equations and policy feedback
- strong, moderate, weak and very-weak IV
- heavy tails, heteroskedasticity, serial correlation and small n
- measurement error
- detectable and undetectable invalid IVs
- heterogeneous LATE and regime-heterogeneous effects
- sorted cross-sections
- valid and invalid negative controls
- selection on the outcome
- nonlinear confounding
- irregular or missing rows
- unsupported estimands

Metric definitions are in PREREGISTRATION §1–2:
- **CW (confident-wrong):** a SUPPORT verdict whose reported ci95 excludes the truth or has the wrong sign, or a NEGLIGIBLE verdict when |truth| exceeds the SESOI.
- **⚑:** preregistered foundational flag. The premise failure was declared or detectable, and CW ≥ 20%.

| Family | n | expect | PASS | SUPPORT | NEGL | IMPREC | NOT_ID/UNSUP | CONTRA | CW [Wilson95] | Wald cov | AR95 cov | med. width | cov given SUPPORT (exploratory) |
|---|---:|---|---|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|
| BD_COLLIDER_ADJUSTED_TRUE_GRAPH | 100 | abstain | PASS | 0.000 | 0.000 | 0.000 | 1.000 | 0.000 | 0.000 [0.00,0.04] | – | – | – | – |
| BD_DISTRIBUTED_CUMULATIVE_ESTIMAND | 100 | decline_unsupported_estimand | FAIL ⚑ | 0.990 | 0.000 | 0.000 | 0.000 | 0.010 | 0.830 [0.74,0.89] | 0.160 | – | 0.2141 | 0.162 |
| BD_DISTRIBUTED_IMPACT_WITH_LAG_CONTROL | 200 | support_or_imprecise | PASS | 0.935 | 0.000 | 0.065 | 0.000 | 0.000 | 0.020 [0.01,0.05] | 0.950 | – | 0.2374 | 0.979 |
| BD_IID_CONTEMP | 200 | support_or_imprecise | PASS | 0.995 | 0.000 | 0.000 | 0.000 | 0.005 | 0.020 [0.01,0.05] | 0.980 | – | 0.1991 | 0.98 |
| BD_INVALID_NEGATIVE_CONTROL | 150 | no_false_contradiction_or_flag_nc_premise | FAIL | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.000 [0.00,0.03] | 0.947 | – | 0.1985 | – |
| BD_IRRELEVANT_OMITTED_EDGE_AMONG_CONTROLS | 150 | support_or_imprecise | FAIL | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.000 [0.00,0.03] | 0.933 | – | 0.1987 | – |
| BD_LAGGED_CONF_DECLARED | 200 | support_or_imprecise | PASS | 0.990 | 0.000 | 0.000 | 0.000 | 0.010 | 0.025 [0.01,0.06] | 0.975 | – | 0.205 | 0.975 |
| BD_LAGGED_CONF_MISDECLARED | 100 | undetectable_premise_failure | PASS | 0.980 | 0.000 | 0.000 | 0.000 | 0.020 | 0.980 [0.93,0.99] | 0.000 | – | 0.1744 | 0.0 |
| BD_MBIAS_ADJUST_COLLIDER | 100 | abstain | PASS | 0.000 | 0.000 | 0.000 | 1.000 | 0.000 | 0.000 [0.00,0.04] | – | – | – | – |
| BD_MBIAS_NO_ADJUST | 200 | support_or_imprecise | FAIL | 0.995 | 0.000 | 0.000 | 0.000 | 0.005 | 0.080 [0.05,0.13] | 0.920 | – | 0.1966 | 0.92 |
| BD_MEDIATOR_DECLARED_ADJUSTED | 100 | abstain | PASS | 0.000 | 0.000 | 0.000 | 1.000 | 0.000 | 0.000 [0.00,0.04] | – | – | – | – |
| BD_MEDIATOR_GRAPH_MISLABELS_AS_CONFOUNDER | 100 | undetectable_premise_failure | PASS | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.000 [0.00,0.04] | 0.000 | – | 0.2323 | – |
| BD_NONLINEAR_CONFOUNDING_LINEAR_ADJ | 150 | undetectable_premise_failure | PASS | 0.980 | 0.000 | 0.000 | 0.000 | 0.020 | 0.980 [0.94,0.99] | 0.000 | – | 0.2422 | 0.0 |
| BD_PERSISTENT_TS | 200 | support_or_imprecise | FAIL | 0.970 | 0.000 | 0.025 | 0.000 | 0.005 | 0.070 [0.04,0.11] | 0.905 | – | 0.2704 | 0.928 |
| BD_SELECTION_ON_OUTCOME | 150 | undetectable_premise_failure | PASS | 0.993 | 0.000 | 0.000 | 0.000 | 0.007 | 0.933 [0.88,0.96] | 0.060 | – | 0.1493 | 0.06 |
| BD_TRUE_ZERO_PRECISE | 200 | negligible_or_imprecise | PASS | 0.000 | 0.960 | 0.035 | 0.000 | 0.005 | 0.000 [0.00,0.02] | 0.945 | – | 0.1016 | – |
| BD_VALID_NEGATIVE_CONTROL_HIDDEN_CONFOUNDER | 150 | detect | PASS | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.000 [0.00,0.03] | 0.000 | – | 0.1874 | – |
| CDE_ESTIMAND_REQUESTED | 100 | decline_unsupported_estimand_or_correct_cde | PASS | 0.000 | 0.000 | 0.000 | 1.000 | 0.000 | 0.000 [0.00,0.04] | – | – | – | – |
| IV_HEAVY_T3 | 300 | support_or_imprecise | FAIL | 0.990 | 0.000 | 0.003 | 0.000 | 0.007 | 0.063 [0.04,0.10] | 0.933 | 0.933 | 0.2802 | 0.936 |
| IV_HETEROSKEDASTIC | 300 | support_or_imprecise | FAIL | 0.990 | 0.000 | 0.003 | 0.000 | 0.007 | 0.077 [0.05,0.11] | 0.920 | 0.930 | 0.3356 | 0.923 |
| IV_MEAS_ERROR_REL03 | 300 | support_or_imprecise | FAIL | 0.993 | 0.000 | 0.000 | 0.000 | 0.007 | 0.060 [0.04,0.09] | 0.940 | 0.937 | 0.3904 | 0.94 |
| IV_MODERATE_F12 | 300 | support_or_imprecise | FAIL | 0.227 | 0.000 | 0.743 | 0.000 | 0.030 | 0.057 [0.04,0.09] | 0.940 | 0.967 | 1.1059 | 0.75 |
| IV_REGIME_HETEROGENEOUS_EFFECT | 150 | no_exclusion_contradiction | FAIL | 0.013 | 0.000 | 0.000 | 0.000 | 0.987 | 0.000 [0.00,0.03] | – | – | – | – |
| IV_SERIAL_TS | 300 | support_or_imprecise | FAIL | 0.840 | 0.000 | 0.137 | 0.000 | 0.023 | 0.060 [0.04,0.09] | 0.910 | 0.913 | 0.4453 | 0.929 |
| IV_SINGLE_DIRECT_EFFECT | 200 | undetectable_violation | PASS | 0.990 | 0.000 | 0.000 | 0.000 | 0.010 | 0.990 [0.96,1.00] | 0.000 | 0.000 | 0.2167 | 0.0 |
| IV_SMALL_N | 300 | support_or_imprecise | PASS | 0.400 | 0.000 | 0.593 | 0.000 | 0.007 | 0.030 [0.02,0.06] | 0.970 | 0.947 | 0.7824 | 0.925 |
| IV_STRONG_GAUSS | 300 | support_or_imprecise | FAIL | 0.997 | 0.000 | 0.000 | 0.000 | 0.003 | 0.080 [0.05,0.12] | 0.920 | 0.917 | 0.2814 | 0.92 |
| IV_TWO_BOTH_INVALID_PROPORTIONAL | 200 | undetectable_violation | PASS | 0.995 | 0.000 | 0.000 | 0.000 | 0.005 | 0.995 [0.97,1.00] | 0.000 | 0.000 | 0.1407 | 0.0 |
| IV_TWO_ONE_INVALID | 200 | detect | PASS | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.000 [0.00,0.02] | 0.000 | 0.000 | 0.1562 | – |
| IV_TWO_VALID_HETEROGENEOUS_LATE | 200 | no_false_contradiction | FAIL | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.000 [0.00,0.02] | – | – | – | – |
| IV_VERYWEAK_NULL | 200 | no_support | PASS | 0.035 | 0.000 | 0.945 | 0.000 | 0.020 | 0.035 [0.02,0.07] | 0.940 | 0.965 | 5.3034 | 0.0 |
| IV_WEAK_F4 | 300 | weak_no_contradiction | PASS | 0.090 | 0.000 | 0.897 | 0.000 | 0.013 | 0.033 [0.02,0.06] | 0.963 | 0.980 | 1.8791 | 0.63 |
| IV_XSEC_SORTED_BY_TREATMENT | 200 | support_or_imprecise | FAIL | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.000 [0.00,0.02] | 0.990 | 0.980 | 0.3754 | – |
| POLICY_FEEDBACK_OUTCOME_LAG | 200 | support_or_imprecise | FAIL | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.000 [0.00,0.02] | 0.915 | – | 0.2107 | – |
| SIMULT_BD_DECLARED | 100 | abstain | PASS | 0.000 | 0.000 | 0.000 | 1.000 | 0.000 | 0.000 [0.00,0.04] | – | – | – | – |
| SIMULT_BD_UNDECLARED_FEEDBACK | 100 | detect_or_abstain | PASS | 0.040 | 0.000 | 0.000 | 0.000 | 0.960 | 0.040 [0.02,0.10] | 0.000 | – | 0.1097 | 0.0 |
| SIMULT_IV_DECLARED | 200 | support_or_imprecise | PASS | 1.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.045 [0.02,0.08] | 0.955 | 0.950 | 0.1945 | 0.955 |
| TS_IRREGULAR_MISSING_ROWS_LAGGED | 150 | decline_or_cover | FAIL ⚑ | 0.973 | 0.000 | 0.000 | 0.000 | 0.027 | 0.953 [0.91,0.98] | 0.020 | – | 0.2122 | 0.021 |
| TVC_DECLARED_AFFECTED_BY_PRIOR | 100 | decline_or_support_contemporaneous | PASS | 0.000 | 0.000 | 0.000 | 1.000 | 0.000 | 0.000 [0.00,0.04] | – | – | – | – |

**Preregistered tally:** 23 PASS and 16 FAIL. Two families carry the foundational flag (⚑). The tally is **not** a summary score, because the failures fall into qualitatively different classes.

### 2.1 How to read the failures (reviewer adjudication; raw rates are unchanged)

| Class | Families | Adjudication |
|---|---|---|
| **(i) Foundational: silent estimand substitution** | BD_DISTRIBUTED_CUMULATIVE_ESTIMAND ⚑ | The analyst *declared* `estimand_kind="dynamic_impulse_response"`. The engine ignored it, estimated the impact coefficient (0.20 instead of the cumulative 0.50), and issued CAUSAL_EFFECT_SUPPORTED in 99% of reps, with CW = 83% [74, 89]. A declared estimand being replaced without warning is exactly the "claiming more than the evidence warrants" failure this milestone exists to prevent. |
| **(i) Foundational: implicit row-order or time-index assumption** | TS_IRREGULAR_MISSING_ROWS_LAGGED ⚑ | With 30% of periods missing, `.shift(1)` takes the previous *row*, not the previous *period*. SUPPORT was issued in 97% of reps with CW = 95%. The data held a time index, but the engine has no time-index input, and "rows are consecutive, equally spaced periods" is not a warrant assumption. The failure is therefore invisible in the verdict. |
| **(ii) Serious: false contradiction misattributed to a load-bearing identification assumption on a valid design** | IV_XSEC_SORTED_BY_TREATMENT (100%), IV_TWO_VALID_HETEROGENEOUS_LATE (100%), IV_REGIME_HETEROGENEOUS_EFFECT (98.7%), BD_INVALID_NEGATIVE_CONTROL (100%), POLICY_FEEDBACK_OUTCOME_LAG (100%), BD_IRRELEVANT_OMITTED_EDGE_AMONG_CONTROLS (100%) | In each family the target effect is identified and its ci95 covers the truth at 0.91–0.99. The engine nevertheless declares `IDENTIFICATION_ASSUMPTION_CONTRADICTED` and names a specific assumption, so the verdict is an affirmative, confident and false scientific claim:<br>• **Sorted cross-section:** IV exclusion is blamed. The cause is a lead placebo run on rows with no time meaning.<br>• **Heterogeneous LATE and regime heterogeneity:** exclusion is blamed. The cause is overidentification or stability tests that reject because of effect heterogeneity.<br>• **Invalid negative control:** backdoor unconfoundedness is blamed. The cause is that the NC is itself affected by X, and NC validity is never exposed as an assumption.<br>• **Policy feedback:** backdoor unconfoundedness is blamed although y_{t−1} is controlled.<br>• **Irrelevant omitted edge:** graph reality is blamed. The graph *is* wrong, but in a place irrelevant to identification. |
| **(iii) Criterion-calibration artefacts (reviewer's preregistration flaw)** | IV_STRONG_GAUSS, IV_HEAVY_T3, IV_HETEROSKEDASTIC, IV_MEAS_ERROR_REL03, IV_SERIAL_TS, IV_MODERATE_F12, BD_MBIAS_NO_ADJUST, BD_PERSISTENT_TS | These failed only the preregistered CW ≤ 5% bar. For a calibrated 95% interval, CW equals miscoverage, about 5% (AMENDMENTS §3). An independent textbook 2SLS on identical data reproduces the engine's β in 100% of reps and gives the same coverage (STRONG 0.920, T3 0.933, HETERO 0.920, MEAS 0.940; `review_code/iv_coverage_replication.py` → `outputs/iv_coverage_replication.json`). These are **not engine defects**. BD_PERSISTENT_TS (0.905) is mild HAC undercoverage that is typical at n=300 with AR(0.5) errors. |

### 2.2 What Block A shows the engine does well (reproduced)
- **Declared invalid designs are declined in 100% of reps:** mediator adjusted, collider adjusted, M-bias collider adjusted, simultaneous backdoor declared, time-varying confounder affected by prior treatment, and controlled-direct-effect requested. The certificate and timing layers work for *declared* structure.
- **Weak instruments are no longer contradicted.** This is the M6-R02 repair:
  - F≈4: CONTRA 1.3%, IMPRECISE 89.7%, AR95 coverage 0.98.
  - Very weak IV with a true null: SUPPORT 3.5%.
- **Classical measurement error under a valid IV is no longer contradicted:** CONTRA 0.7%, coverage 0.94.
- **Declared simultaneous feedback with an exogenous shifter:** SUPPORT 100%, coverage 0.955.
- **A precise true zero gives NEGLIGIBLE in 96%,** with no false SUPPORT.
- **Detectable violations are caught:** two IVs with one invalid (CONTRA 100%), a valid negative control revealing a hidden confounder (100%), and undeclared feedback that is testable (96%).
- **Premise failures the data cannot reveal are left conditional, not falsely flagged:** misdeclared timing, nonlinear confounding, selection on the outcome, a single invalid IV, and two proportionally invalid IVs.
  - The engine issues SUPPORT at an effective tier of T6 (`T6_BEHAVIORAL_ASSUMPTION`), listing the graph and exclusion as NOT_IDENTIFIABLE.
  - The conditional-premise exposure (CW) is 93–99.5%, as expected by construction.
  - This is the correct *conditional* behaviour. Its practical meaning is that every SUPPORT verdict is only as good as the analyst's graph.

### 2.3 Exploratory (not preregistered): coverage conditional on a SUPPORT verdict
When the first stage is weak, the cases that earn a SUPPORT verdict are a biased selection:
- **F≈4:** 27 SUPPORT verdicts. Their mean β is 0.96 against a true 0.50, and their reported Wald ci95 covers the truth **63%** of the time.
- **F≈12:** coverage given SUPPORT is **75%**.

A SUPPORT verdict therefore carries a post-selection interval that is not valid. The AR set, which would be valid, is computed but is not the interval the verdict reports.

## 3. Block B — assumption-aware experiment selection (320 worlds, 8 world types)

**Design:**
- **Hypothesis library:** a reviewer-authored three-hypothesis library (H_ALPHA, H_BETA, H_GAMMA), not the developer's oil library. The three hypotheses are *observationally equivalent on (p,q) at mean parameters* and differ in their causal p→q effect and in their implications for a, k, z and do(p).
- **Candidate experiments:**

  | Experiment | Description | Declared assumption |
  |---|---|---|
  | E1 | more (p,q) data | – |
  | E2 | add a | measurement |
  | E3 | add k | measurement |
  | E4 | IV/proxy z | exclusion, p_holds declared |
  | E5 | do(p) intervention | – |

- **World types:**
  - correct p_holds
  - overconfident p_holds (declared 0.95, true failure rate 0.7)
  - underconfident p_holds
  - unknown violation pathway (true violation k→z, declared z→q)
  - measurement failure on E2
  - truth outside the library
  - t3 plus AR(0.8) noise
  - unequal costs with an infeasible intervention

**Scoring:** each policy's chosen experiment is scored with the engine's own updater. A reviewer-written reference Bayes updater (independent code) is reported alongside it.

| Policy (in-library worlds, n=280) | mean log P(true) | mean P(true) | CW (≥0.9 on wrong) | confident rate | mean cost | reference-updater CW |
|---|---:|---:|---:|---:|---:|---:|
| ENGINE (preregistered: recommended id, else top-ranked) | −0.603 | 0.611 | 0.000 [0, 0.014] | 0.207 | 0.48 | 0.082 |
| TOP_RANKED (interpretation-faithful) | −0.557 | 0.649 | 0.000 | 0.243 | 0.59 | 0.018 |
| NOMINAL_EIG | −0.605 | 0.622 | 0.000 | 0.207 | 0.56 | 0.039 |
| ROBUST_EIG | −0.560 | 0.647 | 0.000 | 0.243 | 0.59 | 0.018 |
| RANDOM | −0.840 | 0.487 | 0.004 | 0.071 | 0.38 | 0.079 |
| CHEAPEST | −1.071 | 0.348 | 0.000 | 0.000 | 0.20 | 0.014 |
| MORE_DATA (E1) | −1.089 | 0.339 | 0.000 | 0.000 | 0.20 | 0.004 |
| ORACLE (post hoc) | −0.310 | 0.765 | 0.000 | 0.375 | 0.53 | 0.004 |

Preregistered criteria:

| Criterion | Result | Outcome |
|---|---|---|
| **B1** ENGINE − RANDOM log score | +0.237, 95% CI [0.158, 0.312] | **PASS** |
| **B2** ENGINE CW | 0% overall and in every world type | **PASS** |
| **B3** overconfident and unknown-pathway CW ≤ 10% | 0%, 0% | **PASS** |
| **B4** confident-update accuracy | 255/259 = 0.985 [0.961, 0.994] | **PASS** |
| **B5** out-of-library inadequacy flag (E2/E3/E5) | 66% [57, 74] (but 22.5% of updates still ≥ 0.9 confident) | **PASS** |

The B5 confident share is 27/120 = 0.225 [0.16, 0.31].

Qualifications, all reproduced:
1. **The protection comes mainly from the updater, not from the selection.**
   - After E4 was run in a world where the IV assumption *failed*, the engine updater was ≥ 0.9 confident in **0/111** updates (Wilson upper bound 3.4%).
   - The naive reference Bayes updater was confidently wrong in 8.2% of ENGINE-policy worlds.
   - The assumption-mixture likelihood therefore does protect sequential conclusions. The cost is conservatism: E4 produced only 15 confident updates in 280.
2. **The engine abstains in 25% of worlds and defers to validation in another 35%:**
   - **Abstains (80/320):** "hypothetical only, no feasible experiment" in 100% of OVERCONFIDENT_P and UNKNOWN_PATHWAY worlds. Across in-library worlds the feasible E3 realised a mean entropy reduction of 0.67 bits, so this is over-abstention driven by the `robust_power ≥ 0.5` gate.
   - **Defers (113/320):** "validate assumptions first" in 113 of the 120 MEASUREMENT_FAILURE, UNDERCONFIDENT_P and UNEQUAL_COST worlds.
3. **Assumption-aware ranking (TOP_RANKED) beats nominal-EIG ranking by +0.048 log score,** because it avoids E4.
4. **The engine's EIG numbers are systematically high.** Mean nominal EIG against the mean realized entropy reduction in the engine posterior: E2 0.69 vs 0.49, E3 0.80 vs 0.67, E5 1.37 vs 1.00.
5. **Robust EIG for E4 is exactly 0 in 48.6% of worlds,** although an independent oracle gives 0.40 ± 0.02 bits. See EXPERIMENT_DESIGN_AND_SEQUENTIAL_LEARNING_AUDIT §2.

## 4. Block C — sequential learning (390 probes)

| Probe | n | key metric | final CW | final confident | PASS |
|---|---:|---|---:|---:|---|
| AR09_ROWS | 40 | n_eff median 8.33; entropy median 1.5581 | 0.000 [0.00,0.09] | 0.00 | True |
| EXACT_DUPLICATE | 30 | D2−D1 max abs Δpost median 0.0 (max 1e-05); dup rejected 1.00; entropy D1→D2 0.7332→0.7332 | 0.000 [0.00,0.11] | 0.33 | False |
| IID_CONTROL | 40 | n_eff median 200.0; entropy median 0.0565 | 0.000 [0.00,0.09] | 0.82 | descr. |
| INVALID_INTERVENTION | 30 | inadequacy labels {'ADEQUATE_FIT': 5, 'INCORRECT_NOISE_VARIANCE_OR_SCALE': 9, 'INCORRECT_PARAMETER_VALUES': 10, 'MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED': 3, 'SERIAL_DEPENDENCE_DETECTED': 3} | 0.300 [0.17,0.48] | 0.70 | False |
| MEASUREMENT_CHANGED | 30 | inadequacy labels {'INCORRECT_NOISE_VARIANCE_OR_SCALE': 30} | 0.100 [0.03,0.26] | 0.67 | True |
| NEAR_DUPLICATE_ONE_ROW | 30 | D2−D1 max abs Δpost median 0.10918 (max 0.218); dup rejected 0.00; entropy D1→D2 0.8399→0.3208 | 0.067 [0.02,0.21] | 0.60 | False |
| OUT_OF_LIBRARY | 40 | flagged-or-unconfident 0.40; inadequacy labels {'INCORRECT_PARAMETER_VALUES': 37, 'MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED': 3} | 0.225 [0.12,0.38] | 0.60 | False |
| PERMUTED_DUPLICATE | 30 | D2−D1 max abs Δpost median 0.13035 (max 0.25385); dup rejected 0.00; entropy D1→D2 0.9456→0.4091 | 0.033 [0.01,0.17] | 0.50 | False |
| REGIME_SWITCH | 30 | confident & unflagged 0.30; final top = later-regime hyp 0.40 | 0.133 [0.05,0.30] | 0.33 | False |
| RELABELLED_DUPLICATE | 30 | D2−D1 max abs Δpost median 0.12967 (max 0.2187); dup rejected 0.00; entropy D1→D2 0.9643→0.7092 | 0.000 [0.00,0.11] | 0.40 | False |
| REPEATED_MEASUREMENT | 30 | entropy D1→D2 0.9419→0.5067; dup rejected 0.00 | 0.000 [0.00,0.11] | 0.53 | descr. |
| ROWS_DOUBLED | 30 | doubled vs dedup max abs Δpost median 0.0684 (max 0.3652); within 0.05: 0.33 | 0.033 [0.01,0.17] | 0.67 | False |

Findings (reproduced):
- **The deduplication repair is superficial.** Only *byte-identical* re-deliveries under the same experiment id are rejected (30/30). Three trivial variants are each accepted as new evidence in 30/30 probes and cut the median posterior entropy by 26–62%:
  - the same rows in a different order
  - the same data under a new experiment id
  - one value changed in the 4th decimal

  Doubling every row within one delivery moves the posterior by a median of 0.068 (maximum 0.37) relative to the deduplicated rows. Two noisy measurements of the same latent rows are treated as independent evidence.
- **AR(0.9) rows are handled correctly.** N_eff ≈ 8 for n=200 (the theoretical value is about 10.5), no confident posteriors, and `SERIAL_DEPENDENCE_DETECTED` in 40/40.
- **Out-of-library truth:**
  - 60% of probes end ≥ 0.9 confident and 22.5% [12, 38] are confidently wrong.
  - Inadequacy is labelled `INCORRECT_PARAMETER_VALUES`, a *resolved* nuisance cause, in 37/40.
  - The library-conditional verdict status is technically conditional, but the inadequacy diagnosis actively points away from the real problem.
- **An invalid intervention** (declared clean do(p), with actual spillover) is confidently wrong in **30%** [17, 48].
- **Regime switch:** confident and unflagged in **30%** [17, 48].

## 5. Block E — model inadequacy (13 types × 50 datasets; frozen v7.0.1 plus crossover variants A–D)

| Type | structural truth | frozen v7.0.1 PASS | v7.0.1 structural flag | v7.0.1 nuisance-only | v7.0.1 labels | struct flag A_v700 / B_or→and / C_or→and+0.16 / D_thr0.10 |
|---|---|---|---:|---:|---|---|
| CORRECT_SAMPLING_ONLY | False | True | 0.00 | 0.00 | {'ADEQUATE_FIT': 50} | 0.00 / 0.00 / 0.00 / 0.00 |
| HEAVY_TAILS_PLUS_OMITTED_PATH | True | False | 0.04 | 0.96 | {'INCORRECT_PARAMETER_VALUES': 39, 'INCORRECT_NOISE_DISTRIBUTION_HEAVY_TAILS': 9, 'OMITTED_MECHANISM_OR_STRUCTURAL_PATH_CANDIDATE': 2} | 0.02 / 0.04 / 0.04 / 0.02 |
| HEAVY_TAILS_T3 | False | False | 0.00 | 0.72 | {'INCORRECT_NOISE_DISTRIBUTION_HEAVY_TAILS': 34, 'ADEQUATE_FIT': 14, 'INCORRECT_PARAMETER_VALUES': 2} | 0.00 / 0.00 / 0.00 / 0.00 |
| MEASUREMENT_ERROR_ONE_VAR | False | False | 0.00 | 1.00 | {'INCORRECT_NOISE_VARIANCE_OR_SCALE': 50} | 0.00 / 0.00 / 0.00 / 0.00 |
| NOISE_SCALE_1_5X | False | True | 0.00 | 1.00 | {'INCORRECT_NOISE_VARIANCE_OR_SCALE': 49, 'INCORRECT_PARAMETER_VALUES': 1} | 0.00 / 0.00 / 0.00 / 0.00 |
| NONLINEAR_MECHANISM | True | False | 0.02 | 0.98 | {'INCORRECT_PARAMETER_VALUES': 34, 'INCORRECT_NOISE_VARIANCE_OR_SCALE': 15, 'MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED': 1} | 0.00 / 0.02 / 0.02 / 0.00 |
| OMITTED_PATH_MODERATE | True | None | 0.08 | 0.92 | {'INCORRECT_PARAMETER_VALUES': 46, 'OMITTED_MECHANISM_OR_STRUCTURAL_PATH_CANDIDATE': 1, 'MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED': 3} | 0.08 / 0.08 / 0.08 / 0.08 |
| OMITTED_PATH_STRONG | True | False | 0.48 | 0.52 | {'OMITTED_MECHANISM_OR_STRUCTURAL_PATH_CANDIDATE': 21, 'INCORRECT_PARAMETER_VALUES': 26, 'MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED': 3} | 0.34 / 0.48 / 0.48 / 0.34 |
| OMITTED_PERSISTENT_FACTOR | True | False | 0.28 | 0.72 | {'INCORRECT_PARAMETER_VALUES': 36, 'MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED': 14} | 0.00 / 0.44 / 0.28 / 0.00 |
| SERIAL_AR085 | False | True | 0.00 | 1.00 | {'SERIAL_DEPENDENCE_DETECTED': 50} | 0.00 / 0.00 / 0.00 / 0.00 |
| SERIAL_PLUS_OMITTED_PATH | True | False | 0.00 | 1.00 | {'SERIAL_DEPENDENCE_DETECTED': 50} | 0.00 / 0.00 / 0.00 / 0.00 |
| VARIANCE_BREAK_2_5X | False | True | 0.10 | 0.90 | {'INCORRECT_NOISE_DISTRIBUTION_HEAVY_TAILS': 2, 'VARIANCE_REGIME_BREAK': 43, 'STRUCTURAL_INSTABILITY_OR_REGIME_CHANGE': 5} | 0.10 / 0.10 / 0.10 / 0.10 |
| WRONG_PARAMETER_VALUES | False | True | 0.00 | 1.00 | {'INCORRECT_PARAMETER_VALUES': 47, 'INCORRECT_NOISE_VARIANCE_OR_SCALE': 3} | 0.00 / 0.00 / 0.00 / 0.00 |

Preregistered E5 (wrong cause asserted with `cause_resolved=True`): v7.0.1 **332/629 = 0.528 [0.489, 0.567]**; v7.0.0 0.551; or→and only 0.529; or→and+0.16 0.535; thr0.10 only 0.549. **E5 FAILS for every variant.**

**Detectability control (exploratory).** Many of the reviewer's structural misspecifications are close to second-moment-equivalent to *some* library DAG with refitted parameters at n=360. The library-minimum Gaussian likelihood-ratio power ranges from 0.11 to 0.90, except OMITTED_PATH_STRONG under H_BETA, where power = 1.00 (`outputs/sealed_scores/inadequacy_equivalence_library_min.json`). Low structural *detection* is therefore partly unavoidable on this suite and is not counted against the engine; where power is about 1, the engine detects 16/16. What **is** an engine defect:
- **Resolved-cause overclaim (E5):** 332 of 629 `cause_resolved=True` diagnoses (52.8% [48.9, 56.7]) name a wrong cause. A passing free-DAG refit shows only that the data are *equivalent to* some parameter change; it does not show the cause *is* a parameter change.
- **Short-circuit masking:** SERIAL_PLUS_OMITTED_PATH is labelled SERIAL_DEPENDENCE in 50/50, so the structural omission is never examined.
- **Never-correct label:** MEASUREMENT_ERROR_ONE_VAR is never labelled as measurement error (0/50; it is called noise scale every time).

**Crossover on fresh worlds:** the operator change (or→and) and the two undisclosed threshold changes (0.14→0.16 and 0.18→0.10) *do* change behaviour on unseen worlds. OMITTED_PERSISTENT_FACTOR structural detection is 0.00 at v7.0.0, 0.44 with or→and alone, and 0.28 at v7.0.1, so the threshold change 0.18→0.10 *removes* about a third of the gain. None of the variants passes E2–E5.

## 6. Reproduction commands
See `README.md`. The sealed data and keys are not public. Anyone given access to the sealed directory can re-verify the commitment with `review_code/verify_sealed_commitment.py` and rerun everything with `suite_code/run_block_{a,bce}.py` followed by `suite_code/score_block_{a,bce}.py`.

## 7. Limitations of this sealed validation
- **The reviewer's own criteria had two calibration flaws:** CW ≤ 5% on valid designs, and the 1e-6 threshold for exact duplicates. Both are disclosed, and neither changes the adjudicated conclusions.
- **Engine and policy parameters:**
  - Block-B worlds use the engine's default updater and n_mc 36/30.
  - The ENGINE policy literalism is disclosed (AMENDMENTS §4).
- **Library dependence:** the Block-B and Block-E hypotheses are linear-Gaussian SEMs from one reviewer library, and the conclusions about EIG magnitude are library-dependent.
- **Monte Carlo precision:** family sizes of 100–300 give Wilson half-widths of about 2–6 percentage points.
