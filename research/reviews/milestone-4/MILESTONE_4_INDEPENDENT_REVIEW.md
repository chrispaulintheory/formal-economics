# Milestone 4 — Independent Scientific Review: "The Empirical Discovery Engine"

**Reviewed:** commit `cd69ef2` on `claude/project-thread-8ysv9b` (implementation by Gemini Neon).
**Review branch:** `claude/project-thread-enw0vd`. Not pushed.
**Implementation, results and developer reports:** unmodified. All review material is under
`research/reviews/milestone-4/`.

**Verdict: REVISE.** The engineering is excellent and fully reproducible. The negative forecasting
results are honest and mostly hold up. But the milestone's central capability is not demonstrated:
the claim that it can *identify* mechanisms fails independent blind controls. The compiler's
"verification" certifies a model that is never estimated, and the fiscal variables behind the most
interesting result do not measure what they are named for.

## Report index

| Report | Covers |
|---|---|
| `DATA_AND_MEASUREMENT_AUDIT.md` | provenance, look-ahead, fiscal measurement, cross-country leakage |
| `STRUCTURAL_MODEL_AND_MECHANISM_AUDIT.md` | M3 fixes and adversarial solver cases, compiler counterexamples, matched twins, the 8 mechanisms, FTPL |
| `FORECAST_TOURNAMENT_REPRODUCTION.md` | exact reproduction, conditional versus unconditional, tournament defects |
| `BLIND_SYNTHETIC_CONTROL_RESULTS.md` | 104 sealed worlds A–G, pre-registered standard, results |
| `DISCOVERY_AND_STATISTICAL_INFERENCE_AUDIT.md` | DM size, multiple testing, effective N, discovery power |
| `PROSPECTIVE_FORECAST_AUDIT.md` | register reproduction, nowcast labelling, discrimination, automated scorer |
| `MILESTONE_5_RECOMMENDATION.md` | one primary objective, five bounded experiments |

### Executable review code (all read-only with respect to the implementation)

```bash
# from the repository root
python3 -I research/reviews/milestone-4/review_code/test_m3_solver_adversarial.py
V=research/milestone-4/.venv/bin/python
$V -I research/reviews/milestone-4/review_code/audit_structural_compiler.py
$V -I research/reviews/milestone-4/review_code/matched_benchmarks.py            # ~25 min
$V -I research/reviews/milestone-4/review_code/data_audit.py
$V -I research/reviews/milestone-4/review_code/inference_audit.py
$V -I research/reviews/milestone-4/review_code/discovery_power.py               # ~6 min
$V -I research/reviews/milestone-4/review_code/prospective_discrimination.py
$V -I research/reviews/milestone-4/review_code/score_prospective.py --self-test
$V -I research/reviews/milestone-4/blind_controls/generate_blind_worlds.py
$V -I research/reviews/milestone-4/blind_controls/run_blind_engine.py --mode conditional --jobs 6   # ~45 min per mode
$V -I research/reviews/milestone-4/blind_controls/run_blind_engine.py --score-only
python3 -I research/reviews/milestone-4/review_code/blind_summary.py
```

Outputs are written to `research/reviews/milestone-4/outputs/*.json`.

## 1. Audit trail

| Commit | Author time (MST, 8 Dec 2026) | Content |
|---|---|---|
| `ec0a886` | 17:47:27 | M3 corrections, plus regression tests |
| `b350886` | 18:12:31 | Protocol freeze: `EXPERIMENTAL_PROTOCOL.md`, configs, `src/m4/`, data, synthetic results, pre-2020 dev validation, blind-control CLI |
| `0210958` | 18:21:15 | Prospective register v1.0.0 and `generate_prospective.py` |
| `cd69ef2` | 18:25:26 | Tournament, ablation, cross-country and discovery results; four run scripts; reports |

The ancestry is linear (`ec0a886 → b350886 → 0210958 → cd69ef2`). **`src/` and `configs/` are
unchanged between `b350886` and `cd69ef2`.** Only scripts, results and reports were added.

