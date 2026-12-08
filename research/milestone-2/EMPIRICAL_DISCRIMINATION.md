# Empirical discrimination: what evidence could separate the surviving disagreements?

**Status:** Milestone 2 design note, 8 December 2026. It contains **no data analysis**: no data were downloaded or estimated. It describes designs and the limits on what each design can show.

**Relation to Astra's work.** Astra's ANATOMY_OF_ECONOMIC_DISAGREEMENT.md already proposes an event-study design. That design separates backing news from exposure to capacity constraints, and it sets out rules for out-of-sample forecasting. I do not repeat it. This note adds three things:

- (i) It applies only to the disagreements that **survived** sense-labelling in the disagreement map.
- (ii) It gives a separate test for each premise rather than for each school.
- (iii) It treats the ex ante forecasts in the corpus as objects that can be scored.

## 1. Three questions that must not be confused

| Question | What answers it | What it cannot answer |
|---|---|---|
| **Forecasting:** did the claim predict the outcome, using only information available at the time? | Dated forecasts, real-time data vintages, a pre-specified loss function | Why the outcome happened. A good forecast can come from a causally wrong model, and vice versa. |
| **Causal identification:** what would have happened under a different intervention? | Variation that is plausibly exogenous, plus restrictions that keep the structure invariant | Whether the identifying assumptions hold. They are assumptions. |
| **Retrospective fit:** can the claim be made consistent with what happened? | Any sufficiently flexible model | Almost nothing about truth. Lean `Residual.residual_*_always_fits` shows that a residual-inferred unobservable fits by construction. |

In the corpus:
- Only **MMT-18** (17 Feb 2021) and, more weakly, **FTPL-17 and FTPL-18** (27 Apr 2021) are forecasts.
- **FTPL-10 to 12** and **FTPL-19** (Dec 2021, Apr 2022) were written during the episode and explain a rise already under way.
- **MMT-19 and MMT-20** (Dec 2022) are retrospective.
- **MMT-21** and Wray's stagflation forecast are new forecasts made in Dec 2022.

A retrospective that succeeds is not evidence of predictive power. Chris made this point, and this note holds to it.

## 2. Which disagreements are candidates for empirical test

These come from the disagreement map, §§7 and 9. Disagreements resolved by definition (D1 "inflation", D2 "supply shock") need no data. Normative disagreements (CMP-02 D4) cannot be settled by data alone.

| Id | Disagreement | Kind | Can evidence bear on it? |
|---|---|---|---|
| E1 | How much of the 2020–21 transfers was spent, and when (CMP-02 D3) | Empirical (type 12) | **Yes.** Directly measurable in principle |
| E2 | Did global and US supply recover by early 2021 (premise of MMT-18)? | Empirical | **Yes**, if capacity is measured without reference to prices |
| E3 | Impact price closure: flexible versus mark-up below capacity (CMP-01 D4) | Mathematical and behavioural (type 5) | **Partly**, through cross-sector designs |
| E4 | Did expected fiscal backing fall in 2020–21 (C-FTPL-EP P2)? | Behavioural, unobservable | **Only with an independent measure**. Otherwise it cannot be tested on this episode |
| E5 | Was US fiscal policy active (C-FTPL-GEN P4)? | Institutional and behavioural | **Not from equilibrium time series** (FTPL-06, FTPL-13; Kirkby `reverse_engineer_leeper`). Institutional evidence only |
| E6 | Can supply shocks sustain aggregate inflation without demand accommodation? (map §6) | Causal | **Partly.** The two sources are closer here than their public framings suggest (FTPL-21, MMT-05) |

## 3. Designs, disagreement by disagreement

The sections below answer Chris's eleven questions (§11 of the brief) for each design.

### E1 and E2: the ex ante MMT forecast (MMT-17, MMT-18)

- **Intervention.** The 2021 relief checks ($1,400 on top of the $600 already approved, as described in OP 65), compared with no checks.
- **Held constant.** Other parts of the package, monetary policy (rates at the lower bound) and the course of the pandemic. In practice these cannot be held constant, which is the central problem.
- **Monetary response assumed.** Neither source specifies one.
- **Fiscal response assumed.** The MMT forecast assumes no offset. FTPL would ask whether repayment was signalled.
- **Horizon.** 2021, implicitly. The forecast gives none, which is a weakness of the forecast.
- **Outcome.** Consumption spending out of the checks (E1). Price changes in categories where that spending went (E1 and E3).
- **Observable.** Household spending responses (transaction and survey data); goods-sector prices and output; import volumes; delivery times.
- **Estimated.** Capacity (E2). The counterfactual without the checks.
- **Favours the MMT premise.** A low marginal propensity to spend, close to the 29% OP 65 cites for the first round, together with price rises concentrated where *supply* fell rather than where check-financed demand went.
- **Counts against the MMT premise.** A high spending share, concentrated in categories with the largest price rises.
- **Compatible with both.** A low spending share but large price effects in a few constrained sectors. Both schools allow bottlenecks (FTPL-17, MMT-07).
- **Counts against both.** Large aggregate price rises with neither a spending response nor a supply shortfall in the affected categories. That pattern would point to a third mechanism, such as expectations, energy or exchange rates.
- **Identifiability.** The spending share is identifiable from household-level timing variation, if payment dates varied as good as randomly across households. I have not reviewed the literature that estimates it. **This is the cheapest and most decisive next step.** It tests a premise, not a school. If the premise held and inflation still rose, the MMT forecast failed on its supply premise or on mechanism, and E2 decides which.

