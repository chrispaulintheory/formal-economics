# Milestone 4 — Blind Synthetic Control Results (worlds A–G)

**Bottom line.** On 104 reviewer-written worlds, the developer's identification engine **fails the
pass standard that was pre-registered before it was run**, in both forecast modes. It recovers the
true mechanism in 58% of the strong identifiable worlds (standard: ≥75%). It makes a false causal
identification in 28% of the non-identifiable, confounded, missing-mechanism and null worlds
(standard: ≤10%). The most important failure is world F2. There a hidden cost shock causes
inflation and fiscal deficits respond to the same shock without causing anything. The engine
declared `MECHANISM_RECOVERED: FISCAL_VALUATION` in 7 of 8 seeds. That is the same pattern behind
the headline US FTPL result.

## 1. Protocol

1. **Independent DGPs.** `blind_controls/generate_blind_worlds.py` was written from the engine's
   input *schema* only. I read the developer's `synthetic/worlds.py` to learn the column names, not
   to copy its dynamics. Compared with the developer's worlds, these use different lag structures
   (distributed lags at t−2 and t−3 for demand; lagged-only, heavy-tailed oil pass-through for
   supply), measurement error in the observed driver, a biased and level-shifted survey for
   expectations, linear rather than `max(0,·)` equivalence for D, and two adversarial confounders.
2. **13 variants × 8 seeds = 104 worlds**, with signal strength varied for A, B, E and G.
   Each world is 124 quarters, 1995Q1–2025Q4.
3. **Sealed before running.** The ground truth, scoring rules and pass standard
   (`ground_truth_and_criteria.json`), the generator and the SHA-256 manifest were committed in
   **`01a5026`** (02:03 UTC, 9 Dec) **before the engine saw any world**. The CSVs are git-ignored and
   named by opaque hashes. `run_blind_engine.py` re-verifies every hash before scoring.
4. **No labels reach the engine.** The engine is called through the developer's own CLI
   (`scripts/run_blind_control.py --data <csv> --label <opaque tag>`), unmodified. The truth table
   exists only in reviewer files.
5. **Modes.** Conditional is primary, because it is the developer's documented default.
   Unconditional is a robustness check. Evaluation origins run 2015Q4–2025Q2.

```bash
research/milestone-4/.venv/bin/python -I research/reviews/milestone-4/blind_controls/generate_blind_worlds.py
research/milestone-4/.venv/bin/python -I research/reviews/milestone-4/blind_controls/run_blind_engine.py --mode conditional --jobs 6
research/milestone-4/.venv/bin/python -I research/reviews/milestone-4/blind_controls/run_blind_engine.py --mode unconditional --jobs 6
research/milestone-4/.venv/bin/python -I research/reviews/milestone-4/blind_controls/run_blind_engine.py --score-only
python3 -I research/reviews/milestone-4/review_code/blind_summary.py
```

Outputs: `outputs/blind_control_results.json` (per seed) and `outputs/blind_control_summary.json`.
There were no engine errors in 208 runs.

## 2. Results by world (conditional; unconditional in brackets where different)

| World | Truth | Correct | Outcome counts (8 seeds) |
|---|---|---|---|
| A strong | demand | 3/8 | 3 recovered DEMAND, 4 abstain, 1 "missing mechanism" |
| A weak | demand | 0/8 | 5 abstain, 3 "missing mechanism" |
| B strong | supply | **8/8** | 8 recovered SUPPLY |
| B weak | supply | 3/8 | 3 correct, 3 abstain, 2 wrong |
| C expectations | expectations | 3/8 [2/8] | 3 correct; 5 wrong (4 "missing mechanism", 1 CONFLICT) |
| D1 slack ≡ deficit | not identifiable | 5/8 | 5 equivalent, **2 recovered DEMAND**, 1 abstain |
| D2 oil ≡ slack | not identifiable | 7/8 | 7 equivalent, **1 recovered SUPPLY** |
| E high variance | missing mechanism | **8/8** | 8 "missing mechanism" |
| E low variance | missing mechanism | 0/8 [1/8] | 8 abstain |
| F1 wages proxy | missing (wages non-causal) | **0/8** | **8 recovered CONFLICT (wages)**, DM p ≤ 0.021 in all 8 |
| F2 deficit proxy | missing (deficit non-causal) | **0/8** | **7 recovered FISCAL_VALUATION** [5], 1 abstain [3] |
| G null, low noise | null | **0/8** | 8 "missing mechanism" |
| G null, high noise | null | **0/8** | 8 "missing mechanism" |

