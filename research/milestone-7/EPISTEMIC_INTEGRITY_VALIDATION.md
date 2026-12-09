# Milestone 7 — Epistemic Integrity Validation, Adversarial Tests, and Fixed Regression Comparison

**Executable Code:**
- Adversarial Warrant Suite: [test_adversarial_warrants.py](file:///Volumes/projects/formal_economics/research/milestone-7/tests/test_adversarial_warrants.py)
- Estimation / Certificate / Audit Suite: [test_estimation_certificates_audit.py](file:///Volumes/projects/formal_economics/research/milestone-7/tests/test_estimation_certificates_audit.py)
- BOED / Sequential / Inadequacy Suite: [test_boed_sequential_inadequacy.py](file:///Volumes/projects/formal_economics/research/milestone-7/tests/test_boed_sequential_inadequacy.py)
- Blind CLI Integration Suite: [test_blind_interface.py](file:///Volumes/projects/formal_economics/research/milestone-7/tests/test_blind_interface.py)
- Fixed M6-vs-M7 Comparison Script & Output: [run_fixed_regression_comparison.py](file:///Volumes/projects/formal_economics/research/milestone-7/scripts/run_fixed_regression_comparison.py) → [m7_fixed_regression_comparison.json](file:///Volumes/projects/formal_economics/research/milestone-7/results/m7_fixed_regression_comparison.json)

---

## 1. Adversarial Warrant Promotion Tests (`13 / 13` Rejected as Required, §6)

Every unsupported scientific promotion listed in Directive §§5–6 was explicitly attacked across direct construction, attribute mutation, API calls, and JSON deserialization (`ScientificVerdict.from_dict()` / `warrant-check` CLI):

| Adversarial Attack | Entry Path Tested | Outcome |
|---|---|---|
| Direct `ScientificVerdict(...)` instantiation without `_VERDICT_TOKEN` | Public constructor | **BLOCKED** (`WarrantViolationError`) |
| Post-issuance mutation (`verdict.status = ...`) | Attribute assignment | **BLOCKED** (`AttributeError`) |
| Statistically significant OLS regression promoted to `CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY` without identification strategy | `issue_scientific_verdict` | **BLOCKED** (`WarrantViolationError`) |
| Valid graph with no empirical estimation promoted to precisely estimated causal effect | `issue_scientific_verdict` | **BLOCKED** (`WarrantViolationError`) |
| Strong first stage ($F = 120$) with contradicted exclusion restriction | `issue_scientific_verdict` | **BLOCKED** (`WarrantViolationError`) |
| Randomized intervention with interference (`interference_detected=True`) | `issue_scientific_verdict` | **BLOCKED** (`WarrantViolationError`) |
| Precisely estimated association with invalid measurement model | `issue_scientific_verdict` | **BLOCKED** (`WarrantViolationError`) |
| Raw GoF rejection (`inadequacy_cause_resolved=False`) promoted to missing-mechanism / cause-resolved | `issue_scientific_verdict` | **BLOCKED** (`WarrantViolationError`) |
| Lean mathematical theorem whose premises are unverified for empirical institution | `issue_scientific_verdict` | **BLOCKED** for empirical provenance; allowed as abstract conditional theorem |
| Hypothetical fiscal BOED ranking promoted to empirical finding | `issue_scientific_verdict` | **BLOCKED** (`HYPOTHETICAL_DESIGN_CALCULATION_ONLY` required) |
| Weak IV (`INSUFFICIENT_IDENTIFYING_VARIATION`) promoted to `IDENTIFICATION_ASSUMPTION_CONTRADICTED` | `issue_scientific_verdict` | **BLOCKED** (`WarrantViolationError`) |
| Statistically insignificant estimate without TOST promoted to negligible/zero | `issue_scientific_verdict` | **BLOCKED** (`WarrantViolationError`) |
| Assumed graph marked `graph_reality_verified=True` | `issue_scientific_verdict` + JSON | **BLOCKED** (`WarrantViolationError`) |
| Developer self-test labeled `is_independent_validation=True` | `issue_scientific_verdict` | **BLOCKED** (`WarrantViolationError`) |
| Fixed-library model selection labeled `claims_novel_discovery=True` | `issue_scientific_verdict` | **BLOCKED** (`WarrantViolationError`) |
| Tampered JSON (flipped `verdict_status`, mutated `beta`, stripped `identification`, or forged `graph_reality_verified=True`) | `ScientificVerdict.from_dict` & `warrant-check` CLI | **BLOCKED** (exit code `2`, `WarrantViolationError`) |

Non-linear positive controls (`test_non_linear_dimensions_...`) confirmed that accounting identities (`T1`) and predictive associations (`T5`) succeed cleanly without requiring causal identification.

---

## 2. Fixed-Scenario Regression Comparison: Milestone 6 (`v6.1.0`) vs. Milestone 7 (`v7.0.1`)

Per Directive §22, **only the engine changed** — identical scenarios, identical seeds, and identical scoring rules were executed on both preserved Milestone 6 (`m6`) and Milestone 7 (`m7`):

### A. Disclosed Milestone 6 Counterexamples (`30` Replications per Cell; `20` for Nuisance Scale)

| Fixed Counterexample | Metric | **Milestone 6 (`v6.1.0`)** | **Milestone 7 (`v7.0.1`)** | Genuine Engine Improvement? |
|---|---|---:|---:|---|
| **T1 Backdoor (iid confounder, $\beta=0.30$)** | Mean $\hat{\beta}$ / 95% CI Cov | `1.0181` / **`0.0%`** | **`0.3048`** / **`100.0%`** | **Yes** (lag bias eliminated) |
| **T1 Backdoor (persistent $\rho=0.9$, $\beta=0.30$)** | Mean $\hat{\beta}$ / Cov / False Contra | `0.5719` / **`0.0%`** / **`93.3%`** | **`0.2994`** / **`96.7%`** / **`0.0%`** | **Yes** (bias + false contra eliminated) |
| **T2 Valid Strong IV ($N=500$, $\beta=0.40$)** | 95% CI Cov / False Contra | `100.0%` / `0.0%` | **`96.7%`** / `3.3%` | Calibrated (~95% nominal) |
| **T3 Valid Weak IV ($F \approx 4$, $\beta=0.80$)** | False Contra / AR 95% Cov | **`83.3%`** / (discarded) | **`0.0%`** / **`93.3%`** | **Yes** (weakness separated from invalidity) |
| **T4 Classical Measurement Error (`rel=0.3`, valid IV)** | False Contra / 95% CI Cov | **`100.0%`** / — | **`0.0%`** / `83.3%` | **Yes** (false contra eliminated; note CI cov below 90% on this 30-rep cell — see §3) |
| **T10 Identical Hypotheses EIG (`prior SD = 0.05 / 0.20 / 0.50`)** | EIG (bits; truth `0.0`) | `0.000 / 0.045 / 0.160` | **`0.000 / 0.000 / 0.000`** | **Yes** (upward bias eliminated) |
| **Nuisance Noise Scale `1.35x` (correct mechanism)** | False Missing-Mechanism Flag | **`100.0%`** (`20/20`) | **`0.0%`** (`0/20`) | **Yes** (nuisance separated from mechanism) |

### B. Preserved Milestone 6 `v6.1.0` Audit Scenarios (`seeds 6101..6115`, `15` Runs Each)

| Preserved M6 Scenario | M6 Expected Match | M7 Expected Match | M6 95% CI Cov | M7 95% CI Cov |
|---|---:|---:|---:|---:|
| `A1_valid_iv_large` | `100.0%` | **`100.0%`** | `86.7%` | `86.7%` |
| `A2_valid_iv_small_noisy` | `66.7%` | **`66.7%`** | `86.7%` | `86.7%` |
| `A3_valid_iv_true_zero_precise` | `60.0%` | **`73.3%`** | `93.3%` | `93.3%` |
| `A4_valid_clean_intervention` | `100.0%` | **`100.0%`** | `100.0%` | `100.0%` |
| `B1_overid_invalid_iv` | `100.0%` | **`100.0%`** | `0.0%` (biased IV) | `0.0%` (biased IV) |
| `B2_regime_shifting_invalid_iv` | `100.0%` | **`100.0%`** | `0.0%` (biased IV) | `0.0%` (biased IV) |
| `B3_imperfect_compliance_selection` | `100.0%` | **`100.0%`** | `0.0%` (biased) | `0.0%` (biased) |
| `B4_invalid_iv_negative_control` | `100.0%` | **`100.0%`** | `0.0%` (biased IV) | `0.0%` (biased IV) |

On identical preserved M6 scenarios and seeds, Milestone 7 maintains `100%` detection on all detectable invalid designs (`B1–B4`) and improves `A3` precise-zero TOST detection from `60.0%` to `73.3%` purely via engine improvements (exact quadratic AR sets + HC1 debiased $t$-calibrated SEs rather than gratuitous HAC on iid data).

---

## 3. Remaining Unresolved Defects & Limitations (Disclosed Candidly)

1. **Severe Measurement Attenuation Finite-Sample Wald CI Coverage (`T4 rel=0.3`):** Under very noisy measurement (`rel=0.3`), 2SLS Wald CI coverage on the 30-rep fixed cell was `83.3%` (due to lowered effective first-stage $F$ from measurement noise inflating $X$ variance — finite-sample 2SLS Wald intervals under-cover when effective $F$ drops, whereas exact AR intervals remain calibrated). Routing noisy-treatment IVs with moderate effective $F$ to AR confidence intervals as the primary interval is a straightforward refinement.
2. **Variance Break vs. Stationary Heavy Tails (`S06`):** Both are accurately kept out of missing-mechanism claims (`0%` false missing mechanism), but a 2-regime Gaussian scale mixture was sub-labeled `INCORRECT_NOISE_DISTRIBUTION_HEAVY_TAILS` instead of `VARIANCE_REGIME_BREAK` because Student-$t$ was fit on pooled rather than within-half residuals.
3. **Omitted Control-Autocorrelation Edge in `S01`:** When lagged and contemporaneous controls are represented as distinct nodes in a static DAG without an edge connecting `w_l1 -> w`, the DAG-CI checker flags `w _|_ w_l1`. Users specifying dynamic graphs must include autoregressive edges among dynamic controls.
4. **Selection on Outcomes / Colliders (Sample Selection):** Still cannot be automatically inferred unless declared in the causal graph or timing specification.
5. **Python Runtime vs. Lean Kernel:** Warrant enforcement guarantees API- and serialization-level integrity, not memory-isolated formal verification against deliberate reflection.
6. **Independent Blind Validation Pending:** All Milestone 7 evaluations above are developer-side; true validation requires Claude's fresh sealed Milestone 7 blind suite.
