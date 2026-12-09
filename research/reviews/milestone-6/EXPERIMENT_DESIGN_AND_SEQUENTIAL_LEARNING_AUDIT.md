# Experiment Designer, Sequential Learning, Missing-Mechanism Detection and Hypothesis Generation: Audit

**Headline.**
- The BOED designer computes the expected information gain essentially correctly for linear-Gaussian hypothesis libraries. In fresh blind worlds it beats random choice, more observational data, point-prediction separation and an uncertainty heuristic, and it matches a true-world oracle.
- This is the strongest component of Milestone 6.
- Its value is confined to its own model class:
  - It ignores whether an experiment's identifying assumptions hold, so it becomes confidently wrong when they fail.
  - Its "outside the library" flag cannot tell missing mechanisms from wrong noise scales, heavy tails or dependent data.
  - Sequential updating treats observations as independent and re-used data as new.
  - The engine generates no hypotheses: it compares and averages supplied ones.

## 1. Mathematical correctness (§11)

Implementation (`experiments/designer.py`):
- Expected information gain is computed by nested Monte Carlo. The outer loop draws hypothesis k ~ prior (at least 6 draws per hypothesis, re-weighted to the prior). Each outer step draws a parameter vector θ from 16 per-hypothesis draws, simulates N rows from N(μ_k(θ), Σ_k(θ)), and computes the marginal likelihood under each hypothesis as the average over its 16 draws.
- The information gain is log₂ p(H_k | X)/p(H_k). Its prior-weighted mean is the mutual information I(H; X).
- Measurement error enters as Σᵢᵢ/λ, contamination as +c² on the diagonal.

Checks:

| Check | Result |
|---|---|
| Identical hypotheses, no parameter uncertainty | EIG = 0.000, correct |
| Identical hypotheses, prior SD 0.05 / 0.2 / 0.5 | EIG = 0.027 / **0.126** / **0.251** bits; truth 0. **Upward bias**: the simulating parameter draw is one of the 16 draws reused in the inner marginal likelihood, which favours the generating hypothesis. At SD 0.5 the bias exceeds the 0.15-bit informativeness gate. |
| Distinguishable pair, N = 20 / N = 80, against the reviewer's nested MC (300 outer, 400 fresh inner draws) | engine 0.480 / 0.838 bits vs reviewer 0.535 / 0.855 bits; agreement within MC error, engine slightly lower |
| Posterior update (`update_hypotheses_with_evidence`) | correct Bayes rule given its likelihood. "Actual IG" is entropy reduction, a different quantity from the expected log-ratio, and it can be negative. |
| Measurement degradation | diagonal-only and model-consistent; the "robustness under proxy degradation" number is a heuristic rescaling by a JS ratio, not a recomputed EIG |
| Distributional separation | Gaussian JS-type divergence at nominal parameters; descriptive only |
| Discrimination power | P(posterior on truth ≥ 0.8), from the same outer loop |
| Cost and feasibility | not in the objective. Feasibility only removes hypothetical options from the recommendation. Cost enters a separate `feasibility_adjusted_score` that is not used for ranking. |

**Verdict.** EIG and posterior computations are correct up to a small-sample upward bias. That bias matters only when hypotheses are nearly identical relative to their parameter uncertainty, and can then push an uninformative experiment over the gate. Fix: use fresh inner draws, or leave-one-out in the inner average.

**Sensitivity.** The likelihood is Gaussian with **fixed, known noise SDs**: no uncertainty about noise variances, no heavy tails, no heteroskedasticity, no dependence. Parameter uncertainty is limited to edges with declared prior SDs.

In the sealed suite:
- **Heavy tails (t₃):** accuracy 10/10, false outside-library flag 3/10.
- **Nonlinearity:** accuracy 10/10.
- **Noise SDs 35% larger than assumed:** accuracy 9/10, but the outside-library flag fired 10/10.
- **AR(0.85) rows:** accuracy 8/10, flag 7/10, mean top posterior 0.96.

