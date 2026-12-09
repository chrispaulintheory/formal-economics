# Compositional Discovery Implementation Proposal

This proposal translates our analysis of FormalGen (`arXiv:2611.41809v1`, `github.com/lamm-mit/FormalGen`) into a concrete, milestone-gated engineering plan for **Formal Economics**.

**Classification & Epistemic Scope:** This proposal and its accompanying Economic Composition Proof-of-Concept constitute a **separate exploratory research contribution** (NOT Milestone 9 completion). The PoC's passing tests demonstrate preliminary feasibility on developer-supplied examples only; they do NOT establish general-purpose economic discovery, independent validation, empirical validity, recovery of unknown economic mechanisms, correctness of the current M7 scientific warrant architecture (which received a `REVISE` verdict from Claude at commit `713ec72`), or new economic knowledge.

> **Strict Governance & Milestone Discipline:** Per `research/milestone-7/ROADMAP.md` and `research/reviews/milestone-7/MILESTONE_8_RECOMMENDATION.md`, **no Milestone 9 compositional discovery code is expanded or deployed before Milestone 7.1 (Bounded Repair Gate: Repairs A–F) and Milestone 8 (Bounded Oil Discrimination) pass independent blind validation.** This proposal preserves the design cleanly without expanding the composition engine during Milestone 7.1.

---

## 1. Component Disposition Matrix (Reuse / Adapt / Implement / Reject)

| Component | FormalGen Source | Decision | Target Formal Economics Location | Key Engineering Changes Required |
|---|---|---|---|---|
| **Manifest & Implementation SHA-256 Binding** | `formalgen/verification.py:178-182`, `library.py:51-78` | **ADAPT (Immediate — Milestone 7.1 A1)** | `m7/epistemology/verdicts.py` (in Milestone 7.1 branch) | Extend SHA-256 binding to cover `verdict_status`, `explanation`, dataset content hash, and engine code hashes; add revocable verdict register. |
| **Typed Signature & Z3 Joint Feasibility Screen** | `benchmark/connection_screen.py` | **ADAPT (M9 Phase 1)** | `m9/composition/connection_screen.py` | Replace 6-axis SI physics units with 6-axis **Economic Dimensional Algebra** (`CUR, REAL, TIME, LABOR, PRICE, SHARES`) + explicit scale prefixes, stock/flow/rate/expectation carriers, frequency, nominal/real valuation, and institutional regime flags. |
| **Structural Mutation Validator & Product-Lift Crossover** | `formalgen/discovery.py` (`check_diagram_edit`, `apply_edit`) | **ADAPT (M9 Phase 1)** | `m9/composition/mutations.py` | Extend linear-path edit checks to open DAG/SFC wiring diagrams; enforce quadruple-entry TFM conservation, parent-recovery parameter limits, explicit `changes` diffs, and Charter T1–T8 tier propagation. |
| **Safe AST Expression Parser & Pre-Simplification Guards** | `formalgen/interpret.py:10-55`, `lean_static.py:189-205` | **REUSE / ADAPT (M9 Phase 1)** | `m9/composition/expr_ast.py` | Retain `eval`-free AST parsing and unsimplified denominator/domain guard extraction; add economic piecewise/ZLB (`max`, `min`, regime switch) guard semantics. |
| **Controlled Fault-Detection Benchmark Harness** | `benchmark/mutation_benchmark.py` | **ADAPT (M9 Phase 1)** | `m9/benchmarks/econ_fault_benchmark.py` | Replace physical fault types with **economic adversarial faults**: stock–flow conflation, nominal–real mismatch, frequency mismatch, currency-issuer/user boundary error, balance-sheet imbalance, sign flip, and disabled-feature control. |
| **Mathlib-Free Lean 4.36.0 Certificate Emitter** | Pattern from `lean_static.py` + `lean/Static.lean` | **INDEPENDENTLY IMPLEMENT (M9 Phase 2)** | `lean/FormalEconomics/Compositional/` + `m9/formal/lean_emitter.py` | **Do NOT adopt Lean 4.12 + Mathlib.** Implement `EconStaticFamily` (~50 LOC pure Lean 4.36.0), exact-rational dimensional/accounting/domain preservation theorems, universal fiber non-emptiness checks, and `PrintAxioms` audit. |
| **Byte-Preserving Proof Repair Harness** | `formalgen/lean_static.py:468-558` (`_repair_source`, `_REPAIR_FORBIDDEN`) | **ADAPT (M9 Phase 2)** | `m9/formal/proof_repair.py` | Port `_repair_source` and `_REPAIR_FORBIDDEN` regex allowlist verbatim (with Apache 2.0 attribution); update banned-keyword list for Lean 4.36.0 metaprogramming commands. |
| **Cross-Mechanism Proof-Reuse Assembler** | Paper Supp. §4.4 (not shipped in repo) | **INDEPENDENTLY IMPLEMENT (M9 Phase 2)** | `m9/formal/proof_reuse.py` | Mechanically chain per-mechanism Lean `preserves_*` & `sfc_*` theorems across multi-mechanism economic graphs with zero proof search; benchmark scaling as the economic registry grows. |
| **Discrete-Time SFC / Expectation / Regime Compiler** | *Absent from FormalGen* | **INDEPENDENTLY IMPLEMENT (M9 Phase 2)** | `m9/composition/sfc_compiler.py` | Compile composed mechanisms into (a) Transaction-Flow Matrix (TFM) closure check, (b) M3 Dulmage–Mendelsohn structural determinacy check, and (c) time-indexed discrete SCM / SVAR-IV `HypothesisSpec` with explicit `TimingSpec`. |
| **Composition-to-BOED Discrimination Bridge** | *Absent from FormalGen* | **INDEPENDENTLY IMPLEMENT (M9 Phase 3)** | `m9/bridge/boed_discriminator.py` | Automatically pair `(Parent M_0, Mutated Child M_1)` → check M7 identification certificates & observational equivalence → run repaired Milestone 7.1 assumption-aware BOED (`compute_unbiased_eig` + `recommend_experiment`) → emit T7 pre-registered discriminating experiment plan. |
| **Literature-to-Mechanism Extraction Pipeline** | `formalgen/composition.py` + `prompts.py` | **ADAPT (M10 — Optional Assisted Ingestion)** | `m10/ingestion/source_extractor.py` | Model-agnostic adapter (no OpenAI-only lock-in), preserving FormalGen's withheld mathematical reference + independent source review + `basis`/`source_id` separation, gated by Formal Economics' M2 `locate_corpus.py` verbatim verifier and Charter Rule 3 neutrality audit. |
| **Continuous ODE Fréchet Certificates & PDE Discretizer** | `lean/Dyn.lean`, `leangen.py`, `fields.py` | **REJECT** | — | Wrong mathematical substrate for discrete-time, stochastic, simultaneous, expectation-driven macroeconomics. |
| **CalculiX FEA & Unsandboxed LLM Test Scripts** | `formalgen/simulation.py`, `testing.py` | **REJECT** | — | Replace with Formal Economics' pre-registered econometric/IV/AR/TOST + 5-stage inadequacy pipeline (keeping only pre-registered blinding). |
| **Live Self-Modifying Supervisor** | `formalgen/supervisor.py` (`edit()`) | **REJECT** | — | Breaks frozen-protocol reproducibility and independent reviewability. Replace with deterministic, read-only diagnostic routing. |
| **Prefix-Blind SI Units Table** | `formalgen/units.json` | **REJECT** | — | Unsafe for economics (cannot distinguish billions vs. millions or quarterly vs. annual flows). |

