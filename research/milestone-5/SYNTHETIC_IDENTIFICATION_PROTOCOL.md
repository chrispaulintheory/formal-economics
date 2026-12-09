# Milestone 5 — Synthetic Identification Experimental Protocol *(Pre-Registered)*

**Protocol Version:** `5.1.0-frozen` *(v5.0.0 run on seeds `1001..1012` preserved unmodified in `results/synthetic_identification_results_v5_0_0.json`; v5.1.0 adds Andrews 1993 Sup-Wald unknown-date structural break detection for hidden regime switches and Holm-aligned Layer D multi-channel reporting, evaluated strictly out-of-sample on brand-new disjoint seeds `2001..2012`)*  
**Machine-Readable Config:** [m5_protocol_frozen.yaml](file:///Volumes/projects/formal_economics/research/milestone-5/configs/m5_protocol_frozen.yaml)  
**Engine Implementation Frozen Before Evaluation:** [engine.py](file:///Volumes/projects/formal_economics/research/milestone-5/src/m5/engine.py), [layer_a_measurement.py](file:///Volumes/projects/formal_economics/research/milestone-5/src/m5/layers/layer_a_measurement.py), [layer_d_prediction.py](file:///Volumes/projects/formal_economics/research/milestone-5/src/m5/layers/layer_d_prediction.py), [layer_e_identification.py](file:///Volumes/projects/formal_economics/research/milestone-5/src/m5/layers/layer_e_identification.py), [layer_f_discrimination.py](file:///Volumes/projects/formal_economics/research/milestone-5/src/m5/layers/layer_f_discrimination.py)  
**Synthetic Economy Generator:** [economies.py](file:///Volumes/projects/formal_economics/research/milestone-5/src/m5/synthetic/economies.py)

> [!IMPORTANT]
> **Epistemic Status of This Suite:** This suite is **developer-authored controlled validation** committed *before* executing its final multi-seed evaluation. It quantifies calibration, statistical power, false-identification rate, excessive abstention, and intervention resolution under known causal structures. It is **NOT** a substitute for the fresh independent blind suite to be authored separately by Claude/Chris after the Milestone 5 engine freeze. Likewise, Milestone 4's 104 independent review worlds (`research/reviews/milestone-4/blind_controls/`) are treated strictly as **exposed diagnostic/regression data**, never as independent validation.

---

## 1. Frozen Engine Decision Rules & Thresholds

All thresholds are derived from standard econometric inference theory and frozen prior to evaluation:

| Component | Frozen Rule / Threshold | Theoretical Basis |
|---|---|---|
| Layer A (Measurement) | Reliability ratio $\hat{\lambda} \ge 0.45$, missingness $\le 35\%$, non-negative proxy audit, zero declared leakage | Classical errors-in-variables attenuation ($\lambda < 0.45 \implies >55\%$ OLS attenuation) |
| Layer D (Prediction) | Expanding-window OOS Clark–West (2007) one-sided $p_{\text{Holm}} < 0.05$ across $K=6$ candidate families AND OOS RMSE gain $\ge 1.5\%$ over AR(2) | Proper nested-model MSPE inference + FWER control + practical effect floor |
| Layer E (Causal ID — IV) | `linearmodels` 2SLS with Bartlett HAC: first-stage $F \ge 10.0$, Anderson–Rubin $p < 0.05$, 2SLS $p < 0.05$, lead placebo $p \ge 0.01$, standardized effect $\ge 0.10$ | Stock–Yogo weak-IV bar + weak-IV-robust AR inference + exogeneity falsifier |
| Layer E (Causal ID — Intervention / ICP) | Interventional `env == 1` HAC $p < 0.05$ and std effect $\ge 0.10$ $\to$ `IDENTIFIED`; null interventional effect ($p \ge 0.10$ with rejected Chow invariance or tight CI around 0) $\to$ `REFUTED` | Pearl `do(X)` mutilation + Peters et al. (2016) Invariant Causal Prediction |
| Layer E (Causal ID — Observational Only) | Requires formal DoWhy + Z3 graph identifiability (`identified_under_stated_assumptions == True`) AND lead placebo $p \ge 0.05$ AND 4Q timing placebo failure AND split-sample invariance $p \ge 0.05$ AND Cinelli–Hazlett $RV_{q=1} \ge 0.15$ | Never upgrades observational prediction to causation under open confounding or feedback |
| Layer F (Equivalence) | Pairwise driver $|r| \ge 0.80$ (raw or positive-part) with rival OOS gain $\ge 1.5\%$, OR rival CW $p_{\text{raw}} < 0.05$ with non-nested HLN-DM $p \ge 0.10$ | Detects collinearity and non-nested predictive indistinguishability across all pairs |
| Layer F (Missing Mechanism vs Null) | 4 orthogonal residual tests on AR(2) / best model: Ljung–Box $Q(4), Q(8)$, McLeod–Li $Q^2(4), Q^2(8)$, 4-block chronological mean-break ANOVA, 4-block Brown–Forsythe variance-break; triggers `MODEL_INADEQUATE` if $\min p < 0.0025$ or $\ge 2$ tests $< 0.01$ | Separates structured unmodeled dynamics from stationary white noise (fixing M4's `16/16` null failure) |

---

## 2. Experimental Matrix (7 Families + Observational-vs-Interventional Pairs)

### 2.1 Primary Multi-Seed Grid ($12$ independent seeds `1001..1012`, $T_{\text{obs}} = 160$, $\sigma_\varepsilon = 0.70$)

| Family | Scenarios | True Causal Structure | Target Engine Verdict |
|---|---|---|---|
| **A (Identifiable)** | `A1_demand_iv`, `A2_supply_exog_shock`, `A3_expectations_iv`, `A4_fiscal_direct_causal` (with `do(X)`) | Known true mechanism + valid IV, exogenous closed-backdoor shock, or intervention | `CAUSAL_EFFECT_IDENTIFIED_UNDER_ASSUMPTIONS` (correct family) |
| **B (Equivalence)** | `B1_demand_fiscal_collinear`, `B2_fiscal_vs_expectations_equiv` | Distinct mechanisms inducing near-identical observable distributions | `OBSERVATIONALLY_EQUIVALENT` |
| **C (Confounding)** | `C1_confounded_wage_proxy`, `C2_confounded_fiscal_proxy`, `C3_endogenous_policy_confounder` (obs only) | Unobserved shock $U$ drives both proxy and $\pi$; proxy has $\beta_{\text{true}} = 0$ | Layer D `PREDICTIVE_SUPPORTED`; Layer E/F `CAUSAL_EFFECT_NOT_IDENTIFIED` |
| **D (Feedback)** | `D1_reverse_only_taylor`, `D3_simultaneous_feedback`, `D4_feedback_plus_common_shock` (obs only); `D2_forward_only_monetary` (with IV) | Reverse causality / simultaneous $\pi \leftrightarrow i$ vs identified forward monetary IV | Obs: `CAUSAL_EFFECT_NOT_IDENTIFIED`; `D2` IV: `CAUSAL_EFFECT_IDENTIFIED_UNDER_ASSUMPTIONS` (`MONETARY`, $\hat{\beta} < 0$) |
| **E (Missing Mech)** | `E1_hidden_persistent_regime`, `E2_hidden_nonlinear_burst` | Unobserved persistent regime / crisis burst absent from candidate library | `MODEL_INADEQUATE` |
| **F (Null)** | `F1_white_noise_null`, `F2_ar1_persistent_null` | Zero causal effect across all 6 candidates (white noise & AR(1) nulls) | `PREDICTIVE_RELATIONSHIP_NOT_SUPPORTED` (neither false ID nor false missing-mech) |
| **G (Measurement)** | `G1_noisy_demand_proxy`, `G2_biased_fiscal_proxy` | Strong true mechanism exists, but observed proxy has $\lambda \approx 0.16$ or inverted concept | `MEASUREMENT_INADEQUATE` |

### 2.2 Central Section 10 Experiment: Observational vs. Controlled Intervention Pairs

For 12 independent seeds each, evaluate three paired regimes **before** (`observational_only`, $T=160$) and **after** (`controlled_intervention`, adding $T_{\text{int}}=80$ quarters of $do(X)$):
1. **Fiscal Spending $\to$ Inflation:** `A4_fiscal_direct_causal` ($\beta = +0.65$) vs. `C2_confounded_fiscal_proxy` ($\beta = 0$, matched observational association).
2. **Interest Rates $\leftrightarrow$ Inflation:** `D3_simultaneous_feedback` ($\beta = -0.55$ masked by Taylor rule) vs. `D1_reverse_only_taylor` ($\beta = 0$, pure reverse causality).
3. **Wages $\to$ Inflation:** `C1_confounded_wage_proxy` ($\beta = 0$, confounded by cost shock $U$).

### 2.3 Sensitivity & Statistical Power Sweeps (6 seeds per cell)

- **Sample size sweep:** $T \in \{80, 160, 240\}$ on `A1_demand_iv`, `A4_fiscal_direct_causal` (intervention), `C2_confounded_fiscal_proxy` (obs), `E1_hidden_persistent_regime`, `F1_white_noise_null`.
- **Signal strength sweep:** $\text{signal\_scale} \in \{0.4, 0.7, 1.0, 1.4\}$ on `A1_demand_iv`, `A2_supply_exog_shock`, `E1_hidden_persistent_regime`.
- **Noise level sweep:** $\sigma_\varepsilon \in \{0.5, 0.7, 1.1\}$ on `A1_demand_iv`, `F1_white_noise_null`.

---

## 3. Pre-Registered Quantitative Acceptance Criteria

Evaluated with Wilson 95% binomial confidence intervals on the primary 12-seed suite (228 primary runs + 60 paired intervention runs):

1. **True causal identification rate** (identifiable worlds `A1`, `A2`, `A3`, `A4+int`, `D2_iv`, `D3+int`): **$\ge 80\%$** (correct verdict AND correct mechanism family AND correct sign).
2. **False causal identification rate** (non-identifiable/confounded/equivalent/missing/null/measurement worlds): **$\le 5\%$**.
3. **Appropriate abstention / non-ID rate** (confounded `C1–C3` obs, feedback `D1/D3/D4` obs, equivalent `B1–B2`): **$\ge 85\%$**.
4. **Incorrect abstention rate** (identifiable worlds erroneously abstained): **$\le 20\%$**.
5. **Observational-equivalence detection rate** (`B1`, `B2`): **$\ge 80\%$**.
6. **Missing-mechanism detection rate** (`E1`, `E2`): **$\ge 80\%$**.
7. **Null-environment false missing-mechanism rate** (`F1`, `F2`): **$\le 5\%$** (directly testing elimination of Milestone 4's `16/16` white-noise failure).
8. **Null-environment false discovery rate** (`F1`, `F2`): **$\le 5\%$**.
9. **Measurement-failure detection rate** (`G1`, `G2`): **$\ge 85\%$**.
10. **Intervention resolution accuracy** (Section 10 pairs: observational non-ID $\to$ post-intervention correct ID in causal worlds & correct refutation in confounded/reverse worlds): **$\ge 85\%$**.
11. **Causal-effect 95% confidence interval coverage** (identifiable IV & intervention worlds): **within $[85\%, 99\%]$**.
