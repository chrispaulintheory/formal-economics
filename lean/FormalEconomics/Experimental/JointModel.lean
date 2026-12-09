/-
Copyright (c) 2026 Chris Paul. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: Chris Paul
-/

/-!
# Milestone 3: can fiscal valuation and conflict / mark-up price setting share one equilibrium?

**Status: experimental and isolated.** Core Lean, exact rationals (`Rat`), no Mathlib, not
imported by the default target. Build with

    cd lean && lake build FormalEconomics.Experimental.JointModel

This module checks the logical core of `research/milestone-3/DYNAMIC_MODEL_COMPARISON.md`.
The Python model in `research/milestone-3/models/` solves the fuller versions; the debugger
(`research/milestone-3/debugger/`) found the minimal conflicting sets that are proved here.

## Model (two periods, perfect foresight, consolidated government)

* `B0` nominal debt maturing at date 1 (predetermined). `B1` nominal debt issued at date 1 at
  price `Q1` (so `1/Q1 = 1 + i1`), maturing at date 2. No debt after date 2 (finite-horizon
  version of the transversality condition, Cochrane ch. 2–3).
* `P1, P2` price levels; `s1, s2` real primary surpluses; `β` household discount factor.
* Budget relations: `B0 = P1·s1 + Q1·B1` and `B1 = P2·s2`.
* Household Euler equation with log utility: `Q1·P2·C2 = β·P1·C1`. In an endowment economy
  `C1 = C2`, so `Q1·P2 = β·P1` (the Fisher relation).

Each assumption is a separate predicate so that the minimal conflicting sets can be named.

## What is proved

1. `ftpl_exists_unique`: active fiscal policy + interest-rate peg + endowment economy:
   a unique positive price path exists (Cochrane §1.4: fiscal policy sets the level, the
   interest rate sets expected inflation).
2. `fiscal_core_iff`: with a price path fixed by a price-setting block that does not respond
   to fiscal variables (pure conflict or mark-up on predetermined costs), active surpluses and a
   peg, an equilibrium exists **iff** one knife-edge equation holds.
3. `fiscal_core_unsat` and `fiscal_core_minimal`: an instance where it fails, and proof that
   dropping **any one** of the seven assumptions restores an equilibrium with positive prices,
   positive surpluses and a positive nominal interest rate. The conflict is spread over all
   seven; each relaxation is a different economic reconciliation.
4. `euler_core_unsat` and `euler_core_minimal`: a second, independent conflict between a
   fixed price path, an interest-rate peg and an endowment (fixed-output) economy.
5. `active_passive_same_path`: the active and passive fiscal rules generate the same
   observable path; they differ only off equilibrium (cf. Kirkby `reverse_engineer_leeper`).
