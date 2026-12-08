# Empirical Identification & Forecast Scoring — Independent Audit

**Reviewer:** Astra (Independent Scientific & Technical Review)  
**Date:** 8 December 2026  
**Scope:** Audit of [EMPIRICAL_DISCRIMINATION.md](file:///Volumes/projects/formal_economics/research/milestone-2/EMPIRICAL_DISCRIMINATION.md), empirical claims in `claims/*.yaml`, and causal/econometric claims in [FORMALIZATION_STRATEGY.md](file:///Volumes/projects/formal_economics/research/milestone-2/FORMALIZATION_STRATEGY.md) §3 against primary sources and Kirkby's `NonIdentification.lean`.

---

## 1. Executive Verdict on Empirical Distinguishability

**Can the proposed tests (`E1–E6`) distinguish FTPL from MMT on the 2021–23 US episode?**  
**No.** None of the six proposed empirical designs (`E1–E6`) cleanly separates FTPL from MMT—either in principle or on 2021–23 data. Claude appropriately recognizes severe identification barriers for `E4` (expected fiscal backing) and `E5` (active vs passive regime), and properly refuses to run post-hoc forecast scoring without pre-committed definitions (§4). However, Claude **overstates** the discriminating power of `E1 + E2` (*"the cheapest and most decisive next step"*) and `E3` (*impact price closure*), understates the structural unfalsifiability introduced by **time-varying discount rates** in `E4`, and proposes an endogenous, post-treatment-confounded regression design in `E6`.

---

## 2. What Is Methodologically Sound in `EMPIRICAL_DISCRIMINATION.md`

1. **Tripartite epistemic separation (§1):** Keeping **Forecasting** (real-time data vintages, pre-specified loss), **Causal Identification** (exogenous variation + structural invariance), and **Retrospective Fit** (worthless when an unobservable is inferred as a residual) strictly separate is scientifically sound.
2. **Non-identification of active vs passive fiscal/monetary regimes from equilibrium time series (`E5`):** Claude's diagnosis—grounded in `FTPL-05`, `FTPL-06`, `FTPL-13`, Cochrane Book Ch. 22, and Kirkby's `NonIdentification.reverse_engineer_leeper` (verified at [NonIdentification.lean](file:///Volumes/projects/formal_economics/research/milestone-2/sources/open/kirkby/NonIdentification.lean#L277))—is mathematically accurate: equilibrium paths alone cannot identify off-equilibrium reaction parameters `(φ, γ)` without restrictions on structural shocks or off-equilibrium institutional evidence.
3. **Pre-commitment rule for forecast scoring (§4):** Insisting that `"without inflation"` (`MMT-18`) and `"stagflation"` (`OP 70`) be operationalized *before* pulling outcome data (and scored on real-time ALFRED first-release vintages) prevents hindsight bias.

---

## 3. Design-by-Design Identification Audit (`E1–E6`)

### Design E1 + E2 — Ex Ante MMT Check Forecast (`MMT-17`, `MMT-18`) — Finding EI-1 [High]

- **Claude's claim:** Testing household MPC out of the 2021 checks (`E1`, using payment-timing variation) plus supply recovery (`E2`) is *"the cheapest and most decisive next step"* (`EMPIRICAL_DISCRIMINATION.md` L58).
- **Why this fails to discriminate (3 identification flaws):**
  1. **Partial-equilibrium micro MPC ≠ general-equilibrium inflation test:** Payment-timing variation across households (e.g., direct deposit vs paper check timing) identifies the *short-run partial-equilibrium marginal propensity to spend* over a few weeks, holding aggregate demand, supply constraints, asset prices, and interest rates fixed. Even a low month-1 MPC (`~29%`, `MMT-17`) leaves `~71%` in household bank deposits/debt paydowns—which under **both** FTPL (excess nominal wealth/liquidity rebalancing across quarters) and standard Keynesian/MMT pent-up-demand accounts can still drive sustained spending in 2021–22. Moreover, `29%` of `$1.4T+` in checks (`~$400B`+ direct consumption) stacked onto `$3T` CARES savings, expanded UI, and state/local aid (`$350B + $170B`) can still hit sectoral bottlenecks.
  2. **Circular / unquantified estimand in `E2` (`"rebounded sufficiently"`):** `MMT-18` asserts *"production around the world has rebounded sufficiently"*. Measuring whether global production was *sufficient* without specifying the **composition** of demand (OP 70 itself notes consumers shifted sharply from services to durable goods!) leaves "sufficiently" undefined. Aggregate industrial production can sit below pre-COVID trend while durable-goods capacity is exhausted—making `E2` degenerate into looking at goods prices/delivery times (`"Compatible with both"` in L56).
  3. **Multi-treatment confounding:** The March 2021 American Rescue Plan (`~$1.9T`) bundled checks with `$400/wk` UI extensions, Child Tax Credit, and `$520B` state/local aid (`levy_op65.raw.txt` L43–62), arriving alongside `$900B` Dec 2020 relief and vaccine reopening. Isolating the checks' share does not test whether the *total* fiscal package caused the 2021–22 inflation.

### Design E3 — Impact Price Closure (`CMP-01 D4`) — Finding EI-2 [High]

- **Claude's claim:** A nominal spending impulse across sectors with different pre-existing slack tests `FlexValuation` (base FTPL: *"the price response does not depend on sector slack. Output is fixed, so the aggregate jump appears everywhere"*) against `FixedMarkupBelowCapacity` (MMT: prices respond mainly where slack is low).
- **Why this fails to discriminate (3 structural flaws):**
  1. **Straw-man specification of flexible-price general equilibrium:** Only a **one-good** model predicts a uniform jump across all goods. In a multi-sector flexible-price model, a transfer shifts relative demands (e.g. toward goods) and raises prices more in sectors with inelastic short-run supply ("low slack") and less in elastic sectors—matching the very cross-sector pattern attributed to MMT!
  2. **Observational equivalence with sticky-price FTPL:** As Claude concedes in L69 (*Caveat*), Cochrane's sticky-price FTPL (`JEP §6`, `Book Ch. 5/17`, `Hoover §3`) uses a New Keynesian Phillips Curve where output absorbs demand when prices are sticky and slack varies across sectors. Worse, MWW's "catalogue" mark-up pricing (`§11.8`, PDF p. 238) *is* a sticky-price mechanism. Thus `E3` cannot separate sticky-price FTPL from MMT.
  3. **Sectoral supply-shock confounding:** As Astra noted in M1 (`ANATOMY_OF_ECONOMIC_DISAGREEMENT.md` L50), pandemic shutdowns, semiconductor shortages, and shipping bottlenecks hit the exact same sectors (autos, durable goods) that saw stimulus-driven demand surges.

### Design E4 — Expected Fiscal Backing (`C-FTPL-EP P2`) — Finding EI-3 [High]

- **What Claude rightly sees:** Expected PV of primary surpluses is unobservable; inferring it from `P` (`Residual.residual_backing_always_fits`) is circular; CBO forecasts ≠ private expectations; political statements require pre-registered coding; TIPS/nominal spreads mix in discount rates and risk premia (`Identifiability: Weak`).
- **Additional structural obstacle from Cochrane's own texts (omitted in `E4`):**
  - In [cochrane_ftpl_book_2023.raw.txt](file:///Volumes/projects/formal_economics/research/milestone-2/sources/open/cochrane_ftpl_book_2023.raw.txt) §22.5 (printed pp. 509–510) and Appendix 2 §A2.1.3 (pp. 607–608), Cochrane explains that (i) surplus processes can be **non-invertible** (`ARMA(1,1)` roots inside the unit circle), so backward-looking surplus projections miss private expectations, and (ii) **discount-rate variation** (`r` / stochastic discount factor `m`) absorbs most valuation variation (`FTPL-15, 16`: *"Discount rates... account for most/much inflation variation"*).
  - **Consequence:** Even if an independent proxy showed *rising* or *unchanged* expected primary surpluses in 2021, FTPL can attribute the price surge to a **rise in the discount rate on government debt** (just as Cochrane attributes 2008–2020 low inflation with huge deficits to *falling* real discount rates!). Without an independently identified structural model of the stochastic discount factor `m` *and* private surplus expectations, `E4` cannot refute FTPL even with an external surplus proxy.

### Design E5 — Active vs Passive Regime (`C-FTPL-GEN P4`) — Finding EI-4 [Low / Sound, Needs Operational Coding Protocol]

- **Assessment:** Correctly classified as **unidentifiable from equilibrium time series** (`reverse_engineer_leeper`, `FTPL-06`, `FTPL-13`). Recommending institutional, statutory, and narrative evidence (`E5` L90) is sound.
- **Minor gap:** `E5` gives no operational coding criteria for what institutional evidence establishes an "active" vs "passive" US regime in 2020–21 (e.g., how to distinguish a one-time crisis debt non-repayment expectation from a regime switch, or how to test whether Congress *would* have raised taxes off-equilibrium had deflation occurred).

### Design E6 — Supply Shocks and Aggregate Inflation — Finding EI-5 [Medium]

- **Claude's proposal:** Regress sector prices and wages on measured input-cost shocks (energy, shipping, semiconductors), *"conditioning on sector demand"* (`L95`).
- **Identification flaw:** Global input prices (oil, ocean freight, semiconductors) are **endogenously driven by global aggregate demand** (including the `$5T` US fiscal packages shifting demand toward goods). Furthermore, *"conditioning on sector demand"* when testing whether fiscal stimulus drove inflation conditions on a **post-treatment mediator / collider**, introducing severe bias (as Astra explicitly warned in [ANATOMY_OF_ECONOMIC_DISAGREEMENT.md](file:///Volumes/projects/formal_economics/research/reviews/milestone-1/ANATOMY_OF_ECONOMIC_DISAGREEMENT.md) L51).

---

## 4. Audit of Forecast Scoring (§4) and Methods References (`FORMALIZATION_STRATEGY.md` §3)

1. **Forecast scoring table (§4):**
   - `MMT-18` (17 Feb 2021): Correctly flagged as lacking magnitude and horizon and needing pre-specified definition of `"without inflation"`—and as shown in [PRIMARY_SOURCE_VERIFICATION.md](file:///Volumes/projects/formal_economics/research/reviews/milestone-2/PRIMARY_SOURCE_VERIFICATION.md) Finding PS-5, MMT's shift between `"continuous rise"`, `"accelerating"`, and monthly CPI makes pre-commitment essential.
   - `FTPL-17/18` (27 Apr 2021): Correctly marked non-scoreable (`"But will it boil?"`). Note, however, that March 2021 CPI (`2.6%`) and `8.3%` Q1 Atlanta Fed GDPNow were already cited in the essay, making it *less* ex ante than `MMT-18` (as Claude rightly notes).
   - `MMT-21` & Wray's stagflation forecast (6 Dec 2022): Genuinely scoreable in principle against 2023–24 ALFRED real-time vintages once `"gradually fall"`, `"not accelerating"`, and `"stagflation"` are fixed pre-look. (Note: `"not accelerating"` is ambiguous between 12-month CPI rate falling vs positive monthly CPI; must be fixed beforehand.)
2. **Causal / econometric methods (`FORMALIZATION_STRATEGY.md` §3):**
   - Claude honestly discloses that the 11 methods references were cited from general knowledge without re-reading.
   - **Substantive gap:** Claiming **Structural Causal Models** (Pearl 2009; Peters, Janzing & Schölkopf 2017) *"as a vocabulary"* overstates alignment: `claims/*.yaml` contain informal node-edge lists that allow cycles (`C-MMT-GEN`), omit structural equations and exogenous disturbances, and cannot represent equilibrium simultaneity (`B/P = S(P)`) or forward-looking expectations (`E_t P_{t+1}`), where standard static DAG `do`-calculus breaks down without dynamic time-indexing or equilibrium SCM extensions (e.g., Bongers et al. / simultaneous causal models).

---

## 5. Summary Separation

- **Verified:** All 6 designs `E1–E6` are unexecuted proposals; `E5` matches Kirkby's `reverse_engineer_leeper` (`NonIdentification.lean` L277) and Cochrane Ch. 22; Cochrane's Book §22.5 and Appendix 2 §A2.1.3 confirm both non-invertibility and discount-rate absorption of valuation discrepancies; `E1`, `E3`, `E6` contain the stated micro-to-macro, 1-good, and post-treatment conditioning flaws.
- **Interpretations:** That `E1 + E2` is *not* decisive for comparing FTPL vs MMT (it only audits two premises of one 2021 op-ed under heavy multi-policy confounding), and that none of `E1–E6` currently yields an identifying test between FTPL and MMT on 2021–23 data.
- **Unresolved questions:** What empirical literature already estimates on 2021 EIP MPCs and sector bottlenecks; whether pre-registered scoring of `MMT-21` and Wray's stagflation forecast against 2023–24 ALFRED vintages distinguishes anything beyond basic Phillips-curve dynamics; whether cross-country variation (with matched supply shocks and distinct fiscal/monetary institutions) offers better identification than single-episode US time series.
