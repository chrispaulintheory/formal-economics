# Milestone 3: final report in plain language

This report answers the eight questions in §14 of Chris's brief. The other documents in this folder hold the detail, and `verify_all.sh` re-runs every check behind them.

## 1. What did we discover?

1. **Whether the two theories can be combined depends on a single assumption: how prices are set within each period.**
   - **Prices fixed by the wage-price struggle before demand is known.** The fiscal theory's equation (the price level makes government debt worth what its future surpluses back) is then one equation too many. No combined model exists. We found the exact set of seven assumptions that clash, and proved it in Lean: the budget, the end-of-horizon debt condition, fiscal policy that does not adjust at either date, a fixed interest rate, and the two conflict rules. Dropping any one of them restores consistency, and each drop matches a position someone actually holds.
   - **Prices that also respond to current demand.** The two theories then coexist, with a twist: the fiscal equation decides how much *output* the economy produces, while wage-price conflict and demand decide *prices*. The combination respects capacity only when expected surpluses are large enough.
2. **The fiscal theory's price mechanism needs forward-looking households.** This came out of the automated search rather than being looked for. Combined with the backward-looking household spending rules that MMT authors use, the model breaks down whatever pricing rule is chosen. Neither literature states this, as far as our corpus shows. It is a precise statement about our block library, and it needs testing against richer household models.
3. **After a fiscal transfer, both theories predict prices rise at first (unless prices respond to demand only at full capacity). They differ on whether the rise lasts.** The fiscal theory says the price level stays higher for good. The MMT-style stock-flow model says the effect fades.
   - Their near-agreement on the first-period price rise (+5.8% vs +4.8%) is a coincidence of two large, opposite effects.
   - The point of divergence is not one assumption. It is a package: the fiscal rule and the household type have to be swapped together, or the model does not close.
4. **The forecasts.**
   - Wray's December 2022 calls that inflation would fall gradually and slowly were right, but so was the consensus of professional forecasters at the same date.
   - His stagflation call failed at the size the earlier text implied. Unemployment rose 0.6 points, not 1.0.
   - Cochrane's "relatively persistent" call in April 2022 was right and beat the professional forecasters, but a "no change" forecast did just as well.
   - No forecaster earned credit over both benchmarks.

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

## 4. Which mechanisms can coexist, and which cannot?

- **Can coexist:**
  - wage-price conflict with demand-pull pricing;
  - stock-flow spending with a tax rule (the MMT model);
  - fiscal valuation with conflict and demand pricing, *if* expected surpluses are large enough;
  - fiscal valuation with forward-looking households.
- **Cannot coexist:**
  - fiscal valuation with prices fixed by the conflict rule, given a fixed interest rate and the terminal debt condition (proved);
  - fiscal valuation with backward-looking stock-flow households (exact in our library);
  - a requirement that output return to capacity at the horizon together with stock-flow households.
- **Have no point of contact:** a change in workers' wage targets has no channel at all in the fiscal theory, and expected future surpluses have none in the MMT model. These are not contradictions; the theories simply describe different parts of the economy.

## 5. Which explanations are empirically supported, and which remain indistinguishable?

- **Supported, but not uniquely:** the 2023 disinflation path (everyone predicted it) and the 2022–23 persistence (a "no change" forecast also got it).
- **Not supported at the stated size:** stagflation by end-2024.
- **Indistinguishable with current evidence:** what caused 2021–22 inflation. Both causes run through variables nobody observes: expected surpluses, capacity, wage and margin targets. We proved in Lean that a fiscal regime that adjusts and one that does not can produce identical data. So the regime question needs institutional evidence, not more time series.

## 6. Can the methodology discover anything new?

**Yes, modestly, and so far only about models, not about economies.** The enumeration of 112 models rediscovered the joint-model clash without guidance and found the household-type rule that I had not been looking for. That is the FormalGen-style half working: composing and verifying mechanisms. The other half (fitting to data, held-out testing, prospective prediction) has not started, and it is where the real difficulty lies.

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
