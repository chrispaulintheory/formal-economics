# Pre-registration: scoring the inflation forecasts in the corpus

**Written:** 8 December 2026, before any outcome data for this exercise was downloaded.
**Committed:** in the git commit that adds this file. The data-fetching script
(`fetch_data.py`) and the scoring script (`score.py`) are committed *after* this file, so the
commit order is the audit trail. The rubric below must not be edited after that commit; any
change goes in a dated addendum at the end, with the reason.

## 0. What this pre-registration can and cannot protect against

Pre-registration protects against choosing definitions *after looking at the data*. It does
**not** make the analyst blind. The analyst (Claude) has general knowledge, from training data,
of how US inflation and unemployment evolved in 2023–24, and, during a connectivity test earlier
in this session, saw the latest CPI index level and one ALFRED vintage's last two values. The
choices below could therefore be unconsciously steered by outcome knowledge. Three safeguards
are used instead of blindness:

1. **Anchor to text that predates this analysis.** Where Milestone 2 (commit `17224a8`, tag
   `m2-original`) already proposed a definition, it is the primary definition here.
2. **Anchor to the author's own words.** Where the forecaster defined a term (Wray's
   "stagflation (rising unemployment with inflation)"), that definition is used.
3. **Report a pre-specified grid, not one number.** Every forecast is scored under all the
   operationalisations listed below, and the report shows how many cells each forecast
   passes. A verdict that flips across reasonable definitions is reported as definition-dependent.

An independent reviewer can re-score with a different grid using the same scripts.

## 1. Data rules (fixed)

* Source: St. Louis Fed FRED/ALFRED CSV endpoints, no API key.
* **Real-time information set at the forecast date:** the ALFRED vintage in force on the
  forecast date. **Outcome:** the *first-release* value of each month (the first ALFRED vintage
  containing that observation). A robustness column uses the latest vintage.
* Series: `CPIAUCNS` (CPI-U all items, not seasonally adjusted; 12-month rates),
  `CPILFENS` (core CPI, NSA), `PCEPI` and `PCEPILFE` (PCE and core PCE price indexes, SA;
  12-month rates), `UNRATE` (unemployment rate, SA), `T5YIFR` (5-year, 5-year forward
  inflation expectation rate, market-based).
* 12-month rate = index(t) / index(t − 12) − 1, computed from one vintage.
* All computations in `score.py`; no hand-edited numbers.

## 2. Forecasts registered for scoring

Quotation ids refer to `research/milestone-2/corpus_quotes.yaml` (verbatim, machine-checked).

### F1. Wray, 6 Dec 2022: "not accelerating and is likely to gradually fall" (MMT-21)

Information set: CPI data through October 2022 (released 10 Nov 2022).
`x0` = first-release 12-month CPI-U inflation for October 2022.

| Cell | "not accelerating" passes if | "gradually fall" passes if |
|---|---|---|
| F1-a (primary) | first-release 12-month CPI-U in every month Nov 2022–Dec 2023 ≤ `x0` | 12-month CPI-U for Oct 2023 < `x0` **and** > 2% (falls, but not abruptly to target) |
| F1-b | same, core CPI | same, core CPI |
| F1-c | same, PCE | same, PCE |
| F1-d | horizon Nov 2022–Jun 2023 only | 12-month CPI-U for Apr 2023 < `x0` and > 2% |

### F2. Wray, 6 Dec 2022: "it will take more time for inflation to come down to the Fed's 2 percent target" (MMT-36, first sentence)

