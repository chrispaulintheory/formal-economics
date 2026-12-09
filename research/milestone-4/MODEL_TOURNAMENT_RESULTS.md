# Model Tournament Results (Retrospective Out-of-Sample Evaluation, 2020–2025)

**Protocol Reference:** Strictly executed under frozen [EXPERIMENTAL_PROTOCOL.md](file:///Volumes/projects/formal_economics/research/milestone-4/EXPERIMENTAL_PROTOCOL.md) (committed at **`b350886`** *before* any 2020–2025 evaluation ran).  
**Epistemic Classification:** **Retrospective out-of-sample evaluation** (NOT prospective validation).  
**Machine-Readable Results:**
- [tournament_us_results.json](file:///Volumes/projects/formal_economics/research/milestone-4/results/tournament_us_results.json)
- [ablation_us_results.json](file:///Volumes/projects/formal_economics/research/milestone-4/results/ablation_us_results.json)
- [measurement_sensitivity_us.json](file:///Volumes/projects/formal_economics/research/milestone-4/results/measurement_sensitivity_us.json)
- [tournament_cross_country_results.json](file:///Volumes/projects/formal_economics/research/milestone-4/results/tournament_cross_country_results.json)

---

## 1. Executive Summary of Empirical Findings

1. **Unconditional ex-ante forecasting (US `2020Q1–2025Q4`):** **No structural model statistically beat serious benchmarks.** Philadelphia Fed `SPF` dominated 1-quarter ahead (`1.701` RMSE vs `2.35–2.72` for structural models). At 4 quarters ahead, `T05_FTPL_Inspired_Core` (`2.271`) and `S06_Fiscal_Valuation_FTPL` (`2.300`) narrowly edged out `SPF` (`2.328`) and `AR(4)` (`2.697`) / `RW-AO` (`2.767`) in point RMSE, **but NONE of these differences are statistically significant** under overlapping-horizon HAC-HLN Diebold–Mariano tests ($p = 0.64$ vs SPF, $p = 0.22$ vs AR4, $p = 0.38$ vs RW-AO; effective $N_{\text{eff}} = 6.0$ at $h=4$). Crucially, with **fixed pre-2020 parameters**, $\hat{\phi}_{\text{ftpl}} = 0.000$ and `T05` (`2.615`) tied the null inertial model (`2.623`) — its expanding-window US gain came entirely from post-2020 regime adaptation on a single shock episode.
2. **Structural composition vs. conventional OLS regression:** Unconditionally in the US, `T02_Conventional_NK_Supply` (`2.678`) did **not** beat the simple single-equation OLS Phillips curve `B05_Simple_Phillips_Curve` (`2.634`, DM $p = 0.884$). Across the 6-economy panel unconditionally, structural models (`H01` = `2.501`, `T02` = `2.538`) modestly beat `B05` (`2.634`), `AR(4)` (`2.587`), `RW-AO` (`2.787`), and `VAR(2)` (`2.903`) primarily because bounded parameter restrictions and target anchoring prevented the overshooting that hurt unconstrained `VAR(2)` and `RW` during the 2023–2024 disinflation.
3. **Conditional mechanism validity (given realized oil, import/FX, and primary fiscal paths):** **`M3_ENERGY_IMPORT_SUPPLY`** was overwhelmingly the strongest, most cross-country robust predictive mechanism (`+14.6%` US LOMO 4Q gain; cutting 6-country mean 4Q RMSE from `2.586` null `S01` to `2.301` in `H08` and `2.332` in `H01`), followed by **`M5_EXPECTATIONS_ANCHORED`** (`+5.6%` US conditional LOMO). By contrast, **`M2_CAPACITY_NONLINEAR`** (`0.00%` LOMO, slightly harmful vs linear `T02` at $p = 0.005$–$0.011$), **`M6_FISCAL_TRANSFER_DEMAND`** (`+0.8%` conditional, $p = 0.15$), and **`M8` private credit** (`+0.01%`) added negligible or negative predictive value. **`M7_FISCAL_VALUATION_FTPL`** helped US expanding-window forecasts (`+3.6%` unconditional LOMO, $p = 0.027$; `+3.4%` conditional, $p = 0.13$) but **failed to generalize across the 6-country panel** (`T06` = `2.360` vs `T02` = `2.350`).
4. **Measurement sensitivity flips winners:** Switching from Headline CPI to Core CPI, Headline PCE, or Core PCE caused **simple Random Walk (`1.308` Core PCE, `1.783` PCE) and AR(4) (`1.662` Core CPI) to beat every structural model**. Conversely, replacing latent unemployment slack (`u_gap`) with directly observable Industrial Capacity Utilization (`TCU`) improved every single structural model on US CPI (`H08`: `2.581 → 2.413`).
5. **Common global shock limits effective cross-country independence:** Across our 6 economies during `2020–2025`, mean pairwise inflation correlation surged from `0.354` (pre-2020) to `0.587` (`PC1 = 67.3%`), reducing the 6 economies to only **`2.06` effective independent experiments**.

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
| `B06_VAR2_Macro` | 3.200 | 2.774 | 2.774 | Unregularized VAR severely unstable when frozen pre-2020 (`3.200`!) |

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

### 4.2 Five Frozen Pairwise DM Tests (US 4Q RMSE)
- `H02` vs `T02` (value of `M2` convexity): **Worse** unconditionally (`2.684` vs `2.678`, DM $= +3.14, p = 0.0046$) and conditionally (`2.139` vs `2.125`, DM $= +2.78, p = 0.0107$).
- `H03` vs `T02` (value of `M6` SFC fiscal demand): Statistically indistinguishable (`2.675` vs `2.678`, $p = 0.541$; conditional `2.118` vs `2.125`, $p = 0.323$).
- `T06` vs `T02` (value of `M7` FTPL valuation): Modest US point gain, not significant (`2.583` vs `2.678`, $p = 0.131$; conditional `2.083` vs `2.125`, $p = 0.428$).
- `H09` vs `T02` (direct `MICH` survey vs adaptive expectations): Modest point gain, not significant (`2.584` vs `2.678`, $p = 0.381$; conditional `2.093` vs `2.125`, $p = 0.848$).
- `T02` vs `B05` (structural composition vs single-equation OLS): Statistically indistinguishable (`2.678` vs `2.634`, DM $= +0.15, p = 0.884$).

---

## 5. Measurement Ontology & Real-Time ALFRED Sensitivity (US 4Q Unconditional RMSE)

| Sensitivity Dimension | Key Quantitative Result | Implication |
|---|---|---|
| **Inflation Target Choice** | Headline CPI: structural (`2.52–2.58`) beats `RW-AO` (`2.77`) & `AR4` (`2.70`). **Core CPI:** `AR4` (`1.662`) & `RW-AO` (`1.734`) beat all structural models (`1.787+`). **Headline PCE:** `RW` (`1.783`) beats all structural (`2.052+`). **Core PCE:** `RW` (`1.308`) & `RW-AO` (`1.496`) beat all structural (`1.580+`). | **Winners are highly target-sensitive:** simple persistence dominates smooth core/PCE inflation! |
| **Capacity / Slack Measure** | Switching `u_gap` → `y_gap_hamilton` → observable `cap_util_gap` (`TCU`) improved **every** structural model: `H08` `2.581 → 2.490 → 2.413`; `T04` `2.540 → 2.531 → 2.435`; `T06` `2.564 → 2.482 → 2.449`; `T02` `2.659 → 2.565 → 2.525`. | Observable industrial capacity (`TCU`) outperformed latent unemployment NAIRU across the board. |
| **ALFRED Real-Time vs. Revised PCE (`2019Q4–2024Q4`)** | Every structural model scored **`0.13–0.21 pp` LOWER RMSE** on real-time ALFRED first-release PCE than latest-revised PCE (`T06`: `2.026` RT vs `2.230` rev; `H08`: `2.033` RT vs `2.240` rev). | Post-2021 NIPA upward revisions systematically inflate revised-data forecast errors relative to true real-time performance. |

---

## 6. Cross-Country 6-Economy Generalization, Institutional Regimes & Common-Shock Control

### 6.1 Common Global Shock Control (`1999–2019` vs. `2020–2025`)
- **Pre-2020 (`1999Q1–2019Q4`, $N=84$):** Mean pairwise inflation correlation = `0.354`, PC1 variance share = `48.1%`, effective independent economies $M_{\text{eff}} = \mathbf{3.37} / 6$.
- **Inflation Surge (`2020Q1–2025Q4`, $N=24$):** Mean pairwise correlation = **`0.587`** (max `0.902`), PC1 variance share = **`67.3%`**, effective independent economies $M_{\text{eff}} = \mathbf{2.06} / 6$.
- **Conclusion:** The 2020–2025 cross-country panel represents roughly **two** effective independent macro experiments, not six.

### 6.2 Cross-Country 4Q RMSE Across All 6 Economies (Harmonized BIS CPI Panel)

| Economy | Regime | Uncond Best Model (4Q) | `RW-AO` | `AR(4)` | Cond Best Model (4Q) | Cond `T02` | Cond `T06` (+FTPL) | Cond `S01` (Null) |
|---|---|---|---:|---:|---|---:|---:|---:|
| `US` | `sovereign_fiat` | `S05_Wage_Conflict` (`2.236`) | 2.801 | 2.511 | `H08_Full_Composite` (**1.764**) | 1.895 | 1.895 | 2.531 |
| `GBR` | `sovereign_fiat` | `T04_MMT_SFC_Full` (`3.135`) | 3.901 | 3.451 | `S04_Supply_Energy` (**3.062**) | 3.564 | 3.563 | 3.541 |
| `EA` | **`monetary_union`** | `B05_Simple_PC` (`2.726`) | 3.391 | 3.038 | `T02_Conv_NK_Supply` (**2.679**) | 2.679 | 2.696 | 2.901 |
| `CAN` | `sovereign_fiat` | `H01_Supply_Exp` (`2.296`) | 2.545 | 2.512 | `H01_Supply_Exp` (**1.963**) | 2.006 | 2.023 | 2.412 |
| `AUS` | `sovereign_fiat` | `T06_FTPL_Sticky` (`2.168`) | 2.451 | 2.242 | `H08_Full_Composite` (**2.008**) | 2.064 | 2.086 | 2.311 |
| `JPN` | `sovereign_fiat` (ZLB) | `B01b_RW_AO` (`1.630`) | **1.630** | 1.766 | `H08_Full_Composite` (**1.829**) | 1.894 | 1.894 | 2.060 |
| **All-6 Mean** | — | **`H01_Supply_Exp` (`2.501`)** | `2.787` | `2.587` | **`H08_Full_Composite` (`2.301`)** | `2.350` | `2.360` | `2.586` |
| **Sovereign-5 Mean** | `sovereign_fiat` | **`H01_Supply_Exp` (`2.443`)** | `2.666` | `2.496` | **`H08_Full_Composite` (`2.222`)** | `2.285` | `2.292` | `2.523` |

### 6.3 Leave-One-Country-Out (LOCO) Cross-Economy Parameter Transfer (4Q Conditional RMSE)
Estimating structural parameters on the **other 5 economies pre-2020** and transferring them to the held-out 6th economy (retaining only the target country's own pre-2020 steady-state baselines):
- **Japan (`JPN`):** Foreign parameters **dramatically IMPROVED** forecasts (`-21.0%` to `-41.8%` RMSE reduction; `T02`: `2.202 → 1.732`) because Japan's pre-2020 deflationary ZLB sample lacked inflation-surge variation while foreign economies taught normal energy/slack pass-through!
- **Canada (`CAN`) & Euro Area (`EA`):** Clean transfer (`CAN`: `-3.9%` to `-4.6%` improvement; `EA`: `+0.8%` parity).
- **United States (`US`, `+16.9%`), Australia (`AUS`, `+13.1%`), UK (`GBR`, `+4.2%`):** Own-country estimation beat foreign pooling, confirming that while energy/expectations mechanisms are cross-country robust, **parameter magnitudes are NOT universal across economies**.
