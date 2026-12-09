# Milestone 4 — Structural Model, Compiler and Mechanism Audit

Covers review sections 2 (Milestone 3 fixes and solver), 5 (24 models and compiler), 8 (each
mechanism) and 9 (FTPL).

```bash
python3 -I research/reviews/milestone-4/review_code/test_m3_solver_adversarial.py            # -> outputs/m3_solver_adversarial.json
research/milestone-4/.venv/bin/python -I research/reviews/milestone-4/review_code/audit_structural_compiler.py  # -> outputs/structural_compiler_audit.json
research/milestone-4/.venv/bin/python -I research/reviews/milestone-4/review_code/matched_benchmarks.py         # -> outputs/matched_benchmarks.json (~25 min)
```

## 1. Milestone 3 fixes (commit `ec0a886`)

| Claimed fix | Verified? | Evidence |
|---|---|---|
| Denominator clearing and Rabinowitsch saturation in `debugger/solver.py` | **Partly** | The M3 suite passes 8/8. My 12 adversarial cases: 6 sound, 6 not (below). |
| Nested rationals | Yes | 3-level nested fraction solved uniquely; inner zero denominator correctly unsat. |
| Removable singularity | Yes | `(x²−1)/(x−1)=2` correctly unsat. |
| Finite-horizon equation counting and the retracted "forward-looking households" claim | Yes | The FINAL_REPORT retraction (20 equations in 19 unknowns) matches `enumerate_closures.py`. Three regression tests reproduce the counterexamples. |
| Conflicting-assumption qualification | Yes, in documentation | FINAL_REPORT §1 now says neither school accepts all seven assumptions. |
| SPF timing (F5 to SPF 2022Q2) | Yes | `results.md` shows SPF 2022Q2 implied 4.61% > 4.27%. M4 inherits a consistent origin t to survey t+1 rule. |
| Wray F3 definition-dependence; F3 attribution removed from M-CONFLICT | Yes | `library.yaml` diff; `test_library_m_conflict_attribution` passes. |

**New solver defects** (none affects a committed M3 result, because every committed status is
`unique` or `unsat`):

1. **Repeated roots counted as multiple solutions.** `x/(x²+1)=1/2` reduces to `(x−1)²=0` and is
   reported `finite_multiple`, though the solution is unique. The solution count uses a
   multiplicity-bearing root list. The bug is latent, and it has existed since the solver was
   introduced (`e4b3983`).
2. **Construction-time cancellation.** SymPy rewrites `x·y/y` as `x` before the solver sees it, so
   `y=0` is accepted. The "written denominator" guarantee only covers denominators that survive
   SymPy's auto-simplification.
3. **Crashes rather than verdicts** for an inequality with a vanishing denominator (`zoo`
   comparison), for `Max` (Gröbner bases cannot represent it), and for `sqrt` denominators. These fail
   loudly, which is safe, but `Max` is exactly the form M4 uses (`max(0,·)`). So M4's nonlinear
   mechanisms **cannot be checked by the M3 solver at all**.

## 2. What the M4 compiler actually verifies

`compiler/structural.py` builds a SymPy system per model and runs: bipartite equation–unknown
matching, a Z3 denominator check, a "dimension" check, an "accounting" check and a spectral-radius
stability check. My counterexamples (`audit_structural_compiler.py`):

* **C1 — the Z3 denominator check is blind outside four symbols.** `_sympy_to_z3` returns `None` for
  any factor containing a symbol outside `{g, pi, slack_l, theta_u}`, and the caller then `continue`s.
  So `1/(phi_pi − 1)` and `1/(b_l − b_bar)` are **certified safe** although both can vanish. Only the
  control case (`1/slack_l`) is caught.
* **C2 — there is no units algebra.** All 13 dimension checks are the literal string `"ok"`.
  `dimensional_ok` is False only when the spec flag `inject_dimensional_mismatch` is set. The
  developer's "defect filter" test therefore tests the flag, not a checker. Adding debt/GDP (`b_l`)
  directly to the inflation equation still passes every check. `accounting_ok` only checks that
  equation *names* are present in a dictionary.
* **C3 — the verified system is not the estimated system.** Symbolically, inflation is
  `ψ·π_e + (1−ψ)·π_{t−1} + c + …`, a convex combination. The estimator fits a free intercept and
  independent ρ and ψ on *lagged* π_e. Pre-2020 T02 gives c = 0.73, ρ = 0, ψ = 0.604, so ρ+ψ = 0.60,
  which is not 1. `unfunded_l` (M7) and `slack_pos_sq` (M2) are free symbols in the verified system,
  not functions of debt, surplus or slack. The stability check ignores ρ when ψ > 0 and uses a 1.02
  threshold. **The symbolic and Z3 checks certify a model that is never estimated or forecast.**
