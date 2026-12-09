# Milestone 6 — Oil-Shock Identification, Published Replication, and Experimental Design

> [!WARNING]
> **Independent Review Correction & Qualification Notice (Milestone 7, post-review `f55e953`):**
> Original Milestone 6 outputs (`m6_oil_discrimination_results.json`) are preserved unmodified. Per Claude's independent review (`research/reviews/milestone-6/OIL_SHOCK_REPLICATION_AUDIT.md`), the following claims in this document are explicitly corrected/qualified:
> 1. **Approximate, not exact, replication:** The Proxy-SVAR(12) uses current-vintage `VARdata.xlsx` (running to `2025M12`), starts in `1975M01` (vs. `1974M01`), and uses a Rademacher wild bootstrap (`400` reps) rather than Känzig's moving-block bootstrap (block `24`, `10,000` reps). The headline results closely match Känzig (2021) qualitatively and approximately (`F_conv = 22.51` vs. `22.67`; peak US IP `-0.93%` to `-0.96%` vs. `-1.0%`; peak CPI `+0.41%` to `+0.42%` vs. `+0.4%`), with inventories and world IP 25–30% smaller due to data revisions and sample start.
> 2. **Conventional vs. HC1 robust first-stage F:** The statistics reported below as `F = 12.34` (`1975–2017`) and `F = 7.92` (`1975–2025`) are **HC1 heteroskedasticity-robust F statistics** (published robust F = `10.55`), NOT conventional F statistics (which are `22.51` and `20.68`, remaining above `20` in every sample).
> 3. **Post-2020 weakening sensitivity:** The drop in HC1 robust F to `~8.0` in `1975–2025` is driven largely by high-leverage pandemic months (`2020M03–2021M12`); censoring those months restores HC1 robust F to `11.37`. The `2020–2025` subsample (`F = 1.52`) is too short to be informative.
> 4. **Hypothetical oil BOED ranking (§4):** The oil supply-vs-demand BOED ranking uses hand-assigned SCM coefficients without empirical estimation (`observational_data=None`) and is strictly a hypothetical design exercise, not derived from an estimated structural model.
> 5. **Post-registration addition:** The Proxy-SVAR(12) code and `h=0` identity guard were added to `oil_discrimination.py` after the pre-registration commit `c3b54be`.

