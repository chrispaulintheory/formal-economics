# Empirical accountability: pre-registered forecast evaluation

**Question (brief §8).** Score the dated forecasts in the corpus against data as it was known at the time. Keep statements made before, during and after the episode apart. Compare each forecast with benchmarks. When a forecast fails, say which assumptions it puts in doubt.

**Bottom line.**

- **No forecaster earns comparative credit.** Every forecast that passes was matched by the consensus or by a naive benchmark.
- **One forecast fails in its main reading:** Wray's December 2022 stagflation call.
- **Two forecasts could not be scored.** One redefined its own key term ("transitory") so that no outcome could refute it. The other is a claim about a counterfactual contribution.

## 1. Protocol

**Pre-registration.** The scoring rules are in `forecast/PREREGISTRATION.md`, committed on its own as **d23ae65** (2026-12-08 15:45 −07:00). No outcome data had been downloaded at that point. The data were fetched afterwards (`data/FETCHED_AT.txt`: 2026-12-08 22:47 UTC). `git log` shows the order.

**Not blind, and said so.** I know roughly how 2023–24 turned out from training. In place of blindness the protocol uses three safeguards, stated in the pre-registration before any data was fetched:

- definitions anchored to Milestone 2 text;
- definitions anchored to the author's own words;
- a fixed grid of readings, every cell reported.

**Data.** I used ALFRED real-time vintages for CPI, core CPI, PCE, core PCE and unemployment (84 distinct vintages). Each outcome month is scored at its **first-release** value, with the latest vintage as a robustness column. The 5y5y expectations series comes from FRED. The SPF medians come from the Philadelphia Fed's `medianLevel.xlsx`.

**Reproduce.** `python3 -I forecast/fetch_data.py` (network), then `python3 -I forecast/score.py`. This writes `results.json` and `results.md`. No hand-edited numbers.

**Before, during, after.**

| Timing | Statements | Treatment |
|---|---|---|
| **Before** (ex ante, 2021) | MMT-18 (Feb 2021); FTPL-17/18 (Apr 2021) | F6 proxy only; FTPL-17/18 not scoreable ("But will it boil?") |
| **During** (2021–22) | MMT-30/31 (Mar 2022), MMT-32/33 (Nov 2021, Feb 2022), FTPL-30/31 (Apr 2022), MMT-34 (Jan 2022) | F4, F5 scored; MMT-32/33 not scoreable (semantic) |
| **After** (retro, Dec 2022 onward) | MMT-21, MMT-36 (Dec 2022); FTPL-32 (RBA 2023) | Dec 2022 statements are *forecasts of 2023–24* and are scored (F1–F3); causal attributions are not scored |

## 2. Results

| Forecast | Statement | Cells passed | Benchmark | Comparative credit |
|---|---|---|---|---|
| **F1** Wray, Dec 2022 (MMT-21) | Inflation "not accelerating and is likely to gradually fall" | **4/4** (CPI 7.75% → 3.24% by Oct 2023; same for core CPI and PCE) | Random walk passes "not accelerating" but fails "gradually fall". **SPF 2022Q4 forecast the same fall** (5.4 → 2.9) | **None.** The consensus said the same |
| **F2** Wray, Dec 2022 (MMT-36) | "It will take more time" to reach 2% | **2/2** (PCE minimum 2.62% by Dec 2023) | SPF 2022Q4 also above 2% through 2023 | None |
| **F3** Wray, Dec 2022 (MMT-36) | "We will (again) suffer stagflation (rising unemployment with inflation)" | **1/4.** Primary cell F3-a **fails**: unemployment peaked at 4.3% (Jul 2024), +0.6 pp, short of +1.0 pp. F3-b (+0.5 pp with CPI > 2%) passes from Jul 2024, robust to the base month. F3-c (by end-2023) and F3-d fail | Random walk fails all cells. SPF 2022Q4 predicted +0.7 pp unemployment with inflation above 2%, which is F3-b-like | None: the only passing cell is the loosest, and the consensus predicted it |
| **F4** Nersisyan & Wray, Mar 2022 (MMT-31) | "Little danger" that inflation becomes entrenched | **2/3.** Core PCE Feb 2024 2.78% < 3.5% passes; 5y5y max 2.46% ≤ 3% passes; core CPI Feb 2024 3.75% **fails** | SPF 2022Q1 also predicted no entrenchment | None. The result also depends on the index chosen (PCE passes, CPI fails) |
| **F5** Cochrane, Apr 2022 (FTPL-31) | Inflation "relatively persistent" even without more stimulus | **3/3** (CPI Mar 2023 4.98% > 8.54%/2; Sep 2023 3.7% > 3%; core PCE Mar 2023 4.61% > 4%) | **Random walk also passes all three.** SPF 2022Q1 *fails* F5-a (implied 2.95%) | **Partial.** Beat the consensus survey, but only tied "no change" |
| **F6** MMT-18, Feb 2021 (proxy) | Checks "can be handled without inflation" | **0/1** (core PCE reached 4.89% by Dec 2021) | — | Proxy only. The claim was about the checks' *contribution*, which needs a counterfactual (review EI-1). A proxy failure does not refute it |
| MMT-32/33 | "Transitory" | not scoreable | — | **Semantic finding:** "Transitory means as long as the special circumstances are present" (MMT-33) removes the time dimension |
| FTPL-17/18, FTPL-11 | Conditional warnings, conditional bounds | not scoreable | — | Open questions, or bounds conditional on an unmeasured latent |

