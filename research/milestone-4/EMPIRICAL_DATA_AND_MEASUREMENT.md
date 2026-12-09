# Empirical Data Catalog and Measurement Ontology

**Executable Source of Truth:**
- Full series metadata & ontology definitions: [catalog.py](file:///Volumes/projects/formal_economics/research/milestone-4/src/m4/data/catalog.py)
- Reproducible downloader: [fetch.py](file:///Volumes/projects/formal_economics/research/milestone-4/src/m4/data/fetch.py)
- Offline validation & leak-free causal transformations: [prepare.py](file:///Volumes/projects/formal_economics/research/milestone-4/src/m4/data/prepare.py)
- Cryptographic SHA-256 data manifest (71 raw official files): [data_manifest.json](file:///Volumes/projects/formal_economics/research/milestone-4/data/data_manifest.json)
- Validation summary: [validation_summary.json](file:///Volumes/projects/formal_economics/research/milestone-4/data/processed/validation_summary.json)

**Exact Data Retrieval Timestamp (UTC):** `2026-12-09T00:58:38Z` (all endpoints public, official, unauthenticated, legally reproducible).

---

## 1. Economy Coverage and Institutional Regime Classification

We never silently equate a monetary union with sovereign national currency issuers:

| Code | Economy | Currency Regime | Sample Window | Complete Quarters | Institutional & Data Comparability Notes |
|---|---|---|---|---:|---|
| `US` | United States | `sovereign_fiat` | `1995Q1–2026Q3` | 127 | Rich NIPA fiscal decomposition (`FGRECPT`, `FGEXPND`, `Interest`, `Transfers`), 52 real-time ALFRED quarterly vintages (`2013Q4–2026Q3`), Philadelphia Fed SPF (`1993Q4–2026Q3`), direct `TCU` capacity utilization, `MICH` & `T5YIFR`. |
| `GBR` | United Kingdom | `sovereign_fiat` | `1995Q1–2026Q2` | 126 | Sovereign GBP issuer; IMF `NGDPRSAXDCGBQ`, BIS `WS_LONG_CPI` & `WS_CBPOL`, BIS debt/credit/NEER, OECD unemployment & wages. |
| `EA` | Euro Area | **`monetary_union`** | `1999Q1–2026Q3` | 111 | **Monetary union (EUR):** member treasuries do not individually issue EUR; fiscal policy decentralized across member states. Unemployment spliced cleanly from ECB `LFSI` (`2000Q1–2026Q3`) + FRED OECD (`1995–1999`, max overlap diff `0.10 pp`). No harmonized quarterly wage series in panel. |
| `CAN` | Canada | `sovereign_fiat` | `1995Q1–2026Q2` | 126 | Sovereign CAD commodity exporter; zero missing values `1995Q1–2025Q4`; no harmonized quarterly wage series in panel. |
| `AUS` | Australia | `sovereign_fiat` | `1995Q1–2026Q2` | 126 | Sovereign AUD commodity exporter; RBA inflation target midpoint `2.5%`; zero missing values `1995Q1–2025Q4`; OECD quarterly wages included. |
| `JPN` | Japan | `sovereign_fiat` | `1995Q1–2026Q3` | 127 | Sovereign JPY issuer; prolonged ZLB/QE/YCC regime. BIS `WS_CBPOL` had 41 missing quarters during BoJ monetary-base targeting (`1999Q1–2016Q3`), filled transparently with BoJ overnight call rate (`IRSTCI01JPM156N`). BIS general-gov debt starts `1997Q4` (11 initial missing quarters). |

---

## 2. Core Data Sources, Vintage Availability, and Accounting Verification

### 2.1 United States Rich Series (`US_rich_quarterly.csv`, 0 missing `1995Q1–2025Q4`)
- **Prices:** `CPIAUCSL` (SA CPI-U, primary), `CPIAUCNS` (NSA CPI, **52 ALFRED vintages**), `CPILFESL` (Core CPI), `PCEPI` (Headline PCE, **52 ALFRED vintages**), `PCEPILFE` (Core PCE, **52 ALFRED vintages**), `GDPDEF` (GDP Deflator).
- **Activity & Capacity:** `GDPC1` (Real GDP, **52 ALFRED vintages**), `GDP` (Nominal GDP), `UNRATE` (Unemployment, **52 ALFRED vintages**), `TCU` (Industrial Capacity Utilization, observable).
- **Labor & Conflict:** `ULCNFB` (Unit Labor Costs), `AHETPI` (Average Hourly Earnings), `PRS85006173` (Nonfarm Business Labor Share).
- **External / Energy:** `MCOILBRENTEU` (Brent Crude Oil, unrevised), `B021RG3Q086SBEA` (Import Price Deflator), `NBUSBIS` (BIS Broad NEER).
- **Fiscal & Debt:** `GFDEGDQ188S` (Gross Federal Debt/GDP), `QUSGAM770A` (BIS General-Gov Market-Value Debt/GDP), `FGRECPT` (Receipts), `FGEXPND` (Expenditures), `A091RC1Q027SBEA` (Interest Payments), `A084RC1Q027SBEA` (Federal Social Benefits/Transfers).
- **Monetary, Credit & Expectations:** `FEDFUNDS`, `GS10`, `QUSPAM770A` (BIS Private Credit/GDP, 2Q publication lag), `MICH` (Michigan 1Y survey, unrevised), `T5YIFR` (5Y5Y TIPS breakeven, 2003–2026), Philadelphia Fed `spf_medianLevel.xlsx` (through `2026Q4`).

### 2.2 Machine-Verified Data Validation Checks & Post-Review Measurement Audits
1. **US Nominal GDP Identity** ($GDP = GDPC1 \times GDPDEF / 100$): max relative error = **`0.000011`** (`1.1e-5`).
2. **US Primary Fiscal Balance Identity** ($S^{\text{prim}} - \text{Interest} = S^{\text{total}}$): max absolute error = `0.0` *(post-review caveat: this identity check is circular because `primary_surplus_gdp` was constructed from `total_surplus_gdp + gov_interest_gdp`)*.
3. **US Nominal Growth Identity** ($g^{\text{nom}} = g^{\text{real}} + \pi^{\text{def}}$): max discrepancy = **`0.0066 pp`**.
4. **BIS vs. FRED CPI Cross-Check:** `BIS WS_LONG_CPI` (`US`) YoY inflation correlates **`r = 1.000000`** with FRED `CPIAUCNS` YoY over `1995Q1–2025Q4`. *(Critical data hygiene catch: FRED `QUSN628BIS` was initially probed and rejected after inspecting values revealed it is BIS Residential Property Prices, not Consumer Prices!)*
5. **Oct 2025 US BLS Shutdown Gap:** `2025Q4` US `CPIAUCSL` and `UNRATE` had 2 published months instead of 3; setting quarterly aggregation minimum to `>= 2 months` cleanly preserves `2025Q4` while excluding partial 1-month `2026Q4`.
6. **Zero-Leakage Causal Filter Guarantee (Unconditional US):** Every gap and expectation series is strictly one-sided (`<= t`) and verified bit-for-bit invariant under post-`2016Q4` corruption (`test_strict_no_future_leakage_in_causal_filters_and_forecasts`).
7. **Post-Review Critical Measurement Defects Flagged for Milestone 5 ([DATA_AND_MEASUREMENT_AUDIT.md](file:///Volumes/projects/formal_economics/research/reviews/milestone-4/DATA_AND_MEASUREMENT_AUDIT.md)):**
   - **Cross-country `primary_surplus_gdp` WITHDRAWN for conditional runs:** In the 6-country panel, `primary_surplus_gdp` was inferred from BIS market-value debt, same-quarter CPI, and real GDP growth—creating non-fiscal denominator/valuation swings (UK `+57.9%` to `-84.9%` of GDP in 2020) and **leaking realized future inflation** into every conditional cross-country and LOCO run (`35%` of post-2020 variance in Canada from the $\pi_t$ term alone). Must be replaced with direct OECD/IMF cash-flow primary balances in Milestone 5.
   - **US Debt Concept:** `GFDEGDQ188S` includes intragovernmental trust-fund holdings rather than debt held by the public (`FYGFDPUN`).
   - **Expectations Measurement Defects:** `pi_exp_adaptive` hard-codes `0.60/0.15/0.25` 2% target anchoring in data construction (`C6`); `MICH` is a 12-month expectation used as a 1-quarter expectation (`E_t[pi_{t+1}]`, horizon mismatch).
   - **SPF Benchmark Caveats:** Matching origin $t$ to survey $t+1$ gives `SPF` a ~half-quarter nowcast information advantage at $h=1$ (survey taken mid-target-quarter); `B07` predictive SDs (`1.2` at $h=1$, `0.9` at $h=4$) were hard-coded rather than recursively estimated, so `B07` coverage/CRPS/log scores are not estimated quantities.
   - **ALFRED Real-Time PCE Target Mismatch:** Real-time runs were scored against first-release PCE while revised runs were scored against revised PCE—different targets, so the earlier "lower RMSE in real time" comparison is withdrawn.

---

## 3. Measurement Ontology (Observables vs. Latent Constructs)

| Concept | Observable or Latent? | Primary Operational Definition | Bridging Assumptions | Alternative Measurements Tested | Empirical Sensitivity Finding (`MODEL_TOURNAMENT_RESULTS.md`) |
|---|---|---|---|---|---|
| **Price Inflation** | **Observable** (index-dependent) | Annualized cumulative log-change $\frac{400}{h}\ln(P_{t+h}/P_t)$ of `CPIAUCSL` (US) / causal-SA `BIS WS_LONG_CPI` (6 countries) | Consumer basket represents aggregate price level; OER vs HICP differences across countries | Core CPI (`CPILFESL`), Headline PCE (`PCEPI`), Core PCE (`PCEPILFE`), ALFRED first-release vintages | **HIGH:** Model rankings flip between Headline CPI (structural competitive) and Core CPI / PCE / Core PCE (simple RW & AR(4) dominate!). ALFRED first-release PCE yields `0.13–0.21 pp` lower RMSE than revised PCE. |
| **Productive Capacity & Slack** | **Latent** (`u*`, `Y*`) | Strictly one-sided lagged 20Q median unemployment gap `u_gap = -(u_t - median(u_{t-20..t-1}))` | Slow-moving lagged median tracks NAIRU without future leakage | One-sided Hamilton (2018) GDP output gap (`y_gap_hamilton`); direct observable Industrial Capacity Utilization (`TCU`) | **HIGH:** Directly observable `TCU` (`cap_util_gap`) improved **every** structural model over `u_gap` on US CPI (`H08`: `2.581 → 2.413`). |
| **Inflation Expectations** | **Latent** | Cross-country: causal target-anchored adaptive $\pi_t^e = 0.60\pi_{t-1}^e + 0.15\pi_t + 0.25\pi^*$; US survey: one-sided de-biased `MICH` | Survey/adaptive proxies track firm price-setting expectations | `MICH` (`H09`/`H10`), `T5YIFR` (2003+), purely backward lag ($\psi = 0$) | **MODERATE-HIGH:** `H09` (MICH) slightly beat `T02` in `2020–2025` (`2.584` vs `2.678`, `p=0.38`) and diverges by **`+1.0 pp`** from anchored models prospectively for `2027–2028` (`3.02%` vs `2.04%`). |
| **Fiscal Backing vs. Fiscal Transfers** | **Transfers: Observable; Backing: Latent** | Observable NIPA primary deficit (`-s_prim`) & transfers; bounded FTPL proxy `unfunded = max(0, (-s_prim - d_bar) - gamma*(b - b_bar)) + 0.25*max(0, d_b)` | Current unfunded deficit & debt-ratio jump proxy expected PV of future surpluses only under persistent fiscal regimes (Lean `active_passive_same_path`!) | US NIPA primary balance vs debt-law-of-motion implied balance; BIS market-value debt (`QUSGAM770A`) vs face-value (`GFDEGDQ188S`) | **VERY HIGH:** Expected future surpluses cannot be observed directly; `phi_ftpl` was `0.00` pre-2020 and jumped to `0.18` only after pandemic deficits. |
| **Distributional Conflict** | **Targets Latent; Wages Observable** | `ULCNFB` / OECD hourly earnings growth + one-sided detrended `PRS85006173` labor share | Trailing historical labor share approximates firm/worker targets | `ULCNFB` (US) vs `AHETPI` / OECD hourly earnings (`GBR`, `AUS`, `JPN`) | **MODERATE:** `M4` helped US conditional 4Q RMSE (`+3.4%` LOMO) but unavailable harmonized for `CAN`/`EA`. |
| **Energy & Import Cost-Push** | **Observable** | Annualized q/q log-change of Brent crude (`MCOILBRENTEU`) + US `B021RG3Q086SBEA` / BIS NEER depreciation | Treated as cost-push inputs; partly endogenous to global demand | Local-currency NEER depreciation + global Brent oil | **LOW measurement uncertainty, HIGH regime contrast:** hurts unconditional forecasts (unpredictable future oil) but is the #1 conditional predictive driver across all 6 economies! |
| **Monetary & Credit Conditions** | **Rates/Credit Observable; `r*` Latent** | Policy rate (`FEDFUNDS`/`BIS CBPOL`), `r*` = training-window median real rate, BIS private credit/GDP change & debt service (`i*cr/100`) | Omits shadow QE at ZLB (`JPN`, `EA`, `US 2009–15`); BIS credit has 2Q publication lag | 10Y sovereign yields (`GS10`/`IRLTLT`), policy rate | **LOW** incremental sensitivity on inflation forecasts (`M8` private credit LOMO ≈ `0.00%`). |
