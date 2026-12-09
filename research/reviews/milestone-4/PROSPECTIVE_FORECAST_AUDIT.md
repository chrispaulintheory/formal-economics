# Milestone 4 — Prospective Forecast Register Audit (v1.0.0, commit `0210958`)

The register was **not modified**. Everything below reads it, re-generates it in a scratch copy, or
scores it into a separate ledger.

```bash
research/milestone-4/.venv/bin/python -I research/reviews/milestone-4/review_code/prospective_discrimination.py   # -> outputs/prospective_discrimination.json
research/milestone-4/.venv/bin/python -I research/reviews/milestone-4/review_code/score_prospective.py --self-test
```

## 1. Reproducibility and integrity

* **Exact reproduction.** I re-ran `scripts/generate_prospective.py` in a clean copy of `cd69ef2`.
  All 84 records match in every numeric and label field. Only `forecast_generation_utc` and the
  commit field differ.
* **Blob integrity.** The working-copy `results/prospective_forecasts.json` is byte-identical to the
  `0210958` blob (git object `7a59bbc7…`, SHA-256 `f5913c51b958729f…`). The scorer checks this
  before every run and refuses to score if it differs.
* **Provenance wording.** Every record says `repository_commit_at_generation = b350886`. But
  `generate_prospective.py` was **first committed in `0210958`**, so it did not exist at `b350886`.
  The models were frozen at `b350886`. The script that selected which six models to register was not.
* **Ordering.** The register was generated at 01:20:26 UTC (18:20 MST), after the tournament result
  files had been written (18:15–18:18 MST). However, the developer's transcript, which I read with
  Chris's permission, shows that `generate_prospective.py`, including the six US models, was written
  at 01:14:06 UTC. The first tournament output reached the agent at 01:16:54 UTC. **The model
  selection was therefore blind to the tournament results.** The only later edit added the
  ragged-edge stock carry-forward, a bug fix made before the commit. The register is genuinely
  prospective for 2027–2028.

## 2. Nowcast versus forecast, and the ragged edge

| Issue | Finding |
|---|---|
| Labels | `epistemic_timing` is assigned from `target_end_quarter` only. A US 4Q forecast labelled `GENUINE_PROSPECTIVE_FUTURE` covers 2026Q4–2027Q3, and 2026Q4 was already under way. |
| Partly-observed windows | GBR, CAN and AUS forecast from **2026Q2**. Their h=4 and h=8 windows include 2026Q3, a quarter **already finished** at registration, plus the in-progress 2026Q4. All their records are labelled `GENUINE_PROSPECTIVE_FUTURE`. |
| Unused data | October 2026 CPI (`CPIAUCSL` = 337.476) and October–November unemployment were in the raw files and were not used. The US "nowcast" of 2026Q4 ignores one of its three months. |
| Stock carry-forward | 2026Q3 debt, credit and debt-service ratios are forward-filled from 2026Q2. This is documented and harmless at h ≥ 2. |

**Recommendation.** Score each record on two windows: the registered cumulative window, and the
**genuinely future sub-window** (quarters ≥ 2027Q1). The scorer records, for every record, how many
window quarters were already under way at registration.

## 3. Can the register discriminate between models? Mostly not.

| Economy / type | Distinct forecasts among registered models | Point spread (pp) | Best chance the right model wins* |
|---|---|---|---|
| GBR, EA, CAN, JPN, unconditional | **1 of 3** (T02 = H02 = T06, bit-identical) | 0.000 | 0.50 |
| AUS, unconditional | 3 of 3 | 0.03 | 0.51 |
| US conditional stress scenario | 3 of 3 | 0.04 | 0.51 |
| US unconditional, h=4 | 6 of 6 | 1.00 (H09 against the rest) | 0.63 |
| US unconditional, h=8 | 6 of 6 | 0.97 | 0.66 |

\*P(the model whose forecast is correct has the smaller absolute error), with realised inflation
drawn from that model's own registered Gaussian: Φ(|a−b| / 2σ). A value of 0.5 means the register
carries no information about the pair.

* In **four of five non-US economies**, the three registered "competitors" are the same forecast.
  This follows from the bound collapse documented in the structural audit (C5).
* In the US, T02, H02, H03, T06 and H08 lie within 0.13pp of each other at h=4, against predictive
  SDs of about 1.1pp. Only **H09** (MICH survey expectations, about 3.0%) is distinguishable from the
  rest (about 2.0–2.1%). The best achievable discrimination is 0.66 even if one model is exactly
  right.
* The **US conditional scenario** (+60% oil for two quarters, +2pp deficit) is a hypothetical. It can
  only be scored if that path actually occurs, which is very unlikely. As registered it is
  **unscoreable**.
* All 80% intervals overlap. For example, US h=4 has a common overlap of [1.13, 3.76].

**What the register can test:** (i) survey-anchored (H09, about 3%) versus adaptive-anchored
(about 2%) expectations in the US; (ii) every model against SPF (2.80% at h=4), the Atkeson–Ohanian
random walk (3.40%) and AR(4) (2.47%); (iii) interval calibration, pooled across economies.
**What it cannot test:** M2, M6, M7 or M8, or any school against another outside the US.

## 4. Automated scoring procedure (implemented)

`review_code/score_prospective.py`:

1. Verifies the register against the `0210958` blob (git hash plus SHA-256). It refuses to score on
   any mismatch.
2. Builds realised quarterly annualised log inflation from a **named vintage file**. For the US this
   is a monthly CPIAUCSL CSV, and only complete quarters are used. Other economies use a quarterly
   CSV. It reproduces the engine's target exactly (checked against `pi_cpi` to 1.8e-13).
3. Scores only records whose **entire** window is observed in that vintage.
4. Records the error, absolute error, 80% and 95% hits, Gaussian PIT, CRPS, log score and
   benchmark errors (RW-AO, AR(4), SPF), plus the number of window quarters already under way at
   registration.
5. **Appends** one JSON line per run to `outputs/prospective_score_ledger.jsonl`, carrying the
   register hash, the vintage-file SHA-256 and a vintage label. Earlier lines are never rewritten.
6. The self-test passes: all 84 records are scorable on a synthetic complete path, and 18 US records
   on a path ending 2027Q2.

**Schedule.** Score with the **first release** (an ALFRED vintage about 45 days after each target
quarter end, matching `scheduled_evaluation_date`), and again with the latest vintage at each
anniversary. The first US h=4 score (2027Q3) is possible in mid-November 2027. The full h=8 set
(2028Q3) is possible in mid-November 2028. Pre-declare the summary now: the pooled 80% coverage and
mean CRPS per model against SPF, RW-AO and AR(4), plus the H09-versus-adaptive comparison. Do not
add new comparisons after outcomes are seen.

## 5. Verdict

The register is reproducible, intact and genuinely prospective. As a test of *competing
mechanisms* it is weak. Outside the US the "rival" forecasts are identical, and inside the US only
the expectations measure separates the models. Version 1.0.0 should be kept exactly as it is. A
v1.1 register (Milestone 5) should be designed for **discrimination**: pick model pairs whose
forecasts differ by more than one predictive SD, and register conditional scenarios only for paths
that are plausible enough to be scored.
