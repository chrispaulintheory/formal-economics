/-
Copyright (c) 2026 Chris Paul. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: Chris Paul
-/

/-!
# Milestone 2 experiment: where an MMT/FTPL disagreement does and does not live

**Status: experimental and isolated.** This file imports nothing from Formal Economics and is
not part of the default `FormalEconomics` library target. It does not touch or depend on
`MonetaryObligations.lean`. Check it with

    cd lean && lake env lean FormalEconomics/Experimental/Disagreement.lean

Core Lean only (no Mathlib). Quantities are natural numbers or integers in fixed units, and
prices are index values times 100 (so 125 means 1.25). That choice avoids a Mathlib dependency;
it is a modelling convenience, not an economic claim.

Each section answers a question that prose alone left open in
`research/milestone-2/MMT_FTPL_DISAGREEMENT_MAP.md`. None of these results says anything about
which theory is true. They locate *where* a disagreement sits: in a definition, in an accounting
identity, in a policy-rule premise, in a residual inference, or in a closure assumption.

1. `Determinacy`: the debt-valuation equation alone does not pin down the price level; the
   policy-rule premise does (Cochrane 2023 draft, §1.8, pp. 15–17).
2. `Residual`: an unobservable inferred as a residual from the same outcome cannot be refuted by
   that outcome, for either school's closure; an independent measurement can.
3. `Controls.Definitions`: the same sentence "this episode was inflation" has different truth
   values under the two sources' explicit definitions of "inflation" (type 1, same word).
4. `Controls.Accounting`: two differently worded sectoral-balance claims are logically
   equivalent (type 2, different words, same content).
5. `Controls.Closures`: two similarly worded impact predictions are jointly unsatisfiable under
   the same intervention (type 9, genuine incompatibility of closures, not of schools).
-/

namespace FormalEconomics.Experimental.Disagreement

/-! ## 1. Determinacy comes from the fiscal rule, not from the equation

