# Milestone 5 Independent Review — The Economic Identification Engine

**Reviewer:** Claude (independent reviewer) · **Date:** 2026-12-08 · **Reviewed:** commits `618db47`, `82dbe7d`, `54f137f` (Gemini Neon) · **Developer implementation and reports:** not modified · **Engine:** not tuned · **Hidden ground truth:** not disclosed to the developer

## Verdict: **REVISE**

Milestone 5 makes real engineering progress and reproduces exactly. Its central scientific claim, a validated *identification engine*, does not survive independent testing:

- On a fresh sealed blind suite of 800 runs, the frozen engine fails **7 of 11** of its own pre-registered criteria.
- Its reported passes on its own suite depend on a scoring rule changed after the results were seen.
- Its causal verdicts are set by assumptions the experimenter supplies, and it does not test them.

**What it can do is narrower:** it applies a valid design correctly and abstains when given nothing. It should not be rejected, because the foundations are sound and honestly documented in places. But the identification claims need to be restated, and four specific defects fixed. The reports must stop describing restated assumptions as "proven" certificates.

## Reports

| Report | Topic |
|---|---|
| [PROTOCOL_AND_IDENTIFICATION_AUDIT.md](PROTOCOL_AND_IDENTIFICATION_AUDIT.md) | commits, reproduction, the v5.0.0 → v5.1.0 change, answer-leakage, certificates, layers, placebos |
| [SEALED_BLIND_IDENTIFICATION_RESULTS.md](SEALED_BLIND_IDENTIFICATION_RESULTS.md) | 60-scenario, 800-run sealed suite and information regimes |
| [DISCOVERY_POWER_AND_STRUCTURAL_AUDIT.md](DISCOVERY_POWER_AND_STRUCTURAL_AUDIT.md) | discovery power and FDR under misspecification; compiler and solver counterexamples |
| [EMPIRICAL_MEASUREMENT_AND_OIL_IV_AUDIT.md](EMPIRICAL_MEASUREMENT_AND_OIL_IV_AUDIT.md) | oil LP-IV reproduction, AR sets, instrument codings, literature; measurement repairs |
| [ECONOMIC_DISAGREEMENT_AND_EXPERIMENT_DESIGN_AUDIT.md](ECONOMIC_DISAGREEMENT_AND_EXPERIMENT_DESIGN_AUDIT.md) | adversarial claim pairs; experiment-design capability |
| [PROSPECTIVE_FORECAST_SCORER_AUDIT.md](PROSPECTIVE_FORECAST_SCORER_AUDIT.md) | register integrity; synthetic release sequences |
| [MILESTONE_6_RECOMMENDATION.md](MILESTONE_6_RECOMMENDATION.md) | fiscal event-study evaluation; recommended M6 program |

## Answers to the nineteen questions (directive §22)

**1. What has genuinely improved since Milestone 4?**

- **Prediction versus causation.** The engine now keeps the two apart: it never promotes a predictive relationship to a causal one without a design. In M4's exposed worlds, non-causal proxies were declared mechanisms 8/8 and 7/8; in M5 there are 0 such observational false identifications.
- **White-noise false alarms are gone.** The M4 failure (16/16) is now 0–3 %.
- **The compiler** has real dimensional algebra, Z3 denominator checks and correct counting of distinct roots.
- **Measurement repairs** are sound: debt held by the public, separated transfers, the fixed-regime benchmark bug and recursive SPF SDs.
- **The prospective scorer** preserves the register and verifies its integrity.
- **Reporting is honest in places**, for example the fiscal non-result and the cross-country measurement inadequacy.
- **Everything reproduces.**

**2. Did the reported results independently reproduce?**

Yes, exactly:

- `FULL=1 verify_all.sh` passes;
- all 8 result JSONs regenerate identically, excluding timing;
- v5.0.0 regenerates from `618db47`;
- the oil IRFs match to 4 decimals.

Minor: `618db47` needs a hand-made `results/` directory to run.

**3. Did the engine pass fresh sealed blind validation?**

**No.** It passed 4 of 11 frozen criteria and failed 7: true identification, false identification, equivalence detection, missing mechanisms, null false discovery, measurement detection and intervention resolution. It also fails the reviewer-added false-refutation bar.

**4. What were its false identification and incorrect abstention rates?**

