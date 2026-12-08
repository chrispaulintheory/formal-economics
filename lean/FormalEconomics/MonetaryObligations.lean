/-
Copyright (c) 2026 Chris Paul. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: Chris Paul
-/

/-!
# Monetary obligations, settlement capacity and default causes

## Verification report (8 Dec 2026, core Lean only, no Mathlib)

Checked on Lean 4.36.0 (the MathEconLib toolchain) and earlier on Lean 4.34.1, with identical
results.

`lake build` succeeded with no errors and no warnings. `#print axioms` was run on every theorem
(`lean/scripts/PrintAxioms.lean`). The file contains no `sorry`, `admit`, `native_decide` or
`axiom` declaration.

**Machine-verified: 35 of 35 theorems.** Each depends only on Lean's standard axioms
(`propext`; some also `Quot.sound`; the two (e) theorems also `Classical.choice`):

* Basic lemmas (4): `settlementAsset_mem_requiredAssets`, `converted_mem_requiredAssets`,
  `hasCapacity_of_canSelfSettle`, `hasAuthority_of_canSelfSettle`.
* (a): `obligation_not_imply_assetShortage`, `obligation_not_imply_no_assetShortage`.
* (b): `no_assetShortage_of_canSelfSettle`, `no_assetShortage_of_hasCapacity`,
  `possibleCauses_of_canSelfSettle`, `choice_always_admissible`.
* (c): `capacity_not_imply_authority`, `not_forall_capacity_implies_authority`.
* (d): `surplus_not_required_of_canSelfSettle`, `surplus_required_of_no_authority`,
  `surplusRequired_depends_on_regime`.
* (e): `assetShortage_of_cannot_create_settlementAsset`,
  `assetShortage_of_convertible_into_uncreatable`, `own_currency_issuer_can_face_assetShortage`.
* (f): `consolidation_changes_conclusion`, `consolidation_convention_matters`.
* Dated regimes: `selfSettlement_depends_on_date`.
* Cases (14): eight `decide`-checked US instances (`us_*`, `us1970_*`, `us1972_*`) and six
  results proved for every parameter value (`utah_*`, `italy_*`, `argentina_*`).

**Failed: none.**

**Assumed, not verified.** The kernel checks that the conclusions follow from the definitions and
the case inputs. It does not check that the definitions capture the economic concepts, or that
the case inputs (who can create what, legal limits, consolidation boundaries, dates, the
$770bn headroom figure) describe the real world. Those are modelling choices and supplied facts,
recorded in `DESIGN_DECISIONS.md`. The theorems are short by design; the contestable content is
in the definitions.

## What this file does

This is the smallest formal system we could write that keeps apart the things ordinary
arguments about government debt run together:

* the **denomination** of an obligation and the **settlement asset** it must be paid in;
* **operational capacity** to create an asset and **legal authority** to create or obtain it;
* the **Treasury** and the **central bank**, and the choice to **consolidate** them;
* **nominal** settlement capacity and **real** economic constraints. Real constraints are
  deliberately *not* modelled. `SettlementEffect` names them as an out-of-scope marker for the
  empirical layer. No definition or theorem here depends on them, and nothing here says that
  settlement is costless.

The central object is `possibleCauses R o`: the default causes (`assetShortage`, `legalBar`,
`choice`) that the regime `R` does **not** rule out for obligation `o`. A cause in this list is
*not excluded by the formal structure*. That does not mean it is likely, or that default will
happen. Whether it happens is an empirical and political question outside this file.

Every substantive modelling choice carries a `[DD-n]` tag pointing to `DESIGN_DECISIONS.md`.
No economic claim is stated as an axiom. Institutional facts enter only as fields of a
concrete `Regime` value, which is a supplied input (tier T3), and each case says so.

## Reading guide

