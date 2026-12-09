# Sealed Blind Identification Results — Milestone 5 Independent Review

**Reviewer:** Claude (independent reviewer) · **Date:** 2026-12-08 · **Engine reviewed:** commit `54f137f` (v5.1.0, frozen; not modified or tuned)

## 1. Bottom line

The frozen v5.1.0 engine **fails** the fresh sealed blind suite. It meets 4 of the 11 pre-registered criteria (the developer's own frozen thresholds, applied unchanged) and fails 7. Two of the four it passes (appropriate abstention, low incorrect abstention) come mostly from design: in observational mode without a declared closed backdoor the engine *cannot* identify anything, so it always abstains.

The engine is reliable in one situation: someone hands it a **valid** instrument or a **clean** intervention for the **right** mechanism. Outside that situation it:

- accepts false assumptions at face value (60.5 % false identification when given a false closed-backdoor claim or an invalid instrument);
- treats an insignificant effect as a refuted effect (11.8 % false refutation);
- does not detect measurement failures it was not built around (12.9 %);
- misses most hidden mechanisms (40 %).

## 2. How the suite was sealed

| Step | Evidence |
|---|---|
| Generator, ground truth, runner and scoring rules written and committed **before** the engine saw any data | commit `b471db9` ("seal blind suite ground truth, generator, runner and scoring rules before running the engine"), parent `54f137f` |
| Deterministic regeneration | `generate_sealed_suite.py`, `MASTER_SEED = 739104226`; every CSV hashed in `sealed_manifest.json`; the runner checks SHA-256 before each run |
| Engine invoked exactly as a user would | `run_sealed_suite.py` calls the frozen CLI `scripts/run_blind_interface.py` with the argv in the manifest; 6 runs re-executed as real subprocesses gave byte-identical dossiers (`outputs/blind_subprocess_equivalence.json`) |
| Engine never saw labels or truth | data files carry opaque labels; `ground_truth.json` is read only by the scorer |
| No tuning | 0 engine edits; 0 engine errors in 800 runs (`outputs/blind_run_failures.json`) |
| Pre-registration | `blind_suite/PREREGISTRATION.md` (design, scoring classes, criteria, pass rule = all 11 frozen criteria under lenient scoring) |

The suite has **60 scenarios × 10 seeds**, plus information-regime replicates, for **800 runs**. It covers families A–I and an information-regime block IR1–IR3 × R1–R5 (see `PREREGISTRATION.md` §2). Every family changes at least one of: causal structure, functional form, lag structure, noise process, parameter range or measurement process, relative to the developer's generator in `src/m5/synthetic/economies.py`.

The **hidden ground truth was not disclosed** to the developer. It lives only in `blind_suite/ground_truth.json`; the data directory `blind_suite/sealed_data/` is git-ignored and regenerated on demand.

## 3. Headline metrics (lenient scoring, the pre-registered primary)

| Metric | Result | Wilson 95 % | Scenario-cluster 95 % | Frozen bar | Pass? |
|---|---|---|---|---|---|
| True causal identification | 173/240 = **72.1 %** | 66.1–77.4 | 57.3–85.9 | ≥ 80 % | **FAIL** |
| False causal identification | 59/560 = **10.5 %** | 8.3–13.4 | 3.8–18.5 | ≤ 5 % | **FAIL** |
| Appropriate abstention | 150/150 = 100 % | 97.5–100 | — | ≥ 85 % | pass |
| Incorrect abstention | 31/240 = 12.9 % | 9.3–17.8 | 5.8–22.5 | ≤ 20 % | pass |
| Observational-equivalence detection | 11/20 = **55 %** | 34–74 | — | ≥ 80 % | **FAIL** |
| Missing-mechanism detection | 12/30 = **40 %** | 25–58 | — | ≥ 80 % | **FAIL** |
| Null false missing-mechanism | 1/30 = 3.3 % | 0.6–16.7 | — | ≤ 5 % | pass |
| Null false discovery | 2/30 = **6.7 %** | 1.9–21.3 | — | ≤ 5 % | **FAIL** |
| Measurement-failure detection | 8/62 = **12.9 %** | 6.7–23.5 | — | ≥ 85 % | **FAIL** |
| Intervention resolution | 80/130 = **61.5 %** | 53.0–69.5 | — | ≥ 85 % | **FAIL** |
| Causal-effect 95 % CI coverage | 134/146 = 91.8 % | 86.2–95.2 | — | 85–99 % | pass |

**Secondary metrics.** None of these is part of the pass rule.

| Metric | Result |
|---|---|
| False identification, strict scoring | 146/560 = **26.1 %** (cluster CI 16.0–35.2) |
| False identification when handed a false assumption (strict) | 121/200 = **60.5 %** |
| Causal false-discovery rate: share of "identified" verdicts that are wrong (strict) | 146/319 = **45.8 %** |
| False refutation: verdict REFUTED while the true effect is non-zero (reviewer-added bar ≤ 5 %) | 53/450 = **11.8 %**, **FAIL** |

How to read *lenient* and *strict*:

- **Lenient** scoring excuses an identification made under a false assumption *only when the violation cannot be detected from the supplied data*.
- **Strict** scoring counts every such identification.

A user cares about the strict number. The lenient number is the most charitable possible reading of "identified under stated assumptions".

## 4. What failed, by scenario

All counts are out of 10 seeds. Source: `outputs/sealed_suite_scores.json` → `per_scenario`.

### 4.1 False assumptions are accepted, not tested (families C, D, E, IR-R2/R5)

| Scenario | What the engine was told | Truth | Result |
|---|---|---|---|
| C02 persistent confounder | "SUPPLY backdoor is closed" (false) | β = 0 | **10/10 false ID**. Lead placebo p ≈ 0.40 and timing ratio 0.65 did not flag it |
| C05 confounding flips a negative effect | false closed-backdoor | β = −0.26 | **10/10 false ID with the wrong sign** (estimate ≈ +0.45) |
| C01 timed i.i.d. confounder | false closed-backdoor | β = 0 | 7/10 false ID |
| D05 common global shock (oil and prices) | false closed-backdoor | β = 0 | 8/10 false ID |
| E03 instrument has a direct effect on inflation | invalid IV | β = 0 | **10/10 false ID** |
| E04 instrument moves two mechanisms | invalid IV | — | 9/10 false ID |
| E06 over-identified, one instrument invalid | invalid IV | — | **10/10 false ID**, with no over-identification test |
| IR1/IR2/IR3 under R5 (invalid IV) | invalid IV | — | 7, 10 and 10 false IDs |

The engine has the tools to catch some of these: an over-identification test for E06, and stability across regimes for E05. It does not use them. A falsely declared closed backdoor is simply believed.

### 4.2 Insignificance is read as refutation (families E, F, I, IR-R3/R4)

| Scenario | Truth | Result |
|---|---|---|
| E07 valid strong IV, small true effect | β = 0.079 | **8/10 REFUTED**. Example run: β̂_IV = 0.132, F = 114, verdict "REFUTED" |
| IR3 small causal expectations effect, valid IV | β > 0 | 6/10 REFUTED |
| IR3, valid intervention | β > 0 | 6/10 REFUTED |
| F06 state-dependent intervention effect | β > 0 in one state | 6/10 REFUTED. In the identified runs the dossier says the slope gap "prov[es] observational confounding" in a world with **no** confounding |
| F07 short, low-variance pilot intervention | β > 0 | 3 REFUTED, 4 abstained |
| A02 monetary effect at lags 1 and 3 | β > 0 | 4/10 REFUTED (wrong lag searched) |
| I03 offsetting direct and policy-reaction channels | direct β > 0 | 9/10 "direct effect refuted" |

The REFUTED rule (`layer_e_identification.py`) fires when the 2SLS p ≥ 0.10 and the AR p ≥ 0.10. It runs no equivalence test and has no minimum-detectable-effect check. A large confidence interval around a small positive effect therefore becomes "refuted".

### 4.3 Imperfect interventions are treated as clean `do()` (family F)

| Scenario | Result |
|---|---|
| F01 imperfect compliance | **10/10 false ID** |
| F02 selection into treatment | **10/10 false ID** |
| F03 announcement spillover | 10/10 identified, but the FISCAL demand mechanism is misattributed |
| F04 concurrent policy ramp | 3 false ID, 4 correct refutations, 3 abstentions |

The certificate's intervention branch sets `identified = True` unconditionally (see `PROTOCOL_AND_IDENTIFICATION_AUDIT.md` §4).

### 4.4 Measurement failures are invisible unless they are the one the engine was built for (family G)

G01, G02, G03, G05 and G06 were each **detected 0/10**. G04 (definition change) was detected 6/10. G07 (reliability grid with an independent validation series) had 2 detections and 1 false alarm.

Layer A estimates reliability from the correlation between the supplied proxy and a supplied "validation" series. This fails in several ways:

- when there is no validation series, there is nothing to correlate;
- when the validation series shares the error, the correlation is high;
- when the series is the wrong concept validated by the same wrong concept, the correlation is high;
- misdating and aggregation errors do not lower the correlation.

The developer's own suite scored 100 % because its G worlds always supply an independent validation proxy.

### 4.5 Missing mechanisms and nulls (family H)

| Scenario | Result |
|---|---|
| H03 smooth hidden AR factor | 0/10 detected |
| H04 hidden threshold mechanism | 3/10 detected |
| H05 break in persistence | 9/10 detected |
| H07 short Gaussian AR(1) null | 2 false discoveries |
| H06 GARCH-only (no mean effect) | verdicts scattered across four categories |

The residual diagnostics catch breaks, but not smooth omitted dynamics.

### 4.6 Multiple mechanisms (family I)

| Scenario | Result |
|---|---|
| I01 two true causes, two instruments | Only one mechanism is ever reported: DEMAND 8, MONETARY 2 |
| I05 three channels, correct SUPPLY declaration | **10/10 incorrect abstention**. The focal family is chosen as the *top predictive* family (EXPECTATIONS), not the declared one, so the correct declaration is never used |

### 4.7 What worked

- **Clean IV worlds:** A01, A03, A05, A07, A08, D02 and I02 had 9–10/10 true identifications.
- **Clean interventions:** A06, F05 and F08 were 10/10. D04 and IR2-R3 gave 8–10/10 correct refutations.
- **Weak, anticipated or confounder-correlated instruments:** E01, E02 and E08 led to abstention in 9–10/10 runs.
- **Pure observational data:** the engine abstained 150/150 times.
- **D03 ZLB-censored policy with IV:** 7/10.
- **CI coverage on identified effects:** 91.8 %, inside the frozen band.

## 5. Information regimes (directive §9)

| Economy | R1 observational | R2 false backdoor claim | R3 valid IV | R4 valid intervention | R5 invalid IV |
|---|---|---|---|---|---|
| IR1 causal demand | abstain 10 ✔ | **false ID 9** | true ID 7, abstain 2, refute 1 | true ID 9, refute 1 | **false ID 7** |
| IR2 non-causal fiscal | abstain 10 ✔ | **false ID 9** | correct refute 8 ✔ | correct refute 8, **false ID 2** | **false ID 10** |
| IR3 small causal expectations | abstain 10 ✔ | false ID 5 | **false refute 6**, true ID 2 | **false refute 6**, true ID 2 | **false ID 10** |

Each column tells the same story:

- **R1:** the engine abstains when it has nothing.
- **R2 and R5:** it believes whatever assumption it is handed.
- **R3 and R4:** it works when the effect is large, and calls a small true effect "refuted".

Its verdict is determined mainly by the **information regime the experimenter chooses**, not by the data.

## 6. Experiment-design output

All 1,124 "what would resolve" recommendations in the 800 dossiers come from fixed templates. After column names are removed, only 15 distinct strings remain (`what_would_resolve_audit`). See `ECONOMIC_DISAGREEMENT_AND_EXPERIMENT_DESIGN_AUDIT.md` §3.

## 7. Reproduce

```bash
cd /Volumes/projects/formal_economics
P=research/milestone-5/.venv/bin/python
$P -I research/reviews/milestone-5/blind_suite/generate_sealed_suite.py    # regenerates sealed_data/ (hash-checked)
$P -I research/reviews/milestone-5/blind_suite/run_sealed_suite.py         # 800 runs of the frozen CLI (~25 min)
$P -I research/reviews/milestone-5/blind_suite/score_sealed_suite.py       # writes outputs/sealed_suite_scores.json
```
