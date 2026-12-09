# Milestone 6 — Economic Disagreement, Language Disambiguation, and Future Fiscal Research Design

> [!WARNING]
> **Independent Review Correction & Withdrawal Notice (Milestone 7, post-review `f55e953`):**
> Original Milestone 6 outputs (`m6_language_and_fiscal_design.json`) are preserved unmodified. Per Claude's independent review (`research/reviews/milestone-6/ECONOMIC_DISAGREEMENT_AND_FISCAL_DESIGN_AUDIT.md`), two interpretations below are explicitly withdrawn/qualified:
> 1. **Fiscal BOED design exercise (§2 — WITHDRAWN as empirical confirmation):** Any statement claiming that the BOED exercise *"quantitatively confirms Claude's critique"* of an actual empirical fiscal event study is **withdrawn**. In `fiscal_design_exercise.py`, `H_FTPL_VALUATION` and `H_CAPACITY_DEMAND` were manually assigned identical structural edges from `z_cbo_news` to the deficit (`0.45`) and 1-day breakeven (`0.25`), so the low EIG (`0.11` bits) holds by hand-assigned structure even at high reliability (`0.9`) and `4×` sample size. The only defensible conclusion is narrower: *under the supplied hypothetical model structures and hand-chosen parameters, the proposed observations were not sufficiently discriminating.*
> 2. **Language disambiguation (§1 — QUALIFIED as manual artifact):** The eight formal readings of *"Rising oil prices caused inflation"* were manually authored, not parsed or discovered automatically. `compare_causal_estimands` checks exact equality on normalized fields and does not resolve variable synonyms (`oil_price` vs `p_oil`) or infer estimands from prose. The 8 readings are preserved as useful manual research artifacts.

