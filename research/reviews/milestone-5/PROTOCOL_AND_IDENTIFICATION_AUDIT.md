# Protocol and Identification Audit — Milestone 5 Independent Review

**Reviewer:** Claude · **Date:** 2026-12-08 · **Reviewed head:** `54f137f`

## 1. Commits, ancestry and chronology

| Commit | Time (MST, 2026-12-08) | Content | Verified |
|---|---|---|---|
| `4522b1b` | before 19:41 | M4 documentation-gap closure | ancestor of all M5 commits |
| `618db47` | 19:41 | v5.0.0 engine, 7-layer architecture, frozen synthetic protocol | parent `4522b1b` |
| `82dbe7d` | 19:55 | v5.1.0 protocol: Andrews Sup-Wald, Holm-aligned Layer D, seeds 2001–2012, **revised abstention scoring rule** | parent `618db47` |
| `54f137f` | 20:09 | results, empirical and structural repairs, oil LP-IV, scorer, reports | parent `82dbe7d` |

- **History.** It is linear, with no rewrites. The working tree was clean when the review began.
- **Earlier work preserved:**
  - the M4 register at `0210958` is byte-identical (SHA-256 `f5913c51…`, checked by `verify_immutable_register` and independently in `outputs/prospective_scorer_audit.json`);
  - the M4 review folder is unchanged.
- **Timing.** v5.0.0 was frozen and v5.1.0 revised **14 minutes** apart, after the v5.0.0 results had been seen. The whole milestone (freeze → revise → results) took 28 minutes of wall-clock commit time.
- **Minor reproducibility defect.** `618db47` lacks a `results/` directory, so the frozen v5.0.0 runner crashes with `FileNotFoundError` until one is created by hand.

### Reproduction

- `FULL=1 verify_all.sh` passes in a scratch clone of `54f137f`: 11 M5 pytest tests and 4 M4 tests.
- All 8 committed result JSONs regenerate **identically**, excluding timing fields.
- The v5.0.0 results regenerate identically from `618db47`.

Environment: Python 3.13.12, numpy 2.5.5, pandas 3.1.2, statsmodels 0.15.0, linearmodels 7.1, networkx 3.7, z3 5.5.0, sympy 1.14.0, dowhy 0.14, scipy 1.18.1.

**The reported numbers are reproducible. The question is what they mean.**

## 2. What changed from v5.0.0 to v5.1.0

`outputs/protocol_crossover.json` runs each engine on each seed set and rescores every run under both scoring rules. All runs used throwaway clones; the developer's files were never touched.

| Change | Effect on verdicts | Effect on reported metrics |
|---|---|---|
| Andrews Sup-Wald break test added to Layer D/F | **zero** verdicts changed (per-scenario matches identical across engines on the same seeds) | none |
| Layer D verdict made Holm-consistent | reporting only | null false discovery 7/24 → 2/24 on seeds 2001–2012 |
| **Scoring rule:** `PREDICTIVE_RELATIONSHIP_NOT_SUPPORTED` now counts as appropriate abstention, and as an acceptable outcome in intervention resolution | none; it is a rule about how verdicts are *counted* | abstention 76.9 % → 99.1 %; intervention 71.7 % → 85.0 % |
| Generators (`economies.py`) | unchanged | — |
| Thresholds (Clark–West, Holm, 1.5 % gain, IV and intervention cut-offs) | unchanged | — |
| Seeds | 1001–1012 → 2001–2012 | new draws of the **same** DGPs, same constants |

**Decisive comparison.** The v5.0.0 engine, rescored with the v5.1.0 rule, produces **exactly the same** abstention (107/108) and intervention (51/60 and 53/60) numbers as the v5.1.0 engine. The engine revision contributed nothing to these two criteria. The improvement is entirely the post-hoc change to what counts as correct.

