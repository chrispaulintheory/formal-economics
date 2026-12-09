# Economic Composition Architecture (Formal Economics M9+ Design)

This document specifies the target architecture for **Compositional Economic Discovery** in Formal Economics. It adapts the proven structural mechanisms of **FormalGen** (`arXiv:2611.41809v1`)—typed categorical interfaces, Z3 joint domain screening, structural mutation operators, automated Lean 4 certification with byte-frozen proof repair, and cumulative proof reuse—and fuses them seamlessly with **Formal Economics'** existing T1–T8 Scientific Warrant Architecture, Causal Identification Certificates, Nuisance-Robust Model Inadequacy Engine, and Assumption-Aware Bayesian Optimal Experimental Design (BOED) Engine.

> **Architectural Invariant (Non-Negotiable):** Mathematical compatibility (Stages 1–3) and empirical/causal validity (Stages 4–6) remain **strictly separated by type and by warrant**. No composed economic mechanism can ever be promoted to an empirical or causal claim on the basis of Lean verification, Z3 satisfiability, or in-sample simulation fit alone.

---

## 1. End-to-End Closed-Loop Discovery Architecture

Unlike FormalGen's 4-stage physical cycle (`Corpus → Compose → Discover → Test`), economic discovery requires a **6-stage epistemic cycle** in which **Causal Identification** and **Optimal Experiment Design (BOED)** sit directly between formal composition and empirical testing:

```mermaid
flowchart TD
    L["Stage 0: Sourced Primitive Grammar & Corpus<br/>13 Primitive Families · Verbatim Quotes (locate_corpus)<br/>Balanced School & Critic Provenance"]
    R[("Economic Mechanism Registry<br/>Typed Mechanisms · T1–T3 Hard Invariants<br/>T4–T6 Behavioral Rules · Lean Certs · SHA-256")]
    M["Stage 1: Compositional Synthesis & Mutation<br/>Compositional KG + Z3 Joint Screen<br/>Operators: Addition · Substitution · Crossover"]
    V["Stage 2: Formal Certification Gate (T1–T3)<br/>Economic Units & Stock-Flow Consistency (SFC)<br/>Regime & Institutional Guards · Lean 4.36.0 Kernel<br/>Byte-Frozen Proof Repair + Proof Reuse"]
    I["Stage 3: Causal Compilation & Identification Gate (T4/T6)<br/>Compile to Discrete-Time SCM / SVAR-IV<br/>Graph Identification Certificate · Check Obs. Equivalence<br/>Expose Latent Variables & T6 Exclusion Premises"]
    B["Stage 4: Experiment-Design Engine (BOED — T7)<br/>Assumption-Aware EIG: Parent vs. Mutated Child<br/>Rank Instruments, Micro-Studies, Natural Experiments,<br/>& Assumption-Validation Tests"]
    E["Stage 5: Pre-Registered Empirical & Synthetic Test<br/>Frozen Protocol · Real-Time Vintages · AR Sets<br/>TOST Equivalence · 5-Stage Nuisance Inadequacy"]
    W["Stage 6: Bound Scientific Warrant (T1–T8)<br/>Immutable Verdict + Full SHA-256 Digest<br/>Data/Code Fingerprint · Revocable Register"]

    L --> R
    R --> M
    M --> V
    V -- "Type / SFC / Domain / Lean fail" --> M
    V -- "FORMALLY_DERIVED_CONDITIONAL_ON_PREMISES" --> I
    I -- "Compile Hypothesis Pair (Parent, Child)" --> B
    B -- "Discriminating Evidence Plan" --> E
    E --> W
    W -- "Inadequacy (unresolved / omitted path) → Targeted Mutation Seed" --> M
    W -- "Accepted conditional record → Registry" --> R
```

### Why the BOED Loop Changes Compositional Discovery
In FormalGen, every accepted mutation goes to an FEA solver that can directly inspect any internal stress tensor. In economics, **most newly mutated candidate models will be observationally equivalent on aggregate macro time series** (as M3 `JointModel.lean` and M5 proved).

