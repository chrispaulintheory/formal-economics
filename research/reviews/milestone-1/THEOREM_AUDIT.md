# Theorem audit

**35 named theorems in one implementation module.** The exact Lean statement below includes implicit parameters and every local hypothesis. Names 13–26 live in the nested namespace `Cases`. All others live in `FormalEconomics.MonetaryObligations`. Generic statements use the module variables `{E A : Type}`. Source links point to the start of each declaration.

**Classification.** D = definitional consequence, S = structural invariant, I = impossibility within the stated model, X = counterexample or distinguishing witness, K = institutional case computation conditional on its fixture. These categories overlap. The missing-creator lemmas (9–10) are conditional impossibilities for *creator coverage*. The existential results supply substantive logical counterexamples to unrestricted inferences. None derives feasibility from a balance, a contract and permitted actions. None proves a stock-flow accounting identity, identifies a cause empirically or tests a behavioral hypothesis.

**How to read the premises.** A closed theorem with no local hypothesis can depend entirely on the contents of a named fixture. `by decide` checks that instance. For the six parametric country results, `simp` uses the amount comparison, where present, and reduces the fixture. Existence proofs construct witnesses, and the general negative theorem specializes a universal to one witness. The exact conclusions and dependencies appear below. All case-specific powers, limits and options are supplied inputs. Their external justification is assessed by jurisdiction in the [independent review](MILESTONE_1_INDEPENDENT_REVIEW.md#institutional-evidence). General logical lemmas need no external evidence as mathematics. Each interpretation below identifies where evidence or a narrower reading is needed to apply it economically.

**Dependency key.** `requiredAssets` reads settlement asset, holder and conversion rule. `HasCapacity` and `HasAuthority` scan the boundary separately. `CanSelfSettle` scans for a joint witness per asset. `admissible` negates the two coverage tests or returns true. `possibleCauses` filters three tags. `SurplusRequired` excludes the two named nonsurplus routes in `routeAvailable`. The proofs about these functions inherit those exact definitions, including their omissions. The [verification appendix](MILESTONE_1_INDEPENDENT_REVIEW.md#reproducing-the-verification) covers rebuild, axiom sets and witnesses.

### 1. settlementAsset_mem_requiredAssets

[S · MonetaryObligations.lean L209](../../../lean/FormalEconomics/MonetaryObligations.lean#L209)

The settlement asset is always on the list. Both branches of requiredAssets explicitly include it. Sound for the list, including an empty conversion option. Delivery could instead be contractually optional.

```lean
theorem settlementAsset_mem_requiredAssets (R : Regime E A)
    (o : Obligation E A) : o.settlementAsset ∈ requiredAssets R o
```

### 2. converted_mem_requiredAssets

[S · MonetaryObligations.lean L214](../../../lean/FormalEconomics/MonetaryObligations.lean#L214)

A named conversion target is on the list. Rewriting the supplied holder-specific right gives list membership. The legal existence, exchange rate and exercise of the right need independent evidence.

```lean
theorem converted_mem_requiredAssets {R : Regime E A} {o : Obligation E A}
    {b : A} (h : R.convertsTo o.creditor o.settlementAsset = some b) :
    b ∈ requiredAssets R o
```

### 3. hasCapacity_of_canSelfSettle

[S · MonetaryObligations.lean L221](../../../lean/FormalEconomics/MonetaryObligations.lean#L221)

A joint witness supplies a creator for each asset. Proof projects the first capability for each asset. An outage, deadline or small credit limit could still prevent delivery. Keep as a projection.

```lean
theorem hasCapacity_of_canSelfSettle {R : Regime E A} {o : Obligation E A}
    (h : CanSelfSettle R o = true) : HasCapacity R o = true
```

### 4. hasAuthority_of_canSelfSettle

[S · MonetaryObligations.lean L229](../../../lean/FormalEconomics/MonetaryObligations.lean#L229)

A joint witness supplies an authorized actor for each asset. The second projection retains the actor for that asset. Its permission can concern obtaining the asset by a different operation. Specify action and beneficiary before reading it as spending authority.

```lean
theorem hasAuthority_of_canSelfSettle {R : Regime E A} {o : Obligation E A}
    (h : CanSelfSettle R o = true) : HasAuthority R o = true
```

### 5. choice_always_admissible

[D · MonetaryObligations.lean L239](../../../lean/FormalEconomics/MonetaryObligations.lean#L239)

The choice label survives every filter. Hard-coded true, including for an empty boundary. Economically voluntary nonpayment would require an available alternative and a decision by a specified actor.

```lean
theorem choice_always_admissible (R : Regime E A) (o : Obligation E A) :
    DefaultCause.choice ∈ possibleCauses R o
```

### 6. no_assetShortage_of_canSelfSettle

[S · MonetaryObligations.lean L248](../../../lean/FormalEconomics/MonetaryObligations.lean#L248)

A joint witness eliminates the missing-creator label. Composition of the capacity projection and Boolean negation. No quantitative shortage or realized failure occurs in the proof.

```lean
theorem no_assetShortage_of_canSelfSettle {R : Regime E A}
    {o : Obligation E A} (h : CanSelfSettle R o = true) :
    admissible R o .assetShortage = false
```

### 7. no_assetShortage_of_hasCapacity

[D · MonetaryObligations.lean L255](../../../lean/FormalEconomics/MonetaryObligations.lean#L255)

Creator coverage excludes its complement. Exactly the definition of admissible for this label. Unlimited, untimed canCreate is supplied. An issuer with an empty account can still miss a deadline.

```lean
theorem no_assetShortage_of_hasCapacity {R : Regime E A}
    {o : Obligation E A} (h : HasCapacity R o = true) :
    admissible R o .assetShortage = false
```

### 8. possibleCauses_of_canSelfSettle

[S · MonetaryObligations.lean L261](../../../lean/FormalEconomics/MonetaryObligations.lean#L261)

Joint witnesses leave only the residual choice label. Both projections remove the other labels. The classification is embedded. The converse fails in the US memberwise case. An operational failure outside the list is conceivable.

```lean
theorem possibleCauses_of_canSelfSettle {R : Regime E A}
    {o : Obligation E A} (h : CanSelfSettle R o = true) :
    possibleCauses R o = [.choice]
```

### 9. assetShortage_of_cannot_create_settlementAsset

[S, I · MonetaryObligations.lean L272](../../../lean/FormalEconomics/MonetaryObligations.lean#L272)

A missing creator for the settlement asset defeats universal coverage. The proof exhibits that asset in requiredAssets and eliminates every candidate. Economic application needs institution-specific issuance evidence. A cash-rich nonissuer still satisfies the premise.

```lean
theorem assetShortage_of_cannot_create_settlementAsset {R : Regime E A}
    {o : Obligation E A}
    (h : ∀ g ∈ R.boundary o.debtor, R.canCreate g o.settlementAsset = false) :
    admissible R o .assetShortage = true
```

### 10. assetShortage_of_convertible_into_uncreatable

[S, I · MonetaryObligations.lean L285](../../../lean/FormalEconomics/MonetaryObligations.lean#L285)

An uncreatable conversion target defeats coverage. Uses the conversion membership lemma to exhibit a failing asset. Holder eligibility, rate, timing and existing reserves matter to economic application. It proves neither attempted redemption nor a reserve shortfall.

```lean
theorem assetShortage_of_convertible_into_uncreatable {R : Regime E A}
    {o : Obligation E A} {b : A}
    (hc : R.convertsTo o.creditor o.settlementAsset = some b)
    (h : ∀ g ∈ R.boundary o.debtor, R.canCreate g b = false) :
    admissible R o .assetShortage = true
```

### 11. surplus_not_required_of_canSelfSettle

[D · MonetaryObligations.lean L300](../../../lean/FormalEconomics/MonetaryObligations.lean#L300)

The model does not require a surplus when creation is available. Unfold routeAvailable and SurplusRequired. No fiscal flow appears. Existing balances alone could also pay. Limit language to the route taxonomy.

```lean
theorem surplus_not_required_of_canSelfSettle {R : Regime E A}
    {o : Obligation E A} (h : CanSelfSettle R o = true) :
    SurplusRequired R o = false
```

### 12. surplus_required_of_no_authority

[S · MonetaryObligations.lean L307](../../../lean/FormalEconomics/MonetaryObligations.lean#L307)

Absence of generic authority triggers the surplus flag. Projection rules out the creation route as well. The always-true surplus route supplies no revenue. A legally constrained, cash-funded debtor need not run a surplus.

```lean
theorem surplus_required_of_no_authority {R : Regime E A}
    {o : Obligation E A} (h : HasAuthority R o = false) :
    SurplusRequired R o = true
```

### 13. us_consolidated_within_headroom

[K, D · MonetaryObligations.lean L494](../../../lean/FormalEconomics/MonetaryObligations.lean#L494)

The aggregate within the example limit returns choice. 500 ≤ 770 and the synthetic aggregate has both flags. No evidence of a permitted transfer or a voluntary decision.

```lean
theorem us_consolidated_within_headroom : possibleCauses (usRegime true headroomOct2026) (usBond 500) = [.choice]
```

### 14. us_consolidated_beyond_headroom

[K, D · MonetaryObligations.lean L496](../../../lean/FormalEconomics/MonetaryObligations.lean#L496)

Above the example limit the aggregate adds legalBar. 1000 > 770 switches off permission for new funds. Existing cash, receipts and rollover can matter. This is a scenario for net new borrowing.

```lean
theorem us_consolidated_beyond_headroom : possibleCauses (usRegime true headroomOct2026) (usBond 1000) = [.legalBar, .choice]
```

### 15. us_treasury_alone_beyond_headroom

[K, D · MonetaryObligations.lean L499](../../../lean/FormalEconomics/MonetaryObligations.lean#L499)

Treasury alone above the limit returns all three labels. Both creator and permission tests fail. This very result refutes a mutually exclusive reading of the labels. No multi-cause event is exhibited.

```lean
theorem us_treasury_alone_beyond_headroom : possibleCauses (usRegime false headroomOct2026) (usBond 1000) =
    [.assetShortage, .legalBar, .choice]
```

### 16. us_treasury_alone_within_headroom

[K, D · MonetaryObligations.lean L502](../../../lean/FormalEconomics/MonetaryObligations.lean#L502)

Treasury alone below the limit still has the shortage label. Permission is true while creator coverage is false. A funded Treasury payment is a counterexample to reading this as insufficient dollars.

```lean
theorem us_treasury_alone_within_headroom : possibleCauses (usRegime false headroomOct2026) (usBond 500) =
    [.assetShortage, .choice]
```

### 17. us_memberwise_not_selfSettling

[K, X · MonetaryObligations.lean L505](../../../lean/FormalEconomics/MonetaryObligations.lean#L505)

Memberwise aggregation fails the joint-witness test. Fed and Treasury supply different witnesses, by construction. It says nothing about a jointly executed authorized transfer. The same inputs return only choice.

```lean
theorem us_memberwise_not_selfSettling : CanSelfSettle (usMemberwise headroomOct2026) (usBond 500) = false
```

### 18. us1970_foreign_official

[K, D · MonetaryObligations.lean L507](../../../lean/FormalEconomics/MonetaryObligations.lean#L507)

An official holder in the 1970 fixture receives all three labels. Gold appears on the list and every gold permission is false. The right to convert does not establish a legal prohibition on delivering gold from reserves.

```lean
theorem us1970_foreign_official : possibleCauses (us1970 headroomOct2026) (usBondForeignOfficial 500) =
    [.assetShortage, .legalBar, .choice]
```

### 19. us1970_domestic

[K, D · MonetaryObligations.lean L510](../../../lean/FormalEconomics/MonetaryObligations.lean#L510)

The domestic 1970 fixture returns choice. No modeled domestic gold option. Reuses modern aggregate authority, 770 and a bond due in 2027. Treat as a holder comparison in a toy regime.

```lean
theorem us1970_domestic : possibleCauses (us1970 headroomOct2026) (usBond 500) = [.choice]
```

### 20. us1972_foreign_official

[K, D · MonetaryObligations.lean L512](../../../lean/FormalEconomics/MonetaryObligations.lean#L512)

The foreign-official 1972 fixture returns choice. Removing the gold option drives the change. The bond was due in 1971. A live 1972 obligation requires corrected dates and separate legal inputs.

```lean
theorem us1972_foreign_official : possibleCauses (us1972 headroomOct2026) (usBondForeignOfficial 500) = [.choice]
```

### 21. utah_within_limit

[K, S · MonetaryObligations.lean L517](../../../lean/FormalEconomics/MonetaryObligations.lean#L517)

Every Utah amount within the given limit gets two labels. The inequality decides permission, while no actor creates dollars. State bonding rules and available cash require independent inputs. The zero-dollar case qualifies.

```lean
theorem utah_within_limit {limit n : Amount} (h : n ≤ limit) :
    possibleCauses (utahRegime limit) (utahBond n) = [.assetShortage, .choice]
```

### 22. utah_beyond_limit

[K, S · MonetaryObligations.lean L522](../../../lean/FormalEconomics/MonetaryObligations.lean#L522)

Every above-limit Utah amount gets three labels. Strict inequality negates permission. A stock cap is not a per-payment cap. Establish remaining capacity under the applicable bond law before application.

```lean
theorem utah_beyond_limit {limit n : Amount} (h : limit < n) :
    possibleCauses (utahRegime limit) (utahBond n) = [.assetShortage, .legalBar, .choice]
```

### 23. italy_no_backstop

[K, S · MonetaryObligations.lean L527](../../../lean/FormalEconomics/MonetaryObligations.lean#L527)

An above-limit Italian payment without backstop gets three labels. The boundaries and false creator flags determine the result. Executing Eurosystem operations and directing them independently are different capabilities.

```lean
theorem italy_no_backstop {limit n : Amount} (h : limit < n) :
    possibleCauses (italyRegime false limit) (btp n) = [.assetShortage, .legalBar, .choice]
```

### 24. italy_with_backstop

[K, D · MonetaryObligations.lean L534](../../../lean/FormalEconomics/MonetaryObligations.lean#L534)

Every amount under the assumed backstop gets choice alone. The unconditional ECB permission for any n and its inclusion in the boundary do the work. TPI secondary-market purchases supply no universal redemption guarantee.

```lean
theorem italy_with_backstop (limit n : Amount) :
    possibleCauses (italyRegime true limit) (btp n) = [.choice]
```

### 25. argentina_dollar_beyond_limit

[K, S · MonetaryObligations.lean L538](../../../lean/FormalEconomics/MonetaryObligations.lean#L538)

An above-limit Argentine dollar bond gets three labels. The fixture denies dollar creation and sets generic permission by limit. Foreign-exchange reserves, receipts, credit and payment-agent arrangements are omitted.

```lean
theorem argentina_dollar_beyond_limit {limit n : Amount} (h : limit < n) :
    possibleCauses (argentinaRegime limit) (argentinaBond usd n) =
      [.assetShortage, .legalBar, .choice]
```

### 26. argentina_peso_within_limit

[K, S · MonetaryObligations.lean L544](../../../lean/FormalEconomics/MonetaryObligations.lean#L544)

Within the supplied limit a peso bond gets choice alone. Assumes the consolidated actor may obtain pesos and can create them. Trace Treasury access to central-bank funds separately.

```lean
theorem argentina_peso_within_limit {limit n : Amount} (h : n ≤ limit) :
    possibleCauses (argentinaRegime limit) (argentinaBond ars n) = [.choice]
```

### 27. obligation_not_imply_assetShortage

[X · MonetaryObligations.lean L557](../../../lean/FormalEconomics/MonetaryObligations.lean#L557)

One regime and obligation lack the missing-creator label. Concrete US aggregate witness refutes a universal implication inside this model. No insolvency predicate or proof of external solvency.

```lean
theorem obligation_not_imply_assetShortage :
    ∃ (R : Regime Cases.Entity Cases.Asset) (o : Obligation Cases.Entity Cases.Asset),
      admissible R o .assetShortage = false
```

### 28. obligation_not_imply_no_assetShortage

[X · MonetaryObligations.lean L564](../../../lean/FormalEconomics/MonetaryObligations.lean#L564)

One regime and obligation have the missing-creator label. Utah at limit zero with n=1 supplies the opposite witness. Compared to the preceding theorem both obligation and regime change. No missed payment follows.

```lean
theorem obligation_not_imply_no_assetShortage :
    ∃ (R : Regime Cases.Entity Cases.Asset) (o : Obligation Cases.Entity Cases.Asset),
      admissible R o .assetShortage = true
```

### 29. capacity_not_imply_authority

[X · MonetaryObligations.lean L571](../../../lean/FormalEconomics/MonetaryObligations.lean#L571)

Creator coverage coexists with the legal-bar flag. Same aggregate for 1000 at headroom 770. Distinct fields can vary independently. Legal classification of actual borrowing needs a dated rule.

```lean
theorem capacity_not_imply_authority :
    ∃ (R : Regime Cases.Entity Cases.Asset) (o : Obligation Cases.Entity Cases.Asset),
      HasCapacity R o = true ∧ admissible R o .legalBar = true
```

### 30. not_forall_capacity_implies_authority

[I, X · MonetaryObligations.lean L578](../../../lean/FormalEconomics/MonetaryObligations.lean#L578)

Unrestricted capacity-implies-authority is false for the case types. Specialize the claimed universal to the above-limit US witness for a contradiction. An institution-specific implication with additional premises remains possible.

```lean
theorem not_forall_capacity_implies_authority :
    ¬ ∀ (R : Regime Cases.Entity Cases.Asset) (o : Obligation Cases.Entity Cases.Asset),
      HasCapacity R o = true → HasAuthority R o = true
```

### 31. surplusRequired_depends_on_regime

[K, X · MonetaryObligations.lean L588](../../../lean/FormalEconomics/MonetaryObligations.lean#L588)

The surplus flag differs across two concrete examples. Both debtor and amount change, so the statement alone does not isolate a regime effect. Hold the obligation fixed to examine the effect of changing permission.

```lean
theorem surplusRequired_depends_on_regime :
    SurplusRequired (usRegime true headroomOct2026) (usBond 500) = false ∧
      SurplusRequired (utahRegime 0) (utahBond 1) = true
```

### 32. own_currency_issuer_can_face_assetShortage

[K, X · MonetaryObligations.lean L595](../../../lean/FormalEconomics/MonetaryObligations.lean#L595)

Peso creation coexists with absent dollar-creator coverage. Witness illustrates instrument relativity. No value of dollar reserves is represented and no default is forced. Foreign-dollar acquisition could succeed.

```lean
theorem own_currency_issuer_can_face_assetShortage :
    (argentinaRegime 0).canCreate argentina ars = true ∧
      admissible (argentinaRegime 0) (argentinaBond usd 1) .assetShortage = true
```

### 33. consolidation_changes_conclusion

[X, S · MonetaryObligations.lean L602](../../../lean/FormalEconomics/MonetaryObligations.lean#L602)

Changing only the boundary can reverse the joint-witness test. Same R and o, functional record update. The original regime already grants an aggregate both powers. A genuine sensitivity result about actor selection, with no transaction sequence.

```lean
theorem consolidation_changes_conclusion :
    ∃ (R : Regime Cases.Entity Cases.Asset) (o : Obligation Cases.Entity Cases.Asset)
      (b : Cases.Entity → List Cases.Entity),
      CanSelfSettle R o = true ∧ CanSelfSettle { R with boundary := b } o = false
```

### 34. consolidation_convention_matters

[K, X · MonetaryObligations.lean L613](../../../lean/FormalEconomics/MonetaryObligations.lean#L613)

Aggregate and memberwise conventions yield opposite joint-witness results. Same bond and headroom. The synthetic actor is included only in the aggregate convention. Consolidating ledgers cannot establish its powers.

```lean
theorem consolidation_convention_matters :
    CanSelfSettle (usRegime true headroomOct2026) (usBond 500) = true ∧
      CanSelfSettle (usMemberwise headroomOct2026) (usBond 500) = false
```

### 35. selfSettlement_depends_on_date

[K, X · MonetaryObligations.lean L621](../../../lean/FormalEconomics/MonetaryObligations.lean#L621)

The 1970 and 1972 fixtures differ on the shortage label. The conclusion mentions admissible, despite the theorem name. Conversion changes too. Changing only Regime.date is inert. The financial promise and applicable historical date must be evidenced separately.

```lean
theorem selfSettlement_depends_on_date :
    admissible (us1970 headroomOct2026) (usBondForeignOfficial 500) .assetShortage = true ∧
      admissible (us1972 headroomOct2026) (usBondForeignOfficial 500) .assetShortage = false
```