---

## 2. Phased Roadmap & Entry/Exit Gates

### Phase 0 (Immediate Prerequisite — Milestone 7.1 Repair Gate & M8)
*Do not build M9 prematurely.* Before launching M9 implementation:
1. Complete **Milestone 7.1 Repairs A1–A6** (reusing FormalGen's manifest/code/result SHA-256 binding pattern for Repair A1) and pass fresh independent sealed validation.
2. Complete **Milestone 8** (bounded pre-registered Känzig OPEC oil supply-news vs. demand-anticipation discrimination study) and pass independent review.
3. Remediate M1's recorded critical defect (`MonetaryObligations.lean` settlement witness) so T3 institutional building blocks are formally sound before composing them in M9.

### Phase 1 (Milestone 9a — Economic Mechanism Registry, Typed Screening & Mutations)
**Goal:** Build the compositional substrate and verify massive search-space pruning + fault rejection on synthetic economies.
- **Deliverables:**
  - `EconPort` 7-tuple type checker + 6-axis Economic Dimensional & Prefix Algebra.
  - Economic Mechanism Registry covering the **13 primitive families** from `ROADMAP.md` (starting with 16–24 core primitives across Money/Banking, Government Finance, Production/Capacity, Price/Wage Setting, Expectations, Financial Instability, and International Flows — each sourced with balanced primary quotes).
  - Adapted Z3 `QF_LRA` + `Optimize` compositional knowledge graph screen (`connection_screen.py`).
  - Economic Addition, Substitution, and Crossover operators with quadruple-entry TFM conservation, parent-recovery limits, and explicit `changes` diff receipts.
  - Economic Fault-Detection Benchmark (targeting **100% rejection** of stock–flow, nominal–real, frequency, currency-boundary, sign, and balance-sheet faults vs. baseline KG).

### Phase 2 (Milestone 9b — Automated Lean 4.36.0 Certification & Proof Reuse)
**Goal:** Mechanically certify T1–T3 coherence of composed models without Mathlib bloat or weakened theorem statements.
- **Deliverables:**
  - Pure Lean 4.36.0 `EconStaticFamily` foundation (~50–100 LOC, zero external dependencies).
  - Automated Lean 4.36.0 certificate emitter for economic dimensional homogeneity, pre-simplification definedness guards, domain preservation, quadruple-entry accounting closure, and regime-predicate satisfaction.
  - Adapted byte-preserving proof-repair harness (`_repair_source`, `_REPAIR_FORBIDDEN`, `PrintAxioms` audit).
  - Multi-mechanism proof-reuse benchmark replicating FormalGen Figure 5e on economic mechanisms (measuring certified chain scaling across 2-, 3-, and 4-mechanism economic pathways with zero extra proof search).

### Phase 3 (Milestone 9c — Closed-Loop Integration with Causal Identification & BOED + Blind Validation)
**Goal:** Connect compositional synthesis directly to Formal Economics' causal identification and experiment-design engines, and survive **independent blind synthetic validation**.
- **Deliverables:**
  - `CompileToSCM` compiler emitting time-indexed `HypothesisSpec` pairs `(Parent, Mutated Child)` with explicit `TimingSpec`, T1–T8 assumption tags, and latent-variable exposure.
  - Closed-loop **Composition → Identification → Assumption-Aware BOED** workflow: for every certified mutation, automatically determine (i) whether it is observationally equivalent to its parent on aggregate macro data, and (ii) which feasible empirical evidence source yields the highest assumption-robust EIG to separate them.
  - **Independent Blind Validation Protocol (Roadmap Principle §2):**
    - The developer supplies ONLY the **13-primitive economic grammar**, typing rules, Z3/Lean certifier, mutation operators, and BOED discriminator.
    - An **independent reviewer** constructs sealed synthetic economies generated by *held-out compositions never shown to the developer* (including confounded twins, observationally equivalent regimes, and out-of-grammar worlds).
    - Pre-registered pass criteria: (1) Zero invalid T1–T3 compositions accepted; (2) Zero promotion of formal Lean certification or observational fit into unsupported causal claims; (3) High recovery of the discriminating experiment/mechanism when identifiable, and honest `OBSERVATIONALLY_EQUIVALENT` / `MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED` abstention when not identifiable.

### Phase 4 (Milestone 10 — Prospective & Blind Empirical Discovery)
**Goal:** Apply the validated M9 compositional discovery + BOED engine to real historical & prospective economic questions (e.g., inflation transmission under varying fiscal/monetary regimes, credit-cycle amplification, energy-to-core pass-through), strictly under pre-registered protocols with dated prospective forecasts and revocable evidence-bound warrants.

---

## 3. Immediate Proof-of-Concept Built Alongside This Proposal

To de-risk Phases 1–3 concretely without touching any frozen milestone (`research/milestone-1` through `research/milestone-7`), we accompany this proposal with a standalone, executable proof-of-concept under `research/formalgen-investigation/poc/`:

1. **`reproduce_formalgen.py`** — Reproducible script verifying FormalGen's shipped `sunflower_bamboo` evaluation, CalculiX `.dat` replay, `connection_screen.py`, and `mutation_benchmark.py`.
2. **`economic_composition_poc.py`** — Self-contained prototype demonstrating:
   - 7-tuple `EconPort` typed interfaces with 6-axis Economic Dimensional & Prefix Algebra;
   - Z3 `QF_LRA` joint linear domain screening (catching stock–flow, nominal–real, frequency, and regime/bound incompatibilities);
   - Quadruple-entry Stock-Flow Consistency (SFC) verification;
   - Working **Addition** (adding a Minsky Private-Debt Feedback branch), **Substitution** (replacing Demand-Slack Phillips pricing with Wage–Price Conflict pricing), and **Crossover** (transferring a Credit-Spreads / Collateral-Constraint block with product-lift context carry) operators with FormalGen-style SHA-256 mutation receipts;
   - Automated **Lean 4.36.0 (Mathlib-free)** certificate emission (`poc_certificate.lean`) proving dimensional, domain-preservation, and accounting invariants + proof-reuse chaining across 2 mechanisms;
   - **Live Integration with Formal Economics' M7 Engine (read-only import):** compiling the Parent vs. Mutated Child directly into M7 `HypothesisSpec`s, checking observational equivalence, running M7's `compute_unbiased_eig` / assumption-aware BOED to identify which evidence source distinguishes the mutated model from the parent, and issuing an immutable M7 `ScientificVerdict` (`HYPOTHETICAL_DESIGN_CALCULATION_ONLY`, tier T7)!
3. **`test_economic_composition_poc.py`** — Automated pytest suite verifying all valid compositions, adversarial economic fault rejections (modeled on FormalGen's `mutation_benchmark.py`), Lean codegen structural invariants, and M7 BOED/warrant integration.

---

## 4. Attribution & Licensing Compliance Checklist (Apache 2.0)

Whenever adapted code from `lamm-mit/FormalGen` is introduced into Formal Economics (Milestone 7.1 or M9+):
1. Retain the original Apache 2.0 copyright notice and add an entry in `/Volumes/projects/formal_economics/NOTICE` crediting *FormalGen (Lee Marom & Markus J. Buehler, MIT LAMM, arXiv:2611.41809, Apache License 2.0)*.
2. Add a prominent modification notice header to every adapted file per Apache 2.0 §4(b).
3. Keep FormalGen's source SHA-256 / commit hash recorded in `DESIGN_DECISIONS.md` for full scientific traceability.