* **C4 — accounting does not reach inflation in 13 of 24 models.** I tripled debt, reversed the
  primary surplus and raised yields by 5pp at the forecast origin. Inflation forecasts were
  **bit-identical** for S01, T01, T02, H02, T08 and H09, even though debt forecasts moved by about
  220pp of GDP. Thirteen models contain neither M6 nor M7, so the stock-flow substrate is decoration
  for their inflation. Through M6 the effect is about 0.005pp. Only M7 transmits anything (0.07–0.16pp).
* **C5 — bounds collapse models into each other.** Pre-2020, T05 equals S01 (ψ, κ and φ all on the
  bound 0) and T07 equals T01 (δ_cr = δ_ds = 0). Several of the "24 models" are therefore the same
  estimated model, and the prospective register (§ PROSPECTIVE) inherits identical forecasts across
  differently named models.
* **C6 — "anchoring" is mostly built into the data.** `pi_exp_adaptive` is constructed as
  `0.60·pe + 0.15·π_t + 0.25·2%`. Regressing it with lagged π yields λ = 0.051 and anchor weight 0.46,
  against true values of 0.15 and 0.25. The 2% pull in every model comes largely from the data
  construction, about doubled by the timing, not from estimation.

**What SymPy/Z3 do establish:** each named equation exists, the equation–unknown graph has a perfect
matching for the *symbolic* system, and polynomial denominators in four named symbols do not vanish
on the declared box. **What they do not establish:** dimensional consistency, accounting closure of
the estimated model, stability of the simulated model, or anything about the equations actually
fitted. The "machine-verified structural model" claim should be narrowed to "machine-checked
equation inventory".

## 3. Structural composition versus regression

Every equation is estimated **one at a time by bounded ridge least squares**
(`_fit_bounded_ridge`, ridge 0.75 scaled by column SD). There is no system estimation, no
cross-equation restriction and no expectations consistency. Forecasts are Monte Carlo simulations
of the stacked single-equation fits. That is a recursive reduced-form simulator with sign bounds.
It is reasonable, but it is not "structural" in the identification sense. Section 4 tests whether
the composition adds anything.

## 4. Does structure add value? Matched statistical twins

Each twin uses **the same variables, lags, information set and evaluation origins** as its
structural counterpart, estimated by OLS (or by the same bounded ridge with the same bounds). The
structural models were re-run through the developer's engine at the published n_sim and seeds.
4Q RMSE, US, origins 2019Q4–2025Q3. engDM is the developer's DM test; consDM is a conservative
variant with a rectangular kernel and t(N/h−1).

| Comparison | Unconditional | Conditional (realised oil, imports, fiscal) |
|---|---|---|
| T02 structural vs **OLS twin, same variables** | 2.678 vs **2.614** (p 0.55 / 0.54) | 2.125 vs **1.816** (p **0.057** / 0.13) |
| T02 structural vs **same-bounds ridge twin** | 2.678 vs **2.575** (p 0.19 / 0.25) | 2.125 vs **1.862** (p **0.015** / 0.07) |
| H01 structural vs OLS twin | 2.552 vs **2.454** (p 0.40) | 2.065 vs **1.714** (p **0.050** / 0.13) |
| S01 (accounting null) vs AR(1) OLS | 2.531 vs 2.544 (p 0.49) | 2.538 vs 2.544 (p 0.74) |
| S06 FTPL vs OLS on the same lagged unfunded proxy | **2.300** vs 2.401 (p 0.49 / 0.40) | 2.339 vs 2.418 (p 0.29) |
| T05 FTPL vs anchor + unfunded-gap OLS | **2.271** vs 2.729 (p 0.30) | 2.316 vs 2.628 (p 0.18) |
| Lagged-deficit OLS vs AR(1) | 2.489 vs 2.544 (p 0.77) | — |

Findings:

1. **In no comparison does structure beat its twin significantly.** In conditional mode the
   statistical twins are *better* than the structural models, by 12–17%, and the gap approaches
   significance under the engine's own test. The structural simulation adds Monte Carlo noise and
   bound distortion, and gives nothing back.
2. The S01 "accounting core" is an AR(1). Its inflation forecast is indistinguishable from an OLS
   AR(1) (2.531 vs 2.544).
3. The FTPL structural models do better than simple fiscal regressions (2.27–2.30 vs 2.40–2.49), but
   not significantly so (p ≥ 0.29). The best simple fiscal regression (OLS on the lagged unfunded
   proxy) gets within 0.10 of S06.

## 5. The eight mechanisms

Leave-one-mechanism-out (LOMO) from H08, 4Q RMSE change when the mechanism is **dropped**. Positive
means the mechanism helped. Developer DM p-values are shown. None survives Holm or BH correction
across the 583 reported tests (see the inference audit).