| Rate | Result |
|---|---|
| False identification, lenient | **10.5 %** (59/560; cluster CI 3.8–18.5 %) |
| False identification, strict | **26.1 %** (146/560) |
| False identification when handed a false assumption | **60.5 %** |
| Share of "identified" verdicts that are wrong | **45.8 %** |
| Incorrect abstention | **12.9 %** (31/240) |
| False refutation | **11.8 %** (53/450) |

**5. Can it identify unfamiliar causal structures?**

Only when it is handed a valid instrument or a clean intervention for the right mechanism. Then it performs well (9–10/10 across convex, GARCH, distributed-lag, mediated and capacity-utilisation worlds). It cannot find a structure itself:

- it reports only one mechanism when two are present;
- it overrides a correct declaration with its predictive ranking (I05, 0/10);
- it misattributes spillovers (F03).

**6. Can it distinguish prediction from causation?**

In the direction that matters most, yes: it does not call a predictor a cause in observational data. But that holds because observational identification is impossible by construction without a declaration. When a declaration is supplied, a predictor driven by a confounder is called causal (C02 10/10, C05 10/10 with the wrong sign).

**7. Can it recognise when causal identification is impossible?**

Yes when there is no design (150/150). **No** when the design is invalid but supplied: invalid instruments in E03, E04 and E06 (29/30 false ID), imperfect interventions in F01 and F02 (20/20 false ID), and false backdoor claims. Equivalence detection is 55 %.

**8. Does it receive information that effectively supplies the correct answer?**

Yes. Instruments are keyed by the correct causal family, the intervened family is named, closed-backdoor families are declared, and G worlds carry an independent validation proxy. The developer's suite therefore tests whether the engine applies a supplied answer correctly, not whether it identifies one.

**9. Does it overstate what instruments or interventions establish?**

Yes:

- **Certificates.** These set `identified = True` for any supplied instrument, even one that is not in the graph or has a direct effect, and for any intervention, even on an unobserved node. They then label the result "PROVEN_UNIQUE".
- **Z3 witnesses.** These are constant canned theorems.
- **The oil case study.** It claims IV "eliminates demand-boom bias" when OLS lies inside every IV CI.

**10. Does it confuse insignificant effects with zero effects?**

Yes, systematically:

- the REFUTED rule has no equivalence test (E07: F = 114, β̂ = 0.13, true 0.079 → REFUTED);
- IR3 small effects are refuted 6/10 under both a valid IV and a valid intervention;
- in the oil study, core CPI is called "= 0" and the INDPRO "negative control passes" on CIs spanning roughly [−0.4, 2.1].

**11. Can it detect missing mechanisms?**

Weakly: 40 % on the sealed suite, against a bar of 80 %. It catches breaks (9/10) but not smooth hidden factors (0/10) or thresholds (3/10). Its null false-alarm rate is good (3.3 %).

**12. Does the discovery procedure have useful power at realistic effect sizes?**

No:

- **Power.** At the empirical sample size (T = 100), power at k = 0.75σ is 41 %. With a one-quarter timing error it falls to 26 %; with a smooth instead of kinked form, to 22 %.
- **FDR.** It is 17–29 % when a true interaction exists, against a 10 % target.
- **Power gate.** The developer's own power gate **failed** (`power_gate_passed=false`). The empirical screen was run anyway, from another script, and its null result is described as informative. It is not.

**13. Are the structural verification improvements sound?**

The algebraic ones are. The dynamic ones are not:

- the "exact symbolic Jacobian" is a hard-coded matrix, so an explosive inflation equation passes with the same spectral radius (0.8122);
- the verified equations contain no interest-rate demand channel;
- one pole case (1/(x−1) = 1/(x−1), x = 1) is accepted as a solution.

**14. Is the oil-supply case study causally credible?**

**For headline CPI at one to two quarters, yes.** The estimate is about 0.3–0.4 % per +10 % oil, survives every coding and sample tested, and has an AR set excluding zero. That matches Känzig (2021). **For everything else, no:**

- the instrument is judgment-weighted and selected with knowledge of prices;
- it includes a US domestic hurricane and miscodes COVID;
- F is about 10 at full sample and 4–6 under reasonable alternatives;
- the h = 4 effect is fragile;
- the core CPI "zero" and the INDPRO "negative control" are uninformative.