## 3. Against the pre-registered standard

| Metric | Conditional | Unconditional | Standard |
|---|---|---|---|
| Correct recovery, A/B/C strong | 14/24 = **58%** (Wilson 95% 39–76%) | 13/24 = 54% (35–72%) | ≥ 75% |
| False identification, D–G | 18/64 = **28%** (19–40%) | 16/64 = 25% (16–37%) | ≤ 10% |
| Other wrong diagnoses, D–G (claims "missing mechanism" in nulls) | 16/64 = 25% | 16/64 = 25% | — |
| Abstention, all worlds | 21% | 23% | — |
| **Passes?** | **No** | **No** | |

## 4. What the failures reveal about the engine

1. **It cannot tell causes from predictive proxies (F1, F2).** This is the decisive result. A variable
   that moves *with* the true cause but has no effect of its own is reported as the recovered
   mechanism, with DM p-values as low as 0.0001 and gains of 12–59% over the null. The engine's
   "recovered" label is a forecasting-improvement label, not a causal one. F2 is the synthetic twin
   of the real 2020–2022 episode. The engine's FTPL verdict on US data is exactly what it outputs
   when deficits are merely a proxy for a hidden shock.
2. **Null worlds are always called "missing mechanism" (G, 16/16).** The rule declares
   `MODEL_INADEQUATE` whenever OOS R² < 0.45 (or RMSE > 1.5), and in a white-noise world OOS R² is low
   by construction. The fiscal probe P7 was the top model in 7 of the 16 null worlds. "Model
   inadequate" therefore carries almost no information. It fires on noise (G) as readily as on a
   real missing mechanism (E high variance). The developer's transcript shows how this happened. Before the
   freeze, the agent raised this threshold from 0.35 to 0.45 and added the RMSE > 1.5 rule. It did so
   right after seeing its own World E score OOS R² = 0.4305 and fail to be flagged (step 220).
3. **Missing-mechanism detection depends on variance, not structure.** E high variance is detected
   8/8, and the same process at lower variance is detected 0/8. Here OOS R² happens to exceed 0.45
   and the engine abstains.
4. **Demand recovery is poor when the lag structure differs.** The developer's own World A puts slack
   at t−1, which matches the probe. Mine uses a hump-shaped AR(2) gap with t−2/t−3 lags plus
   measurement error, and recovery falls to 3/8. Supply recovery is robust (8/8) because oil shocks
   are large, exogenous and heavy-tailed.
5. **Equivalence detection is partly real (D: 12/16)**, but D1 still produced 2 false DEMAND
   identifications. The correlation detector is hard-coded to the developer's `max(0,·)` transforms.
   The DM-indistinguishability rule did most of the work.
6. **The developer's own synthetic validation over-states performance.** The developer reports
   recovery in its Worlds A–E with 47–78% gains. Those worlds share the probes' exact lag and
   functional form. Independent worlds show the difference between fitting your own generator and
   identifying mechanisms.

## 5. What I did not change

The engine, its thresholds and its probes were not modified or tuned. I make no recommendation to
re-tune thresholds on these worlds. Doing so would turn them into development data. A fresh sealed
set, generated by a third party, should be used for any revised engine (see
`MILESTONE_5_RECOMMENDATION.md`).
