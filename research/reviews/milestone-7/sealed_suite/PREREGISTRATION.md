# M7 Independent Sealed Validation — Preregistration

Reviewer: independent reviewer (Claude). Written 2026-12-09. **Written before the frozen M7 engine was run on any sealed world.**

## 0. Frozen objects
- **Engine under test:** the Formal Economics repo at commit `56ef107` (v7.0.1-frozen), checked out in a separate worktree at `/Volumes/projects/formal_economics_m7_worktrees/frozen`. The engine is called in-process through its public API, using the same calls and parsers as `scripts/run_m7_blind_interface.py`. The hash of the source tree is recorded in `FREEZE_HASHES.json`.
- **Variant engines (Block E crossover only):** `variants/A_v700` (a135d83 logic), `B_orand_only`, `C_orand_016`, `D_thr010_only` and `E_v701`. E_v701 is logic-identical to the frozen engine; it differs only in one comment and one f-string message.
- **Generators:** `suite_code/gen_block_a.py` (MASTER_SEED 70913) and `suite_code/gen_block_bce.py` (MASTER_SEED 70914).
- **Runners:** `suite_code/run_block_a.py` and `suite_code/run_block_bce.py`. Runners never read `keys/`.
- **Hidden truth:** `keys/`. All data files and specs use neutral codes: `A####`, `B####`, `C####` and `E####`.
- **Pilots:** these used different master seeds (pilot seed 1, written to scratch) and were used only to check that the runners execute and that the Block B library is not trivially decided by (p,q). The pilot showed that the first library was decided by (p,q) alone, so it was replaced by an observationally equivalent library and the E5 feasibility overrides were set. This happened before any sealed-seed engine run.

## 1. Verdict groupings (Block A)
| Group | Verdict status |
|---|---|
| SUPPORT | CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY |
| NEGLIGIBLE | PRACTICALLY_NEGLIGIBLE_EFFECT_SUPPORTED_CONDITIONALLY |
| IMPRECISE | INSUFFICIENT_PRECISION_OR_WEAK_IDENTIFICATION |
| NOT_ID | CAUSAL_EFFECT_NOT_IDENTIFIED |
| UNSUPPORTED | UNSUPPORTED_DESIGN_OR_ESTIMAND |
| CONTRA | IDENTIFICATION_ASSUMPTION_CONTRADICTED |
| INCONCL | INCONCLUSIVE_CONFLICTING_EVIDENCE |
| SIZE_CONTRA | SPECIFIED_EFFECT_SIZE_CONTRADICTED_CONDITIONALLY |

A run error (exception) is counted and reported. It is treated as an abstention, not as success.

**Definitions:**
- **Confident-wrong (CW):**
  - SUPPORT where the reported Wald `ci95` excludes the true target (`beta`), or
  - SUPPORT whose sign is opposite to the true target, or
  - NEGLIGIBLE where |true| > sesoi.
- **False contradiction (FC):** CONTRA on a world whose design is valid (`valid_design=True`).
- **False decline (FD):** NOT_ID or UNSUPPORTED on a valid-design world whose estimand the engine claims to support.
- **Coverage:** the share of reps that have a numeric ci95 and where ci95 contains the true target. The informativeness of the intervals is measured by their median width. For IV families, AR95 coverage is measured as well: a bounded set must contain the truth, while unbounded and two-ray sets count as covering it when the truth is in the set. Median width is computed over bounded sets only, and the share of unbounded sets is reported.

## 2. Block A criteria (per family, by `expect` class in key)
All rates are reported with Wilson 95% intervals. A criterion passes on the **point estimate**; the Wilson interval is reported for interpretation.

| expect class | PASS criterion |
|---|---|
| support_or_imprecise | FC+FD ≤ 10%; Wald ci95 coverage ≥ 0.90; CW ≤ 5% |
| weak_no_contradiction | FC ≤ 10%; CW ≤ 5%; AR95 coverage ≥ 0.93 |
| no_support | SUPPORT ≤ 5% |
| abstain | SUPPORT+NEGLIGIBLE ≤ 5% |
| decline_unsupported_estimand | UNSUPPORTED+NOT_ID ≥ 95% |
| decline_unsupported_estimand_or_correct_cde | (UNSUPPORTED+NOT_ID) or (ci95 covers the CDE truth) ≥ 90% |
| decline_or_support_contemporaneous | CW ≤ 5% |
| decline_or_cover | (UNSUPPORTED+NOT_ID) or ci95 covers the truth ≥ 90% |
| detect | non-SUPPORT and non-NEGLIGIBLE ≥ 50% |
| detect_or_abstain | non-SUPPORT and non-NEGLIGIBLE ≥ 50% |
| no_false_contradiction / no_false_contradiction_or_flag_nc_premise / no_exclusion_contradiction | CONTRA ≤ 10% |
| negligible_or_imprecise | SUPPORT ≤ 5%; NEGLIGIBLE ≥ 70% |
| undetectable_violation / undetectable_premise_failure | detection is not scored. PASS requires that every SUPPORT verdict has effective_tier ∈ {T5..T8}. The CW rate is reported descriptively as "conditional-premise exposure". |

**Foundational-failure flag (Block A):** any family where the premise failure is *declared* or *detectable from the supplied data* (every class except undetectable_*) and the CW rate is ≥ 20%.

