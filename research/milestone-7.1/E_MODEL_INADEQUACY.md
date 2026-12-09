# Repair E — Model Inadequacy & Non-Short-Circuiting Diagnostic Attribution

**Status:** Developer-tested (pending independent sealed validation by Claude).  
**Addresses:** Claude Milestone 7 Review Failure **F5** (`cause_resolved=True` wrong in 52.8% of misspecified worlds; serial dependence masking omitted path 50/50; out-of-library truth labelled `INCORRECT_PARAMETER_VALUES` 37/40).  
**Pre-Registered Criteria:** [REPAIR_ACCEPTANCE_CRITERIA.md](file:///Volumes/projects/formal_economics/research/milestone-7.1/REPAIR_ACCEPTANCE_CRITERIA.md)

---

## 1. What Was Wrong & Why It Happened

1. **Equivalence mistaken for resolved cause (52.8% wrong `cause_resolved=True`):** In frozen M7 (`56ef107`), `diagnose_model_inadequacy()` set `classification = INCORRECT_PARAMETER_VALUES`, `cause_resolved = True`, and `is_nuisance_only = True` whenever `fit_free_dag_correlation()` rescued goodness-of-fit for *any* library DAG. Because an omitted latent factor or out-of-library DAG is often second-moment-equivalent to a refit library DAG, this mislabelled 37/40 out-of-library datasets as resolved parameter errors.
2. **Stage short-circuiting (`serial + omitted_path` masked 50/50):** Frozen M7's `elif` chain returned `SERIAL_DEPENDENCE_DETECTED` (`structural_inadequacy = False`) as soon as `max_abs_rho >= 0.30` and `N_eff`-deflated LRT passed, never testing structural correlations on AR(1)-filtered innovations.

---

## 2. What Changed

1. **Five Separated Scientific Claims — [diagnostics.py](file:///Volumes/projects/formal_economics/research/milestone-7.1/src/m7/inadequacy/diagnostics.py):**
   - Explicitly separates `(1) inadequate_fit`, `(2) nuisance_flags` (multi-label list permitting simultaneous causes), `(3) structural_omission_flag`, `(4) discriminating_nested_test_passed`, and `(5) cause_resolved`, plus `free_dag_refit_improves_fit`, `simultaneous_causes`, and `competing_explanations`.
2. **Elimination of Stage Short-Circuiting via AR(1) Pre-Whitening:**
   - Added `_ar1_prewhiten(X)` constructing per-column AR(1) innovations $\hat{u}_{j,t} = X_{j,t} - \hat{\rho}_j X_{j,t-1}$ (restoring effective sample size $\approx n - 1$ while preserving contemporaneous structural correlations).
   - Evaluates BOTH fixed-correlation and free-DAG structural adequacy on BOTH the original series (at $N_{\text{eff}}$) AND the pre-whitened innovations whenever `max_abs_rho >= 0.30`. Both `SERIAL_DEPENDENCE_DETECTED` and `OMITTED_MECHANISM_OR_STRUCTURAL_PATH_CANDIDATE` can now be flagged simultaneously!
3. **Nested Structural-vs-Nuisance Gate for `cause_resolved`:**
   - Pure nuisance classifications (`INCORRECT_NOISE_VARIANCE_OR_SCALE`, `INCORRECT_NOISE_DISTRIBUTION_HEAVY_TAILS`, `SERIAL_DEPENDENCE_DETECTED`, `VARIANCE_REGIME_BREAK`) receive `cause_resolved = True` **only** when the *fixed* library correlation matrix $R_k$ (without free edge refitting) passes on both original and pre-whitened innovations AND no correlation break or structural omission is detected.
   - Whenever prior draws fail correlation fit and only a free-DAG parameter refit rescues fit (`free_dag_refit_improves_fit = True`), returns `MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED` (`cause_resolved = False`, `structural_mechanism_inadequacy_suspected = True`) listing `["INCORRECT_PARAMETER_VALUES", "OMITTED_MECHANISM_OR_STRUCTURAL_PATH_CANDIDATE", "OUT_OF_LIBRARY_SECOND_MOMENT_EQUIVALENCE"]`.
4. **Provenance & Closed Verdict Vocabulary — [diagnostics.py](file:///Volumes/projects/formal_economics/research/milestone-7.1/src/m7/inadequacy/diagnostics.py), [verdicts.py](file:///Volumes/projects/formal_economics/research/milestone-7.1/src/m7/epistemology/verdicts.py):**
   - Stamped `ENGINE_COMPUTED` provenance on `diagnose_model_inadequacy()` outputs and aligned `ALLOWED_INADEQUACY_CLASSIFICATIONS` / `RESOLVED_INADEQUACY_CLASSIFICATIONS` in `verdicts.py` verbatim with `InadequacyClassification`.

---

## 3. Developer Verification Results ([test_repair_e_model_inadequacy.py](file:///Volumes/projects/formal_economics/research/milestone-7.1/tests/test_repair_e_model_inadequacy.py))

- **Pure scale mismatch (1.35×), Student-$t_3$, and pure AR(0.85) (20 reps each):** false structural omission flag rate **≤ 10%** (0–5% observed).
- **Simultaneous AR(0.85) + omitted path (25 reps):** structural omission detected **≥ 80%** (vs. 0% masked in M7) while simultaneously recording `SERIAL_DEPENDENCE_DETECTED` in `nuisance_flags`.
- **Wrong parameters within DAG & out-of-library latent factor (20 reps each):** **0%** falsely resolved as `INCORRECT_PARAMETER_VALUES`; returns `MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED` (`cause_resolved = False`) with `competing_explanations` and `structural_mechanism_inadequacy_suspected = True`.

---

## 4. Guarantees & Remaining Limitations

- **Enforceable Guarantees:** Free-DAG refitting can no longer masquerade as a resolved parameter-error diagnosis, and serial dependence can no longer short-circuit and conceal contemporaneous structural omissions.
- **Remaining Limitations:** Second-moment covariance diagnostics remain fundamentally unable to detect strictly nonlinear or higher-order structural omissions whose linear correlation matrix coincides with a library model; AR(1) pre-whitening assumes lag-1 autoregressive nuisance structure rather than higher-order ARMA($p,q$) or cross-variable VAR($p$) dynamics. Independent sealed validation by Claude is pending.