**15. Has the project discovered any new economic knowledge?**

**No.** The oil result confirms a known magnitude with a weaker instrument than the literature already uses. The fiscal and discovery results are non-results with low power. That is honest, but it is not knowledge.

**16. Can the engine design experiments that resolve economic disagreements?**

**No.** All 1,124 recommendations in 800 sealed dossiers are templates (15 distinct strings). None names an observation that separates the structures actually competing. The disagreement comparator is byte-equality on 8 fields and was right on 1 of 5 adversarial pairs.

**17. What is the most consequential remaining obstacle?**

The engine **cannot test the identifying assumptions it is given, and cannot propose evidence that would discriminate between competing explanations.** Its conclusions are only as good as the experimenter's inputs, and it turns thin evidence into "refuted".

**18. Should Milestone 5 be accepted, revised, or rejected?**

**Revise.** Required before acceptance:

- **(a)** Report the v5.1.0 results under the **original** frozen rule alongside the revised one: 6/11, not 8/11.
- **(b)** Rename the certificate outputs to "identified *if* the stated assumptions hold". Drop "PROVEN" for IV and intervention, and drop "PROVEN_OBSERVATIONALLY_EQUIVALENT" outside the linear-Gaussian scope.
- **(c)** Replace REFUTED with an equivalence-test rule.
- **(d)** Correct the oil-study claims about OLS bias, the core CPI zero and the INDPRO control; report AR sets and the coding sensitivity.
- **(e)** Disclose the failed power gate.
- **(f)** Fix the scorer label bug and add idempotence before 2027-02-14.
- **(g)** Fix the hand-coded stability check.

None of these needs new architecture.

**19. What specific experiment should Milestone 6 undertake?**

Build and blind-validate **assumption-testing and discriminating-design capability**, then apply it to oil supply versus global demand, with Känzig's high-frequency OPEC surprises as a held-out benchmark and predictions registered in advance. Success and failure criteria are in `MILESTONE_6_RECOMMENDATION.md`.

The proposed fiscal event study cannot separate FTPL from capacity constraints as specified:

- backed versus unbacked news cannot be classified independently of bond prices;
- CBO projections are not private expectations;
- the event count gives low power.

If fiscal work proceeds at all, it should begin with a one-day yield and breakeven **relevance** test around CBO releases.

## Artifacts

| Path | Content |
|---|---|
| `blind_suite/generate_sealed_suite.py`, `ground_truth.json`, `sealed_manifest.json`, `PREREGISTRATION.md` | sealed generator, hidden truth and pre-registration, committed in `b471db9` **before** any engine run |
| `blind_suite/run_sealed_suite.py`, `score_sealed_suite.py` | runner (frozen CLI, hash-checked) and scorer |
| `review_code/protocol_crossover.py` | v5.0.0 / v5.1.0 × seeds × scoring-rule crossover |
| `review_code/certificate_counterexamples.py` | 7 certificate counterexamples |
| `review_code/discovery_power_audit.py` | discovery power under misspecification |
| `review_code/structural_audit.py` | compiler and solver adversarial cases |
| `review_code/oil_iv_audit.py` | oil LP-IV reproduction, AR sets, robustness |
| `review_code/disagreement_audit.py` | adversarial estimand pairs |
| `review_code/prospective_scorer_audit.py` | synthetic release sequences, idempotence, tamper test |
| `outputs/*.json` | machine-readable results for each script. Per-run engine dossiers (`outputs/blind_verdicts/`) and sealed CSVs are git-ignored; regenerate them as below |

## Verification commands

```bash
cd /Volumes/projects/formal_economics
P=research/milestone-5/.venv/bin/python
$P -I research/reviews/milestone-5/blind_suite/generate_sealed_suite.py
$P -I research/reviews/milestone-5/blind_suite/run_sealed_suite.py          # ~25 min
$P -I research/reviews/milestone-5/blind_suite/score_sealed_suite.py
python3 -I research/reviews/milestone-5/review_code/protocol_crossover.py   # runs Gemini's suite 4x in temp clones
for s in certificate_counterexamples discovery_power_audit structural_audit oil_iv_audit disagreement_audit prospective_scorer_audit; do
  $P research/reviews/milestone-5/review_code/$s.py
done
```
