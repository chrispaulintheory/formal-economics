# Milestone 4 Recommendation: Closing the Discovery Loop

## 1. The Most Consequential Remaining Obstacle

Milestone 3 proved that Formal Economics can now formalize small multi-period macro models in exact arithmetic, extract minimal unsatisfiable subsets, and verify core closure properties in Lean 4. **Yet the project has not discovered a single fact about how the real economy works.**

The most consequential obstacle preventing Formal Economics from achieving scientific discovery is **the absence of an empirical feedback loop connecting formal mechanisms to quantitative data**:
1. **Models are calibrated by hand to stylized 3-period toy numbers** (`B0 = 96, Y* = 100, sbar = (10, 20, 70)`), never estimated on historical time series.
2. **All decisive theoretical variables are treated as unmeasured latents** without operational proxies or state-space filtering (`expected PV of surpluses`, `capacity Y*`, `wage/profit targets`).
3. **The exact Gröbner-basis solver (`~65 s` per 19-unknown model) cannot scale** beyond 3 periods, forcing artificial finite-horizon truncations (`TERMINAL: B_3 = 0`) that generate spurious mathematical artifacts (such as the "forward-looking household" overdetermination rule).
4. **Logic and evidence are disconnected** (documented control failures `C6` and `C7`): the pipeline verifies internal consistency without scoring empirical fit, out-of-sample forecast accuracy, or premise validity.

Adding more YAML schemas, more prose taxonomy rules, or more 2-period Lean theorems will **not** overcome this obstacle.

## 2. Recommended Milestone 4 Architecture: An End-to-End Falsifiable Discovery Pipeline

Milestone 4 should build and execute a **working, automated, quantitative discovery-and-falsification pipeline** on real macroeconomic time series, following the 9-stage loop:

1. **Represent competing mechanisms on a rich, multi-quarter substrate:** Move from 3-period toy models to quarterly dynamic models ($T = 40\text{–}120$ quarters) with **explicit observable series** (FRED/ALFRED: PCE inflation, GDP, unemployment/capacity utilization, federal primary surplus, debt-to-GDP, maturity structure, policy rate, wage share, survey expectations).
2. **Generate alternative model structures automatically (with typed interfaces):** Use typed block interfaces so that finite-horizon boundary double-counting is impossible by construction. Include **non-toy candidate mechanisms**:
   - Active vs. passive fiscal rules (including Leeper-style continuous debt-response parameter $\gamma$, not just binary exogenous/residual);
   - Short- vs. long-term debt maturity structure;
   - Representative Euler vs. TANK (mixed hand-to-mouth + bond-pricing) vs. SFC households;
   - Forward-looking NK Phillips curve vs. backward-looking conflict/mark-up pricing vs. nonlinear capacity-bottleneck pricing ($\kappa(Y/Y^*)$);
   - Exogenous supply/energy shock channels (oil/global supply-chain indices).
3. **Reject mathematically and accounting-inconsistent models automatically:** Use Lean 4 + fast structural/SMT checks (fixing the Rabinowitsch denominator-clearing bug in `solver.eq_consistent`) strictly as a **front-end filter** on the symbolic equations—not as the numerical simulator.
4. **Estimate surviving models on historical data:** Estimate free parameters (e.g., $\kappa, \gamma, \lambda, \theta_f, \theta_w$) via Bayesian/Kalman state-space estimation or nonlinear least squares on a pre-specified **training window** (e.g., US quarterly data 1965Q1–2019Q4, or multi-country OECD panels for more independent fiscal/inflation episodes!).
5. **Test surviving models on held-out out-of-sample data:** Evaluate multi-horizon (1Q, 4Q, 8Q) conditional and unconditional forecasts on held-out episodes (e.g., 2020Q1–2025Q4, plus cross-country inflation surges in UK, Eurozone, Japan, Australia—solving the $N=1$ US-episode bottleneck!).
6. **Compare against simple statistical benchmarks:** Score every surviving model quantitatively (RMSE, CRPS, log predictive score, Diebold–Mariano tests) against **Random Walk**, **AR(4)/BVAR**, and **SPF/Consensus**—with **strictly matched real-time information sets** (no vintage leakage).
7. **Identify failed assumptions automatically:** Map out-of-sample forecast errors back to specific mechanism blocks (e.g., does adding long-term debt or TANK households or energy-cost pass-through significantly reduce forecast error? Which blocks degrade out-of-sample fit?).
8. **Generate revised hypotheses:** Use residual diagnostics / sparse symbolic discovery (e.g., testing nonlinear capacity terms or regime-switching fiscal rules) to propose new candidate blocks that are then re-verified for accounting consistency and re-tested on held-out panels.
9. **Produce prospective, timestamped, quantitative predictions:** Commit cryptographically hashed (git-timestamped) numerical probability distributions for 2027Q1–2028Q4 inflation, output, and debt paths from the top-performing surviving models, to be scored automatically when ALFRED releases arrive.

