# Dynamic Oil and Model Inadequacy Audit — Milestone 7

Scope: brief §18–§20.
- model inadequacy classification, including the v7.0.1 "single-line" fix
- the dynamic oil experiment
- the Känzig empirical findings

Code:
- `review_code/crossover_v700_v701.py` (output `outputs/crossover/*.json`)
- sealed Block E (`SEALED_BLIND_VALIDATION_RESULTS.md` §5)
- the reviewer's M6 `oil_independent_proxy_svar.py` outputs, used as the reference

## 1. Reproduction of the dynamic oil results (reproduced)

| Claim | Command | Result |
|---|---|---|
| v7.0.1 15/15 frozen criteria | `FULL=1 bash research/milestone-7/verify_all.sh`, run in a separate worktree so the committed results are not overwritten | **Reproduced.** Regenerated `m7_dynamic_oil_results.json` is byte-identical to the committed file and identical under PYTHONHASHSEED 0 and 42. |
| v7.0.0 14/15 | engine from `a135d83` with the same seeds and scoring | **Reproduced exactly** (s10 = 0.20). The two committed result files differ only in S10. |
| M6-vs-M7 fixed regression comparison | `run_fixed_regression_comparison.py --reps 30` | **Reproduced** byte-identically |
| Register 0210958; review folders untouched | `verify_all.sh` steps 3 and 5 | Pass |

## 2. Chronology and the "single-line" fix (crossover, reproduced)

The fix commit changes **two lines (one operator and two thresholds)** in `inadequacy/diagnostics.py`:

```
- elif ... (best_free_corr_p >= raw_alpha or  min_free_corr_gap < 0.14) and min_corr_gap >= 0.16:
+ elif ... (best_free_corr_p >= raw_alpha and min_free_corr_gap < 0.16) and min_corr_gap >= 0.16:
- elif best_free_corr_p < raw_alpha and min_free_corr_gap >= 0.18:
+ elif best_free_corr_p < raw_alpha and min_free_corr_gap >= 0.10:
```

`DYNAMIC_OIL_EXPERIMENT_RESULTS.md:40` says "Fixing ONLY `OR → AND`". The crossover isolates each change on the developer's frozen protocol (25 reps, seed 77001):

| Variant | s06 false flag | s07 false flag | s10 omitted-path detection |
|---|---:|---:|---:|
| A v7.0.0 | 0 | 0 | 0.20 |
| B or→and only | 0 | 0 | **1.00** |
| C or→and + 0.14→0.16 | 0 | 0 | 1.00 |
| D 0.18→0.10 only | 0 | 0 | 0.20 |
| E v7.0.1 (all) | 0 | 0 | 1.00 |

On the developer's protocol the operator alone produces the entire gain, so the substance of the claim is right. The description "single-line / ONLY or→and" is inaccurate, because the threshold changes are undisclosed. On **fresh sealed worlds** the threshold changes *do* matter: OMITTED_PERSISTENT_FACTOR structural detection is 0.00 for A, **0.44** for B and **0.28** for E. The undisclosed 0.18→0.10 change gives back about a third of the gain.

The chronology is otherwise sound:
- The protocol and criteria were frozen in `a135d83` before evaluation.
- The v7.0.0 failure was preserved and reported.
- The fix was evaluated on identical seeds.

This is the honest pattern M6-R11 asked for, apart from the incomplete description of the change.

## 3. Model inadequacy on fresh worlds (sealed Block E, reproduced)

| Requirement | v7.0.1 result | Assessment |
|---|---|---|
| Correct model, sampling noise only | ADEQUATE 50/50 | ✔ (M6 false alarms fixed) |
| Nuisance only (scale, t3, variance break, wrong parameters, serial, measurement): no structural flag | structural flag 0–10% | ✔ (M6-R08 core repair holds) |
| Correct nuisance *label* | scale 98%, serial 100%, break 86%, wrong parameters 94%, t3 **68%** (ADEQUATE 28%), measurement error **0%** (always "noise scale") | Mixed. The measurement-error class is never produced on this suite. |
| Strong omitted path, structural flag | 0.48 (power-1 subset under H_BETA: 16/16) | Detection tracks in-principle detectability. Many of the reviewer's structural worlds are near second-moment-equivalent to another library DAG; library-minimum LR power 0.11–0.90. |
| Omitted factor / nonlinear | 0.28 / 0.02 | Largely undetectable from second moments at n=360. Acceptable *if* the label said "unresolved". |
| **Cause resolved but wrong** | **332/629 = 52.8% [48.9, 56.7]** | **Defect.** When a free refit of *any* library DAG passes, the engine returns INCORRECT_PARAMETER_VALUES with `cause_resolved=True` and `is_nuisance_only=True`. That is an affirmative causal attribution ("the misfit is a parameter error, not a missing mechanism") drawn from an equivalence test that cannot distinguish the two. |
| Masking | Serial dependence plus omitted path → SERIAL_DEPENDENCE_DETECTED 50/50 | **Defect.** The stage order short-circuits: once serial dependence is found, structure is never tested. |
| Out-of-library truth, sequential (Block C) | "incorrect parameter values" 37/40 | Same defect, seen downstream: 22.5% confidently wrong |