The engine's chosen experiment stays reasonable under these misspecifications. Its diagnostics and confidence do not.

## 2. Is selection intelligent? (§12)

Fresh worlds were built in which the best option is not obvious:
- precision versus point-prediction gap;
- best option depends on uncertain first-stage strength;
- a cheap IV is nearly as good as an expensive intervention;
- the best-looking option relies on an exclusion restriction that fails;
- an intervention has a spillover;
- no option resolves the question;
- only a hypothetical option is informative.

Realised bits about the truth were measured with the reviewer's own exact Gaussian posterior, not the engine's EIG (in-library worlds, n = 30):

| Policy | Mean realised bits | BOED minus policy [95% bootstrap CI] |
|---|---|---|
| BOED | 0.907 | — |
| Oracle (option maximising expected bits under the true world, 30 fresh simulations) | 0.888 | +0.02 [−0.00, 0.06] |
| Uncertainty heuristic (N × symmetric KL with reliability) | 0.834 | +0.07 [0.00, 0.19] |
| Point-prediction separation | 0.779 | +0.13 [0.03, 0.26] |
| Random | 0.556 | +0.35 [0.22, 0.53] |
| More observational data | 0.134 | +0.77 [0.51, 1.06] |

Specific behaviours:
- **Precision versus point gap:** in 8/10 worlds BOED chose the precise large-N option the oracle chose (10/10). It abstained in the other 2/10, which is conservative but costly.
- **Uncertain nuisance:** it chose the IV in 8/10. When the true first stage was weak the oracle preferred the intervention, so BOED's choice was right on average but not adaptive. It cannot run a cheap first-stage pilot first: the designer is myopic, and multi-stage designs cannot be expressed.
- **Unresolvable worlds:** abstained 10/10. **Hypothetical-only worlds:** reported `HYPOTHETICAL_ONLY_NO_FEASIBLE_EXPERIMENT` 10/10.
- **Failed exclusion restriction:** chose the IV 10/10; accuracy 3/10.
- **Intervention spillover:** chose the intervention 10/10; accuracy **0/10** with posterior **1.00**.

In both of these last cases the information is real only if the experiment's assumptions hold. `CandidateExperiment.required_assumptions` is stored and printed, but never enters the likelihood or the ranking.

**About Gemini's "oracle-level" claim.** In Gemini's own evaluation, criterion 10 compares BOED's choice to a developer-assigned label `oracle_best_option_id`. In W1, W2, W4 and W5 the labelled best option is always `OPT_3`, and the point-gap heuristic picks the same option as BOED in W1, W2 and W4. In W6, BOED's realised information gain (0.154) was below random (0.187), more observational data (0.219) and the realised oracle (0.255). The designer and Gemini's oracle use the same hypothesis library and the same Gaussian likelihood. Matching it shows internal consistency, not discovery.

The reviewer's oracle simulates from the *true* world, which includes misspecifications the engine does not know about. Near-oracle performance holds in-library. In assumption-failure worlds the oracle avoided the options BOED chose (it took the mediator option in 19/20).

## 3. Sequential learning (§13)

Reviewer tests T11, plus the sealed design suite:

| Scenario | Result |
|---|---|
| Same dataset fed twice | accepted as new evidence; there is no data provenance or deduplication. The posterior was already 1.0 after the first feed, so the effect is invisible here, but nothing prevents double counting. |
| Recovery from a wrong prior (prior 0.01 on the truth, N = 200) | recovers to 1.0, correctly |
| Strongly autocorrelated rows (ρ = 0.9, N = 40) | accuracy 0.78; posterior ≥ 0.95 on the wrong hypothesis in 6.7% (0% under independence). The likelihood treats rows as iid, so the effective sample size is overstated. |
| Data contradicting both hypotheses strongly | outside-library flag fires, but `top_hypothesis_posterior` = 1.0 is still reported |
| Both mechanisms active at half strength (a mild composite truth) | not flagged; the posterior puts 0.83 on one component |
| Changed regime (intervention spillover) | posterior 1.00 on the wrong hypothesis in 10/10 |
| Evidence of unknown reliability | reliability must be declared exactly; there is no prior over reliability |