* `Regime`, `Obligation`, `DefaultCause`: the vocabulary.
* `HasCapacity`, `HasAuthority`, `CanSelfSettle`, `admissible`, `possibleCauses`: the analysis.
* Theorems (a)–(f) from the handoff, each in a section with both MMT-side and critic-side
  statements.
* `Cases`: six dated, sourced arrangements, checked by `decide` or proved for every parameter.
-/

namespace FormalEconomics.MonetaryObligations

/-! ## Vocabulary -/

/-- A calendar date written as the natural number `YYYYMMDD`, e.g. `20261208`. Only equality and
order are used. [DD-9] -/
abbrev Date := Nat

/-- A nonnegative amount, in whole units fixed by each case (e.g. billions of US dollars).
Natural numbers keep everything decidable in core Lean. [DD-9] -/
abbrev Amount := Nat

/-- The three causes of default distinguished by the handoff. [DD-4]

* `assetShortage`: no entity inside the debtor's consolidation boundary is operationally able
  to create the asset the creditor can demand.
* `legalBar`: no entity inside the boundary has legal authority, on the regime date, to create
  or obtain that amount of the asset.
* `choice`: the debtor (or the boundary) could settle but does not. This cause is never ruled
  out by the formal layer. -/
inductive DefaultCause where
  | assetShortage
  | legalBar
  | choice
  deriving DecidableEq, Repr

/-- A monetary obligation. `denomination` (the unit the amount is counted in) and
`settlementAsset` (what must actually be delivered) are separate fields, because they can differ.
[DD-3] -/
structure Obligation (Entity Asset : Type) where
  debtor : Entity
  creditor : Entity
  denomination : Asset
  settlementAsset : Asset
  amount : Amount
  due : Date

/-- A monetary and legal regime at one date. Every field is a supplied institutional input
(tier T3, dated, able to expire), never a theorem. [DD-1, DD-2, DD-5, DD-6]

* `canCreate g a`: entity `g` is operationally able to create asset `a` (e.g. a central bank
  and its reserves). Says nothing about legal permission.
* `legallyMay g a n`: entity `g` has legal authority, on `date`, to create or obtain `n` units
  of `a` for settlement (by issuance, borrowing or money creation, as statute allows). [DD-2]
* `boundary d`: the entities whose capacity and authority count for debtor `d`. This is the
  **consolidation boundary**, a documented modelling choice, not a fact. [DD-1]
* `convertsTo c a = some b`: creditor `c` may demand `b` in place of `a` (e.g. gold for dollars
  held by foreign official institutions before August 1971). [DD-6] -/
structure Regime (Entity Asset : Type) where
  date : Date
  canCreate : Entity → Asset → Bool
  legallyMay : Entity → Asset → Amount → Bool
  boundary : Entity → List Entity
  convertsTo : Entity → Asset → Option Asset

/-- Real and distributional consequences of settling an obligation. **Out of scope.** This is a
marker for the empirical layer, not a model: no definition in this file uses it, and no theorem
here says anything about inflation, exchange rates, distribution, real resource use or interest
cost. In particular, "can self-settle" never means "can settle at no cost". [DD-7] -/
inductive SettlementEffect where
  | inflation
  | exchangeRate
  | distribution
  | realResourceUse
  | interestCost
  deriving DecidableEq, Repr

variable {E A : Type}

/-! ## Analysis -/

/-- The assets the debtor may have to deliver: the settlement asset and, if the creditor holds a
conversion right, the asset it converts into. [DD-6] -/
def requiredAssets (R : Regime E A) (o : Obligation E A) : List A :=
  match R.convertsTo o.creditor o.settlementAsset with
  | none => [o.settlementAsset]
  | some b => [o.settlementAsset, b]

/-- Some entity in the boundary can operationally create every required asset. -/
def HasCapacity (R : Regime E A) (o : Obligation E A) : Bool :=
  (requiredAssets R o).all fun a => (R.boundary o.debtor).any fun g => R.canCreate g a

