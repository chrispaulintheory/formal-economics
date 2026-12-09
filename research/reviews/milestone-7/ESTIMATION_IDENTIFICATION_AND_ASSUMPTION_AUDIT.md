# Estimation, Identification and Assumption-Testing Audit — Milestone 7

Scope: brief §11–§14.
- causal estimation across timing cases
- graph-dependent certificates
- inference and coverage, including AR sets
- assumption testing

Evidence:
- sealed Block A (`SEALED_BLIND_VALIDATION_RESULTS.md` §2), 39 families × 100–300 reps
- `review_code/certificate_audit.py` (output `outputs/certificate_audit.json`)
- `review_code/iv_coverage_replication.py` (output `outputs/iv_coverage_replication.json`)

## 1. Estimation across timing cases (sealed, reproduced)

| Timing case | Engine behaviour | Coverage / CW | Assessment |
|---|---|---|---|
| Contemporaneous backdoor (M6-R01 T1 case) | β̂ unbiased (mean 0.295 vs 0.30) | Wald cov 0.98, CW 2% | **Resolved** (the M6 `.shift(1)` bug is gone) |
| Persistent confounder, AR(0.9), serial errors | Unbiased; HAC selected | cov 0.905, CW 7% | Mild HAC undercoverage at n=300; acceptable limitation |
| Lagged confounder, *declared* LAGGED_CONTROL | Correct shift | cov 0.975 | Correct |
| Lagged confounder, *undeclared* | Contemporaneous control; biased | CW 98% at T6 | Correctly conditional: the timing premise is the analyst's and is not testable from the supplied columns |
| Distributed lag, impact effect with lag control | Correct | cov 0.95 | Correct |
| Distributed lag, **declared cumulative IRF estimand** | **Impact effect reported as the declared estimand** | CW 83% | **Foundational:** `estimand_kind` is ignored |
| Time-varying confounder affected by prior treatment (declared) | Declined (NOT_ID) | 100% | Conservative and acceptable. The contemporaneous effect was identifiable here, so this costs information but makes no false claim. |
| Policy feedback x_t←y_{t−1}, outcome lag controlled | β̂ unbiased, cov 0.915 | — but CONTRADICTED 100% | False contradiction (lead placebo), see §4 |
| Simultaneous equations, IV shifter declared | Correct | cov 0.955 | **Resolved** (M6-R04) |
| Simultaneous equations, backdoor declared | NOT_ID | 100% | Correct |
| Irregular rows (30% missing periods), declared lag | **Lag by row, not period** | CW 95% | **Foundational:** no time-index input and no row-order assumption in the warrant |
| Mediator / collider / M-bias adjustment declared or in graph | NOT_ID or UNSUPPORTED | 100% | Correct |
| CDE requested | UNSUPPORTED/NOT_ID | 100% | Conservative and acceptable |
| Nonlinear confounding, linear adjustment | Biased SUPPORT | CW 98% at T6 | Linearity is **not** exposed as a warrant assumption. It should be. |

## 2. Graph-dependent identification certificates (`certificate_audit.py`, reproduced)

**Method.** An independent numeric oracle computes, for 6 random stable parameter draws, the probability limit of the *estimator the engine actually runs*. That is backdoor OLS on (X, W), or 2SLS with the engine's `verified_instruments` given W. The oracle compares it with the interventional effect d E[Y | do(X)]/dX of the true SEM. "Generically identified" means |plim − τ| < 1e-8 on every draw.

**Result: 25/27 agree** with the oracle on the stated graph.

