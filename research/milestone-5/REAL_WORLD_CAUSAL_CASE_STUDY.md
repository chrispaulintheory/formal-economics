# Milestone 5 — Real-World Causal Identification Case Study: External Energy-Supply Shocks and US Inflation

> [!WARNING]
> **Independent Review Correction & Claim Qualification (`2026-12-08`, Milestone 5 Review Verdict: `REVISE`)**  
> The original study, code, and machine-readable JSON results below are **preserved unmodified** (and independently reproduced to 4 decimal places in `research/reviews/milestone-5/outputs/oil_iv_audit.json`). However, following Claude's audit (`EMPIRICAL_MEASUREMENT_AND_OIL_IV_AUDIT.md`) and [MILESTONE_5_REVIEW_RESOLUTION.md](file:///Volumes/projects/formal_economics/research/milestone-6/MILESTONE_5_REVIEW_RESOLUTION.md), the following claims in this document are **formally withdrawn or qualified**:
> - **Withdrawn — "OLS is confounded by global demand / IV eliminates the bias":** Naive OLS lies inside the IV 95% CI in every audited specification for Headline CPI and Core CPI; IV and OLS are statistically indistinguishable here.
> - **Withdrawn — "Core CPI unaffected / IV = 0":** Core CPI 95% Anderson–Rubin sets are wide (e.g., `[-0.43, +0.25]%` at `h=4`), so statistical insignificance does **not** establish a zero effect.
> - **Withdrawn — "INDPRO negative control passes":** The `INDPRO` `h=1` 95% Anderson–Rubin set is `[-0.38, +2.09]%`, spanning both negative supply-shock and positive demand-shock responses; it is uninformative rather than a passing negative control.
> - **Qualified — Headline CPI at `h=4`:** Fragile to coding and sample choices — insignificant under equal `±1` event weights (`p=0.15`, `F=5.1`), dropping 2022 (`p=0.13`, `F=6.3`), or dropping Katrina+2020+2022 (`p=0.22`), and the AR set includes zero when Katrina is dropped (`[-0.08, +0.57]`).
> - **Qualified — Instrument & Certificate Validity:** `Z_oil_supply` uses discretionary judgment weights selected with knowledge of price outcomes, includes a US domestic hurricane (`2005Q3` Katrina/Rita, violating external exclusion), miscodes `2020Q1` COVID (dropping 2020 raises `F` from `10.8` to `37.3`), includes bundled `2022Q1–Q2` war/sanctions shocks, has a borderline lead placebo (`p=0.0709`), and controls for contemporaneous `IGREA` (potential bad control). Furthermore, `CERT_US_OIL_LPIV_SUPPLY`'s `"PROVEN_UNIQUE_UNDER_ASSUMPTIONS"` label is withdrawn as vacuous (Milestone 5's certificate function did not verify graph exclusion).
> - **Sole Robust Surviving Finding:** **Headline CPI at `h=0..2` (`+0.3%` to `+0.4%` per `+10%` oil, with 95% Anderson–Rubin sets excluding zero across every audited specification and subsample)** survives and matches established literature magnitudes (Känzig 2021), conditional on the instrument's identification assumptions.