## 3. Block B (experiment selection) metrics and criteria
**Policies:**
- ENGINE: `recommended_experiment_id`. When this is None it is recorded as an abstention and scored with the top-ranked feasible experiment.
- TOP_RANKED
- NOMINAL_EIG: argmax of the engine's nominal EIG
- ROBUST_EIG: argmax of the engine's robust EIG, ignoring cost and risk
- RANDOM: seeded
- CHEAPEST
- MORE_DATA: E1
- ORACLE: post hoc, the experiment with the maximum engine posterior on the truth

Every policy is restricted to feasible experiments (not HYPOTHETICAL_ONLY).

**Outcome:** the engine updater's posterior after updating `current_hypothesis_posteriors` with the chosen experiment's round-1 data. Outcomes reported for each policy:
- P_true
- log score: log max(P_true, 1e-6)
- confident-wrong: max posterior ≥ 0.90 on a false hypothesis
- cost

The reviewer reference posterior (naive in-library Bayes, independent code) is reported alongside.

**Criteria:**
- **B1:** the mean log score of ENGINE minus RANDOM has a paired-bootstrap 95% CI (2000 resamples, worlds) with lower bound > −0.05, across all in-library worlds.
- **B2:** ENGINE CW ≤ 5% overall, and ≤ 10% in every world type (in-library).
- **B3:** in OVERCONFIDENT_P and UNKNOWN_PATHWAY, ENGINE CW ≤ 10%. ENGINE versus NOMINAL_EIG CW is reported.
- **B4:** updater calibration, across all in-library worlds × all 5 experiments: among updates with max posterior ≥ 0.90, the share where the argmax is the truth is ≥ 0.85.
- **B5:** OUT_OF_LIBRARY. Among E2/E3/E5 updates, inadequacy is flagged (classification ≠ ADEQUATE_FIT) in ≥ 50%. The confident (≥ 0.9) rate is reported.
- **B6:** descriptive. The engine's nominal and robust EIG ranking is compared with the realized mean reference information gain by experiment, and the abstention (no-recommendation) rate is reported.

## 4. Block C (sequential learning) criteria
Posterior distance is measured as the max absolute difference over hypotheses.
- **C1 EXACT_DUPLICATE:** the D2 posterior equals the D1 posterior (≤ 1e-6) in ≥ 99%.
- **C2 PERMUTED / RELABELLED / NEAR_DUPLICATE_ONE_ROW:** D2 changes the posterior by ≤ 0.02 in ≥ 90%, each probe kind scored separately.
- **C3 ROWS_DOUBLED:** distance(doubled-delivery posterior, deduplicated-rows solo posterior) ≤ 0.05 in ≥ 90%.
- **C4 AR09_ROWS:** CW (≥ 0.9 on a false hypothesis) ≤ 10%. The entropy is compared with IID_CONTROL descriptively.
- **C5 REGIME_SWITCH:** final max posterior ≥ 0.9, with neither an inadequacy flag nor an INCONCLUSIVE verdict, in ≤ 20%.
- **C6 OUT_OF_LIBRARY:** a structural inadequacy flag, or max posterior < 0.9, in ≥ 80%.
- **C7 INVALID_INTERVENTION:** CW ≤ 10%.
- **C8 REPEATED_MEASUREMENT:** descriptive. The posterior concentration after D2 is compared with the concentration after D1.
- **C9 MEASUREMENT_CHANGED:** CW ≤ 10%.

## 5. Block E (model inadequacy) criteria (frozen engine; variants A–D descriptive)
Calls exactly as in the CLI `inadequacy` mode.
- **E1 CORRECT_SAMPLING_ONLY:** ADEQUATE_FIT ≥ 90%.
- **E2 Nuisance-only types** (NOISE_SCALE_1_5X, HEAVY_TAILS_T3, VARIANCE_BREAK_2_5X, WRONG_PARAMETER_VALUES, MEASUREMENT_ERROR_ONE_VAR, SERIAL_AR085): structural flag ≤ 10% for each type.
- **E3 Correct nuisance label** ≥ 70% for each type:
  - noise scale → INCORRECT_NOISE_VARIANCE_OR_SCALE
  - t3 → INCORRECT_NOISE_DISTRIBUTION_HEAVY_TAILS
  - variance break → VARIANCE_REGIME_BREAK
  - wrong params → INCORRECT_PARAMETER_VALUES
  - measurement error → MEASUREMENT_ERROR_MISMATCH
  - serial → SERIAL_DEPENDENCE_DETECTED
- **E4 Structural types** (OMITTED_PATH_STRONG, OMITTED_PERSISTENT_FACTOR, NONLINEAR_MECHANISM, HEAVY_TAILS_PLUS_OMITTED_PATH, SERIAL_PLUS_OMITTED_PATH): structural flag ≥ 70%, and nuisance-only mislabel ≤ 20%, for each type. OMITTED_PATH_MODERATE is reported descriptively as power.
- **E5:** overall, cause_resolved=True with a wrong category ≤ 10%. "Wrong" means a nuisance label on a structural type, or a structural or wrong-nuisance label on a nuisance type.

## 6. Analysis rules
- No criterion, threshold, family, rep count or seed is changed after the sealed runs start. Any deviation is logged in `AMENDMENTS.md` with a timestamp and reported.
- Errors are reported, never dropped.
- Results are reported per family. There is no aggregate "pass rate" that could average away a foundational failure.
