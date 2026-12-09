# Bounded Automated Discovery Experiment and Mechanism Evidence Register

**Executable Code & Machine-Readable Records:**
- Bounded discovery engine: [search.py](file:///Volumes/projects/formal_economics/research/milestone-4/src/m4/discovery/search.py)
- Execution & register builder: [run_discovery_and_evidence.py](file:///Volumes/projects/formal_economics/research/milestone-4/scripts/run_discovery_and_evidence.py)
- Machine-readable discovery results: [discovery_results.json](file:///Volumes/projects/formal_economics/research/milestone-4/results/discovery_results.json)
- Machine-readable Evidence Register: [evidence_register.json](file:///Volumes/projects/formal_economics/research/milestone-4/results/evidence_register.json)

---

## 1. Bounded Automated Discovery Experiment (Milestone 4 §13)

### 1.1 Experimental Design & Anti-Overfitting Safeguards
- **Base Model:** `T02_Conventional_NK_Supply` (linear slack + energy/import supply + anchored expectations + monetary policy on shared accounting substrate).
- **Constrained Search Space:** Exactly **6** dimensionally consistent, accounting-valid, temporally ordered (lagged state), non-negative sign-restricted (`beta >= 0`) nonlinear economic interactions frozen in [EXPERIMENTAL_PROTOCOL.md](file:///Volumes/projects/formal_economics/research/milestone-4/EXPERIMENTAL_PROTOCOL.md) (`b350886`).
- **Stage 1 (Strictly Pre-2020 US Development Sample `1995Q1–2019Q4`):** Zero 2020–2025 observations accessed. Each candidate is regressed against Stage-1 structural inflation residuals using Newey–West HAC SEs (lag 4), evaluated by one-sided sign-restricted $p$-value, **Benjamini–Hochberg FDR** ($q \le 0.15$), small-sample $\Delta\text{AICc} < -1.0$, AND nested pre-2020 out-of-sample dev-validation RMSE (`2014Q1–2019Q4`).
- **Stage 2 (Independent Retrospective Evaluation `2020Q1–2025Q4`):** Evaluates surviving candidates (or transparently reports the negative screening outcome plus diagnostic check of the top Stage-1 candidate) ONCE on `2020–2025`.

### 1.2 Stage-1 Screening Results (Strictly Pre-2020 `1995Q1–2019Q4`)

| Candidate Interaction | Economic Hypothesis | HAC $\hat{\beta}$ | HAC $t$ | 1-sided $p$ | BH FDR $q$ | $\Delta\text{AICc}$ | Dev-Val 4Q Gain (`2014–19`) | Survived? |
|---|---|---:|---:|---:|---:|---:|---:|---|
| `oil_x_wage_passthrough` | Energy shocks amplify when wage growth is elevated | **+0.1405** | **+2.396** | **0.0092** | **0.0554** | +0.93 | +0.00% | **NO** (failed AICc & dev-val) |
| `wage_x_tight_capacity` | Wage pass-through strengthens under tight labor | +0.1782 | +0.755 | 0.2259 | 0.6594 | +1.84 | +0.00% | NO |
| `deficit_x_oil_supply` | Fiscal deficits colliding with energy shocks | +0.0284 | +0.303 | 0.3814 | 0.6594 | +2.04 | -3.18% | NO |
| `credit_x_tight_capacity` | Private credit more inflationary above capacity | +0.2572 | +0.152 | 0.4396 | 0.6594 | +2.06 | -1.85% | NO |
| `deficit_x_tight_capacity` | Deficits more inflationary above capacity | -2.5576 | -1.992 | 1.0000 | 1.0000 | -0.28 | +0.00% | NO (wrong sign pre-2020) |
| `oil_x_tight_capacity` | Energy shocks amplify above capacity | -0.6411 | -2.113 | 1.0000 | 1.0000 | -3.33 | +0.00% | NO (wrong sign pre-2020) |

### 1.3 Post-Review Relabeling: Uninformative Due to Zero Statistical Power *(Withdrawing "Rigorous Negative Result")*
> [!WARNING]
> **POST-REVIEW CORRECTION ([DISCOVERY_AND_STATISTICAL_INFERENCE_AUDIT.md](file:///Volumes/projects/formal_economics/research/reviews/milestone-4/DISCOVERY_AND_STATISTICAL_INFERENCE_AUDIT.md) §5):**
> The earlier interpretation of `0/6` surviving candidates as a *"rigorous negative result"* that *"correctly prevented a false discovery"* is **withdrawn**. Independent power injections (`review_code/discovery_power.py`) proved that the M4 discovery screen has **zero power even for an injected interaction as large as the entire residual standard deviation (`k = 1.0`)**:
> 1. **Scale-blind `[0, 1]` bound:** For `deficit_x_tight_capacity` (feature SD `0.067`), an injected effect with true $\beta = 11.33$ passed BH FDR (`q = 0.0002`) and $\Delta\text{AICc} = -10.0$, but failed dev-validation because the structural refit capped its coefficient at `1.0` (`1/11` of true size, allowing at most `0.07 pp` effect).
> 2. **Signal absorption by baseline refit:** Refitting `T02` on contaminated data allowed slack and lagged inflation to soak up `k = 0.25–0.5` signals before residual screening ran.
> 3. **Vacuous `0.00%` dev-val checks:** The committed `0.00%` dev-validation gains occurred because the bounded estimator pinned coefficients at `0`, not because the data rejected the candidates.
>
> **Revised Verdict:** The bounded discovery experiment reproduces exactly (`0/6` survived; Stage-2 diagnostic `oil_x_wage_passthrough` `2.657` vs `2.657` uncond, `2.128` vs `2.128` cond), but is **uninformative** due to lack of statistical power. Per the "relabel, don't retune" rule, discovery bounds are left unmodified here and will be rebuilt with feature-scale bounds and pre-screen power simulations in Milestone 5.

---

## 2. Multi-Category Mechanism Evidence Register *(Revised Post-Review, Milestone 4 §15)*

*Every mechanism is evaluated across distinct epistemic categories—never collapsed into a single arbitrary truth score. Incorporates Holm/BH multiple-testing corrections (`0 / 583` surviving; [multiple_testing_summary.json](file:///Volumes/projects/formal_economics/research/milestone-4/results/multiple_testing_summary.json)), independent blind-control failures (`BLIND_SYNTHETIC_CONTROL_RESULTS.md`), FTPL timing-placebo failure, withdrawal of cross-country conditional fiscal evidence, and explicit separation of **`INERT / NOT TESTED`** from empirical rejection.*

| Mechanism | Symbolic Inventory / Estimated Coupling | Independent Blind Controls (104 Worlds) | US Uncond 4Q (`LOMO`) | US Cond 4Q (`LOMO`) | Multiple-Testing Survival (`Holm / BH < 0.10`) | Cross-Country Status | Measurement & Identification Caveats | Disposition |
|---|---|---|---|---|---|---|---|---|
| **`M3_ENERGY_IMPORT_SUPPLY`** | Checked / decoupled single-eq | **8/8 strong** (3/8 weak; 1/8 false ID in D2) | Harmful (`-11.4%`, raw `p=0.16`; unpredictable oil) | `+14.6%` **ONLY given realized future oil** (raw `p=0.36`; OLS twin beats `T02` by `12–17%`) | **NONE** (`0/583`) | Uncond spread tiny; **XC conditional WITHDRAWN** (fiscal leak) | Conditional gain is the value of perfect oil foresight, not unconditional forecast skill | **RETAIN_CONDITIONAL_ENERGY_PASSTHROUGH_ONLY** |
| **`M5_EXPECTATIONS_ANCHORED`** | Checked / hard-coded `2%` recursion (`C6`) | Poor recovery (**3/8** cond, 2/8 uncond) | `+1.2%` (raw `p=0.64`; unestablished) | `+5.6%` (raw `p=0.41`; OLS twin beats `H01` by `17%`) | **NONE** (`0/583`) | Uncond `H01` edge (`0.065`) reflects hard-coded 2% shrinkage; **XC cond WITHDRAWN** | Hard-coded `0.60/0.15/0.25` anchoring (`C6`); `MICH` 12M-as-1Q horizon mismatch; testable prospectively in US (`H09` vs adaptive) | **REBUILD_EXPECTATIONS_AND_TEST_PROSPECTIVELY** |
| **`M7_FISCAL_VALUATION_FTPL`** | Checked / debt feedback reaches $\pi$ via proxy | **FAILED F2: false-recovered 7/8** on non-causal deficit proxy! | `+3.6%` (raw `p=0.027`; **NOT significant**: 8-test LOMO BH `q=0.21`, full-family BH `q≥0.28`) | `+3.4%` (raw `p=0.13`) | **NONE** (`0/583`; `0/8` LOMO) | Does NOT generalize uncond; **XC cond WITHDRAWN**; EA category error | **Predictive association with fiscal size in one episode (US 2020–22); survives 4Q timing placebo (~3.5% gain), matched by lagged-proxy OLS (`2.40` vs `2.30`), unconstrained pre-2020 $\hat{\phi} = -0.053$; NOT mechanism-specific for FTPL** | **UNIDENTIFIED_PLACEBO_ROBUST_REBUILD_IN_M5** |
| **`M4_WAGE_CONFLICT`** | Checked / decoupled single-eq | **FAILED F1: false-recovered 8/8** on non-causal wage proxy! | `-1.0%` (raw `p=0.27`) | `+3.4%` (raw `p=0.16`) | **NONE** (`0/583`) | Missing wages in `CAN`/`EA`; **XC cond WITHDRAWN** | Blind F1 proves wage forecast gain cannot separate conflict inflation from a non-causal proxy | **RETAIN_AS_UNIDENTIFIED_REQUIRES_CAUSAL_DESIGN** |
| **`M1_DEMAND_SLACK`** | Checked / decoupled single-eq | **3/8 strong**, 0/8 weak (fails when lags differ); 2/8 false ID in D1 | `-1.4%` (raw `p=0.67`) | `+0.7%` (raw `p=0.69`) | **NONE** (`0/583`) | No measurable gain uncond; **XC cond WITHDRAWN** | Weak with lagged `u_gap`; observable `TCU` improved US CPI fits | **REVISE_MEASUREMENT_AND_LAGS** |
| **`M2_CAPACITY_NONLINEAR`** | Checked / **bound-pinned (`C5`)** | Not isolated | **`INERT / NOT TESTED`** (`0.0%`; `H02 vs T02` `0.006` < MC noise `0.02`) | **`INERT / NOT TESTED`** (`0.0%`) | **NONE** (`0/583`) | Collapsed to `T02` in 4/5 non-US; **XC cond WITHDRAWN** | $\hat{\kappa}_{\text{nl}} \approx 0$ pinned by bounds/penalties; uses unemployment² not `TCU`. **Not tested—NOT rejected by data** | **NOT_TESTED_INERT_IN_M4_REBUILD_IN_M5** |
| **`M6_FISCAL_TRANSFER_DEMAND`** | Checked / **nearly inert (`C4/C5`)** | Not isolated | **`INERT / NOT TESTED`** (`+0.08%`; `C4` perturbation `0.005 pp`) | **`INERT / NOT TESTED`** (`+0.79%`, raw `p=0.15`) | **NONE** (`0/583`) | **XC cond WITHDRAWN** (fiscal leak) | Switched off by bounds/penalties; needs disaggregated transfers + cash-flow primary balances + placebos | **NOT_TESTED_INERT_IN_M4_REBUILD_IN_M5** |
| **`M8_MONETARY_CREDIT`** | Checked / **bound-pinned (`C5`)** | Embedded in closure | **`INERT / NOT TESTED`** (`+0.00%`; `T07 = T01`) | **`INERT / NOT TESTED`** (`+0.01%`) | **NONE** (`0/583`) | **XC cond WITHDRAWN** | $\hat{\delta}_{cr} = \hat{\delta}_{ds} = 0$ on bound. **Not tested—NOT rejected by data** | **NOT_TESTED_INERT_IN_M4_REBUILD_IN_M5** |
