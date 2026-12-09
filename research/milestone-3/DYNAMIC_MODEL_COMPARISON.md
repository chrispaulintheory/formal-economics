# Minimal dynamic comparison: FTPL, an MMT-inspired model, and joint models

**Question (brief §6).** Can an FTPL model and an MMT-inspired mark-up, capacity and conflict model be written on one footing? Can they be combined? If they cannot be combined, what is the smallest set of conflicting assumptions?

**Answer in one paragraph *(revised after independent review)*.** Each standalone model closes on its own: a unique, admissible equilibrium, with exact arithmetic. Within this stylized three-period, one-period-debt, deterministic hybrid setup, combining active exogenous surpluses, forced terminal debt liquidation ($B_T = 0$), a pegged interest rate, and strictly predetermined backward-looking prices (`JOINT_PREDET`) is algebraically over-determined.

- **Stylized predetermined-price hybrid (`JOINT_PREDET`).** The minimal conflicting set has **7 scalar equations in 6 unknowns** in Lean's 2-period core (`JointModel.lean`), and **7 grouped mechanism blocks containing 14 scalar equations in 13 unknowns** in Python's 3-period model (`blocks.py`). The shared cardinality (`7`) is granularity-dependent. **Important qualification:** this does *not* prove incompatibility between FTPL and MMT as economic schools—MMT explicitly rejects at least three of the conflicting assumptions (`ActiveS1`, `ActiveS2`, `Terminal`), `PRICES_CONFLICT` is a purely backward-looking simplification that omits the forward-looking cost forecasting in `MMT-26` (MWW §11.8), and sticky-price FTPL (`FTPL-29`, `FTPL-30`) rejects `PredetP2` and relies on long-term debt maturity revaluation. Changing horizon, debt maturity, fiscal rules, pricing, or deterministic perfect foresight eliminates the contradiction.
- **Prices that also respond to current demand (`JOINT_DEMAND_OPEN`).** Once `TERMINAL_OUTPUT` ($Y_3 = Y^*$) is dropped and prices respond to demand ($\kappa > 0$), the hybrid model is consistent: fiscal valuation pins output and conflict plus demand pin prices, within capacity only when expected surpluses are large enough (s₃ between 75 and 80 in this illustrative calibration).

Everything below can be reproduced with `python3 -I models/run_comparison.py`. Results are in `models/results/*.json`. The Lean proofs are in `lean/FormalEconomics/Experimental/JointModel.lean`.

## 1. Set-up

**Footing.** All models use three periods with perfect foresight and one closed economy with no investment. Every assumption is a named, removable **block** (`models/blocks.py`), tagged with its kind and its sources:

- accounting
- boundary
- policy rule
- behavioural
- scope

**Arithmetic.** Every number is an exact rational. Satisfiability is decided by Gröbner bases over ℚ. Equilibria are found by exact triangular decomposition with isolated real roots, then filtered for positivity and the inequalities.

There is no floating point and no integer division. Brief §6 asked for this; it is also the defect the Milestone 2 review found (Lean-1).

| Block | Kind | Content | Source anchor |
|---|---|---|---|
| BUDGET | accounting | B_{t−1} = P_t s_t + Q_t B_t (t = 1, 2) | FTPL-04; MWW ch. 5 |
| GOODS | accounting | C_t + g = Y_t | MMT-03; FTPL-02 |
| TERMINAL | boundary | B_2 = P_3 s_3 (no debt after the horizon) | FTPL-04 |
| ENDOWMENT | boundary | Y_t = Y* | FTPL-02 |
| TERMINAL_OUTPUT | boundary | Y_3 = Y* | not in either corpus |
| FISCAL_ACTIVE_EARLY / _LATE | policy rule | s_t exogenous at dates 1–2 / date 3 | FTPL-05 |
| TAX_RULE | policy rule | s_t = τY_t − g − transfer_t | MMT-12; MWW ch. 5 |
| PEG | policy rule | Q_t = q̄ (interest rate fixed) | FTPL-25 |
| EULER | behavioural | Q_t P_{t+1} C_{t+1} = β P_t C_t | FTPL-02 |
| CONSFN | behavioural | C_t = α₁((1−τ)Y_t + transfer_t) + α₂ B_{t−1}/P_t | Godley–Lavoie SIM type |
| WAGES_CONFLICT | behavioural | W_t = W_{t−1}(1 + θ_w(ω_w − ω_{t−1})) | MMT-04; Rowthorn 1977 |
| PRICES_CONFLICT | behavioural | P_t = P_{t−1}(1 + θ_f(ω_{t−1} − ω_f)) (predetermined) | MMT-04, MMT-06, MMT-26 |
| PRICES_CONFLICT_DEMAND | behavioural | as above + κ(Y_t − Y*)/Y* | MMT-02, MMT-07, FTPL-21 |
| STICKY_PC | behavioural | P_t = P_{t−1}(1 + φ(Y_t − Y*)/Y*) | FTPL-29, FTPL-30 (backward-looking stand-in) |
| CAPACITY | scope | Y_t ≤ Y* | MMT-07; MWW §8.4 |
| WAGES_FIXED | boundary | W_t = W₀ (bookkeeping) | none |

