/-
Copyright (c) 2026 Chris Paul. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: Chris Paul
-/

/-!
# Milestone 2 experiment (revised in Milestone 3): where an MMT/FTPL disagreement lives

**Status: experimental and isolated.** Imports nothing from Formal Economics and is not part of
the default `FormalEconomics` library target. It does not touch `MonetaryObligations.lean`.
Check it with

    cd lean && lake build FormalEconomics.Experimental.Disagreement

**Revision history.** The Milestone 2 version (git tag `m2-original`) used natural numbers and
truncating `Nat` division. The Milestone 2 review (findings Lean-1, Lean-2, Lean-3, SA-7 and the
`CTRL-A`/`CTRL-C` remarks) showed that this produced artefacts: the "passive" rule `P ↦ B / P`
had a *unique* equilibrium at `B = 1`, failed at non-divisors, and `active_unique` proved
uniqueness without existence. This revision:

* works over core Lean's `Rat` (exact rationals, no Mathlib, no rounding);
* proves existence *and* uniqueness for the active rule, and equilibrium at *every* positive
  price for the passive rule;
* adds a third reading of "inflation" (accelerating), because the MMT sources move between
  three senses (finding PS-5);
* makes the stock/flow premise of the sectoral-balance control explicit (no revaluation);
* replaces "price fixed below capacity" by mark-up pricing on unit costs, so the impact
  incompatibility holds only when unit costs and the mark-up are unchanged.

Theorem names cited by `research/milestone-2/claims/*.yaml` are kept where the revised theorem
proves the corrected version of the same statement. What each theorem does and does not
support is recorded in `research/milestone-2/lean_correspondence.yaml`.

None of these results says which theory is true. They locate *where* a disagreement sits.
-/

namespace FormalEconomics.Experimental.Disagreement

/-! ## 1. Determinacy comes from the fiscal rule, not from the equation

One-period model of Cochrane's §1.1: inherited nominal debt `B`, price level `P > 0`, real
primary surplus `s`, all rational. Equilibrium condition (Cochrane (1.1)/(1.14)) in nominal
form: `B = P * s`. A *fiscal rule* says how `s` responds to `P`. -/

namespace Determinacy

def Equilibrium (B P s : Rat) : Prop := B = P * s

def IsEq (B : Rat) (rule : Rat → Rat) (P : Rat) : Prop := 0 < P ∧ Equilibrium B P (rule P)

/-- "Active" rule in the simplest form: the real surplus does not respond to the price level. -/
def constantRule (s : Rat) : Rat → Rat := fun _ => s

/-- Active rule: an equilibrium exists (`P = B / s`) and it is the only one. Revised: the
Milestone 2 version proved uniqueness only. -/
theorem active_exists_unique {B s : Rat} (hB : 0 < B) (hs : 0 < s) :
    IsEq B (constantRule s) (B / s) ∧ ∀ P, IsEq B (constantRule s) P → P = B / s := by
  refine ⟨⟨?_, ?_⟩, ?_⟩
  · rw [Rat.div_def]; exact Rat.mul_pos hB (Rat.inv_pos.mpr hs)
  · unfold Equilibrium constantRule; grind
  · intro P ⟨_, h⟩
    unfold Equilibrium constantRule at h
    grind

/-- Uniqueness alone (kept under its Milestone 2 name for the claim records). -/
theorem active_unique {B s P₁ P₂ : Rat} (hs : 0 < s)
    (h₁ : IsEq B (constantRule s) P₁) (h₂ : IsEq B (constantRule s) P₂) : P₁ = P₂ := by
  unfold IsEq Equilibrium constantRule at h₁ h₂
  have h : P₁ * s = P₂ * s := by rw [← h₁.2, ← h₂.2]
  have hs' : s ≠ 0 := by grind
  have e1 : P₁ = P₁ * s / s := by grind
  have e2 : P₂ = P₂ * s / s := by grind
  rw [e1, e2, h]