**Execution evidence, and what it can and cannot show.** The raw data were fetched at 17:57:54 MST
(manifest). The synthetic and dev-validation results were written at 18:10–18:11, before the freeze.
The tournament scripts (`run_us_tournament.py`, `run_cross_country.py`,
`run_discovery_and_evidence.py`) were created after the freeze and are not part of it.

With Chris's permission I read the developer's agent transcript
(`~/.gemini/antigravity/brain/d3aaf5d3-…/.system_generated/logs/transcript_full.jsonl`, 309 steps).
It agrees with the file timestamps and adds three facts that the repository alone cannot show:

1. **No 2020–2025 evaluation ran before the freeze.** Before `b350886` (step 238, 01:12:16 UTC) the
   only executions are data preparation, pytest, `run_synthetic.py` and the pre-2020
   `run_dev_check.py`. The tournament scripts were written at step 240 and launched at step 245
   (01:13:34 UTC).
2. **The prospective model list was fixed before tournament results were seen.**
   `generate_prospective.py`, including its six US models, was written at step 248 (01:14:06 UTC).
   The first tournament output reached the agent at step 252 (01:16:54 UTC). The only later edit
   (step 275) added the ragged-edge stock carry-forward, after the agent saw a debt ratio that had
   reset to about 90%. That is a legitimate bug fix made before the register was committed.
3. **The identification engine's decision rules were tuned on the developer's own synthetic worlds,
   before the freeze.** At step 219 the agent saw World D seed 137 falsely "recovered" and World E
   seed 42 labelled INSUFFICIENT with OOS R² = 0.4305. At step 220 it rewrote
   `evaluate_world_dataframe` (+64/−42 lines). It raised the inadequacy threshold from
   **OOS R² < 0.35 to < 0.45**, which sits just above the 0.4305 it had seen. It added
   **`RMSE > 1.50`**, where its World E RMSEs were 2.3–3.1. And it added the `|r| ≥ 0.85`
   driver-collinearity rival rule, keyed to `max(0,·)` transforms. These are exactly the rules that
   make every independent null world "missing mechanism" (BLIND report §4.2). This happened before
   the freeze, so it is not a protocol violation. But it confirms that the engine's thresholds were
   fitted to the worlds used to validate it, and that the developer's synthetic "recovery" results
   are therefore in-sample.

A local transcript is stronger evidence than file timestamps, but it is still a local file and is
not independently authenticated.

## 2. Pre-registration (`b350886`)

| Item | Fixed before evaluation? | Note |
|---|---|---|
| Candidate models, mechanisms, transformations, estimator, bounds, ridge | **Yes** | `src/` and `configs/` byte-identical through `cd69ef2` |
| Benchmarks, target, evaluation window (origins 2019Q4–2025Q3), horizons | **Yes** | protocol §1, §5 |
| Regimes (fixed, expanding, rolling-80, conditional) | **Yes** | protocol §4 |
| LOMO plan and 5 pairwise tests | **Yes** | protocol §6. Scripts implement them, and also run conditional versions of the pairwise tests. |
| DM procedure | **Yes** | but **no family-wise correction** was pre-registered for LOMO or pairwise tests |
| Discovery search space and rules | **Yes** | protocol §7. The dev-validation window in code (origins to 2019Q3) differs slightly from the protocol (to 2018Q4). Immaterial. |
| Run scripts (which regimes, conditioning variables and pairs are actually executed) | **No** | written after the freeze. I compared them with the protocol and found them consistent. No sign of post-evaluation selection. |
| Choice of the six registered prospective models | **Not in the protocol**, but fixed before results were seen | the transcript shows the list was written before any tournament output arrived (see above) |

**Distinguishing bug fixes from selection.** No code changed after the freeze, so there were no
post-evaluation bug fixes and no post-evaluation model edits. The pre-registration is therefore
**substantively honoured** for the retrospective tournament. The weaknesses are what was *not*
registered: a multiple-testing family, and the prospective model selection (which the transcript shows was made blind to results). Separately, the identification thresholds were tuned on the developer's own synthetic worlds before the freeze. That is not a protocol deviation, but it means the synthetic validation is in-sample.

## 3. Scientific representation problem (section 14)

