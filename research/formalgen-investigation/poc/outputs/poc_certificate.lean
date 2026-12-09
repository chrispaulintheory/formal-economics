/-!
  Auto-generated Formal Economics Compositional Certificate (M0_baseline_demand_inflation)
  Composition SHA-256: 2fc56d678cd20f15de114dbbe014bd85233bbaff8c5599329630029cdb65dd6e
  Toolchain target: Lean 4.36.0 (ZERO external / Mathlib dependencies)
  Epistemic scope: T1–T3 mathematical/accounting/domain consistency ONLY.
-/
namespace FormalEconomics.CompositionalPoC

/-- Parameter-indexed admissible family (Mathlib-free analogue of FormalGen.StaticFamily). -/
structure EconMor {P : Type} (A B : P → Type) where
  run : ∀ p, A p → B p

def EconMor.id {P : Type} (A : P → Type) : EconMor A A :=
  ⟨fun _ x => x⟩

def EconMor.comp {P : Type} {A B C : P → Type}
    (f : EconMor A B) (g : EconMor B C) : EconMor A C :=
  ⟨fun p x => g.run p (f.run p x)⟩

theorem econ_id_comp {P : Type} {A B : P → Type} (f : EconMor A B) :
    EconMor.comp (EconMor.id A) f = f := rfl

theorem econ_comp_id {P : Type} {A B : P → Type} (f : EconMor A B) :
    EconMor.comp f (EconMor.id B) = f := rfl

theorem econ_assoc {P : Type} {A B C D : P → Type}
    (f : EconMor A B) (g : EconMor B C) (h : EconMor C D) :
    EconMor.comp (EconMor.comp f g) h = EconMor.comp f (EconMor.comp g h) := rfl

/-- Exact Quadruple-Entry Stock-Flow Consistency (scaled x100 exact integers). -/
theorem sfc_row_net_fiscal_transfer : (-10000 : Int) + (10000 : Int) = 0 := by decide
theorem sfc_row_change_in_net_financial_assets : (10000 : Int) + (-10000 : Int) = 0 := by decide
theorem sfc_col_government : (-10000 : Int) + (10000 : Int) = 0 := by decide
theorem sfc_col_private_nonbank : (10000 : Int) + (-10000 : Int) = 0 := by decide

/-- Domain-preservation proof reuse across a 2-mechanism economic chain. -/
structure EconParams where
  mpc_bp : Nat        -- marginal propensity to spend (basis points, 1..10000)
  kappa_bp : Nat      -- price-response slope (basis points, > 0)
  valid : 0 < mpc_bp ∧ mpc_bp ≤ 10000 ∧ 0 < kappa_bp

structure FiscalInput where
  net_spending_bp : Nat
  valid : 0 < net_spending_bp

structure DemandState where
  demand_gap_bp : Nat
  valid : 0 < demand_gap_bp

structure InflationOutput where
  inflation_bp : Nat
  valid : 0 < inflation_bp

def map_fiscal_to_demand (p : EconParams) (x : FiscalInput) : DemandState :=
  ⟨p.mpc_bp * x.net_spending_bp, Nat.mul_pos p.valid.1 x.valid⟩

def map_demand_to_inflation (p : EconParams) (y : DemandState) : InflationOutput :=
  ⟨p.kappa_bp * y.demand_gap_bp, Nat.mul_pos p.valid.2.2 y.valid⟩

theorem preserves_m0 (p : EconParams) (x : FiscalInput) :
    0 < (map_fiscal_to_demand p x).demand_gap_bp :=
  (map_fiscal_to_demand p x).valid

theorem preserves_m1 (p : EconParams) (y : DemandState) :
    0 < (map_demand_to_inflation p y).inflation_bp :=
  (map_demand_to_inflation p y).valid

/-- Mechanical proof reuse: zero additional proof search needed for the chain. -/
theorem chain_preserves_domain (p : EconParams) (x : FiscalInput) :
    0 < (map_demand_to_inflation p (map_fiscal_to_demand p x)).inflation_bp :=
  preserves_m1 p (map_fiscal_to_demand p x)

end FormalEconomics.CompositionalPoC