**Count across the grid.** Ignoring benchmarks, MMT-side forecasts pass 9 of 14 cells (F1 to F4, F6) and Cochrane's pass 3 of 3 (F5). Counting only cells where a forecast beat both benchmarks: **zero for both**.

## 3. What the passes do and do not support

- **F1 and F2** support Wray's *statements* but not his *mechanism*. The consensus forecasters, using mainstream models, said the same thing at the same time. A correct forecast that everyone made is no evidence for one theory over another.
- **F5** is a real (if modest) win over the SPF survey. It ties the random walk, however, which needs no theory at all. It also does not touch FTPL's distinctive premise, the active fiscal regime, because persistence is predicted by sticky-price models of every school.
- **Fed response.** Cochrane's condition ("no additional stimulus") was met, but the Fed tightened sharply. In his long-debt fiscal-theory model, a rate rise without fiscal tightening can lower inflation temporarily and raise it later (the JEP discussion behind FTPL-25 and FTPL-29; I am paraphrasing, not quoting). So the persistence observed mixes fiscal and monetary effects. It cannot be attributed to fiscal causes without a model that separates the two.

## 4. What the failures challenge

Per the pre-registration, a failure challenges named premises, not a school.

| Failure | Premises challenged | Premises *not* challenged |
|---|---|---|
| **F3-a** (no stagflation at the stated size) | (i) That Fed tightening would raise unemployment substantially within two years. This is a premise about the *monetary transmission* channel, which Wray shares with mainstream forecasters. (ii) The propagation strength of M-CONFLICT: the model predicts output loss after a cost-push episode (MMT_SFC conflict shock), and the size did not materialise. | The capacity mechanism; the claim that supply factors dominated (a retrospective attribution, not scored) |
| **F4-c** (core CPI above 3.5% in Feb 2024) | That shelter-heavy core CPI would normalise as fast as core PCE. This concerns the measurement layer (index choice), not mechanism | Anything about entrenchment in expectations: F4-b passes |
| **F6-proxy** | Only the unconditional reading "no inflation in 2021" | The contribution claim (needs a counterfactual) |

## 5. Can these data discriminate between the theories? No, and here is why

1. **Every scored statement is about the inflation *path*, not about its *causes*.** Both theories, and the mainstream consensus, predicted the falls of 2023. The discriminating quantity in the dynamic models is the **persistence of the price-level effect of a fiscal transfer, conditional on the fiscal response** (DYNAMIC_MODEL_COMPARISON §5). No forecast in the corpus is stated in those terms.
2. **The decisive variables are latent:** expected surpluses, capacity, the conflict targets (COMMON_ECONOMIC_SUBSTRATE §1).
3. **Sample size is one episode.** Many forecasts were made by a few authors about a few series, all in the same episode.

## 6. Regime coding protocol (sketch; review EI-4)

Lean `active_passive_same_path` shows that time series alone cannot classify the fiscal regime. A coding protocol must use institutional evidence. Proposed criteria, each coded with dates and sources:

1. **Statutory surplus rules.** Do any tax or spending rules trigger on debt or price levels?
2. **Legislated offsets.** Did 2020–21 packages include pay-fors or sunset tax rises? CARES and the American Rescue Plan did not, per MMT-28 context.
3. **Stated off-equilibrium plans.** Official statements of what fiscal policy would do if inflation fell below target.
4. **Debt-management behaviour.** Did maturity choices shift in ways consistent with expected inflation financing?

Each criterion needs two independent coders, with agreement reported. This is Milestone 4 work.

## 7. Threats to validity

- **Outcome knowledge.** Disclosed above. The safeguards limit the damage, but a reviewer should re-score with their own grid. The scripts make this cheap.
- **First release vs latest vintage.** `score.py` reports the latest-vintage value only for F1; there the verdicts are unchanged, although F1-c moves from 2.94% to 3.10%. Other cells are scored on first release only, and a full latest-vintage re-score is a residual.
- **Benchmark choice.** SPF surveys were matched to the forecast dates as closely as the survey calendar allows (2022Q1 for April 2022; 2022Q4 for December 2022).
- **F3 base month.** October 2022 (the last release before the forecast) was the base; November 2022 gives the same result.