Integrating FormalGen's mutation engine with Formal Economics' **BOED engine** turns observational equivalence from a dead end into an **actionable scientific research question**:
1. Suppose a mutation applies **Addition** (adding a private-debt/Minsky collateral feedback channel to a baseline inflation model) or **Substitution** (replacing Phillips-curve demand pricing with cost-plus wage-price conflict).
2. Stage 2 certifies that both Parent $M_0$ and Mutated Child $M_1$ are stock-flow consistent, dimensionally valid, and regime-admissible (T1–T3).
3. Stage 3 compiles $(M_0, M_1)$ into competing structural causal models (`HypothesisSpec`) and checks whether they are **observationally equivalent** under standard aggregate data $D_{\text{agg}}$.
4. Stage 4 invokes **Assumption-Aware BOED** (`compute_unbiased_eig` + `recommend_experiment` over candidate evidence sources: e.g., high-frequency monetary/oil surprises, household micro-spending rebates, firm markup panel data, inventory/production lead-lag responses, or pre-announcement placebos) to compute:
   - `assumption_robust_eig_bits(M_0 vs M_1 | e)` for each feasible evidence source $e$;
   - `confident_wrong_error_risk` if $e$'s identifying assumption fails;
   - `value_of_assumption_validation_bits` telling economists whether to validate the instrument *before* trusting a test between $M_0$ and $M_1$.
5. Even before any new real-world data are collected, the engine outputs a **formal, pre-registerable discriminating test specification**—strictly tagged `HYPOTHETICAL_DESIGN_CALCULATION_ONLY` (T7)—explaining *what empirical observation would separate the newly composed economic theory from existing schools*.

---

## 2. Typed Economic Interface System (`EconPort` & Dimensional Algebra)

FormalGen's comparison signature $s(x) = (N(\ell_x), d_x, c_x)$ is necessary but **insufficient** for economics. We upgrade every interface port to a **7-tuple Economic Signature**:

$$s_{\text{econ}}(x) = \big(\underbrace{N(\ell_x)}_{\text{canonical concept}},\; \underbrace{\mathbf{d}_x}_{\text{econ dimensions}},\; \underbrace{\kappa_x}_{\text{scale prefix}},\; \underbrace{c_x}_{\text{carrier}},\; \underbrace{v_x}_{\text{valuation}},\; \underbrace{\tau_x}_{\text{frequency}},\; \underbrace{\sigma_x}_{\text{sector / boundary}}\big)$$

### 2.1 Economic Dimensional Basis ($\mathbf{d}_x \in \mathbb{Q}^6$)
Instead of SI physics units (`m, kg, s, K, A, mol`), economic quantities live in an explicit 6-dimensional rational vector space:

| Axis | Symbol | Meaning | Example Quantities |
|---|---|---|---|
| 0 | `USD` (or `CUR_c`) | Nominal currency unit (indexed by currency code $c$) | Nominal GDP (`CUR/T`), Public Debt (`CUR`), Wage (`CUR/L`) |
| 1 | `REAL` | Real composite goods / volume units | Real Output $Y$ (`REAL/T`), Inventory (`REAL`) |
| 2 | `TIME` | Accounting period (quarter, month, year) | Spending flow (`CUR/T`), Interest rate (`1/T`), Velocity (`1/T`) |
| 3 | `LABOR` | Labor hours / worker-periods | Employment (`L`), Productivity (`REAL/(L*T)`) |
| 4 | `PRICE` | Price-level index (`CUR/REAL`) | CPI $P$ (`CUR/REAL`), Inflation $\pi = \Delta P / P$ (`1/T`) |
| 5 | `SHARES` | Dimensionless ratios / shares / elasticities | Wage share $\omega$ (`1`), Tax rate $\tau$ (`1`), MPC (`1`) |

