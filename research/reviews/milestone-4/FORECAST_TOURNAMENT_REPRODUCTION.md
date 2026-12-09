# Milestone 4 — Forecast Tournament Reproduction

## 1. Environment and commands

| Item | Value |
|---|---|
| Commit reproduced | `cd69ef2` (HEAD of `claude/project-thread-8ysv9b`) |
| Python / key packages | 3.14.6; numpy 2.5.5, pandas 3.1.2, scipy 1.18.1, statsmodels 0.15.0, sympy 1.14.0, z3-solver 5.5.0.0 (`research/milestone-4/.venv`) |
| Machine | macOS (Darwin 24.6), single process |
| M3 suite | `bash research/milestone-3/verify_all.sh`: **8/8 pass**, about 17 s |
| M4 fast suite | `bash research/milestone-4/verify_all.sh`: **6/6 pytest pass**, about 52 s |
| M4 full re-run | `FULL=1 bash research/milestone-4/verify_all.sh` in a clean scratch copy of `cd69ef2`: **10 min 27 s, exit 0**. It regenerated `synthetic_results`, `tournament_us_results`, `ablation_us_results`, `measurement_sensitivity_us`, `tournament_cross_country_results`, `discovery_results` and `evidence_register`, with **zero byte differences** from the committed files. |
| Prospective register | `scripts/generate_prospective.py` re-run in the scratch copy: all 84 records identical in every numeric and label field (only the timestamp and commit fields differ). |
| Failures | None. Determinism is total because the Monte Carlo seeds are fixed (`20260401 + 17·origin_index`, shared across models). |

Reproduction is complete and exact. All remaining questions are about what the numbers mean.

## 2. Headline US results (expanding window, origins 2019Q4–2025Q3, 24 origins)

| Model | 1Q RMSE | 4Q RMSE | 8Q RMSE | Note |
|---|---|---|---|---|
| T05 FTPL-inspired core | 2.348 | **2.271** | 2.283 | best unconditional 4Q |
| S06 fiscal valuation | 2.407 | 2.300 | 2.309 | |
| B07 SPF (vintage-matched) | **1.701** | 2.328 | — | information advantage at h=1 (survey taken mid-target-quarter) |
| S01 accounting core (null) | 2.616 | 2.531 | 2.501 | ≈ OLS AR(1) (2.544) |
| B03 AR(1) | 2.651 | 2.544 | 2.508 | |
| T02 conventional NK + supply | 2.724 | 2.678 | 2.742 | worse than its own OLS twin (2.614) |
| B01b Atkeson–Ohanian RW | 2.613 | 2.767 | 3.279 | |

T05 interval coverage at 4Q is 67% (80% nominal) and 75% (95% nominal). At 8Q it is 55% and 65%.
The intervals are too narrow. T05's OOS R² at 4Q is −0.33.

## 3. Conditional versus unconditional must not be ranked together

Conditional mode feeds the model **realised future** `pi_oil`, `pi_import` and
`primary_surplus_gdp`. Its RMSEs (best US 4Q about 1.7–2.1) are therefore **not forecasts**. They
are fits given part of the future. Three consequences:

1. Ranking conditional models against SPF or random-walk benchmarks, which are unconditional, is
   invalid. The developer's reports handle this correctly: the tables are kept separate, and the
   prospective stress scenario is labelled "never compared against unconditional SPF/RW".
2. The conditional gain from M3 (+14.6% LOMO) **is** the value of knowing future oil.
   Unconditionally, M3 is harmful (−11.4%). `MODEL_TOURNAMENT_RESULTS.md` calls M3 "overwhelmingly
   the strongest, most cross-country robust predictive mechanism". That sentence must carry the
   qualifier "given perfect foresight of oil and import prices", because unconditionally it does not
   hold.
3. In the **cross-country** panel the conditional fiscal input is a debt-implied primary balance that
   contains realised same-quarter CPI inflation, real growth and bond prices (DATA audit §3.2). The
   conditional cross-country fiscal results, and LOCO (which runs conditionally), therefore leak
   realised inflation. The cross-country conditional best (H08, 2.301 against S01's 2.586) cannot be
   interpreted.

## 4. Reproduction-level defects in the tournament code

1. **Stale benchmarks in the fixed regime.** In `fixed_pre2020_*`, the benchmarks are fitted at
   2019Q4 and forecast **from 2019Q4 data at every origin**. They do not update their starting
   point, so they forecast 2025 using 2019 lags. The reported "VAR(2) RMSE 3.200, unstable" result in
   that regime is an artefact of stale initial conditions, not model instability. I excluded the
   fixed regime from my multiple-testing family for this reason.
2. **Monte Carlo noise of about 0.02 RMSE.** T02 4Q is 2.678 in the tournament (n_sim 140) and 2.657
   in the discovery run (n_sim 120). Several reported ranks are separated by less than that:
   cross-country unconditional, eight models lie within 2.537–2.538.
3. **Bound-collapsed models.** T05 equals S01 pre-2020, and T07 equals T01. Cross-country, T02, H02
   and T06 are numerically identical in GBR, EA, CAN and JPN. Counting them as separate
   "competitors" inflates the apparent breadth of the tournament.
4. **ALFRED comparison.** The real-time and revised runs are scored against different targets
   (DATA audit §2), so "lower RMSE in real time" is not a valid comparison.

## 5. Cross-country (6 economies, unconditional, mean 4Q RMSE)

H01 2.501; then T05, T06, H05, S04, T02, H03 and S05 all at 2.537–2.538; S01 null 2.566. The spread
between the best structural model and the accounting null is 0.065 RMSE, about 2.5%. With six
economies that share a common 2021–2022 shock (the developer's own common-shock diagnostic), the
effective number of independent observations is small. **Nothing in the cross-country tournament
distinguishes the schools.** The developer already reports that M7 "did not generalize", and I
agree. The same caution applies to every other mechanism in the unconditional panel.

## 6. Do conditional forecasts use future information?

Yes, by design: realised oil, imports and fiscal paths. That is legitimate for a scenario exercise,
not for a forecast competition. Separately, I found **no unintended look-ahead** in the
unconditional US pipeline. Gaps are one-sided, expectations are recursive, the training window ends
at the origin, AR(1) exogenous forecasts are fitted on data up to the origin, and the leakage guard
asserts pass. The SPF h=1 benchmark has an information advantage of about half a quarter in its
favour.

## 7. Verdict

The numbers reproduce exactly. The **ranking** they imply does not survive scrutiny. Structural
models do not beat information-matched statistical twins. The FTPL edge is not distinguishable from
a simple lagged-fiscal regression or from SPF, and survives a timing placebo. The cross-country
results cannot separate the models. None of the 583 DM comparisons survives multiple-testing
correction.
