# Design decisions

Each entry records a modelling choice in `lean/FormalEconomics/MonetaryObligations.lean`. The Lean file points here with `[DD-n]` tags. The choices are where the contestable content lives: the proofs only show what follows *given* them.

Every entry has the same parts: **Decision**, **Justification**, **Alternatives**, **Objections** (from MMT advocates and from critics), **Sources**, and **What would force a revision**.

> **Source status.** Sources are cited from the drafter's knowledge on 8 Dec 2026 and have **not yet been re-checked** link by link. Before external review, each one needs to be confirmed, with a page or section number. Figures taken from the handoff are marked as such.

---

## DD-1. The consolidation boundary is a modelling choice

**Decision.** Each regime has a field `boundary : Entity → List Entity`, listing whose capacity and authority count for a debtor. `CanSelfSettle` requires **one** entity in the boundary to have both capacity and legal authority. The consolidated US case uses an aggregate entity, `usConsolidated`, that combines the Fed's capacity with the Treasury's statutory authority. Two other conventions are modelled alongside it: the Treasury alone, and a member-by-member boundary (Treasury plus Fed as separate entities).

**Justification.** Whether "the government" includes the central bank decides the answer to "can the US run out of dollars?". The answer should be visibly *conditional* on that choice, not hidden in a word. Theorems `consolidation_changes_conclusion` and `consolidation_convention_matters` prove that the conclusion changes with the boundary.

