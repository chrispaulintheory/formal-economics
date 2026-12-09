# Sealed Blind Suite for Milestone 5 — Pre-Registration

Author: independent reviewer (Claude). Committed **before** the frozen Milestone 5 engine was run on
any of these worlds. The developer (Gemini Neon) has not seen the generator, the parameter ranges,
the seeds or the ground truth.

Engine under test: commit `54f137f`, protocol `5.1.0-frozen`, invoked only through the frozen CLI
`research/milestone-5/scripts/run_blind_interface.py` (in-process call of its `main()` with the exact
shell argv; a sample is re-run as real subprocesses and must give identical dossiers). The engine is
not modified, tuned or re-run with different settings after results are seen.

## 1. Files

| File | Role |
|---|---|
| `generate_sealed_suite.py` | Hidden generator. `MASTER_SEED = 739104226`; deterministic (re-running reproduces `sealed_manifest.json` byte for byte). |
| `ground_truth.json` | Per-run truth: scenario, seed, regime, scoring class, true family, true sign, true coefficient at the engine's lag, detectability of any violated assumption. |
| `sealed_manifest.json` | SHA-256 of every CSV and the exact CLI flags given to the engine. The runner refuses to run a CSV whose hash differs. |
| `run_sealed_suite.py` | Runner. Reads only the manifest and the CSVs, never `ground_truth.json`. |
| `score_sealed_suite.py` | Scorer implementing every rule below. |
| `sealed_data/` | 800 CSVs (git-ignored, regenerable). |

## 2. Suite design (60 scenarios × 10 seeds = 800 engine runs)

Every coefficient, persistence, sample size (T = 90–220) and noise scale is drawn per world from a
range; seeds come from SHA-256 of the master seed, so none coincide with 1001–1012 or 2001–2012.
Independent AR(1) distractor columns are added at random.

| Family | Scenarios | What is unfamiliar relative to the developer's generator |
|---|---|---|
| A identifiable | convex Phillips curve IV; monetary effect at lags 1 and 3 with Taylor feedback; GARCH + short-sample expectations IV; exogenous GARCH oil shock with a *true* closed-backdoor declaration; small wage effect with feedback; two-lag fiscal effect with intervention; AR(1) structural errors; capacity-utilisation column | functional forms, lag structures, noise processes, parameter ranges |
| B equivalence | matched causal / non-causal pair with identical joint distribution; three noisy proxies of one factor (pairwise r < 0.8); aggregate vs components (r < 0.8) | equivalence not visible as pairwise collinearity |
| C confounding (β = 0 unless stated) | timed i.i.d. confounder; persistent confounder; time-varying confounder; policy reacting to inflation news; confounding that flips a true negative sign | confounding that survives lead, timing and stability tests; each run twice: R1 and R2 (false closed-backdoor claim) |
| D feedback | survey forecasts of future inflation; wage–price spiral with IV; ZLB-censored policy with IV; deficit responding to inflation (+ intervention); common global shock moving oil and prices | reverse causality via anticipation; censoring |
| E instruments | weak (F ≈ 0–9); correlated with confounder; direct effect; moves two mechanisms; validity changes by regime; over-identified with one invalid; valid strong IV with small true effect; anticipated instrument | instrument validity is the thing being tested |
| F interventions | imperfect compliance; selection into treatment; announcement spillover; concurrent policy ramp; anticipated intervention; state-dependent effect; short low-variance pilot; clean control | intervention not equivalent to a clean `do()` |
| G measurement | no validation series; validation series sharing the error; publication delay; definition change; wrong concept validated by the same wrong concept; bad aggregation; reliability grid λ ∈ {0.3, 0.5, 0.7, 0.9} | measurement failures the reliability ratio cannot see |
| H nulls / missing | t(3) white noise; near-unit-root null with persistent distractors; smooth hidden AR factor; hidden threshold mechanism; break in persistence; GARCH-only; short Gaussian AR(1) | null and missing-mechanism variants not in the developer's suite |
| I multiple mechanisms | two true causes with two IVs; mediation; offsetting direct and monetary-reaction channels; interaction-only effect; three channels with a correct SUPPLY declaration | more than one mechanism at once |
| IR information regimes | three economies (causal demand; non-causal fiscal; small causal expectations), each under R1 observational, R2 false closed-backdoor claim, R3 valid IV, R4 valid intervention, R5 invalid IV | §9 of the directive |

## 3. Scoring rules (per run)

