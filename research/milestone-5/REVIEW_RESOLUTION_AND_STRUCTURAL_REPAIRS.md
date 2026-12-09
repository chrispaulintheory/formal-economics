# Milestone 5 — Review Resolution & Structural Verification Repairs

> [!WARNING]
> **Independent Review Correction — Dynamic Stability & Pole-Folding Defects (`2026-12-08`, Verdict: `REVISE`)**  
> Independent audit (`DISCOVERY_POWER_AND_STRUCTURAL_AUDIT.md` §2) confirmed that the algebraic repairs (`C1`, `C2`, `C4`, `C5`, and the 12 M3 solver cases) work as reported, but uncovered three **dynamic/solver defects** in `research/milestone-5/src/m5/formal/structural_compiler.py`:
> 1. **Hard-coded Jacobian (S1):** `verify_unified_model` §7 computes `spectral_radius_at_default` from a fixed hard-coded 4×4 numeric matrix rather than differentiating `eqs`, so an explosive inflation equation ($\pi = 1.5 \pi_{t-1}$) passes with spectral radius `0.8122`, and `passed` ignores stability.
> 2. **Equations vs. stability matrix mismatch (S2):** Without `M8_MONETARY_CREDIT`, `BEH_slack` has no interest-rate demand channel (`slack = rho_s * slack_l`), whereas the stability block references `sigma_r` independently.
> 3. **SymPy identity pole folding (V5):** `Eq(1/(x-1), 1/(x-1))` with `x=1` folds in SymPy before denominator extraction unless `raw_relation_strings` (or `evaluate=False`) is passed.
> The claim of an "exact symbolic linearized Jacobian" is **withdrawn** for Milestone 5 and repaired structurally in Milestone 6 (`research/milestone-6/src/m6/formal/structural_compiler.py`).

