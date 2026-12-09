# Milestone 7 — Estimation, Graph-Dependent Certificates, and Assumption Auditing Repairs

**Core Modules:**
- [timing.py](file:///Volumes/projects/formal_economics/research/milestone-7/src/m7/identification/timing.py)
- [certificates.py](file:///Volumes/projects/formal_economics/research/milestone-7/src/m7/identification/certificates.py)
- [estimators.py](file:///Volumes/projects/formal_economics/research/milestone-7/src/m7/estimation/estimators.py)
- [auditor.py](file:///Volumes/projects/formal_economics/research/milestone-7/src/m7/audit/auditor.py)

**Regression Tests:** [test_estimation_certificates_audit.py](file:///Volumes/projects/formal_economics/research/milestone-7/tests/test_estimation_certificates_audit.py)

---

## 1. Explicit Variable Timing & Corrected Estimation Pipeline (§7)

### Root Cause of the Milestone 6 Backdoor Disaster (`1.02` vs. `0.30`)
Milestone 6 applied a blanket `.shift(1)` to every control column in backdoor OLS, IV 2SLS, and intervention OLS, and blindly injected `y_l1, y_l2` even into static cross-sectional regressions. On a contemporaneous backdoor design ($W_t \to X_t, W_t \to Y_t$, true $\beta = 0.30$), conditioning on $W_{t-1}$ left $W_t$ completely unadjusted, yielding mean $\hat{\beta} = 1.018$ (`0%` CI coverage) for iid $W_t$ and `93–100%` false lead-placebo contradictions for persistent $W_t$.

### Milestone 7 Repair (`TimingSpec`)
`TimingSpec` makes timing explicit with 11 distinct `VariableTimingRole` values:
- `CONTEMPORANEOUS_CONTROL` (default shift = `treatment_lag`, zero blanket lagging!)
- `LAGGED_CONTROL` (explicit `lag_relative_to_treatment >= 1`)
- `PRETREATMENT`
- `POST_TREATMENT`, `MEDIATOR`, `COLLIDER` — **explicitly rejected** for total causal effects!
- `TIME_VARYING_CONFOUNDER` with `affected_by_prior_treatment=True` — returns explicit **`UNSUPPORTED_DESIGN_OR_ESTIMAND`** instead of silently substituting biased static regression!
- `FEEDBACK_VARIABLE` — handled cleanly with simultaneous-feedback certificates and IV shifters.
- Lagged outcomes (`outcome_lags`) are included ONLY when explicitly declared.

### Independent Statistical Verification
- `estimate_backdoor_ols()` matches `statsmodels.OLS(..., cov_type="HC3")` to `< 1e-3` on contemporaneous and explicitly lagged designs.
- `estimate_iv_2sls_and_ar()` uses **only** `certificate.verified_instruments`, matches `linearmodels.iv.IV2SLS(..., cov_type="robust", debiased=True)` to `< 1e-3`, reports `IVLIML` cross-checks, and reports **both** conventional $F$ and heteroskedasticity/HAC-robust $F$.

---

## 2. Genuinely Graph-Dependent Identification Certificates (§8)

Milestone 6's vacuous `_graph_specific_linear_z3_check` (which solved the same UNSAT tautology for every graph) is **deleted**.

`build_graph_dependent_certificate()` now performs:
1. **Canonical Graph Hash (`graph_hash`):** SHA-256 of sorted observed/unobserved nodes, edges, feedback pairs, instruments, and institutional assumptions.
2. **Unbounded Graphical Criteria (`networkx`):** Descendant/collider rejection, unbounded d-separation in $G_{\underline{X}}$ for backdoor, IV, intervention, and environment invariance, plus explicit handling of simultaneous feedback `feedback_pairs`.
3. **Genuinely Graph-Dependent Symbolic Matrix Verification (`SymPy`):** Directly constructs the structural adjacency matrix $B(G)$ and diagonal noise variance matrix $\Omega(G)$ from the **actual edges of $G$** (including `feedback_pairs`), computes the closed-form reduced-form covariance $\Sigma(G) = (I - B(G))^{-1} \Omega(G) (I - B(G))^{-T}$, derives the exact symbolic probability limit of the proposed estimator via Schur complement, and tests `simplify(plim(G) - tau_XY(G)) == 0`!
   - Valid IV ($Z \to X \to Y, U \to X, Y$): symbolic `bias_expr == "0"`.
   - Adding direct edge $Z \to Y$: symbolic `bias_expr` explicitly contains `b_z_to_y / b_z_to_x` → `NOT_IDENTIFIED_UNDER_STATED_GRAPH`.
   - M-bias collider $W$ ($U_1 \to X, W; U_2 \to W, Y$): symbolic `bias_expr != "0"` → `NOT_IDENTIFIED_UNDER_STATED_GRAPH`.
   - Simultaneous feedback $X \leftrightarrow Y$: backdoor fails (`bias_expr != "0"`), while valid exogenous shifter $Z \to X$ yields exact symbolic recovery (`bias_expr == "0"`).
4. **Explicit Five-Property Separation:** Every certificate separates:
   - `graphical_validity`
   - `logical_consistency`
   - `conditional_identification`
   - `empirical_credibility` (`"NOT_ESTABLISHED_BY_CERTIFICATE_REQUIRES_EMPIRICAL_AUDIT"`)
   - `graph_reality_match` (ALWAYS `"ASSUMED_NOT_VERIFIED"` — never upgraded!)

---

## 3. Calibrated Statistical Uncertainty & Exact Quadratic AR Sets (§11)

- **Adaptive Covariance Selection + Student-$t$ Critical Values:** Tests residual AR(1) serial dependence (`_detect_serial_dependence`) and checks `TimingSpec.is_time_series`. Non-autocorrelated data use `HC3` (OLS) or `HC1_debiased` (IV2SLS) with exact `student_t` critical values; serially dependent data use Bartlett Newey–West HAC with Andrews/NW plug-in bandwidth $\lfloor 4 (n/100)^{2/9} \rfloor$ and `student_t` quantiles.
- **Exact Quadratic Anderson–Rubin (AR) Inversion:** For single-IV designs ($k_Z = 1$), `anderson_rubin_confidence_set()` solves the exact Fieller/AR quadratic inequality with finite-sample $F(1, n-k)$ critical values — eliminating grid-edge truncation artifacts and distinguishing bounded intervals, disjoint two-ray complements, and $(-\infty, +\infty)$.
- **Explicit SESOI Discipline:** TOST uses `student_t` quantiles and explicitly tags `sesoi_source="data_dependent_std_warning"` whenever a caller omits raw `sesoi_raw`.

---

## 4. Evidence-Based Assumption Auditing & Testable vs. Untestable Distinction (§§9–10)

| Defect in M6 | Milestone 7 Repair | Empirical Result (Fixed M6 vs. M7) |
|---|---|---|
| Weak IV ($F < 10$) labeled `CONTRADICTED` | `WEAK_VARIATION_CHECK` sets `INSUFFICIENT_IDENTIFYING_VARIATION` → routes to AR sets (`INSUFFICIENT_PRECISION_OR_WEAK_IDENTIFICATION`). | T3 ($F=4$): false contradiction **`83.3% -> 0.0%`**, AR 95% coverage **`93.3%`**. |
| Classical measurement error contradicted valid 2SLS | `MEASUREMENT_PROXY_CHECK` sets `MEASUREMENT_ATTENUATION_DETECTED`; consistent 2SLS remains valid while naive OLS is blocked. | T4 (`rel=0.3`): false contradiction **`100.0% -> 0.0%`**. |
| Simultaneous feedback contradicted 15/15 | `_graph_ci_tests` skips invalid static d-separations involving feedback nodes (`X` is a collider on `Z -> X <- Y`!). | Dynamic Oil `S02`: bias **`0.0037`**, false contradiction **`0.0%`**. |
| Uncontrolled multiplicity across ~12 tests | **Benjamini–Hochberg FDR** applied across all necessary-implication tests; analytical power (`power_025sd`) reported on every test. | T2 (`N=500`): coverage **`96.7%`**, false contra **`3.3%`**. |
| Irreversible contradiction latch | `evidence_history` preserved permanently; `supersede_evidence()` revises erroneous tests; conflicting active tests yield `CONFLICTING_EVIDENCE_INCONCLUSIVE`. | Verified in `test_t5_...`. |
| Supplied graph marked verified | `A_GRAPH_MATCHES_REALITY` stays `NOT_IDENTIFIABLE_FROM_AVAILABLE_EVIDENCE`; warrant layer rejects any `graph_reality_verified=True`. | Enforced structurally across all paths. |
