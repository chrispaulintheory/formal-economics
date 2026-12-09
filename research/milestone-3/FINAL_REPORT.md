# Milestone 3: final report in plain language

This report answers the eight questions in §14 of Chris's brief. The other documents in this folder hold the detail, and `verify_all.sh` re-runs every check behind them.

## 1. What did we discover? *(Revised after Milestone 3 independent review)*

1. **In a stylized finite-horizon, one-period-debt hybrid closure, combining exogenous active surpluses with strictly predetermined prices over-determines the system—but this is NOT a general incompatibility between FTPL and MMT as economic schools.**
   - **Stylized predetermined-price hybrid (`JOINT_PREDET`).** When real surpluses are fixed exogenously at every date, debt is liquidated at the terminal date ($B_T = 0$), interest rates are pegged, and prices are purely backward-looking (`PRICES_CONFLICT`), the valuation equation is one equation too many. **Lean** proves this for a **2-period scalar core** (7 scalar equations in 6 unknowns: `Budget1, Terminal, ActiveS1, ActiveS2, Peg, PredetP1, PredetP2`), while **Python** finds a **7-block MUS** for the 3-period model containing **14 scalar equations in 13 unknowns** (`BUDGET`, `TERMINAL`, `FISCAL_ACTIVE_EARLY`, `FISCAL_ACTIVE_LATE`, `PEG`, `PRICES_CONFLICT`, `WAGES_CONFLICT`). Matching cardinality (`7`) is a granularity-dependent coincidence of block grouping vs. scalar dates.
   - **Why this does not prove school-level incompatibility:** Neither school accepts all seven assumptions. MMT explicitly rejects at least three (`ActiveS1`, `ActiveS2`—MMT models endogenous surpluses via `TAX_RULE`—and `Terminal` $B_T = 0$); `PRICES_CONFLICT` is an unfaithful purely backward-looking simplification of `MMT-26` (MWW §11.8 explicitly describes firms forecasting expected future costs); and sticky-price FTPL (`FTPL-29`, `FTPL-30`) rejects `PredetP2` and relies on long-term debt maturity revaluation and forward-looking New Keynesian pricing. Changing horizon (dropping $B_T = 0$ or allowing $r < g$ / convenience yield), debt maturity, fiscal rules, pricing, or deterministic perfect foresight eliminates the contradiction.
   - **Prices that also respond to current demand (`JOINT_DEMAND_OPEN`).** Once `TERMINAL_OUTPUT` ($Y_3 = Y^*$) is dropped and prices respond to demand ($\kappa > 0$), the stylized hybrid closes, with fiscal valuation pinning output and conflict plus demand pinning prices—within capacity only when expected surpluses are large enough.
