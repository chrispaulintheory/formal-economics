# Audit of the Seven Conflicting Assumptions

**Target claims:**
- *"Combining FTPL and MMT depends on an assumption about how prices are set each period."*
- *"Lean identifies an exact set of seven conflicting assumptions."*

**Reviewed files:** `lean/FormalEconomics/Experimental/JointModel.lean`, `research/milestone-3/models/blocks.py`, `research/milestone-3/DYNAMIC_MODEL_COMPARISON.md`, `research/milestone-3/DISAGREEMENT_DEBUGGER.md`.  
**Reproduction status:** Both the Lean proofs (`lake build FormalEconomics.Experimental.JointModel`, `PrintAxiomsExperimental.lean`) and the Python MUS (`JOINT_PREDET`) were independently reproduced with zero discrepancies.

## 1. Exact Identification of the Seven Assumptions

A critical finding immediately emerges upon comparing the Lean module and the Python model: **Lean and Python do NOT prove the same seven assumptions.** They only coincide in cardinality (`7`) by a coincidence of horizon length and block grouping:

| # | Lean 2-Period Core (`JointModel.lean` L67–73) | Python 3-Period Model (`blocks.py`, `JOINT_PREDET` MUS) |
|---|---|---|
| 1 | `Budget1`: `B0 = P1 * s1 + Q1 * B1` (1 eq) | `BUDGET`: flow budgets at $t = 1, 2$ (2 eqs) |
| 2 | `Terminal`: `B1 = P2 * s2` (1 eq) | `TERMINAL`: `B2 = P3 * s3` (1 eq) |
| 3 | `ActiveS1`: `s1 = s1₀` (1 eq) | `FISCAL_ACTIVE_EARLY`: `s1 = 10, s2 = 20` (2 eqs) |
| 4 | `ActiveS2`: `s2 = s2₀` (1 eq) | `FISCAL_ACTIVE_LATE`: `s3 = 70` (1 eq) |
| 5 | `Peg`: `Q1 = q₀` (1 eq) | `PEG`: `Q1 = 47/50, Q2 = 47/50` (2 eqs) |
| 6 | `PredetP1`: `P1 = p1₀` (1 eq) | `PRICES_CONFLICT`: $P_t = P_{t-1}(1 + \theta_f(\omega_{t-1}-\omega_f))$ for $t=1,2,3$ (3 eqs) |
| 7 | `PredetP2`: `P2 = p2₀` (1 eq) | `WAGES_CONFLICT`: $W_t = W_{t-1}(1 + \theta_w(\omega_w-\omega_{t-1}))$ for $t=1,2,3$ (3 eqs) |

**Two immediate consequences:**
1. **The count "seven" is granularity-dependent.** In Lean, there are 6 unknowns (`P1, P2, B1, Q1, s1, s2`) and 7 scalar equations. In Python, the 7 blocks actually contain **14 scalar equations in 13 unknowns** (`P1..3, W1..3, s1..3, B1..2, Q1..2`). (Note: `DYNAMIC_MODEL_COMPARISON.md` L114 inaccurately writes *"The seven blocks contain 20 equations in 19 unknowns"*—that is the count for the entire 10-equation-block `JOINT_PREDET` model, not the 7 MUS blocks.) If `FISCAL_ACTIVE_EARLY` or `PEG` or `PRICES_CONFLICT` were split by date as in Lean, the MUS would have 14 assumptions, not 7.
2. **In Lean, the theorem is an elementary scalar overdetermination.** `fiscal_core_iff` (L108–117) proves:
   $$\bigl(\exists x : \text{Path},\; \text{Budget1} \wedge \text{Terminal} \wedge \text{ActiveS1} \wedge \text{ActiveS2} \wedge \text{Peg} \wedge \text{PredetP1} \wedge \text{PredetP2}\bigr) \iff B_0 = p_1 s_1 + q (p_2 s_2).$$
   `fiscal_core_unsat` (L128–131) substitutes the constants `B0₀ = 96, p1₀ = 1, p2₀ = 11/10, s1₀ = 10, s2₀ = 80, q₀ = 19/20`, yielding $10 + \frac{19}{20} \cdot \frac{11}{10} \cdot 80 = 93.6 \neq 96$.

## 2. Necessity, Minimality, and Alternative Conflicting Sets

- **Necessity and minimality (within the fixed calibration):** Verified. In Lean, `fiscal_core_minimal` (L135–165) exhibits 7 explicit rational witnesses showing that dropping any single predicate yields an `Admissible` path. In Python, all 7 blocks are single-block repairs (`single_block_repairs`), proving the algebraic MUS is unique for `JOINT_PREDET`.
- **Knife-edge exception:** As `lean_correspondence.yaml` L84 properly notes, the contradiction is *generic*, not universal: for any calibration on the codimension-1 hypersurface $B_0 = p_1 s_1 + q p_2 s_2$ (e.g., $B_0 = 93.6$), all 7 assumptions hold simultaneously.
- **Alternative conflicting sets exist in the same model:**
  1. **The Euler/Fisher core (`euler_core_unsat`):** Even *without* any fiscal assumptions (`Budget1`, `Terminal`, `ActiveS1`, `ActiveS2`), predetermined prices + a peg + an endowment Euler equation (`Q1 * P2 = β * P1`) form a 4-assumption MUS whenever $q_0 p_2 \neq \beta p_1$.
  2. **The `JOINT_DEMAND` 10-block MUS:** Allowing prices to respond to current demand (`PRICES_CONFLICT_DEMAND`) does *not* restore consistency while `TERMINAL_OUTPUT` ($Y_3 = Y^*$) is present; it produces a different 10-block MUS (20 equations in 19 unknowns).
  3. **The `WAGES_CONFLICT` artifact in the Python MUS:** `WAGES_CONFLICT` is in the Python MUS *only* because `P2` and `P3` depend on `W1` and `W2`. Dropping `WAGES_CONFLICT` "restores consistency" only by leaving nominal wages completely undetermined so they can be reverse-engineered to force the government budget constraint to balance—an economically nonsensical "repair."