**Does the engine distinguish inadequacy from missing-mechanism discovery?** Partly.
- It no longer *invents* missing mechanisms. M6's false alarms are gone, and the "OMITTED_MECHANISM_OR_STRUCTURAL_PATH_CANDIDATE" wording is appropriately hedged.
- It now errs the other way: it *resolves* misfit as a nuisance cause about half the time when the evidence is only equivalence. The protective default the developer describes (`MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED`) is reached in only 21/600 = 3.5% of misspecified datasets.
- No variant (A–E) passes the preregistered E2–E5 criteria.

**Classification of M6-R08: partially resolved, with a new defect (resolved-cause overclaim).**

## 4. Dynamic oil experiment: does it establish coherent integration? (inspected, plus the reproduction above)
- **Not dynamic in the economic sense.** The hypotheses are static linear-Gaussian SCMs over "horizon-aggregated" variables. There are no state dynamics, expectations, policy rules or impulse-response restrictions. "Dynamic" refers to the data's time-series complications (serial correlation, structural breaks, OPEC proxy timing), not to dynamic models.
- **S09** ("assumption-aware design avoids confident error when the OPEC proxy fails"):
  - The aware branch updates with the *robust* experiment, which lacks `z_opec`, so its 0% confident-wrong does not test mixture protection when the fragile experiment is actually run.
  - The sealed Block B tests that case directly: 0/111 confident after a failed IV experiment. The protection is real, but S09 does not demonstrate it.
- **S10 duplicate handling** uses the exact fingerprint. Block C shows that permuted, relabelled or jittered duplicates pass.
- **S10 omitted-path detection** uses large omitted edges (−0.95, +0.85), well inside the high-power region. It does not represent typical misspecification.
- **Assessment.** The components do run together coherently and reproducibly on a bounded problem, which is a real engineering achievement. "Coherent *scientific* integration" is overstated:
  - The integration test does not exercise dynamics.
  - Two of its protective claims are tested on easier cases than the names imply.
  - Its inadequacy component fails on fresh worlds as described in §3.

## 5. Empirical Känzig (2021) findings (reproduced via FULL=1; compared with the reviewer's M6 independent proxy-SVAR)

| Quantity, 1974–2017 | M7 | Reviewer M6 independent | Δ |
|---|---:|---:|---:|
| Conventional first-stage F | 22.74 | 22.77 | 0.03 |
| HC1 robust F | 11.84 | 11.89 | 0.05 |
| Full sample HC1 F | 8.00 | 8.00 | 0 |
| 2020–21 censored HC1 F | 11.38 | 11.37 | 0.01 |
| CPI response at h=12 | +0.42% | +0.42% | 0 |

- **The M6-R12 language correction is in place:** "approximate replication, current-vintage data", conventional and HC1 F both reported, censoring sensitivity shown, moving-block bootstrap used. **Resolved.**
- **Held-out post-2000 sequential integration:**
  - Round 1 is labelled `INCORRECT_NOISE_DISTRIBUTION_HEAVY_TAILS` and round 2 `SERIAL_DEPENDENCE_DETECTED`.
  - The sealed Block E shows that both labels can mask structural omissions (serial dependence masks 50/50), so these labels should not be read as evidence that the library is adequate.
  - The results document's phrase "**zero false missing-mechanism alarms**" on real data asserts knowledge of the truth, which nobody has. It should read "no missing-mechanism flag was raised".
- **LP-IV CPI check:**
  - HAC F = 9.98; AR90 = [+0.004, +0.147]; AR95 includes 0; verdict INSUFFICIENT_PRECISION.
  - The verdict is appropriately cautious.
  - Re-run on post-2000 data, nothing here is new economic knowledge, and the document correctly says so.

## 6. Smallest corrections
1. **Make the inadequacy causes defensible:**
   - Return `cause_resolved=True` only when the competing causes are *tested against each other* (nested LR between a refit-only model and an augmented model), not when a single equivalence test passes.
   - Otherwise return CAUSE_UNRESOLVED and list the observationally equivalent explanations.
2. **Remove the stage short-circuit.** Evaluate the structural tests after the nuisance correction (N_eff-adjusted, t-profiled), not instead of it.
3. **Correct the documentation:**
   - describe the v7.0.1 change as two lines: one operator and two thresholds
   - replace "zero false … alarms"
   - stop calling the oil integration "dynamic" unless the hypotheses gain dynamic structure