| Kind of disagreement | Has M4 improved our ability to separate it? |
|---|---|
| Semantic | Somewhat. The mechanism library names each school's claim as an equation, which is useful. |
| Measurement | **Exposed but not resolved.** The measurement ontology names concepts, but "expected PV surpluses", "capacity" and "conflict" are mapped to proxies whose validity is never tested. M7 "fails cross-country" partly because the cross-country fiscal series is not fiscal. M4 (wages) is missing where the data are missing. M2 uses unemployment² rather than capacity. |
| Institutional | Partly. The EA monetary-union flag is a good start, but EA is still pooled as a fiscal economy. |
| Mathematical | Weakened relative to M3. The verified symbolic system is not the estimated one (C3), so the mathematical layer no longer constrains the empirical layer. |
| Behavioural | Not separated. Behavioural differences are reduced to sign bounds, and the bounds switch mechanisms off (M2, M6, M8 inert). |
| Causal | **Not separated.** The blind F worlds show forecast gain is treated as causal recovery. |
| Model closure | Exists only on paper. Accounting does not affect inflation in 13 of 24 models (C4). |
| Empirical | Separated for *prediction*: no school beats serious benchmarks unconditionally. |
| Observational equivalence | Partly. D worlds were recognised 12/16, but the detector is keyed to the developer's own transforms. |

**Theory flexibility.** M7 is the clearest case. With φ bounded at 0 and re-estimated every quarter,
the FTPL operationalisation is silent until a fiscal spike and then fits it. That makes the
hypothesis unfalsifiable in this design: any post-spike inflation confirms it, and the absence of a
spike leaves φ at 0. **Overall, the methodology currently translates disagreements into competing
statistical specifications. It does not yet resolve them.** The way forward is distinctive
implications and placebos (Milestone 5, E2 and E3).

## 4. What was found: classification (section 15)

| Reported finding | Classification |
|---|---|
| End-to-end leak-free pipeline, deterministic byte-identical reproduction, 6 economies, ALFRED, SPF guard | **Engineering accomplishment** (strong) |
| M3 fixes: Rabinowitsch saturation, nested rationals, retraction of the household claim | **Mathematical result / correction** (verified; new latent repeated-root bug) |
| "Machine-verified, accounting-consistent structural models" | **Unsupported interpretation / modelling artefact.** Verification covers an equation inventory, not the estimated model (C1–C4). |
| No structural model beats serious benchmarks unconditionally in 2020–2025 | **Predictive empirical result** (defensible; also **reproduction of established knowledge**: SPF and simple models are hard to beat) |
| M3 energy and import pass-through is the strongest mechanism | **Predictive result conditional on realised oil.** Unconditionally it is harmful. Pass-through itself is established knowledge. |
| M7 FTPL helps US expanding-window forecasts (p = 0.027) | **Predictive association in one episode.** Not causal, not mechanism-specific (placebo-robust), not significant after correction. Developer's "unresolved hypothesis" label is appropriate. |
| M2, M6, M8 add nothing | **Modelling artefact.** Coefficients are pinned by bounds. "Not tested", not "irrelevant". |
| Cross-country generalisation and LOCO | **Unresolved question.** The conditional runs leak realised inflation through the debt-implied fiscal series. |
| Synthetic worlds A–E recovered with 47–78% gains | **Modelling artefact** (the worlds match the probes). Independent blind worlds fail. |
| Discovery: no interaction survives | **Modelling artefact.** The screen has no power: the [0,1] bound caps the effect at 1/11 of an injected signal it then rejects. |
| Prospective register v1.0.0 | **Engineering accomplishment** (reproducible, intact). It has little discriminating power. |

**Strongest defensible result.** Over 2020–2025, under a frozen and reproducible protocol, none of
the 24 school-inspired structural models significantly outperforms professional forecasters or
simple time-series benchmarks for US or cross-country CPI inflation. Structural composition adds
nothing over information-matched statistical twins. That is a clean, reproducible negative result.

**Most consequential unsupported claim.** That the engine *identifies* which mechanism generated the
data, and that its models are verified accounting-consistent structures. On independent worlds it
reports non-causal proxies as recovered mechanisms (F1 8/8, F2 7/8) and calls noise a missing
mechanism (G 16/16). The symbolic checks certify equations that are never estimated. Every
"mechanism recovered", "accounting-consistent" or "verified" statement in the reports depends on
this claim.

