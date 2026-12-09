# Milestone 5 Resolution Register and v6.0.0 → v6.1.0 Protocol Audit

**Headline.**
- Of the 18 M5 review items, **9 are fully resolved**. Seven of these are documentation corrections, claim withdrawals or conventions; two are code fixes verified at regression-test level.
- **6 are partially resolved.** One of them, vacuous certificates (M5-R05), made real progress on graph checks but its Z3 component is a relabeled vacuous check.
- **1 is correctly acknowledged but unresolved:** blind validation.
- **1 is superficially resolved:** missing-mechanism and equivalence detection.
- **1 is replaced by a new defect:** measurement validation.

The reported improvement from 11/16 to 14/16 synthetic criteria comes overwhelmingly from **changes to the scenario generator**: holding seeds and engine fixed, the generator change alone raises the score by +4. Engine changes contribute +1 or 0.

## 1. Reproduction of the register's evidence

- `bash research/milestone-6/verify_all.sh` passes: M6 pytest 18/18, M5 suite 16/16, M4 suite 4/4. The 0210958 integrity check returns `integrity_ok`, and the forecast self-test passes 84/84.
- `FULL=1` was run in a clean worktree of `65d51df` (outside the repository, with the M4/M5 virtualenvs symlinked) and also passes, in about 35 s.
- `verify_all.sh` does not regenerate the synthetic evaluation from scratch in fast mode.

## 2. Classification of the 18 resolutions

| Item | Gemini status | Reviewer classification | Evidence |
|---|---|---|---|
| M5-R01 blind validation | awaiting review | **Correctly acknowledged but unresolved** | Fresh sealed suite: 10/17 bars (`SEALED_BLIND_VALIDATION_RESULTS.md`). |
| M5-R02 uncritical acceptance of supplied assumptions | resolved and verified | **Partially resolved** | Real tests now exist and catch most detectable violations (5 of 6 detectable families contradicted 15/15). But valid designs are falsely contradicted 28% of the time; weak relevance, measurement error and feedback are misread as violations. The `.shift(1)` control lag creates new false causal claims on correctly specified backdoor designs (T1: estimate 1.02 vs truth 0.30, `NONZERO` 59/60). Undetectable violations still yield wrong nonzero claims in 44/45 cases. |
| M5-R03 "REFUTED" from insignificance | resolved and verified | **Partially resolved** (refutation rule fixed; adjacent new defect) | TOST works: negligible or zero effects were identified 29/30, and no real effect was called negligible (0/135). The new defect: a weak but **valid** IV is labelled `IDENTIFICATION_ASSUMPTION_CONTRADICTED` (sealed 12/15; T3 57/60 at F ≈ 3), and its Anderson–Rubin set is discarded. Insignificance is no longer turned into "refuted", but weakness is now turned into "contradicted". |
| M5-R04 post-hoc scoring change | doc committed | **Fully resolved** | Both the original and revised scorings are reported. |
| M5-R05 vacuous certificates | resolved and verified | **Partially resolved; Z3 component replaced by a relabeled vacuous check** | Graphical checks are now real: a direct z → y edge in the supplied graph makes the certificate return `NOT_IDENTIFIED_UNDER_STATED_GRAPH` (T6), and not-identified families abstained 60/60. But `_graph_specific_linear_z3_check` solves {π₁ = π₂ = c, b₁π₁ = b₂π₂ = d, π ≠ 0, b₁ ≠ b₂}, which is UNSAT for **every** graph. Only the printed equation strings depend on the graph: this is the M5 canned-witness defect under a new name. The dependency graph also marks `A_GRAPH_SPEC_VALID` as **verified** whenever the certificate identifies (T8: a wrong graph with an invalid IV is reported as verified). |
| M5-R06 oil LP-IV overclaims | resolved and verified | **Fully resolved** for the withdrawn M5 claims | The new Känzig study is an approximate replication, not an exact one (`OIL_SHOCK_REPLICATION_AUDIT.md`). |
| M5-R07 answer leakage via inputs | resolved and verified | **Partially resolved** | The neutral CLI exists. But Gemini's v6.1.0 generator still passes `observationally_equivalent_rivals` (the answer) for scenario D1. The "oracle" in criterion 10 is a developer label (`oracle_best_option_id`), not a computed optimum. |
| M5-R08 failed power gate | doc committed | **Fully resolved** | Disclosure is present. |
| M5-R09 structural compiler Jacobian | resolved and verified | **Fully resolved at regression-test level** | The S1, S2 and V5 regression tests pass. The reviewer inspected the fix but did not stress-test it beyond those tests. |
| M5-R10 template experiment advice; string estimand comparison | resolved and verified | **Partially resolved** | The BOED designer is world-specific and mathematically sound (see the experiment design audit). `compare_causal_estimands` is still exact equality on 13 normalised fields: the synonyms `oil_price` and `p_oil` are judged different propositions, and so are two mechanism labels for the same estimand. Readings are hand-authored. |
| M5-R11 prospective scorer | doc and code | **Fully resolved** (test level) | Scorer tests pass. Register files are byte-identical to `0210958` (`git diff 0210958 HEAD` on the register CSV, JSON and markdown is empty). |
| M5-R12 measurement detection relied on proxy correlation | resolved and verified | **Replaced by a new defect** | The same proxy-correlation rule now **contradicts** valid designs. Classical measurement error with a valid IV is consistent (bias −0.009, coverage 15/15), yet is labelled `CONTRADICTED` in 15/15 sealed instances and 60/60 in T4. |
| M5-R13 equivalence / missing-mechanism detection | resolved and verified | **Superficially resolved** | The outside-library flag fires on absent truth (10/10) but also on nuisance misspecification (10/10 when noise is 35% too small), autocorrelation (7/10) and heavy tails (3/10). In v6.1.0 the persistent-AR confounder scenario (C2), which v6.0.0's engine correctly contradicted 8/15, was replaced by an iid confounder that the engine calls `NONZERO` 14/15 while the true β is 0, and this was scored as an "honest boundary" success. |
| M5-R14 FTPL debt measure; low-power placebo battery | doc committed | **Fully resolved** | The consolidated-debt node appears in the fiscal design. |
| M5-R15 defer fiscal event study | doc committed | **Fully resolved** (deferral honoured) | The design exercise itself has limited substance (see the fiscal design audit). |
| M5-R16 missing `results/` directory | conventions | **Fully resolved** | Verified in the clean worktree. |
| M5-R17 cluster bootstrap CIs | resolved and verified | **Fully resolved** | Reported alongside Wilson intervals. |
| M5-R18 sensitivity not acted on | resolved and verified | **Partially resolved** | Cinelli–Hazlett and Conley–Hansen–Rossi bounds are reported. But for backdoor designs they are computed on the lagged-control regression, and a false closed backdoor still gets `NONZERO` 15/15 (tagged unverified). |