### E3: impact price closure

- **Intervention.** A nominal spending impulse of the same size, reaching sectors with different capacity slack beforehand.
- **Held constant.** The size of the impulse and exposure to it across sectors, and sector-level supply shocks (as far as possible).
- **Institutions.** Sector pricing practices: catalogue, contract or flexible auction prices.
- **Horizon.** Impact (one to two quarters) and four quarters.
- **Outcome.** The sector price response relative to the output response.
- **Prediction, flexible-price valuation closure** (base FTPL): the price response does not depend on sector slack. Output is fixed, so the aggregate jump appears everywhere.
- **Prediction, mark-up closure** (MMT-06, MMT-07): prices respond mainly where slack was low. Output responds where slack was high.
- **Caveat.** Neither school holds its closure universally. Cochrane's sticky-price extensions also predict output responses (JEP §6). So a result supporting the mark-up closure counts **against the frictionless closure**, **not against FTPL as a theory of the level**. This is the main warning against overstating the test.
- **Compatible with both.** A mixed result, with prices responding somewhat everywhere and more where slack was low. This fits FTPL with sticky prices and MMT with bottlenecks alike.
- **Identifiability.** Needs exposure measured before the episode and sector supply shocks that can be measured on their own. Astra's design already lists the confounders: energy, war, exchange rates.

### E4: expected fiscal backing

- **Intervention.** News about future surpluses, holding current transfers fixed.
- **Problem.** Expected present-value backing is unobservable. If it is inferred from the price outcome, the FTPL explanation fits by construction (`Residual.residual_backing_always_fits`).
- **Possible independent measures.** Each has its own problem:
  - Official fiscal projections (CBO). These are not private expectations.
  - Surveys of expected taxes and deficits. Coverage is thin.
  - The term structure of nominal versus inflation-indexed yields. These are endogenous to the same equilibrium and mix in discount-rate and risk-premium news. Cochrane's own decomposition shows discount rates dominate on average (FTPL-15, 16).
  - Statements by politicians about repayment. Cochrane cites their absence (JEP §10). Coding them is feasible but needs a pre-registered rule.
- **Favours FTPL-EP.** Measured backing fell when inflation rose, and fell more where repayment was not signalled.
- **Against FTPL-EP.** Measured backing unchanged or rising while inflation surged.
- **Compatible with both.** Backing fell *and* capacity was tight, which was probably the case in 2021. The episode may not be able to separate the two.
- **Identifiability.** Weak. A cross-country design (similar supply shocks, different fiscal signalling) could help, but countries also differ in energy exposure, exchange rates and monetary response. I cannot claim the effect is identified.

### E5: active versus passive fiscal regime

- **Why data cannot decide it.** The equilibrium relation B/P = S holds in both regimes. The two regimes differ only in off-equilibrium behaviour (FTPL-05). Kirkby's `reverse_engineer_leeper` (read in source, not built) shows that any path satisfying the Fisher and flow conditions is an equilibrium for every policy coefficient, once disturbances are reverse-engineered. So time-series fit cannot identify the regime without restrictions on the disturbances.
- **Admissible evidence.** Law and institutions (debt limits, PAYGO), recorded statements of fiscal intent, and episodes where fiscal policy demonstrably did not respond to a revaluation. This is historical and institutional research. It is not a statistical test and should not be presented as one.

### E6: supply shocks and aggregate inflation

- **The narrowed question.** Both sources accept that supply shocks feed into aggregate inflation only through wage and price setting (FTPL-21) or with sustaining demand (MMT-05). The remaining question is quantitative: how much of the 2021–22 rise came through each channel.
- **Design.** Pass-through from measured input-cost shocks (energy, shipping, semiconductors) to sector prices and then to wages, conditioning on sector demand.
- **Status.** This is a decomposition. It relies on a model, so the results are only as credible as the model's restrictions. It would answer the *largest contribution* version of "primarily", not the *initiating cause* version (schema §4).

## 4. Scoring the forecasts in the corpus (not done here)