| v5.1.0 engine on seeds 2001–2012 | Original v5.0.0 rule | Revised v5.1.0 rule |
|---|---|---|
| Appropriate abstention (≥ 85 %) | 83/108 = **76.9 % FAIL** | 107/108 = 99.1 % pass |
| Intervention resolution (≥ 85 %) | 43/60 = **71.7 % FAIL** | 51/60 = 85.0 % pass (at the bar) |
| Missing-mechanism detection (≥ 80 %) | 9/24 = 37.5 % FAIL | same |
| Null false discovery (≤ 5 %) | 2/24 = 8.3 % FAIL | same |
| CI coverage (85–99 %) | 56/66 = 84.85 % FAIL | same |
| **Frozen criteria passed** | **6 / 11** | 8 / 11 |

The developer reports "8 of 11 passed cleanly". That figure needs the revised rule, and it describes coverage of 84.85 % as "borderline" when it lies outside the frozen band.

**Is the rule change defensible?** Partly. A world with no predictive relationship is arguably one where "not supported" is a correct non-claim. But the rule was changed after the results were seen, and it was not applied to the v5.0.0 baseline in the developer's own comparison. It should have been registered as a new criterion, with the original one still reported.

### What the new seeds show

| Kind of generalisation | Tested by seeds 2001–2012? |
|---|---|
| Unseen random draws | **Yes**, and only this |
| Unseen parameter values | No: constants unchanged |
| Unseen causal structures | No: same DAGs |
| Unseen functional forms | No |
| Unseen measurement processes | No |

The sealed suite (`SEALED_BLIND_IDENTIFICATION_RESULTS.md`) tests the other four. Performance drops sharply there.

**Confidence intervals.** The developer uses Wilson intervals over runs. Runs within a scenario are correlated: same DGP, same failure mode. Scenario-cluster bootstrap intervals are 2–3 times wider. For example, sealed-suite false ID is 10.5 %: Wilson gives 8.3–13.4 % and the cluster bootstrap gives 3.8–18.5 %.

## 3. Does the engine receive the answer through its inputs? (directive capabilities 1–5)

| Input | Who supplies it | What it gives away |
|---|---|---|
| `--closed-backdoor-families SUPPLY` (A2 worlds) | the experimenter | that SUPPLY is unconfounded, i.e. the identifying assumption itself |
| `--instruments-json {"FAMILY": "z_col"}` | the experimenter | which family is causal (the instrument is keyed by the correct family) and that the instrument is valid |
| `--intervened-family FAMILY` | the experimenter | the focal family; equivalence checks are skipped |
| `--secondary-proxies-json` (G worlds) | the experimenter | an independent validation series; measurement detection relies on it entirely |
| no declaration (observational) | — | identification is impossible by construction, so "0 false ID" in observational worlds is a property of the code, not a finding |

**Consequences:**

- **Observational data:** the engine cannot identify a true effect. In M4's exposed true-causal `A_demand` worlds it gives 0 identifications.
- **IV and intervention designs:** identification is credited to whatever family the experimenter names, provided the statistics clear the thresholds.

So the developer's suite measures whether the engine **applies a supplied design correctly**. It does not measure whether the engine **discovers** a causal structure. Under that reading the developer's numbers are fair. Under the milestone's title, "Economic Identification Engine", they are not.

**Capabilities 1–5:**

1. **Detect when identification is impossible:** yes, trivially, when no design is supplied.
2. **Resist false assumptions:** **no.** 60.5 % false ID when handed one (sealed suite).
3. **Validate instruments:** relevance and weakness only. No exclusion or overidentification test, and invalid IVs pass (E03, E04, E06: 29/30 false ID).
4. **Validate interventions:** no. Imperfect compliance and selection pass as clean `do()` (F01, F02: 20/20 false ID).
5. **Choose the focal mechanism itself:** only by predictive ranking. This overrides correct declarations (I05: 10/10 incorrect abstention).

## 4. Certificates (DoWhy, NetworkX, Z3)

Script: `review_code/certificate_counterexamples.py` → `outputs/certificate_counterexamples.json`. The developer's `certify_identification` is imported unchanged.

