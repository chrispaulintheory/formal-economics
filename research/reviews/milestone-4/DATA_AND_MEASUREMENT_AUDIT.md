# Milestone 4 — Data and Measurement Audit

Independent review of commit `cd69ef2` (branch `claude/project-thread-8ysv9b`). Nothing under
`research/milestone-4/` was modified. Every number below is produced by scripts in
`research/reviews/milestone-4/review_code/`, and the outputs are in `outputs/`.

```bash
research/milestone-4/.venv/bin/python -I research/reviews/milestone-4/review_code/data_audit.py
```

## 1. Provenance and reproducibility

| Check | Result |
|---|---|
| Raw data fetch | `data_manifest.json` records 2026-12-09 00:57:54 UTC (17:57 MST on 8 Dec). That is after the M3 revision commit `ec0a886` (17:47) and before the protocol freeze `b350886` (18:12). |
| Processed panels regenerate byte-for-byte | **Yes.** `verify_all.sh` re-runs `prepare_data.py`, and `git status` stayed clean afterwards. A FULL=1 run in a scratch copy regenerated every result file with zero diffs. |
| US CPI construction | Reconstructed independently from `CPIAUCSL.csv` as quarterly averages and 400·Δlog. Maximum absolute difference from `pi_cpi`: 1.8e-13. |
| Ragged edge | The final US quarter (2026Q3) requires three monthly observations, and this rule is enforced. Debt, credit, debt-implied surplus and SFA are NaN at 2026Q3. `generate_prospective.py` forward-fills them by one quarter, and the script documents this. October 2026 CPI (337.476) and October–November unemployment were in the raw files and were **not used**: the "nowcast" for 2026Q4 ignores a month of CPI that was already released. |

## 2. Look-ahead checks

* **Adaptive expectations.** `pi_exp_adaptive` is causal. A `.shift(-1)` line exists, but it is
  overwritten immediately by a forward recursion that uses only data up to t. The recursion is
  `0.60·pe + 0.15·pi_t + 0.25·target`. The estimator then regresses `pi_t` on `pe_{t-1}`. As a
  result, the "anchoring" in every model is partly a hard-coded shrinkage toward 2%, which the data
  construction imposes rather than the model estimating it (see the structural audit, C6).
* **Gaps.** `u_gap`, `cap_util_gap` and `labor_share_gap` use trailing rolling medians, and the
  Hamilton gap is one-sided. No look-ahead was found.
* **Cross-country SA CPI** uses a trailing expanding median by calendar quarter, which is causal.
* **SPF benchmark timing.** Origin t is always matched to survey t+1 (`survey − origin = 1` for every
  row). So the h=1 SPF "forecast" is a mid-quarter **nowcast** of quarter t+1. The survey is taken
  about six weeks into that quarter, often with its first CPI print available. The structural
  models at origin t have no data from quarter t+1. The SPF therefore has an information advantage
  at h=1. That makes it a legitimate *hard* benchmark, but the gap is not information-matched.
  Separately, the SPF predictive SDs are hard-coded at 1.2 (h=1) and 0.9 (h=4), while the comment
  says they are "estimated strictly on origins ≤ t−h". Coverage, CRPS and log scores for B07 are
  therefore not estimated quantities.
* **MICH** is a 12-month-ahead household expectation, but it is used as a one-quarter-ahead
  expectation `E_t[pi_{t+1}]` after a trailing de-biasing step. Its correlation with the next
  quarter's inflation is 0.28, and with the next four-quarter average 0.20. This is a horizon
  mismatch, not leakage.
* **ALFRED.** Real-time vintages are used for PCE, unemployment, the gap and GDP only. The
  report's "lower RMSE in real time" comparison scores the real-time run against first-release
  targets and the revised run against revised targets. The two RMSEs therefore have different
  targets and cannot be ranked. CPI, which is the tournament target, is barely revised (seasonal
  factors only), so revision risk for the headline results is small. The claim of a real-time gain
  is unsupported, not wrong.

## 3. Fiscal measurement (the variable behind the headline FTPL result)

### 3.1 United States

* **Debt stock.** `GFDEGDQ188S` is *total* federal public debt **including intragovernmental
  holdings** (Social Security and other trust funds). That is not debt held by the public, which is
  what valuation arguments are about. The BIS series (`NBUSBIS`) is market-value general government
  debt. The two give almost the same FTPL path (see §3.3).
* **Primary balance** is NIPA federal. It is defined as total surplus plus interest, so the
  "fiscal identity check" in `prepare.py` (`primary − interest − total = 0` to 1e-10) is circular:
  it checks a definition against itself.
* **Transfers versus deficits.** The 2020 deficit series is dominated by transfers and PPP. NIPA
  primary surplus was −24.3% of GDP in 2020Q2 and −16.2% in 2021Q1. The debt-implied measure was
  −62.0% in 2020Q2. The stock-flow adjustment (NIPA minus debt-implied) has an SD of 5.4pp and swings
  +37.7pp in 2020Q2, because the GDP collapse moves the denominator and Treasury cash balances jump.
  Over the full sample, the NIPA and debt-implied measures correlate at only 0.68.