/-- Some entity in the boundary has legal authority to create or obtain the amount of every
required asset. -/
def HasAuthority (R : Regime E A) (o : Obligation E A) : Bool :=
  (requiredAssets R o).all fun a => (R.boundary o.debtor).any fun g => R.legallyMay g a o.amount

/-- The handoff's `CanSelfSettle`: for every required asset, a **single** entity in the
boundary both can create it and may legally create or obtain the amount. Capacity in one entity
and authority in another do not combine. [DD-1] -/
def CanSelfSettle (R : Regime E A) (o : Obligation E A) : Bool :=
  (requiredAssets R o).all fun a =>
    (R.boundary o.debtor).any fun g => R.canCreate g a && R.legallyMay g a o.amount

/-- Whether the regime leaves a default cause open. Attribution rule: a shortage that exists only
because the law forbids creation is classed as `legalBar`, not `assetShortage`. [DD-4] -/
def admissible (R : Regime E A) (o : Obligation E A) : DefaultCause → Bool
  | .assetShortage => !HasCapacity R o
  | .legalBar => !HasAuthority R o
  | .choice => true

/-- The default causes the regime does not rule out, in a fixed order. -/
def possibleCauses (R : Regime E A) (o : Obligation E A) : List DefaultCause :=
  [DefaultCause.assetShortage, .legalBar, .choice].filter (admissible R o)

/-- Routes by which the debtor's side could obtain the settlement asset. [DD-8]

* `surplus`: taxes exceed spending, or assets are sold. Always formally available; whether it is
  achievable is empirical.
* `borrowing`: obtain the asset under legal authority (`HasAuthority`).
* `creation`: create the asset inside the boundary (`CanSelfSettle`). -/
inductive SettlementRoute where
  | surplus
  | borrowing
  | creation
  deriving DecidableEq, Repr

/-- Which settlement routes the regime makes formally available. -/
def routeAvailable (R : Regime E A) (o : Obligation E A) :
    SettlementRoute → Bool
  | .surplus => true
  | .borrowing => HasAuthority R o
  | .creation => CanSelfSettle R o

/-- The obligation *formally requires* a surplus when neither borrowing nor creation is
available. This is about logical necessity in the model, not about legal fiscal rules (tier T3,
not modelled here) or prudence. [DD-8] -/
def SurplusRequired (R : Regime E A) (o : Obligation E A) : Bool :=
  !routeAvailable R o .borrowing && !routeAvailable R o .creation

/-! ### Basic lemmas -/

theorem settlementAsset_mem_requiredAssets (R : Regime E A)
    (o : Obligation E A) : o.settlementAsset ∈ requiredAssets R o := by
  unfold requiredAssets
  split <;> simp

theorem converted_mem_requiredAssets {R : Regime E A} {o : Obligation E A}
    {b : A} (h : R.convertsTo o.creditor o.settlementAsset = some b) :
    b ∈ requiredAssets R o := by
  unfold requiredAssets
  rw [h]
  simp

theorem hasCapacity_of_canSelfSettle {R : Regime E A} {o : Obligation E A}
    (h : CanSelfSettle R o = true) : HasCapacity R o = true := by
  simp only [CanSelfSettle, HasCapacity, List.all_eq_true, List.any_eq_true,
    Bool.and_eq_true] at h ⊢
  intro a ha
  obtain ⟨g, hg, hc, _⟩ := h a ha
  exact ⟨g, hg, hc⟩

theorem hasAuthority_of_canSelfSettle {R : Regime E A} {o : Obligation E A}
    (h : CanSelfSettle R o = true) : HasAuthority R o = true := by
  simp only [CanSelfSettle, HasAuthority, List.all_eq_true, List.any_eq_true,
    Bool.and_eq_true] at h ⊢
  intro a ha
  obtain ⟨g, hg, _, hl⟩ := h a ha
  exact ⟨g, hg, hl⟩