*Critical fix over FormalGen's `units.json`:* Scale prefixes ($\kappa_x \in \{1, 10^3, 10^6, 10^9, 10^{12}\}$, annualized vs quarterly rate factor $4\times$ or $12\times$) are **part of the type**! Connecting `billions_USD/quarter` directly to `millions_USD/year` is a **type error** unless an explicit unit-conversion morphism is inserted.

### 2.2 Economic Carrier Types ($c_x$)
1. `Stock(t)` — Balance-sheet quantity measured at a point in time (e.g., $B_t$, $D_t$, $K_t$).
2. `Flow(t)` — Transaction quantity accumulated over interval $(t-1, t]$ (e.g., $G_t$, $T_t$, $C_t$, $\Delta L_t$).
3. `Rate(t)` — Per-period percentage/growth rate (e.g., $i_t$, $\pi_t$).
4. `Ratio(t)` — Dimensionless share or leverage ratio (e.g., $\omega_t$, $B_t / (P_t Y_t)$).
5. `Expectation(t, h, rule)` — Conditional expectation $\mathbb{E}_t[X_{t+h}]$ carrying explicit formation rule (`rational`, `adaptive`, `survey`, `latent`).
6. `RegimeFlag(t)` — Discrete institutional/legal state (e.g., `CurrencyIssuer`, `DebtLimitBinding`, `ZLBActive`, `FixedExchangeRate`).
7. `Shock(t, dist)` — Exogenous stochastic innovation with declared distribution family and variance/nuisance parameters.

### 2.3 Economic Category Errors Caught Automatically Before Any Proof Search
With $s_{\text{econ}}(x)$, Formal Economics' adapted `connection_screen` eliminates the classic macro errors immediately:
- **Stock–Flow Conflation:** Wiring `Debt_stock (Stock, CUR)` into `Deficit_input (Flow, CUR/TIME)` → **REJECTED (`carrier_mismatch` + `dimension_mismatch`)**.
- **Nominal–Real Confusion:** Wiring `Nominal_Income (nominal, CUR/TIME)` into `Real_Capacity_Gap (real, REAL/TIME)` without a `Deflate(P)` morphism → **REJECTED (`valuation_mismatch` + `dimension_mismatch`)**.
- **Frequency Mismatch:** Wiring `Annual_Surplus (freq=1Y)` directly into `Monthly_CPI_Equation (freq=1M)` → **REJECTED (`frequency_mismatch`)**.
- **Equivocation on "Money":** Wiring `Money.broad` (bank deposits + currency) into a central-bank reserve settlement port `Money.base` → **REJECTED (`concept_mismatch`)**.
- **Institutional Boundary Error:** Wiring a `CurrencyUser` household/state budget constraint directly to a consolidated `CurrencyIssuer` Treasury+CB sector → **REJECTED (`sector_boundary_mismatch` / `regime_mismatch`)**.

---

## 3. Categorical Semantics for Economics

FormalGen's two categories (`StaticFamily P` and `DynObjC`) are replaced/extended by **three composable economic categories**, all grounded in Formal Economics' T1–T8 hierarchy:

### 3.1 `EconStaticFamily` (Exact Rational Accounting & Institutional Category — Lean 4.36.0, Mathlib-Free)
- **Purpose:** Formalize T1 accounting identities, balance-sheet consolidation, T2 static resource bounds, and T3 dated institutional/legal rules (extending M1 `MonetaryObligations.lean` with genuine settlement witnesses).
- **Objects:** Parameterized by `(p : ParamRecord)` with `ValidParams p` and regime index `r : RegimeDate`. Each object fiber is `Subtype (ValidObj p r)` over exact rationals (`Rat` or scaled `Int` cents/basis points — zero floating-point ambiguity, zero Mathlib bloat!).
- **Morphisms:** `EconMor A B` bundles a map `f : A → B`, domain-preservation proof `preserves`, dimensional-homogeneity proof `dim_ok`, and **accounting conservation proof** `sfc_preserved : netFinancialWealth(f x) = netFinancialWealth(x)` (or explicit quadruple-entry transaction balance $\sum_s \text{Row}_s = 0$ and $\sum_k \text{Col}_k = 0$).
- **Composition & Proof Reuse:** Identical to FormalGen's `StaticFamily`: sequential composition `g ∘ f` mechanically composes `f.preserves` and `g.preserves` with zero proof search!