Passes if 12-month PCE inflation (the Fed's target measure) stays above 2.0% in every month
Dec 2022–Dec 2023 (F2-a, primary), or through Jun 2023 (F2-b).

### F3. Wray, 6 Dec 2022: "I expect we will (again) suffer stagflation (rising unemployment with inflation)" (MMT-36)

`u0` = first-release unemployment rate for October 2022 (published 4 Nov 2022). The November
2022 figure was published on 2 Dec 2022, four days before OP 70, so a robustness column uses it.

| Cell | "rising unemployment" | "with inflation" | horizon |
|---|---|---|---|
| F3-a (primary; Milestone 2 text) | first-release UNRATE ≥ `u0` + 1.0 pp in some month | 12-month **core** CPI > 3% in that same month | through Dec 2024 |
| F3-b | ≥ `u0` + 0.5 pp | 12-month CPI-U > 2% | through Dec 2024 |
| F3-c | ≥ `u0` + 0.5 pp | 12-month CPI-U > 2% | through Dec 2023 |
| F3-d | ≥ `u0` + 1.0 pp | 12-month CPI-U > 2% | through Dec 2024 |

### F4. Nersisyan and Wray, March 2022: "currently little danger that higher inflation will become entrenched" (MMT-31)

Information set: data through February 2022. "Entrenched" is not defined by the authors.

| Cell | The forecast passes if (no entrenchment) |
|---|---|
| F4-a (primary) | 12-month core PCE inflation for Feb 2024 (two years on, first release) < 3.5% |
| F4-b | monthly average 5y5y forward inflation expectation (`T5YIFR`) never exceeds 3.0% in Mar 2022–Dec 2023 |
| F4-c | 12-month core CPI for Feb 2024 < 3.5% |

### F5. Cochrane, 29 Apr 2022: "even with no additional fiscal or monetary stimulus, we should expect inflation to be relatively persistent" (FTPL-31)

Information set: CPI through March 2022. `y0` = first-release 12-month CPI-U for March 2022.
"Relatively persistent" is not quantified; the condition ("no additional stimulus") is only
partly met, because the Fed tightened sharply (tightening is not "stimulus", so the conditional
is not violated, but Cochrane's own model then predicts *less* persistence than without a
response; see EMPIRICAL_FORECAST_EVALUATION.md).

| Cell | Passes if |
|---|---|
| F5-a (primary) | 12-month CPI-U for Mar 2023 > `y0`/2 |
| F5-b | 12-month CPI-U for Sep 2023 > 3% |
| F5-c | 12-month core PCE for Mar 2023 > 4% |

### F6. MMT-18, 17 Feb 2021: relief checks "can be handled without inflation"

Not scoreable as the author stated it: the claim is about the checks' *contribution*, which
needs a counterfactual (Milestone 2, E1–E2, and the review's EI-1). Scored only under the
unconditional proxy reading, explicitly labelled as such: passes if 12-month core PCE stays
≤ 2.5% in every month Mar 2021–Dec 2021 (F6-proxy). A failure of the proxy does not refute the
contribution claim; a pass would weakly support it.

### Not scoreable, recorded with the reason

* FTPL-17/18 (27 Apr 2021): "But will it boil?" — explicitly open.
* FTPL-11 (Dec 2021): conditional bounds depending on unmeasured expected repayment.
* MMT-32 (Mitchell, 22 Nov 2021, "transitory"): the author's own later definition (MMT-33,
  10 Feb 2022: "Transitory means as long as the special circumstances are present") removes
  the time dimension, so no outcome on a calendar can refute it. Recorded as a **semantic
  finding**: the term was redefined into unfalsifiability. The original November 2021
  statement is also about global bottlenecks, not a US inflation path.

## 3. Benchmarks (fixed)

For each forecast the same target is also scored for:

* **RW** (random walk / no change): the forecaster's information-set value persists.
* **SPF**: the Philadelphia Fed Survey of Professional Forecasters median from the survey
  nearest before the forecast date, where the SPF publishes the relevant variable
  (CPI and core PCE annual-average or Q4/Q4 rates, unemployment rate). If the SPF files cannot
  be downloaded, this benchmark is reported as unavailable, not reconstructed.

A forecast earns **comparative credit** only where it passes and the benchmark fails (or vice
versa). Agreement with the consensus is reported as such.

## 4. What a pass or a fail will and will not be taken to show

* A pass is evidence for the *statement*, not for a school. It is weak evidence for the
  mechanism the author cited only if the benchmark failed.
* A fail challenges the specific premises listed next to each forecast in
  EMPIRICAL_FORECAST_EVALUATION.md, not "MMT" or "FTPL" as a whole.
* Retrospective explanations (C-FTPL-EP, C-MMT-RETRO causal attributions) are not scored here.