Two further points:
- The update treats the baseline data and the new data with **independent parameter draws**. θ is not shared across datasets, so the same structural parameter can take different values in the observational and experimental data.
- The engine can move toward the truth when the truth is in the library and the data are iid Gaussian. Outside that, more data produces more confidence, not more correctness.

## 4. Missing-mechanism detection (§14)

The flag fires when every hypothesis fails an absolute goodness-of-fit test. The test compares the saturated Gaussian with the best of 32 parameter draws, and uses p < 10⁻⁴ with a KL gap above 0.12, or p < 10⁻⁶ with a correlation gap above 0.25. It is a Gaussian second-moment test.

| Truth | Should flag? | Flag rate |
|---|---|---|
| Truth outside library (causal + confounded + extra path) | yes | 10/10 |
| Correct mechanism, noise SDs × 1.35 | no | **10/10** |
| Correct mechanism, AR(0.85) rows | no | **7/10** |
| Correct mechanism, t₃ shocks | no | 3/10 |
| Correct mechanism, nonlinear channel | no (arguably) | 0/10 |
| Mild omitted second mechanism (T11) | yes | **0/1** |
| Intervention spillover (mechanism change under intervention) | yes | 3/10 |

Gemini's perfect detection of developer-authored out-of-library worlds does not survive. The flag cannot distinguish:
- a missing causal mechanism;
- wrong nuisance parameters;
- measurement failure;
- distributional misspecification;
- serial dependence.

It misses subtle omitted mechanisms. It reports a goodness-of-fit failure as `TRUE_MECHANISM_LIKELY_OUTSIDE_LIBRARY`, which is exactly the over-interpretation the directive warns against.

A credible fix needs nuisance flexibility before any mechanism claim:
- estimate the noise scale;
- use a robust or Student-t likelihood;
- model serial dependence;
- then compare residual structure against *mechanism-specific* alternatives, for example an added edge or an added latent factor.

Only a failure that survives those nuisance extensions should be attributed to a missing mechanism.

## 5. Hypothesis generation (§15)

What the engine actually does:

| Capability | Present? |
|---|---|
| Compare supplied hypotheses | yes |
| Combine supplied mechanisms | yes, as a weighted average of edge coefficients (`build_composite_hypothesis`) |
| Derive predictions from existing mechanisms | yes (SCM moments) |
| Perturb existing models | only via parameter priors |
| Discover new structural relationships | no |
| Generate new causal explanations | no |

Composite hypothesis audit (T12):
- **Edges are averaged, not combined.** The composite of H_A (x → m 0.5, m → y 0.6) and H_B (x → m 0.5, x → y 0.3) is x → m 0.5, m → y **0.30**, x → y **0.15**. Each unique mechanism is halved, so "both operate" is not represented.
- **Opposite causal directions** (x → y with y → x) make the constructor raise `ValueError: LinearGaussianSCM must be a DAG`, with no graceful handling.
- **There are no checks** of accounting identities, dimensions or units, institutional feasibility, identifiability of the composite's parameters, or dynamic closure. Noise SDs are averaged in quadrature arbitrarily.

**Smallest credible extension.** Use a typed, local structural-search operator over the existing SCM representation. When nuisance-robust goodness of fit still fails for every hypothesis:
1. Propose a bounded set of edits: add one edge from a declared candidate set; add one latent factor with declared children; add one regime indicator on one edge.
2. Restrict the edits by the declared variable types and institutional constraints, and by acyclicity.
3. Score each edit by out-of-sample predictive fit on held-out *experimental* data, not the data used to propose it.
4. Return the surviving edits as new candidate hypotheses for the designer to discriminate.

This is closer to constraint-based causal discovery restricted by background knowledge (existing implementations: `causal-learn` GES/FCI with background knowledge, `DoWhy` refuters) than to symbolic regression. It keeps the output interpretable as a causal claim.