## 5. Plain-language answers

1. **What has been learned about the economy?** Very little that is new. Simple statistical models
   and professional forecasters were as good as any school's model at forecasting 2020–2025 US and
   G7-style inflation. Knowing future oil and import prices would have helped a lot, which confirms
   that energy pass-through was a big part of the surge. A large-deficit indicator helped US
   forecasts in 2020–2022, but the same thing happens when the indicator is shifted a year, so it
   says "something big and fiscal happened before the inflation", not *how* fiscal policy worked.
2. **What has been learned about the methodology?** The pipeline is reproducible and leak-free. But
   it currently treats "improves the forecast" as "is the cause". Its symbolic checks do not reach
   the models it estimates. Its parameter bounds silently switch mechanisms off. And its discovery
   step cannot find effects as large as the noise.
3. **Did the results reproduce?** Yes, exactly. A full re-run regenerated every result file and the
   prospective register with zero differences.
4. **Did structural models beat matched statistical benchmarks?** No. With the same variables and
   information, OLS twins were as good unconditionally and 12–17% better conditionally.
5. **Which mechanisms have defensible predictive support?** Only energy and import pass-through
   (M3), and only given realised oil and import prices. Plus survey expectations as a distinct
   US forecast (testable prospectively). Nothing survives multiple-testing correction.
6. **Which findings depend on questionable measurements?** M7/FTPL (fiscal debt concept, transfers,
   placebo), all cross-country fiscal and conditional results (debt-implied surplus), M2 (unemployment
   rather than capacity), M5 (hard-coded anchoring, mis-timed MICH) and M4 cross-country (missing
   wages).
7. **Which findings are statistically unreliable?** All the significance claims. 0 of 583 survive
   Holm or BH. The DM test is over-sized by about 2–5 points with one dominant episode. The
   "effective number of economies" is descriptive. Several rankings are within Monte Carlo noise.
8. **Did the engine pass independent blind tests?** No. 58% correct recovery against a 75%
   standard, and 28% false identification against a 10% standard, fixed before the run.
9. **Can it recognise an absent mechanism?** Only when the missing process is large (8/8 high
   variance, 0/8 low variance). It also says "missing mechanism" for pure noise, so the signal is
   unreliable.
10. **Can it recognise when identification is impossible?** Partly. It flagged equivalence in 12 of
    16 D worlds, but still made 3 false identifications there, and it did not recognise
    confounding at all (F worlds).
11. **Does it manufacture discoveries?** Under confounding, yes: 15 of 16 F worlds produced a
    confident false mechanism, including FTPL. Under pure noise it does not claim a mechanism, but it
    always claims a missing one.
12. **Any genuinely novel economic knowledge?** No. The candidate novel hypothesis (FTPL-type fiscal
    valuation in 2020–2022) is not identified and fails a placebo test.
13. **Are the prospective predictions valid and reproducible?** Reproducible exactly and intact. They
    are genuinely future for 2027–2028, though some windows include already-finished or in-progress
    quarters. They cannot discriminate most models (identical forecasts outside the US). The
    conditional scenario cannot be scored. An automated append-only scorer is provided.
14. **The most consequential remaining obstacle?** Identification. With one informative episode
    and proxies that do not measure the theories' concepts, forecast tournaments cannot separate
    causes from correlates. The project needs distinctive-implication tests on better measurements.
15. **Accept, revise or reject?** **Revise.** Keep the pipeline, the reproduction discipline and the
    negative results. Withdraw or relabel the identification, verification and FTPL-support language.
    Fix the cross-country fiscal measure, register a multiple-testing family, and re-run the blind
    controls on a fresh sealed set.
16. **What should Milestone 5 do?** Make mechanism claims falsifiable. Gate the engine on independent
    blind controls, rebuild fiscal measurement with placebo tests, and test each school's
    *distinctive* implication using dated policy events, starting with fiscal policy. Kalman or
    Bayesian estimation should not be the goal: it would not fix confounding or the
    one-episode problem. Details are in `MILESTONE_5_RECOMMENDATION.md`.
