# MMT–FTPL disagreement map: inflation

**Status:** Milestone 2 substantive comparison, 8 December 2026. Written by the primary researcher (Claude). It has not been independently validated; Astra's review is pending.
**Inputs:** the verbatim corpus ([INFLATION_PRIMARY_SOURCE_CORPUS.md](INFLATION_PRIMARY_SOURCE_CORPUS.md)), six claim records, two comparison records and three controls in [`claims/`](claims/), and the experimental Lean module `lean/FormalEconomics/Experimental/Disagreement.lean`.
**Quotation ids** (FTPL-nn, MMT-nn) refer to `corpus_quotes.yaml`. Every quotation is machine-checked.

## 0. Findings in brief

1. **The two schools mostly do not answer the same question.** FTPL, in the selected sources, explains what determines the equilibrium **level** of prices. MMT explains what starts and sustains a **continuing rise** in prices, and MWW explicitly define a once-off rise as *not* inflation (MMT-01). Their episode explanations also target different objects: Cochrane the 2021 onset, Wray the continuing pressure of late 2022. Much of the apparent conflict is type 8, not type 9.
2. **Language accounts for some of the disagreement, but not all of it.** Three terms carry real differences of meaning: "inflation", "supply shock", and the role of "taxes". Once the senses are labelled, two disagreements dissolve completely: whether a level jump "is inflation", and whether a "supply shock" can raise aggregate inflation (Cochrane's own qualification FTPL-21 allows the channel MMT uses). The control comparisons show that the method separates such cases from genuine conflict.
3. **Several differences survive relabelling and are substantive:**
   - (a) **Ontology.** Productive capacity is a constant endowment in the FTPL base model and the central state variable in MMT.
   - (b) **Price-adjustment closure.** Flexible prices versus mark-up pricing below capacity. Applied to the same impact period, these are formally incompatible (Lean `Controls.Closures`).
   - (c) **What anchors the value of money.** Expected present value of surpluses versus "what must be done to obtain it" under a Job Guarantee. The second is out of scope for the US in 2021–23 by its own scope condition.
   - (d) **Off-equilibrium fiscal behaviour**, which FTPL needs and MMT does not address.
4. **Both schools read an identity in causal language, and both rescue the causal direction with behavioural premises.** B/P = S needs an active fiscal rule (Cochrane himself says so: FTPL-05). Nominal spending ≡ P·Y needs mark-up pricing and a capacity limit (MMT-03 with MMT-06 and MMT-07). Under equal scrutiny, neither is "just an equation", and neither causal direction is established by its equation.
5. **Shared foundations are larger than the labels suggest:**
   - a tax-driven account of why fiat money is accepted (FTPL-08, MMT-08);
   - a consolidated government boundary;
   - the sectoral and budget identities;
   - an "excess spending bids up prices" transmission stage (FTPL-07, MMT-12);
   - and each side's own admission that its data underidentify the initiating cause (FTPL-06, MMT-05).
6. **Verdicts.** General theories: **conditionally compatible**, as different stages of a possible common process. They are **incompatible** where both closures are applied to the same impact period. Episode explanations: **insufficiently specified to compare**, because they have different explananda and dates, and the decisive unobservables (expected repayment, counterfactual supply) are unmeasured. These verdicts are mine and need independent challenge.

## 1. Method used

Each comparison went through the same steps, in this order. The order matters: later steps are not attempted until earlier ones are settled.

1. **Question alignment.** Same explanandum (index, sense of "inflation", period, jurisdiction)? Same `question_type` (§2)? If not, flag type 8 before anything else.
2. **Sense labelling.** Replace each contested term with a labelled sense (§3). Re-read each disagreement. Those that vanish are type 1 or type 2.
3. **Premise decomposition.** Role and status for every premise (ECONOMIC_CLAIM_SCHEMA.md). Locate each disagreement at a premise: identity, equilibrium condition, rule, behaviour, boundary, causal claim, empirical claim or normative judgment.
4. **Formal check where it decides something.** Lean, for equivalence, incompatibility, satisfiability and residual-inference results (FORMALIZATION_STRATEGY.md).
5. **Mechanism staging.** Map each mechanism to trigger, transmission, absorption and propagation, and ask whether the mechanisms compete for the same stage (§6).
6. **Empirical discrimination.** Only for disagreements that survive steps 1–5 (EMPIRICAL_DISCRIMINATION.md).

All 13 outcome types in Chris's brief remain possible at every step. The method gives no default verdict, and "insufficiently specified" is a permitted result.

## 2. What does "primarily explains" mean, and do the schools answer the same question?

| Sense of "primarily" | FTPL sources | MMT sources |
|---|---|---|
| Initiating cause | Episode: fiscal transfer without expected repayment (FTPL-19, FTPL-10 to 12) | General: excess nominal demand, cost shocks (MMT-02, MMT-04). Episode (retro): supply side (MMT-19) |
| Necessary condition | Unexpected inflation requires a change in backing or discount rates. This is stated as an identity (FTPL-14), so it is necessary *by construction*, not as an empirical fact. | Persistent cost-push inflation needs sustaining demand (MMT-05) |
| Largest quantitative contribution | "Discount rates … account for most" (2020) and then "much" (2021) of inflation variation, post-war average (FTPL-15, 16) | Oil, food and shelter in all US high-inflation periods since 1970 (OP 70, not quantified) |
| Mechanism through which prices change | Attempted spending of excess bond wealth (FTPL-07) | Bidding for scarce real resources (MMT-12); mark-ups and wage claims (MMT-04, 06) |
| Variable determining an equilibrium | Valuation equation plus active fiscal rule (FTPL-01, 05) | Price level via mark-up (MMT-06). Value of currency via the JG wage (MMT-09, conditional on a JG existing) |
| Greatest predictive power | Not claimed. The author says tests "are pointless" in the observational-equivalence context (JEP §7). | Not claimed in the sources read |
| Factor policy can most effectively influence | Joint fiscal, monetary and microeconomic reform (FTPL-23, Hoover abstract) | Targeted spending and taxes that free real resources (MMT-12, MMT-13, MMT-20) |

**Result.** The general claims answer different questions. FTPL's core answers *equilibrium determinant*. MMT's core answers *initiating cause*, *transmission* and *policy lever*. Neither side claims *predictive power* in these sources. Where the same sense appears on both sides (initiating cause for the episode), the explananda differ: onset in 2021 versus continuing pressure in 2022. **Conflict between their answers must therefore be established row by row. It cannot be read off the school labels.**

## 3. Semantic ambiguity: term senses and mappings

Each sense is labelled. The mapping column says how two senses relate. I do not merge any sense into a universal definition.

| Term | FTPL sense (source) | MMT sense (source) | Explicitly defined? | Mapping | Type |
|---|---|---|---|---|---|
| **inflation** | `inflation.period_change`: any period rise in P. A one-time jump is one period of inflation (JEP, book) | `inflation.continuous_rise`: "the price level has to be rising for a number of time periods. A once-off price rise is not an inflationary episode" (MMT-01, MMT-10) | MMT: yes, explicitly. FTPL: by usage and formula. | `continuous_rise` ⇒ `period_change`; not conversely (Lean `continuous_implies_some`, `same_word_different_truth`) | 1 |
| **price level** | "dollars needed to buy a basket of goods" (book p. 4) | Set by mark-up on unit costs below capacity (MMT-06). Measured by CPI and PCE (Kelton). | Both | Same referent (the index). Different theories of what sets it. | none at the term level |
| **money / value of money** | Valued "because the government accepts money for tax payments" (FTPL-08). Level set by PV of surpluses. | "taxes drive money" (MMT-08). Value set by "what must be done to obtain it", the JG wage (MMT-09). | Both | **Shared** acceptance mechanism. **Different** level anchors. | 2 (acceptance), 6 (anchor) |
| **debt / government liabilities** | Nominal debt in private hands, consolidated with the central bank. Reserves included (FTPL-03, FTPL-11 table). | Reserves and currency are "the government's IOU" (MWW). Debt as financial assets of the non-government sector. | Both | Same perimeter (consolidated). FTPL treats debt as a residual claim on surpluses ("like stock"). MMT treats it as net financial assets. Different **conceptual role** for the same quantity. | 3 |
| **fiscal backing / surplus** | `surplus.real_primary`, expected present value (FTPL-09) | Kelton: deficits too small or too large relative to the economy. No "backing" concept. | FTPL: yes | No MMT counterpart. "Backing" is an FTPL theoretical entity, not observable. | 3 |
| **taxes (role in inflation)** | Future taxes **back** debt and so support its value (FTPL-08, FTPL-09) | Current taxes **withdraw** spending power to free real resources (MMT-12) | Both, by usage | Different timing (expected future versus current) and different causal role. Both can hold at once. | 1, 7 |
| **aggregate demand** | "always the mirror image of demand for government debt" (book p. 27) | "aggregate demand is always equal to GDP or PY" (MMT-03) | Both | Different definitions of one term. Both definitions are identities, so both are always true. They are not equivalent quantities: one is a mirror of debt demand, the other is nominal spending on output. | 1 |
| **spending** | Household attempt to buy goods with excess bond wealth (FTPL-07) | Nominal spending by any sector, including government (MMT-11) | By usage | Overlapping | 2 (partial) |
| **productive capacity / supply** | Constant endowment in the base model (FTPL-02). Absent as a variable. | `capacity.real_output_at_full_employment`, Y\*, with sector bottlenecks (MMT-06, 07) | MMT: yes | No mapping in the base FTPL model. Cochrane's sticky-price extensions add an output response but not a capacity concept in the sources read. | 3 |
| **supply shock** | `supply_shock.relative_price_change` (FTPL-20), with the qualification that it can enter aggregate inflation through stickiness (FTPL-21) | `supply_shock.capacity_and_input_shortfall`: shutdowns, supply chains, energy, food, shelter (MMT-19) | Both by usage, neither formally | The MMT sense covers economy-wide capacity loss plus its propagation through conflict (MMT-04, 05). Cochrane's rebuttal addresses the first sense only. **Once senses are labelled, the "supply shocks cannot cause inflation" exchange is largely verbal.** | 1 |
| **expectations** | Expected PV of surpluses, rational, forward-looking (FTPL-09). Inflation expectations matter (FTPL-17). | Kelton reports central banks' expectations-management view without endorsing it. MWW treats expectations within the Phillips curve. | Partly | FTPL uses expectations of **fiscal** variables. The MMT sources use expectations of **inflation** (where at all). Different objects. | 3 |
| **equilibrium** | Market-clearing plus optimality plus policy rules (FTPL-04) | Rarely used. MWW refers to normal capacity and mark-up equilibrium. | FTPL: yes | Different standards of explanation (§4.6) | 3 |
| **solvency** | Not used in the selected passages | Not used in the selected passages | — | Out of corpus scope. Not analysed. | — |
| **purchasing power** | Implicit (1/P) | Kelton: inflation means "a widespread loss of purchasing power" if prices outpace incomes | Kelton by usage | Kelton relates it to incomes, so it is a distributional concept. FTPL's 1/P is not. | 1 |

**Meaning changes inside an argument.** I found one candidate. Kelton defines inflation as a continuous rise (MMT-10), and four paragraphs later refers to indices that record month-to-month changes. I record this as an ambiguity, not an equivocation, because the argument does not depend on the switch. I found no FTPL passage in the corpus where a term changes meaning within an argument. Absence in a small corpus is weak evidence.

## 4. The role of language (Chris's addition 3)

The hypothesis under test: *competing explanations originate in how economists conceptualise and describe reality before they write mathematics.* For each of the seven patterns Chris listed, I record what the corpus shows.

### 4.1 Identical words, different phenomena

**Found, and consequential.** The terms are "inflation" (level versus process), "supply shock" (relative price versus capacity loss), "aggregate demand" (two different identities) and "taxes" (future backing versus current withdrawal). In each case relabelling **removes** a surface disagreement:
- whether a fiscal level jump "is inflation";
- whether "supply shocks" can cause aggregate inflation;
- whether "taxes control inflation".

Control CTRL-B confirms that the method detects this pattern.

### 4.2 Different words, equivalent phenomena

**Found.** The examples:
- "money is valued because the government accepts money for tax payments" (FTPL-08) and "taxes drive money" (MMT-08);
- "people try to get rid of government bonds … bidding up their prices" (FTPL-07) and "That bidding process pushes prices higher" (MMT-12), both as mechanism stages;
- the sectoral-balance identity in two wordings (CTRL-A, proved equivalent in Lean);
- higher interest costs inflationary without a fiscal offset: FTPL-23 ("If it does not do so, even higher inflation must result") and MMT-15 ("rising interest income can serve as a potential form of fiscal stimulus"). This is the same direction of effect reached by different mechanisms, so it is equivalent at the level of prediction, not of mechanism.

### 4.3 Abstract concepts treated as concrete causal mechanisms

**Found on both sides:**
- **FTPL:** "the present value of surpluses" and "fiscal backing" are expectations of a discounted infinite sum. FTPL-10 to 12 treat a fall in expected repayment as the cause of the 2021 surge without measuring it, and the author labels it "speculation".
- **MMT:** "the economy's internal speed limit" and full-employment capacity Y\* are abstractions with no direct measurement. MWW's own reverse-L supply curve is described as a simplification (MMT-07). C-MMT-RETRO treats "supply has not [recovered]" as an established fact. That is an empirical claim about an aggregate that needs measurement.

### 4.4 Mathematical relationships read as causal relationships

**Found on both sides, in symmetric form:**
- B/P = S is read as "P adjusts". Cochrane states that the active and passive readings "differ on the direction of its causality" (FTPL-05) and are observationally equivalent before identification (FTPL-06). The Lean result `Determinacy.same_equation_different_rule` shows that one equation with two rules gives two answers.
- Nominal spending ≡ P·Y is read as "if nominal spending cannot be met by an increase in real output then the general price level (P) has to rise" (MMT-03). The identity supports only the conditional. The direction (spending drives P) comes from MMT-02's "because" and the mark-up premise MMT-06.
- Cochrane's inflation decomposition is "an identity, not a theory" (FTPL-14), but its terms are used as "fiscal roots". The attribution is an accounting of terms, not a causal identification.

### 4.5 Unobservable theoretical quantities treated as explanatory facts

**Found on both sides.** The FTPL unobservables are expected surpluses, discount rates and off-equilibrium fiscal behaviour. The MMT unobservables are capacity, target real shares and bargaining power. The Lean results in `Residual` show the danger formally: an unobservable inferred as a residual from the outcome **always fits** that outcome, so the fit is not evidence (`residual_backing_always_fits`, `residual_capacity_always_fits`). An independently measured value can refute it (`backing_measure_can_refute`).

### 4.6 Different meanings of "explanation"

**Found, and probably the deepest difference.**
- Cochrane: "This is an economic model, not just a story. Stories are often wrong, especially in monetary affairs. To believe that this is a coherent story, you should check that objectives, budget constraints and equilibrium conditions are written down and solved correctly." (FTPL-22) For FTPL, an explanation is a solved equilibrium in which the explanandum is pinned down.
- MWW: "Note the importance of referring to the stylised facts in analysing theory and policy prescription." (MMT-23) Their inflation chapter explains through processes with institutional actors (firms, unions, governments) and historical episodes (Vietnam, OPEC). For MMT, an explanation is a causal-historical process consistent with stylised facts.

These standards can judge the same account differently. MMT's conflict process is not a solved equilibrium, so by FTPL's standard it is "a story". FTPL's frictionless equilibrium has no firms, unions or capacity, so by MMT's standard it may fail the stylised facts.

### 4.7 Different levels of abstraction

**Found.**
- **FTPL base model:** representative agent, constant endowment, consolidated government, frictionless, flexible prices (FTPL-02, 03). Frictions are "layered on" afterwards.
- **MMT:** sectoral balances, distinct institutional actors, mark-up pricing, bargaining power, sector bottlenecks.

MWW themselves say "All disciplines have their own language and way of thinking" (MMT-22).

### 4.8 Verdict on the language hypothesis

**Language accounts for part of the disagreement, but not all.**

- **Dissolved by labelling (types 1, 2, 8):**
  - inflation as level versus process;
  - supply shock as relative price versus capacity loss;
  - the role of taxes, as stated;
  - aggregate demand under its two definitions;
  - onset versus continuing pressure.
- **Survive labelling (types 3, 5, 6, 7, 9 and 12):**
  - capacity as a state variable versus a constant endowment;
  - flexible-price versus mark-up closure, which is formally incompatible on a common impact period;
  - the PV-of-surpluses anchor versus the JG anchor;
  - whether US fiscal policy in 2021 was active (an institutional and behavioural question);
  - how much of the transfers was spent (empirical).
- **Upstream of the mathematics:** the choice of explanandum (level or process) and the standard of explanation (§4.6). These are conceptual choices made before any equation is written. They determine which variables appear (for example, capacity appears in MMT and not in base FTPL), and so they shape the mathematics. In that sense Chris's hypothesis is **partly supported**. But the surviving disagreements are not merely verbal. Once both sides' words are fixed, they still make different claims about how prices are set and what policy will do.

The evidence base is small: 46 passages, two textbooks, two papers, op-eds, and no FT source or ch. 21. A larger corpus could change this verdict.

## 5. Mathematical relationship versus causal explanation

### 5.1 FTPL: from B/P = S to price-level determination

Astra's MONETARY_ECONOMICS_COMPARISON.md already gives a full table: flow budget, pricing kernel, valuation recursion, transversality condition, valuation result, policy rules, comparative statics. I have checked it against the sources and do not repeat it. What the corpus adds is the **author's own sorting** of these elements:

| Element | Cochrane's own classification | Quotation |
|---|---|---|
| B0 = P1 s1 + M1 | Budget relation, "holds at any price" | FTPL-04 context (eq. 1.15) |
| M1 = 0 | Consumer demand (behavioural) | FTPL-04 |
| B0/P1 = s1 | "an equilibrium condition, not a government budget constraint" | FTPL-04 |
| Active versus passive surplus rule | Policy choice. "Such a policy is a choice, however, not a budget constraint." | §1.8 (book p. 15) |
| Determination of P | Only with an active rule. With s1 = B0/P1, "P1 cancels from left and right, and (1.14) no longer determines the price level" | book p. 17 |
| Causal direction | Differs between regimes. Not identified from equilibrium data. | FTPL-05, FTPL-06, FTPL-13 |
| Equilibrium formation (how P gets there) | "Aggregate demand" story, offered as intuition | FTPL-07 |
| Base-model scope | Representative agent, constant endowment, flexible prices | FTPL-02 |

**So FTPL is not "a rearranged equation".** The price-level claim rests on: (i) the equilibrium condition, derived from an identity plus a demand assumption; (ii) an active fiscal rule, which is a claim about policy behaviour off equilibrium; (iii) predetermined nominal debt; (iv) flexible prices in the base case; and (v) for the causal story, an aggregate-demand adjustment process. Lean `Determinacy` isolates (ii): with the same equation, a constant surplus gives one equilibrium (`active_unique`) and a passive rule gives many (`passive_indeterminate`).

### 5.2 MMT: from nominal spending ≡ P·Y to demand-pull and conflict inflation

The same sorting, applied to the MMT sources with equal scrutiny:

| Element | Classification | Quotation |
|---|---|---|
| Nominal aggregate demand = GDP = PY | Accounting identity (from the national accounts) | MMT-03 |
| Mark-up pricing below capacity, with output meeting demand | Behavioural assumption about firms | MMT-06 |
| Capacity limit Y\*, sector bottlenecks before Y\* | Scope condition plus a behavioural premise about costs | MMT-07 |
| "prices start accelerating continuously because nominal aggregate demand growth outstrips the capacity" | Causal claim | MMT-02 |
| Distributional claims exceeding real output; no side concedes | Behavioural assumption plus causal claim | MMT-04 |
| Cost-push needs sustaining demand; initiating cause hard to identify | Author's identification caveat | MMT-05 |
| Value of currency set by JG wage | Price-level anchor, **conditional on a JG institution** | MMT-09 |

**So MMT's inflation claim is not "an identity" either.** The step from the identity to "P has to rise" needs (i) a fixed or slow-moving Y (the capacity premise) and (ii) a causal direction from spending to prices (mark-up pricing, then bidding near capacity). The identity alone allows the reverse direction, with prices rising for cost reasons and measured nominal spending following. MMT-05 concedes that the data make the two hard to tell apart.

### 5.3 Same standard, both sides

| Test | FTPL | MMT |
|---|---|---|
| Identity present | Budget relation 1.15 | Nominal spending ≡ PY |
| Equation used causally | B/P = S, "P adjusts" | "P has to rise" |
| Behavioural premise supplying the direction | Active fiscal rule; no demand for idle cash | Mark-up pricing; capacity limit; conflict |
| Author concedes the direction is not identified from data | Yes (FTPL-05, 06, 13) | Yes, for initiating cause (MMT-05) |
| Key premise unobservable | Expected surpluses, off-equilibrium policy | Capacity, target shares |

## 6. Mechanisms rather than schools (Chris §10)

For each candidate mechanism: which sources explicitly support it, at which stage it acts, and whether it competes with another mechanism.

| Candidate mechanism | Explicit FTPL support | Explicit MMT support | Stage | Coexistence |
|---|---|---|---|---|
| M1. Expectations about future fiscal policy affect spending | Yes: FTPL-07 (bond wealth spending), FTPL-18 | Not in the corpus. MMT sources discuss current spending propensities (MMT-17), not fiscal expectations. | Trigger and transmission | Not contradicted by the MMT sources. Absent from them. |
| M2. Desired spending relative to productive capacity | Partly. FTPL-17 ("When demand soars and supply is constrained") in the op-ed, but not in the frictionless model (capacity fixed). | Yes: MMT-02, MMT-11, MMT-12 | Transmission and absorption | Compatible with M1 as a later stage: M1 can generate the spending that M2 absorbs. |
| M3. Supply constraints affect the relation between spending and output | Op-ed only (FTPL-17 "supply is constrained") | Yes: MMT-07, MMT-19 | Absorption | Compatible with M1 and M2. It decides how much of a spending impulse becomes prices. |
| M4. Firms adjust prices for costs, demand, expectations and institutions | Through stickiness in extensions (FTPL-21, JEP §6) | Yes: MMT-04, MMT-06 (mark-up, conflict) | Absorption and propagation | Compatible as propagation. **Incompatible as an impact-period closure** with the frictionless flexible-price model (§7, CTRL-C). |
| M5. Monetary policy affects asset valuations and spending | Yes: the interest-rate target sets expected inflation, and long debt prices fall (JEP §3–4) | Kelton: rate rises raise interest income, a possible stimulus (MMT-15). | Trigger and transmission | **Different signs are possible** under different fiscal responses. Both sources agree that the outcome depends on the fiscal response (FTPL-23, MMT-15). |

**Different stages of a common process?** One possible chain is assembled here. It is **a hypothesis of mine, not a claim of either source**:

1. A transfer raises household wealth and income.
2. (M1) Depending on whether repayment is expected, the wealth is perceived as net.
3. (M2) Attempted spending meets capacity.
4. (M3) Constraints decide the split between output and prices.
5. (M4) Mark-ups and wages propagate the price changes.
6. (M5) The policy response changes the path.

Each link has explicit support from at least one school. But **combining mechanisms does not by itself give a valid theory**. Three problems stand in the way:
- the base FTPL model's fixed endowment cannot host M2 or M3;
- adding inflation effects estimated separately would double-count the same purchases (as Astra already noted);
- no joint model was built or checked here.

**Where the assumptions genuinely clash:**
- (i) The impact-period price-adjustment closure (§7).
- (ii) Whether a pure supply shock can sustain aggregate inflation without fiscal or monetary accommodation. Cochrane says not directly (FTPL-20). MWW say it needs "oxygen" from demand (MMT-05). On this point they are **closer than either school's public framing suggests**.
- (iii) What anchors the level of prices in the long run.

## 7. Pairwise comparison results

### CMP-01: general theories (`claims/CMP-01-general.yaml`)

- **Shared:**
  - the tax-driven acceptance of money;
  - the consolidated boundary;
  - the budget and sectoral identities;
  - the bidding-up transmission stage;
  - each side's admission of underidentification.
- **Disagreements:**
  - D1 semantic, "inflation" (type 1, dissolved);
  - D2 the role of taxes (types 1 and 7, partly open);
  - D3 capacity ontology (types 3 and 8, open);
  - D4 price closure (type 5, open, Lean-checked incompatibility);
  - D5 an identity read causally on both sides (types 7 and 11, open);
  - D6 off-equilibrium fiscal behaviour and the JG scope (types 4 and 6, open);
  - D7 propagation channel (types 6 and 10, open).
- **Verdict:** conditionally compatible. They become incompatible if both closures are imposed on one impact period. That combining them gives a coherent model is not established.

### CMP-02: episode explanations (`claims/CMP-02-episode.yaml`)

- **Shared:**
  - the large transfers, much of it as checks;
  - the "demand meeting constrained supply" stage, explicit in FTPL-17 and implicit in MMT-20;
  - the occurrence of supply disruptions.
- **Disagreements:**
  - D1 root cause, fiscal versus supply side (types 8 and 9, different explananda and dates);
  - D2 "supply shock" (type 1, dissolved);
  - D3 ex ante spending propensity (type 12, empirical and measurable);
  - D4 policy recommendations (type 13, normative).
- **Verdict:** insufficiently specified to compare.
- **Predictive record:** the MMT ex ante forecast (MMT-18) is dated and conditional, and the outcome looks adverse to it. Which premise failed (propensity or supply recovery) is not established. The FTPL ex ante essay is too qualitative to score. Neither school's retrospective is predictive evidence.

## 8. Control comparisons (`claims/CTRL-controls.yaml`)

| Control | Design | Answer fixed in advance | Method result | Lean |
|---|---|---|---|---|
| CTRL-A | Different words, same content (sectoral balances) | Logically equivalent | Logically equivalent (type 2) | `Controls.Accounting.wordings_equivalent` |
| CTRL-B | Same word, different meaning ("inflation" over a one-time jump) | Compatible but different | Compatible but different (type 1) | `Controls.Definitions.same_word_different_truth` |
| CTRL-C | Similar wording, incompatible closures | Logically incompatible | Logically incompatible (type 9, between closures) | `Controls.Closures.closures_incompatible`, `each_closure_satisfiable` |

The method returned three different verdicts that match the answers fixed in advance. This shows the method *can* separate these cases. It does not show it *reliably* does, because I designed both the controls and the method. Astra should build controls blind (handoff §8).

## 9. Unresolved questions (legitimate results)

1. **Was US fiscal policy in 2021 "active"?** FTPL's explanation needs it, and equilibrium data cannot reveal it (FTPL-06, 13). Evidence would have to come from statements, law and behaviour off the equilibrium path, which is institutional research.
2. **How much of the 2020–21 transfers was spent, and when?** This is the ex ante disagreement (CMP-02 D3). It is measurable in principle.
3. **Did supply capacity recover by early 2021, as MMT-18 asserted?** It needs a capacity measure that is not inferred from prices.
4. **Can expected backing be measured independently of the price outcome?** If not, the FTPL episode explanation cannot be tested on this episode (`Residual`).
5. **Can capacity and bottlenecks be measured independently of the price outcome?** If not, the same holds for the MMT explanation.
6. **Would a capacity-constrained FTPL model and a fiscal-expectations-augmented MMT model be observationally distinguishable?** Not investigated. No such joint model exists in the corpus.
7. **Do the two schools disagree about the episode at all, once explananda are aligned?** The aligned version would be "the 2021 onset, CPI 12-month inflation, Feb 2021 to Jun 2022". To answer this needs an MMT statement about the onset written during the episode, which was not obtained (corpus §2).

---

## Milestone 3 addendum (the text above is the Milestone 2 original, unchanged)

Revisions follow the Milestone 2 review. Details are in `research/milestone-3/MILESTONE_2_REVIEW_RESOLUTION.md`. The original is at git tag `m2-original`.

1. **§0.1 and §7, explananda.** C-MMT-RETRO now covers the whole pandemic episode (OP70, MMT-28/29). CMP-02 D1 is reclassified from types 8/9 to 9/12. The disagreement is over which contribution was largest, not over different explananda. Wray rejects the conjunction "MMT guided the relief and this caused the inflation" (MMT-28). He concedes that relief restored demand into constrained supply (MMT-29).
2. **§3, expectations.** The line "the MMT sources use expectations of inflation (where at all)" was too narrow. MWW give firms expectations of future costs (catalogue pricing, MMT-26) and of whether a demand rise is permanent (MMT-27). Kelton describes the Fed inferring the NAIRU from wage behaviour (MMT-37). This is the same residual-inference problem that `Residual.residual_capacity_always_fits` identifies for capacity.
3. **§3, "an ambiguity, not an equivocation".** Withdrawn. Kelton uses three senses of inflation within pp. 45 to 47 (MMT-24, MMT-10, MMT-35), and the choice of sense decides whether MMT-18 and MMT-21 can be falsified. The Milestone 3 forecast evaluation fixes the sense before scoring.
4. **§4.2, FTPL-23 and MMT-15.** Same predicted direction, but different mechanisms and opposite policy conclusions. Cochrane concludes fiscal tightening is needed; Kelton treats rising interest income as stimulus to be weighed against lower rates. This should not be listed as convergence.
5. **§6, CMP-01 compatibility.** The Milestone 2 verdict was asserted without a joint model. A joint model now exists (`research/milestone-3/DYNAMIC_MODEL_COMPARISON.md`):
   - With prices predetermined by conflict dynamics, active fiscal policy at every date, a peg and a terminal condition, the system is inconsistent. The minimal conflicting set has seven assumptions, proved in Lean.
   - With prices that also respond to current demand, the system is consistent. The fiscal valuation equation then determines output rather than prices, and output stays within capacity only for a large enough final surplus.
6. **CMP-01 shared entry, tax receivability.** Not a shared premise. Tax receivability is sufficient but "not essential" for Cochrane (FTPL-24, FTPL-27), and foundational for MWW. It is now disagreement D8.