| Mechanism | Uncond. 4Q | Cond. 4Q | Audit verdict |
|---|---|---|---|
| **M3** energy/import supply | **−11.4%** (dropping helps), p 0.16 | **+14.6%**, p 0.36 | Value comes entirely from **knowing realised oil**. Unconditionally, AR(1) oil forecasts make M3 harmful. M3's conditional gain is the value of perfect oil foresight, not evidence of a supply mechanism. Robust in blind world B (8/8). |
| **M5** expectations/anchoring | +1.2%, p 0.64 | +5.6%, p 0.41 | Anchoring is partly hard-coded in `pi_exp_adaptive` (C6). MICH is mis-timed (12-month expectation used as a 1-quarter one). Blind world C recovered only 3/8. Not established. |
| **M7** fiscal valuation (FTPL) | **+3.6%**, p 0.027 | +3.4%, p 0.13 | Largest unconditional LOMO effect, but see §6: it survives a 4-quarter timing placebo, and the blind F2 world shows the engine produces this verdict from a non-causal deficit proxy. |
| **M4** wage conflict | −1.0%, p 0.27 | +3.4%, p 0.16 | Blind F1: the engine "recovers" wage conflict 8/8 when wages are a non-causal proxy. Cross-country wage data are missing, so the M4 null there partly reflects missing data. |
| **M2** capacity nonlinearity | **0.0%** | **0.0%** | κ_nl sits at about 0 on its bound. The mechanism is **inert**. The H02-vs-T02 "significant" DM (p = 0.005) comes from a 0.007 RMSE difference (0.25%): economically nil. It also uses unemployment, not TCU. |
| **M6** fiscal transfers (SFC) | +0.08% | +0.8% | **Inert.** The C4 perturbation moves inflation by 0.005pp. |
| **M8** monetary/credit | 0.004% | 0.005% | **Inert.** δ_cr = δ_ds = 0 (T07 equals T01). |
| **M1** demand slack | −1.4% | +0.7% | No measurable contribution in 2020–2025. Blind A: 3/8 recovery when lags differ from the probe. |

Mechanisms M2, M6 and M8 are not rejected by the data. They are **switched off by the
estimator's bounds and penalties**, so the tournament cannot test them. "Not supported" and "not
tested" must be kept apart.

## 6. The FTPL-inspired finding

The claim: models with M7 (T05, S06) produce the best US 4Q forecasts over 2020–2025, and dropping
M7 from H08 costs 3.6% (p = 0.027). The audit:

1. **The coefficient was zero before the pandemic.** Unconstrained OLS φ through 2019Q4 is −0.053
   (SE 0.10). The bounded estimator puts it on 0 at every origin through 2020Q2. It becomes positive
   at 2020Q3 (0.07) and settles at about 0.145 from 2022Q1 (`S06_phi_path_all_origins`). The
   "mechanism" is learned from the pandemic episode itself.
2. **The bound forces the sign.** The lower bound of 0 is what turns a pre-2020 negative estimate
   into "no effect" instead of "wrong sign". With a free sign, pre-2020 data argue against M7.
3. **The direct contribution is concentrated in 2020Q3–2021Q3** (0.4–1.2pp per origin) and is about
   0 after 2022Q1. The proxy (`unfunded`) peaked at 30 in 2020Q2. The 2020–2021 deficits were
   transfers and PPP, with NIPA primary surplus at −24.3% of GDP in 2020Q2.
4. **Timing placebo.** Lag every fiscal input by four extra quarters and the FTPL models still beat
   the null by about 3.5% with the same φ ≈ 0.144. A valuation mechanism should fail this placebo.
   It does not, so the gain is "a big fiscal number preceded the inflation", which survives being
   shifted a year.
5. **Alternative measures.** BIS market-value debt gives almost the same result. A debt-law-implied
   primary balance cuts φ to 0.05 and halves the gain.
6. **Simpler variables.** OLS on the same lagged unfunded proxy reaches 2.40 against S06's 2.30
   (p 0.49). A lagged primary-deficit OLS reaches 2.49 against AR(1) 2.54 (p 0.77). Nothing
   distinguishes "valuation" from "a large deficit happened".
7. **Blind world F2** (deficits respond to a hidden shock and cause nothing): the engine reports
   FISCAL_VALUATION as the recovered mechanism in 7 of 8 seeds.
8. **Multiple testing.** The LOMO p = 0.027 is one of 583 p-values. After Holm or BH it is not
   significant (adjusted q = 0.28 or higher).

**Conclusion:** the evidence supports "a fiscal-size variable helped forecast US inflation in
2020–2022". It does not support "fiscal valuation (FTPL) explains post-2020 inflation". The
developer's register already labels M7 `RETAIN_AS_UNRESOLVED_HYPOTHESIS` and says it did not
generalise, which is appropriately cautious. I would go further. The US signal is not even specific
evidence *for* the FTPL hypothesis. It survives a one-year timing placebo, it is matched by a plain
lagged unfunded-proxy regression, and the engine produces the same verdict when deficits are a
non-causal proxy (blind world F2). The register entry should read "predictive association with
fiscal size in one episode; placebo-robust, hence not mechanism-specific".