/-- `choice` is never ruled out by the formal layer. The formal layer can narrow the causes of
default but cannot show that a willing debtor will pay. (Critic-side and MMT-side alike.) -/
theorem choice_always_admissible (R : Regime E A) (o : Obligation E A) :
    DefaultCause.choice ∈ possibleCauses R o := by
  simp [possibleCauses, admissible]

/-! ## (b) Self-settlement rules out asset-shortage default -/

/-- **(b), handoff form.** If a single entity in the debtor's consolidation boundary can create,
and may legally create or obtain, every asset the creditor can demand, default cannot be caused
by asset shortage. **Not implied:** that settlement is costless (`SettlementEffect`). -/
theorem no_assetShortage_of_canSelfSettle {R : Regime E A}
    {o : Obligation E A} (h : CanSelfSettle R o = true) :
    admissible R o .assetShortage = false := by
  simp [admissible, hasCapacity_of_canSelfSettle h]

/-- **(b), stronger form.** Under the attribution rule [DD-4], operational capacity alone already
rules out `assetShortage`. A missing legal authority then shows up as `legalBar`. -/
theorem no_assetShortage_of_hasCapacity {R : Regime E A}
    {o : Obligation E A} (h : HasCapacity R o = true) :
    admissible R o .assetShortage = false := by
  simp [admissible, h]

/-- Self-settlement leaves `choice` as the only possible cause. -/
theorem possibleCauses_of_canSelfSettle {R : Regime E A}
    {o : Obligation E A} (h : CanSelfSettle R o = true) :
    possibleCauses R o = [.choice] := by
  simp [possibleCauses, admissible, hasCapacity_of_canSelfSettle h,
    hasAuthority_of_canSelfSettle h]

/-! ## (e) Assets the debtor cannot create admit asset-shortage default -/