/-- "Passive" rule: the surplus is set to whatever makes the equation hold (Cochrane (1.16),
`s₁ = B₀/P₁`). -/
def passiveRule (B : Rat) : Rat → Rat := fun P => B / P

/-- Under the passive rule *every* positive price level is an equilibrium. Revised: no
divisibility artefact; holds for every `B`, including `B = 1`. -/
theorem passive_every_price (B P : Rat) (hP : 0 < P) : IsEq B (passiveRule B) P := by
  refine ⟨hP, ?_⟩
  unfold Equilibrium passiveRule
  grind

/-- Kept name: three distinct prices (including the non-divisor 3) are equilibria for `B = 4`. -/
theorem passive_indeterminate :
    IsEq 4 (passiveRule 4) 1 ∧ IsEq 4 (passiveRule 4) 3 ∧ IsEq 4 (passiveRule 4) 4 :=
  ⟨passive_every_price 4 1 (by grind), passive_every_price 4 3 (by grind),
   passive_every_price 4 4 (by grind)⟩

/-- Same `B`, same equation, two rules: with the constant rule `s = 2` the unique equilibrium
is `P = 2`; with the passive rule `P = 1` and `P = 3` are also equilibria. -/
theorem same_equation_different_rule :
    IsEq 4 (constantRule 2) 2 ∧ (∀ P, IsEq 4 (constantRule 2) P → P = 2) ∧
    IsEq 4 (passiveRule 4) 1 ∧ IsEq 4 (passiveRule 4) 3 := by
  have h := active_exists_unique (B := 4) (s := 2) (by grind) (by grind)
  have e : (4 : Rat) / 2 = 2 := by grind
  rw [e] at h
  exact ⟨h.1, h.2, passive_every_price 4 1 (by grind), passive_every_price 4 3 (by grind)⟩

end Determinacy

/-! ## 2. Residual inference makes a closure unfalsifiable on the observation it was fitted to

Observed: inherited nominal claims `debt`, nominal expenditure `spend`, price index `price`.
A valuation closure needs real backing `S`; a goods-market closure needs real output `Y`.
Neither is in the observation. Revised: rational quantities, no divisibility side condition. -/

namespace Residual

structure Obs where
  debt : Rat
  spend : Rat
  price : Rat

/-- Valuation closure (FTPL reading): `debt / price = S`. -/
def ValuationFits (o : Obs) (S : Rat) : Prop := o.debt = o.price * S

/-- Goods-market closure (demand-relative-to-capacity reading): `spend / price = Y`. -/
def GoodsFits (o : Obs) (Y : Rat) : Prop := o.spend = o.price * Y

/-- Astra's observation: claims 100, expenditure 100, price 1.25. -/
def astra : Obs := { debt := 100, spend := 100, price := 5 / 4 }

theorem both_closures_fit : ValuationFits astra 80 ∧ GoodsFits astra 80 := by
  unfold ValuationFits GoodsFits astra; grind

/-- Backing defined as the residual `debt / price` fits *every* observation with nonzero price. -/
theorem residual_backing_always_fits (o : Obs) (hp : o.price ≠ 0) :
    ValuationFits o (o.debt / o.price) := by
  unfold ValuationFits; grind

theorem residual_capacity_always_fits (o : Obs) (hp : o.price ≠ 0) :
    GoodsFits o (o.spend / o.price) := by
  unfold GoodsFits; grind

/-- An independent measurement can refute: at most one value of backing fits. -/
theorem backing_measure_can_refute (o : Obs) (hp : o.price ≠ 0) {S₁ S₂ : Rat}
    (h₁ : ValuationFits o S₁) (hne : S₁ ≠ S₂) : ¬ ValuationFits o S₂ := by
  intro h₂
  unfold ValuationFits at h₁ h₂
  have h := h₁.symm.trans h₂
  apply hne
  have e1 : S₁ = o.price * S₁ / o.price := by grind
  have e2 : S₂ = o.price * S₂ / o.price := by grind
  rw [e1, e2, h]