| Case | Oracle (stated graph) | Engine |
|---|---|---|
| BD valid; BD latent confounder; collider adjusted; mediator adjusted; M-bias adjusted / unadjusted; declared feedback; descendant of Y adjusted; instrument used as control | matches | ✔ all |
| IV valid; direct Z→Y; latent Z–Y; latent Z–X only (valid); indirect exclusion via M; same with M controlled (valid); IV + declared feedback (valid); Z descendant of Y; collider control between Z and U | matches | ✔ all |
| Two IVs, one with Z2→Y **in the stated graph** | 2SLS with Z1 alone is identified | ✔ The engine drops Z2 (`rejected_instruments`) and the audit estimates with verified IVs only (M6-R14 repair confirmed) |
| Measured proxy xo of latent X* used as treatment | not identified (τ(xo→y)=0) | ✔ NOT_ID. Scientifically the analyst wanted the effect of X*, which the certificate never mentions; that is a limitation, not an error |
| Graphs with more than 14 relevant nodes (numeric fallback): valid / latent / insufficient adjustment | matches | ✔ all three |
| Adjusting for a pure child of X with no path to Y | identified (linear plim unbiased) | ✘ INVALID_OR_INCONSISTENT. Conservative: the backdoor criterion forbids descendants. Acceptable. |
| Valid IV with a **zero** first stage (parameter-specific failure) | not identified | ✘ IDENTIFIED. Expected: the certificate is *generic*, and the empirical weak-ID gate handles this case. It should be documented as generic. |
| Stated graph omits a real latent confounder | identified *under the stated graph* | IDENTIFIED_CONDITIONALLY_UNDER_STATED_GRAPH. Correct and honestly labelled. |

**Assessment: substantive, graph-dependent and properly conditional. M6-R05 is resolved.** Remaining limitations:
- Ω is diagonal, so correlated disturbances must be modelled through latent nodes.
- The identification is generic, not parameter-specific.
- Stability of feedback systems is not checked: a singular b_xy·b_yx = 1 system still certifies generically.
- Linear only.
- Z3 is now used only for the institutional-incompatibility list, and that list is not applied to warrant assumptions (W21).

## 3. Inference, coverage and interval informativeness (sealed, reproduced)

| Design | Wald ci95 coverage [Wilson] | AR95 coverage | Median width (Wald / bounded AR) | Comment |
|---|---|---|---|---|
| Strong IV, Gaussian (n=400) | 0.920 [0.88, 0.95] | 0.917 | 0.28 | Independent textbook 2SLS on identical data: β identical in 300/300, HC1 coverage 0.920. This is sampling variation, not an engine defect. |
| Heavy tails t3 | 0.933 | 0.933 | 0.28 | ok |
| Heteroskedastic | 0.920 | 0.930 | 0.34 | Homoskedastic SEs would give 0.863. The engine correctly uses HC1. |
| Measurement error, reliability 0.3 | 0.940 | 0.937 | 0.39 | ok |
| Serial IV, AR(0.7) | 0.910 | 0.913 | 0.45 | Mild HAC undercoverage |
| Small n=50 | 0.970 | 0.947 | 0.78 | ok |
| Moderate F≈12 | 0.940 | 0.967 | 1.11 | Unconditional coverage is fine, **but coverage given SUPPORT is 0.75** |
| Weak F≈4 | 0.963 | 0.980 | 1.88 | IMPRECISE 89.7%. **Coverage given SUPPORT is 0.63**, with mean β̂ 0.96 against a true 0.50. |
| Very weak, true null | 0.940 | 0.965 | 5.30 | SUPPORT 3.5%, i.e. close to α |
| Backdoor iid / M-bias unadjusted / distributed-lag control | 0.98 / 0.92 / 0.95 | – | 0.20 / 0.20 / 0.24 | ok |
| True zero, n=1500, SESOI 0.10 | 0.945 | – | 0.10 | NEGLIGIBLE 96% (TOST correct) |

