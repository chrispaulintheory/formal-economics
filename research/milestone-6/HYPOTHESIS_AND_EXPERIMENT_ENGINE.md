# Milestone 6 — Competing Economic Hypotheses and Discriminating Experiment Engine

**Core Code:**
- [representation.py](file:///Volumes/projects/formal_economics/research/milestone-6/src/m6/hypotheses/representation.py)
- [designer.py](file:///Volumes/projects/formal_economics/research/milestone-6/src/m6/experiments/designer.py)
- [engine.py](file:///Volumes/projects/formal_economics/research/milestone-6/src/m6/engine.py)

**Tests:** [test_hypotheses_and_experiments.py](file:///Volumes/projects/formal_economics/research/milestone-6/tests/test_hypotheses_and_experiments.py), [test_blind_interface.py](file:///Volumes/projects/formal_economics/research/milestone-6/tests/test_blind_interface.py)

---

## 1. Semantic Causal Estimands & Competing-Hypothesis Representation (§8)

### Fixing Milestone 5's String-Equality Comparator (`M5-R10`)
`CausalEstimand` parses natural-language intervention magnitudes/units (`"+1% GDP"` $\equiv$ `"+1 percent of GDP"`), integer horizon ranges (`"0-12Q"` $\equiv$ `"0–12 quarters"`), anticipation status (`unanticipated` vs `anticipated_news`), conditioning sets, and controlled post-shock mediators (automatically converting `total_causal_effect` to `controlled_direct_effect` when a mediator is conditioned on). `compare_causal_estimands()` achieves **5 / 5** on Claude's adversarial pairs `P1–P5` (where Milestone 5 achieved `1 / 5`).

### Executable Competing & Simultaneously Operative Hypotheses
Each `EconomicHypothesis` pairs its economic description (phenomenon, causal estimand, mechanism, actors/institutions, observable vs latent variables, necessary assumptions, scope conditions, potential falsifiers) with an executable `LinearGaussianSCM`:
$$V = B V + c + \varepsilon, \qquad \varepsilon \sim \mathcal{N}(0, \text{diag}(\sigma^2)), \qquad \theta \sim p(\theta \mid H_k)$$
providing exact closed-form observational moments $(\mu, \Sigma)$, surgical intervention moments $do(X \sim \mathcal{N}(m, v))$, proxy-attenuation covariance inflation ($\Sigma_{ii} / \lambda_i$), contamination variance ($\sigma_{\text{contam}}^2$), and parameter-uncertainty draws.

`classify_hypothesis_pair()` determines mathematically whether two competing hypotheses are:
- `MATHEMATICALLY_INCOMPATIBLE` vs `MATHEMATICALLY_COMPATIBLE_SIMULTANEOUS`;
- `OBSERVATIONALLY_EQUIVALENT_ON_CURRENT_VARS` (exact symmetric KL divergence $< 10^{-3}$ on $V_{\text{obs}}$);
- `DISTINGUISHABLE_UNDER_INTERVENTION`, `DISTINGUISHABLE_WITH_ADDITIONAL_MEASUREMENTS`, or `DISTINGUISHABLE_UNDER_INSTITUTIONAL_VARIATION`.

Because real macroeconomic mechanisms are rarely mutually exclusive, `build_composite_hypothesis()` constructs composite multi-mechanism hypotheses $H_{A+B}$ combining multiple simultaneously operative causal pathways, and `run_multi_mechanism_audit()` evaluates multiple mechanisms independently without forcing a single winner.

---

## 2. Discriminating Experiment Designer: Bayesian Expected Information Gain (§§9–10)

Rather than building a sprawling suite of incompatible heuristics, Milestone 6 implements one bounded, principled, established method: **Bayesian Optimal Experimental Design (BOED) for Model Discrimination** (Lindley 1956; Box & Hill 1967; Chaloner & Verdinelli 1995).

Given competing hypotheses $\{H_1, \dots, H_K\}$, existing observational data $D_{\text{obs}}$ (yielding current posteriors $p(H_k \mid D_{\text{obs}})$ and entropy $H_{\text{curr}}$), and a menu of candidate experiments $\mathcal{E}$ (automatically generated from the DAGs via `generate_candidate_experiments()` or externally supplied with neutral IDs):

1. **Uncertainty-Aware Predictive Simulation:** For each candidate experiment $e \in \mathcal{E}$ (specifying new observed variables, sample size $N_e$, optional `do()` intervention, measurement reliability $\lambda_e$, and contamination $\sigma_{\text{contam}}$), draw parameter vectors $\theta^{(m)} \sim p(\theta \mid H_k)$ and simulate datasets $Y_e \sim p(Y_e \mid \theta^{(m)}, H_k, e)$.
2. **Exact Expected Information Gain (EIG, in bits):**
   $$\text{EIG}(e) = I(H; Y_e \mid D_{\text{obs}}) = \mathbb{E}_{H \sim p(H \mid D_{\text{obs}})} \mathbb{E}_{Y_e \sim p(Y_e \mid H, e)} \left[ \log_2 \frac{p(Y_e \mid H, e)}{\sum_{j=1}^K p(H_j \mid D_{\text{obs}})\, p(Y_e \mid H_j, e)} \right]$$
   where marginal likelihoods $p(Y_e \mid H_j, e)$ integrate over parameter uncertainty $\theta^{(m)}$ via exact multivariate Gaussian sufficient-statistic log-likelihoods and `logsumexp`.
3. **Distributional Overlap, Power & Measurement Robustness:** Alongside EIG, each `ExperimentEvaluation` reports:
   - `discrimination_power_post80`: Monte Carlo probability that the posterior assigns $\ge 0.80$ to the true generating hypothesis;
   - `mean_predictive_js_divergence_bits`: pairwise Jensen–Shannon divergence across predictive distributions (preventing point-difference illusions);
   - `robustness_under_proxy_degradation_eig`: EIG recomputed under 50% reliability attenuation.
4. **Honest Abstention & Feasibility Separation:**
   - If no candidate clears both `EIG >= 0.15` bits and `power >= 0.55`, the engine outputs `recommendation_status = "NO_SUFFICIENTLY_INFORMATIVE_EXPERIMENT"` and `recommended_experiment_id = None`.
   - `HYPOTHETICAL_ONLY` interventions are reported under `most_informative_hypothetical_id` but NEVER recommended as practically feasible (`HYPOTHETICAL_ONLY_NO_FEASIBLE_EXPERIMENT`).
5. **Sequential Updating & Out-of-Library Misspecification Detection (`update_hypotheses_with_evidence()`):**
   - Computes exact Bayesian posterior updates AND runs an absolute multivariate likelihood-ratio / correlation goodness-of-fit check under every candidate hypothesis.
   - When the true generating mechanism is **absent** from $\{H_1, \dots, H_K\}$, all hypotheses fail absolute goodness-of-fit and the engine outputs `true_mechanism_likely_outside_library = True` (`MODEL_MISSPECIFICATION_DETECTED_TRUE_MECHANISM_LIKELY_OUTSIDE_LIBRARY`) instead of silently forcing posterior probability `1.0` onto the least-bad wrong model.