theorem separation_example : ¬ ValuationFits astra 90 ∧ GoodsFits astra 80 := by
  unfold ValuationFits GoodsFits astra; grind

end Residual

/-! ## 3–5. Control comparisons -/

namespace Controls

/-! ### 3. Same word, different meanings: three senses of "inflation"

* period change (Cochrane's usage): the price level rose in some period of the window;
* continuous rise (MWW §11.2, Kelton p. 46): it rose in every period, and the window has at
  least two periods. This is the strict reading; it is a modelling choice (finding Lean-3);
* accelerating (Kelton p. 45, MWW §11.8, the NAIRU vocabulary): the period inflation *rate*
  rose in every period.

MWW §11.2 themselves contrast a steady rate with an accelerating one. -/

namespace Definitions

def SomePeriodInflation (P : Nat → Rat) (n : Nat) : Prop := ∃ t, t < n ∧ P t < P (t + 1)

def ContinuousRise (P : Nat → Rat) (n : Nat) : Prop := 2 ≤ n ∧ ∀ t, t < n → P t < P (t + 1)

/-- Period growth factor `P(t+1)/P(t)`. -/
def growth (P : Nat → Rat) (t : Nat) : Rat := P (t + 1) / P t

/-- Accelerating: the growth factor rises every period of the window. -/
def Accelerating (P : Nat → Rat) (n : Nat) : Prop := 2 ≤ n ∧ ∀ t, t + 1 < n → growth P t < growth P (t + 1)

/-- A one-time level jump: 100, 100, 150, 150, 150. -/
def jump : Nat → Rat := fun t => if t < 2 then 100 else 150

theorem same_word_different_truth :
    SomePeriodInflation jump 4 ∧ ¬ ContinuousRise jump 4 := by
  refine ⟨⟨1, by decide, ?_⟩, ?_⟩
  · simp [jump]; grind
  · intro ⟨_, h⟩
    have := h 0 (by decide)
    simp [jump] at this

theorem continuous_implies_some (P : Nat → Rat) (n : Nat) (h : ContinuousRise P n) :
    SomePeriodInflation P n :=
  ⟨0, by have := h.1; omega, h.2 0 (by have := h.1; omega)⟩

/-- A steady 10% per period path: 100, 110, 121. -/
def steady : Nat → Rat := fun t => if t = 0 then 100 else if t = 1 then 110 else 121

/-- Second control for "inflation": the same steady 10% path *is* inflation in the
continuous-rise sense and is *not* inflation in the accelerating sense. A forecast that
prices "won't accelerate" is therefore not a forecast that "there will be no inflation". -/
theorem continuous_but_not_accelerating :
    ContinuousRise steady 2 ∧ ¬ Accelerating steady 2 := by
  refine ⟨⟨Nat.le_refl 2, ?_⟩, ?_⟩
  · intro t ht
    have : t = 0 ∨ t = 1 := by omega
    rcases this with rfl | rfl <;> simp [steady] <;> grind
  · intro ⟨_, h⟩
    have h0 := h 0 (by decide)
    simp [growth, steady] at h0
    grind

end Definitions

/-! ### 4. Different words, same content — once the stock/flow premise is stated

Wording A (stock): "the government deficit adds exactly that amount of net financial assets
to the non-government sector". Wording B (flow): "the two sectors' financial balances sum to
zero". The change in non-government net financial assets equals its financial balance plus
revaluations. The wordings are equivalent **only** when revaluations are zero (finding SA on
`CTRL-A`). -/

namespace Accounting

/-- Flow wording. -/
def BalancesSumToZero (gov nonGov : Int) : Prop := gov + nonGov = 0

/-- Stock wording: the change in non-government net financial assets equals the deficit. -/
def DeficitAddsNFA (gov nonGov reval : Int) : Prop := nonGov + reval = -gov

theorem wordings_equivalent (gov nonGov : Int) :
    BalancesSumToZero gov nonGov ↔ DeficitAddsNFA gov nonGov 0 := by
  unfold BalancesSumToZero DeficitAddsNFA; omega

/-- With a revaluation, the flow wording holds and the stock wording fails. -/
theorem wordings_differ_with_revaluation :
    BalancesSumToZero (-10) 10 ∧ ¬ DeficitAddsNFA (-10) 10 5 := by
  unfold BalancesSumToZero DeficitAddsNFA; omega

end Accounting

/-! ### 5. Similar words, incompatible content — and when they stop being incompatible

Same intervention: an unbacked deficit-financed transfer with real backing fixed. Closure F:
frictionless flexible-price valuation (Cochrane ch. 1–2). Closure M: mark-up pricing on unit
labour cost, `P = (1 + m) · ulc` (MWW §8.4–8.5), with the mark-up not responding to demand
below capacity. Revised: Milestone 2 wrote closure M as "the price does not move", which
silently assumed unit costs were also unchanged. -/

namespace Closures

structure ImpactScenario where
  p0 : Rat
  p1 : Rat
  debt0 : Rat
  debt1 : Rat
  backing : Rat
  output : Rat
  capacity : Rat
  markup0 : Rat
  markup1 : Rat
  ulc0 : Rat
  ulc1 : Rat

def FlexValuation (x : ImpactScenario) : Prop :=
  x.debt0 = x.p0 * x.backing ∧ x.debt1 = x.p1 * x.backing

/-- Mark-up pricing in both periods, mark-up unresponsive to demand below capacity. -/
def MarkupBelowCapacity (x : ImpactScenario) : Prop :=
  x.p0 = (1 + x.markup0) * x.ulc0 ∧ x.p1 = (1 + x.markup1) * x.ulc1 ∧
  (x.output < x.capacity → x.markup1 = x.markup0)

/-- Incompatible when there is a positive unbacked transfer, slack, positive backing **and
unchanged unit labour cost**. -/
theorem closures_incompatible (x : ImpactScenario)
    (htransfer : x.debt0 < x.debt1) (hslack : x.output < x.capacity)
    (hulc : x.ulc1 = x.ulc0) :
    ¬ (FlexValuation x ∧ MarkupBelowCapacity x) := by
  intro ⟨⟨h0, h1⟩, ⟨m0, m1, hm⟩⟩
  have hmk := hm hslack
  have hp : x.p1 = x.p0 := by rw [m1, m0, hmk, hulc]
  rw [hp] at h1
  grind

/-- Each closure is satisfiable on its own. -/
def flexWitness : ImpactScenario :=
  { p0 := 1, p1 := 5/4, debt0 := 80, debt1 := 100, backing := 80, output := 90,
    capacity := 100, markup0 := 1/4, markup1 := 1/4, ulc0 := 4/5, ulc1 := 1 }

def markupWitness : ImpactScenario :=
  { flexWitness with p1 := 1, ulc1 := 4/5 }

theorem each_closure_satisfiable :
    FlexValuation flexWitness ∧ MarkupBelowCapacity markupWitness := by
  refine ⟨?_, ?_⟩
  · unfold FlexValuation flexWitness; grind
  · unfold MarkupBelowCapacity markupWitness flexWitness; grind

/-- New (finding Lean-1 on `FixedMarkupBelowCapacity`): with a unit-cost rise of the right size
(wages or imported inputs), the *same* scenario satisfies both closures. The incompatibility
proved above is an incompatibility given "no cost change", not between the schools. -/
theorem compatible_with_cost_shock :
    FlexValuation flexWitness ∧ MarkupBelowCapacity flexWitness ∧
    flexWitness.output < flexWitness.capacity ∧ flexWitness.debt0 < flexWitness.debt1 := by
  unfold FlexValuation MarkupBelowCapacity flexWitness; grind

end Closures

end Controls

end FormalEconomics.Experimental.Disagreement
