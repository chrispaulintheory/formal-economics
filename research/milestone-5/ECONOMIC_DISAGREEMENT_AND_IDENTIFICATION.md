# Milestone 5 — Economic Disagreement and Identification: Returning to the Economic Language Problem

> [!WARNING]
> **Independent Review Correction — String Comparator & Templated Recommendations (`2026-12-08`, Verdict: `REVISE`)**  
> Independent audit (`ECONOMIC_DISAGREEMENT_AND_EXPERIMENT_DESIGN_AUDIT.md`) established that:
> 1. `compare_estimands` uses byte-equality on 8 string fields (ignoring `conditioning_or_state_set`, mechanism, and concept semantics), getting only `1 / 5` adversarial pairs right (`P1`–`P4` failed). The `0 / 21` non-interchangeability result reflects hand-authored string differences rather than graphical/semantic equivalence checking.
> 2. Milestone 5 does **not** possess experiment-design capability: all `1,124` `what_would_resolve` outputs across the 800 sealed runs come from 15 fixed template strings.
> Structured semantic estimand equivalence and quantitative discriminating-experiment design are built in Milestone 6 (`research/milestone-6/`).

**Executable Analysis:** [spec.py](file:///Volumes/projects/formal_economics/research/milestone-5/src/m5/mechanisms/spec.py), [run_economic_disagreement_analysis.py](file:///Volumes/projects/formal_economics/research/milestone-5/scripts/run_economic_disagreement_analysis.py)  
**Machine-Readable Output:** [economic_disagreement_analysis.json](file:///Volumes/projects/formal_economics/research/milestone-5/results/economic_disagreement_analysis.json)

---

## 1. Returning to the Original Question of Formal Economics (§17)

Why do serious economists studying the exact same macroeconomy reach seemingly contradictory conclusions about whether "government spending causes inflation"?

Milestone 5 operationalizes a formal **`CausalEstimandSpec`** representation that refuses to let the engine treat informal natural-language claims as interchangeable. Every claim must specify 8 formal dimensions: `estimand_type`, `treatment_operational_var`, `outcome_operational_var`, `intervention_definition`, `horizon_quarters`, `aggregation_level`, `institutional_boundary`, and `counterfactual_baseline`.

---

## 2. Decomposing "Does Government Spending Cause Inflation?" into 7 Non-Interchangeable Estimands

Programmatic comparison across all $\binom{7}{2} = 21$ pairs confirms **`0 / 21` pairs are interchangeable**:

| Estimand ID | Precise Formal Question | Estimand Type | Operational Treatment $\to$ Outcome | Institutional / State Scope | What Current Evidence Establishes |
|---|---|---|---|---|---|
| **`Q_FISC_01`** | Does lagged primary deficit improve OOS 1–4Q CPI forecasts? | `forecasting` (Layer D) | `primary_deficit_{t-1}` $\to$ `pi_cpi` | US aggregate | Predictive association in 2020–22 ONLY; fails 4Q timing placebo & Holm correction; **zero causal implication**. |
| **`Q_FISC_02`** | What is the total causal IRF of CPI to an unexpected +1% GDP exogenous spending shock? | `total_causal_effect` (Layer E) | Exogenous spending shock $Z_G$ $\to$ `pi_cpi_{t+h}` | US sovereign, endogenous Fed | **`CAUSAL_EFFECT_NOT_IDENTIFIED`** from observational deficits alone (requires narrative/military IV or CBO news). |
| **`Q_FISC_03`** | Does an exogenous fiscal injection raise nominal aggregate demand (`nom_gdp_g`)? | `direct_mechanism_effect` | Exogenous fiscal outlay $\to$ `nom_gdp_g` | Monetary economy, MPC $> 0$ | Distinct from price inflation! Raising nominal spending splits between $\Delta Y$ and $\Delta P$. |
| **`Q_FISC_04`** | Does exogenous fiscal demand raise prices MORE when capacity is tight (`cap_util_gap > 0`)? | `state_dependent_effect` | $Z_{\text{fiscal}} \times \mathbb{I}(\text{TCU gap} > 0)$ $\to$ $\Delta P / \Delta Y$ | Physical capacity constraint (MMT / nonlinear NK) | Pre-2020 US observational interaction is null (`q_hac = 1.0`); requires exogenous fiscal shocks across BOTH slack and tight regimes. |
| **`Q_FISC_05`** | Holding current slack & Fed rule fixed, does unbacked expected PV surplus news jump prices & long yields? | `regime_expectation_effect` | $\Delta \mathbb{E}_t[\text{PV}(s)]$ (`FYGFDPUN` + CBO news) $\to$ `(pi, t5yifr, yield_10y)` | **Strictly sovereign fiat** (excludes Euro Area!) | **`OBSERVATIONALLY_EQUIVALENT` / `CAUSAL_EFFECT_NOT_IDENTIFIED`** on historical deficits alone (Lean `active_passive_same_path` + Z3 proof!). |
| **`Q_FISC_06`** | Does a direct lump-sum household transfer raise household expenditure? | `direct_mechanism_effect` | `gov_transfers_gdp` / staggered rebate $\to$ household PCE | Household / micro level (HANK / SFC) | Micro MPC $> 0$ is well-established in staggered-rebate natural experiments (Parker et al. 2013), **NOT** equivalent to aggregate inflation! |
| **`Q_FISC_07`** | Would 2021–2022 US inflation have been lower without the 2021 ARP package? | `counterfactual_episode` (Pearl Level 3) | Counterfactual `ARP = 0` holding 2021–22 energy/reopening shocks fixed | Single historical episode ($N_{\text{ep}} = 1$) | **Fundamentally unidentified** without an identified structural model invariant to pandemic bottlenecks and regime expectations. |

---

## 3. Which Disagreements Dissolve — and Which Genuine Disagreements Remain?

### Apparent Disagreements That Dissolve Once the Estimand Is Specified Precisely
1. **Predictive association vs. causal skepticism (`Q_FISC_01` vs `Q_FISC_02`):** Both sides can be simultaneously correct. A huge fiscal deficit preceded the 2021–2022 inflation surge (`Q_FISC_01`), yet our synthetic twin `C2_confounded_fiscal_proxy` and empirical 4Q timing placebo prove that this predictive pattern arises identically when deficits are a non-causal proxy for a hidden crisis shock (`Q_FISC_02` unidentified).
2. **Micro transfer spending vs. macro price-level claims (`Q_FISC_06` vs `Q_FISC_03` vs `Q_FISC_04`):** Empirical evidence that stimulus checks boost household spending (`Q_FISC_06`, MPC $> 0$) and nominal demand (`Q_FISC_03`) is completely consistent with MMT/Keynesian claims that real output absorbs demand when capacity is slack while prices rise when capacity is tight (`Q_FISC_04`).
3. **US vs. Euro Area sovereign-fiscal comparisons:** Disagreements that pool Euro Area member-state deficits with US federal deficits commit an institutional-boundary error (`Q_FISC_05` applies strictly to sovereign nominal-currency issuers).

### Substantive Disagreements That Do NOT Dissolve (Genuine Empirical & Identification Boundaries)
1. **MMT/Keynesian Capacity-Mediated Demand (`Q_FISC_04`) vs. FTPL Direct Fiscal Valuation (`Q_FISC_05`):** Even after every term, measurement (`FYGFDPUN`, NIPA transfers), and institutional boundary is harmonized, a real theoretical conflict persists: does an unbacked fiscal expansion move prices *directly* through expected future primary surpluses and long-bond repricing (even without current capacity tightness), or *only* indirectly through disposable income pushing against physical capacity? Separating them requires dated **backed vs. unbacked** fiscal news shocks (CBO baseline revisions, legislative scoring events) paired with simultaneous responses of long-term bond yields, TIPS breakevens, and sectoral capacity utilization.
2. **Single-Episode Historical Counterfactuals (`Q_FISC_07`):** Because 2020–2022 combined pandemic lockdowns, global energy/supply-chain bottlenecks, unprecedented household transfers (`114.9%` of the 2020Q2 primary deficit), and ZLB monetary policy in **one** correlated global episode ($N_{\text{eff}} \approx 1$), Level-3 episode counterfactuals remain sensitive to untestable structural assumptions across schools.
