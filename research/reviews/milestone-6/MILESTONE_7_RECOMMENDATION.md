# Milestone 7 Recommendation

**Recommendation.** Do **not** make dynamic and nonlinear hypothesis generation the next milestone. Milestone 6's static engine still has three defects that would carry over into any dynamic version, and each would make dynamic results untrustworthy:
1. Assumption failures are misclassified: a weak instrument, measurement error or feedback is labelled contradicted, and controls are lagged.
2. Goodness-of-fit failure is read as a missing mechanism.
3. The designer ignores whether an experiment's own identifying assumptions hold.

Milestone 7 should fix these **inside one bounded dynamic setting**, reusing open-source estimators, and validate on a fresh sealed suite.

## 1. Required repairs (prerequisites, all small)

| Repair | Defect it fixes | Acceptance test |
|---|---|---|
| Use contemporaneous controls; lag only on declared timing | backdoor bias (T1: 1.02 vs truth 0.30) | iid-confounder backdoor: coverage 0.90–0.98 |
| A `RELEVANCE_WEAK` status that routes to AR/CLR inference; revisable contradiction; FDR control across necessary tests; power reported for every placebo | weak-IV, measurement-error and feedback false contradictions; multiplicity | valid designs falsely contradicted ≤ 5%; weak valid IV gets `INSUFFICIENT_PRECISION` with an AR set |
| Delete the Z3 tautology, or replace it with a real graphical ID check (Shpitser–Pearl / instrumental sets via an existing library) | vacuous certificate | certificate output differs across graphs that differ in identification |
| Never mark the supplied graph verified; derive the verdict from the dependency graph's minimal sets without truncation | label-only dependency graph | constructed cases in the assumption and certificate audit, §2 |
| Make experiment value conditional on its `required_assumptions`, as a mixture over "assumption holds / fails" with explicit prior probabilities | confident wrong answers when exclusion fails or interventions spill over | posterior ≥ 0.95 on a wrong hypothesis ≤ 10% in assumption-failure worlds |
| Nuisance-robust misfit diagnosis: estimate noise scales, Student-t likelihood, serial dependence, *then* mechanism-specific alternatives | outside-library flag non-specific | false flag ≤ 10% on nuisance misspecification; detection ≥ 80% on a mild omitted mechanism |
| Fresh inner draws in the EIG nested Monte Carlo | upward EIG bias for near-identical hypotheses | identical hypotheses: EIG ≤ 0.02 bits |
| Fix `PYTHONHASHSEED` dependence; regenerate committed JSONs | non-reproducible outputs | bit-identical reruns |

## 2. One bounded executable experiment

**Dynamic discrimination of oil-supply news from global-demand shocks, with sequential experiment choice and a single hypothesis-extension step.**

- **Hypothesis library:** three small structural VAR / state-space models, each with explicit restrictions on impulse responses.
  - H_S: supply news (Känzig proxy relevant; production falls with a lag; inventories rise).
  - H_D: global demand (world IP leads; inventories fall).
  - H_P: precautionary demand (inventories rise, world IP falls, no production response).
- **Parameter priors:** estimated on pre-2000 data only.
- **Experiments:** choices among existing, feasible observation sets and samples:
  - add inventories;
  - add the high-frequency proxy;
  - extend to 2000–2019;
  - add the heteroskedasticity-based instrument.
- **Value of an experiment:** expected information gain over the **impulse-response distributions** under each model, with assumption-failure mixtures for proxy exogeneity.
- **Sequential step:** apply the chosen experiment on held-out post-2000 data, update, and choose again.
- **Extension step:** if nuisance-robust misfit persists, propose at most one edit from a declared set (add a latent factor or a regime split at a declared date) and re-validate on held-out data.
- **Sealed validation:** before touching real data, run 300 or more simulated dynamic worlds, including worlds where the proxy is contaminated by demand information and worlds with a 2020-type variance break. Freeze the answer keys outside the repository, as in Milestone 6.
- **Success:**
  - the designer beats random and "more data" on realised information gain under the reviewer's likelihood, by at least 0.2 bits;
  - posterior ≥ 0.95 on a wrong model ≤ 10%;
  - the misfit diagnosis separates variance breaks from missing mechanisms in at least 80% of cases;
  - on real data, the result is reported with every assumption status.

This is executable in one milestone because every estimator already exists. It exercises dynamics, sequential design and a constrained hypothesis extension without building a general framework.

## 3. Reuse rather than build

| Need | Existing open-source implementation |
|---|---|
| VAR, structural VAR, local projections, state space, Markov switching | `statsmodels` (`VAR`, `UnobservedComponents`, `MarkovRegression`) |
| IV, weak-IV-robust inference | `linearmodels` (IV2SLS, LIML); AR/CLR tests already partly in the M6 code |
| Bayesian dynamic models, simulation | `PyMC` or `NumPyro` |
| Bayesian experimental design | `pyro.contrib.oed` (nested MC / variational EIG estimators) |
| Simulation-based inference for nonlinear models | `sbi` |
| Causal discovery with background knowledge; refuters | `causal-learn` (FCI, GES), `DoWhy` |
| DSGE / structural macro models (later) | `dolo`, Dynare (via its Python or Octave interface) |
| Stock-flow-consistent models (later) | `pysolve3` or similar |

Heterogeneous-agent models, full stock-flow-consistent models and general nonlinear regime discovery should wait until the bounded experiment passes.

## 4. What Milestone 7 should not claim

- No "discovery" unless a hypothesis that was not supplied by the developers survives sealed validation and held-out data.
- No replication claim beyond "approximate" without original-vintage data.
- No fiscal FTPL-versus-capacity discrimination study. The 1-day CBO relevance test is optional and must be labelled as a relevance test.