One-period model of Cochrane's §1.1: inherited nominal debt `B`, price level `P > 0`, real
primary surplus `s`. The equilibrium condition (Cochrane's (1.1)/(1.14)) is written in nominal
form, `B = P * s`, to stay in `Nat`. A *fiscal rule* says how `s` responds to `P`. -/

namespace Determinacy

/-- Cochrane's equilibrium condition (1.14), nominal form: cash printed to redeem the debt is
all soaked up by the surplus. -/
def Equilibrium (B P s : Nat) : Prop := B = P * s

/-- A price level `P` is an equilibrium under fiscal rule `rule` if the condition holds with
the surplus the rule chooses at that price level. -/
def IsEq (B : Nat) (rule : Nat → Nat) (P : Nat) : Prop := 0 < P ∧ Equilibrium B P (rule P)

instance (B : Nat) (rule : Nat → Nat) (P : Nat) : Decidable (IsEq B rule P) :=
  inferInstanceAs (Decidable (0 < P ∧ B = P * rule P))

/-- "Active" rule in the simplest form: the real surplus does not respond to the price level. -/
def constantRule (s : Nat) : Nat → Nat := fun _ => s

/-- With a non-responsive surplus `s > 0`, there is at most one equilibrium price level.
This is the content usually summarised as "the fiscal theory determines the price level". -/
theorem active_unique {B s P₁ P₂ : Nat} (hs : 0 < s)
    (h₁ : IsEq B (constantRule s) P₁) (h₂ : IsEq B (constantRule s) P₂) : P₁ = P₂ := by
  unfold IsEq Equilibrium constantRule at h₁ h₂
  have h : P₁ * s = P₂ * s := by rw [← h₁.2, ← h₂.2]
  exact Nat.eq_of_mul_eq_mul_right hs h

/-- A "passive" rule chooses the surplus that makes the equation hold at whatever price level
occurs (Cochrane's (1.16), `s₁ = B₀/P₁`). Here, for `B = 4`, the rule `P ↦ 4 / P` validates
three distinct price levels: the same equation, a different rule, and no determination. -/
def passiveRule (B : Nat) : Nat → Nat := fun P => B / P

theorem passive_indeterminate :
    IsEq 4 (passiveRule 4) 1 ∧ IsEq 4 (passiveRule 4) 2 ∧ IsEq 4 (passiveRule 4) 4 := by
  decide

/-- Same `B`, same equation, two rules, two answers: with the constant rule `s = 2` the only
equilibrium among these candidates is `P = 2`; with the passive rule all three are equilibria.
So any disagreement about "what determines `P`" is a disagreement about the rule premise
(and about off-equilibrium behaviour), not about the equation. -/
theorem same_equation_different_rule :
    IsEq 4 (constantRule 2) 2 ∧ ¬ IsEq 4 (constantRule 2) 1 ∧ ¬ IsEq 4 (constantRule 2) 4 ∧
    IsEq 4 (passiveRule 4) 1 ∧ IsEq 4 (passiveRule 4) 4 := by
  decide

end Determinacy

/-! ## 2. Residual inference makes a closure unfalsifiable on the observation it was fitted to

Astra's example (ANATOMY_OF_ECONOMIC_DISAGREEMENT.md, "A numerical example of
underidentification"), generalised. Observed: inherited nominal claims `debt`, nominal
expenditure `spend`, price index `price` (×100). A valuation closure needs real backing `S`;
a goods-market closure needs real output or capacity `Y`. Neither `S` nor `Y` is in the
observation. -/

namespace Residual

structure Obs where
  debt : Nat
  spend : Nat
  price : Nat
  deriving DecidableEq

/-- Valuation closure (FTPL reading): `debt / price = S`, in ×100 units. -/
def ValuationFits (o : Obs) (S : Nat) : Prop := o.debt * 100 = o.price * S

/-- Goods-market closure (demand-relative-to-capacity reading): `spend / price = Y`. -/
def GoodsFits (o : Obs) (Y : Nat) : Prop := o.spend * 100 = o.price * Y

instance (o : Obs) (S : Nat) : Decidable (ValuationFits o S) := inferInstanceAs (Decidable (_ = _))
instance (o : Obs) (Y : Nat) : Decidable (GoodsFits o Y) := inferInstanceAs (Decidable (_ = _))

/-- Astra's observation: claims 100, expenditure 100, price 1.25. Backing 80 and output 80 fit
simultaneously. One observation, two closures, no contradiction. -/
def astra : Obs := { debt := 100, spend := 100, price := 125 }

theorem both_closures_fit : ValuationFits astra 80 ∧ GoodsFits astra 80 := by decide

/-- If backing is *defined* as the residual `debt*100/price`, the valuation closure fits every
observation whose price divides the scaled debt. The fit is guaranteed by construction, so it is
not evidence. The same holds for capacity inferred as `spend*100/price`. -/
theorem residual_backing_always_fits (o : Obs) (h : o.price ∣ o.debt * 100) :
    ValuationFits o (o.debt * 100 / o.price) := by
  unfold ValuationFits
  exact (Nat.mul_div_cancel' h).symm

theorem residual_capacity_always_fits (o : Obs) (h : o.price ∣ o.spend * 100) :
    GoodsFits o (o.spend * 100 / o.price) := by
  unfold GoodsFits
  exact (Nat.mul_div_cancel' h).symm

/-- An *independent* measurement breaks the symmetry. With positive price, at most one value of
backing fits; a different independently measured value refutes the valuation closure on this
observation. -/
theorem backing_measure_can_refute (o : Obs) (hp : 0 < o.price) {S₁ S₂ : Nat}
    (h₁ : ValuationFits o S₁) (hne : S₁ ≠ S₂) : ¬ ValuationFits o S₂ := by
  intro h₂
  unfold ValuationFits at h₁ h₂
  exact hne (Nat.eq_of_mul_eq_mul_left hp (h₁.symm.trans h₂))

/-- Example: independently measured backing 90 refutes the valuation closure on Astra's
observation, while independently measured output 80 leaves the goods closure standing.
The asymmetry comes entirely from the measurements, not from the theories' wording. -/
theorem separation_example : ¬ ValuationFits astra 90 ∧ GoodsFits astra 80 := by decide

end Residual

/-! ## 3–5. Control comparisons (requested by Chris, 8 Dec 2026)

The controls test whether the method can tell a verbal difference from a substantive one. -/

namespace Controls

/-! ### 3. Same word, different meaning: "inflation"

Mitchell, Wray and Watts (2016, §11.2): "Inflation is the continuous rise in the price level
... A once-off price rise is not an inflationary episode." Cochrane (2023 draft) works with
period inflation `P_t / P_{t-1}`; a one-time price-level jump is one period of inflation
(see also MONETARY_ECONOMICS_COMPARISON.md). Both are modelled over a finite window of a price
path. -/

namespace Definitions

/-- Period-inflation reading: the price level rose in at least one period of the window
`[0, n)`. -/
def SomePeriodInflation (P : Nat → Nat) (n : Nat) : Prop := ∃ t, t < n ∧ P t < P (t + 1)

/-- Continuous-rise reading (MWW §11.2): the price level rose in every period of the window,
and the window has at least two periods (a once-off rise does not count). -/
def ContinuousRise (P : Nat → Nat) (n : Nat) : Prop := 2 ≤ n ∧ ∀ t, t < n → P t < P (t + 1)

instance (P : Nat → Nat) (n : Nat) : Decidable (SomePeriodInflation P n) :=
  inferInstanceAs (Decidable (∃ t, t < n ∧ _))
instance (P : Nat → Nat) (n : Nat) : Decidable (ContinuousRise P n) :=
  inferInstanceAs (Decidable (_ ∧ ∀ t, t < n → _))

/-- A one-time level jump: 100, 100, 150, 150, 150. -/
def jump : Nat → Nat := fun t => if t < 2 then 100 else 150

/-- The sentence "there was inflation in this window" is true under one definition and false
under the other, for the *same* price path. A disagreement stated with the bare word
"inflation" can therefore be purely semantic. -/
theorem same_word_different_truth :
    SomePeriodInflation jump 4 ∧ ¬ ContinuousRise jump 4 := by decide

/-- The readings are not unrelated: a continuous rise always includes period inflation, so the
mapping between the two senses is one-directional (`ContinuousRise` refines the other). -/
theorem continuous_implies_some (P : Nat → Nat) (n : Nat) (h : ContinuousRise P n) :
    SomePeriodInflation P n :=
  have h2 : 2 ≤ n := h.1
  ⟨0, by omega, h.2 0 (by omega)⟩

end Definitions

/-! ### 4. Different words, same content: sectoral balances

Wording A (MMT style, e.g. MWW ch. 5): "the government deficit adds exactly that amount of net
financial assets to the non-government sector." Wording B (budget-constraint style): "the
government's financial balance and the non-government sector's financial balance sum to zero."
Under the closed two-sector accounting identity they are equivalent. Both schools' sources
accept this identity; it is shared ground, not a point of disagreement. -/

namespace Accounting

/-- Wording B as a predicate on the two sectors' balances (surplus positive). -/
def BalancesSumToZero (gov nonGov : Int) : Prop := gov + nonGov = 0

/-- Wording A: whatever deficit `d` the government runs, the non-government sector's surplus is
exactly `d`. -/
def DeficitIsNonGovSurplus (gov nonGov : Int) : Prop := ∀ d : Int, gov = -d → nonGov = d

theorem wordings_equivalent (gov nonGov : Int) :
    BalancesSumToZero gov nonGov ↔ DeficitIsNonGovSurplus gov nonGov := by
  unfold BalancesSumToZero DeficitIsNonGovSurplus
  constructor
  · intro h d hd
    omega
  · intro h
    have := h (-gov) (by omega)
    omega

end Accounting

/-! ### 5. Similar words, incompatible content: impact predictions under two closures

Both claims read "a deficit-financed transfer, with expected future surpluses and the interest
rate held fixed, changes / does not change the price level on impact". The intervention is the
same. One closure is the frictionless flexible-price valuation model (Cochrane 2023 draft,
ch. 1–2: constant endowment, flexible prices). The other is a fixed-mark-up, horizontal
aggregate-supply segment below capacity (MWW 2016, §8.4: firms "supply as much ... as is
demanded at the current price level"). The point is that these *closures* cannot both describe
the same impact period. Neither source claims its closure holds in every circumstance:
Cochrane adds sticky prices, and MWW's horizontal segment ends at capacity `Y*`. So this is an
incompatibility between closures, not between schools. -/

namespace Closures

structure ImpactScenario where
  /-- price index (×100) before the transfer -/
  p0 : Nat
  /-- price index (×100) in the impact period -/
  p1 : Nat
  /-- nominal debt before and after the unbacked transfer -/
  debt0 : Nat
  debt1 : Nat
  /-- real backing, held fixed by the intervention -/
  backing : Nat
  /-- real output and capacity in the impact period -/
  output : Nat
  capacity : Nat

/-- Flexible-price valuation closure: the valuation equation holds before and after with
unchanged backing. -/
def FlexValuation (x : ImpactScenario) : Prop :=
  x.debt0 * 100 = x.p0 * x.backing ∧ x.debt1 * 100 = x.p1 * x.backing

/-- Fixed-mark-up closure below capacity: the price index does not move on impact while output
is below capacity. -/
def FixedMarkupBelowCapacity (x : ImpactScenario) : Prop :=
  x.output < x.capacity → x.p1 = x.p0

/-- With a positive unbacked transfer (`debt1 > debt0`) and output below
capacity, no scenario satisfies both closures. The claims are genuinely incompatible *given the
closures*; which closure describes a given episode is an empirical question. -/
theorem closures_incompatible (x : ImpactScenario)
    (htransfer : x.debt0 < x.debt1) (hslack : x.output < x.capacity) :
    ¬ (FlexValuation x ∧ FixedMarkupBelowCapacity x) := by
  intro ⟨⟨h0, h1⟩, hfix⟩
  have hp : x.p1 = x.p0 := hfix hslack
  rw [hp] at h1
  have : x.debt0 * 100 = x.debt1 * 100 := h0.trans h1.symm
  omega

/-- Each closure is satisfiable on its own (so the incompatibility is not a vacuous artefact):
flexible prices jump from 1.00 to 1.25; fixed mark-up keeps 1.00 with output below capacity. -/
theorem each_closure_satisfiable :
    FlexValuation { p0 := 100, p1 := 125, debt0 := 80, debt1 := 100, backing := 80,
                    output := 90, capacity := 100 } ∧
    FixedMarkupBelowCapacity { p0 := 100, p1 := 100, debt0 := 80, debt1 := 100, backing := 80,
                               output := 90, capacity := 100 } := by
  constructor
  · unfold FlexValuation; decide
  · intro _; rfl

end Closures

end Controls

end FormalEconomics.Experimental.Disagreement