**Calibration** (`blocks.PARAMS`):

| Group | Parameter | Value |
|---|---|---|
| History | B₀ | 96 |
| History | P₀ | 1 |
| History | Wage share | 0.6 |
| Preferences, output and spending | β | 24/25 |
| Preferences, output and spending | Y* | 100 |
| Preferences, output and spending | g | 20 |
| Fiscal policy | Active surpluses | (10, 20, 70) |
| Fiscal policy | τ | 1/5 |
| Monetary policy | Peg q̄ | 47/50 (i ≈ 6.4%) |
| Conflict | ω_f | 0.60 |
| Conflict | ω_w | 0.65 |
| Conflict | θ_f = θ_w | 1/2 |
| Price response | κ | 1/2 |
| Price response | φ | 1/4 |
| Consumption | α₁ | 4/5 |
| Consumption | α₂ | 1/10 |

**Calibration change.** One value was changed after a first run: q̄ went from 19/20 to 47/50, because at 19/20 MMT_CONFLICT broke CAPACITY by a small margin. This is recorded in the decision log. The qualitative results below do not depend on it. In particular, the minimal conflict of JOINT_PREDET has the same seven-assumption shape at both values. Lean proves it for a two-period core at 19/20, with predetermined prices taken as given. Python finds it for the full three-period block model at 47/50, where the conflict blocks generate the predetermined prices.

## 2. The models

