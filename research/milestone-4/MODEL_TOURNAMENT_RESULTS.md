# Model Tournament Results (Retrospective Out-of-Sample Evaluation, 2020–2025) *(Revised Post-Review)*

**Protocol Reference:** Strictly executed under frozen [EXPERIMENTAL_PROTOCOL.md](file:///Volumes/projects/formal_economics/research/milestone-4/EXPERIMENTAL_PROTOCOL.md) (committed at **`b350886`** *before* any 2020–2025 evaluation ran).  
**Epistemic Classification:** **Retrospective out-of-sample evaluation** (NOT prospective validation).  
**Post-Review Resolution Register:** [MILESTONE_4_REVIEW_RESOLUTION.md](file:///Volumes/projects/formal_economics/research/milestone-4/MILESTONE_4_REVIEW_RESOLUTION.md)  
**Machine-Readable Results:**
- [tournament_us_results.json](file:///Volumes/projects/formal_economics/research/milestone-4/results/tournament_us_results.json)
- [ablation_us_results.json](file:///Volumes/projects/formal_economics/research/milestone-4/results/ablation_us_results.json)
- [multiple_testing_summary.json](file:///Volumes/projects/formal_economics/research/milestone-4/results/multiple_testing_summary.json) *(added post-review)*
- [measurement_sensitivity_us.json](file:///Volumes/projects/formal_economics/research/milestone-4/results/measurement_sensitivity_us.json)
- [tournament_cross_country_results.json](file:///Volumes/projects/formal_economics/research/milestone-4/results/tournament_cross_country_results.json)

---

## 1. Executive Summary of Empirical Findings *(Revised Post-Review)*

1. **Strongest defensible result (negative):** Over `2020Q1–2025Q4`, none of the 24 structurally composed models significantly outperformed professional forecasters (`SPF`) or simple statistical benchmarks unconditionally in the US or across the 6-country panel. **Zero of `583` reported US DM tests (`0 / 567` distinct model-vs-benchmark pairs) survive Holm–Bonferroni or Benjamini–Hochberg multiple-testing correction at `< 0.10`** (min BH $q = 0.28$; even within the narrow 8-test LOMO 4Q unconditional family, `M7` has BH/Holm = `0.213`). Within the 5-test pre-registered pairwise subfamily (`subfamily_pairwise_uncond_h4`), `H02` vs `T02` survived Holm correction ($p_{\text{Holm}} = 0.023$), but its `0.006` RMSE difference (`2.684` vs `2.678`, with `H02` slightly worse) is economically negligible and below the `~0.02` Monte Carlo simulation noise (statistical significance without practical significance).
2. **Matched statistical twins beat or match structural composition (`STRUCTURAL_MODEL_AND_MECHANISM_AUDIT.md` §4):** Plain OLS and same-bounds Ridge regressions using the **exact same variables and lags** performed as well as structural models unconditionally (`T02` `2.678` vs OLS twin `2.614`, $p=0.55$; `H01` `2.552` vs OLS `2.454`, $p=0.40$; `S01` `2.531` vs `AR(1)` `2.544`) and **beat them by 12–17% conditionally** (`T02` `2.125` vs OLS `1.816`; `H01` `2.065` vs OLS `1.714`). Structural composition added zero forecasting value over matched regressions.
3. **US FTPL (`M7`) signal is NOT mechanism-specific (`DATA_AND_MEASUREMENT_AUDIT.md` §3.3, `STRUCTURAL_MODEL_AND_MECHANISM_AUDIT.md` §6):** While `T05` (`2.271`) and `S06` (`2.300`) achieved the lowest raw US 4Q point RMSE in expanding unconditional runs, (a) unconstrained pre-2020 $\hat{\phi} = -0.053$ (masked by lower bound `0`), (b) **shifting every fiscal input 4 quarters late (timing placebo) still produces ~3.5% gain with $\hat{\phi} \approx 0.144$**, (c) plain lagged-proxy OLS (`2.401`) is indistinguishable ($p = 0.49$), (d) LOMO `p = 0.027` fails multiple-testing correction (8-test LOMO BH $q = 0.213$, full-family BH $q \ge 0.28$), and (e) in independent blind world `F2`, the engine falsely named `FISCAL_VALUATION` in `7/8` runs when deficits were a non-causal proxy. The signal reflects *"a large fiscal event preceded US inflation in 2020–2022"*, not evidence for FTPL valuation.
4. **Conditional US `M3` gain = value of perfect oil foresight; `M2`/`M6`/`M8` were INERT (not tested):** Conditional US `M3` (`+14.6%` LOMO, raw $p=0.36$) requires **known future oil and import prices** (unconditionally, `M3` is harmful at `-11.4%`). Mechanisms `M2`, `M6`, and `M8` were pinned near zero by estimator bounds/penalties (`C5`)—they are **inert / not tested**, NOT rejected by the data.
5. **Cross-country conditional and LOCO fiscal claims WITHDRAWN (`DATA_AND_MEASUREMENT_AUDIT.md` §3.2):** Because the cross-country panel inferred `primary_surplus_gdp` from BIS market-value debt, same-quarter CPI, and real GDP growth (causing UK swings from `+58%` to `-85%` of GDP), conditional cross-country and LOCO runs **leaked realized future inflation** through the fiscal input. All cross-country conditional and LOCO fiscal rankings are withdrawn. Unconditionally across the 6 economies, eight models lie within `2.537–2.538` (well inside Monte Carlo noise `~0.02` RMSE) and nothing distinguishes the schools.
6. **Measurement sensitivity & benchmark caveats:** Switching from Headline CPI to Core CPI, Headline PCE, or Core PCE caused simple Random Walk (`1.308` Core PCE, `1.783` PCE) and `AR(4)` (`1.662` Core CPI) to beat every structural model. Note also that `B07_SPF` at `h=1` is a mid-quarter nowcast with a half-quarter information advantage and hard-coded SDs (`1.2`/`0.9`), that fixed-regime benchmarks suffered a stale-origin bug (`VAR` `3.200` withdrawn), and that the earlier ALFRED real-time vs revised PCE comparison scored different targets (withdrawn as a ranking).

---

## 2. United States Unconditional Tournament (`2020Q1–2025Q4`, Strictly Ex-Ante)

*Effective sample sizes: $h=1Q: N=24$ ($N_{\text{eff}}=24$); $h=4Q: N=24$ ($N_{\text{eff}}=6.0$); $h=8Q: N=20$ ($N_{\text{eff}}=2.5$). Structural models and statistical/professional benchmarks are explicitly labeled by class.*

| Model / Benchmark | Class | 1Q RMSE | 4Q RMSE | 4Q MAE | 4Q Bias | 4Q Dir | 4Q Cov80 | 4Q CRPS | 8Q RMSE | DM $p$ vs RW-AO (4Q) | DM $p$ vs SPF (4Q) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `T05_FTPL_Inspired_Core` | Structural | 2.348 | **2.271** | 1.453 | -1.24 | 0.67 | 0.67 | **1.256** | **2.283** | 0.382 | 0.640 |
| `S06_Fiscal_Valuation_FTPL` | Structural | 2.407 | 2.300 | 1.510 | -1.33 | 0.71 | 0.67 | 1.297 | 2.309 | 0.397 | 0.810 |
| **`B07_SPF_Vintage_Matched`** | **Prof. Benchmark** | **1.701** | **2.328** | 1.524 | -1.32 | 0.67 | 0.67 | 1.298 | n/a | 0.406 | — |
| `T01_Conventional_NK_Lite` | Structural | 2.590 | 2.513 | 1.615 | -1.42 | 0.71 | 0.62 | 1.405 | 2.478 | 0.677 | 0.267 |
| `T07_Private_Credit_Monetary` | Structural | 2.590 | 2.513 | 1.615 | -1.42 | 0.71 | 0.62 | 1.405 | 2.478 | 0.677 | 0.267 |
| `S04_Supply_Energy_Import` | Structural | 2.624 | 2.524 | 1.669 | -1.57 | 0.71 | 0.67 | 1.435 | 2.503 | 0.681 | 0.197 |
| `T03_MMT_Inspired_SFC_Capacity` | Structural | 2.602 | 2.525 | 1.694 | -1.56 | 0.71 | 0.67 | 1.432 | 2.487 | 0.687 | 0.223 |
| `S01_Core_Accounting_Inertial` | Structural (Null) | 2.616 | 2.531 | 1.665 | -1.54 | 0.71 | 0.67 | 1.433 | 2.501 | 0.691 | 0.201 |
| `H10_US_Survey_Exp_Dual_Fiscal` | Structural | 2.597 | 2.539 | 1.682 | -1.49 | 0.71 | 0.71 | 1.413 | 2.753 | 0.656 | 0.204 |
| **`B03_AR1`** | **Stat. Benchmark** | 2.651 | 2.544 | 1.679 | -1.57 | 0.71 | 0.67 | 1.443 | 2.508 | 0.710 | 0.207 |
| `H01_Supply_Expectations_Only` | Structural | 2.587 | 2.552 | 1.830 | -1.75 | 0.67 | 0.62 | 1.470 | 2.600 | 0.702 | 0.023* |
| `T04_MMT_Inspired_SFC_Full` | Structural | 2.641 | 2.560 | 1.733 | -1.60 | 0.71 | 0.67 | 1.458 | 2.587 | 0.721 | 0.091 |
| `T06_FTPL_Inspired_Sticky_Supply` | Structural | 2.619 | 2.583 | 1.796 | -1.71 | 0.67 | 0.67 | 1.480 | 2.665 | 0.725 | 0.049* |
| `H09_US_Survey_Exp_NK_Supply` | Structural | 2.653 | 2.584 | 1.746 | -1.63 | 0.67 | 0.71 | 1.447 | 2.796 | 0.728 | 0.129 |
| `H08_Full_Composite_8Mech` | Structural | 2.575 | 2.593 | 1.785 | -1.70 | 0.71 | 0.67 | 1.478 | 2.657 | 0.739 | 0.059 |
| **`B01_Random_Walk_LastQ`** | **Stat. Benchmark** | 2.540 | 2.604 | 1.759 | -0.23 | 0.00 | 0.79 | 1.361 | 3.342 | 0.779 | 0.745 |
| **`B05_Simple_Phillips_Curve`** | **Stat. Benchmark** | 2.650 | 2.634 | 1.716 | -1.58 | 0.67 | 0.67 | 1.485 | 2.450 | 0.849 | 0.363 |
| `T02_Conventional_NK_Supply` | Structural | 2.724 | 2.678 | 1.904 | -1.82 | 0.67 | 0.62 | 1.547 | 2.742 | 0.872 | 0.027* |
| `H02_Nonlinear_PC_Supply_Exp` | Structural | 2.732 | 2.684 | 1.925 | -1.84 | 0.67 | 0.62 | 1.556 | 2.746 | 0.881 | 0.023* |
| **`B04_AR4`** | **Stat. Benchmark** | 2.725 | 2.697 | 1.723 | -1.60 | 0.71 | 0.67 | 1.518 | 2.560 | 0.923 | 0.278 |
| **`B02_Historical_Mean`** | **Stat. Benchmark** | 3.156 | 2.698 | 1.855 | -1.75 | 0.71 | 0.67 | 1.521 | 2.561 | 0.916 | 0.216 |
| **`B01b_RW_AtkesonOhanian_4Q`** | **Stat. Benchmark** | 2.612 | 2.767 | 2.067 | -0.28 | 0.50 | 0.58 | 1.645 | 3.279 | — | 0.406 |
| **`B06_VAR2_Macro`** | **Stat. Benchmark** | 2.824 | 2.774 | 1.795 | -1.69 | 0.63 | 0.67 | 1.571 | 2.708 | 0.992 | 0.269 |

*\*Significantly WORSE than `SPF` at $p < 0.05$. Note universal under-prediction bias (`-1.24` to `-1.84 pp`) and under-coverage (`Cov80 = 0.62–0.71` vs nominal `0.80`) across ALL models during the unanticipated 2021–2022 surge.*

### Fixed Pre-2020 vs. Expanding vs. Rolling-80Q Unconditional (US 4Q RMSE)

| Model | Fixed Pre-2020 | Expanding | Rolling 80Q | Key Parameter Stability Diagnostic |
|---|---:|---:|---:|---|
| `T05_FTPL_Inspired_Core` | **2.615** | **2.271** | 2.311 | $\hat{\phi}_{\text{ftpl}}$ jumped **`0.000` (`2019Q4`) → `0.175` (`2022Q4`) → `0.182` (`2025Q3`)** |
| `S06_Fiscal_Valuation_FTPL` | 2.623 | 2.300 | 2.328 | Same regime jump (`0.000` pre-2020) |
| `T04_MMT_Inspired_SFC_Full` | 2.672 | 2.560 | 2.629 | Stable oil pass-through; $\hat{\kappa}_{\text{nl}} = 0.000$ throughout |
| `H08_Full_Composite_8Mech` | 2.752 | 2.593 | 2.632 | $\hat{\psi}$ rose `0.576 → 0.802`; $\hat{\phi}_{\text{ftpl}}$ `0.000 → 0.121`; $\hat{\beta}_{\text{oil}}$ rock-solid `0.025 → 0.026` |
| `T02_Conventional_NK_Supply` | 2.731 | 2.678 | 2.748 | $\hat{\beta}_{\text{oil}}$ ultra-stable (`0.0250 → 0.0264`); $\hat{\kappa}_{\text{lin}}$ fell `0.116 → 0.035` |
| `S01_Core_Accounting_Inertial` | 2.623 | 2.531 | 2.585 | Baseline target-reverting inertia |
| `B06_VAR2_Macro` | ~~3.200~~ *(withdrawn: stale 2019Q4 benchmark starting-point bug in fixed regime)* | 2.774 | 2.774 | Fixed-regime benchmarks did not update lags past 2019Q4; excluded from inference |

---

## 3. United States Conditional Tournament (`2020Q1–2025Q4`, Realized Oil / Import / Fiscal)

*Explicitly separated from Section 2: conditions on realized future `pi_oil`, `pi_import`, and `primary_surplus_gdp` while simulating inflation, slack, wages, expectations, policy rates, and debt endogenously. **Never compared as ex-ante against SPF or RW.***

| Rank | Structural Model | 1Q RMSE | 4Q RMSE | 4Q CRPS | 8Q RMSE | Gain vs Null `S01` (4Q) |
|---:|---|---:|---:|---:|---:|---:|
| 1 | `T08_Cost_Push_Conflict_Exp` | 1.827 | **2.009** | 1.268 | 2.210 | **-20.8%** |
| 2 | `H08_Full_Composite_8Mech` | **1.760** | **2.011** | 1.279 | 2.267 | **-20.7%** |
| 3 | `H10_US_Survey_Exp_Dual_Fiscal` | 1.764 | 2.053 | 1.337 | 2.285 | -19.1% |
| 4 | `S04_Supply_Energy_Import` | 1.890 | 2.062 | **1.228** | **2.148** | -18.7% |
| 5 | `H01_Supply_Expectations_Only` | 1.844 | 2.065 | 1.305 | 2.231 | -18.6% |
| 6 | `T04_MMT_Inspired_SFC_Full` | 1.889 | 2.065 | 1.252 | 2.172 | -18.6% |
| 7 | `H05_Dual_Fiscal_Demand_Valuation` | 1.793 | 2.068 | 1.339 | 2.287 | -18.5% |
| 8 | `T06_FTPL_Inspired_Sticky_Supply` | 1.793 | 2.083 | 1.351 | 2.307 | -17.9% |
| 11 | `T02_Conventional_NK_Supply` | 1.915 | 2.125 | 1.372 | 2.340 | -16.2% |
| 24 | `S01_Core_Accounting_Inertial` (Null) | 2.616 | 2.538 | 1.433 | 2.501 | — |

---

## 4. Mechanism Attribution: Leave-One-Mechanism-Out (LOMO) & Pre-Specified Pairwise Tests

### 4.1 LOMO from `H08_Full_Composite_8Mech` (US 4Q RMSE change when dropped; positive = mechanism HELPED)

| Mechanism Dropped | Uncond $\Delta$RMSE (4Q) | Uncond % | Uncond DM $p$ | Cond $\Delta$RMSE (4Q) | Cond % | Cond DM $p$ | Interpretation |
|---|---:|---:|---:|---:|---:|---:|---|
| `M3_ENERGY_IMPORT_SUPPLY` | -0.295 | -11.42% | 0.159 | **+0.293** | **+14.62%** | 0.358 | **Huge conditional driver**; hurts unconditional due to unpredictable future oil volatility |
| `M5_EXPECTATIONS_ANCHORED` | +0.031 | +1.21% | 0.637 | **+0.111** | **+5.56%** | 0.405 | Stabilizes multi-step path; prevents overshooting |
| `M7_FISCAL_VALUATION_FTPL` | **+0.093** | **+3.61%** | **0.027** | +0.069 | +3.43% | 0.131 | Helps US expanding window (post-2020 jump in $\hat{\phi}_{\text{ftpl}}$), **does NOT generalize cross-country** |
| `M4_WAGE_CONFLICT` | -0.026 | -1.02% | 0.267 | +0.068 | +3.40% | 0.159 | Modest conditional help (`T08` #1 conditional US); noisy unconditionally |
| `M6_FISCAL_TRANSFER_DEMAND` | +0.002 | +0.08% | 0.615 | +0.016 | +0.79% | 0.152 | Negligible incremental contribution beyond direct slack/oil |
| `M1_DEMAND_SLACK` | -0.036 | -1.38% | 0.666 | +0.015 | +0.72% | 0.688 | Weak linear unemployment slope in 2020–2025 (`TCU` performs better) |
| `M8_MONETARY_CREDIT` | +0.000 | +0.00% | 0.461 | +0.000 | +0.01% | 0.406 | Private credit/debt-service channel adds zero incremental inflation accuracy |
| `M2_CAPACITY_NONLINEAR` | +0.000 | +0.00% | 0.328 | +0.000 | +0.00% | 0.514 | $\hat{\kappa}_{\text{nl}} \approx 0$; fails to improve over linear PC |

### 4.2 Five Frozen Pairwise DM Tests & Multiple-Testing Audit (`results/multiple_testing_summary.json`)
- **Multiple-Testing Summary (US `2020–2025`, excluding stale fixed-regime benchmarks):**
  - Full US DM family (`m = 583` all stored entries / `m = 567` distinct model-vs-benchmark pairs): `82` raw $p < 0.05$, `110` raw $p < 0.10$, **`0` Holm-adjusted $p < 0.10$** (`min = 0.991` / `0.964`), **`0` BH-adjusted $q < 0.10$** (`min = 0.280` / `0.272`).
  - Narrow 8-test LOMO 4Q unconditional family (`m = 8`): **`0` survive Holm or BH `< 0.10`** (`M7` raw $p = 0.0266 \to$ Holm/BH $= 0.2128$).
  - Narrow 8-test LOMO 4Q conditional family (`m = 8`): **`0` survive** (min BH $q = 0.423$).
- **Five Pre-Specified Pairwise Tests (US 4Q RMSE; note Monte Carlo simulation noise is `~0.02` RMSE):**
  - **Subfamily multiple-testing correction (`m = 5` pre-registered pairwise tests, `subfamily_pairwise_uncond_h4` in `results/multiple_testing_summary.json`):** **`H02` vs `T02` (`M2` convexity) survived Holm–Bonferroni correction within the 5-test pairwise family** (raw DM $p = 0.0046$, Holm-adjusted $p = 0.023$, BH $q = 0.023$; `H02` `2.684` vs `T02` `2.678`). **Statistical significance vs. practical significance:** despite surviving Holm correction within the 5-test subfamily (it does not survive the full 583-test family, where Holm $p = 1.0$, BH $q = 0.28$), the reported RMSE difference of **`0.006`** (`0.0066` unrounded, ~0.25%) is **economically negligible and well below the `~0.02` Monte Carlo simulation noise** across structural runs—and `H02` actually has *slightly higher* error while `M2`'s coefficient is inert on its zero bound. It therefore represents a **statistically significant but practically/economically null** difference between numerically identical nested forecasts.
  - `H03` vs `T02` (`M6` SFC fiscal demand): `2.675` vs `2.678` (raw $p = 0.541$, Holm $p = 1.0$; conditional `2.118` vs `2.125`, $p = 0.323$; `M6` inert).
  - `T06` vs `T02` (`M7` FTPL valuation): `2.583` vs `2.678` (raw $p = 0.131$, Holm $p = 0.525$; conditional `2.083` vs `2.125`, $p = 0.428$).
  - `H09` vs `T02` (`MICH` survey vs adaptive): `2.584` vs `2.678` (raw $p = 0.381$, Holm $p = 1.0$; conditional `2.093` vs `2.125`, $p = 0.848$).
  - `T02` vs `B05` (structural vs OLS): `2.678` vs `2.634` (raw $p = 0.884$, Holm $p = 1.0$). Matched OLS twin with identical variables scores `2.614` uncond and `1.816` cond (beating `T02` `2.125` by `15%`).

---

## 5. Measurement Ontology & Real-Time ALFRED Sensitivity (US 4Q Unconditional RMSE)

| Sensitivity Dimension | Key Quantitative Result | Implication |
|---|---|---|
| **Inflation Target Choice** | Headline CPI: structural (`2.52–2.58`) beats `RW-AO` (`2.77`) & `AR4` (`2.70`). **Core CPI:** `AR4` (`1.662`) & `RW-AO` (`1.734`) beat all structural models (`1.787+`). **Headline PCE:** `RW` (`1.783`) beats all structural (`2.052+`). **Core PCE:** `RW` (`1.308`) & `RW-AO` (`1.496`) beat all structural (`1.580+`). | **Winners are highly target-sensitive:** simple persistence dominates smooth core/PCE inflation! |
| **Capacity / Slack Measure** | Switching `u_gap` → `y_gap_hamilton` → observable `cap_util_gap` (`TCU`) improved **every** structural model: `H08` `2.581 → 2.490 → 2.413`; `T04` `2.540 → 2.531 → 2.435`; `T06` `2.564 → 2.482 → 2.449`; `T02` `2.659 → 2.565 → 2.525`. | Observable industrial capacity (`TCU`) outperformed latent unemployment NAIRU across the board. |
| **ALFRED Real-Time vs. Revised PCE (`2019Q4–2024Q4`)** | ~~Real-time models scored `0.13–0.21 pp` lower RMSE~~ *(**withdrawn as a ranking**: real-time runs were scored against first-release PCE while revised runs were scored against revised PCE—different targets cannot be ranked).* | Demonstrates why vintage tracking matters, but does not establish superior real-time accuracy. |

---

## 6. Cross-Country 6-Economy Panel & Common-Shock Control *(Conditional & LOCO Claims WITHDRAWN)*

> [!CAUTION]
> **WITHDRAWAL OF CROSS-COUNTRY CONDITIONAL & LOCO FISCAL RESULTS ([DATA_AND_MEASUREMENT_AUDIT.md](file:///Volumes/projects/formal_economics/research/reviews/milestone-4/DATA_AND_MEASUREMENT_AUDIT.md) §3.2):**
> In the 6-country harmonized panel, `primary_surplus_gdp` was computed from BIS market-value debt, same-quarter CPI, and real GDP growth (`s_prim = 4 * [b_{t-1}(1+i/400)/((1+g/400)(1+pi/400)) - b_t]`). That series is not a fiscal variable (UK swings `+58%` to `-85%` of GDP in 2020) and **leaks realized future inflation** into every conditional cross-country run and into the LOCO transfer experiment (which ran conditionally). **All cross-country conditional and LOCO fiscal rankings are therefore withdrawn** pending replacement with cash-flow OECD/IMF primary balances in Milestone 5.

### 6.1 Common Global Shock Control (`1999–2019` vs. `2020–2025`)
- **Pre-2020 (`1999Q1–2019Q4`, $N=84$):** Mean pairwise inflation correlation = `0.354`, PC1 variance share = `48.1%`, eigenvalue participation ratio = `3.37` *(descriptive comovement index, not an inferential sample size)*.
- **Inflation Surge (`2020Q1–2025Q4`, $N=24$):** Mean pairwise correlation = **`0.587`** (max `0.902`), PC1 variance share = **`67.3%`**, participation ratio = `2.06`.
- **Conclusion:** For evaluating fiscal or global-shock mechanisms, the 2020–2025 cross-country panel represents roughly **one** common global inflation episode observed across six correlated series (and `EA` is a monetary union, not a sovereign fiscal unit).

### 6.2 Cross-Country 4Q Unconditional RMSE Across All 6 Economies (Harmonized BIS CPI Panel)
*(Conditional columns withdrawn due to debt-implied surplus inflation leak. Note Monte Carlo noise is `~0.02` RMSE; eight structural models cluster within `2.537–2.538` and nothing in the cross-country unconditional panel separates the economic schools.)*

| Economy | Regime | Uncond Best Model (4Q) | `H01` (`2.501` avg) | `T02` (`2.538` avg) | `S01` Null (`2.566` avg) | `RW-AO` (`2.787` avg) | `AR(4)` (`2.587` avg) |
|---|---|---|---:|---:|---:|---:|---:|
| `US` | `sovereign_fiat` | `S05_Wage_Conflict` (`2.236`) | 2.375 | 2.539 | 2.378 | 2.801 | 2.511 |
| `GBR` | `sovereign_fiat` | `T04_MMT_SFC_Full` (`3.135`) | 3.553 | 3.553 | 3.230 | 3.901 | 3.451 |
| `EA` | **`monetary_union`** | `B05_Simple_PC` (`2.726`) | 2.793 | 2.784 | 2.878 | 3.391 | 3.038 |
| `CAN` | `sovereign_fiat` | `H01_Supply_Exp` (`2.296`) | 2.296 | 2.381 | 2.351 | 2.545 | 2.512 |
| `AUS` | `sovereign_fiat` | `T06_FTPL_Sticky` (`2.168`) | 2.179 | 2.179 | 2.283 | 2.451 | 2.242 |
| `JPN` | `sovereign_fiat` (ZLB) | `B01b_RW_AO` (`1.630`) | 1.810 | 1.794 | 2.278 | **1.630** | 1.766 |
| **All-6 Mean** | — | **`H01_Supply_Exp` (`2.501`)** | **2.501** | `2.538` | `2.566` | `2.787` | `2.587` |

*(Spread between best structural model `H01` `2.501` and null `S01` `2.566` is only `0.065` RMSE (~2.5%), driven largely by hard-coded 2% target shrinkage in `pi_exp_adaptive` (`C6`). Section 6.3 LOCO conditional transfer claims are withdrawn due to the cross-country debt-implied surplus leak.)*