**Executable Code:** [oil_supply_case_study.py](file:///Volumes/projects/formal_economics/research/milestone-5/src/m5/empirical/oil_supply_case_study.py), [run_real_world_case_study.py](file:///Volumes/projects/formal_economics/research/milestone-5/scripts/run_real_world_case_study.py)  
**Machine-Readable Output & Certificates:** [real_world_oil_case_study.json](file:///Volumes/projects/formal_economics/research/milestone-5/results/real_world_oil_case_study.json)  
**Sample:** US quarterly data, `1990Q1–2026Q2` ($N = 146$ quarters; 100% reproducible public FRED/EIA/BLS/Dallas Fed data)

---

## 1. Why This Case Was Selected (§16)

Among the four candidate real-world questions, **"How do externally generated energy-price shocks affect US domestic inflation?"** combines the highest economic salience with a credible, established econometric identification design (Hamilton 2003; Kilian 2009 AER; Stock & Watson 2018 EJ; Baumeister & Hamilton 2019 AER; Känzig 2021 AER) and a razor-sharp **confounding vs. causal mechanism test**:
- **The core confounding threat:** Raw crude oil prices (`MCOILBRENTEU`) rise during BOTH (i) **external oil-supply disruptions** (wars, embargoes, OPEC+ cuts) AND (ii) **global aggregate demand booms** (Kilian 2009). Naive OLS regressions conflate these two opposite macroeconomic shocks!
- **The distinctive negative-control test:** A global demand boom raises oil prices, Core CPI, AND **US Industrial Production (`INDPRO`)** together. An adverse **external oil-supply shock** raises Energy PPI and Headline CPI while leaving `INDPRO` **flat or negative**!

---

## 2. Formal Specification of the Causal Estimand & Identification Design

- **Precise Causal Estimand:** Cumulative impulse response $\theta_h = \frac{\partial (100 \cdot \ln Y_{t+h} - 100 \cdot \ln Y_{t-1})}{\partial (\Delta \ln P^{\text{oil}}_t)} \times 10$ across horizons $h \in \{0, 1, 2, 3, 4, 6, 8\}$ quarters to an **exogenous +10% crude-oil price increase** driven strictly by external geopolitical/OPEC supply disruptions.
- **Outcomes Evaluated:** Headline CPI (`CPIAUCSL`), Core CPI (`CPILFESL`), Core PCE (`PCEPILFE`), PPI Energy (`PPIENG`, intermediate mediator), Michigan 1Y Household Expectations (`MICH`), and US Industrial Production (`INDPRO`, negative-control discriminator).
- **Identifying Variation (`Z_oil_supply`):** 19 documented international geopolitical & OPEC oil-supply shock quarters (`1990Q3–Q4` Iraq–Kuwait invasion, `1991Q1` Desert Storm release, `1999Q2` OPEC cut, `2002Q4–2003Q1` Venezuela strike / Iraq War, `2005Q3` Katrina/Rita, `2011Q1–Q2` Libya, `2014Q4–2015Q1` OPEC Thanksgiving flood, `2016Q4` OPEC+ Vienna cut, `2018Q2` Iran sanctions, `2019Q3` Abqaiq attack, `2020Q1–Q2` Russia–Saudi price war & historic OPEC+ cut, `2022Q1–Q2` Russia–Ukraine invasion & embargo, `2023Q3` OPEC+ voluntary cuts), explicitly controlling for **Kilian's Index of Global Real Economic Activity (`IGREA`)** plus pre-shock US inflation, `u_gap`, `FEDFUNDS`, and lagged oil.
- **Estimator:** Jordà (2005) Local Projections estimated via `linearmodels.iv.IV2SLS` (Stock & Watson 2018 LP-IV) with Bartlett Newey–West HAC standard errors (bandwidth $\max(4, h+2)$), compared head-to-head with naive observational LP-OLS.
- **Formal Certificates (DoWhy + Z3):**
  - `CERT_US_OIL_OBS_ONLY` (`observational_only`): **`identified = False`** (`PROVEN_OBSERVATIONALLY_EQUIVALENT` due to open backdoor path `pi_oil <- U_global_demand -> pi`).
  - `CERT_US_OIL_LPIV_SUPPLY` (`local_projection_external_shock` with `Z_oil_supply`): **`identified = True`** (`PROVEN_UNIQUE_UNDER_ASSUMPTIONS` via IV, explicitly conditional on the untestable exclusion restriction!).

---

## 3. Main Empirical Results: LP-IV vs. Naive Observational LP-OLS (Per +10% Oil Price Shock)

**Instrument Validity Diagnostics:** First-stage $F = 10.7$–$10.9$ at $h=0..2$ ($F = 10.0$ at $h=4$; $F = 28.3$–$34.6$ in `1990–2019` pre-2020 subsample!). Lead-placebo test ($Z_{t+1}, Z_{t+2} \to \pi_t$): Wald $= 5.29$, $p = 0.0709$ (**passed** at $\alpha = 0.05$).

| Outcome (Cumulative Response per +10% Oil Shock) | Horizon | **LP-IV Effect** (SE) | LP-IV $p$ | Anderson–Rubin $p$ | **Naive LP-OLS** (p) | Scientific Contrast |
|---|---:|---:|---:|---:|---:|---|
| **Energy PPI (`PPIENG`, %)** | `h=0` | **`+4.350%`** (`0.593`) | `0.0000` | `0.0002` | `+3.823%` (`0.0000`) | Immediate intermediate cost jump |
| *(mediator)* | `h=1` | **`+8.129%`** (`1.960`) | `0.0000` | `0.0000` | `+5.337%` (`0.0000`) | Peak wholesale energy pass-through |
| | `h=4` | **`+5.510%`** (`1.724`) | `0.0014` | `0.0100` | `+4.076%` (`0.0000`) | Persistent energy-cost level shift |
| **Headline CPI (`CPIAUCSL`, %)** | `h=0` | **`+0.207%`** (`0.047`) | `0.0000` | `0.0128` | `+0.224%` (`0.0000`) | Direct energy-basket impact |
| | `h=1` | **`+0.426%`** (`0.100`) | `0.0000` | `0.0000` | `+0.339%` (`0.0000`) | Peak cumulative headline effect |
| | `h=4` | **`+0.368%`** (`0.126`) | `0.0035` | `0.0473` | `+0.362%` (`0.0000`) | ~0.37 pp 1-year CPI pass-through |
| | `h=8` | `+0.278%` (`0.229`) | `0.2238` | `0.3485` | `+0.313%` (`0.0111`) | Uncertainty widens by year 2 |
| **Michigan 1Y Exp (`MICH`, pp)** | `h=0` | **`+0.151 pp`** (`0.049`) | `0.0021` | `0.0327` | `+0.130 pp` (`0.0002`) | Immediate gasoline-salience jump |
| | `h=1` | **`+0.189 pp`** (`0.044`) | `0.0000` | `0.0132` | `+0.174 pp` (`0.0001`) | Temporary expectation spike |
| | `h=4` | `+0.020 pp` (`0.071`) | `0.7769` | `0.7881` | `+0.066 pp` (`0.0993`) | **Completely re-anchored by h=2–4!** |
| **Core CPI (`CPILFESL`, %)** | `h=0` | `-0.013%` (`0.046`) | `0.7750` | `0.7593` | **`+0.052%`** (`0.0080`) | **OLS falsely positive; IV = 0!** |
| *(second-round test)* | `h=4` | `+0.055%` (`0.124`) | `0.6555` | `0.6823` | **`+0.164%`** (`0.0003`) | **OLS confounded by global demand!** |
| | `h=8` | `-0.064%` (`0.255`) | `0.8013` | `0.7864` | **`+0.203%`** (`0.0065`) | **No identified core de-anchoring** |
| **Core PCE (`PCEPILFE`, %)** | `h=4` | `+0.087%` (`0.089`) | `0.3272` | `0.4124` | **`+0.142%`** (`0.0004`) | Consistent with Core CPI: null in IV |
| **Industrial Prod. (`INDPRO`, %)** | `h=0` | **`-0.313%`** (`0.388`) | `0.4194` | `0.3027` | **`+0.481%`** (`0.0407`) | **NEGATIVE CONTROL PASSES!** |
| *(confounding discriminator!)* | `h=1` | `+0.275%` (`0.447`) | `0.5389` | `0.4825` | **`+0.523%`** (`0.0051`) | **OLS positive = demand confounding!** |
| | `h=2` | `-0.105%` (`0.297`) | `0.7247` | `0.7312` | **`+0.442%`** (`0.0493`) | **IV eliminates demand-boom bias!** |

---

## 4. Robustness Checks (Headline CPI per +10% Oil Shock)

| Specification | Horizon | LP-IV Effect | SE | LP-IV $p$ | First-Stage $F$ |
|---|---:|---:|---:|---:|---:|
| Baseline (Brent + `IGREA`, `1990Q1–2026Q2`) | `h=1` | **`+0.426%`** | `0.100` | `0.0000` | `10.8` |
| WTI Crude (`MCOILWTICO`) instead of Brent | `h=1` | **`+0.462%`** | `0.103` | `0.0000` | `12.1` |
| WTI Crude (`MCOILWTICO`) | `h=4` | **`+0.398%`** | `0.129` | `0.0021` | `11.1` |
| Pre-2020 subsample (`1990Q1–2019Q4`) | `h=1` | **`+0.332%`** | `0.067` | `0.0000` | **`28.3`** |
| Pre-2020 subsample (`1990Q1–2019Q4`) | `h=4` | **`+0.365%`** | `0.092` | `0.0001` | **`34.6`** |
| Leave-2022-Ukraine-out (`drop 2022Q1–Q2`) | `h=1` | **`+0.334%`** | `0.085` | `0.0001` | `6.7` *(weaker F without 2022)* |
| Without `IGREA` control | `h=1` | **`+0.445%`** | `0.111` | `0.0001` | `15.6` |
| Without `IGREA` control | `h=4` | **`+0.422%`** | `0.127` | `0.0009` | `14.5` |

---

## 5. Seven-Layer Verdict, Alternative Interpretations & Scope Limitations

- **Layer A (Measurement):** `MEASUREMENT_ADEQUATE_WITH_CAVEATS` (Brent–WTI proxy reliability high; narrative event weights carry coding judgment).
- **Layer B (Accounting):** `ACCOUNTING_CONSISTENT`.
- **Layer C (Structure):** `STRUCTURAL_MODEL_VALID_CONDITIONALLY`.
- **Layer D (Prediction):** `PREDICTIVE_RELATIONSHIP_SUPPORTED`.
- **Layer E (Causal Identification):**
  - **Headline CPI & Energy PPI (`h=0..4`):** **`CAUSAL_EFFECT_IDENTIFIED_UNDER_ASSUMPTIONS`** (`+0.37` to `+0.43` pp per +10% exogenous oil jump, consistent with US direct energy CPI weight ~7–8% plus transport/utility pass-through and matching Kilian 2009 / Känzig 2021).
  - **Core CPI & Core PCE (`h=0..8`):** **`INSUFFICIENT_EVIDENCE`** (point estimates `+0.05%` to `+0.09%`, statistically indistinguishable from zero once global demand confounding is stripped out!).
- **Key Scientific Takeaway:** This single real-world case study demonstrates the exact value of Formal Economics' identification engine. **Naive OLS** claimed oil shocks boost Industrial Production (`+0.52%`, $p=0.005$) and persistently drive up Core CPI (`+0.20%`, $p=0.0065$) — a textbook global-demand confounding bias. **LP-IV** stripped out global demand confounding, confirmed via the `INDPRO` negative control, and isolated a clean direct Headline CPI / Energy PPI / temporary `MICH` pass-through alongside anchored Core inflation!
- **Limits & Untestable Assumptions:** Holds conditionally on the exclusion restriction that dated OPEC/geopolitical events affect US CPI solely via energy/import prices (and not via simultaneous war-spending or global uncertainty channels). Full-sample first-stage $F \approx 10.8$ sits just above Stock–Yogo's $10$ threshold (dropping to $6.7$ when 2022 is omitted, though rising to $28.3$–$34.6$ pre-2020 because 2020Q1 COVID lockdowns perturbed Brent independently of OPEC). Cross-checking with high-frequency 1-day Brent futures surprises around OPEC+ announcements (Känzig 2021) is the clear next step for Milestone 6.