**Alternatives.**
- Always consolidate (common in MMT expositions and in Cochrane's "unified" budget constraint).
- Never consolidate (the statistical convention: the SNA puts the central bank among financial corporations, not in general government).
- Let capacity and authority combine across members (any member's capacity plus any member's authority). This would make the member-by-member case self-settling, so the aggregate entity would no longer be needed.

**Objections.**
- *MMT advocates:* the aggregate is the economically relevant unit, because the Fed in practice always supports Treasury settlement (TGA management, primary-dealer operations, interest-rate targeting). Treating the Treasury alone is a legal fiction.
- *Critics:* the aggregate erases central-bank independence. Fed operations aim at price stability, not at Treasury solvency, and the law forbids direct financing. Consolidation is a counterfactual about what the Fed *would* do, and that is a behavioural claim (T6), not an accounting fact.
- *Both:* the aggregate entity's authority is set equal to the Treasury's debt-limit headroom. This is itself a choice. One could argue the aggregate has more authority (the Fed's) or less.

**Sources.** Federal Reserve Act §14(b), 12 U.S.C. §355 (purchases of Treasuries "in the open market"). SNA 2008 ch. 4, institutional sectors (central bank in the financial corporations sector). Cochrane (2023), *The Fiscal Theory of the Price Level*, ch. 10 (consolidated vs. separate balance sheets). Wray (2015), *Modern Money Theory*, 2nd ed., on consolidating the Treasury and central bank.

**What would force a revision.** A case where the three conventions give conclusions that none of the schools accept. Or a reviewer showing that the aggregate's authority should be modelled differently (e.g. as the Fed's balance-sheet authority under §13(3)).

---

## DD-2. Legal authority is indexed by amount and date

**Decision.** `legallyMay g a n : Bool`, inside a `Regime` with a `date`. Authority covers *creating or obtaining* the asset (by issuance, borrowing or money creation), as statute allows. The US cases set Treasury authority to `n ≤ headroom` under the statutory debt limit.

**Justification.** The debt limit caps an amount and changes by statute. Authority that is not indexed by amount could not express "legal up to $X, illegal beyond".

**Alternatives.** Authority as a date-indexed predicate with no amount. Authority over flows (e.g. annual appropriations) instead of stocks. Separate predicates for issuing, borrowing and creating money.

**Objections.**
- *MMT advocates:* "obtain" lumps self-imposed rules (the debt ceiling) together with real legal constraints. The ceiling could be suspended, and has been many times.
- *Critics:* the debt limit is not the only legal constraint. Appropriations law and the Fed's mandate also matter. Modelling one number understates the legal limits.
- *Both:* the model treats "obligation amount" as net new issuance. Real refinancing of maturing debt does not raise debt subject to the limit, so this simplification overstates when the limit binds (see OPEN_QUESTIONS).

**Sources.** 31 U.S.C. §3101 (public debt limit). GAO reports on debt-limit impasses and borrowing costs (handoff §3). Bipartisan Policy Center debt-limit projections (handoff §3: about $40.33T subject to the limit on 30 Oct 2026 against a $41.1T limit, with the X-date projected for Feb–Mar 2027). **These figures come from the handoff and are not yet re-checked.**

**What would force a revision.** A case whose legal limit is not an amount (e.g. a purpose restriction), or evidence that rollovers and net issuance must be distinguished for the classification to make sense.

---

## DD-3. The settlement asset is separate from the denomination

**Decision.** `Obligation` has both a `denomination` and a `settlementAsset`. Convertibility (DD-6) can add a further required asset.

**Justification.** These can differ, e.g. under gold convertibility, with currency clauses, or with indexed debt. Many arguments slide from "denominated in dollars" to "payable in dollars" without saying so.

**Alternatives.** One `currency` field (simpler, and enough for most modern sovereign debt). A list of acceptable settlement assets.

**Objections.**
- *MMT advocates:* for modern sovereign debt the two are the same, so the extra field adds complexity without changing conclusions.
- *Critics:* if anything this is too coarse. It ignores indexation (TIPS, linkers), which changes real burden without changing settlement.

**Sources.** Bretton Woods Articles of Agreement (1944), Art. IV. Nixon address of 15 Aug 1971 suspending convertibility. BoE (2014), McLeay, Radia and Thomas, "Money creation in the modern economy", *Quarterly Bulletin* 2014 Q1, for the distinction between deposits, reserves and currency.

**What would force a revision.** An argument in the test set that needs indexation to be represented formally.

---

## DD-4. Three default causes and the attribution rule

**Decision.** `DefaultCause = assetShortage | legalBar | choice`. A cause is **admissible** if the regime does not rule it out:
- `assetShortage` is admissible iff no entity in the boundary can *operationally* create every required asset (`!HasCapacity`).
- `legalBar` is admissible iff no entity in the boundary has legal authority for the amount (`!HasAuthority`).
- `choice` is always admissible.

**Attribution rule:** a cash shortage that exists only because the law forbids creating the asset counts as `legalBar`, not `assetShortage`. "Insolvency" is read narrowly as "asset-shortage default is admissible".

**Justification.** This reproduces the handoff's table row for the consolidated US (legalBar and choice only). With the handoff's literal rule, where only `CanSelfSettle` excludes shortage, the consolidated US beyond its headroom would also admit `assetShortage`, contradicting that row. The handoff's (b) is still proved in its literal form (`no_assetShortage_of_canSelfSettle`), together with the stronger form (`no_assetShortage_of_hasCapacity`).

**Alternatives.**
- The handoff's literal rule: shortage is admissible iff `!CanSelfSettle`.
- A causal chain (legalBar → cash shortage → default) instead of a single cause.
- More causes: market access loss, rollover failure, operational failure (payment systems).

**Objections.**
- *MMT advocates:* "choice" should be split. A default forced by a self-imposed rule is a choice, not a "legal bar", so `legalBar` flatters the constraint.
- *Critics:* the attribution rule hides the mechanism. At the X-date the Treasury *literally* runs out of cash, and markets price that as default risk whatever its legal cause. Calling it `legalBar` may sound less serious than it is. Also, reading "insolvency" as "asset shortage" leaves out the standard economic meaning (liabilities exceed the present value of feasible surpluses), which this file does not model.

**Sources.** Reinhart and Rogoff (2009), *This Time Is Different*, on domestic and external default. GAO debt-limit reports.

**What would force a revision.** A real argument whose disagreement depends on the attribution rule, or a review showing that the literal rule is the better convention.

---

## DD-5. Treasury vs. central bank: who can create dollars

**Decision.** In the US cases, `canCreate` is true for the Fed (reserves) and the consolidated aggregate, and false for the Treasury alone. The Fed has no legal authority to create dollars *for the Treasury's settlement* (§14(b)).

**Justification.** Reserves are central-bank liabilities. The Treasury holds its account at the Fed and does not create reserves.

**Alternatives.** Give the Treasury capacity through coinage (31 U.S.C. §5112(k), the "platinum coin"). Treat Treasury deposits at commercial banks as relevant.

**Objections.**
- *MMT advocates:* coinage authority shows that the Treasury *does* have capacity, so the Treasury-alone case is too pessimistic.
- *Critics:* the coin is a legal loophole that has never been used, and the Fed would not have to accept it as policy. Counting it would build a contested legal opinion into the model.

**Sources.** 12 U.S.C. §355. 31 U.S.C. §5112(k). BoE (2014) on the creation of central-bank reserves.

**What would force a revision.** A legal ruling, or an actual use, of coinage authority for debt settlement.

---

## DD-6. Convertibility is indexed by creditor

**Decision.** `convertsTo : Entity → Asset → Option Asset` takes the **creditor** as an argument. The handoff sketch had `Asset → Option Asset`.

**Justification.** Before August 1971 only foreign official holders could convert dollars into gold at the Treasury window. Without the creditor argument, the 1970 case would wrongly give domestic holders the same conversion right. `us1970_foreign_official` and `us1970_domestic` give different results.

**Alternatives.** The handoff's signature (convertibility as a property of the asset alone). Convertibility as a separate obligation (the gold window as its own contract).

**Objections.**
- *MMT advocates:* none specific. This supports the claim that the gold standard constrained the issuer.
- *Critics:* by 1970 the window was already restricted informally (the London Gold Pool had ended in 1968). The model treats convertibility as fully binding, which overstates the constraint.

**Sources.** Bordo and Eichengreen (eds., 1993), *A Retrospective on the Bretton Woods System*. Nixon address of 15 Aug 1971.

**What would force a revision.** Evidence that creditor-level indexing is too coarse (e.g. different conversion rights for different official holders).

---

## DD-7. Real constraints are kept out of the formal layer

**Decision.** `SettlementEffect` (inflation, exchange rate, distribution, real resource use, interest cost) is an **out-of-scope marker**. No definition uses it and no theorem mentions it.

**Justification.** Whether a settlement causes inflation is an empirical question (T4–T6). Putting it in the formal layer would require an axiom that is an economic claim. Leaving it out, and saying so, prevents the most common over-reading: "can always pay" turning into "deficits never matter".

**Alternatives.** A minimal real-resource constraint (e.g. output capacity) as a hypothesis in conditional theorems. Linking to an empirical layer that scores settlement effects.

**Objections.**
- *MMT advocates:* MMT itself says the real constraint is inflation, so leaving it out does not misrepresent MMT, but a later layer must include it.
- *Critics:* without real constraints, the formal results are too easily quoted as "the US can never default". The marker must be very visible, and every downstream summary should repeat it.

**Sources.** Kelton (2020), *The Deficit Myth*, on inflation as the constraint. Cochrane (2023), *The Fiscal Theory of the Price Level*, ch. 4, where unbacked nominal debt is settled through the price level. Summers (2021) and Furman and Summers (2020) on deficits and inflation.

**What would force a revision.** None for the formal layer. The empirical layer decides what the effects are.

---

## DD-8. Settlement routes and "surplus required"

**Decision.** `SettlementRoute = surplus | borrowing | creation`. Borrowing is available iff `HasAuthority`; creation iff `CanSelfSettle`; surplus always. `SurplusRequired` holds iff neither borrowing nor creation is available. This is how theorem (d) ("obligations alone do not imply a budget-balance requirement") is made precise.

**Justification.** "Debt must be repaid from taxes" hides a premise: that the other routes are closed. Making the routes explicit shows exactly which premise does the work.

**Alternatives.** Modelling *legal* balanced-budget rules (Utah's constitution, the EU fiscal framework) as a separate T3 field. Modelling refinancing (rollover) as its own route.

**Objections.**
- *MMT advocates:* the surplus route is presented as neutral, but surpluses drain private-sector savings (by sectoral-balance identity), which is not modelled.
- *Critics:* "borrowing available" ignores market access. Legal authority to borrow is not a guarantee that anyone will lend at a sustainable rate. "Surplus not required" must not be read as "surplus never needed".

**Sources.** Godley and Lavoie (2007), *Monetary Economics*, on sectoral balances. IMF (2022), Staff Guidance Note on the Sovereign Risk and Debt Sustainability Framework.

**What would force a revision.** An argument in the test set that turns on market access or on a legal balanced-budget rule.

---

## DD-9. Representation: natural numbers, `YYYYMMDD` dates, Boolean predicates

**Decision.** `Amount := Nat` (whole units, e.g. billions). `Date := Nat` written as `YYYYMMDD`. Regime fields are `Bool`-valued, and consolidation is a `List`.

**Justification.** This keeps every concrete case decidable with `decide` in core Lean, with no Mathlib and no `native_decide`. Only order and equality are used.

**Alternatives.** `ℚ` or `ℝ` amounts, a real calendar type, `Prop`-valued fields with `Decidable` instances, `Set`/`Finset` boundaries. These are the natural choices after a Mathlib port.

**Objections.** These are technical rather than economic. Natural numbers cannot express negative net positions; `YYYYMMDD` admits invalid dates such as `20261399`, which are harmless because no arithmetic is done on dates.

**What would force a revision.** Needing arithmetic on amounts (interest, growth), or porting to MathEconLib (see DD-11).

---

## DD-10. Case inputs are simplified, dated and sourced

**Decision.** Six arrangements are encoded: US consolidated (Dec 2026), US Treasury alone (Dec 2026), US 1970 (gold convertibility, plus 1972 for contrast), Utah state bonds, Italy in the euro area (with and without a contingent ECB backstop), and Argentina's dollar and peso bonds. Legal limits for Utah, Italy and Argentina are **parameters**, and the theorems hold for every value. Only the US headroom has a number ($770bn, from the handoff).

**Justification.** Parameters avoid inventing data. The theorems say "whatever the limit is, if the obligation exceeds it, these causes are admissible".

**Simplifications to note.**
- Italy: the Banca d'Italia is inside Italy's boundary but cannot create euros on its own initiative. The ECB is inside only under the backstop premise.
- Argentina: the government and the central bank are treated as one entity.
- US 1970: the debt-limit headroom uses today's figure as a placeholder. Only the convertibility contrast matters in that case.

**Objections.** Each simplification can be contested. Critics will say Italy's case understates the ECB's existing support (PSPP, PEPP holdings). MMT advocates will say Argentina's peso bonds are not really risk-free given its inflation history. Both are empirical and go to the tribunal.

**Sources.** TFEU Art. 123 (ban on monetary financing). ECB press releases on OMT (6 Sep 2012) and TPI (21 Jul 2022). Utah Constitution Art. XIV (debt limits). Nixon address (15 Aug 1971). 12 U.S.C. §355. 31 U.S.C. §3101.

**What would force a revision.** Any input shown to be wrong for its date.

---

## DD-11. Core Lean now, Mathlib later

**Decision.** The first file uses core Lean 4 only (pinned to v4.34.1, the toolchain installed on the owner's Mac; v4.36.0 is blocked by a full disk). It does not use the `module` system.

**Justification.** The build takes seconds instead of downloading several GB of Mathlib cache, and the theorems need no mathematics beyond Booleans and lists.

**Porting to MathEconLib/Mathlib.**
- Rename the namespace to `MathEconLib.Monetary` (or a companion package).
- Add `module` and `public import` headers. Pin Lean and Mathlib to v4.36.0.
- Replace `Bool` fields with `Prop` plus `Decidable` instances. Use `Finset` boundaries or `Set` with explicit finiteness. Use `ℚ` or `ℝ` amounts.
- Follow Mathlib naming (current names mostly comply), `linter.style.longLine`, and MathEconLib's proof-integrity check.
- Move the cases to `MathEconLibExamples/` and API pins to `MathEconLibTest/`.

**Objections.** A MathEconLib reviewer may ask what shared mathematics this contributes (DESIGN P3). See `research/MATHECONLIB_NOTES.md` §4.

---

## DD-12. Other formalizations define debt, government and money differently

**Decision.** We do **not** adopt the definitions in the MathEconLib design issues or in LeanEconomics. We record where they differ, so that a future bridge can be explicit.

| Source | Debt | Government | Money | Relation to us |
|---|---|---|---|---|
| MathEconLib #442 (debt-to-GDP dynamics) | a single signed nominal stock with `B(t+1) = R·B(t) − S(t)`, and the ratio `b = B/Y` | one unconsolidated fiscal agent | absent | **Complementary.** It tracks how the stock evolves. We classify whether a given obligation can be settled. Neither implies the other. #442 says explicitly that it makes no claim about solvency. |
| MathEconLib #539 (Ricardian equivalence), #540 (tax smoothing) | implicit in a present-value budget constraint | a tax path | absent | **Complementary.** They are about real allocations under a PV constraint. We are about nominal settlement. |
| MathEconLib #518, #547, #548 (New Keynesian policy) | absent | absent; the central bank is a loss-minimizing rule | absent; policy is set through inflation and the output gap | **No overlap.** These have no balance sheets. |
| LeanEconomics/MonetaryEconomics, Cochrane FTPL (`RealDebt`, `Default`, `CentralBankIndependence`, `BalanceSheets`) | nominal, indexed, foreign-currency or defaultable one-period debt, valued by the present value of surpluses | consolidated or separate balance sheets, both modelled | price level set by fiscal backing | **Overlaps** with our (e) and (f), and comes from a different school. Its `foreign_default_required` is close to our (e). Its default-under-independence vs. inflation-under-unification result is close to our (f) and DD-1. **Possible conflict:** in FTPL, nominal debt "cannot default" because the price level adjusts, which is a *SettlementEffect* we deliberately leave out (DD-7). Both treatments agree that there is no asset shortage; they disagree about whether the adjustment belongs in the formal layer. |

**Justification.** Silently adopting either would import a school's assumptions. #442's accumulation equation, for example, treats all debt as one homogeneous stock, which erases the denomination/settlement distinction (DD-3).

**What would force a revision.** A bridge theorem showing that our classification and the FTPL valuation equation agree or disagree on a shared case. That would be a good next step (OPEN_QUESTIONS).

**Sources.** MathEconLib issues #442, #518, #539, #540, #547, #548 (read 8 Dec 2026). LeanEconomics/MonetaryEconomics README files for `Cochrane/AssetsRulesBalanceSheets` and `Cochrane/FiscalConstraints` (read 8 Dec 2026; the Lean code was not built or audited).
