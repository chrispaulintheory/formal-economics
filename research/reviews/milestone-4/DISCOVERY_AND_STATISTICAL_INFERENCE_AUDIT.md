# Milestone 4 — Discovery and Statistical Inference Audit

Covers review sections 10 (inference) and 12 (discovery).

```bash
research/milestone-4/.venv/bin/python -I research/reviews/milestone-4/review_code/inference_audit.py   # -> outputs/inference_audit.json (~5 s)
research/milestone-4/.venv/bin/python -I research/reviews/milestone-4/review_code/discovery_power.py   # -> outputs/discovery_power.json (~6 min)
```

## 1. Diebold–Mariano test

The engine's test (`tournament/scoring.py::diebold_mariano_hln`) uses a Bartlett HAC with lag h−1,
the HLN small-sample factor, and t(T−1) critical values. T = 24 origins for h = 1 and 4, and 20 for
h = 8.

**Size Monte Carlo** (4,000 replications per cell, null of equal accuracy, two correlated forecasts
with MA(h−1) overlapping errors):

| DGP | h | Engine size at nominal 5% | Conservative variant* |
|---|---|---|---|
| Gaussian | 1 | 4.9% | 4.9% |
| Gaussian | 4 | **7.4%** | 5.4% |
| Gaussian | 8 | **7.2%** | 0.2% |
| t(3) heavy tails | 4 | 7.0% | 4.4% |
| t(3) heavy tails | 8 | 6.3% | 0.3% |
| Pandemic burst (6-quarter common shock, unequal realised loadings) | 1 | **9.9%** | 9.9% |
| Pandemic burst | 4 | 5.3% | 3.9% |
| Pandemic burst | 8 | 6.7% | 0.3% |

\*Rectangular kernel, lag h−1, HLN, t with ⌊T/h⌋−1 degrees of freedom.

So the engine's DM test is **mildly over-sized** at multi-step horizons (about 7% at a nominal 5%).
It is badly over-sized (10%) at h = 1 when a single burst dominates the sample, which is exactly the
2020–2022 situation. The conservative variant is very conservative at h = 8. With 24 origins and a
single dominant episode, no variant has much power. The reported `effective_n` (T/h, so 6 at h=4)
is shown in the tables but **is not used** in the test's degrees of freedom.

**Economic versus statistical significance.** The most significant pairwise result the developer
reports (H02 vs T02, p = 0.005 at 4Q) corresponds to an RMSE difference of 0.007, or 0.25%. Nested,
nearly identical models produce small but very regular loss differences, and a DM test calls those
significant. That carries no economic meaning. The report should present such cases as "numerically
identical".

## 2. Multiple testing

I collected **every DM p-value the developer reports for the US 2020–2025 evaluation**: tournament
`dm_tests` (expanding and rolling, unconditional), all LOMO tests (both modes, three horizons) and
all pairwise nested tests. I excluded the fixed regime because its benchmarks are stale. That gives
**m = 583 tests**.

| | Count |
|---|---|
| raw p < 0.05 | 82 |
| raw p < 0.10 | 110 |
| **Holm-adjusted p < 0.10** | **0** |
| **BH-adjusted q < 0.10** | **0** (smallest q = 0.28) |

No reported comparison survives either correction. The smallest raw p-values are T02-vs-H02
(an economically null difference), the M7 LOMO at h = 8 (p = 0.002), and T08 versus SPF (where T08
loses). The tests are strongly dependent, since the same 24 origins are used throughout, so Holm is
valid but conservative, and BH under positive dependence is valid. Either way, the headline
"M7 p = 0.027" is a selected result from a family of several hundred.

## 3. Effective number of economies

`M_eff` in the cross-country report is a **participation ratio** of the eigenvalues of the
cross-country inflation correlation matrix. It is a descriptive statistic. It is not used in any test
and cannot be read as a sample size. The six economies share the 2021–2022 global energy and
reopening shock. The developer's own diagnostic finds PC1 explains 67% of 2020–2025 inflation variance (mean pairwise correlation 0.59, participation ratio 2.06 economies, versus 3.37 pre-2020), and
EA is not a sovereign fiscal unit. For identifying a fiscal mechanism, the effective number of
independent episodes is about **one** (the 2020–2022 surge), observed in five or six correlated
series.

