# Independent Reproduction and Audit of the Empirical Forecast Evaluation

**Target claims:**
- *"No evaluated forecaster outperformed both simple benchmarks."*
- *"Wray's stagflation prediction failed."*
- *"Cochrane's 'relatively persistent' call in April 2022 was right and beat the professional forecasters, but a 'no change' forecast did just as well."*

**Reviewed files:** `research/milestone-3/forecast/PREREGISTRATION.md` (commit `d23ae65`), `research/milestone-3/forecast/score.py`, `research/milestone-3/forecast/data/*`, `research/milestone-3/EMPIRICAL_FORECAST_EVALUATION.md`, `research/milestone-2/corpus_quotes.yaml`.  
**Reproduction status:** `score.py` was independently executed in `/tmp/m3_repro` against the local ALFRED/FRED/SPF datasets and reproduced `forecast/results.json` byte-for-byte. Additional independent checks were run on `SPF 2022Q2` and latest-vintage series across all cells.

## 1. Major Methodological Finding: SPF Information-Set Asymmetry Invalidates Cochrane's "Win" Over SPF (F5)

In `score.py` L174 and `EMPIRICAL_FORECAST_EVALUATION.md` §2, Claude evaluates **F5** (Cochrane, Hoover Institution essay, **29 April 2022**: *"even with no additional fiscal or monetary stimulus, we should expect inflation to be relatively persistent"*, `FTPL-31`) against **SPF 2022Q1** (released **February 2022**):
- In `score.py` L199, `SPF-2022Q1`'s implied 4-quarter CPI forecast (`CPI3..6` = `2.95%`) is tested against `y0 / 2 = 8.54% / 2 = 4.27%`, where `y0 = 8.54%` is the **March 2022** CPI release (published **12 April 2022**).
- **Critical defect:** SPF 2022Q1 respondents submitted their forecasts in early February 2022—**before** Russia invaded Ukraine (24 February 2022), **before** the global energy/food price shock, and **two months before** March 2022 CPI printed 8.54%. Comparing an April 29, 2022 essay against a pre-war February 2022 consensus survey gives Cochrane an artificial two-month information advantage over the benchmark!
- **Independent check against SPF 2022Q2** (released May 13, 2022—the survey sharing Cochrane's March 2022 CPI and post-invasion information set, directly from `forecast/data/spf_medianLevel.xlsx`):
  - `CPI2..6` (2022Q2–2023Q2 annualized q/q): `[7.10, 4.53, 3.73, 3.11, 3.03]`.
  - Implied 4-quarter CPI over the exact `F5-a` window (`CPI2..5`, 2022Q2–2023Q1): **`4.61%` > `4.27%` (`y0 / 2`) → SPF 2022Q2 PASSES F5-a!**
  - Furthermore, `SPF 2022Q2` `CPI6` (2023Q2) is `3.03% > 3.0%` (matching `F5-b`'s persistence level).
- **Consequence:** Cochrane's claimed *"modest win over the SPF survey"* on `F5-a` is an artifact of a mismatched benchmark vintage. Once information sets are aligned, **neither Wray nor Cochrane outperformed even a single benchmark cleanly.**

## 2. Audit of Wray's Stagflation Prediction (F3)

**Exact primary-source wording (`MMT-36`, Levy One-Pager No. 70, 6 December 2022):**
> *"However, it will take more time for inflation to come down to the Fed's 2 percent target. I expect we will (again) suffer stagflation (rising unemployment with inflation), as we did when Chairman Volcker sharply increased rates in the early 1980s."*

**Audit findings:**
1. **Precision of the original statement:** Wray's prediction is **qualitative**—he gives no numerical unemployment threshold, no inflation cutoff, and no calendar end date. However, he explicitly anchors the magnitude with a historical analogy: **"as we did when Chairman Volcker sharply increased rates in the early 1980s"** (when US unemployment rose by >4 percentage points, from ~6% to 10.8%, with double-digit/high inflation).
2. **Outcome data (independently verified on both first-release and latest vintages):**
   - Base (`2022-10`): `UNRATE = 3.7%` (first release), `3.6%` (latest vintage). (`2022-11` is identical in both.)
   - Peak through Dec 2024 (`2024-07`): `UNRATE = 4.3%` (first release), `4.2%` (latest vintage) → **maximum rise = `+0.6 pp`** in both vintages.
   - Inflation in July 2024: `CPIAUCNS = 2.89%` YoY (first release).
3. **Definition sensitivity:**
   - Under `F3-a` (`≥ +1.0 pp` and core CPI `> 3.0%`) and `F3-d` (`≥ +1.0 pp` and CPI `> 2.0%`), Wray's prediction **fails** (`+0.6 pp < +1.0 pp`). It certainly failed at the **Volcker-scale** severity implied by his own text.
   - Under `F3-b` (`≥ +0.5 pp` and CPI `> 2.0%` through Dec 2024—a literal reading of Wray's parenthetical "(rising unemployment with inflation)" and roughly the Sahm Rule scale), `F3-b` **passes** (`2024-07`: `4.3%`, `CPI = 2.89%`).
   - **Pre-registration inconsistency:** `PREREGISTRATION.md` L24 explicitly states: *"A verdict that flips across reasonable definitions is reported as definition-dependent."* Because `F3` passes `F3-b` and fails `F3-a`/`F3-c`/`F3-d`, headlining *"Wray's stagflation prediction failed"* without the qualification *"at the +1.0 pp / Volcker-like threshold, while passing at +0.5 pp"* slightly overstates the crispness of the rejection.
4. **Fairness of benchmark comparison:** Even under `F3-b`, `SPF 2022Q4` already projected unemployment rising `+0.73 pp` (`3.70% → 4.43%`) with inflation above 2% in 2023. Thus Wray receives zero comparative credit over consensus under *any* cell of `F3`.
5. **Attribution error in `mechanisms/library.yaml`:** Wray's stagflation call explicitly blames **Fed rate hikes** (*"when Chairman Volcker sharply increased rates"*), not a wage-price conflict spiral. Yet `mechanisms/library.yaml` L47 lists `F3 primary cell failed` as `contradicting_evidence` against `M-CONFLICT`. That conflates a monetary-transmission forecast failure with falsification of conflict inflation.

## 3. Full Latest-Vintage Robustness Check (Completed Independently)

Claude's `score.py` checked latest-vintage robustness only for `F1`. We independently re-scored **all cells (`F1–F6`)** on the latest vintage files (`*_latest.csv`):

| Cell | Metric | First Release | Latest Vintage | Verdict Flip? |
|---|---|---:|---:|---|
| **F1-a** | CPI YoY Oct 2023 | 3.24% | 3.24% | No (Pass) |
| **F1-b** | Core CPI YoY Oct 2023 | 4.03% | 4.03% | No (Pass) |
| **F1-c** | PCE YoY Oct 2023 | 2.94% | 3.10% | No (Pass) |
| **F2-a** | Min PCE YoY Dec 2022–Dec 2023 | 2.62% | 2.86% | No (Pass) |
| **F3-a / F3-b** | Max UNRATE rise from Oct 2022 | +0.60 pp (3.7→4.3) | +0.60 pp (3.6→4.2) | No (F3-a Fail, F3-b Pass) |
| **F4-a** | Core PCE YoY Feb 2024 (< 3.5%) | 2.78% | **3.18%** | No (Pass, margin narrowed from 0.72 to 0.32 pp) |
| **F4-c** | Core CPI YoY Feb 2024 (< 3.5%) | 3.75% | 3.75% | No (Fail) |
| **F5-a** | CPI YoY Mar 2023 (> 4.27%) | 4.98% | 4.98% | No (Pass) |
| **F5-b** | CPI YoY Sep 2023 (> 3.0%) | 3.70% | 3.70% | No (Pass) |
| **F5-c** | Core PCE YoY Mar 2023 (> 4.0%) | 4.61% | 4.86% | No (Pass) |
| **F6-proxy** | Max Core PCE YoY Mar–Dec 2021 (≤ 2.5%) | 4.89% | 5.08% | No (Fail) |

Every cell verdict is robust to data revisions, though `F4-a`'s upward revision of +0.40 pp (`2.78% → 3.18%`) underscores why real-time vintage tracking matters.

## 4. Hindsight Bias, Selection, and Scope of Conclusions

- **Pre-registration audit:** Commit `d23ae65` (`PREREGISTRATION.md`) genuinely precedes `e4b3983` and `data/FETCHED_AT.txt`. Claude transparently disclosed that he was not blind to 2023–24 outcomes from pretraining. Anchoring `F3-a` to Milestone 2 text and reporting grids partially mitigates hindsight steering, though grid thresholds (`y0/2`, `3.5%`, `3.0%`) remain researcher-chosen.
- **Sample size and statistical significance:** There is **one** macro episode (US 2021–24), 5 scoreable qualitative statements across 2–3 authors, and zero formal statistical tests (Diebold–Mariano or Clark–West tests are impossible on $N=1$ binary qualitative calls).
- **What the evidence actually justifies:**
  - It justifies the **negative** conclusion that neither school's public commentary during 2021–22 demonstrated superior forecasting skill over simple benchmarks (SPF consensus and random walk).
  - It documents a genuine **semantic/epistemic failure** in Bill Mitchell's `MMT-33` (*"Transitory means as long as the special circumstances are present"*), which renders "transitory" unfalsifiable on any calendar.
  - It does **not** falsify either FTPL or MMT as broader economic theories, nor does it identify which mechanism caused the 2021–22 inflation.
