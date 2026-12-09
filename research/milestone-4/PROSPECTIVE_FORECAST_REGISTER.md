# Prospective Forecast Register (Version 1.0.0)

**Status:** **IMMUTABLE REGISTERED RECORD** — Committed in an identifiable standalone Git commit. Original predictions must **never** be modified after publication; subsequent updates must be registered as new versioned files (`v2.0.0`, etc.).  
**Forecast Generation Date (UTC):** `2026-12-09T01:18:36Z` (local date: `2026-12-08`)  
**Exact Data Pull Date (ALFRED/FRED/BIS/ECB/SPF):** `2026-12-09T00:58:38Z` (per [data_manifest.json](file:///Volumes/projects/formal_economics/research/milestone-4/data/data_manifest.json))  
**Protocol Commit Reference:** `b350886` (`EXPERIMENTAL_PROTOCOL.md`)  
**Machine-Readable Forecast Files:**
- [prospective_forecasts.json](file:///Volumes/projects/formal_economics/research/milestone-4/results/prospective_forecasts.json) (84 registered records)
- [prospective_forecasts.csv](file:///Volumes/projects/formal_economics/research/milestone-4/results/prospective_forecasts.csv)

---

## 1. Epistemic Timing Distinction (Nowcast vs. Genuine Future Predictions)

Generated on **2026-12-08** (during calendar quarter `2026Q4`):
- **Nowcast / Unreleased Historical (`<= 2026Q3`):** Quarters whose calendar dates already closed prior to 2026-12-08 but whose official quarterly GDP/CPI releases have not yet been published for countries with a `2026Q2` cutoff (`GBR`, `CAN`, `AUS` at `h=1Q` → `2026Q3`).
- **Nowcast / In-Progress Quarter (`2026Q4`):** The current quarter in progress as of 2026-12-08 (`US`, `EA`, `JPN` at `h=1Q`).
- **Genuine Prospective Future (`2027Q1–2028Q3`):** Calendar quarters strictly in the future relative to 2026-12-08. Every `h=2..8Q` US forecast (`2027Q1–2028Q3`) and every `h=4Q/8Q` international forecast (`2027Q2–2028Q3`) is a **genuine prospective prediction**.

**No Retroactive Excuses Policy:** Unconditional forecasts below will be scored strictly as registered when official ALFRED/FRED/BIS releases arrive on the scheduled evaluation dates. Unexpected geopolitical, energy, or policy shocks do **not** invalidate a failed unconditional forecast.

---

## 2. United States Unconditional Prospective Predictions (Origin: `2026Q3`)

**Target:** Cumulative $h$-quarter annualized `CPIAUCSL` inflation $\frac{400}{h}\ln(P_{t+h}/P_t)$ (%).  
**Information Set:** Strictly US data through `2026Q3` (`CPIAUCSL`, `UNRATE`, `GDPC1`, `FEDFUNDS`, `GS10`, `FGRECPT`, `FGEXPND`, `GFDEGDQ188S`, `QUSPAM770A`, `MCOILBRENTEU`, `B021RG3Q086SBEA`, `ULCNFB`, `PRS85006173`, `MICH`). No conditioning on future inputs.  
**Benchmarks at `2026Q3` Origin:**
- Atkeson-Ohanian 4Q Random Walk (`B01b`): **`3.40%`** (all horizons)
- `AR(4)` (`B04`): **`2.47%`** (`4Q`), **`2.50%`** (`8Q`)
- Philadelphia Fed **SPF `2026Q4` Survey** (information-matched to `2026Q3` origin): **`2.80%`** (`4Q` cumulative through `2027Q3`)

### 2.1 Primary Horizons (`h = 4Q` Prospective `2027Q3`, `h = 8Q` Prospective `2028Q3`)

| Model ID | Horizon | Target End | Epistemic Timing | Point (%) | 80% PI (%) | 95% PI (%) | Implied Debt/GDP (%) | Implied Unemp (%) | Implied Fed Funds (%) | Eval Date |
|---|---:|---|---|---:|---|---|---:|---:|---:|---|
| `T02_Conventional_NK_Supply` | 4Q | `2027Q3` | **GENUINE FUTURE** | **2.04** | `[0.36, 3.76]` | `[-0.68, 5.00]` | 122.0 | 4.26 | 3.34 | 2027-11-14 |
| `T02_Conventional_NK_Supply` | 8Q | `2028Q3` | **GENUINE FUTURE** | **2.05** | `[0.71, 3.50]` | `[0.15, 4.17]` | 122.5 | 4.45 | 3.03 | 2028-11-14 |
| `H02_Nonlinear_PC_Supply_Exp` | 4Q | `2027Q3` | **GENUINE FUTURE** | **2.02** | `[0.34, 3.77]` | `[-0.71, 5.00]` | 124.0 | 4.26 | 3.33 | 2027-11-14 |
| `H02_Nonlinear_PC_Supply_Exp` | 8Q | `2028Q3` | **GENUINE FUTURE** | **2.03** | `[0.68, 3.51]` | `[0.13, 4.15]` | 126.6 | 4.45 | 3.03 | 2028-11-14 |
| `H03_SFC_Fiscal_Supply_Exp` | 4Q | `2027Q3` | **GENUINE FUTURE** | **2.05** | `[0.36, 3.76]` | `[-0.67, 5.00]` | 123.3 | 3.99 | 3.37 | 2027-11-14 |
| `H03_SFC_Fiscal_Supply_Exp` | 8Q | `2028Q3` | **GENUINE FUTURE** | **2.05** | `[0.71, 3.52]` | `[0.16, 4.18]` | 124.9 | 3.99 | 3.16 | 2028-11-14 |
| `T06_FTPL_Inspired_Sticky_Supply` | 4Q | `2027Q3` | **GENUINE FUTURE** | **2.11** | `[0.46, 3.80]` | `[-0.57, 4.93]` | 123.9 | 4.26 | 3.36 | 2027-11-14 |
| `T06_FTPL_Inspired_Sticky_Supply` | 8Q | `2028Q3` | **GENUINE FUTURE** | **2.19** | `[0.85, 3.67]` | `[0.26, 4.35]` | 126.2 | 4.45 | 3.09 | 2028-11-14 |
| `H08_Full_Composite_8Mech` | 4Q | `2027Q3` | **GENUINE FUTURE** | **2.13** | `[0.24, 3.95]` | `[-0.61, 4.66]` | 123.0 | 3.91 | 3.33 | 2027-11-14 |
| `H08_Full_Composite_8Mech` | 8Q | `2028Q3` | **GENUINE FUTURE** | **2.17** | `[0.82, 3.47]` | `[0.07, 4.14]` | 124.0 | 3.80 | 3.19 | 2028-11-14 |
| `H09_US_Survey_Exp_NK_Supply` | 4Q | `2027Q3` | **GENUINE FUTURE** | **3.02** | `[1.13, 4.89]` | `[0.01, 6.34]` | 122.7 | 4.25 | 3.56 | 2027-11-14 |
| `H09_US_Survey_Exp_NK_Supply` | 8Q | `2028Q3` | **GENUINE FUTURE** | **3.00** | `[1.42, 4.78]` | `[0.64, 5.58]` | 124.3 | 4.46 | 3.42 | 2028-11-14 |

*(Note: 1-quarter publication-lagged Treasury/BIS debt and credit stocks at `2026Q3` are carried forward strictly 1 quarter from `2026Q2` actuals. All intermediate horizons `h = 1, 2, 3, 5, 6, 7` are stored verbatim in [prospective_forecasts.csv](file:///Volumes/projects/formal_economics/research/milestone-4/results/prospective_forecasts.csv).)*

### Key Falsifiable Prospective Divergence (`2027Q3–2028Q3`)
There is a clean **~0.9–1.0 percentage point prospective separation** across mechanisms:
- **Anchored-target expectations models (`T02`, `H02`, `H03`)** predict US inflation returns to **`2.02%–2.05%`** by `2027Q3–2028Q3` (below `SPF 2026Q4` at `2.80%` and `RW-AO` at `3.40%`).
- **Fiscal-valuation models (`T06`, `H08`)** predict modestly higher inflation at **`2.11%–2.19%`** due to elevated debt and primary deficits (`+0.07–0.14 pp` above `T02`).
- **Direct household survey expectations (`H09_US_Survey_Exp_NK_Supply`, driven by `MICH`)** predicts inflation remains elevated at **`3.02%`** through `2027Q3` and **`3.00%`** through `2028Q3` (closer to `SPF` `2.80%` and `RW-AO` `3.40%`).
- Realized `2027Q3` and `2028Q3` CPI will directly adjudicate whether household survey expectations carry genuine forward-looking predictive content or reflect persistent upward survey bias.

---

## 3. Explicitly Labeled Conditional Stress Scenario (US, NOT an Unconditional Forecast)

**Conditioning Assumptions:** Exogenous Brent oil jumps `+60%` annualized in `2026Q4–2027Q1` then `0%`; import prices jump `+10%` for 2 quarters; US primary fiscal deficit widens by `+2.0%` of GDP for 4 quarters. Scored **only** as a conditional replay benchmark, never compared against unconditional SPF/RW.

| Model ID | Horizon | Target End | Conditional Point (%) | 80% PI (%) | Delta vs Unconditional (pp) |
|---|---:|---|---:|---|---:|
| `T02_Conventional_NK_Supply` | 4Q | `2027Q3` | **2.95** | `[1.99, 3.94]` | `+0.91` |
| `T02_Conventional_NK_Supply` | 8Q | `2028Q3` | **2.38** | `[1.64, 3.14]` | `+0.34` |
| `H03_SFC_Fiscal_Supply_Exp` | 4Q | `2027Q3` | **2.96** | `[2.00, 3.94]` | `+0.92` |
| `H03_SFC_Fiscal_Supply_Exp` | 8Q | `2028Q3` | **2.39** | `[1.64, 3.15]` | `+0.34` |
| `T06_FTPL_Inspired_Sticky_Supply` | 4Q | `2027Q3` | **2.99** | `[2.03, 3.98]` | `+1.01` |
| `T06_FTPL_Inspired_Sticky_Supply` | 8Q | `2028Q3` | **2.35** | `[1.57, 3.19]` | `+0.32` |

---

## 4. International Unconditional Prospective Predictions (`h = 4Q`, Genuine Future)

Target: Cumulative 4-quarter annualized `BIS WS_LONG_CPI` causal-SA inflation (%). Full `h = 8Q` records in [prospective_forecasts.csv](file:///Volumes/projects/formal_economics/research/milestone-4/results/prospective_forecasts.csv).

| Economy | Regime | Origin Cutoff | Target End (4Q) | `T02` Point (%) [80% PI] | `T06` Point (%) | `RW-AO` Bench (%) | `AR(4)` Bench (%) | Eval Date |
|---|---|---|---|---|---:|---:|---:|---|
| **United Kingdom (`GBR`)** | `sovereign_fiat` | `2026Q2` | `2027Q2` | **2.13** `[0.41, 3.91]` | 2.13 | 2.58 | 2.98 | 2027-08-14 |
| **Euro Area (`EA`)** | **`monetary_union`** | `2026Q3` | `2027Q3` | **1.70** `[0.06, 3.33]` | 1.70* | 2.89 | 2.69 | 2027-11-14 |
| **Canada (`CAN`)** | `sovereign_fiat` | `2026Q2` | `2027Q2` | **2.39** `[0.74, 4.00]` | 2.39 | 2.88 | 2.34 | 2027-08-14 |
| **Australia (`AUS`)** | `sovereign_fiat` | `2026Q2` | `2027Q2` | **2.63** `[0.76, 4.45]` | 2.61 | 3.79 | 2.84 | 2027-08-14 |
| **Japan (`JPN`)** | `sovereign_fiat` | `2026Q3` | `2027Q3` | **1.02** `[-0.37, 2.38]` | 1.02 | 1.81 | 1.37 | 2027-11-14 |

*\*Euro Area `T06` carries institutional scope caveat (`monetary_union`). Note that across `GBR`, `EA`, `CAN`, `JPN`, estimated `phi_ftpl ≈ 0` on full historical samples, so `T02` and `T06` coincide tightly.*

---

## 5. Frozen Scoring Procedure (2027–2028)

On each scheduled evaluation date (`2027-08-14`, `2027-11-14`, `2028-08-14`, `2028-11-14`):
1. Pull first-release ALFRED/FRED (`CPIAUCSL`/`CPIAUCNS`) and BIS (`WS_LONG_CPI`) realizations.
2. Compute exact realized cumulative $h$-quarter log-annualized inflation $\frac{400}{h}\ln(P_{t+h}/P_t)$.
3. Score every registered forecast using MAE, RMSE, bias, 80% and 95% empirical interval coverage, Gaussian CRPS, and negative log predictive density against the frozen `RW-AO`, `AR(4)`, and `SPF 2026Q4` benchmarks.
4. Append realized scores in a separate scoring ledger without modifying this file or `results/prospective_forecasts.json`/`.csv`.