### 3.2 `EconSFC` (Discrete-Time Stock-Flow Consistent State-Space Category)
- **Objects:** Open discrete-time economic modules $M = (S_t, F_t, U_t, R_t, \varepsilon_t, \Phi, D_M)$ where:
  - $S_t$ = stocks (end-of-period balance sheets across sectors);
  - $F_t$ = period flows (income, spending, taxes, lending, interest);
  - $U_t$ = external/policy inputs and coupled ports from other mechanisms;
  - $R_t$ = institutional regime record (dated legal rules, active/passive policy tags);
  - $\varepsilon_t$ = stochastic innovations;
  - $\Phi$ = transition & behavioral equations (explicit OR implicit simultaneous equilibrium relations);
  - $D_M$ = admissible domain (hard T1–T3 bounds + explicit T6 behavioral preconditions).
- **Composition via Open Wiring Diagrams (Pushouts / Operad Composition):**
  - Unlike FormalGen's linear-path `static_maps` (which forced 37-field identity-carry bloat in `O4`), economic sectors interact in **feedback loops and simultaneous markets** (households ↔ firms ↔ banks ↔ government).
  - Composition glues shared interfaces (prices, incomes, deposits, bonds) via an open wiring diagram, enforces **global Transaction-Flow Matrix (TFM) row & column closure** (every flow paid by sector $i$ is received by sector $j$; every change in sector $i$'s net financial assets equals its saving flow), and runs M3's **Dulmage–Mendelsohn structural matching** to detect under- or over-determined closures *before* simulation or estimation!

### 3.3 Functor to Causal & Identification Models (`CompileToSCM : EconSFC → HypothesisSpec`)
Every formally certified economic composition $M \in \text{EconSFC}$ carries a deterministic compilation functor into Formal Economics' M7 causal layer:
1. Extracts the **time-indexed directed causal graph** $G(M)$ with explicit period lags (`TimingSpec`, preventing M7 Review Failure F4!).
2. Tags every edge with its **Charter Tier** (`T1` accounting link, `T3` institutional rule, `T6` behavioral parameter) and **observability** (`observed` vs `latent`, e.g., expected future surpluses $S_t^e$ or potential output $Y_t^*$).
3. Generates a **graph-dependent M7 Identification Certificate** for any target causal estimand (e.g., cumulative impulse response $\partial \pi_{t+h} / \partial \text{shock}_t$) under available instruments/interventions.
4. Flags **structural observational equivalence** whenever two distinct compositions $M_0, M_1$ yield identical reduced-form covariance / impulse-response signatures on the observed variable subset $O \subset V$.

---

## 4. Economic Mutation Operators (Adapting FormalGen §5.3)

Every mutation operator takes verified parent mechanism(s) from the registry and produces a candidate child plus a **typed Mutation Receipt** (SHA-256 bound, adapted from `formalgen/discovery.py`):

| Operator | Categorical Form | Economic Example | Mandatory Structural Invariants |
|---|---|---|---|
| **Addition** | $m \circ (f \times g) \circ \Delta_A$ (plus TFM column/row balancing) | Add a **Private-Debt / Minsky Collateral Feedback** channel $g$ to a baseline demand-inflation model $f$, joined via an aggregate-demand assembly map $m$. | (1) Retained parent maps immutable; (2) New financial flows must balance quadruple-entry TFM; (3) Must include a well-defined **parent-recovery parameter limit** (setting added parameter $\gamma = 0$ recovers $M_0$ exactly, enabling FormalGen's `removal_error` & nested-model tests!). |
| **Substitution** | $C[f] \mapsto C[f']$ at fixed typed boundary $A \to B$ (with explicit `changes` diff) | Replace a **Demand-Slack Phillips Curve** $f$ with a **Cost-Plus / Wage–Price Conflict Pricing** law $f'$ inside the same macro framework. | (1) Exact match on typed input/output ports (units, nominal/real, frequency, carrier); (2) Any regime/parameter/condition change outside the slot must be explicitly declared in `edit.changes` (adapted from `discovery.py:72-81`); (3) Epistemic tier recomputed from weakest load-bearing premise. |
| **Crossover** | $C[f] \mapsto C[b \circ d \circ a]$ with entry/exit adapters $a, b$ and product-lift context carry | Transfer a **Financial Instability / Leverage-Default subdiagram** $d$ from a Minsky credit model into a **Monetary–Fiscal Inflation** model via explicit balance-sheet entry/exit adapters $a, b$. | (1) Donor subdiagram $d$ contiguous and unmodified (with product-lift identity carries for recipient context); (2) Institutional regime compatibility check (`Regime(recipient) ∩ Regime(donor) ≠ ∅`); (3) Adapters $a, b$ must pass dimensional, stock-flow, and Z3 joint feasibility checks. |

---

## 5. Preserving & Strengthening the M7 Scientific Warrant + Proof-Repair Safety

### 5.1 Fixing M7 Review Failure F1 Using FormalGen's Provenance Pattern
The M7 independent review identified Failure F1: `ScientificVerdict`'s digest excluded `verdict_status` and `explanation`, and allowed caller-asserted inputs. Adopting FormalGen's provenance architecture (`verification.py` + `library.py`) resolves this structurally:
- Every formal certificate AND every empirical `ScientificVerdict` is packaged in an **Evidence-Bound Manifest**:
  - `model_sha256` (canonical economic composition JSON)
  - `lean_certificate_sha256` (compiled Lean 4.36.0 file + kernel axiom audit log)
  - `dataset_sha256` (order-invariant content fingerprint of observed data + vintage metadata)
  - `implementation_sha256` (hashes of verifier/estimator source files)
  - `full_verdict_sha256` (covers **every** field including `verdict_status`, `effective_tier`, `explanation`, `assumptions`, `ar_confidence_set`, and `revocation_status`).
- An explicit **verdict register** supports non-destructive revocation (matching Formal Economics' rule that retracted claims stay visible in the record).

### 5.2 Byte-Frozen Proof Repair (Adapted from `lean_static.py`)
When automated Lean 4.36.0 certification encounters a nontrivial algebraic/domain/SFC theorem that built-in tactics (`omega`, `decide`, `simp`, custom rational linear-arithmetic tactics) cannot close automatically:
1. A bounded proof-repair agent receives the Lean compiler diagnostics and failed theorem names.
2. `_repair_source()` splices **only** the indented tactic proof body and `repair_*` helper lemmas, rejecting any forbidden token (`axiom`, `sorry`, `admit`, `native_decide`, `import`, `def`, `structure`, `set_option`, macros, comments) and verifying byte-for-byte preservation of all economic definitions, institutional rules, and theorem statements.
3. The resulting certificate is compiled in an isolated subprocess and axiom-audited (`PrintAxioms`) to accept ONLY `propext`, `Classical.choice`, and `Quot.sound`.

---

## 6. Architectural Boundaries (What This System Still Cannot Guarantee)

Even with full M9–M10 compositional discovery deployed, three hard limits remain permanent Charter truths:
1. **Grammar Bias:** Discovering novel combinations within a 13-primitive economic grammar cannot discover institutional innovations outside that grammar unless researchers add new primitives.
2. **Latent Variable Under-Identification:** Automated composition will expose—not magically eliminate—cases where competing theories differ only through unobserved expectations or productive capacity.
3. **Finite Historical Data:** BOED can identify the *most informative* feasible evidence source, but when no unconfounded instrument or natural experiment exists in the real world, the honest scientific verdict remains `CAUSAL_EFFECT_NOT_IDENTIFIED` or `NOT_DISCRIMINATED`.