2. **RETRACTED CLAIM — "FTPL requires forward-looking households" was a finite-horizon equation-counting artifact.**
   - The earlier claim that automated search discovered *"FTPL's price mechanism needs forward-looking households"* is **retracted**. In `discovery/enumerate_closures.py`, `CONSFN` contributes **3 equations** ($t=1,2,3$) while `EULER` contributes **2** ($t=1,2$), and `active_all` bundles `TERMINAL` ($B_3 = 0$), creating **20 equations in 19 unknowns**. Fifty-two of the 56 "overdetermined" models in the 112-model enumeration are simply 20- or 21-equation systems in 19 unknowns; even non-active `tax_rule_terminal + sfc` triggers the exact same overdetermination (Rule 5).
   - Three machine-verified regression tests (`tests/test_m3_revisions.py`, reproducing Gemini's counterexamples) confirm that active FTPL closes uniquely with: (i) backward-looking SFC households using consistent terminal wealth liquidation (`CONSFN_T12` + `TERMINAL`), (ii) full 3-period `CONSFN` without artificial $B_3 = 0$ (Patinkin real-balance FTPL), and (iii) 50% hand-to-mouth TANK households paired with 50% bond-pricing intermediaries (distinguishing forward-looking asset valuation from forward-looking household consumption).
3. **After a fiscal transfer, both stylized models predict prices rise at first (unless $\kappa = 0$). They differ on whether the rise lasts.** The fiscal theory says the price level stays higher for good. The MMT-style stock-flow model says the effect fades.
   - Their near-agreement on the first-period price rise (+5.8% vs +4.8%) is a coincidence of two large, opposite effects.
   - In the 3-period block library, swapping `FISCAL_ACTIVE + TERMINAL` and `EULER` separately creates temporary equation-count mismatches (`20` vs `19` or `18` vs `19`), so the closure pair had to be swapped together.
4. **The forecasts (corrected for SPF vintage alignment and F3 definition sensitivity).**
   - Wray's December 2022 calls that inflation would fall gradually and slowly (`F1`, `F2`) were right, but so was the consensus of professional forecasters (`SPF 2022Q4`) at the same date.
   - Wray's stagflation call (`F3`) is **definition-dependent** per `PREREGISTRATION.md`: it **fails** at the `+1.0 pp` / Volcker-scale threshold implied by `MMT-36` (`F3-a`, `F3-d`, and by end-2023 `F3-c`), while **passing** at the looser `+0.5 pp` threshold with CPI `> 2%` through Dec 2024 (`F3-b`; unemployment peaked at `+0.6 pp`, `3.7% → 4.3%` first release, `3.6% → 4.2%` latest vintage). Even under `F3-b`, `SPF 2022Q4` already projected `+0.73 pp`, so Wray earns zero comparative credit. Moreover, `MMT-36` blamed Fed tightening (Volcker analogy), so `F3` does **not** falsify `M-CONFLICT`.
   - Cochrane's "relatively persistent" call in April 2022 (`F5`) passed all cells, **but did NOT beat the information-matched SPF benchmark.** The earlier claim of a win over SPF relied on a vintage mismatch (`SPF 2022Q1`, submitted Feb 2022 before the Ukraine invasion and March 2022 CPI of 8.54%). Against the information-matched **`SPF 2022Q2`** (May 2022; implied 4Q CPI `4.61% > 4.27%`), SPF passes `F5-a` too, and a random walk passes all three cells.
   - **Zero forecasters earned comparative credit over even a single aligned benchmark.**

## 2. Which prior beliefs were wrong?

- **My Milestone 2 belief that the theories mostly answer different questions** (type 8, "different aspects") was too generous. Gemini's review showed the encoding was lopsided. Once both are encoded the same way, they compete on the same question more often than I said: what caused the 2021–22 inflation, and how large each cause was.
- **"Conditionally compatible" was asserted, not shown.** It turns out to be right, but only under conditions I had not identified. The real condition is the price-setting rule, not "FTPL is the trigger and MMT is the propagation".
- **The "flexible prices vs mark-up" clash (Milestone 2's D4) was the wrong place to look.** The real clash also needs fiscal policy that never adjusts, a fixed interest rate and a terminal debt condition.
- **"An ambiguity, not an equivocation"** (about MMT's several meanings of "inflation") was wrong. The choice of meaning decides whether MMT forecasts can be scored at all. One author's definition of "transitory" ("as long as the special circumstances are present") makes the claim impossible to refute.
- **Milestone 2's natural-number Lean proofs were partly artefacts of integer division.** They have been replaced with exact rational arithmetic.

## 3. Which disagreements are semantic, mathematical or causal?

| Disagreement | Kind | Status |
|---|---|---|
| What "inflation" means (any rise, continuous rise, accelerating, persistent) | **Semantic** | Resolved by naming the sense, but the *substantive* overlap remains: the fiscal theory with long-term debt also predicts multi-period inflation |
| What "supply shock" means (relative prices vs capacity shortfall) | **Semantic**, partly substantive | Whether a relative-price shock spreads to other prices is still open |
| Do taxes give money its value? | **Semantic plus institutional** | Sufficient for Cochrane, foundational for MMT; not a shared premise |
| Who sets the price level: fiscal valuation, or the wage-price conflict? | **Mathematical** (rival closures of the same variable) | Proved: they clash when prices are predetermined, and coexist when prices respond to demand |
| Does the budget identity "cause" prices? | **Causal** | Neither side's identity carries a direction; policy and behavioural rules do (computed as causal orderings) |
| How much of 2021–22 inflation came from fiscal transfers versus supply? | **Causal plus empirical** | Open. Not resolvable with the forecasts available |
| What policy should have been done | **Normative** | Not resolvable by evidence alone |

## 4. Which mechanisms can coexist, and which cannot? *(Revised)*

- **Can coexist:**
  - wage-price conflict with demand-pull pricing;
  - stock-flow spending with a tax rule (the MMT model);
  - active fiscal valuation with backward-looking stock-flow households (when terminal boundaries are not double-counted: either `CONSFN_T12 + TERMINAL` or 3-period `CONSFN` without $B_3 = 0$, verified in `tests/test_m3_revisions.py`);
  - active fiscal valuation with 50% hand-to-mouth TANK households + bond-pricing intermediaries;
  - fiscal valuation with conflict and demand pricing, *if* expected surpluses are large enough and `TERMINAL_OUTPUT` is dropped.
- **Cannot coexist (in the specific 3-period one-debt deterministic closure):**
  - active exogenous surpluses at all dates + `TERMINAL` ($B_3 = 0$) + fixed interest rate + strictly predetermined backward-looking prices (`JOINT_PREDET`, 14 equations in 13 unknowns; Lean 2-period scalar core has 7 equations in 6 unknowns). Note: neither school accepts all of these assumptions simultaneously;
  - any combination that double-counts the terminal boundary (e.g., 3-date `CONSFN` + `TERMINAL` or `TERMINAL_OUTPUT` = 20 equations in 19 unknowns—a finite-horizon modeling artifact, not an economic law).
- **Have no point of contact:** a change in workers' wage targets has no channel at all in the stylized FTPL model, and expected future surpluses have none in `MMT_SFC`. These are not contradictions; the models simply describe different parts of the economy.

## 5. Which explanations are empirically supported, and which remain indistinguishable?

- **Supported, but not uniquely:** the 2023 disinflation path (consensus `SPF 2022Q4` predicted it) and the 2022–23 persistence (both information-matched `SPF 2022Q2` and a random walk also passed).
- **Definition-dependent (not supported at the Volcker-like `+1.0 pp` scale):** Wray's stagflation call (`F3-a`/`F3-d` fail, `F3-b` passes at `+0.5 pp`, peak `+0.6 pp`; `SPF 2022Q4` already projected `+0.73 pp`).
- **Indistinguishable with current evidence:** what caused 2021–22 inflation. Both causes run through variables nobody observes: expected surpluses, capacity, wage and margin targets. We proved in Lean that a fiscal regime that adjusts and one that does not can produce identical data.

## 6. Can the methodology discover anything new? *(Revised)*

**Not yet about economies—and the Milestone 3 enumeration only audited a fixed finite-horizon block library.** The enumeration of 112 models rediscovered the `JOINT_PREDET` clash and passive-fiscal indeterminacy, but its headline "new rule" (`active_all + sfc`) turned out to be a finite-horizon equation-counting artifact (`20` equations in `19` unknowns). Genuine scientific discovery requires moving to empirical estimation, held-out out-of-sample testing, and falsifiable cross-country evaluation (Milestone 4).

## 7. What prevents a predictive framework?

1. **The decisive variables are not observed.** Expected surpluses, capacity and conflict targets are all latent. Anything inferred from prices will "fit" prices.
2. **Results depend on the policy regime, and the regime cannot be read from equilibrium data.**
3. **There are too few independent episodes.** One pandemic, a handful of dated forecasts.
4. **Forecasts are rarely stated precisely.** Several key statements could not be scored, and one was redefined until it could not fail.
5. **There are tool limits.** The exact solver is slow beyond about 20 unknowns, and the logic tools cannot tell a valid argument from a well-supported one (control failures C6 and C7).

## 8. What should the next milestone do?

1. **Blind controls written by the reviewer**, under the sealed protocol, to test the debugger honestly.
2. **Test the household-type rule.** Add mixed households (some forward-looking, some spending out of current income) and long-term debt. Then find where the clash disappears.
3. **Join logic and evidence.** Every model verdict should carry the evidence status of each assumption, so that "consistent" is never mistaken for "supported".
4. **Register prospective forecasts now** from the surviving models, especially the persistence of price effects after fiscal transfers, to score in 2027–28.
5. **Code fiscal regimes from institutions,** with two independent coders, since the data cannot settle it.
6. **Type the block interfaces** so that inconsistent combinations are rejected before any algebra, and move simulation of larger models to a numerical stock-flow or DSGE toolkit.

---

*Things I did not do, so nobody assumes otherwise:*
- I did not push to GitHub.
- I did not install z3, statsmodels or Mathlib.
- I did not modify the review documents or `MonetaryObligations.lean`.
- I did not commit any copyrighted source text.