**Executable Code:** [disambiguation.py](file:///Volumes/projects/formal_economics/research/milestone-6/src/m6/language/disambiguation.py), [fiscal_design_exercise.py](file:///Volumes/projects/formal_economics/research/milestone-6/src/m6/empirical/fiscal_design_exercise.py), [run_language_and_fiscal_design.py](file:///Volumes/projects/formal_economics/research/milestone-6/scripts/run_language_and_fiscal_design.py)  
**Machine-Readable Output:** [m6_language_and_fiscal_design.json](file:///Volumes/projects/formal_economics/research/milestone-6/results/m6_language_and_fiscal_design.json)

---

## 1. Decomposing *"Rising Oil Prices Caused Inflation"* (§20)

Ordinary economic prose collapses eight formally non-equivalent propositions into a single five-word sentence. Applying Milestone 6's reusable `disambiguate_economic_statement()` routine (backed by structured semantic `CausalEstimand` comparison, verified 5/5 on Claude's adversarial pairs `P1–P5`) yields **`8` distinct propositions with `0 / 28` interchangeable pairs**, cleanly partitioned by what epistemic machinery is required to establish each:

| Claim ID | Precise Formal Proposition | Epistemic Requirement | Current Empirical Status (from Milestone 6 Oil Study) |
|---|---|---|---|
| `OIL_04` | Retail energy price rise adds $w_E \cdot \Delta P_{\text{energy}}$ to Headline CPI-U | **`ACCOUNTING_AND_MEASUREMENT_ONLY`** | **Established by index identity** (`DEFINITIONAL`; zero causal claim!) |
| `OIL_03` | Crude oil changes co-move positively with 1–4Q Headline CPI | **`OBSERVATIONAL_ASSOCIATION_ONLY`** | **Supported as association only** (`+0.34%` to `+0.41%` LP-OLS; establishes zero causation) |
| `OIL_01` | Exogenous oil-supply contraction / news raises Headline CPI (`0–12M`) | **`CAUSAL_IDENTIFICATION_REQUIRED`** | **Conditionally supported** (`+0.41%` Proxy-SVAR(12); `+0.62–0.72%` monthly LP-IV `h=3–6M`; `+0.43%` quarterly LP-IV `h=1Q`, conditional on OPEC exclusion) |
| `OIL_07` | Exogenous oil-supply contraction produces a temporary relative-price shift (Headline up, `h=1Q` Core negligible) | **`CAUSAL_IDENTIFICATION_REQUIRED`** | **Conditionally supported at `h=1Q`** (`Core CPI h=1Q = +0.046%`, AR95 `[-0.08, +0.12]`, passes TOST within $\pm 0.15\%$) |
| `OIL_06` | Oil shock shifts household 1Y expectations (`MICH`), feeding into wage/price setting | **`CAUSAL_AND_BEHAVIORAL_ASSUMPTIONS_REQUIRED`** | **Partially supported for 1Y salience; unidentified for second-round wage/price pass-through** |
| `OIL_08` | Oil-supply contraction triggers persistent generalized Core CPI inflation (`4–8Q`) | **`CAUSAL_AND_BEHAVIORAL_ASSUMPTIONS_REQUIRED`** | **`INSUFFICIENT_PRECISION`** (`Core CPI h=4Q` AR95 `[-0.29%, +0.14%]` under Känzig IV — neither persistent core inflation nor exact zero is established!) |
| `OIL_02` | Any `+10%` oil-price rise has the same causal effect regardless of origin | **`GENERAL_EQUILIBRIUM_STRUCTURAL_MODEL_REQUIRED`** | **Ill-posed / contradicted** (oil price is endogenous; supply vs demand shocks produce opposite US IP responses) |
| `OIL_05` | Global aggregate demand expansion jointly raises oil prices, IP, and CPI | **`GENERAL_EQUILIBRIUM_STRUCTURAL_MODEL_REQUIRED`** | **Plausible co-operative mechanism** (explains why observational LP-OLS differs from supply-identified IP contraction) |

**Reusable Method:** Any ambiguous macroeconomic debate (oil inflation, fiscal deficits, minimum wages, monetary tightening) is processed through four steps: (1) enumerate candidate formal `DisambiguatedClaim` readings with structured `CausalEstimand` objects; (2) verify non-interchangeability via semantic graph/estimand comparison; (3) partition claims into accounting identities, observational associations, causal-identification claims, and behavioral/GE claims; and (4) route only genuinely competing causal hypotheses into the BOED discriminating-experiment designer.

---

## 2. Deferred Fiscal Event Study: Experiment-Design Exercise Only (§21)

Per Directive §21 and Claude's `MILESTONE_6_RECOMMENDATION.md` §2, **no empirical fiscal event study was executed in Milestone 6**. Instead, we applied Milestone 6's BOED framework to the competing explanations **FTPL Fiscal Valuation** (`H_FTPL_VALUATION`) vs. **Capacity-Constrained Demand** (`H_CAPACITY_DEMAND`) vs. **Both Active** (`H_FISCAL_BOTH_ACTIVE`, max entropy = $\log_2 3 = 1.585$ bits):

| Rank | Candidate Fiscal Design | Feasibility | **EIG (bits)** | **Power ($\text{post} \ge 0.80$)** | **Sufficient?** | Diagnosis |
|---:|---|---|---:|---:|---|---|
| **#1** | `FISC_EXP_3_HYPOTHETICAL_INDEP_UNBACKED_MATURITY_X_SECTORAL` | **`HYPOTHETICAL_ONLY`** | **`1.5850`** | **`1.00`** | Yes *(hypothetical only!)* | Requires ex-ante backed-vs-unbacked classification **independent of bond prices**, consolidated private-sector debt (`FYGFDPUN - FDHBFRBN`) with maturity weights, 1-day long-vs-short yield spread, AND sectoral tight-vs-slack CPI responses. |
| **#2** | `FISC_EXP_2_M5_PROPOSED_CBO_QUARTERLY_EVENT_STUDY` | `HIGH` | **`0.1111`** | **`0.00`** | **NO** | **Quantitatively confirms Claude's critique:** low event count ($N \approx 30$), CBO current-law measurement noise ($\lambda \approx 0.25$), bundled shocks, and shared positive CPI/breakeven predictions yield **0% discrimination power**! |
| **#3** | `FISC_EXP_1_QUARTERLY_OBS_DEFICIT_CPI` | `HIGH` | **`0.0832`** | **`0.00`** | **NO** | Unidentified / observationally equivalent on aggregate quarterly data (Cochrane 2011). |

**Engine Recommendation Status:** **`HYPOTHETICAL_ONLY_NO_FEASIBLE_EXPERIMENT`** (`recommended_experiment_id = None`). The engine **refuses** to force a feasible recommendation because the evidence required to separate FTPL from capacity-constrained demand is not currently available in public data.

**Required Prerequisite Before Any Future Fiscal Milestone:** Execute Claude's narrow **1-day relevance test** around CBO baseline releases and major legislative scoring events on 10Y and 30Y nominal/real Treasury yields and TIPS breakevens (controlling for liquidity premia) using consolidated Treasury-minus-Fed private-sector debt (`FYGFDPUN - FDHBFRBN`) and MSPD maturity structure. Without a credible 1-day yield first stage, CBO releases cannot instrument fiscal news at all.