## 3. Theoretical Fidelity: Would Either School Accept These Assumptions?

| Assumption | Accepted by FTPL (Cochrane)? | Accepted by MMT (MWW / Kelton / Wray)? | Assessment |
|---|---|---|---|
| `Budget1` / `BUDGET` | Yes (accounting identity) | Yes (accounting identity) | Shared |
| `Terminal` ($B_T = 0$ at finite $T$) | **Only as a stylized finite-horizon proxy** for infinite-horizon TVC ($\lim_{T\to\infty} \beta^T \frac{u'(c_T)}{u'(c_0)} \frac{B_T}{P_T} = 0$); fails when debt carries a convenience yield / $r < g$ bubble term | **No.** MMT explicitly rejects that a sovereign currency issuer must retire all nominal debt to zero at a finite date; public debt is private net financial wealth | **Artificial modeling restriction** |
| `ActiveS1`, `ActiveS2` (strictly exogenous $s_t$) | Yes in the simplest constant-surplus model (though Cochrane also models surplus processes responding to output/inflation) | **No.** MMT explicitly insists primary surpluses/deficits are *endogenous* (`TAX_RULE`: $s_t = \tau Y_t - G_t$) | **FTPL-only** |
| `Peg` ($Q_t = \bar{q}$) | Used in Cochrane's baseline active-fiscal peg | Accepted as CB policy rate control, though MMT models also allow rate adjustments | Conditionally shared |
| `PRICES_CONFLICT` (strictly predetermined $P_t$ from lagged $\omega_{t-1}$) | **No.** Even sticky-price FTPL uses forward-looking NK Phillips curves and/or long-term debt (`FTPL-29`, `FTPL-30`) | **Partially unfaithful.** `MMT-26` (MWW §11.8) explicitly states *"firms will forecast their expected costs over some future period"*, i.e., forward-looking cost expectations, not purely mechanical lagged updates; `MMT-07` also allows demand-pull bottlenecks before $Y^*$ | **Unfaithful translation of `MMT-26`** |

## 4. Does Changing Horizon, Pricing, Institutions, or Equilibrium Eliminate the Contradiction?

**Yes—changing ANY of these eliminates the contradiction:**

1. **Changing the time horizon (infinite horizon or dropping $B_T = 0$):** In a finite-horizon economy without artificial debt liquidation at $T=2$ or $T=3$, `B_T` is an endogenous state variable carried forward (as in `MMT_SFC` and our Counterexample 2 in `MECHANISM_DISCOVERY_AUDIT.md`). In an infinite-horizon economy with $r < g$ or a liquidity/convenience yield on government bonds (e.g., Blanchard 2019; Brunnermeier, Merkel & Sannikov 2020), a debt-rollover / service-flow term $M_0 > 0$ enters the valuation equation, breaking the strict $B_0 = \sum Q_t P_t s_t$ overdetermination.
2. **Changing the pricing mechanism:** As Claude himself shows, adding contemporaneous demand-pull (`PRICES_CONFLICT_DEMAND`, $\kappa > 0$) and dropping `TERMINAL_OUTPUT` eliminates the algebraic contradiction (though at the cost of output exceeding capacity when $s_3 < 76$).
3. **Changing debt maturity (institutional arrangement):** Introducing long-term debt (`FTPL-29`) breaks the impact-period overdetermination even when $P_1$ is completely predetermined, because bond prices $Q_1^L$ revalue inherited debt on impact and future prices $P_2$ adjust (corresponding to Lean witness (b)).
4. **Changing the fiscal institution:** Making surpluses respond endogenously to output/income (`TAX_RULE`) or allowing passive future adjustment (witness (d)) eliminates the contradiction immediately—and MMT *requires* endogenous surpluses anyway.
5. **Changing the equilibrium concept:** Dropping perfect foresight (allowing forecast errors or surprise inflation/revaluation between expected and realized surpluses) eliminates the exact deterministic identity across dates.

## 5. Verdict: Genuine Theoretical Incompatibility or Modeling Artifact?

**Verdict:** The 7-assumption theorem is **mathematically sound** and **pedagogically useful**, but it is **neither a new discovery nor a proof of incompatibility between FTPL and MMT as economic schools.**

- What it *genuinely* shows (and verifies cleanly in Lean): in a deterministic, finite-horizon, one-period-debt economy with a fixed nominal interest rate and forced terminal debt retirement ($B_T = 0$), **you cannot simultaneously fix real primary surpluses exogenously at every date AND fix the entire price path independently of fiscal variables.** That is a textbook accounting/closure overdetermination: one equation ($B_0 = \sum Q_t P_t s_t$) cannot be satisfied if every variable inside it is pinned by other equations.
- What it does *not* show: that FTPL and MMT are incompatible in general, or that "how prices are set each period" is the *single* decisive assumption. In reality, MMT already rejects at least **three** of the seven assumptions (`ActiveS1`, `ActiveS2`, and `Terminal`), and even FTPL's sticky-price formulation rejects `PredetP2` and one-period-only debt. The theorem therefore isolates an incompatibility between a **specific, stylized hybrid closure**—not between the two economic schools.
