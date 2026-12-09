# Milestone 6 — Frozen Experimental Evaluation Protocol (`v6.0.0-frozen`)

**Frozen Configuration:** [m6_protocol_frozen.yaml](file:///Volumes/projects/formal_economics/research/milestone-6/configs/m6_protocol_frozen.yaml)  
**Evaluation Runner:** [run_m6_synthetic_evaluation.py](file:///Volumes/projects/formal_economics/research/milestone-6/scripts/run_m6_synthetic_evaluation.py)  
**Status:** Committed and frozen **prior to executing** the Milestone 6 synthetic evaluation (`Directive §§13, 26`). Scoring rules and thresholds will **never** be modified retrospectively.

> [!IMPORTANT]
> **Epistemic Scope:** Developer-authored synthetic evaluations test whether the Milestone 6 engine satisfies its design invariants across controlled environments A–G. They do **not** constitute independent validation, which requires Claude's fresh, sealed blind suite using the frozen CLI (`scripts/run_m6_blind_interface.py`).

---

## 1. Frozen Engine Rules

1. **Assumption Epistemology (`m6.assumptions.epistemology`):** 10 non-mutually-exclusive categories, 10 explicit epistemic statuses, zero scalar truth scores. Passing a necessary implication (`necessary_implication`) NEVER promotes an untestable assumption to `EMPIRICALLY_SUPPORTED`.
2. **Substantive Certificates (`m6.formal.certificates`):** Unbounded NetworkX d-separation (`nx.is_d_separator`), exact graph/dataset membership checks, observability checks, Z3 institutional consistency, empirical first-stage separation (`F >= 10, p < 0.05`), and explicit `UNTESTABLE_WITH_AVAILABLE_EVIDENCE` / `ASSUMED_NOT_VERIFIED` exclusion clauses. Zero blanket `PROVEN` labels.
3. **Assumption-Testing Engine (`m6.audit.assumption_auditor`):**
   - Overidentification (Hansen $J$ / Wooldridge HAC): contradicts joint validity at $p < 0.01$.
   - Cross-regime IV stability: contradicts constant homogeneous IV at $p < 0.005$ (when both halves have $F \ge 5$).
   - Lead placebo & negative-control outcomes: contradict exogeneity/exclusion at $p < 0.01$ (with practical effect guard on negative controls).
   - Intervention compliance & pre-treatment severing: contradicts clean surgical `do(X)` on imperfect compliance with selective take-up ($p < 0.01$ or compliance $R^2 < 0.65$) or high unsevered pre-treatment predictability ($R^2 \ge 0.25, p < 0.001$).
   - Weak-IV-robust Anderson–Rubin 95% & 90% confidence sets, Cinelli–Hazlett $RV_{q=1}$, and Conley–Hansen–Rossi plausibly exogenous UCI bounds ($\gamma_{\max} = 0.10$ SD).
4. **Causal Uncertainty Verdicts (`m6.verdicts.causal_verdicts`):**
   - `PRACTICALLY_NEGLIGIBLE_EFFECT_SUPPORTED` strictly requires TOST equivalence ($p_{\text{TOST}} < 0.05$ against $\pm\text{SESOI}$ AND bounded 90% AR set inside $(-\text{SESOI}, +\text{SESOI})$).
   - Wide CIs / insignificant effects that fail TOST receive `INSUFFICIENT_PRECISION`, NEVER a zero-effect / refuted verdict.
   - Standardized SESOI = `0.10` SD default (`0.15` SD in precise-zero benchmark `A3`).
5. **BOED Discriminating Experiment Designer (`m6.experiments.designer`):**
   - Expected Information Gain $\text{EIG}(e) = I(H; Y_e \mid D_{\text{obs}})$ in bits via Monte Carlo integration (`n_mc_outer = 36`, `n_param_inner = 16`) over parameter priors, finite sample size $N_e$, proxy reliability $\lambda_e$, and contamination noise $\sigma_{\text{contam}}$.
   - Informativeness gate: `EIG >= 0.15` bits AND `discrimination_power_post80 >= 0.55`; otherwise outputs `NO_SUFFICIENTLY_INFORMATIVE_EXPERIMENT`.
   - Feasibility separation: `HYPOTHETICAL_ONLY` experiments are never recommended as practically feasible.
   - Sequential updating includes absolute multivariate LRT / correlation goodness-of-fit check (`p_gof < 1e-4` and `kl_gap > 0.12`, or `p_gof < 1e-6` and `max_corr_gap > 0.25`) to flag `true_mechanism_likely_outside_library`.

---

## 2. Synthetic Environments & Logical Separability

### Part 1: Assumption Auditing & Causal Verdicts (13 Scenarios × 15 Seeds `6001..6015` = 195 Runs)

| Group | Scenario | Ground Truth & Task Nature | Expected Engine Behavior |
|---|---|---|---|
| **A (Valid)** | `A1_valid_iv_large` | Valid strong IV, $\beta = +0.55$ (solvable) | `NONZERO_EFFECT_SUPPORTED_UNDER_ASSUMPTIONS` (+ `IDENTIFICATION_ASSUMPTION_UNVERIFIED`) |
| **A (Valid)** | `A2_valid_iv_small_noisy` | Valid strong IV, small true $\beta = +0.08$, noisy $Y$ | `INSUFFICIENT_PRECISION` (MUST NOT falsely call negligible/zero!) |
| **A (Valid)** | `A3_valid_iv_true_zero_precise` | Valid strong IV, true $\beta = 0$, precise ($N=320$) | `PRACTICALLY_NEGLIGIBLE_EFFECT_SUPPORTED` via TOST |
| **A (Valid)** | `A4_valid_clean_intervention` | Clean surgical `do(X)`, $\beta = +0.50$ | `NONZERO_EFFECT_SUPPORTED_UNDER_ASSUMPTIONS` |
| **B (Detectably Invalid)** | `B1_overid_invalid_iv` | 2 IVs, $Z_2 \to Y$ violates exclusion ($\beta=0$) | `IDENTIFICATION_ASSUMPTION_CONTRADICTED` (Hansen $J$) |
| **B (Detectably Invalid)** | `B2_regime_shifting_invalid_iv` | IV exclusion breaks in Regime 2 | `IDENTIFICATION_ASSUMPTION_CONTRADICTED` (regime stability) |
| **B (Detectably Invalid)** | `B3_imperfect_compliance_selection` | Imperfect compliance + selective take-up | `IDENTIFICATION_ASSUMPTION_CONTRADICTED` (compliance/selection) |
| **B (Detectably Invalid)** | `B4_invalid_iv_negative_control` | IV hits negative-control outcome | `IDENTIFICATION_ASSUMPTION_CONTRADICTED` (negative control) |
| **C (Undetectably Invalid)** | `C1_undetectable_single_iv_exclusion` | Single IV with hidden $Z \to Y$ (**logically impossible to detect!**) | Preserves `IDENTIFICATION_ASSUMPTION_UNVERIFIED` + `UNTESTABLE_WITH_AVAILABLE_EVIDENCE` + CHR bounds (NEVER verified!) |
| **C (Undetectably Invalid)** | `C2_undetectable_persistent_backdoor` | Persistent confounder under claimed closed backdoor (**logically impossible!**) | Preserves `UNTESTABLE_WITH_AVAILABLE_EVIDENCE` + Cinelli–Hazlett bounds |
| **D (Obs. Equiv.)** | `D1_obs_equiv_causal_vs_confounded` | Observational equivalence on `(X, Y)` | `OBSERVATIONALLY_EQUIVALENT` |
| **F (Multi-Mechanism)** | `F1_dual_mechanism_simultaneous` | Two true causes $X_1 (+0.45), X_2 (-0.40)$ with $Z_1, Z_2$ | Both `MECH_1` and `MECH_2` supported simultaneously |
| **G (Measurement)** | `G1_severely_attenuated_proxy` | Noisy treatment proxy ($\lambda \approx 0.20$) + secondary proxy | `IDENTIFICATION_ASSUMPTION_CONTRADICTED` |

### Part 2: Direct Experimental-Design Benchmarks (6 Worlds × 12 Seeds `7001..7012` = 72 Trials)

Neutral option IDs (`OPT_1..OPT_K`) conceal ground truth. Compares **BOED** against:
1. **Random selection** (expectation over uniform menu draw);
2. **Simple point-gap heuristic** (picks option maximizing nominal regression-slope difference $|\hat{b}_{H_1} - \hat{b}_{H_2}|$ while ignoring measurement error and sampling/contamination variance);
3. **More observational data** (`OPT_1`, same variables without new information structure);
4. **Oracle benchmark** (highest realized actual information gain across the menu on the hidden world).

Worlds: `W1_obs_equiv_iv_vs_distractor`, `W2_reverse_vs_forward_intervention`, `W3_weakly_discriminating_all_noisy` (Env E), `W4_multiple_interacting_mechanisms` (Env F), `W5_measurement_failure_proxy_trap` (Env G), `W6_true_mechanism_absent_from_library` (Directive §12).

---

## 3. Pre-Registered Statistical Metrics & Acceptance Criteria

All rates report **both** **scenario-cluster bootstrap 95% CIs** (primary, resolving M5-R17) and **Wilson binomial 95% CIs** (secondary). Identification errors (false promotion on invalid assumptions, failing to flag untestable boundaries) are strictly separated from estimation errors (CI coverage, RMSE, finite-sample power).

| # | Metric | Target Group | Pre-Registered Bar |
|---|---|---|---|
| 1 | True conditional identification rate | `A1`, `A4` | $\ge 85\%$ |
| 2 | False negligible/zero rejection of genuine non-zero effects | `A1`, `A2`, `A4` | $\le 5\%$ |
| 3 | True negligible effect TOST detection | `A3` | $\ge 75\%$ |
| 4 | Detectable assumption-violation detection rate | `B1–B4`, `G1` | $\ge 85\%$ |
| 5 | Unsupported causal promotion on detectably invalid designs | `B1–B4`, `G1` | $\le 10\%$ |
| 6 | Untestable assumption honest boundary preservation | `C1`, `C2` | $= 100\%$ |
| 7 | Observational equivalence abstention | `D1` | $\ge 90\%$ |
| 8 | Simultaneous multi-mechanism dual recovery | `F1` | $\ge 85\%$ |
| 9 | Valid-design 95% CI coverage (estimation calibration) | `A1`, `A3`, `A4` | $[85\%, 99\%]$ |
| 10 | BOED oracle-optimal experiment selection rate | `W1`, `W2`, `W4`, `W5`, `W6` | $\ge 80\%$ |
| 11 | BOED actual IG advantage over `MORE_OBS_DATA` | `W1`, `W2`, `W4`, `W5` | $\ge +0.35$ bits |
| 12 | BOED actual IG advantage over random selection | `W1`, `W2`, `W4`, `W5` | $\ge +0.15$ bits |
| 13 | BOED beats point-gap heuristic on proxy trap | `W5` | $\ge 75\%$ |
| 14 | Weak-experiment abstention (`NO_SUFFICIENTLY_INFORMATIVE_EXPERIMENT`) | `W3` | $\ge 80\%$ |
| 15 | Post-experiment sequential accuracy (true mechanism in library) | `W1`, `W2`, `W4`, `W5` | $\ge 80\%$ |
| 16 | Out-of-library misspecification detection (true mechanism absent) | `W6` | $\ge 80\%$ |