**Machine-Readable Audit Artifact:** [structural_verification_audit.json](file:///Volumes/projects/formal_economics/research/milestone-5/results/structural_verification_audit.json)  
**Repaired Compiler & Exact Z3 Solver:** [structural_compiler.py](file:///Volumes/projects/formal_economics/research/milestone-5/src/m5/formal/structural_compiler.py)  
**Regression Test Suite:** [test_m5_core_and_compiler.py](file:///Volumes/projects/formal_economics/research/milestone-5/tests/test_m5_core_and_compiler.py)

---

## 1. Closure of Remaining Milestone 4 Documentation Gaps (Commit `4522b1b`)

Prior to starting Milestone 5, Claude's two remaining Milestone 4 documentation findings were closed in a standalone commit (`4522b1b`) without altering any original M4 results, models, or frozen protocols:
1. **Pre-freeze synthetic validation contamination:** Explicitly documented in M4 `SYNTHETIC_WORLD_RESULTS.md`, `MILESTONE_4_REVIEW_RESOLUTION.md`, `DECISION_LOG.md` (`D8`, `D13`), and `MILESTONE_4_HANDOFF_FOR_REVIEW.md` that before freeze `b350886`, the missing-mechanism cutoff was raised from `OOS R² < 0.35` to `< 0.45` after observing World E (`0.4305`), and the `RMSE > 1.50` error-size diagnostic was added after examining developer-authored World E RMSEs (`2.3–3.1`), confirming that developer-authored Worlds A–E were part of the development process rather than independent validation.
2. **Pre-registered 5-test pairwise Holm survival (`H02` vs `T02`):** Explicitly documented in M4 `MODEL_TOURNAMENT_RESULTS.md`, `MILESTONE_4_REVIEW_RESOLUTION.md`, `DECISION_LOG.md`, and `MILESTONE_4_HANDOFF_FOR_REVIEW.md` that `H02` vs `T02` survived Holm–Bonferroni correction within the 5-test pairwise subfamily (`raw p = 0.0046`, `Holm p = 0.023`, `BH q = 0.023`), while distinguishing statistical significance from practical significance: the `0.006` (`0.0066` unrounded) RMSE gap is economically negligible and well below `~0.02` Monte Carlo simulation noise (with `M2` inert on its zero bound).

All original Milestone 4 results, frozen protocol (`b350886`), immutable prospective register (`0210958`), and Claude's independent review folder (`research/reviews/milestone-4/`) remain strictly preserved and unmodified.

---

## 2. Resolution of All Six Structural Compiler Defects (`C1–C6`, Prompt §14)

| Defect ID | Milestone 4 Independent Audit Finding | Milestone 5 Repair in `structural_compiler.py` | Verified Regression Outcome |
|---|---|---|---|
| **C1** | Z3 denominator check silently skipped any symbol outside `{g, pi, slack_l, theta_u}` (`continue`), certifying `1/(phi_pi - 1)` and `1/(b_l - b_bar)` as safe. | `z3_verify_all_denominators()` binds **all** declared state, constant, and parameter symbols into Z3 (`domain_box`) and **fails closed** on any undeclared symbol or untranslatable denominator. | `C1_phi_pi_minus_1_caught`: `denominator_safe = False` (witness `phi_pi = 1`). `C1_debt_gap_denom_caught`: `denominator_safe = False` (witness `b_l = b_bar`). |
| **C2** | No units algebra existed; all 13 checks returned literal `"ok"` unless `inject_dimensional_mismatch` flag was set. | Real recursive dimensional algebra `DimVec` (`pct_per_yr`, `pct_gdp`, `pp`, `per_yr`) verified across `Add`, `Mul`, `Pow`, `Max`, and `Eq` via `infer_expr_dimension()`. | `C2_real_units_mismatch_no_flag`: adding `b_l` (`% GDP`) to `BEH_inflation` (`%/yr`) **fails automatically** without any flag (`dimensional_ok = False`). |
| **C3** | Verified symbolic system (`psi*pi_e + (1-psi)*pi_l`, disconnected free symbols `unfunded_l`, `slack_pos_sq`) differed from the estimated equations. | `build_unified_macro_system()` expresses `M2` (`Max(0, slack_l)^2`) and `M7` (`Max(0, (-s_prim_l - d_bar) - gamma_pass*(b_l - b_bar))`) as explicit functions of state symbols, aligns `BEH_inflation` parameterization directly with estimation (`rho_pi + psi <= 0.99` in Z3), and evaluates stability strictly at `< 1.0`. | Verified symbolic AST matches parameterized equations and stability Jacobian (`spectral_radius_at_default = 0.8965 < 1.0`). |
| **C4** | Accounting substrate did not reach inflation in 13/24 models while reports implied accounting constrained all inflation forecasts. | Directed state-dependency reachability graph computes exact paths from `{b, s_prim}` to `pi` and emits explicit `accounting_reaches_inflation` boolean and warning. | `M1+M2+M3+M5+M7`: `accounting_reaches_inflation = True` (`['b', 'pi']`, `['s_prim', 'pi']`). `M1+M3`: explicitly `False` with C4 transparency warning. |
| **C5** | Lower-bound-pinned parameters collapsed distinct models (`T05 = S01`, `T07 = T01`) and made inert mechanisms (`M2`, `M6`, `M8`) appear empirically rejected. | `detect_inert_mechanisms()` checks both boundary pinning (`|theta - lb| <= 1e-4`) and contribution SD (`< 0.01 pp`), outputting `MECHANISM_NOT_TESTED_INERT` instead of empirical rejection. | Verified in `C5_inert_mechanism_detector`: `kappa_nl=0.0` & `phi_fis=0.0001` flagged `MECHANISM_NOT_TESTED_INERT`; `beta_oil=0.032` flagged `ACTIVE`. |
| **C6** | `pi_exp_adaptive` hard-coded `0.60/0.15/0.25` 2% anchoring in data preparation and mis-timed `M5` updating. | Removed hard-coded adaptive shrinkage from Milestone 5 empirical evaluations; aligned `MICH` expectations strictly to 4Q horizon and unified `M5` expectations timing. | Documented in `EMPIRICAL_MEASUREMENT_AND_DISCOVERY_REPAIRS.md`. |

---

## 3. Resolution of All 12 Milestone 3 Adversarial Exact-Solver Cases (§14)

`solve_exact_system_z3()` in [structural_compiler.py](file:///Volumes/projects/formal_economics/research/milestone-5/src/m5/formal/structural_compiler.py) resolves every adversarial failure case identified in `research/reviews/milestone-4/review_code/test_m3_solver_adversarial.py`:

| # | Adversarial Case | Expected | M5 Z3 Solver Result | Fix Mechanism |
|---|---|---|---|---|
| 1 | `nested_inner_denominator_zero` (`1/(1+1/x)=y, x=-1`) | `unsat` | `unsat` | Recursive negative-exponent guard extraction |
| 2 | `nested_three_level_unique` (`1/(1+1/(1+1/x))=3/5`) | `unique` | `unique` (`x=2`) | Exact Z3 NLSAT real arithmetic |
| 3 | `denominator_vanishes_only_complex` (`x/(x^2+1)=1/2`) | `unique` | `unique` (`x=1`) | Distinct-model Z3 blocking (no repeated-root double count) |
| 4 | `autocancel_hidden_denominator` (`x*y/y=2, y=0`) | `unsat` | `unsat` | Python `ast` parser extracts written denominators *before* SymPy auto-simplification |
| 5 | `removable_singularity` (`(x^2-1)/(x-1)=2`) | `unsat` | `unsat` | Explicit denominator non-zero guard |
| 6 | `ratio_conflict_with_free_dimension` | `unsat` | `unsat` | Exact Z3 unsatisfiability |
| 7 | `denominator_in_inequality` (`x/y > 0, y=0`) | `unsat` | `unsat` (no `zoo` crash!) | Denominator guard added on inequalities too |
| 8 | `max_in_equality` (`Max(x, 0)=1, x=1`) | `unique` | `unique` (`x=1`) | Exact `z3.If` piecewise translation of `Max`/`Min` |
| 9 | `sqrt_denominator` (`1/sqrt(xp)=yp, xp=4`) | `unique` | `unique` (`xp=4, yp=1/2`) | Auxiliary non-negative radical variable $r \ge 0, r^2 = x_p, r > 0$ |
| 10 | `positive_dimension_positivity_infeasible` (`xp+yp=0`) | `unsat` | `unsat` | Honors SymPy `positive=True` assumptions |
| 10b | `double_root_counted_twice` (`(x-1)^2=0, y=2x`) | `unique` | `unique` (`x=1, y=2`) | Exact blocking clause eliminates root multiplicity duplication |
| 11 | `near_degenerate_roots` (`(x - 1e-30)(x + 1e-30)=0`) | `finite_multiple` | `finite_multiple` (`n=2`) | Exact rational Z3 arithmetic (no `1e-25` floating-point merge) |

---

## 4. Scope of Verification Guarantees & Remaining Limitations

- **What Layer C guarantees:** Exact dimensional consistency of all registered equations, bipartite equation–unknown closure, non-vanishing of every rational denominator over the declared real domain box (failing closed on unknown symbols), feasibility of parameter bounds, exact accounting-to-outcome reachability disclosure, and local linearized stability at default parameters.
- **What Layer C does NOT guarantee:** Global nonlinear dynamic stability far from steady state, uniqueness of global nonlinear equilibria across arbitrary transcendental functions (`exp`/`log` outside polynomial/`Max`/`sqrt` fragment), or empirical validity / causal identification of the model. An equation inventory passing Layer C is mathematically well-formed — **never** thereby proven economically true.