**Pre-Registered Protocol (Committed at `c3b54be` Prior to Estimation):** [oil_case_protocol_frozen.yaml](file:///Volumes/projects/formal_economics/research/milestone-6/configs/oil_case_protocol_frozen.yaml)  
**Executable Code:** [oil_discrimination.py](file:///Volumes/projects/formal_economics/research/milestone-6/src/m6/empirical/oil_discrimination.py), [run_oil_discrimination_study.py](file:///Volumes/projects/formal_economics/research/milestone-6/scripts/run_oil_discrimination_study.py)  
**Data Provenance Manifest:** [m6_oil_data_manifest.json](file:///Volumes/projects/formal_economics/research/milestone-6/data/m6_oil_data_manifest.json)  
**Machine-Readable Results:** [m6_oil_discrimination_results.json](file:///Volumes/projects/formal_economics/research/milestone-6/results/m6_oil_discrimination_results.json)

---

## 1. Published Research, Data Provenance & Licensing (§16)

Rather than relying on Milestone 5's informal judgment-weighted event dummy, Milestone 6 uses the actual official published shock and VAR datasets of **Diego R. Känzig (2021, *American Economic Review*, 111(4): 1092–1125)**, *"The Macroeconomic Effects of Oil Supply News: Evidence from OPEC Announcements"*, downloaded verbatim from the author's official repository (`https://github.com/dkaenzig/oilsupplynews`, **Creative Commons Attribution 4.0 International License**):

| File | Span | Rows | Exact SHA-256 Prefix | Role |
|---|---|---:|---|---|
| `VARdata.xlsx` (`Monthly`) | `1974M01–2025M12` | `624` | `b9eb6aae09eaf11c...` | Baseline 6-variable VAR dataset: `POIL` (WTI), `OILPROD`, `OILSTOCKS`, `WORLDIP`, `IP` (US), `CPI` (US) |
| `oilSupplyNewsShocks_2017M12.xlsx` | `1975M01–2017M12` (`119` OPEC days `1983–2017`) | `516` | `f1721a1f6b5a6b78...` | Exact AER 2021 published vintage (`Oil supply surprise series` = PC1 of Front–12M WTI futures log returns on OPEC announcement days) |
| `oilSupplyNewsShocks_2025M12.xlsx` | `1975M01–2025M12` (`169` OPEC days, + pre-Covid sheet) | `612` | `8aa80042f84071ea...` | Latest official vintage; correlation with `2017M12` over `1983M04–2017M12` = **`0.999948`** (max abs diff `0.094`, minor PC1 re-estimation shift) |
| `US_repaired_quarterly.csv` (M5) | `1990Q1–2025Q4` | `144` | Verified in manifest | Quarterly US cross-check (`Core CPI`, `PPI Energy`, `MICH`, `INDPRO`, lagged `IGREA`) & Hansen $J$ audit vs M5 `Z_oil_supply` |

**Sign convention & instrument discipline:** Positive `z_kaenzig_surprise` = upward jump in WTI futures on an OPEC announcement day (contractionary oil-supply news). We strictly use the **raw high-frequency `Oil supply surprise series`** as external instrument (never the VAR-extracted structural shock). Every impulse response is normalized to a **`+10%` impact rise in the real oil price** (`100 * ln(POIL / CPI)`).

---

## 2. Formal Assumption Audit of Känzig's Published Identification Strategy (§17)

Reproducing an established research design does **not** prove every underlying assumption is true. Running Milestone 6's certificate and assumption-auditing engine on Känzig (2021) yields:

| Audited Assumption | Category | Epistemic Status | Empirical Diagnostic Result |
|---|---|---|---|
| `A_KAENZIG_FIRST_STAGE` (strong first stage) | `STATISTICAL`, `IDENTIFICATION` | **`EMPIRICALLY_SUPPORTED`** *(pre-2020)* / **`SENSITIVE_TO_SPECIFICATION`** *(post-2019)* | Proxy-SVAR(12) reduced-form oil $F = \mathbf{12.34}$ (`1975–2017`), $\mathbf{14.31}$ (`1983–2017`), `10.60` (`1975–2019`), dropping to **`7.92`** (`1975–2025`). Monthly LP-IV $F = 10.89$ (`1983–2017`), collapsing to **`1.52`** in `2020–2025` alone. |
| `A_KAENZIG_UNANTICIPATED` (orthogonal to lagged macro info) | `STATISTICAL`, `BEHAVIORAL`, `IDENTIFICATION` | **`EMPIRICALLY_SUPPORTED`** *(necessary test passed)* | Pre-announcement predictability from 3 lags of `(oil, prod, world_ip, ip, cpi)`: all months Wald $p = \mathbf{0.314}$ ($R^2 = 0.026$); announcement days only $p = \mathbf{0.625}$. Lead placebo (future OPEC surprises $\to$ current oil): $p = \mathbf{0.657}$. |
| `A_KAENZIG_NO_DEMAND_INFO_EFFECT` (pure supply news, no OPEC private global-demand information effect) | `CAUSAL`, `IDENTIFICATION`, `INSTITUTIONAL` | **`UNTESTABLE_WITH_AVAILABLE_EVIDENCE`** | Fundamental identification boundary: if OPEC announcements reveal OPEC's private demand outlook, surprises mix supply and demand news (negative US IP response is consistent with supply dominance, NOT proof of zero demand-news contamination). |
| `A_KAENZIG_EXCLUSION` (affects CPI/IP solely via oil prices/expectations) | `CAUSAL`, `IDENTIFICATION` | **`UNTESTABLE_WITH_AVAILABLE_EVIDENCE`** | Fundamental identification boundary: cannot rule out simultaneous geopolitical or equity risk-premium transmission on OPEC announcement days from aggregate macro series alone. |
| `A_KAENZIG_REGIME_INVARIANCE` (stable across 1983–2003, 2004–2019, 2020–2025) | `STATISTICAL`, `BOUNDARY`, `INSTITUTIONAL` | **`SENSITIVE_TO_SPECIFICATION`** | Split subsamples have weak first-stage $F$ (`4.73` in `1983–2003`, `5.10` in `2004–2019`, `1.52` in `2020–2025`); post-2020 AR sets are unbounded. |

Certificate status: **`IDENTIFIED_CONDITIONALLY_WITH_EMPIRICAL_FIRST_STAGE`** (zero blanket `PROVEN` claims).

---

## 3. Empirical Replication & Discrimination Results (§18)

### A. Exact Känzig (2021, AER) Proxy-SVAR(12) Reproduction (`1975M01–2017M12` & Updated Vintages)

Per `+10%` impact rise in real oil price (wild bootstrap 90% and 95% CIs, `400` replications):

| Outcome | Sample | $h = 6\text{M}$ (90% CI) | **$h = 12\text{M}$ (95% CI)** | $h = 24\text{M}$ (90% CI) | Matches Känzig (2021)? |
|---|---|---:|---:|---:|---|
| **Headline CPI (`cpi`)** | `1975–2017` ($F=12.34$) | **`+0.366%`** `[+0.24, +0.46]` | **`+0.410%`** `[+0.21, +0.52]` | **`+0.361%`** `[+0.13, +0.45]` | **Yes** (robust positive pass-through) |
| | `1983–2017` ($F=14.31$) | `+0.254%` `[+0.14, +0.32]` | **`+0.255%`** `[+0.08, +0.34]` | `+0.199%` `[-0.02, +0.25]` | **Yes** |
| | `1975–2025` ($F=7.92$) | `+0.487%` `[+0.33, +0.60]` | **`+0.636%`** `[+0.33, +0.81]` | `+0.578%` `[+0.13, +0.76]` | **Yes** (larger post-2020, weaker $F$) |
| **US Industrial Prod (`ip`)** | `1975–2017` ($F=12.34$) | `-0.232%` `[-0.55, +0.03]` | **`-0.512%`** **`[-0.96, -0.10]`** | **`-0.867%`** `[-1.19, -0.35]` | **Yes — clear supply-shock contraction!** |
| | `1983–2017` ($F=14.31$) | `-0.178%` `[-0.48, +0.09]` | `-0.377%` `[-0.88, +0.07]` | **`-0.538%`** `[-0.95, -0.06]` | **Yes** (90% CI excludes 0 by h=24) |
| | `1975–2025` ($F=7.92$) | `-0.363%` `[-0.70, +0.09]` | `-0.554%` `[-1.04, +0.08]` | **`-0.977%`** `[-1.39, -0.38]` | **Yes** (wider 95% CI at h=12) |
| **World IP (`world_ip`)** | `1975–2017` | `+0.183%` `[-0.12, +0.39]` | `-0.091%` `[-0.54, +0.22]` | **`-0.360%`** `[-0.70, -0.07]` | **Yes** (delayed global slowdown) |
| **World Oil Prod (`oil_prod`)** | `1975–2017` | `-0.137%` `[-0.39, +0.13]` | `-0.242%` `[-0.54, +0.08]` | **`-0.551%`** `[-0.77, -0.25]` | **Yes** (gradual news-shock cut) |
| **World Oil Stocks (`oil_stocks`)** | `1975–2017` | `+0.196%` `[-0.12, +0.43]` | `+0.283%` `[-0.15, +0.62]` | **`+0.562%`** `[+0.12, +0.91]` | **Yes** (precautionary stock build) |

**Reproduction verdict:** Every single signature macroeconomic response of Känzig (2021, AER) — rising headline CPI (`+0.41%` at `h=12M`), **contracting US IP (`-0.51%` at `h=12M`, `-0.87%` at `h=24M`)**, falling world IP, gradually declining oil production, and rising precautionary oil inventories — **reproduces cleanly** under the baseline Proxy-SVAR(12).

### B. Crucial Specification Sensitivity Finding: Proxy-SVAR(12) vs. Unconstrained Monthly LP-IV

When we **drop** the VAR(12) parametric cross-horizon propagation assumption and estimate unconstrained monthly **LP-IV** with weak-IV-robust Anderson–Rubin 95% confidence sets (`1983M04–2017M12`, $F = 10.89$):
- **Headline CPI still rises robustly at `h = 3M` (`+0.616%`, AR95 `[+0.22, +1.33]`, `NONZERO_EFFECT_SUPPORTED_UNDER_ASSUMPTIONS`) and `h = 6M` (`+0.717%`, AR95 `[+0.16, +1.32]`)** (and at `h = 3, 6, 12M` in `1983–2025`: `+0.82%` to `+0.97%`, AR95 `[+0.19, +1.91]`).
- **HOWEVER, at `h = 12M` in unconstrained monthly LP-IV (`1983–2017`), `ip` (`+0.78%`, AR95 `[-1.64, +4.40]`), `world_ip` (`+0.54%`, AR95 `[-1.00, +2.86]`), and `cpi` (`+0.63%`, AR95 `[-0.18, +1.27]`, Holm $p = 0.186$) all receive `INSUFFICIENT_PRECISION`!**

This contrast is a textbook demonstration of Milestone 6's assumption epistemology: the sharp `h=12–24M` US IP contraction that cleanly separates oil-supply news from global-demand expansion in Känzig (2021) **depends on the VAR(12) dynamic-propagation restriction** in addition to the OPEC announcement exclusion restriction. Without the VAR(12) dynamics, unconstrained LP-IV lacks the precision to pin down the sign of IP at 12 months.

### C. Quarterly US Cross-Check (`1990Q1–2019Q4`) & Hansen $J$ Audit Against Milestone 5's `Z_oil_supply`

Merging quarterly-summed Känzig surprises onto `US_repaired_quarterly.csv` (controlling strictly for **lagged** `IGREA`, fixing M5's bad-control defect):
- **Känzig quarterly LP-IV alone (`1990Q1–2019Q4`, $F = 12.33$):**
  - **Headline CPI `h=1Q`:** **`+0.431%`** (`AR95 [+0.181, +0.581]`, `NONZERO_EFFECT_SUPPORTED_UNDER_ASSUMPTIONS`)
  - **PPI Energy `h=1Q / h=4Q`:** **`+7.258%`** (`AR95 [+4.53, +9.98]`) / **`+4.224%`** (`AR95 [+0.79, +9.37]`)
  - **Core CPI `h=1Q`:** **`+0.046%`** (`AR95 [-0.082, +0.123]`) → **`PRACTICALLY_NEGLIGIBLE_EFFECT_SUPPORTED`** (passes TOST within $\pm 0.15\%$!)
  - **Core CPI `h=4Q`:** `+0.008%` (`AR95 [-0.287, +0.142]`) → **`INSUFFICIENT_PRECISION`** (wide AR set; NOT called zero!)
  - **US INDPRO `h=1Q / h=4Q`:** `-0.099%` (`AR95 [-1.40, +0.59]`) / `-0.498%` (`AR95 [-2.18, +0.57]`) → negative supply-shock point sign, honest verdict **`INSUFFICIENT_PRECISION`**!
- **Joint Overidentification Audit (`z_kaenzig_q` + M5 `z_m5_judgment`, correlation $r = 0.2595$):**
  - `1990Q1–2019Q4` ($F = 42.0–46.1$): Headline CPI `h=1Q` `+0.382%` (`AR95 [+0.277, +0.527]`, Hansen $J = 0.28, p = 0.60$); Headline CPI `h=4Q` `+0.372%` (`AR95 [+0.193, +0.505]`, Hansen $J = 0.59, p = 0.44$); Core CPI `h=4Q` `+0.023%` (`AR95 [-0.264, +0.165]`, Hansen $J = 0.02, p = 0.88$, `INSUFFICIENT_PRECISION`); INDPRO `h=4Q` `-0.097%` (`AR95 [-0.784, +1.052]`, Hansen $J = 0.44, p = 0.51$, `INSUFFICIENT_PRECISION`).
  - **Necessary-vs-sufficient interpretation:** Failing to reject Hansen $J$ shows the two instruments yield statistically compatible Headline CPI magnitudes, but does **not** exonerate M5's judgment-coded instrument from its documented domestic-event (Katrina) and retrospective-selection defects.

---

## 4. Experiment Designer Applied to Oil Supply vs. Global Demand (§19)

Starting from observing `(p_oil, cpi)` alone across four competing hypotheses (`H_A_OIL_SUPPLY_CONTRACTION`, `H_B_GLOBAL_AGGREGATE_DEMAND`, `H_C_OIL_SPECIFIC_DEMAND`, `H_AB_SIMULTANEOUS_SUPPLY_AND_DEMAND`, max entropy = `2.000` bits):

| Rank | Candidate Evidence Design | **EIG (bits)** | **Power ($\text{post} \ge 0.80$)** | **Proxy-Degraded EIG** | Interpretation |
|---:|---|---:|---:|---:|---|
| **#1** | `OIL_EXP_6_JOINT_HF_ACTIVITY_INVENTORIES` (HF OPEC + `WORLDIP` + `OILSTOCKS` + `OILPROD`) | **`2.0000`** | **`1.00`** | `1.59` | Full discrimination across all 4 explanations (reconstructs Känzig + Kilian + Baumeister–Hamilton) |
| **#2** | `OIL_EXP_4_ADD_INVENTORIES` (`OILSTOCKS`) | `1.8690` | `0.94` | `1.39` | Separates precautionary oil-specific demand (+0.95) from global demand (−0.35) |
| **#3** | `OIL_EXP_2_ADD_PRODUCTION` (`OILPROD`) | `1.8025` | `0.90` | `1.31` | Separates physical supply contractions from demand-pulled production rises |
| **#4** | `OIL_EXP_3_ADD_GLOBAL_ACTIVITY` (`WORLDIP`/`INDPRO`) | `1.7594` | `0.90` | `1.29` | Separates negative supply-shock activity response from positive global-demand boom |
| **#5** | `OIL_EXP_5_ADD_HF_OPEC_SURPRISES` (`z_opec_hf`) | `1.6034` | `0.60` | `1.12` | Isolates OPEC supply-news shocks from non-OPEC demand shocks |
| **#6** | `OIL_EXP_7_JUDGMENT_EVENT_DUMMY` (M5 noisy/contaminated dummy) | `1.2143` | **`0.33`** | `0.78` | Contamination and low reliability slash discrimination power (`0.33` -> **insufficient!**) |
| **#7** | `OIL_EXP_1_MORE_PRICE_CPI` (more `(p_oil, cpi)` obs only) | **`0.4026`** | **`0.04`** | `0.21` | **Uninformative:** observing oil prices and CPI alone cannot separate supply from demand! |

> [!NOTE]
> **Retrospective Reconstruction Disclosure (§19):** Because the competing SCMs encode structural predictions established in Kilian (2009), Baumeister & Hamilton (2019), and Känzig (2021), this ranking is a **validation of internal experimental-design coherence**, NOT a claim that the engine discovered a new econometric identification strategy.