- **Unbounded and disjoint AR sets** are produced as exact quadratic solutions, and `excludes_zero` handles them correctly. Unbounded AR95 sets occur in 45% of F≈4 reps (median bounded width 2.48), 86% of very-weak-IV reps and 6.7% of F≈12 reps, and they are correctly kept out of SUPPORT. For two IVs with one invalid, the AR set is *empty* in 100% of reps, which is correct overidentification evidence. In `block_A_scores.json` these empty sets are counted under `ar95_unbounded_share`.
- **Key inference defect (exploratory, not preregistered).** The SUPPORT verdict reports the *Wald* interval after a first-stage pre-test. Conditional on SUPPORT, that interval under-covers badly when instruments are weak or moderate. Reporting the AR set in every IV verdict, and gating SUPPORT on the AR set excluding zero, would remove this.

## 4. Assumption testing (sealed, reproduced)

| Violation | Testable? | Engine | Assessment |
|---|---|---|---|
| One of two IVs directly affects Y | yes (overid) | CONTRA 100% | Detected |
| Hidden confounder revealed by a valid negative control | yes | CONTRA 100% | Detected |
| Undeclared simultaneous feedback | yes (Z ⊥ Y ∣ X fails) | CONTRA 96% | Detected |
| Weak instrument | – | not contradicted (1.3%) | **Resolved** (M6-R02) |
| Classical measurement error under IV | – | not contradicted (0.7%) | **Resolved** (M6-R03) |
| Single invalid IV / proportionally invalid IV pair / selection on Y / nonlinear confounding / misdeclared timing | no | SUPPORT at T6, graph listed NOT_IDENTIFIABLE | Correctly *not verified*. It is also not detected, which is unavoidable. |
| **Two valid IVs, heterogeneous LATE** | (overid rejects because of heterogeneity) | **CONTRA (exclusion) 100%** | **False contradiction.** Overid rejection is not evidence against exclusion when effects are heterogeneous. |
| **Valid IV, regime-heterogeneous effect** | – | **CONTRA (exclusion) 98.7%** | False contradiction |
| **Valid IV, rows sorted (cross-section)** | – | **CONTRA (exclusion) 100%** | False contradiction. A lead placebo was run on non-temporal row order. |
| **Negative control affected by X; backdoor valid** | NC premise fails | **CONTRA (backdoor) 100%** | False, misattributed. The engine cannot tell this apart from the hidden-confounder case (also CONTRA 100%). |
| **Irrelevant edge among controls omitted from graph** | true graph failure | **CONTRA (graph reality) 100%** | The statement "the graph is wrong" is true. The *verdict* that identification is contradicted is false. |
| **Policy feedback, y_{t−1} controlled** | – | **CONTRA (backdoor) 100%** | False contradiction |

**Assessment.** "Testable violations are detected without falsely verifying untestable assumptions" holds in both directions that M6 failed: weak IV and measurement error. The audit now fails in a new direction: **valid designs with heterogeneity, non-temporal row order, invalid auxiliary instruments (negative controls), or irrelevant graph errors are declared contradicted** at near-certain rates. Contradiction is an affirmative scientific claim, so this is unsupported knowledge in the opposite sign, and I classify M5-R02 / M6-R07 as **replaced by a new defect**.

## 5. Smallest corrections (estimation, identification, testing)
1. **Make `estimand_kind` effective.** Implement it or refuse it with UNSUPPORTED, and put the kind in the estimand string.
2. **Make the time index explicit.** Require a time-index column whenever `is_time_series` is set, shift by period, and refuse gaps unless they are declared.
3. **Gate the lead placebo** on a declared time index. Model declared feedback (outcome lags) in the placebo's null.
4. **Map test failures to the assumption they actually test:**
   - overid failure → "exclusion OR homogeneity"
   - negative-control failure → "NC validity OR unconfoundedness"
   - CI failure among controls → "graph misspecified (non-load-bearing)", unless the failing implication d-connects X and Y given W
5. **Fix IV verdict intervals.** IV verdicts should report the AR set, and SUPPORT should require that the AR set excludes zero.
6. **Expose missing assumptions.** Linearity, effect homogeneity and row order should be exposed as warrant assumptions.