### 3.2 Cross-country: the "primary surplus" is not a fiscal variable

For all six economies the cross-country panel defines

`s_prim_t = 4·[ b_{t-1}·(1+i_eff/400) / ((1+g_t/400)(1+π_t/400)) − b_t ]`

Here π_t is the **same-quarter CPI** (not the GDP deflator), b is **BIS market-value** debt, and
g_t is **same-quarter real growth**. Consequences:

| Economy | s_prim range (% GDP, annualised) | corr(s_prim, π), 2020– | share of 2020– variance from the π term alone | pp change in s_prim per 1pp π at mean debt |
|---|---|---|---|---|
| US | −48.4 (2020Q3) … +18.1 | 0.28 | 0.07 | −0.83 |
| GBR | −84.9 (2020Q3) … +57.9 (2020Q2) | 0.19 | 0.03 | −0.74 |
| EA | −55.6 … +15.7 | 0.31 | 0.09 | −0.87 |
| CAN | −42.7 … +25.2 | 0.59 | 0.35 | −0.86 |
| AUS | −41.3 … +8.9 | 0.11 | 0.01 | −0.30 |
| JPN | −62.9 … +38.4 | 0.13 | 0.02 | −1.72 |

A UK "primary surplus" of +58% of GDP in 2020Q2, followed by a deficit of 85% the next quarter, is
not fiscal policy. It is the GDP denominator collapsing and recovering, plus valuation changes on
market-value debt. This series mechanically contains **same-quarter real growth, inflation and bond
prices**.

**Leakage in conditional cross-country runs.** Conditional mode feeds the model the *realised
future* `primary_surplus_gdp` path. In the cross-country panel that path is a deterministic function
of realised future CPI inflation, realised future GDP growth and realised future market-value debt.
Every conditional cross-country result that includes M6 or M7 (including LOCO, which is run
conditionally) therefore conditions on future inflation through the fiscal variable. The size of
this channel varies by economy: the inflation term explains 35% of Canada's post-2020 variance and
1–9% elsewhere. The GDP-denominator channel is larger everywhere. **The conditional cross-country
fiscal evidence should be withdrawn** until the fiscal input is a genuine cash-flow measure (OECD or
IMF quarterly primary balance) or is lagged.

### 3.3 Is the FTPL signal specific to the measurement?

Run through the developer's own engine, unconditional, US, 2019Q4–2025Q3 origins:

| Fiscal measurement | S06 4Q RMSE | T05 4Q RMSE | S01 null | φ_ftpl at 2022Q4 |
|---|---|---|---|---|
| Baseline (GFDEGDQ188S + NIPA primary) | 2.300 | 2.271 | 2.531 | 0.145 |
| BIS market-value debt | 2.327 | 2.299 | 2.531 | 0.140 |
| Debt-law-implied primary balance | 2.472 | 2.460 | 2.531 | 0.050 |
| **Placebo: all fiscal inputs lagged 4 extra quarters** | 2.453 | 2.443 | 2.531 | 0.144 |

The placebo is the key row. Shift every fiscal input back a year, so the "unfunded" spike arrives a
year late, and the FTPL models still beat the null by about 3.5%, with the same φ. The gain is not
specific to the timing of the fiscal impulse. The model learns, from 2020Q3 onward, that "a large
fiscal number appeared shortly before inflation rose", and any window covering 2020–2021 does the
same job. Source: `outputs/matched_benchmarks.json`, key `ftpl_measurement_robustness_uncond`.

## 4. Other measurement issues

* **TCU versus unemployment.** M2 ("capacity") uses `max(0, u_gap)^2`, an unemployment-based
  convexity. TCU (`cap_util_gap`) is built but not used by M2. The "capacity" label therefore
  describes a labour-market nonlinearity.
* **Missing wages.** Cross-country wage data are missing for some economies, and the
  `pi_wage_ahe` column is set to NaN. M4 then contributes nothing there, and the "cross-country M4
  null" partly reflects missing data.
* **Euro Area.** It has no single fiscal authority. An aggregated debt-implied "primary surplus" for
  the EA has no FTPL interpretation as a sovereign valuation equation, so treating EA as one of six
  "independent" fiscal economies is a category error. Its sample also starts in 1999Q1.
* **Import prices cross-country** are proxied by NEER depreciation, not import deflators.

## 5. Verdict on data

The US core series are correctly built, causal and reproducible. The fiscal variables are where the
measurement fails. The US debt stock is the wrong concept. The cross-country primary balance is a
GDP-and-inflation artefact that leaks realised outcomes into every conditional run. The FTPL gain
survives a placebo that destroys its timing, so it cannot be attributed to fiscal valuation.
