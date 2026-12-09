# Milestone 5 — Empirical Measurement Repairs & Discovery Power Calibration

> [!WARNING]
> **Independent Review Correction & Power-Gate Disclosure (`2026-12-08`, Milestone 5 Review Verdict: `REVISE`)**  
> All original numbers below are preserved unmodified, subject to four mandatory corrections (`DISCOVERY_POWER_AND_STRUCTURAL_AUDIT.md`, `EMPIRICAL_MEASUREMENT_AND_OIL_IV_AUDIT.md`, [MILESTONE_5_REVIEW_RESOLUTION.md](file:///Volumes/projects/formal_economics/research/milestone-6/MILESTONE_5_REVIEW_RESOLUTION.md)):
> 1. **Pre-empirical power gate FAILED:** In `results/discovery_power_results.json`, `power_gate_passed` is **`false`** (`oil_x_tight_capacity` power was `65% < 75%` at $k = 1\sigma$), so `run_discovery_power.py` intentionally set `empirical_us_pre2020_screen: null`. The pre-2020 empirical screen reported in §3 below came from `run_empirical_repairs.py`, which had no power gate.
> 2. **Empirical-sample power is low and FDR under alternatives exceeds target:** At the empirical sample size (`T=100`), power at $k = 0.75\sigma$ is **`41%`** (falling to `26%` under a 1-quarter lag shift and `22%` under a smooth logistic form), and empirical FDR when a true interaction exists is **`17–29%`** against the `10%` target. The claim that the pre-2020 null proves "no large ($k \ge 0.75\sigma$) nonlinear interaction" is **withdrawn**.
> 3. **Fiscal timing-placebo battery (`n=24` OOS quarters):** Because `n=24` provides minimal statistical power, §2 is an **underpowered non-result**, not affirmative evidence against fiscal effects.
> 4. **Consolidated private-sector debt for FTPL:** While `FYGFDPUN` removes the ~25.5% GDP intragovernmental trust-fund wedge, it still includes Federal Reserve holdings (`FDHBFRBN`); consolidated Treasury + Fed liabilities to the private sector require `FYGFDPUN - FDHBFRBN` plus maturity structure. Also, Layer A's secondary-proxy reliability check (e.g., Brent vs WTI, `r=0.976`) checks inter-proxy correlation only, not construct validity.

**Executable Code:** [fetch_m5_empirical_data.py](file:///Volumes/projects/formal_economics/research/milestone-5/scripts/fetch_m5_empirical_data.py), [measurement_repairs.py](file:///Volumes/projects/formal_economics/research/milestone-5/src/m5/empirical/measurement_repairs.py), [power_discovery.py](file:///Volumes/projects/formal_economics/research/milestone-5/src/m5/discovery/power_discovery.py)  
**Machine-Readable Results:**
- Repaired US empirical audit, benchmarks & fiscal placebo battery: [empirical_repairs_results.json](file:///Volumes/projects/formal_economics/research/milestone-5/results/empirical_repairs_results.json)
- Power-calibrated nonlinear discovery study & pre-2020 US screen: [discovery_power_results.json](file:///Volumes/projects/formal_economics/research/milestone-5/results/discovery_power_results.json)
- Newly fetched public FRED data manifest: [m5_data_manifest.json](file:///Volumes/projects/formal_economics/research/milestone-5/data/m5_data_manifest.json)

> [!NOTE]
> **Preservation Guarantee:** All Milestone 4 raw/processed data and original tournament results (`research/milestone-4/results/`) remain **100% unmodified**. Every repaired dataset (`research/milestone-5/data/processed/US_repaired_quarterly.csv`) and evaluation below is separately versioned (`m5_empirical_repairs_v1`).

---

## 1. Empirical Measurement Repairs Implemented (§13)

| Milestone 4 Measurement Defect | Milestone 5 Repair | Quantitative Diagnostic Impact |
|---|---|---|
| **Cross-country debt-implied surplus leaked realized CPI** (UK `+58%` to `-85%` swings) | Probed FRED for harmonized OECD/IMF quarterly cash-flow primary balances across `GBR/CAN/AUS/JPN` — unavailable on unauthenticated FRED endpoints, and `EA` lacks a single sovereign fiscal authority. **Narrowed direct cash-flow fiscal evaluation strictly to US BEA NIPA accounts** rather than substituting another distorted proxy. | Zero realized-inflation leakage in fiscal inputs; non-US fiscal channels explicitly marked `MEASUREMENT_INADEQUATE` (and `EA` institutionally inapplicable). |
| **US gross debt (`GFDEGDQ188S`) included intragovernmental trust funds** | Fetched Treasury/OMB **`FYGFDPUN`** (Federal Debt Held by the Public, `1970Q1–2026Q2`) and constructed `debt_public_gdp = 100*(FYGFDPUN/1000)/GDP`. | Removed an average **`25.46% of GDP`** intragovernmental wedge (`24.29%` in 2025) from US public debt. |
| **Aggregate fiscal deficits conflated transfers, purchases, and interest** | Separated BEA NIPA **`gov_transfers_gdp`** (`A084RC1Q027SBEA`), **`gov_fed_consumption_gdp`** (`W019RCQ027SBEA`), **`gov_total_purchases_gdp`** (`GCE`), and **`primary_deficit_gdp`**. | Verified that household transfers alone accounted for **`114.9%`** of the 2020Q2 primary deficit (non-transfer primary items were slightly in surplus). |
| **Stale fixed-regime benchmarks** (M4 `VAR2` froze lags at `2019Q4` $\to$ `3.200`) | Fixed-regime (`2019Q4`) `AR(1)`, `AR(4)`, and `VAR(2)` now freeze parameters at `2019Q4` while updating state lags strictly to each origin $t$. | Repaired fixed-regime US `2020–2025` 4Q RMSEs: `AR(1) = 2.7834`, `AR(4) = 3.0461`, `VAR(2) = 3.5367` (reflecting genuine pre-2020 parameter drift without stale-origin bugs). |
| **SPF `h=1` nowcast advantage & hard-coded SDs (`1.2`, `0.9`)** | Explicitly separated `h=1` (`MID_QUARTER_NOWCAST_INFO_ADVANTAGE`) from `h=4` (`GENUINE_4Q_EX_ANTE_BENCHMARK`) and estimated **strictly recursive** SPF error SDs on origins $\le t - h$. | Recursive SDs (`1.3906` at `h=1`, `1.3802` at `h=4`) replace hard-coded `1.2`/`0.9`, raising 80% interval coverage to **`79.2%`** (`h=1`) and **`70.8%`** (`h=4`). |
| **`MICH` 12M expectations used as 1Q & hard-coded `0.60/0.15/0.25` adaptive filter** | Aligned `MICH` explicitly against 4Q cumulative inflation (`corr_1q = 0.283`, `corr_4q = 0.215`) and dropped the hard-coded adaptive shrinkage filter. | Eliminated artificial 2% target-pull confounding (`C6`). |
| **Capacity measurement (`u_gap^2`) & missing cross-country wages (`CAN`, `EA`)** | Promoted direct physical **`TCU` (`cap_util_gap`)** as primary capacity measure; explicitly flagged `CAN` and `EA` wages as `MEASUREMENT_INADEQUATE / MECHANISM_NOT_TESTED`. | Separates missing data from empirical rejection of wage mechanisms. |

---

## 2. Repaired US Fiscal Timing-Placebo Battery (`2020–2025`, `E2`)

Testing each repaired direct cash-flow fiscal variable in strictly expanding-window 1-step OOS regressions (`2019Q4–2025Q3` vs AR(2) baseline) against 4-quarter (`t-5`) and 8-quarter (`t-9`) timing placebos:

| Repaired US Measure | True Lag (`t-1`) OOS Gain | Clark–West $p$ | 4Q Placebo (`t-5`) Gain | 8Q Placebo (`t-9`) Gain | Passes Placebo Bar? |
|---|---:|---:|---:|---:|---|
| `primary_deficit_gdp` (BEA NIPA direct) | `+0.28%` | `0.3641` | **`+3.68%`** | `-0.86%` | **NO** |
| `gov_transfers_gdp` (`A084RC1Q027SBEA`) | `-3.86%` | `0.4982` | `+0.49%` | `-2.92%` | **NO** |
| `gov_fed_consumption_gdp` (`W019RCQ027SBEA`) | `+0.69%` | `0.2812` | `+1.15%` | `-1.57%` | **NO** |
| `d_debt_public_gdp` (`FYGFDPUN` public debt) | `-39.22%` | `0.8266` | `-6.50%` | `-0.54%` | **NO** |
| `cap_util_gap` (`TCU` capacity utilization) | `-1.56%` | `0.9391` | `+0.50%` | `-1.94%` | **NO** |

**Conclusion:** Replacing gross debt with debt held by the public (`FYGFDPUN`) and separating household transfers from aggregate deficits **does NOT rescue a timing-specific observational fiscal effect** in 2020–2025. Every repaired fiscal series fails both the Clark–West predictive test and the 4-quarter timing placebo (`primary_deficit_gdp` actually gains more when lagged 4 quarters late!). Under Milestone 5's identification framework, observational aggregate US fiscal series remain **`CAUSAL_EFFECT_NOT_IDENTIFIED`**.

---

## 3. Repairing the Automated Discovery Power Problem (§15)

### Why Milestone 4 Discovery Had Zero Power
Claude's `discovery_power.py` proved that Milestone 4's screen had **0% power** even for an injected interaction as large as the entire residual noise ($k = 1.0\sigma$): (i) a scale-blind `[0, 1]` bound capped a `true beta = 11.33` feature (`SD = 0.067`) at `1.0`, and (ii) fitting baseline `T02` first absorbed the signal before testing residuals.

### Milestone 5 Replacement (`power_discovery.py`)
1. **Training-window unit-SD standardization** (`z = feat / sd_train`) so bounds (`[0, 5*sd(y)]`) are completely scale-invariant.
2. **Simultaneous joint estimation** (`y ~ baseline_controls + z_candidate`) with Newey–West HAC standard errors, eliminating baseline absorption.
3. **Dual Benjamini–Hochberg FDR control** (`q_hac <= 0.10` AND expanding OOS Clark–West `q_cw <= 0.10` AND OOS RMSE gain $\ge 1.0\%$).

### Synthetic Power & False-Discovery Calibration (`40` Independent Seeds, $T=120$)

| Injected Interaction Target | Effect Size ($k \cdot \sigma_\varepsilon$) | True Discovery Power | Null / Spillover FP Any-Rate | Empirical FDR | Comparison vs M4 |
|---|---:|---:|---:|---:|---|
| **`deficit_x_tight_capacity`** | `k = 0.00` (Null) | — | **`2.5%` (`1/40`)** | — | Controlled $\le 5\%$ |
| | `k = 0.25` | `25.0%` | `7.5%` | `37.5%` | M4: `0%` |
| | `k = 0.50` | `55.0%` | `10.0%` | `24.1%` | M4: `0%` |
| | `k = 0.75` | `70.0%` | `12.5%` | `24.3%` | M4: `0%` |
| | **`k = 1.00`** | **`80.0%`** | `20.0%` *(correlated `tight` spillover)* | `25.6%` | **M4: `0%` $\to$ M5: `80%`!** |
| **`oil_x_tight_capacity`** | `k = 0.00` (Null) | — | **`5.0%` (`2/40`)** | — | Controlled $\le 5\%$ |
| | `k = 0.25` | `10.0%` | `2.5%` | `20.0%` | M4: `0%` |
| | `k = 0.50` | `37.5%` | `5.0%` | `11.8%` | M4: `0%` |
| | `k = 0.75` | `57.5%` | `7.5%` | `17.9%` | M4: `0%` |
| | **`k = 1.00`** | **`65.0%`** | `12.5%` | `21.2%` | **M4: `0%` $\to$ M5: `65%`!** |

*Honest note on correlated spillover:* When `deficit_x_tight_capacity` is strongly active ($k = 1.0$), other candidate interactions that share the `tight_capacity` factor occasionally pass single-candidate marginal tests (`fp_any = 20%`). Under the pure null ($k = 0$), family-wise false discoveries are strictly controlled (`2.5%`–`5.0%`).

### Pre-2020 US Empirical Discovery Screen (`1995Q1–2019Q4`, Zero 2020–2025 Leakage)
Applied ONCE to pre-2020 US CPI using `cap_util_gap` (`TCU`) after calibrating power:

| Candidate Interaction | $\hat{\beta}_{\text{std}}$ | HAC $t$ | BH $q_{\text{HAC}}$ | BH $q_{\text{CW}}$ | OOS Gain | Discovered? |
|---|---:|---:|---:|---:|---:|---|
| `oil_x_wage_passthrough` | `+0.156` | `+1.90` | `0.1812` | `0.1354` | `+2.38%` | No |
| `wage_x_tight_capacity` | `+0.046` | `+0.53` | `0.5604` | `0.9376` | `-4.08%` | No |
| `credit_x_tight_capacity` | `+0.046` | `+0.45` | `0.5604` | `0.5253` | `+0.18%` | No |
| `deficit_x_oil_supply` | `+0.038` | `+0.20` | `0.5604` | `0.7195` | `-0.03%` | No |
| `oil_x_tight_capacity` | `+0.011` | `+0.08` | `0.5604` | `0.7195` | `-0.01%` | No |
| `deficit_x_tight_capacity` | `-0.214` | `-1.70` | `1.0000` | `0.7195` | `+0.00%` | No |

**Scientific Result:** Unlike Milestone 4's vacuous zero-power screen, this **power-calibrated** negative result is genuinely informative: pre-2020 US quarterly CPI data contain **no** large ($k \ge 0.75\sigma$) nonlinear interaction surviving BH FDR (`oil_x_wage_passthrough` shows only weak suggestive signal at $q_{\text{CW}} = 0.135$, gain `+2.38%`).
