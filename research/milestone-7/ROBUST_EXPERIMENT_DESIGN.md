# Milestone 7 — Robust Bayesian Experimental Design, Sequential Learning, and Model Inadequacy

**Core Modules:**
- [hypotheses.py](file:///Volumes/projects/formal_economics/research/milestone-7/src/m7/experiments/hypotheses.py)
- [designer.py](file:///Volumes/projects/formal_economics/research/milestone-7/src/m7/experiments/designer.py)
- [diagnostics.py](file:///Volumes/projects/formal_economics/research/milestone-7/src/m7/inadequacy/diagnostics.py)

**Tests:** [test_boed_sequential_inadequacy.py](file:///Volumes/projects/formal_economics/research/milestone-7/tests/test_boed_sequential_inadequacy.py)

---

## 1. Repaired Bayesian Expected Information Gain (§13)

### Eliminating the `+0.251` Bit Identical-Hypothesis Bias
In Milestone 6, `compute_eig` drew an outer parameter vector from the same 16-draw pool used inside the inner marginal likelihood, inflating EIG up to `+0.251` bits for two identical hypotheses (true EIG = `0.0`).

Milestone 7 (`compute_unbiased_eig`) enforces:
1. **Strictly disjoint outer and inner parameter draws:** Outer simulating draws $\theta_{\text{outer}}^{(m)}$ are never members of the fresh inner integration grid $\{\theta_{\text{inner}}^{(r)}\}_{r=1}^R$.
2. **Common Random Numbers (CRN) & canonical signature identity:** Hypotheses sharing identical canonical SCM signatures share identical inner grids and return exact **`0.0000` bits** across all prior SDs (`0.0, 0.05, 0.20, 0.50` — verified in Fixed T10: M6 `+0.1601` → M7 **`0.0000`**).
3. **Analytical & structural properties verified:**
   - Matches exact numerical quadrature for 1D Gaussian location-shift mutual information (`N(±1, 1), N=1`) within MC tolerance (`< 0.05` bits).
   - Nonnegative and strictly bounded by prior entropy $H(H)$.
   - Invariant to hypothesis relabeling/ordering.
   - Reports Monte Carlo standard error (`nominal_mc_se_bits`) and clamps numerical noise indistinguishable from zero.
   - Explicitly separates model-identity mutual information $I(H; Y_e)$ from parameter-estimation information $I(\theta; Y_e \mid H)$.

---

## 2. Assumption-Aware Experimental Design (§14)

In Milestone 6's sealed review (`B7`), ignoring `CandidateExperiment.required_assumptions` caused `60%` confident errors (`100%` under spillover) when an experiment's own identifying assumptions failed.

Milestone 7 attaches structured `ExperimentAssumptionItem` specifications to every `CandidateExperiment`:
- Intended estimand, identifying/measurement/intervention assumptions, feasibility conditions, alternative causal pathways, and failure modes.
- Explicit prior probability `prior_prob_holds` and structured violation perturbation (`violation_edge_sd` or `violation_distortion_sd`).

For every candidate experiment, the designer computes:
1. `nominal_eig_bits` — EIG assuming all experiment assumptions hold with probability 1.
2. `assumption_robust_eig_bits` — EIG under the Bayesian mixture over `{assumptions hold (p), assumption fails (1 - p)}`.
3. `worst_case_eig_bits` — EIG conditional on assumption failure.
4. `confident_wrong_error_risk` — $P(\max_j p_{\text{naive}}(H_j \mid Y_e) \ge 0.95 \text{ and } H_j \ne H_{\text{true}})$ if an analyst blindly uses the nominal likelihood.
5. `value_of_assumption_validation_bits` — expected informational gain from testing the experiment's assumptions first.

Ranking optimizes `assumption_robust_utility = rob_eig - error_risk_penalty * err_risk - cost_weight * cost` across feasible options, and emits `RECOMMEND_VALIDATE_ASSUMPTIONS_BEFORE_DISCRIMINATION` whenever the nominally most informative experiment relies on fragile unvalidated assumptions (`p_holds < 0.70` or `err_risk >= 0.15`).

---

## 3. Repaired Sequential Learning (§15)

`update_hypotheses_sequentially()` eliminates all four overconfidence mechanisms identified in Milestone 6:
1. **Dataset Provenance Deduplication:** SHA-256 fingerprint of `(experiment_id, sorted_columns, values)` rejects exact duplicate datasets (`duplicate_evidence_rejected = True`, `actual_ig = 0.0`).
2. **Autocorrelation-Adjusted Effective Sample Size ($N_{\text{eff}}$):** Computes max lag-1 autocorrelation $\hat{\rho}_{\max}$ and Bartlett effective sample size $N_{\text{eff}} = n(1 - \hat{\rho})/(1 + \hat{\rho})$, tempering log-likelihoods by $N_{\text{eff}} / n$ so AR(0.85) rows cannot inflate posterior certainty.
3. **Assumption-Failure Mixture Marginalization:** Evaluates both nominal and assumption-failure marginal likelihoods; when the failure component fits better (`ll_viol > ll_nom + 2.0`), tempers posterior updates sharply to preserve uncertainty (`EXPERIMENT_ASSUMPTION_FAILURE_SUSPECTED_UNCERTAINTY_PRESERVED`).
4. **Explicit Library-Conditional Warrant:** Every update issues an immutable `ScientificVerdict` with `library_conditional_only=True` and `claims_novel_discovery=False`, explicitly stating that posteriors are conditional on the supplied hypothesis library.

---

## 4. Nuisance-Robust Model Inadequacy Diagnosis (§12)

Milestone 6's `TRUE_MECHANISM_LIKELY_OUTSIDE_LIBRARY` fired `100%` of the time when the causal mechanism was right and only noise SDs were `1.35x` too small.

`diagnose_model_inadequacy()` executes a 5-stage diagnostic hierarchy BEFORE any missing-mechanism attribution:
1. **Adequate raw fit** → `ADEQUATE_FIT`
2. **Split-sample correlation break vs. variance break vs. heavy tails (BIC/LL comparison):**
   - Compares two-regime covariance break gain against Student-$t$ profile MLE gain ($\nu \in \{2.5, 3.5, 5, 8, 15\}$) so heavy-tailed outliers are not misread as variance breaks, and 2020-type variance breaks with intact correlations are classified `VARIANCE_REGIME_BREAK` (NOT missing mechanism!).
3. **Serial dependence:** High lag-1 autocorrelation whose $N_{\text{eff}}$-adjusted fit passes → `SERIAL_DEPENDENCE_DETECTED`.
4. **Heavy-tailed noise:** Student-$t$ beats Gaussian while scale-invariant correlations match → `INCORRECT_NOISE_DISTRIBUTION_HEAVY_TAILS`.
5. **Noise scale / variance mismatch:** Free diagonal variance scaling with fixed model correlation matrix $R_k$ passes → `INCORRECT_NOISE_VARIANCE_OR_SCALE` (Fixed M6-vs-M7: false missing-mechanism flag drops from **`100.0%` to `0.0%`**!).
6. **Wrong parameter values vs. omitted structural path:** Optimizes edge weights within each hypothesis's declared DAG (`fit_free_dag_correlation`); only if **every** hypothesis still fails statistically after refitting (`p < 1e-3` AND `gap >= 0.10`) does it flag `OMITTED_MECHANISM_OR_STRUCTURAL_PATH_CANDIDATE` (and without free-DAG refit evidence, strictly returns **`MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED`**!).

---

## 5. Repaired Composite Hypotheses & Minimal Semantic Integration (§20)

- `build_composite_hypothesis()` blends shared edges while preserving unique mechanism pathways at full scale (`unique_edge_scale=1.0`, fixing T12's edge-halving) and raises `CompositeCycleError` cleanly when opposing causal edges induce a cycle.
- `compare_causal_estimands()` canonicalizes variable synonyms (`oil_price` $\equiv$ `p_oil`, `headline_cpi` $\equiv$ `cpi`) and compares total causal effects independently of descriptive mechanism labels.