| # | Counterexample | Truth | Certificate returned |
|---|---|---|---|
| 1 | Instrument with a direct effect Z→Y **and** a confounded instrument U→Z | not identified | `identified=True`, `iv`, **PROVEN_UNIQUE_UNDER_ASSUMPTIONS** |
| 2 | Instrument name that is **not in the graph** | not identified | `identified=True`, `iv`, PROVEN_UNIQUE |
| 3 | "Controlled intervention" on an **unobserved** treatment | not analysable | `identified=True`, `intervention_do`, PROVEN_UNIQUE |
| 4 | Multi-environment design where the environment shifts Y directly | not identified | `identified=True`, `invariance_icp`, PROVEN_UNIQUE |
| 5 | Unobserved back-door path of length 10 (beyond `cutoff=6`) | not identified | correct verdict (DoWhy catches it), but the NetworkX path search reports **0 open paths**: a latent defect masked by DoWhy |
| 6 | Two unrelated worlds | — | **byte-identical** Z3 "proof" witnesses: fixed covariances (2, 1, 2), β = 0 vs β = ½ |
| 7 | X→Y with skewed non-Gaussian errors and a declared feedback pair | direction identified (LiNGAM; skewness test recovers it 200/200) | `PROVEN_OBSERVATIONALLY_EQUIVALENT` |

**Source of cases 1–4.** In the IV branch, `identified = True` whenever `len(available_instruments) > 0`. The intervention and invariance branches set `identified = True` unconditionally. The graph is never consulted.

**The Z3 component** proves fixed textbook theorems with constant numbers. It does not check anything about the world being certified.

**"PROVEN_OBSERVATIONALLY_EQUIVALENT"** is attached to every non-identified case. That is true only within linear-Gaussian second-moment models. Under non-Gaussian errors, higher moments identify direction (case 7). The label should read "not identified by the stated graphical criteria".

**Verdict on certificates.** They restate the experimenter's assumptions in formal language. They do not verify those assumptions. The words "PROVEN" and "certificate" overstate what is being checked.

## 5. Layer-by-layer notes

| Layer | Assessment |
|---|---|
| A Measurement | Reliability is the correlation with a supplied secondary proxy. Blind to shared errors, misdating, wrong concepts and aggregation (G family 12.9 %). In the oil case it "validates" Brent with WTI (r = 0.976), i.e. two prices of the same commodity |
| B Accounting | Checks the nominal GDP identity; sound but rarely decisive |
| C Structure | See `DISCOVERY_POWER_AND_STRUCTURAL_AUDIT.md` |
| D Prediction | Clark–West with Holm across six hard-coded families, plus a 1.5 % gain bar; reasonable for prediction. **Candidate families are hard-coded from six column names**, so any mechanism outside them is invisible |
| E Identification | IV rule is reasonable for relevance; no exclusion or overidentification checks; **REFUTED without an equivalence test** (11.8 % false refutation) |
| F Discrimination | Overall verdict. Focal family = top predictive family unless a design names one (I05 failure) |
| G Evidence | Templated "what would resolve" text; see the disagreement audit |

## 6. Placebos, falsification and REFUTED

- **Lead placebo and timing ratio** failed to flag a persistent confounder (C02: p ≈ 0.40, ratio 0.65 against a 0.75 cut-off) or a sign-flipping confounder (C05). These placebos detect only confounders that are timed to lead the treatment.
- **REFUTED** ("2SLS p ≥ 0.10 and AR p ≥ 0.10") confuses absence of evidence with evidence of absence. Example from E07: F = 114, true β = 0.079, β̂ = 0.132, verdict REFUTED. A defensible REFUTED requires an equivalence test (TOST) against a declared smallest effect of interest, or a CI that excludes it.
- **Intervention REFUTED** compares observational and interventional slopes. When the effect is state-dependent, it reports "observational confounding" in a world without any (F06).

## 7. Reproduce

```bash
cd /Volumes/projects/formal_economics
python3 -I research/reviews/milestone-5/review_code/protocol_crossover.py
research/milestone-5/.venv/bin/python research/reviews/milestone-5/review_code/certificate_counterexamples.py
```