/-- **(e).** If no entity in the boundary can create the settlement asset, `assetShortage` is
admissible. This holds whatever else the debtor can create: issuing one's own currency does not
help with obligations payable in another asset. -/
theorem assetShortage_of_cannot_create_settlementAsset {R : Regime E A}
    {o : Obligation E A}
    (h : ∀ g ∈ R.boundary o.debtor, R.canCreate g o.settlementAsset = false) :
    admissible R o .assetShortage = true := by
  simp only [admissible, HasCapacity, Bool.not_eq_true', List.all_eq_false]
  refine ⟨o.settlementAsset, settlementAsset_mem_requiredAssets R o, ?_⟩
  intro hany
  obtain ⟨g, hg, hc⟩ := List.any_eq_true.mp hany
  simp [h g hg] at hc

/-- **(e), convertibility form.** If the creditor may demand conversion into an asset `b` that no
entity in the boundary can create, `assetShortage` is admissible, even when the settlement asset
itself is the debtor's own currency (e.g. dollars convertible into gold). -/
theorem assetShortage_of_convertible_into_uncreatable {R : Regime E A}
    {o : Obligation E A} {b : A}
    (hc : R.convertsTo o.creditor o.settlementAsset = some b)
    (h : ∀ g ∈ R.boundary o.debtor, R.canCreate g b = false) :
    admissible R o .assetShortage = true := by
  simp only [admissible, HasCapacity, Bool.not_eq_true', List.all_eq_false]
  refine ⟨b, converted_mem_requiredAssets hc, ?_⟩
  intro hany
  obtain ⟨g, hg, hcb⟩ := List.any_eq_true.mp hany
  simp [h g hg] at hcb

/-! ## (d) Obligations alone do not require a surplus -/

/-- **(d), MMT-side direction.** If the debtor can self-settle, a surplus is not formally
required. This says nothing about whether running deficits is wise (`SettlementEffect`). -/
theorem surplus_not_required_of_canSelfSettle {R : Regime E A}
    {o : Obligation E A} (h : CanSelfSettle R o = true) :
    SurplusRequired R o = false := by
  simp [SurplusRequired, routeAvailable, h]

/-- **(d), critic-side direction.** If the debtor can neither borrow nor create the asset, the
only formally available route is a surplus. -/
theorem surplus_required_of_no_authority {R : Regime E A}
    {o : Obligation E A} (h : HasAuthority R o = false) :
    SurplusRequired R o = true := by
  have hc : CanSelfSettle R o = false := by
    cases hs : CanSelfSettle R o with
    | false => rfl
    | true => simp [hasAuthority_of_canSelfSettle hs] at h
  simp [SurplusRequired, routeAvailable, h, hc]

/-! ## Concrete cases

Each case is a supplied input (tier T3), simplified on purpose. The comments say which parts are
modelling choices. Amounts are in billions of the denomination; dates are illustrative unless a
source is given. Sources are listed in `DESIGN_DECISIONS.md` [DD-10]. -/

namespace Cases

/-- Entities used in the cases. `usConsolidated` is a modelling device, the Treasury and the
Federal Reserve treated as one balance sheet [DD-1]. -/
inductive Entity where
  | usTreasury
  | federalReserve
  | usConsolidated
  | utah
  | italy
  | bancaDItalia
  | ecb
  | argentina
  | domesticPrivate
  | foreignOfficial
  deriving DecidableEq, Repr

/-- Assets used in the cases. -/
inductive Asset where
  | usd
  | eur
  | ars
  | gold
  deriving DecidableEq, Repr

open Entity Asset

/-! ### United States, December 2026 -/

/-- The US regime on 8 Dec 2026, with debt-limit `headroom` (billions of USD).
Modelling choices:
* The Fed can create dollars (reserves) [DD-5]. The Treasury alone cannot [DD-5, OQ].
* The Fed may not lend to or buy directly from the Treasury (Federal Reserve Act §14(b)), so it
  has no legal authority to create dollars *for the Treasury's settlement*.
* The Treasury, and the consolidated aggregate, may obtain dollars up to the statutory debt-limit
  headroom (31 U.S.C. §3101) [DD-2].
* `consolidated` chooses the boundary [DD-1]. -/
def usRegime (consolidated : Bool) (headroom : Amount) : Regime Entity Asset where
  date := 20261208
  canCreate g a := match g, a with
    | federalReserve, usd => true
    | usConsolidated, usd => true
    | _, _ => false
  legallyMay g a n := match g, a with
    | usTreasury, usd => decide (n ≤ headroom)
    | usConsolidated, usd => decide (n ≤ headroom)
    | _, _ => false
  boundary d := match d with
    | usTreasury => if consolidated then [usTreasury, usConsolidated] else [usTreasury]
    | d => [d]
  convertsTo _ _ := none

/-- The same facts, but consolidating the Treasury and the Fed **member by member** instead of
through an aggregate. Capacity sits with the Fed and authority with the Treasury, so they never
meet in one entity [DD-1]. -/
def usMemberwise (headroom : Amount) : Regime Entity Asset :=
  { usRegime false headroom with
    boundary := fun d => match d with
      | usTreasury => [usTreasury, federalReserve]
      | d => [d] }

/-- A Treasury obligation, in dollars, whose settlement needs `n` billion of new dollars
(net new issuance). Maturity date illustrative. -/
def usBond (n : Amount) : Obligation Entity Asset where
  debtor := usTreasury
  creditor := domesticPrivate
  denomination := usd
  settlementAsset := usd
  amount := n
  due := 20270301

/-- Debt-limit headroom on 30 Oct 2026, in billions: limit $41.1T minus debt subject to limit
about $40.33T (handoff §3; to be checked against the Treasury's Monthly Statement) [DD-10]. -/
def headroomOct2026 : Amount := 770

/-! ### United States, 1970 (gold convertibility) and 1972 -/

/-- The US regime in 1970. Dollars held by foreign official institutions are convertible into
gold at the Treasury; nobody in the boundary can create gold. `headroom` as before. The
convertibility window closed on 15 Aug 1971. -/
def us1970 (headroom : Amount) : Regime Entity Asset :=
  { usRegime true headroom with
    date := 19700101
    convertsTo := fun c a => match c, a with
      | foreignOfficial, usd => some gold
      | _, _ => none }

/-- The US regime in 1972, after convertibility ended. -/
def us1972 (headroom : Amount) : Regime Entity Asset :=
  { usRegime true headroom with date := 19720101 }

/-- A Treasury obligation in dollars held by a foreign official institution. -/
def usBondForeignOfficial (n : Amount) : Obligation Entity Asset :=
  { usBond n with creditor := foreignOfficial, due := 19710301 }

/-! ### Utah state bonds -/

/-- Utah: cannot create dollars; may borrow up to its constitutional and statutory debt limit
`limit` (Utah Constitution art. XIV) [DD-10]. -/
def utahRegime (limit : Amount) : Regime Entity Asset where
  date := 20261208
  canCreate _ _ := false
  legallyMay g a n := match g, a with
    | utah, usd => decide (n ≤ limit)
    | _, _ => false
  boundary d := [d]
  convertsTo _ _ := none

def utahBond (n : Amount) : Obligation Entity Asset where
  debtor := utah
  creditor := domesticPrivate
  denomination := usd
  settlementAsset := usd
  amount := n
  due := 20270601

/-! ### Italy in the euro area -/

/-- Italy: owes euros; neither Italy nor the Banca d'Italia can create euros on its own
initiative (Eurosystem decisions; TFEU art. 123 bans monetary financing). `backstop` is a
**contingent premise**: if true, the ECB is placed inside Italy's boundary *and* treated as
legally authorised (e.g. a TPI activation). It is an input, not a claim that the ECB will act
[DD-1, OQ]. -/
def italyRegime (backstop : Bool) (limit : Amount) : Regime Entity Asset where
  date := 20261208
  canCreate g a := match g, a with
    | ecb, eur => true
    | _, _ => false
  legallyMay g a n := match g, a with
    | italy, eur => decide (n ≤ limit)
    | ecb, eur => backstop
    | _, _ => false
  boundary d := match d with
    | italy => if backstop then [italy, bancaDItalia, ecb] else [italy, bancaDItalia]
    | d => [d]
  convertsTo _ _ := none

def btp (n : Amount) : Obligation Entity Asset where
  debtor := italy
  creditor := domesticPrivate
  denomination := eur
  settlementAsset := eur
  amount := n
  due := 20270915

/-! ### Argentina: dollar and peso bonds -/

/-- Argentina (treated as consolidated with its central bank): can create pesos, cannot create
dollars; may obtain dollars or pesos up to the authorised amount `limit`. -/
def argentinaRegime (limit : Amount) : Regime Entity Asset where
  date := 20261208
  canCreate g a := match g, a with
    | argentina, ars => true
    | _, _ => false
  legallyMay g a n := match g, a with
    | argentina, usd => decide (n ≤ limit)
    | argentina, ars => decide (n ≤ limit)
    | _, _ => false
  boundary d := [d]
  convertsTo _ _ := none

def argentinaBond (asset : Asset) (n : Amount) : Obligation Entity Asset where
  debtor := argentina
  creditor := domesticPrivate
  denomination := asset
  settlementAsset := asset
  amount := n
  due := 20270709

/-! ### Case results, checked by `decide` -/

-- US consolidated, within headroom: only `choice`.
theorem us_consolidated_within_headroom : possibleCauses (usRegime true headroomOct2026) (usBond 500) = [.choice] := by decide
-- US consolidated, beyond headroom: capacity but no authority.
theorem us_consolidated_beyond_headroom : possibleCauses (usRegime true headroomOct2026) (usBond 1000) = [.legalBar, .choice] := by
  decide
-- US Treasury alone (unconsolidated), beyond headroom: all three.
theorem us_treasury_alone_beyond_headroom : possibleCauses (usRegime false headroomOct2026) (usBond 1000) =
    [.assetShortage, .legalBar, .choice] := by decide
-- US Treasury alone, within headroom: no capacity, so asset shortage is still admissible.
theorem us_treasury_alone_within_headroom : possibleCauses (usRegime false headroomOct2026) (usBond 500) =
    [.assetShortage, .choice] := by decide
-- US member-by-member consolidation: capacity (Fed) and authority (Treasury) never meet.
theorem us_memberwise_not_selfSettling : CanSelfSettle (usMemberwise headroomOct2026) (usBond 500) = false := by decide
-- US 1970, foreign official holder: gold convertibility admits asset shortage.
theorem us1970_foreign_official : possibleCauses (us1970 headroomOct2026) (usBondForeignOfficial 500) =
    [.assetShortage, .legalBar, .choice] := by decide
-- US 1970, domestic holder: no conversion right, so no asset shortage.
theorem us1970_domestic : possibleCauses (us1970 headroomOct2026) (usBond 500) = [.choice] := by decide
-- US 1972, foreign official holder: convertibility has ended.
theorem us1972_foreign_official : possibleCauses (us1972 headroomOct2026) (usBondForeignOfficial 500) = [.choice] := by
  decide

/-! ### Case results for every parameter value -/

theorem utah_within_limit {limit n : Amount} (h : n ≤ limit) :
    possibleCauses (utahRegime limit) (utahBond n) = [.assetShortage, .choice] := by
  simp [possibleCauses, admissible, HasCapacity, HasAuthority, requiredAssets, utahRegime,
    utahBond, h]

theorem utah_beyond_limit {limit n : Amount} (h : limit < n) :
    possibleCauses (utahRegime limit) (utahBond n) = [.assetShortage, .legalBar, .choice] := by
  simp [possibleCauses, admissible, HasCapacity, HasAuthority, requiredAssets, utahRegime,
    utahBond, Nat.not_le.mpr h]

theorem italy_no_backstop {limit n : Amount} (h : limit < n) :
    possibleCauses (italyRegime false limit) (btp n) = [.assetShortage, .legalBar, .choice] := by
  simp [possibleCauses, admissible, HasCapacity, HasAuthority, requiredAssets, italyRegime, btp,
    Nat.not_le.mpr h]

/-- Under the contingent backstop premise, only `choice` remains, whatever the amount. The result
is exactly as strong as the premise. -/
theorem italy_with_backstop (limit n : Amount) :
    possibleCauses (italyRegime true limit) (btp n) = [.choice] := by
  simp [possibleCauses, admissible, HasCapacity, HasAuthority, requiredAssets, italyRegime, btp]

theorem argentina_dollar_beyond_limit {limit n : Amount} (h : limit < n) :
    possibleCauses (argentinaRegime limit) (argentinaBond usd n) =
      [.assetShortage, .legalBar, .choice] := by
  simp [possibleCauses, admissible, HasCapacity, HasAuthority, requiredAssets, argentinaRegime,
    argentinaBond, Nat.not_le.mpr h]

theorem argentina_peso_within_limit {limit n : Amount} (h : n ≤ limit) :
    possibleCauses (argentinaRegime limit) (argentinaBond ars n) = [.choice] := by
  simp [possibleCauses, admissible, HasCapacity, HasAuthority, requiredAssets, argentinaRegime,
    argentinaBond, h]

end Cases

/-! ## (a), (c), (e), (f): existence results, using the cases as witnesses -/

open Cases Cases.Entity Cases.Asset

/-- **(a), MMT-side direction.** An outstanding obligation does not by itself imply that
asset-shortage default is possible ("insolvency" read narrowly as an asset shortage) [DD-4]. -/
theorem obligation_not_imply_assetShortage :
    ∃ (R : Regime Cases.Entity Cases.Asset) (o : Obligation Cases.Entity Cases.Asset),
      admissible R o .assetShortage = false :=
  ⟨usRegime true headroomOct2026, usBond 500, by decide⟩

/-- **(a), critic-side direction.** Nor does an outstanding obligation rule asset-shortage
default out: whether it is possible depends on the regime, not on the obligation. -/
theorem obligation_not_imply_no_assetShortage :
    ∃ (R : Regime Cases.Entity Cases.Asset) (o : Obligation Cases.Entity Cases.Asset),
      admissible R o .assetShortage = true :=
  ⟨utahRegime 0, utahBond 1, by decide⟩

/-- **(c).** Issuance capacity does not imply legal authority: the consolidated US can create
dollars, yet beyond the debt-limit headroom `legalBar` remains admissible. -/
theorem capacity_not_imply_authority :
    ∃ (R : Regime Cases.Entity Cases.Asset) (o : Obligation Cases.Entity Cases.Asset),
      HasCapacity R o = true ∧ admissible R o .legalBar = true :=
  ⟨usRegime true headroomOct2026, usBond 1000, by decide, by decide⟩

/-- **(c), general form.** No theorem can derive authority from capacity, because a regime may
assign them independently. -/
theorem not_forall_capacity_implies_authority :
    ¬ ∀ (R : Regime Cases.Entity Cases.Asset) (o : Obligation Cases.Entity Cases.Asset),
      HasCapacity R o = true → HasAuthority R o = true := by
  intro h
  have := h (usRegime true headroomOct2026) (usBond 1000) (by decide)
  revert this
  decide

/-- **(d), witnesses.** Obligations exist with no formal surplus requirement (US consolidated,
within headroom), and with one (Utah beyond its limit). The difference comes from the regime. -/
theorem surplusRequired_depends_on_regime :
    SurplusRequired (usRegime true headroomOct2026) (usBond 500) = false ∧
      SurplusRequired (utahRegime 0) (utahBond 1) = true := by
  decide

/-- **(e), own-currency issuer.** Argentina can create pesos, yet a dollar obligation admits
asset-shortage default. -/
theorem own_currency_issuer_can_face_assetShortage :
    (argentinaRegime 0).canCreate argentina ars = true ∧
      admissible (argentinaRegime 0) (argentinaBond usd 1) .assetShortage = true := by
  decide

/-- **(f).** Consolidation changes conclusions: two regimes that differ **only** in the
consolidation boundary give different answers for the same obligation. -/
theorem consolidation_changes_conclusion :
    ∃ (R : Regime Cases.Entity Cases.Asset) (o : Obligation Cases.Entity Cases.Asset)
      (b : Cases.Entity → List Cases.Entity),
      CanSelfSettle R o = true ∧ CanSelfSettle { R with boundary := b } o = false :=
  ⟨usRegime true headroomOct2026, usBond 500, (usRegime false headroomOct2026).boundary,
    by decide, by decide⟩

/-- **(f), critic-side refinement.** Even *with* consolidation, the answer depends on how it is
done: putting the Fed inside the Treasury's boundary as a separate member does not give
self-settlement, because the Fed has the capacity and the Treasury has the authority. Only the
aggregate convention does. Consolidation is a modelling choice [DD-1]. -/
theorem consolidation_convention_matters :
    CanSelfSettle (usRegime true headroomOct2026) (usBond 500) = true ∧
      CanSelfSettle (usMemberwise headroomOct2026) (usBond 500) = false := by
  decide

/-- **Dated regimes.** The same kind of obligation to the same kind of creditor admits
asset-shortage default in 1970 and not in 1972. Monetary sovereignty, in this sense, is an
institutional fact (T3) that can be acquired and lost. -/
theorem selfSettlement_depends_on_date :
    admissible (us1970 headroomOct2026) (usBondForeignOfficial 500) .assetShortage = true ∧
      admissible (us1972 headroomOct2026) (usBondForeignOfficial 500) .assetShortage = false := by
  decide

end FormalEconomics.MonetaryObligations
