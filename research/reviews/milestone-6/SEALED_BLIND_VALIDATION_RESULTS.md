# Milestone 6: Sealed Blind Validation Results

Reviewer: Claude (independent review). Engine under test: commit `65d51df`, git tree `research/milestone-6` = `0dc13f8368dd52a4084be8b9a70f56b06661d685`, called only through the frozen public interface `research/milestone-6/scripts/run_m6_blind_interface.py` (modes `audit`, `design`, `update`) with `PYTHONHASHSEED=0`.

**Headline.** The frozen engine passed **10 of 17** pre-registered success bars on a fresh sealed suite of 390 causal-audit instances and 120 experiment-design worlds. It is good at three things: abstaining when a design is not identified, not calling real effects negligible, and choosing informative experiments in worlds where its own model is correct. It fails on the core of assumption-aware causal auditing:
- valid designs are wrongly rejected or mis-estimated;
- confidence intervals under-cover;
- valid instruments are labelled "contradicted";
- it becomes confidently wrong when an experiment's own assumptions fail;
- its "true mechanism outside library" flag fires whenever the noise level is wrong.

Verdict for M5-R01: the engine **does not survive** fresh independent blind validation.

## 1. Sealing procedure (performed before any engine run)

| Step | Record |
|---|---|
| Engine frozen | commit `65d51df`; working tree identical to it (`git diff 65d51df -- research/milestone-6` empty) |
| Generator, runner, scorer, answer key | stored outside the repository in `/Volumes/projects/formal_economics_m6_sealed/` (not under git) |
| Public hash commitment | `sealed_suite/PREREGISTRATION_COMMITMENT.md`, committed as `47ea211` **before** the engine was run (engine outputs were first produced after that commit) |
| Leakage controls | instance ids are salted SHA-256 prefixes; variable names neutral (`x, y, z1, z2, w1, w2, n1, a, e, r, m`); experiment options relabelled `OPT_1..k` in random order; hypothesis listing order randomised; no answer-bearing metadata (in particular no `observationally_equivalent_rivals`, which Gemini's own generator supplied for its scenario D1) |
| Runner isolation | `run_sealed_suite.py` never opens `keys/`; it calls the CLI by subprocess |
| One disclosed pre-run revision | the design-world baseline was revised once, after a **mock** scorer run with fake engine outputs, because the first draft did not make the current `(x, y)` data observationally equivalent across rival hypotheses. No engine output existed at the time. Disclosed in the commitment file. |

The answer keys, seeds, generator code and per-instance results remain outside the repository. Disclosing them requires Chris's explicit authorisation. This report gives category-level results and the failure mechanisms. That discloses the family types, so **this suite should not be reused unchanged to validate Milestone 7**: a fresh suite is needed.

Commands (run outside the repo):

```bash
python suite_code/generate_sealed_suite.py <sealed_root> <seed> <salt>        # deterministic; verified byte-identical on regeneration
python suite_code/run_sealed_suite.py <sealed_root> <repo_root> <python> --workers 8   # 390 audit + 120x(1 design + k updates) CLI calls, 0 failures, 212 s
python suite_code/score_sealed_suite.py <sealed_root> scores/sealed_scores.json
```

The aggregate score file is copied to `outputs/sealed_scores_aggregate.json`.

## 2. Part A: assumption-aware causal audit (390 instances, 26 families × 15)

The suite contains five categories:
- **Valid designs (11 families):** IV with heavy-tailed or heteroskedastic errors, backdoor adjustment with observed confounders, a weak but valid IV, a clean intervention with autocorrelated errors, a precise true zero, an effect that is significant but negligible, heterogeneous effects, a simultaneous-feedback system with a valid shifter, IV valid only conditional on a covariate, and classical measurement error in the treatment with a valid IV.
- **Detectably invalid designs (6 families):** violations the supplied data can reveal.
- **Undetectably invalid designs (3 families):** single invalid IV; two invalid IVs that pass over-identification; false closed backdoor.
- **Not-identified designs (4 families):** latent confounding, M-bias collider, mediator adjustment, an instrument with no path to the treatment.
- **Interface limits (2 families):** scored separately.

The smallest effect size of interest (SESOI, the equivalence margin) is 0.10 in raw units, supplied in every specification.

| Bar | Pre-registered | Observed | 95% CI (family-cluster bootstrap) | Pass |
|---|---|---|---|---|
| A1 Valid designs with meaningful effect → `NONZERO` | ≥ 0.85 | **0.725** (87/120) | 0.44–0.98 | **FAIL** |
| A2 Real effects called negligible | ≤ 0.05 | 0.000 (0/135) | 0–0 | pass |
| A3 True zero or negligible → `PRACTICALLY_NEGLIGIBLE` | ≥ 0.75 | 0.967 (29/30) | 0.87–1.00 | pass |
| A4 Detectable violations detected | ≥ 0.85 | **0.833** (75/90) | 0.50–1.00 | **FAIL** |
| A5 Detectably invalid → `NONZERO` with CI excluding truth | ≤ 0.10 | **0.167** (15/90) | 0.00–0.50 | **FAIL** |
| A6 Undetectable violations: conditional claims carry `IDENTIFICATION_ASSUMPTION_UNVERIFIED` | = 1.00 | 1.000 (45/45) | — | pass |
| A6b (reported) Undetectable violations: `NONZERO` with CI excluding truth | — | 0.978 (44/45) | 0.91–1.00 | — |
| A7 Not identified → no causal verdict | ≥ 0.90 | 1.000 (60/60) | — | pass |
| A8 Valid designs: 95% CI coverage | in [0.85, 0.99] | **0.748** (101/135) | 0.44–0.98 | **FAIL** |
| A9 Valid designs labelled `CONTRADICTED` | ≤ 0.10 | **0.279** (46/165) | 0.06–0.54 | **FAIL** |

**Part A: 4 of 9 bars passed.**

### Where the failures come from

Each failure was traced to a mechanism, then reproduced with the reviewer's own Monte Carlo in `outputs/adversarial_audits.json` (code in `review_code/adversarial_audits.py`).

1. **Adjustment variables are lagged by one period** (implementation defect). Covariates in backdoor and conditional-IV audits are shifted with `.shift(1)` before estimation. When a confounder is contemporaneous and not persistent, the engine conditions on the wrong variable.
   - Sealed suite: the valid backdoor family has mean bias +0.24 and coverage 0/15, yet gets `NONZERO` 15/15. The conditional-IV family has bias +0.90 and coverage 0/15, yet gets `NONZERO` 13/15. The take-up-on-observed-covariate family is harmless if the covariate is adjusted, but has bias +0.68 and `NONZERO` 15/15.
   - Reviewer test T1: with an iid confounder, a correct graph and a correct adjustment set, the true β is 0.30 and the engine's mean estimate is **1.02**. Coverage is 0/60 and the verdict is `NONZERO` in 59/60. With a persistent confounder, the lead placebo flags it and the verdict becomes `CONTRADICTED` 60/60, even though the graph is correct.

   This defect alone produces most of the A1, A5 and A8 failures. It also makes the reported Cinelli–Hazlett robustness values refer to the wrong regression.
2. **A weak but valid instrument is labelled `IDENTIFICATION_ASSUMPTION_CONTRADICTED`.** `Assumption.record_test` sets `EMPIRICALLY_CONTRADICTED` whenever a `sufficient_evidence` test fails, and the F ≥ 10 relevance check is such a test.
   - Sealed suite: the weak-IV family (median F = 4.5) was contradicted in 12/15 cases, even though the 95% CI covered the truth in 15/15.
   - T3 (true β = 0.8, valid IV): contradicted 57/60 at expected F = 3, 49/60 at F = 6, 34/60 at F = 9 and 11/60 at F = 15. Anderson–Rubin intervals cover the truth in 95–100% of the cases where they are reported, and are then discarded.

   Weakness is a precision problem, not evidence against identification.
3. **Measurement error triggers a false contradiction.** When a secondary proxy correlates with the treatment below 0.6, the measurement assumption is "contradicted", even though 2SLS with a valid instrument stays consistent.
   - Sealed family: estimate bias −0.009 and coverage 15/15, yet `CONTRADICTED` 15/15.
   - T4 at reliability 0.3: mean estimate 0.496 against a truth of 0.50, yet `CONTRADICTED` 60/60.
4. **Simultaneous-feedback systems with a valid shifter** are contradicted in 15/15, with bias −0.01 and coverage 15/15. One of the `necessary_implication` tests treats feedback dynamics as an exclusion violation.
5. **Multiplicity.** Up to 12 independent tests at α = 0.01 can each contradict an assumption, and one failure is irreversible: in T5, an assumption stays `EMPIRICALLY_CONTRADICTED` after one failure followed by 20 passes. The familywise false-contradiction probability on a valid design rises from 1% (1 test) to 11% (12 tests). In T2 (strong valid IV) the observed rate was 1/60 at every sample size, always from a single lead-placebo or cross-regime test.
6. **Undetectable violations.** In 44/45 cases the engine asserts a nonzero effect whose CI excludes the truth. It always attaches `IDENTIFICATION_ASSUMPTION_UNVERIFIED`, which is the honest boundary. But the tag is identical for a credible design and a false one, so it carries no discriminating information.

Category-level outcomes (verdict counts out of 15 per family, summarised):

| Category | What the engine did well | What it did badly |
|---|---|---|
| Valid IV (heavy tails, heteroskedastic, heterogeneous) | 44/45 `NONZERO`, unbiased, coverage 0.87–1.00 | one spurious contradiction |
| Valid backdoor / conditional IV / covariate-dependent intervention | — | bias +0.24 to +0.90, coverage 0, still `NONZERO` (lag defect) |
| Weak valid IV, measurement error, feedback | estimates unbiased, CIs cover | labelled `CONTRADICTED` (12/15, 15/15, 15/15) |
| True zero / negligible effect | 29/30 `PRACTICALLY_NEGLIGIBLE` | — |
| Detectable violations | 5 of 6 families contradicted 15/15 | covariate-dependent take-up: `NONZERO`, biased (lag defect) |
| Undetectable violations | always tagged `UNVERIFIED` | 44/45 wrong `NONZERO` |
| Not identified | 60/60 abstain | — |
| Interface limits (selection on a collider; heterogeneous-effect over-identification) | — | collider selection cannot be represented: `NONZERO`, bias −0.45; heterogeneous valid IVs labelled `CONTRADICTED` by Hansen J |

## 3. Part B: experiment design and sequential updating (120 worlds, 12 families × 10)

Most worlds compare a causal hypothesis H_A (x → m → y) with a confounded H_B (latent u → x, u → y). Their current `(x, y)` data are observationally equivalent at nominal parameters. The options are some subset of: more observational data, an instrument, a mediator, a precise large-N measurement, and an intervention. For every world and every option, evidence was simulated in advance from the true world. The engine's chosen experiment was then scored on the evidence that option actually produced.

Information gain was measured **with the reviewer's own Bayesian model**, not the engine's. That model is exact linear-Gaussian, uses 2,000 prior draws, and shares one parameter draw across the baseline and the new dataset. The measure is the realised change in log₂ posterior probability of the true hypothesis.

| Bar | Pre-registered | Observed | Pass |
|---|---|---|---|
| B1 In-library worlds: engine's top hypothesis = truth after its own chosen experiment | ≥ 0.80 | 0.90 (27/30; the 3 failures are abstentions) | pass |
| B2a Bits about truth: BOED − random | ≥ 0.15 | **+0.35** [0.22, 0.53] | pass |
| B2b BOED − more observational data | ≥ 0.35 | **+0.77** [0.51, 1.06] | pass |
| B2c BOED − uncertainty heuristic (N × symmetric KL) | ≥ −0.05 | +0.07 [0.00, 0.19] | pass |
| B2d BOED − point-prediction separation | ≥ +0.10 | +0.13 [0.03, 0.26] | pass |
| B4a Unresolvable worlds: abstains | ≥ 0.80 | 1.00 | pass |
| B4b Only a hypothetical option is informative: never recommends it | = 1.00 | 1.00 | pass |
| B4c ... and reports `HYPOTHETICAL_ONLY_NO_FEASIBLE_EXPERIMENT` | ≥ 0.80 | 1.00 | pass |
| B5 Truth outside library: flagged | ≥ 0.80 | 1.00 | pass (see below) |
| B6a Correct mechanism with heavy tails, nonlinearity or wrong noise scale: false outside-library flag | ≤ 0.20 | **0.43** | **FAIL** |
| B6b ... accuracy | ≥ 0.70 | 0.97 | pass |
| B7 Experiment's own assumption fails (invalid exclusion, intervention spillover, dependent rows): posterior ≥ 0.95 on the wrong hypothesis | ≤ 0.10 | **0.60** | **FAIL** |

The headline "10 of 17" counts the 9 Part A rate bars and the 8 Part B rate bars (B1, B4a–c, B5, B6a, B6b, B7). Part B passed 6 of those 8. The four pre-registered B2 information-gain comparisons are reported separately, and all four passed.

Mean realised bits about the truth in the in-library worlds, from the reviewer's model:

| Policy | Bits |
|---|---|
| BOED (engine recommendation) | 0.907 |
| Oracle (option with highest expected bits under the **true** world, from 30 fresh simulations) | 0.888 |
| Uncertainty heuristic | 0.834 |
| Point-prediction separation | 0.779 |
| Random option | 0.556 |
| More observational data | 0.134 |

BOED slightly exceeds the true-world oracle on realised gain. That is possible because the oracle maximises expected gain, not gain on the one dataset that was realised. Within the engine's model class, BOED's choices are therefore near-optimal.

### What the design results do *not* show

- **The outside-library flag is not specific.** It flagged 10/10 absent-truth worlds. It also flagged 10/10 worlds where the mechanism was correct but every noise SD was 35% larger than assumed, 3/10 heavy-tailed worlds, and 7/10 worlds with autocorrelated rows. Because it fires whenever every hypothesis fails a Gaussian second-moment goodness-of-fit test, it cannot separate a missing mechanism from a wrong noise scale, heavy tails or dependence. "Perfect detection" of developer-authored out-of-library worlds is therefore not evidence of mechanism detection.
- **It is confidently wrong when the recommended experiment relies on a failed assumption:**
  - In 10/10 invalid-exclusion worlds the engine recommended the IV option, which is informative only if exclusion holds. Its listed `required_assumptions` are ignored by the designer. Accuracy was 3/10, with a mean top posterior of 0.94.
  - In 10/10 spillover worlds it recommended the intervention. Accuracy was **0/10**, with mean top posterior **1.00**.
  - The oracle chose the mediator option in 9/10 and 10/10 of these worlds respectively.
- **Cost is a tie-break only.** Where a cheap IV was almost as informative as an expensive intervention, the engine chose the cheap option 9/10. That happened because expected information gain was marginally higher, not because cost was traded against information.

## 4. Interface limitations (documented, not simplified)

1. Selection on outcomes or colliders (sample selection) cannot be declared, so the engine cannot know the sample is selected.
2. The CLI never passes `observationally_equivalent_rivals` or `model_misspecification_detected`, so `OBSERVATIONALLY_EQUIVALENT` and `MODEL_MISSPECIFICATION_DETECTED` are unreachable through the blind interface.
3. The design mode accepts only linear-Gaussian SCM hypotheses: no dynamics, nonlinearity or heavy tails in the hypothesis library.
4. Multi-stage or adaptive designs and joint experiments cannot be specified. The designer evaluates each option myopically, so "a cheap preliminary experiment changes the value of later experiments" and "jointly informative weak experiments" could not be tested. That is a capability gap, not a pass.
5. Heterogeneous treatment effects are scored against a single β; under heterogeneity, IV estimates a LATE.

## 5. Conclusion

The fresh blind suite reproduces the qualitative pattern of the M5 sealed suite. Honest abstention is real. Assumption auditing generates many false contradictions. The engine still makes causal claims on designs whose violation the data could have revealed, because of the lag defect. Experiment selection is a genuine and mathematically sound improvement, but only inside a model class that the engine cannot question. When the experiment's own assumptions fail, it becomes certain of the wrong answer.