| Forecast | Date | Conditioning | Scoreable? | What scoring needs |
|---|---|---|---|---|
| MMT-18: checks absorbed "without inflation" | 17 Feb 2021 | Low propensity to spend (MMT-17); supply recovered | Partly. No magnitude or horizon is given. | A pre-specified reading of "without inflation" (for example, no rise in core PCE attributable to the checks), *plus* tests of E1 and E2 to see which premise failed |
| FTPL-17 and 18: "ingredients in the pot" | 27 Apr 2021 | Demand, constrained supply, expectations, Fed behaviour | No. "But will it boil?" is explicitly open. | Not scoreable as a forecast. It records what the authors were watching |
| FTPL-11: 15%–38% cumulative | 13 Dec 2021 | Which debt is expected to be repaid | Conditional bounds, not a forecast | A measure of expected repayment (E4) |
| MMT-21: "not accelerating and is likely to gradually fall" | 6 Dec 2022 | None stated | Yes, for direction | Real-time CPI or PCE releases for 2023, read at their first-release vintage (St. Louis Fed ALFRED, as Astra suggested) |
| Wray: "I expect we will (again) suffer stagflation" | 6 Dec 2022 | Fed rate path | Yes, if "stagflation" is defined in advance | A definition fixed before looking, for example unemployment rising by more than 1 point while core inflation stays above 3%, then 2023–24 data |

**Why scoring is deferred.** Scoring means collecting outcome data and fixing definitions. Fixing the definitions *after* seeing the data would bias the result. I recommend that Chris or Astra fix the scoring definitions first and commit them, and that the data be pulled only afterwards.

## 5. A concrete comparison worth running next

**Premise test E1 plus E2 on the February 2021 MMT forecast.** This is the cleanest test in the corpus:

- it is the only dated ex ante forecast with stated premises;
- both premises are measurable in principle;
- it does not require measuring FTPL's unobservable.

Possible results:
- **The low-propensity premise fails:** the forecast failed on an empirical premise, and the mechanism is untouched.
- **The premise holds but supply had not recovered:** the forecast failed on its second premise. That fits C-MMT-RETRO's later account, but the account came after the outcome, so it gets no predictive credit.
- **Both premises hold and inflation still rose in check-exposed categories:** that counts against the mechanism as stated.

No result of this test decides between FTPL and MMT as wholes. It decides one premise of one claim. That is the level at which this methodology expects evidence to work.

## 6. What no design here can do

- **Separate the schools as wholes.** There is no theorem of observational equivalence between FTPL and MMT, and none of distinguishability either. Cochrane's observational-equivalence claim is about FTPL versus passive-fiscal and New Keynesian models (FTPL-06, FTPL-13), not about MMT.
- **Identify the 2021 initiating cause** while backing news, transfers, supply shocks and monetary accommodation all moved together. Some disagreements will remain **unresolved** with the data from this episode. That is a legitimate result.
- **Settle normative disagreements** about what relief should have targeted (CMP-02 D4).

---

## Milestone 3 addendum: re-evaluation of designs E1 to E6 (the text above is the original)

The Milestone 2 review (EI-1 to EI-5) argued that no design here discriminates between the explanations. I reproduced each argument. Verdicts are in `research/milestone-3/MILESTONE_2_REVIEW_RESOLUTION.md`.

**Correction.** Chris's Milestone 2 brief §11 lists **12** questions, not 11. They are in `taxonomy.yaml`.

| Design | M2 claim | M3 verdict | Why | Replacement |
|---|---|---|---|---|
| E1+E2 | Cheapest decisive test | Tests a premise (C-MMT-EXANTE P1), not the explanation | A micro propensity to consume is not the general-equilibrium outcome; "sufficiently" is undefined; several treatments arrived together | Pre-registered scoring of dated forecasts (`research/milestone-3/forecast/`) |
| E3 | Impact closure test | Does not discriminate | Sticky-price FTPL and catalogue mark-up pricing coincide on impact; one-good flexible prices are a straw man | The models disagree on *persistence* of the price effect of a transfer, not on its sign: FTPL raises the whole price path permanently, the stock-flow MMT model's effect decays (DYNAMIC_MODEL_COMPARISON §5) |
| E4 | Expected backing | Cannot refute FTPL alone | Discount-rate variation absorbs surplus news (book §22.5) | Needs an identified discount-factor model; recorded as an obstacle |
| E5 | Regime by institutions | Sound but uncoded | No coding rules | Protocol sketch in EMPIRICAL_FORECAST_EVALUATION §6; Lean `active_passive_same_path` shows why time series alone cannot settle it |
| E6 | Supply-shock regressions | Flawed as written | Conditioned on post-treatment sector demand; input prices partly endogenous | Drop the demand conditioning; use dated supply events (e.g. the 2022 energy shock) as instruments with a stated exclusion restriction |
