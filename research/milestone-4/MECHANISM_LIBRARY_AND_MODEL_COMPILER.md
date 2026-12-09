# Mechanism Library and Structural Model Compiler

**Executable Specifications (avoiding prose duplication):**
- 8-Mechanism Library & Shared Accounting Substrate: [library.py](file:///Volumes/projects/formal_economics/research/milestone-4/src/m4/mechanisms/library.py) & [mechanisms_frozen.yaml](file:///Volumes/projects/formal_economics/research/milestone-4/configs/mechanisms_frozen.yaml)
- SymPy + Z3 + NetworkX Structural Compiler & Verifier: [structural.py](file:///Volumes/projects/formal_economics/research/milestone-4/src/m4/compiler/structural.py)
- 24 Frozen Structurally Composed Candidate Models: [catalog_models.py](file:///Volumes/projects/formal_economics/research/milestone-4/src/m4/compiler/catalog_models.py) & [models_frozen.yaml](file:///Volumes/projects/formal_economics/research/milestone-4/configs/models_frozen.yaml)
- Coupled Numerical Estimator & Monte Carlo Forecaster: [structural_model.py](file:///Volumes/projects/formal_economics/research/milestone-4/src/m4/estimation/structural_model.py)
- Verification & Regression Test Suite: [test_m4_core.py](file:///Volumes/projects/formal_economics/research/milestone-4/tests/test_m4_core.py)

---

## 1. Separation of Symbolic Verification from Numerical Estimation

Following the Milestone 3 independent review, Milestone 4 strictly separates:
1. **Front-End Structural Verification (`SymPy` + `Z3` + `NetworkX`):** Enforces dimensional consistency, stock-flow accounting, bipartite closure, parameter-domain feasibility, denominator non-vanishing, and institutional scope rules *before* any estimation occurs. Exact Gröbner algebra is **never** used as the multi-quarter numerical simulation engine.
2. **Back-End Fast Estimation & Simulation (`SciPy` + `statsmodels` + `NumPy`):** Box-constrained L2-regularized nonlinear/linear least squares (`scipy.optimize.least_squares`, unit-standardized Ridge $\lambda = 0.75$) strictly fitted inside each training window, paired with deterministic-seed Monte Carlo simulation (140–500 draws) propagating the full coupled state vector through nonlinear accounting identities and the zero lower bound (ZLB).

---

## 2. Shared Accounting Substrate (Mandatory in Every Structural Model)

No tournament structural model can deteriorate into a loosely coupled single-equation regression. Every composed model enforces four accounting/stock-flow identities plus an Okun bridge at every quarter $t$:

1. **Exact Quarterly Government Debt Law of Motion (`ACC_debt_law`, `% GDP`):**
   $$b_t = \frac{1 + i_{t-1}^{\text{eff}}/400}{(1 + g_t/400)(1 + \pi_t/400)}\, b_{t-1} - \frac{s_t^{\text{prim}}}{4}$$
   Higher inflation $\pi_t$ and real growth $g_t$ automatically erode real debt-to-GDP; higher effective interest rates $i_{t-1}^{\text{eff}} = 0.35 i_{t-1} + 0.65 i_{t-1}^{10Y}$ raise debt service.
2. **Fiscal Balance Decomposition (`ACC_fiscal_decomp`, `% GDP/yr`):** $s_t^{\text{total}} = s_t^{\text{prim}} - (i_{t-1}^{\text{eff}}/100)\, b_{t-1}$.
3. **Nominal GDP Identity (`ACC_nominal_gdp`, `%/yr`):** $g_t^{\text{nom}} = g_t + \pi_t$.
4. **Okun Output–Unemployment Bridge (`ACC_okun_u`, `pp`):** $u_t = u_{t-1} - \theta_u (g_t - \bar{g})$.
5. **Labor-Share Accounting (`ACC_labor_share`, when `M4` active):** $\omega_t = \omega_{t-1} + (\pi_t^w - \pi_t - \bar{g}_{\text{prod}})/4$.

---

## 3. Summary of the 8 Implemented Composable Mechanisms

| ID | Mechanism | Behavioral Equation / Channel | Key Parameter Bounds | Institutional Scope | Latent Quantities |
|---|---|---|---|---|---|
| `M1_DEMAND_SLACK` | Linear Demand Phillips Curve | $+\kappa_{\text{lin}}\,\text{slack}_{t-1}$ | $\kappa_{\text{lin}} \in [0, 2.5]$ | All 6 economies | Capacity / NAIRU ($u^*_{t|t}$) |
| `M2_CAPACITY_NONLINEAR` | Reverse-L Bottleneck Convexity | $+\kappa_{\text{nl}}\,\max(0,\text{slack}_{t-1})^2$ | $\kappa_{\text{nl}} \in [0, 1.5]$ | All 6 economies | Capacity threshold |
| `M3_ENERGY_IMPORT_SUPPLY` | Energy & Import Cost-Push | $+\beta_{\text{oil}}\pi_t^{\text{oil}} + \beta_{\text{oil},1}\pi_{t-1}^{\text{oil}} + \beta_{\text{imp}}\pi_{t-1}^{\text{imp}}$ | $\beta_{\text{oil}} \in [0, 0.15], \beta_{\text{imp}} \in [0, 0.50]$ | All 6 economies | None (observable) |
| `M4_WAGE_CONFLICT` | Wage-Price Distributional Conflict | Wage eq + $+\lambda_w(\pi_{t-1}^w - \bar{g}_{\text{prod}}) + \theta_f \omega_{t-1}$ + `ACC_labor_share` | $\lambda_w, \theta_f, \theta_w \in [0, 0.8]$ | `US, GBR, AUS, JPN` (wages missing `CAN`/`EA`) | Target shares $\omega_w, \omega_f$ |
| `M5_EXPECTATIONS_ANCHORED` | Anchored Expectations | $\psi \pi_{t-1}^e + \rho_\pi \pi_{t-1}$ + convex updating to $\pi^*$ | $\psi \in [0, 0.95], \lambda_e + a_e \le 0.95$ | All 6 economies | Subjective expectations |
| `M6_FISCAL_TRANSFER_DEMAND` | SFC Fiscal Demand Injection | Enters `slack_t`: $+\phi_{\text{fis}}(-s_{t-1}^{\text{prim}} - \bar{d}) + \phi_w \Delta b_{t-1}$ (indirect inflation via slack) | $\phi_{\text{fis}} \in [0, 0.40], \phi_w \in [0, 0.20]$ | All 6 economies | Structural deficit $\bar{d}$ |
| `M7_FISCAL_VALUATION_FTPL` | Unfunded Fiscal Valuation Proxy | $+\phi_{\text{ftpl}}\,[\max(0, (-s_{t-1}^{\text{prim}}-\bar{d}) - \gamma(b_{t-1}-\bar{b})) + 0.25\max(0, \Delta b_{t-1})]$ | $\phi_{\text{ftpl}} \in [0, 0.75]$ | **`sovereign_fiat` only** (caveat flagged on `EA`) | Expected PV future surpluses |
| `M8_MONETARY_CREDIT` | Monetary Policy & Private Credit | Taylor rule (ZLB) + IS real rate $-\sigma_r r^{\text{gap}} + \delta_{cr}\Delta cr_{t-1} - \delta_{ds}(ds_{t-1}-\overline{ds})$ | $\sigma_r \in [0, 0.50], \delta_{cr}, \delta_{ds} \in [0, 0.35]$ | All 6 economies | Natural real rate $r^*$ |

---

## 4. Structural Verification & Mandatory Regression Tests

Every one of the **24 candidate models** passed all 6 automated verification gates (`compile_and_verify`):
1. **Dimensional consistency** (every equation verified in exact units: `%/yr`, `% GDP`, `% GDP/yr`, `pp`).
2. **Accounting & stock-flow consistency** (all required `ACC_*` identities present and balanced).
3. **Dulmage–Mendelsohn bipartite closure** (exact 1-to-1 matching between endogenous equations and variables: 9–12 equations in 9–12 unknowns depending on active `M4`/`M5` blocks; explicitly treated as necessary, not sufficient).
4. **Z3 SMT parameter feasibility & non-contradiction** (`z3.Solver` certifies box constraints + convex expectation weights).
5. **Z3 SMT denominator non-vanishing** (certifies no denominator factor can vanish on the economic domain $g, \pi \in (-100, 200), \theta_u \ge 0.05$, directly preventing the Milestone 3 soundness bug).
6. **Institutional scope check** (automatically emits a structured scope warning whenever `M7_FISCAL_VALUATION_FTPL` is instantiated on `EA` `monetary_union`).
7. **Post-estimation Jacobian spectral radius** (`verify_dynamic_stability` checks $\rho(J) < 1.02$ at every estimation window; all 24 models remained dynamically stable across `2019Q4–2025Q3`).

### Negative Defect Rejection Tests (`test_structural_filter_rejects_five_defect_classes` — 5/5 PASS)
- Missing `ACC_debt_law` → **REJECTED** (`accounting_ok=False`).
- Milestone-3-style double-counted terminal boundary (`b = 0` added to debt law) → **REJECTED** (`closure_ok=False`, overdetermined).
- Dimensional mismatch (adding `% GDP` stock directly to `%/yr` inflation) → **REJECTED** (`dimensional_ok=False`).
- Contradictory parameter bounds (`rho_pi >= 0.9 ∧ rho_pi <= 0.1`) → **REJECTED** (`z3_params_sat=False`).
- Unguarded zero denominator (`1 / slack_l` where `slack_l` can cross `0`) → **REJECTED** (`denominator_safe=False`, Z3 exhibits counterexample `slack_l = 0`).

---

## 5. Known Structural & Estimation Limitations
1. **Linearized behavioral approximations:** Behavioral equations are semi-linear / piecewise-quadratic quarterly approximations, not micro-founded rational-expectations DSGEs solved via perturbation.
2. **Bounded operational FTPL proxy:** `M7_FISCAL_VALUATION_FTPL` uses an observable unfunded-deficit residual rather than unobserved expected future surpluses; as proved in Lean (`active_passive_same_path`), equilibrium time series cannot cleanly separate active fiscal valuation from contemporaneous demand or regime expectations.
3. **Equation-by-equation regularized NLS vs. full-information Bayesian MCMC:** Fast bounded Ridge NLS (`~0.03s` per model fit) enables thousands of rolling-origin and synthetic runs cleanly, at the cost of ignoring cross-equation contemporaneous error correlations during parameter estimation (though full coupled nonlinear dynamics are enforced during forecasting).