6. `conflict_steady_state`: in the linear conflict-inflation block, steady inflation is
   `θf·θw·(ωw − ωf)/(θf + θw)`, positive exactly when workers' target wage share exceeds the
   share firms accept (MWW's "claims exceed output", MMT-04).

None of these is an empirical claim. They show which assumptions cannot hold together.
-/

namespace FormalEconomics.Experimental.JointModel

/-- An equilibrium candidate. -/
structure Path where
  P1 : Rat
  P2 : Rat
  B1 : Rat
  Q1 : Rat
  s1 : Rat
  s2 : Rat

/-! ### Named assumptions -/

def Budget1 (B0 : Rat) (x : Path) : Prop := B0 = x.P1 * x.s1 + x.Q1 * x.B1
def Terminal (x : Path) : Prop := x.B1 = x.P2 * x.s2
def ActiveS1 (s : Rat) (x : Path) : Prop := x.s1 = s
def ActiveS2 (s : Rat) (x : Path) : Prop := x.s2 = s
def Peg (q : Rat) (x : Path) : Prop := x.Q1 = q
def PredetP1 (p : Rat) (x : Path) : Prop := x.P1 = p
def PredetP2 (p : Rat) (x : Path) : Prop := x.P2 = p
/-- Fisher relation of an endowment economy with log utility. -/
def EulerEndow (β : Rat) (x : Path) : Prop := x.Q1 * x.P2 = β * x.P1

/-- Economic admissibility: positive prices and surpluses, non-negative nominal rate. -/
def Admissible (x : Path) : Prop :=
  0 < x.P1 ∧ 0 < x.P2 ∧ 0 < x.s1 ∧ 0 < x.s2 ∧ 0 < x.Q1 ∧ x.Q1 ≤ 1

/-! ### 1. FTPL closure: existence and uniqueness -/

theorem ftpl_exists_unique (B0 β q s1 s2 : Rat) (_hB : 0 < B0) (hβ : 0 < β) (hq : 0 < q)
    (h1 : 0 < s1) (h2 : 0 < s2) :
    let P1 := B0 / (s1 + β * s2)
    let x : Path := { P1 := P1, P2 := β * P1 / q, B1 := β * P1 / q * s2, Q1 := q, s1 := s1, s2 := s2 }
    (Budget1 B0 x ∧ Terminal x ∧ ActiveS1 s1 x ∧ ActiveS2 s2 x ∧ Peg q x ∧ EulerEndow β x) ∧
    ∀ y : Path, Budget1 B0 y → Terminal y → ActiveS1 s1 y → ActiveS2 s2 y → Peg q y →
      EulerEndow β y → y.P1 = P1 ∧ y.P2 = β * P1 / q := by
  intro P1 x
  have hd : 0 < s1 + β * s2 := by
    have : 0 < β * s2 := Rat.mul_pos hβ h2
    grind
  refine ⟨⟨?_, ?_, rfl, rfl, rfl, ?_⟩, ?_⟩
  · unfold Budget1; simp only [x, P1]; grind
  · unfold Terminal; simp only [x]
  · unfold EulerEndow; simp only [x]; grind
  · intro y hb ht ha1 ha2 hp he
    unfold Budget1 Terminal ActiveS1 ActiveS2 Peg EulerEndow at *
    have hP2 : y.P2 = β * y.P1 / q := by rw [← hp]; rw [hp] at he; grind
    have key : B0 = y.P1 * (s1 + β * s2) := by
      rw [hb, ht, ha1, ha2, hp]; rw [hp] at he; grind
    have : y.P1 = P1 := by simp only [P1]; grind
    exact ⟨this, by rw [hP2, this]⟩

/-! ### 2–3. Fiscal core: fixed price path + active surpluses + peg -/

theorem fiscal_core_iff (B0 p1 p2 s1 s2 q : Rat) :
    (∃ x : Path, Budget1 B0 x ∧ Terminal x ∧ ActiveS1 s1 x ∧ ActiveS2 s2 x ∧ Peg q x ∧
        PredetP1 p1 x ∧ PredetP2 p2 x) ↔ B0 = p1 * s1 + q * (p2 * s2) := by
  constructor
  · rintro ⟨x, hb, ht, h1, h2, hq, hp1, hp2⟩
    unfold Budget1 Terminal ActiveS1 ActiveS2 Peg PredetP1 PredetP2 at *
    rw [hb, ht, h1, h2, hq, hp1, hp2]
  · intro h
    exact ⟨{ P1 := p1, P2 := p2, B1 := p2 * s2, Q1 := q, s1 := s1, s2 := s2 },
      h, rfl, rfl, rfl, rfl, rfl, rfl⟩

/-- The instance used throughout DYNAMIC_MODEL_COMPARISON.md: debt 96, prices 1 then 1.1
from the conflict block, surpluses 10 and 80, bond price 0.95 (nominal rate ≈ 5.3%). -/
def B0₀ : Rat := 96
def p1₀ : Rat := 1
def p2₀ : Rat := 11 / 10
def s1₀ : Rat := 10
def s2₀ : Rat := 80
def q₀ : Rat := 19 / 20

theorem fiscal_core_unsat :
    ¬ ∃ x : Path, Budget1 B0₀ x ∧ Terminal x ∧ ActiveS1 s1₀ x ∧ ActiveS2 s2₀ x ∧ Peg q₀ x ∧
        PredetP1 p1₀ x ∧ PredetP2 p2₀ x := by
  rw [fiscal_core_iff]; unfold B0₀ p1₀ p2₀ s1₀ s2₀ q₀; grind

/-- Minimality: drop any one of the seven assumptions and an admissible equilibrium exists.
Each witness is the economic reconciliation named in the comment. -/
theorem fiscal_core_minimal :
    -- (a) drop PredetP1: the price level jumps on impact (flexible-price FTPL), P1 = 1.24
    (∃ x, Admissible x ∧ Budget1 B0₀ x ∧ Terminal x ∧ ActiveS1 s1₀ x ∧ ActiveS2 s2₀ x ∧
        Peg q₀ x ∧ PredetP2 p2₀ x) ∧
    -- (b) drop PredetP2: the later price level adjusts (sticky-price / long-debt FTPL), P2 = 43/38
    (∃ x, Admissible x ∧ Budget1 B0₀ x ∧ Terminal x ∧ ActiveS1 s1₀ x ∧ ActiveS2 s2₀ x ∧
        Peg q₀ x ∧ PredetP1 p1₀ x) ∧
    -- (c) drop ActiveS1: current surplus is passive, s1 = 12.4
    (∃ x, Admissible x ∧ Budget1 B0₀ x ∧ Terminal x ∧ ActiveS2 s2₀ x ∧
        Peg q₀ x ∧ PredetP1 p1₀ x ∧ PredetP2 p2₀ x) ∧
    -- (d) drop ActiveS2: future surplus is passive (Ricardian / "MMT closure"), s2 = 17200/209
    (∃ x, Admissible x ∧ Budget1 B0₀ x ∧ Terminal x ∧ ActiveS1 s1₀ x ∧
        Peg q₀ x ∧ PredetP1 p1₀ x ∧ PredetP2 p2₀ x) ∧
    -- (e) drop Peg: the central bank moves the interest rate, Q1 = 43/44
    (∃ x, Admissible x ∧ Budget1 B0₀ x ∧ Terminal x ∧ ActiveS1 s1₀ x ∧ ActiveS2 s2₀ x ∧
        PredetP1 p1₀ x ∧ PredetP2 p2₀ x) ∧
    -- (f) drop Budget1: the date-1 debt is not honoured in full (partial default)
    (∃ x, Admissible x ∧ Terminal x ∧ ActiveS1 s1₀ x ∧ ActiveS2 s2₀ x ∧ Peg q₀ x ∧
        PredetP1 p1₀ x ∧ PredetP2 p2₀ x) ∧
    -- (g) drop Terminal: debt is left outstanding after the horizon (no transversality)
    (∃ x, Admissible x ∧ Budget1 B0₀ x ∧ ActiveS1 s1₀ x ∧ ActiveS2 s2₀ x ∧ Peg q₀ x ∧
        PredetP1 p1₀ x ∧ PredetP2 p2₀ x) := by
  unfold Admissible Budget1 Terminal ActiveS1 ActiveS2 Peg PredetP1 PredetP2
    B0₀ p1₀ p2₀ s1₀ s2₀ q₀
  refine ⟨⟨⟨31/25, 11/10, 88, 19/20, 10, 80⟩, ?_⟩,
          ⟨⟨1, 43/38, 1720/19, 19/20, 10, 80⟩, ?_⟩,
          ⟨⟨1, 11/10, 88, 19/20, 62/5, 80⟩, ?_⟩,
          ⟨⟨1, 11/10, 1720/19, 19/20, 10, 17200/209⟩, ?_⟩,
          ⟨⟨1, 11/10, 88, 43/44, 10, 80⟩, ?_⟩,
          ⟨⟨1, 11/10, 88, 19/20, 10, 80⟩, ?_⟩,
          ⟨⟨1, 11/10, 1720/19, 19/20, 10, 80⟩, ?_⟩⟩ <;> simp <;> grind

/-! ### 4. Euler core: fixed price path + peg + fixed output -/

def β₀ : Rat := 24 / 25

theorem euler_core_unsat :
    ¬ ∃ x : Path, Peg q₀ x ∧ PredetP1 p1₀ x ∧ PredetP2 p2₀ x ∧ EulerEndow β₀ x := by
  rintro ⟨x, hq, h1, h2, he⟩
  unfold Peg PredetP1 PredetP2 EulerEndow q₀ p1₀ p2₀ β₀ at *
  rw [hq, h1, h2] at he; grind

theorem euler_core_minimal :
    (∃ x : Path, PredetP1 p1₀ x ∧ PredetP2 p2₀ x ∧ EulerEndow β₀ x) ∧  -- drop Peg
    (∃ x : Path, Peg q₀ x ∧ PredetP2 p2₀ x ∧ EulerEndow β₀ x) ∧       -- drop PredetP1
    (∃ x : Path, Peg q₀ x ∧ PredetP1 p1₀ x ∧ EulerEndow β₀ x) ∧       -- drop PredetP2
    (∃ x : Path, Peg q₀ x ∧ PredetP1 p1₀ x ∧ PredetP2 p2₀ x) := by    -- drop fixed output
  unfold Peg PredetP1 PredetP2 EulerEndow q₀ p1₀ p2₀ β₀
  refine ⟨⟨⟨1, 11/10, 0, 96/110, 0, 0⟩, ?_⟩, ⟨⟨209/192, 11/10, 0, 19/20, 0, 0⟩, ?_⟩,
          ⟨⟨1, 96/95, 0, 19/20, 0, 0⟩, ?_⟩, ⟨⟨1, 11/10, 0, 19/20, 0, 0⟩, ?_⟩⟩ <;> simp <;> grind

/-! ### 5. Active and passive fiscal rules: same observed path -/

/-- A fiscal rule gives the date-2 surplus as a function of the date-2 price level. -/
def IsEqUnder (B0 q : Rat) (rule : Rat → Rat) (x : Path) : Prop :=
  Budget1 B0 x ∧ Terminal x ∧ Peg q x ∧ x.s2 = rule x.P2

theorem active_passive_same_path (B0 q s2 : Rat) (x : Path) (hP : x.P2 ≠ 0) :
    IsEqUnder B0 q (fun _ => s2) x ↔ IsEqUnder B0 q (fun P => x.B1 / P) x ∧ x.s2 = s2 := by
  unfold IsEqUnder Terminal
  constructor
  · rintro ⟨hb, ht, hq, hs⟩
    exact ⟨⟨hb, ht, hq, by rw [ht]; grind⟩, hs⟩
  · rintro ⟨⟨hb, ht, hq, _⟩, hs⟩
    exact ⟨hb, ht, hq, hs⟩

/-- Off the equilibrium path the two rules prescribe different surpluses, which is why the
regime cannot be read from the equilibrium data alone. -/
theorem rules_differ_off_path (B1 s2 P P' : Rat) (hP : P ≠ 0) (hP' : P' ≠ 0) (hB : B1 ≠ 0)
    (hon : s2 = B1 / P) (hoff : P' ≠ P) : B1 / P' ≠ s2 := by
  intro h
  apply hoff
  rw [hon] at h
  have e1 : P' = B1 / (B1 / P') := by grind
  have e2 : P = B1 / (B1 / P) := by grind
  rw [e1, e2, h]

/-! ### 6. Conflict-inflation block: steady state -/

/-- Linear conflict block: price inflation `θf·(ω − ωf)` when the wage share `ω` exceeds what
firms accept; wage inflation `θw·(ωw − ω)` when it is below what workers target. With fixed
productivity, a constant wage share requires equal wage and price inflation. -/
theorem conflict_steady_state (θf θw ωf ωw ω π : Rat) (hθ : 0 < θf + θw)
    (hp : π = θf * (ω - ωf)) (hw : π = θw * (ωw - ω)) :
    ω = (θf * ωf + θw * ωw) / (θf + θw) ∧ π = θf * θw * (ωw - ωf) / (θf + θw) := by
  have hω : ω * (θf + θw) = θf * ωf + θw * ωw := by grind
  have hω' : ω = (θf * ωf + θw * ωw) / (θf + θw) := by grind
  refine ⟨hω', ?_⟩
  rw [hp, hω']
  grind

theorem conflict_inflation_positive_iff (θf θw ωf ωw : Rat) (hf : 0 < θf) (hw : 0 < θw) :
    0 < θf * θw * (ωw - ωf) / (θf + θw) ↔ ωf < ωw := by
  have hs : 0 < θf + θw := by grind
  have hfw : 0 < θf * θw := Rat.mul_pos hf hw
  constructor
  · intro h
    by_cases hc : ωf < ωw
    · exact hc
    exfalso
    have hle : ωw - ωf ≤ 0 := by grind
    have : θf * θw * (ωw - ωf) ≤ 0 := by
      have := Rat.mul_nonneg (Rat.le_of_lt hfw) (show 0 ≤ -(ωw - ωf) by grind)
      grind
    have : θf * θw * (ωw - ωf) / (θf + θw) ≤ 0 := by
      rw [Rat.div_def]
      have hi : 0 < (θf + θw)⁻¹ := Rat.inv_pos.mpr hs
      have := Rat.mul_nonneg (show 0 ≤ -(θf * θw * (ωw - ωf)) by grind) (Rat.le_of_lt hi)
      grind
    grind
  · intro h
    rw [Rat.div_def]
    exact Rat.mul_pos (Rat.mul_pos hfw (by grind)) (Rat.inv_pos.mpr hs)

end FormalEconomics.Experimental.JointModel
