# Synthetic World Validation Results and Independent Blind-Control Interface *(Revised Post-Review)*

> [!WARNING]
> **POST-REVIEW WITHDRAWAL & RELABELING NOTICE (see [MILESTONE_4_REVIEW_RESOLUTION.md](file:///Volumes/projects/formal_economics/research/milestone-4/MILESTONE_4_REVIEW_RESOLUTION.md)):**
> 1. **Failed Independent Blind Controls:** On 104 reviewer-authored sealed worlds (`A–G`, committed at `01a5026`; see [BLIND_SYNTHETIC_CONTROL_RESULTS.md](file:///Volumes/projects/formal_economics/research/reviews/milestone-4/BLIND_SYNTHETIC_CONTROL_RESULTS.md)), the engine **failed** its pre-registered pass bar: **`58%` recovery** on strong identifiable worlds (bar: `≥ 75%`) and **`28%` false causal identification** on non-identifiable/confounded/missing/null worlds (bar: `≤ 10%`).
> 2. **Forecasting Gain Relabeled (Not Causal Identification):** The engine's `MECHANISM_RECOVERED_IN_SYNTHETIC_WORLD` output is **a forecasting-improvement label, NOT causal mechanism identification**. In adversarial confounder worlds `F1` (non-causal wage proxy) and `F2` (non-causal deficit proxy), the engine falsely declared `CONFLICT` in **8/8** runs and `FISCAL_VALUATION` in **7/8** runs. In pure white-noise worlds `G`, its absolute `OOS R² < 0.45` rule misclassified pure noise as `MODEL_INADEQUATE_MISSING_MECHANISM` in **16/16** runs.
> 3. **Why Developer Worlds A–E Were Development Data (Not Independent Validation):** The five developer-authored worlds (`A–E`) were part of the development process, NOT an independent validation of diagnostic performance. In addition to sharing the probes' exact lag and functional forms (`t-1` slack, `max(0,·)` transforms), the execution audit (`MILESTONE_4_INDEPENDENT_REVIEW.md` §1) documents that before the experimental freeze (`b350886`), the missing-mechanism cutoff was raised from `OOS R² < 0.35` to `OOS R² < 0.45` after observing World E (`seed=42`, `OOS R² = 0.4305`), and the error-size diagnostic (`RMSE > 1.50`) was introduced after examining developer-authored World E RMSEs (`2.3–3.1`), alongside the `|r| ≥ 0.85` driver-collinearity rule after observing World D (`seed=137`). Those thresholds were therefore fitted in-sample to Worlds A–E, which explains both the inflated `47–78%` recovery numbers below and the `16/16` false missing-mechanism calls on independent null worlds `G`.
> 4. **No Retuning Policy:** Zero thresholds, probes, or decision rules in `src/m4/synthetic/worlds.py` were modified after seeing the 104 review worlds (which are now development/diagnostic data). Milestone 5's redesigned identification engine will face a **fresh, unseen sealed suite**.

**Development-Sample Notice:** All five worlds below (`A`–`E`) are **developer-authored in-sample development checks**, NOT an independent validation of diagnostic performance.

**Executable Code & Machine-Readable Results:**
- Synthetic DGP simulator & identification engine: [worlds.py](file:///Volumes/projects/formal_economics/research/milestone-4/src/m4/synthetic/worlds.py)
- Runner script: [run_synthetic.py](file:///Volumes/projects/formal_economics/research/milestone-4/scripts/run_synthetic.py)
- Machine-readable outputs (seeds `42` and `137`): [synthetic_results.json](file:///Volumes/projects/formal_economics/research/milestone-4/results/synthetic_results.json)
- Independent held-out seed (`77`) automated pytest assertion: [test_m4_core.py](file:///Volumes/projects/formal_economics/research/milestone-4/tests/test_m4_core.py)
- Blind-control CLI for Gemini: [run_blind_control.py](file:///Volumes/projects/formal_economics/research/milestone-4/scripts/run_blind_control.py)

---

## 1. Synthetic Data-Generating Methodology

Each world simulates 140 quarterly macroeconomic periods (16-quarter burn-in discarded → 124 quarters `1995Q1–2025Q4`; held-out evaluation origins `2015Q4–2025Q2`, $N = 39$ quarters) enforcing the **exact nonlinear government debt law of motion**, Okun's law, Taylor rule, labor-share accounting, and noisy irrelevant distractor channels so the engine must genuinely discriminate true drivers from noise. Three independent random seeds (`42`, `137` in `synthetic_results.json`; `77` in `pytest`) are evaluated without ever exposing ground-truth labels to the identification logic.

**Important Epistemic Distinction:** Recovering a known data-generating equation inside a synthetic world verifies **software and econometric discrimination under known identifying assumptions**. It does **NOT** prove that a mechanism selected on real-world observational data is causally true!

---

## 2. Five Core Synthetic World Results

| World & Seed | True DGP Mechanism | Engine Verdict (`identification_status`) | Top Model Selected | 1Q RMSE (Top vs Null) | Gain vs Null | Ljung–Box $p$ | Driver Corr (`slack+` vs `def+`) | Result |
|---|---|---|---|---:|---:|---:|---:|---|
| **A (Demand)** `seed=42` | `M1 + M2` (linear + convex slack) | `MECHANISM_RECOVERED_IN_SYNTHETIC_WORLD` | `P2_Demand_Nonlinear` | `0.686` vs `1.296` | **+47.1%** | 0.538 | -0.19 | **PASS** |
| **A (Demand)** `seed=137` | `M1 + M2` | `MECHANISM_RECOVERED_IN_SYNTHETIC_WORLD` | `P2_Demand_Nonlinear` | `0.515` vs `1.362` | **+62.2%** | 0.146 | -0.25 | **PASS** |
| **A (Demand)** `seed=77` | `M1 + M2` | `MECHANISM_RECOVERED_IN_SYNTHETIC_WORLD` | `P2_Demand_Nonlinear` | `pytest PASS` | — | — | — | **PASS** |
| **B (Supply)** `seed=42` | `M3` (oil + import cost-push) | `MECHANISM_RECOVERED_IN_SYNTHETIC_WORLD` | `P3_Supply_CostPush` | `0.687` vs `2.172` | **+68.4%** | 0.353 | -0.22 | **PASS** |
| **B (Supply)** `seed=137` | `M3` | `MECHANISM_RECOVERED_IN_SYNTHETIC_WORLD` | `P3_Supply_CostPush` | `0.540` vs `2.513` | **+78.5%** | 0.461 | -0.19 | **PASS** |
| **B (Supply)** `seed=77` | `M3` | `MECHANISM_RECOVERED_IN_SYNTHETIC_WORLD` | `P3_Supply_CostPush` | `pytest PASS` | — | — | — | **PASS** |
| **C (Expectations)** `seed=42` | `M5` (noisy observable survey $\pi_t^e$) | `MECHANISM_RECOVERED_IN_SYNTHETIC_WORLD` | `P5_Expectations` | `0.670` vs `1.110` | **+39.6%** | 0.483 | -0.22 | **PASS** |
| **C (Expectations)** `seed=137` | `M5` | `MECHANISM_RECOVERED_IN_SYNTHETIC_WORLD` | `P5_Expectations` | `0.526` vs `0.906` | **+41.9%** | 0.525 | -0.21 | **PASS** |
| **C (Expectations)** `seed=77` | `M5` | `MECHANISM_RECOVERED_IN_SYNTHETIC_WORLD` | `P5_Expectations` | `pytest PASS` | — | — | — | **PASS** |
| **D (Confounded)** `seed=42` | Common latent shock drives `M1` & `M7` ($r \approx 0.99$) | `INSUFFICIENT_EVIDENCE` (refuses causal claim) | `P7_Fiscal_Valuation` | `0.688` vs `0.912` | +24.6% | 0.394 | **0.996** | **SAFE (No false ID)** |
| **D (Confounded)** `seed=137` | Common latent shock drives `M1` & `M7` | **`OBSERVATIONALLY_EQUIVALENT`** | `P2_Demand_Nonlinear` | `0.673` vs `0.931` | +27.7% | 0.660 | **0.973** | **PASS** |
| **D (Confounded)** `seed=77` | Common latent shock drives `M1` & `M7` | **`OBSERVATIONALLY_EQUIVALENT`** | `pytest PASS` | — | — | — | — | **PASS** |
| **E (Missing Mech)** `seed=42` | Hidden regime shock $z_t^{\text{hidden}} \notin$ library | **`MODEL_INADEQUATE_MISSING_MECHANISM`** | `P4_Wage_Conflict` | `3.001` vs `3.139` | +4.4% | 0.063 | -0.14 | **PASS** |
| **E (Missing Mech)** `seed=137` | Hidden regime shock $z_t^{\text{hidden}} \notin$ library | **`MODEL_INADEQUATE_MISSING_MECHANISM`** | `P3_Supply_CostPush` | `2.120` vs `2.188` | +3.1% | 0.863 | -0.13 | **PASS** |
| **E (Missing Mech)** `seed=77` | Hidden regime shock $z_t^{\text{hidden}} \notin$ library | **`MODEL_INADEQUATE_MISSING_MECHANISM`** | `pytest PASS` | — | — | — | — | **PASS** |

---

## 3. Genuine Diagnostic Catches & Failure-Mode Honesty

1. **Bug Caught by Synthetic World C During Development (`DECISION_LOG.md` D7):** Our initial pipeline failed World C because `pi_exp_survey` had been pre-shifted by 1 quarter before estimation AND updated prior to forecasting step 1, discarding the current survey reading. Fixing the timing convention so row $t$ stores $\mathbb{E}_t[\pi_{t+1}]$ (estimated with `pi_e[t-1] -> pi[t]`, forecast using `pi_e[origin]`) resolved World C cleanly (`+40–42%` RMSE gain across all 3 seeds).
2. **Nuance in World D (`seed=42`):** On `seed=42`, `P7_Fiscal_Valuation` achieved `+24.6%` RMSE reduction over null inertia, yet the HLN-DM test against null had $p > 0.10$ due to finite-sample variance, causing the engine to return `INSUFFICIENT_EVIDENCE` before reaching the `OBSERVATIONALLY_EQUIVALENT` branch (whereas `seed=137` and `seed=77` triggered `OBSERVATIONALLY_EQUIVALENT` directly via both DM overlap and driver collinearity $r > 0.97$). Crucially, **across all 3 confounded seeds, the engine NEVER falsely claimed causal identification.**
3. **Limitation on Weak Hidden Mechanisms:** World E detects missing mechanisms reliably when unexplained residual variance is substantial (`RMSE > 1.5 pp` or Ljung–Box $p < 0.05$ or `OOS R2 < 0.45`). A *tiny*, white-noise-like missing mechanism with residual std `< 0.8 pp` would instead be classified as `INSUFFICIENT_EVIDENCE` (indistinguishable from irreducible noise).

---

## 4. Interface for Independent Sealed Blind Controls (Gemini Handoff)

Gemini can run any hidden, sealed synthetic CSV world through the exact same frozen decision engine without modifying any repository file:

```bash
research/milestone-4/.venv/bin/python research/milestone-4/scripts/run_blind_control.py \
    --data /path/to/sealed_blind_world.csv \
    --label gemini_blind_01 \
    --eval-start 2015Q4 \
    --eval-end 2025Q2 \
    --mode conditional \
    --out /tmp/gemini_blind_01_verdict.json
```

**Input CSV Schema:** Indexed by `quarter` (`1995Q1`, ...), columns: `pi_cpi`, `u_gap`, `unrate`, `real_gdp_g`, `gov_debt_gdp`, `d_debt_gdp`, `primary_surplus_gdp`, `policy_rate`, `yield_10y`, `pi_oil`, `pi_import`, `pi_exp_adaptive`, `pi_exp_survey`, `pi_wage_ulc`, `labor_share_gap`, `d_priv_credit_gdp`, `priv_credit_gdp`, `priv_debt_service`.

**Output JSON Fields:** `identification_status`, `decision_reason`, `top_model`, `top_family`, `top_rmse_1q`, `null_rmse_1q`, `gain_vs_null`, `dm_top1_vs_null`, `rival_equivalents`, `misspecification_diagnostics`, `all_probe_scores_1q`, `all_probe_scores_4q`.
