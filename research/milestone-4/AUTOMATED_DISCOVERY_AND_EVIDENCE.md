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

### 1.3 Rigorous Negative Result & Stage-2 Independent Check (`2020Q1–2025Q4`)
- **Zero of the 6 nonlinear interaction candidates survived the strict multi-gate pre-2020 screen.** Although `oil_x_wage_passthrough` passed Benjamini–Hochberg FDR ($q = 0.055 \le 0.15$) on HAC standard errors, it failed $\Delta\text{AICc}$ (`+0.93`) and added zero pre-2020 out-of-sample dev-validation gain (`0.00%`).
- **Diagnostic Stage-2 Check on `2020Q1–2025Q4`:** Adding `oil_x_wage_passthrough` to `T02` produced **zero improvement** on `2020–2025` (`2.657` vs `2.657` unconditional, DM $p = 0.992$; `2.128` vs `2.128` conditional, DM $p = 0.968$), confirming that the strict pre-2020 multi-gate screen **correctly prevented a false discovery!**
- **Causal & Methodological Takeaway:** Pre-2020 quarterly US macroeconomic data (`N = 100` quarters with muted inflation variation) lack the statistical power to identify higher-order nonlinear inflation interactions reliably without overfitting. Even if an interaction had survived statistically, it would remain a **candidate hypothesis** requiring causal identification and prospective testing—never a discovered economic law.

---

## 2. Multi-Category Mechanism Evidence Register (Milestone 4 §15)

*Every mechanism is evaluated across distinct epistemic categories—never collapsed into a single arbitrary truth score. Evidence against a specific parametric quarterly equation is explicitly distinguished from falsification of the broader economic mechanism.*

| Mechanism | Math & Acct Valid | Institutional Scope | Synthetic Data | US Uncond 4Q (`LOMO`) | US Cond 4Q (`LOMO`) | Cross-Country 6-Econ Panel | Measurement Sensitivity | Causal ID Status | Disposition |
|---|---|---|---|---|---|---|---|---|---|
| **`M3_ENERGY_IMPORT_SUPPLY`** | Yes / Yes | All 6 economies | **Recovered cleanly** (World B, +68–79%) | Harmful unconditionally (`-11.4%`, unpredictable future oil) | **Strongest driver** (**+14.6%**, `T08`/`H08`/`S04` top) | **Most robust conditional driver** across all 6 economies (`2.586 → 2.301–2.332`) | Low | **Not causally identified** (oil partly global-demand endogenous) | **RETAIN_CORE** (essential conditional channel; requires AR(1) shrinkage unconditionally) |
| **`M5_EXPECTATIONS_ANCHORED`** | Yes / Yes | All 6 economies | **Recovered cleanly** (World C, +40–42% when observable) | Modest help (`+1.2%`, `p=0.64`) | **Helpful** (**+5.6%**, `p=0.41`) | **Top unconditional stabilizer** (`H01 = 2.501` #1 across 6 economies!) | **High** (`MICH` vs adaptive diverges `+1.0 pp` prospectively!) | **Not causally identified** (expectations latent) | **RETAIN_CORE** (test `MICH` vs target-anchor prospectively in `2027–2028`) |
| **`M7_FISCAL_VALUATION_FTPL`** | Yes / Yes | **`sovereign_fiat` only** (scope caveat on `EA`) | **Confounded** with demand (World D detected!) | **Helpful US expanding** (`+3.6%`, `p=0.027`; `T05` `2.271`), **ZERO pre-2020** (`phi=0.0`) | Modest US (`+3.4%`, `p=0.13`) | **Did NOT generalize** (`T06` `2.360` vs `T02` `2.350`; worse in `EA` `2.696` vs `2.679`) | **Very High** (expected PV surpluses fundamentally latent) | **Not causally identified** (Lean `active_passive_same_path` + single post-2020 US jump) | **RETAIN_AS_UNRESOLVED_HYPOTHESIS** (US-specific post-2020 signal; requires longer regime span & prospective test) |
| **`M4_WAGE_CONFLICT`** | Yes / Yes (`ACC_labor_share`) | `US, GBR, AUS, JPN` (missing `CAN`/`EA`) | Not isolated standalone | Slight noise (`-1.0%`, `p=0.27`) | Modest help (`+3.4%`, `p=0.16`; `T08` #1 US cond) | Mixed (US #1 uncond `S05=2.236` on BIS CPI; unavailable `CAN`/`EA`) | Moderate (`ULC` vs `AHE`; latent targets) | **Not causally identified** (reverse causality prices → wages) | **RETAIN_WITH_CAVEATS** (specification needs sectoral/bargaining data) |
| **`M1_DEMAND_SLACK`** | Yes / Yes | All 6 economies | **Recovered cleanly** (World A, +47–62%) | Neutral/slight drag (`-1.4%`, `p=0.67`) | Tiny help (`+0.7%`, `p=0.69`) | Weak with `u_gap`; **improves notably with `TCU` (`2.58 → 2.41`)** | **High** (`TCU` beats `u_gap` & Hamilton GDP gap) | **Not causally identified** (confounded with fiscal/demand in World D) | **REVISE_MEASUREMENT** (replace `u_gap` with observable capacity / vacancy-to-unemployment ratios) |
| **`M6_FISCAL_TRANSFER_DEMAND`** | Yes / Yes (SFC) | All 6 economies | Nested with `M1` | Neutral (`+0.08%`, `p=0.61`) | Tiny help (`+0.79%`, `p=0.15`) | Virtually identical to `T02` (`2.351` vs `2.350`) | Moderate (total primary deficit vs direct transfers) | **Not causally identified** (automatic stabilizers vs discretionary stimulus) | **REVISE_SPECIFICATION** (disaggregate household transfers `A084RC1Q027SBEA` from taxes/purchases) |
| **`M2_CAPACITY_NONLINEAR`** | Yes / Yes | All 6 economies | **Recovered cleanly** when active (World A) | **Zero / slightly harmful** (`H02` worse than `T02`, `p=0.005`) | **Zero / slightly harmful** (`p=0.011`) | No panel gain (`2.352` vs `2.350`) | **High** (quadratic hinge threshold on `u_gap` unidentifiable pre-2020) | **Not causally identified** | **REJECT_THIS_SPECIFICATION** (note: rejects quadratic `u_gap` hinge, NOT necessarily nonlinear sectoral bottlenecks using `V/U` or `TCU`!) |
| **`M8_MONETARY_CREDIT`** | Yes / Yes | All 6 economies (ZLB caveat `JPN`/`EA`) | Embedded in all worlds | **Zero incremental inflation gain** (`+0.00%`, `p=0.46`) | **Zero incremental inflation gain** (`+0.01%`, `p=0.41`) | No gain (`T07 = T01` in US `2.513`) | Moderate (2Q BIS lag; omits QE) | **Not causally identified** (endogenous policy response) | **RETAIN_MONETARY_RULE / REVISE_CREDIT** (Taylor rule stabilizes macro closure; BIS credit/GDP needs longer 8–16Q financial-cycle horizon) |