## 3. Open-Source Tools That Substantially Accelerate This Work

Rather than writing slow custom SymPy Gröbner solvers for dynamics, Milestone 4 should separate **symbolic verification** from **numerical estimation**:

- **Symbolic/Verification layer (front-end):**
  - **Lean 4** (already installed) for core accounting identities and structural theorems.
  - **Z3 (`z3-solver`)** or **SymPy + Rabinowitsch saturation** for fast nonlinear admissibility and MUS checks.
- **Numerical DSGE / State-Space / SFC Estimation layer (back-end):**
  - **`statsmodels`** (Kalman filter / state-space MLE) or **PyMC / NumPyro / JAX** (fast differentiable Bayesian state-space estimation of small nonlinear macro models—runs in seconds on CPU/GPU).
  - **`gEconpy`** (Python DSGE solver/estimator) or **Dynare / Julia (`MacroModelling.jl`, `StockFlow.jl`)** for linearized/nonlinear perturbation and SFC simulation.
  - **Macroeconomic Model Data Base (MMB)** equations as standardized external benchmarks so Formal Economics is tested against real published models, not just self-authored 3-period toys.
  - **PySR / PySINDy** *only* on constrained residual blocks (e.g., discovering nonlinearities in the price-utilization curve $\kappa(Y, \text{supply})$) after accounting identities are enforced structurally.

## 4. Concrete, Executable, Falsifiable Experiment for Milestone 4

### Experiment Title: **Cross-Country Out-of-Sample Mechanism Tournament on the 2020–2025 Inflation Surge**

**Why this experiment:** It directly breaks the $N=1$ US-episode trap, eliminates qualitative-forecast ambiguity, tests real competing mechanisms (fiscal backing vs. demand-capacity vs. wage-price conflict vs. energy/supply pass-through), and produces falsifiable quantitative scores.

**Protocol (pre-registered before estimation):**
1. **Dataset:** Quarterly data (1995Q1–2025Q4) for **6 sovereign fiat economies with heterogeneous fiscal and energy shocks** (US, UK, Euro Area, Canada, Australia, Japan) from FRED/OECD/BIS: CPI/core CPI, real GDP, unemployment/capacity utilization, primary deficit/GDP, debt/GDP & average maturity, policy rate, nominal wage growth, and import/energy price index.
2. **Candidate model space (~24–36 structurally verified models):** Built by composing 4 typed slots:
   - *Fiscal-debt block:* (a) no fiscal channel; (b) active-fiscal valuation proxy (unfunded deficit/debt impulse weighted by maturity); (c) endogenous tax/transfer demand impulse.
   - *Household block:* (a) Euler/Ricardian; (b) TANK (estimated hand-to-mouth share $\lambda$); (c) SFC wealth/income rule.
   - *Pricing block:* (a) linear Phillips curve; (b) nonlinear/convex capacity-bottleneck curve; (c) wage-price conflict with energy/import cost pass-through.
   - *Expectations block:* (a) backward-looking; (b) survey/market-anchored.
3. **Training & Held-Out Split:**
   - **Train:** 1995Q1–2019Q4 (estimate parameters per country or hierarchically across countries).
   - **Held-out test:** 2020Q1–2025Q4 (rolling 4-quarter and 8-quarter conditional forecasts given observed fiscal, monetary, and energy shocks, plus unconditional forecasts).
4. **Benchmarks:** Random Walk, Country-specific AR(4), and Consensus/SPF forecasts (strictly vintage-matched).
5. **Falsification Criteria:**
   - Any mechanism block whose inclusion fails to beat AR(4) / RW on held-out 4Q/8Q RMSE across the 6-country panel is flagged **empirically unsupported**.
   - Any model that fits 1995–2019 in-sample but collapses out-of-sample in 2020–25 triggers automated **residual attribution** (identifying whether the failure tracks energy shocks, nonlinear capacity tightening, or unfunded fiscal impulses).
6. **Blind Control Requirement (parallel deliverable):** Execute the sealed reviewer-authored blind control suite (`ADVERSARIAL_CONTROL_RESULTS.md` §3) in Milestone 4 to validate the debugger/schema without author leakage.
7. **Prospective Registration:** Publish timestamped 2027–2028 quantitative inflation/debt forecasts from the top 3 surviving tournament models in a sealed git commit.

This single experiment moves Formal Economics from *comparing hand-coded toy models* to *testing, eliminating, and reconstructing economic explanations against reality*.