## 4. Discovery: reproduction

The bounded discovery experiment reproduces exactly (FULL=1 run, zero diffs). Stage 1 fits T02 on
1995Q1–2019Q4, regresses its one-step residuals on 6 candidate interactions with HAC (lag 4)
one-sided t-tests, applies BH at q ≤ 0.15, requires ΔAICc < −1, and requires a dev-validation RMSE
gain (2013Q4–2019Q3). No candidate survives. The developer presents this as a "rigorous negative
result".

## 5. Discovery: is the negative result informative? Power test

I injected a **known** interaction into pre-2020 US CPI inflation, `π_t ← π_t + β·feature_t`, using
the developer's own feature definitions. β was scaled so the injected term has standard deviation k
times the baseline residual scale. I then ran `run_bounded_discovery` unchanged.

| Injected candidate | k | true β | HAC β̂ | p (1-sided) | BH q | ΔAICc | dev-val gain 1Q / 4Q | structural coef. (bound [0,1]) | Survives? |
|---|---|---|---|---|---|---|---|---|---|
| deficit × tight capacity | 0 | 0 | −2.56 | 1.0 | 1.0 | −0.3 | 0 / 0 | 0.0 | no |
| | 0.25 | 2.83 | −0.24 | 1.0 | 1.0 | +2.1 | 0 / 0 | 0.0 | no |
| | 0.5 | 5.66 | 2.08 | 0.078 | 0.24 | +0.5 | −2.1% / −10.4% | **1.0 (at bound)** | no |
| | **1.0** | 11.33 | 6.04 | **0.00004** | **0.0002** | **−10.0** | −0.6% / −0.2% | **1.0 (at bound)** | **no** |
| oil × tight capacity | 0 | 0 | −0.64 | 1.0 | 1.0 | −3.3 | 0 / 0 | 0.0 | no |
| | 0.5 | 0.95 | −0.08 | 1.0 | 1.0 | +2.0 | 0 / 0 | 0.0 | no |
| | **1.0** | 1.89 | 0.48 | 0.085 | 0.28 | −1.1 | +6.7% / −0.6% | 0.79 | **no** |

Findings:

1. **The screen has no power at the effect sizes that matter.** An injected interaction as large as
   the whole residual noise is not discovered. For the deficit candidate it passes BH (q = 0.0002)
   and AICc (−10). It then fails the dev-validation step, because the structural refit **caps the
   coefficient at 1.0 while the true value is 11.3**. The feature has SD 0.067, so the [0, 1] bound
   allows at most about 0.07pp of effect. That bound makes the candidate unable to matter in any
   forecast.
2. **The base model absorbs the signal.** At k = 0.25–0.5 the HAC estimate is far below the truth,
   or has the wrong sign. The baseline T02 is refitted on the contaminated data, and slack and
   lagged inflation soak up the interaction before the residual test runs. Residual-on-feature
   screening after refitting is a known low-power design (generated regressors plus omitted-variable
   absorption).
3. **The real-data "correct rejections" are vacuous.** In the committed run, every candidate's
   dev-validation RMSE is *identical* to the baseline (0.00% gain), because the bounded coefficient
   sits at 0. The validation step cannot fail a candidate on evidence. It fails it because the
   estimator will not let it enter.
4. **False discoveries: 0 of 6 at k = 0** in both injections. This is trivially guaranteed by
   finding 1, so it is not evidence of good calibration.

**Verdict:** the discovery result is reproducible but **uninformative**. "No interaction survived"
means "the screen could not have found one". It should be reported as a failed power check, not as
a rigorous negative result.

## 6. What a defensible inference layer would look like (for Milestone 5)

* Pre-declare a **small** family (for example 8 mechanism LOMO tests at h=4) and report Holm-adjusted
  results only for that family.
* Use fixed-b or Coroneo–Iacone style DM inference for overlapping horizons with T < 30, and add a
  leave-2020–2021-out sensitivity row to every table.
* For nested comparisons, use Clark–West, and report "numerically identical" when |ΔRMSE| is below
  the Monte Carlo noise (about 0.02).
* Run a power calculation before any discovery screen, and set bounds from feature scale, not a
  universal [0, 1].