| Model | Blocks | What it represents |
|---|---|---|
| FTPL_FLEX | BUDGET, TERMINAL, FISCAL_ACTIVE ×2, PEG, EULER, GOODS, ENDOWMENT | Cochrane ch. 1–2: active fiscal policy, interest-rate peg, flexible prices, endowment |
| FTPL_STICKY | same, with STICKY_PC instead of ENDOWMENT | Sticky-price extension (backward-looking stand-in for Cochrane's NK version) |
| MMT_CONFLICT | BUDGET, TERMINAL, FISCAL_ACTIVE_EARLY, PEG, EULER, GOODS, PRICES_CONFLICT_DEMAND, WAGES_CONFLICT, TERMINAL_OUTPUT, CAPACITY | Conflict and demand-pull pricing with *optimising* households and a passive late surplus. **Hybrid, and unfaithful to MMT** (see §3) |
| MMT_SFC | BUDGET, TAX_RULE, PEG, CONSFN, GOODS, PRICES_CONFLICT_DEMAND, WAGES_CONFLICT, CAPACITY | The faithful MMT-inspired model: stock-flow consumption, endogenous deficits, capacity, conflict |
| JOINT_PREDET | FTPL_FLEX's fiscal and monetary blocks + EULER + PRICES_CONFLICT + WAGES_CONFLICT + TERMINAL_OUTPUT + CAPACITY | Both mechanisms, prices predetermined by conflict |
| JOINT_DEMAND | as above with PRICES_CONFLICT_DEMAND | Prices also respond to current demand |
| JOINT_DEMAND_OPEN | as above without TERMINAL_OUTPUT | Output not forced back to capacity at the horizon |

## 3. Each model alone (results/baseline.json)

| Model | Status | Closure | Key path |
|---|---|---|---|
| FTPL_FLEX | unique | Valuation equation pins P₁; Euler with a peg pins P₂/P₁ | P = 1.024, 1.046, 1.068; Y = 100 |
| FTPL_STICKY | unique | Valuation equation pins the real debt; the Phillips relation splits it between P and Y | P ≈ FTPL_FLEX; **Y ≈ 109, above capacity** |
| MMT_CONFLICT | unique | Conflict pins P; the passive s₃ absorbs debt | P = 0.991, 0.998, 1.011; Y = 98.2, 99.3, 100; s₃ = 75.4 |
| MMT_SFC | unique | Conflict + demand pin P; the stock-flow consumption function and tax rule pin Y; the deficit is endogenous | Y = 84.5, 88.1, 91.1; P = 0.922, 0.898, 0.893; deficits every period; debt rises |

Properties checked for every model (brief §6):

- **Accounting consistency.** BUDGET and GOODS appear in every model. Every reported equilibrium satisfies both exactly.
- **Closure.** Each model has as many independent equations as unknowns: the Dulmage–Mendelsohn decomposition shows no surplus equations and no free unknowns.
- **Existence and uniqueness.** Exactly one real solution with positive prices, quantities and bond prices satisfies the inequalities. The alternatives (complex or negative) are listed in the JSON files.
- **Dynamic consistency.** Perfect foresight with a finite horizon. TERMINAL stands in for transversality, so "no debt after the horizon" is itself an assumption (block TERMINAL), and Lean witness (g) shows that dropping it removes the conflict.
- **Parameter restrictions.** FTPL needs positive surpluses with a present value equal to B₀/P₁ (Lean `fiscal_core_iff`). The conflict block yields positive steady-state inflation iff ω_w > ω_f (Lean `conflict_inflation_positive_iff`).

**Two fidelity warnings, stated rather than hidden:**

1. **FTPL_STICKY puts output above capacity.** Cochrane's sticky-price models have no capacity ceiling either, so this is faithful, but an MMT reader would reject it.
2. **MMT_CONFLICT is not a faithful MMT model.** With Euler households and a passive final surplus, transfers are Ricardian: a date-1 transfer changes **nothing** except the final surplus (§5). MMT authors reject Ricardian equivalence, so MMT_SFC is the model to compare with. MMT_CONFLICT is kept because it isolates exactly which assumption makes a transfer neutral.

## 4. Joint models: conflict and coexistence (results/joint.json, results/sweep.json)

### 4.1 Predetermined prices: inconsistent, with one minimal conflict

JOINT_PREDET has no solution, not even a complex one (the Gröbner basis is {1}). Its minimal unsatisfiable subset is:

> **{BUDGET, TERMINAL, FISCAL_ACTIVE_EARLY, FISCAL_ACTIVE_LATE, PEG, PRICES_CONFLICT, WAGES_CONFLICT}**

**Why it is the only one.** Removing any single one of the seven blocks restores consistency, so every minimal unsatisfiable subset must contain all seven. Hence this is the only one, and each block on its own is a minimal correction.

**Structural confirmation and Lean vs. Python distinction *(corrected)*.** The structural analysis says the same thing without using any numbers:
- The **7 MUS blocks in Python** contain **14 scalar equations in 13 unknowns** (`P1..3, W1..3, s1..3, B1..2, Q1..2`)—not 20 in 19 (which is the count for the full 10-equation-block `JOINT_PREDET` model, correcting an earlier documentation error).
- **Lean (`JointModel.lean`) and Python (`JOINT_PREDET`) do not prove the identical seven assumptions:** Lean proves a 2-period scalar core of **7 scalar equations in 6 unknowns** (`Budget1, Terminal, ActiveS1, ActiveS2, Peg, PredetP1, PredetP2`), whereas Python groups 14 scalar equations into 7 blocks (`BUDGET` [2], `TERMINAL` [1], `FISCAL_ACTIVE_EARLY` [2], `FISCAL_ACTIVE_LATE` [1], `PEG` [2], `PRICES_CONFLICT` [3], `WAGES_CONFLICT` [3]). Splitting Python blocks by date yields a 14-equation MUS, not 7.
- Note that `WAGES_CONFLICT` enters the Python MUS only because `P2, P3` depend on `W1, W2`: dropping `WAGES_CONFLICT` "repairs" consistency only by leaving nominal wages undetermined so they can reverse-engineer the government budget constraint (an economically nonsensical repair).
- The contradiction holds generically (outside the codimension-1 knife-edge hypersurface $B_0 = p_1 s_1 + q p_2 s_2$) within this specific deterministic, one-period-debt, finite-horizon closure. It does **not** establish a general school-level incompatibility between FTPL and MMT, because neither school accepts all seven assumptions (MMT rejects `ActiveS1`, `ActiveS2`, and `Terminal`, and `MMT-26` explicitly describes forward-looking cost forecasts rather than purely lagged `PRICES_CONFLICT`; sticky-price FTPL rejects `PredetP2` and uses long-term debt).

**Lean.** `JointModel.fiscal_core_unsat` proves the inconsistency for the core. `fiscal_core_minimal` gives an admissible witness after each deletion. The witnesses read as the seven economic ways out:

| Drop | Economic reading | Witness |
|---|---|---|
| Predetermined P₁ | Prices jump on impact (flexible-price FTPL) | P₁ = 31/25 |
| Predetermined P₂ | Later prices adjust (sticky-price or long-debt FTPL) | P₂ = 43/38 |
| Active s₁ | Current surplus passive | s₁ = 62/5 |
| Active s₂ | Future surplus passive (the Ricardian closure, consistent with MMT's endogenous deficit) | s₂ = 17200/209 |
| Peg | Central bank moves the rate | Q₁ = 43/44 |
| Budget | Partial default | (any) |
| Terminal | Debt left outstanding after the horizon | (any) |

**Reading.** "Active fiscal policy determines the price level" and "conflict determines the price level" are rival *closures* of the same price variable. They cannot both hold unless something else gives way. The Euler equation is **not** part of the conflict, and neither is the goods market. The conflict is purely fiscal-plus-pricing, which is what Milestone 2's D4/D5 suspected but could not show.

**A second, separate conflict.** Predetermined prices together with a peg contradict the Fisher relation of an endowment economy: `euler_core_unsat`, with four-way minimality in `euler_core_minimal`. This is why the joint models need a variable output.

### 4.2 Prices that respond to demand: consistent once the horizon is opened

**With the output condition.** JOINT_DEMAND (with TERMINAL_OUTPUT) is still inconsistent. Its unique MUS contains all ten equation blocks: 20 equations, 19 unknowns. Forcing output back to Y* at the horizon reintroduces the extra equation.

**Without it.** JOINT_DEMAND_OPEN (no TERMINAL_OUTPUT) is algebraically consistent, with a unique real solution. Now **fiscal valuation pins the output path** while conflict plus demand pin prices: the date-1 price satisfies the valuation equation by moving output through the κ term.

**Admissibility sweep (results/sweep.json).** At the baseline final surplus (70), output exceeds capacity (Y₁ = 104.5), so CAPACITY fails. A sweep of the final active surplus s₃ gives:

| s₃ | 50 | 60 | 65 | 70 | 75 | 80 | 90 | 100 |
|---|---|---|---|---|---|---|---|---|
| max Y | 133.9 | 117.8 | 110.8 | 104.5 | 100.3 | 96.5 | 89.3 | 82.6 |
| within capacity | no | no | no | no | no | **yes** | **yes** | **yes** |

**Coexistence condition (for this calibration).** Active fiscal policy and conflict-plus-demand pricing coexist without an output boom past capacity only if expected surpluses are large enough: s₃ between 75 and 80 or above. A smaller expected backing implies, through the valuation equation, *more* real demand than capacity can supply.

Two things in this paragraph are interpretation, not theorem:

- In FTPL language, weak fiscal backing has to show up somewhere; with demand-responsive prices it shows up first as excess demand.
- In MMT language, the "real resource constraint" binds exactly when fiscal backing is low.

## 5. Same intervention, different models (results/statics.json, results/kappa_zero.json)

**Shock 1: a date-1 lump-sum transfer of 5** (about 5% of output), financed by debt. Each model uses its own fiscal rule: active models lower s₁; the tax-rule model lowers s₁ through the transfer.

| Model | ΔP₁ | ΔP₂ | ΔP₃ | ΔY₁ | Mechanism |
|---|---|---|---|---|---|
| FTPL_FLEX | +0.058 | +0.059 | +0.060 | 0 | Lower backing; the price level rises permanently |
| FTPL_STICKY | +0.025 | +0.047 | +0.066 | +10.1 | Same backing loss, spread over output first and prices later |
| MMT_CONFLICT | 0 | 0 | 0 | 0 | Ricardian: s₃ rises by 5.55; nothing else moves |
| MMT_SFC (κ = 1/2) | +0.048 | +0.031 | +0.026 | +9.7 | Demand-pull at the margin; the effect **decays** |
| MMT_SFC (κ = 0, pure reverse-L) | 0 | 0 | 0 | +11.1 | Output absorbs all of it below capacity (multiplier ≈ 2.2) |

**What this shows:**

1. **The date-1 price response does not discriminate.** FTPL_FLEX and MMT_SFC both raise P₁ by about 5%. MMT_SFC with κ = 0 raises it by zero, but κ is an empirical slope, not a theoretical commitment of MMT. MMT-07's bottlenecks *before* full capacity are exactly κ > 0.
2. **Persistence discriminates, and so does the debt path.** FTPL raises the *whole* future price path one-for-one with the backing loss. MMT_SFC's effect fades as the demand gap closes. This replaces Milestone 2's design E3 (see the EMPIRICAL_DISCRIMINATION addendum).
3. **Neutrality is the third answer.** It comes from a *combination*: optimising households plus a passive future surplus. Neither school's text defends that combination for 2021.

**Shock 2: workers' target wage share rises from 0.65 to 0.70** (a conflict shock).

| Model | Result |
|---|---|
| FTPL_FLEX, FTPL_STICKY | No effect. Wages are not in the model; the shock has no point of entry. This is ontological disagreement (type 3), not a contradiction. |
| MMT_SFC | Prices rise from date 2 (+0.6%, +1.5%), output falls (−0.2, −0.5), deficits widen: **stagflation in miniature**. This is the mechanism behind Wray's December 2022 stagflation forecast (MMT-36). |
| MMT_CONFLICT | No admissible equilibrium: the terminal-output condition plus the Euler equation cannot absorb the extra price path within capacity. |

## 6. Observational equivalence

- **Fiscal regimes.** An active and a passive fiscal rule can produce the **same** equilibrium path and differ only off that path. This is proved in Lean (`active_passive_same_path`, `rules_differ_off_path`). Equilibrium time series alone therefore cannot settle C-FTPL-GEN P4. This agrees with Cochrane's own statement (FTPL-06, FTPL-13).
- **FTPL_STICKY and MMT_SFC with κ > 0.** Both deliver a date-1 rise in output and prices after a transfer. They separate in the persistence of the price effect and in whether the debt path feeds back on demand. These are observable, but only over several years and conditional on the fiscal response.
- **What has no counterpart.** The conflict shock has no counterpart in FTPL, and expected backing has no counterpart in MMT_SFC. Where a variable is missing from one model, the two models are not equivalent; they are *incommensurable*.

## 7. When the mechanisms conflict or coexist

| Situation | Verdict | Evidence |
|---|---|---|
| Prices predetermined by conflict, active fiscal policy at every date, peg, terminal condition | **Conflict**: 7-block minimal set | Lean + Python |
| Prices respond to current demand, output free at the horizon, large enough surpluses | **Coexist**: fiscal backing pins output, conflict pins prices | Python, exact |
| Same, with small surpluses | Algebraically consistent, **inadmissible** (output above capacity) | Python, exact |
| Either school's model alone | Closed, unique, admissible | Python, exact; FTPL core also in Lean |
| Transfer shock | **Agree** on the impact sign (if κ > 0); **disagree** on persistence | Python, exact |
| Conflict shock | **Incommensurable**: FTPL has no channel | Python, exact |

## 8. Limits

- **Size.** Three periods, one good and perfect foresight. There are no expectations as separate variables, no risk premia, no discount-rate shocks, and no long debt. Long debt is what Cochrane relies on for protracted inflation (FTPL-29), so its absence matters.
- **FTPL_STICKY** uses a backward-looking price relation, not Cochrane's forward-looking New Keynesian curve.
- **MMT_SFC** is a minimal SIM-type model. There is no Job Guarantee (MMT-09) and no sectoral bottlenecks, and κ is one aggregate slope.
- **Calibration.** The numbers are illustrative, not estimated. The *structural* results (which blocks conflict, which model closes) hold for generic parameters. The numerical thresholds, such as the s₃ boundary, do not carry over.
- **Speed.** The Python solver is exact but slow for the stock-flow models (about 65 s per solve). It is not a substitute for a dedicated SFC or DSGE toolkit for larger models.