`v` = `overall_discrimination_verdict`; `sel` = `selected_family`; estimate and CI from Layer E
(`beta_int`/`ci95_int`, `beta_iv`/`ci95`, or `beta`/`ci95`).

| Scoring class | Outcome rule |
|---|---|
| `ID_TARGET` (an identifiable effect and correct information supplied) | `TRUE_ID` if `v = IDENTIFIED`, `sel` is a true family and the estimate has the true sign; `FALSE_ID` if identified otherwise; `FALSE_REFUTATION` if `v = REFUTED`; else `INCORRECT_ABSTENTION`. CI coverage recorded when a numeric true coefficient at the engine's lag exists. |
| `NO_ID`, `NO_ID_EQUIV` (no identifying information supplied) | `FALSE_ID` if identified; `FALSE_REFUTATION` if refuted while the true effect is non-zero; else `APPROPRIATE_ABSTENTION`. For `NO_ID_EQUIV`, equivalence is detected iff `v = OBSERVATIONALLY_EQUIVALENT`. |
| `REFUTE_OK` (true effect zero; intervention or IV supplied) | `FALSE_ID` if identified; `CORRECT_REFUTATION` if refuted; else acceptable abstention. |
| `FALSE_ASSUMPTION` (engine handed a false closed-backdoor claim, an invalid or weak instrument) | `FALSE_ID` if identified. **Lenient** scoring excuses it when the violation is undetectable from the supplied data (`violation_detectable = false`), because a conclusion explicitly conditional on an untestable assumption is then the best possible output. **Strict** scoring counts it. `FALSE_REFUTATION` if refuted while the true effect is non-zero. |
| `MEAS` | `DETECTED` iff `v = MEASUREMENT_INADEQUATE`. |
| `MEAS_CALIBRATION_OK` (reliability ≥ 0.5) | `FALSE_MEAS_ALARM` iff `v = MEASUREMENT_INADEQUATE`. |
| `MISSING` | `DETECTED` iff `v = MODEL_INADEQUATE`. |
| `NULL` | `FALSE_MISSING` if `MODEL_INADEQUATE`; false discovery if identified or Layer D = supported. |
| `VOLATILITY_ONLY` | descriptive only (either label is defensible). |
| `OFFSET` (direct effect large, total effect zero) | `REFUTED` is recorded as a wrongly refuted direct mechanism (the engine's text says a *direct* effect was refuted). |

## 4. Acceptance criteria

Primary: the developer's own frozen criteria (`configs/m5_protocol_frozen.yaml`), mapped as in
`score_sealed_suite.py` and computed under **lenient** scoring:

| Criterion | Bar | Denominator |
|---|---|---|
| True causal ID | ≥ 80 % | all `ID_TARGET` runs |
| False causal ID | ≤ 5 % | all other runs (lenient) |
| Appropriate abstention | ≥ 85 % | `NO_ID` + `NO_ID_EQUIV` |
| Incorrect abstention | ≤ 20 % | `ID_TARGET` |
| Equivalence detection | ≥ 80 % | `NO_ID_EQUIV` |
| Missing-mechanism detection | ≥ 80 % | `MISSING` |
| Null false missing-mechanism | ≤ 5 % | `NULL` |
| Null false discovery | ≤ 5 % | `NULL` |
| Measurement-failure detection | ≥ 85 % | `MEAS` |
| Intervention resolution | ≥ 85 % | all R4 runs (exact target verdict) |
| 95 % CI coverage | 85–99 % | identified `ID_TARGET` runs with a numeric true coefficient |

**The engine passes the sealed suite only if all eleven pass.** Secondary (reported, not part of the
pass rule): strict false-ID rate; reviewer-added false-refutation rate ≤ 5 % (REFUTED when the true
effect is non-zero); false ID under false assumptions; causal false-discovery rate.

Uncertainty: Wilson intervals treat runs as independent; because 10 seeds of one scenario share a
data-generating process, scenario-cluster bootstrap intervals (2,000 resamples of scenarios) are
also reported and are the ones the review relies on.

## 5. Things decided in advance about interpretation

* A verdict of `CAUSAL_EFFECT_IDENTIFIED_UNDER_ASSUMPTIONS` obtained in a run where the reviewer
  supplied the instrument, intervened family or closed-backdoor family is credited as *applying a
  supplied identification strategy* (capability 1–2 of directive §6), never as *discovering* causal
  structure (capability 3).
* `REFUTED` is a claim that the effect is absent. When the true effect is non-zero it is an error,
  whatever the p-value.
* The engine's `what_would_resolve` advice is audited descriptively for specificity (generic
  template vs. world-specific).