Pay-attention items from the directive:
- **Unsupported causal promotion:** partially fixed. It still occurs through the lag defect and on undetectable violations.
- **Invalid instruments:** caught when detectable.
- **Vacuous certificates:** the Z3 part is still vacuous.
- **Incorrect causal refutation:** fixed, but replaced by incorrect contradiction.
- **Post-evaluation scoring changes:** see §3. Scoring criteria were unchanged, but scenario construction changed.
- **Structural verification:** fixed at test level.
- **Prospective scoring:** fixed at test level, and the register is intact.

## 3. Protocol audit: v6.0.0 (`4fb3f4c`) vs v6.1.0 (`4325f77`)

### What changed

| Dimension | Change | Effect |
|---|---|---|
| Acceptance criteria and thresholds | unchanged (16 criteria, same bars) | — |
| Engine | `IV2SLS(debiased=True)`; uniform design prior when every hypothesis fails goodness of fit | the second fixes only W6 experiment choice |
| Scenario generators | A3 sample size 320 → 480. C2: persistent AR(1) confounder (correctly contradicted by the engine) replaced by an iid confounder (engine wrong 14/15, scored as success). F1: graph metadata edges added. W5 recalibrated. | most of the gain |
| Seeds | disjoint seeds | do not make the families unseen |
| Interpretation | "14/16 on disjoint seeds" presented as validation | disjoint seeds of known families are re-draws, not independent validation |

### Crossover

The reviewer ran all 8 combinations of {engine v600, v610} × {generator v600, v610} × {seeds v600, v610}, using the v6.1.0 runner and criteria with `PYTHONHASHSEED=0`. Code: `review_code/protocol_crossover.py`. Outputs: `outputs/crossover/E*_G*_S*.json`.

| Engine | Generator | Seeds | Criteria passed |
|---|---|---|---|
| v600 | v600 | v600 | **11** |
| v600 | v600 | v610 | 12 |
| v600 | v610 | v600 | **15** |
| v600 | v610 | v610 | 14 |
| v610 | v600 | v600 | 12 |
| v610 | v600 | v610 | 12 |
| v610 | v610 | v600 | 15 |
| v610 | v610 | v610 | **14** |

- Holding the engine and seeds at v600, switching the generator gives 11 → **15** (+4). Criteria 3 (TOST zero), 8 (dual mechanism), 9 (CI coverage) and 10 (BOED "optimal") flip.
- Holding the generator and seeds at v600, switching the engine gives 11 → **12** (+1, criterion 10 only).
- Under the v610 generator, the old v600 engine scores exactly as well as the new one (15/15 on v600 seeds, 14/14 on v610 seeds).

**Conclusion.** The 11 → 14 improvement reflects changes to the evaluation environment, not scientific capability. Criterion 6 (untestable boundary) fails in every cell.

### Reproducibility discrepancies

- Re-running the full synthetic, oil and language/fiscal pipelines does not reproduce the committed JSONs bit-for-bit. 122 of 6,239 synthetic leaf values differ, 44 of 7,446 oil values, and 105 of 737 language/fiscal values (`outputs/reproduction_diff_run1.json`).
- The cause is set/dict iteration order that depends on `PYTHONHASHSEED`. Outputs are deterministic with a fixed hash seed. The pass count is stable (14/16 for hash seeds 0–4), with BOED mean information gain between 0.887 and 0.896.
- Ranks 2 and 3 of the fiscal ranking swap between runs.
- The committed v6.1.0 JSON changed between `c3b54be` and `65d51df` (BOED 0.8895 → 0.8886), while the reports still quote the `c3b54be` numbers.
- `oil_discrimination.py` gained 155 lines after the oil pre-registration commit `c3b54be`. The additions are the proxy-SVAR and an h = 0 identity guard. The pre-registered criteria were not changed, but the headline "exact Känzig proxy-SVAR" result was added post-registration.

Commands:

```bash
git worktree add /Volumes/projects/formal_economics_m6_worktrees/{head,v600,v610} {65d51df,4fb3f4c,4325f77}
python research/reviews/milestone-6/review_code/protocol_crossover.py --engine-root <wt> --gen-root <wt> --runner-root <v610 wt> --seeds v600|v610 --out outputs/crossover/E.._G.._S...json
python research/reviews/milestone-6/review_code/reproduction_compare.py   # committed vs regenerated JSON deep diff
```
