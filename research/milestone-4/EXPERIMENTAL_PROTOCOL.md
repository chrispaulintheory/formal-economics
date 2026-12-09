# Milestone 4 Experimental Protocol (Frozen Pre-Evaluation Specification)

**Status:** **FROZEN** — Committed in a standalone Git commit **before** running the primary `2020Q1–2025Q4` retrospective out-of-sample evaluation.  
**Protocol Version:** `1.0.0-frozen`  
**Epistemic Label:** **Retrospective out-of-sample evaluation** (NOT prospective validation). Because the 2020–2025 global inflation surge is historically known, no parameter tuning, model editing, transformation choice, or discovery candidate generation is permitted using 2020–2025 observations. Genuine prospective predictions (`2026Q4/2027Q1–2028Q3`) are registered separately in `PROSPECTIVE_FORECAST_REGISTER.md`.  
**Frozen Machine-Readable Configs:**
- [protocol_frozen.yaml](file:///Volumes/projects/formal_economics/research/milestone-4/configs/protocol_frozen.yaml)
- [models_frozen.yaml](file:///Volumes/projects/formal_economics/research/milestone-4/configs/models_frozen.yaml)
- [mechanisms_frozen.yaml](file:///Volumes/projects/formal_economics/research/milestone-4/configs/mechanisms_frozen.yaml)
- [data_manifest.json](file:///Volumes/projects/formal_economics/research/milestone-4/data/data_manifest.json)

---

## 1. Economies, Institutional Regimes, and Sample Windows

| Economy | Code | Currency Regime | Central Bank Target | Sample Start | Primary Data End | Institutional Note |
|---|---|---|---|---|---|---|
| United States | `US` | `sovereign_fiat` | 2.0% | 1995Q1 | 2026Q3 | Rich primary pipeline + 52 ALFRED vintages + SPF |
| United Kingdom | `GBR` | `sovereign_fiat` | 2.0% | 1995Q1 | 2026Q2 | Sovereign currency; high energy/import exposure |
| Euro Area | `EA` | **`monetary_union`** | 2.0% | 1999Q1 | 2026Q3 | **Not institutionally equivalent to sovereign national currency issuers**; decentralized national treasuries; `M7_FISCAL_VALUATION_FTPL` carries an explicit structural scope caveat |
| Canada | `CAN` | `sovereign_fiat` | 2.0% | 1995Q1 | 2026Q2 | Sovereign commodity exporter; no harmonized quarterly wage series in panel |
| Australia | `AUS` | `sovereign_fiat` | 2.5% | 1995Q1 | 2026Q2 | Sovereign commodity exporter; 2–3% target band midpoint |
| Japan | `JPN` | `sovereign_fiat` | 2.0% | 1995Q1 (debt 1997Q4) | 2026Q3 | Prolonged ZLB/QE regime (BoJ overnight call rate fills BIS CBPOL QE gaps) |

### Chronological Sample Partition
- **Development Sample (strictly pre-2020):** `1995Q1–2019Q4` (US dev-train `1995Q1–2013Q4`; nested dev-validation origins `2013Q4–2018Q4`, targets `2014Q1–2019Q4`). All code debugging, synthetic-world verification, and bounded discovery Stage-1 candidate screening occur **strictly inside this pre-2020 window**.
- **Primary Retrospective Out-of-Sample Evaluation Window:** Forecast origins `2019Q4–2025Q3`, scoring realized outcomes across `2020Q1–2025Q4` (1-quarter, 4-quarter, and 8-quarter horizons).
- **Prospective Window:** Origins at latest complete quarterly cutoff (`2026Q2` / `2026Q3`), forecasting 1–8 quarters ahead (`2026Q4–2028Q3` / `2026Q3–2028Q2`), strictly distinguishing nowcast/unreleased quarters from genuine future calendar quarters.

---

## 2. Forecast Targets, Data Transformations, and Anti-Leakage Rules

- **Primary Target:** Cumulative $h$-quarter annualized consumer price inflation:
  $$\pi_{t+h}^{(h)} = \frac{400}{h}\ln\!\left(\frac{P_{t+h}}{P_t}\right) = \frac{1}{h}\sum_{k=1}^{h} \pi_{t+k}, \quad h \in \{1, 4, 8\}\text{ quarters.}$$
  - **US Primary Series:** `CPIAUCSL` (SA CPI-U).
  - **Cross-Country Harmonized Series:** `BIS WS_LONG_CPI` with strictly causal one-sided seasonal adjustment (`one_sided_seasonal_adjust_cpi`, verified correlation $r = 1.0000$ with US FRED CPI YoY).
- **Strictly One-Sided (Causal) Transformations:**
  - `u_gap`: negative deviation of unemployment from trailing 20-quarter lagged median (`<= t-1`).
  - `y_gap_hamilton`: recursive one-sided Hamilton (2018) 8-quarter regression residual fitted using ONLY `<= t`.
  - `cap_util_gap`, `labor_share_gap`: trailing 24-quarter lagged median deviations (`<= t-1`).
  - `pi_exp_adaptive`, `pi_exp_survey`: expectations $\mathbb{E}_t[\pi_{t+1}]$ formed using ONLY observations `<= t` (de-biased using strictly expanding `<= t` median gap).
  - **Zero-Leakage Verification:** Automated unit test `test_strict_no_future_leakage_in_causal_filters_and_forecasts` mutates all data after `2016Q4` and asserts bit-for-bit invariance at `<= 2016Q4`.
- **US Measurement Sensitivity Suite (Frozen):**
  - Alternative inflation targets: Core CPI (`CPILFESL`), Headline PCE (`PCEPI`), Core PCE (`PCEPILFE`).
  - Alternative capacity/slack measures: `u_gap` vs `y_gap_hamilton` vs observable `cap_util_gap` (`TCU`).
  - Pseudo-real-time vintage check: US ALFRED quarterly vintages (`2014Q1–2025Q4`) for `CPIAUCNS`, `PCEPI`, `UNRATE`, `GDPC1` vs latest revised series.

---

## 3. Frozen Mechanism Library (8 Mechanisms) and 24 Structurally Composed Models

Every structural model is compiled onto the **shared accounting substrate** (exact nonlinear quarterly government debt law of motion, primary-vs-total fiscal decomposition, nominal GDP identity, Okun activity bridge, and sectoral disposable-income consistency) and must pass 14-point SymPy + Z3 + Dulmage–Mendelsohn verification before estimation:

- **8 Mechanisms:** `M1_DEMAND_SLACK`, `M2_CAPACITY_NONLINEAR`, `M3_ENERGY_IMPORT_SUPPLY`, `M4_WAGE_CONFLICT`, `M5_EXPECTATIONS_ANCHORED`, `M6_FISCAL_TRANSFER_DEMAND`, `M7_FISCAL_VALUATION_FTPL`, `M8_MONETARY_CREDIT`.
- **24 Frozen Candidate Models (`configs/models_frozen.yaml`):**
  - **Single-Mechanism Baselines (6):** `S01` (Null Inertial), `S02` (Linear PC), `S03` (Nonlinear Capacity), `S04` (Supply Energy/Import), `S05` (Wage Conflict), `S06` (FTPL Fiscal Valuation).
  - **Tradition-Inspired Models (8):** `T01` (Conventional NK Lite), `T02` (Conventional NK + Supply), `T03` (MMT-Inspired SFC + Capacity + Conflict), `T04` (MMT-Inspired Full + Supply), `T05` (FTPL-Inspired Core), `T06` (FTPL-Inspired Sticky + Supply), `T07` (Private Credit + Debt-Service), `T08` (Cost-Push + Conflict + Expectations). *None of these simplified models is claimed to be a definitive representation of an entire economic school.*
  - **Cross-Tradition Hybrids & Nested Models (10):** `H01`–`H10`, culminating in the encompassing regularized 8-mechanism composite `H08_Full_Composite_8Mech` and US survey-expectations tests `H09`, `H10`.
- **Fixed Regularization:** Constrained box-bounded L2-regularized least squares (`ridge = 0.75`, unit-standardized across covariates, intercepts unpenalized) fixed ex-ante across all models.

---

## 4. Forecasting Regimes (Strict Separation)

Every tournament table explicitly separates four distinct regimes and **never compares conditional forecasts against ex-ante unconditional or professional benchmarks**:
1. **`fixed_pre2020_unconditional`:** Parameters frozen at `2019Q4`; strictly ex-ante inputs.
2. **`expanding_unconditional`:** Recursive expanding-window re-estimation through origin $t$; strictly ex-ante inputs (primary ex-ante tournament regime).
3. **`rolling_80q_unconditional`:** 80-quarter rolling window; strictly ex-ante inputs (tests parameter-drift adaptation).
4. **`expanding_conditional`:** Conditions on realized future exogenous paths (`pi_oil`, `pi_import`/`neer_depr`, and `primary_surplus_gdp`) while propagating inflation, slack, wages, expectations, policy rates, and debt **endogenously** through the structural equations and accounting identities. Used strictly to test **conditional mechanism validity** (e.g., whether a mechanism translates known energy/fiscal shocks into accurate inflation paths).

---

## 5. Frozen Benchmarks (Strictly Separated from Structural Models)

1. `B01_Random_Walk_LastQ` ($\hat{\pi}_{t+h|t} = \pi_t$)
2. `B01b_RW_AtkesonOhanian_4Q` (trailing 4-quarter average random walk)
3. `B02_Historical_Mean` (expanding training-window mean)
4. `B03_AR1` (`statsmodels` OLS)
5. `B04_AR4` (`statsmodels` OLS)
6. `B05_Simple_Phillips_Curve` (unconstrained reduced-form direct OLS regression — explicitly labeled statistical benchmark, NOT a structural model)
7. `B06_VAR2_Macro` (`statsmodels` 4-variable VAR(2))
8. `B07_SPF_Vintage_Matched` (US only, 1Q & 4Q; enforced by automated Milestone 3 regression guard `spf_survey_quarter == origin_quarter + 1`)

---

## 6. Frozen Scoring Rules, Inference, and Mechanism Ablation Plan

- **Metrics:** RMSE (primary ranking metric), MAE, Bias, Directional Accuracy, 80% & 95% Interval Coverage, Gaussian CRPS, Log Predictive Score (NLL).
- **Uncertainty & Overlapping Horizons:** Two-sided Diebold–Mariano tests with Harvey–Leybourne–Newbold small-sample adjustment and Newey–West Bartlett HAC variance ($L = h - 1$), always reporting conservative effective sample size $N_{\text{eff}} = N / h$. Differences with DM $p > 0.10$ are reported as statistically indistinguishable.
- **Frozen Primary Ablation Comparisons:**
  - **Leave-One-Mechanism-Out (LOMO):** Individually drop each of `M1`–`M8` from `H08_Full_Composite_8Mech` (preserving accounting closure via the shared substrate!).
  - **Nested Additions over Null:** Add each of `M1`–`M8` individually to `S01_Core_Accounting_Inertial`.
  - **Five Pre-Specified Pairwise Tests:** `T02 vs H02` (M2 convexity), `T02 vs H03` (M6 SFC fiscal), `T02 vs T06` (M7 FTPL valuation), `T02 vs H09` (MICH survey vs adaptive expectations), and `T02 vs B05` (structural composition vs conventional single-equation OLS).
- **Cross-Country Generalization & Common-Shock Control:**
  - Country-specific estimation vs pooled estimation vs leave-one-country-out (LOCO) transfer across all 6 economies.
  - Explicit common global-factor control: decompose cross-country forecast gains into shared global Brent oil / common-factor effects vs idiosyncratic domestic inflation variance, preventing six economies hit by one global shock from being treated as six independent experiments.

---

## 7. Frozen Bounded Automated Discovery Boundaries

- **Base Model:** `T02_Conventional_NK_Supply`.
- **Bounded Search Space (6 constrained nonlinear interactions):** `oil_x_tight_capacity`, `deficit_x_tight_capacity`, `wage_x_tight_capacity`, `credit_x_tight_capacity`, `oil_x_wage_passthrough`, `deficit_x_oil_supply` (all dimensionally valid, accounting-consistent, lagged/temporally ordered, non-negative sign restricted).
- **Stage 1 (Strictly Pre-2020 US `1995Q1–2019Q4`):** HAC one-sided residual test + Benjamini–Hochberg FDR ($q \le 0.15$) + $\Delta\text{AICc} < -1.0$ + positive nested pre-2020 dev-validation RMSE gain (`2014Q1–2019Q4`).
- **Stage 2 (Independent Retrospective Evaluation):** Evaluate surviving candidates (or transparently report negative screening result plus diagnostic check of top dev candidate) ONCE on `2020Q1–2025Q4`. Any model modification proposed *after* inspecting 2020–2025 results is registered solely as a new untested hypothesis for prospective testing.
