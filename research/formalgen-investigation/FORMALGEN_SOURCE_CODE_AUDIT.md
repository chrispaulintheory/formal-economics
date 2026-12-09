# FormalGen Source Code Audit

**Audited Repository:** `https://github.com/lamm-mit/FormalGen`  
**Exact Upstream Commit Audited:** `84c9d2a565a9c4be022d13d3ca33522b044030e4` (`2026-12-01 15:14:59 -0500` — *"Move the supervisor instructions into the package"*)  
**Classification:** Exploratory research audit (NOT Milestone 9 completion; does not establish empirical validity, independent validation, or correctness of the current M7 warrant architecture).  
**License:** Apache License 2.0 (`LICENSE`, identical to Formal Economics' Apache 2.0 license)  
**Codebase Size:** 6,788 lines total across 19 Python package modules (`formalgen/`), 5 Lean 4 files (`lean/`), 2 benchmark scripts (`benchmark/`), and 3 utility scripts (`scripts/`)  
**Toolchain Pinned in FormalGen:** Python $\ge$ 3.11 (`sympy==1.14.0`, `numpy==2.4.6`, `networkx==3.6.1`, `openai==3.13.0`, optional `z3-solver==5.1.0.0`), Lean `v4.12.0` + `mathlib4 @ v4.12.0`  
**Local Reproduction Environment:** `macOS-15.6.1-arm64`, Python `3.13.12` (`research/milestone-5/.venv`), `sympy==1.14.0`, `numpy==2.5.5`, `scipy==1.18.1`, `z3==5.5.0`, `networkx==3.7`, `pytest==9.2.0`.

---

## 1. Repository Inventory & Module-by-Module Audit

### 1.1 Core Python Package (`formalgen/`, 5,839 LOC)

| Module | LOC | Responsibility | Code Quality & Engineering Assessment |
|---|---:|---|---|
| `composition.py` | 715 | Full PDF-to-composition LLM loop (`run`), OpenAI Responses API caching (`ask`), `pdftotext` extraction, regex verbatim quote check (`evidence_errors`), provenance alignment, stall detection, `result_records` SHA-256 verification. | Clean, compact, strong provenance discipline (SHA-256 on PDFs, text, candidates, references, audits). Hard-coupled to OpenAI Responses API (`gpt-6-astra`, `reasoning.effort="max"`, `background=True`, `prompt_cache_options`). |
| `verification.py` | 361 | Subprocess-isolated verifier (`verify`, `check`), categorical contract generator (`categorical_contract`), dynamic-to-static wrapper (`dynamic_contract`), axiom audit (`audit_certificate`), proof-repair harness (`repair_proof`), acceptance validator (`accepted`). | **Standout module.** Hashes *every* implementation `.py`, `.lean`, `.olean`, and toolchain file before and after verification (`implementation == ...`). Strictly enforces `ALLOWED_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}`. |
| `lean_static.py` | 640 | Compiles JSON static-map records into Lean 4 (`emit_lean`): structures `O0..Ok`, predicates `Valid*`, pre-simplification `guards()`, SI dimension proofs `unit_claims()` over `Fin 6 → ℚ`, existential `nonempty_*` witnesses, `candidate_equals_reference`, and byte-preserving `_repair_source()`. | **Highest-value reusable architecture.** Uses `_DenyExternalSolvers` import hook to guarantee neither `sympy` nor `z3` can contaminate static Lean generation. `_REPAIR_FORBIDDEN` regex + exact byte-offset splicing locks theorem statements rigorously. |
| `leangen.py` | 461 | Emits Lean 4 ODE dynamical certificates (`lean_genome`) using SymPy Jacobians, Fréchet derivative witnesses (`HasFDerivAt`), multilinear corner certificates for rational bounds, and `DynMorC` instantiations. | Clever symbolic-to-Lean compiler for smooth finite ODEs, but deeply coupled to continuous-time physics ($\dot{x} = f(x, e)$, `Mathlib.Analysis.Calculus.FDeriv`, trig bounds). |
| `leanexpr.py` / `leanbounds.py` | 134 | SymPy-to-Lean real expression emitter (`_lean_term`) and trigonometric bound helpers. | Small utility modules; Mathlib-specific (`Real.sin`, `Real.pi_gt_three`, etc.). |
| `discovery.py` | 147 | Structural edit validator (`check_diagram_edit`), path splicer (`apply_edit`), output comparator (`compare_outputs`). Handles `replace`, `attach`, `substitute` (with explicit `changes` diff), and `donor` crossover (with **product-lift context carry**). | **Directly adaptable goldmine.** Enforces exact immutability of retained parent maps/objects/params and monotonicity of regime conditions (`set(original['conditions']) <= set(candidate['conditions'])`). |
| `library.py` | 118 | Registry publisher (`publish`), Lean replay (`replay`), SHA-256 case/mutation manifest verification (`read_case`, `read_mutation`), and corpus-novelty check (`corpus_discovery`). | Clean manifest-hash verification and corpus-relative novelty check (`no_equivalent_found_in_screen` anchored to exact PDF quotes). |
| `genome.py` | 244 | Dataclasses `DynObject`, `DynMorphism`, `Genome`; symbolic dimensional analysis; scale-class port matching (`interface`, `join_errors`, `interface_errors`); canonical JSON hashing. | Useful design pattern for typed port checks and canonical hashing, though specialized to continuous ODEs. |
| `fields.py` / `interpret.py` | 457 | PDE Galerkin/collocation discretization (`discretize`, `slab_first_mode`), coordinate fiber reduction (`reduce`), and safe AST parser (`expression`, `parse` avoiding `eval`). | `interpret.py`'s AST-only expression parser (extracting division guards before SymPy cancellation) is a great safety pattern; PDE discretization is materials-specific. |
| `prompts.py` | 354 | All 7 LLM system/stage prompts (`EXPERT`, `REFERENCE`, `COMPOSE`, `REVIEW`, `REFERENCE_LINKS`, `DYNAMIC_REFERENCE`, `STATIC_REFERENCE`, `STATIC_COMPOSE`, `LEAN_PROOF`). | Unusually disciplined prompt engineering: explicit withholding of terminal formulas, separation of `basis` vs `source_id`, ban on narrowing domains to obtain a proof. |
| `simulation.py` | 158 | Pre-registered simulation planner (`PLAN`), LLM Python script writer (`SCRIPT`), solver execution (`subprocess.Popen`), mesh convergence judge (`judge`), and closed loop (`loop`). | Good pre-registration pattern (saves `plan.json` & `expected.json` before solving and hides `expected.json` from script writer). **Security caveat:** executes LLM-generated `test.py` unsandboxed on host. |
| `testing.py` | 309 | CalculiX `.inp` deck validator (`deck_errors`, keyword allowlist), `.dat` parser (`read_dat`), archived replay (`replay`), and live FEA workflow (`workflow`). | Physics/CalculiX-specific, though the deterministic `.dat` hash-verified replay pattern is clean. |
| `supervisor.py` / `supervisor.md` | 225 | Autonomous supervisor (`supervise`, `supervise_test`, `return_miss`) with actions `read`, `restart`, `edit`, `correct`, `revisit`, `stop`. | **Critical governance finding:** `edit()` allows the live LLM supervisor to modify `composition.py`, `prompts.py`, `diagram.py`, and `simulation.py` mid-run (guarded only by an AST equality check on 9 `FIXED` symbol names). **Unacceptable for Formal Economics' frozen-protocol standard.** |
| `diagram.py` / `plotting.py` / `patterns.py` | 1,460 | Automated matplotlib/networkx string-diagram renderer (`draw_diagram.py`) and port extraction utilities. | Nice visualization utilities, though heavily styled for mechanical string diagrams. |

### 1.2 Lean 4 Infrastructure (`lean/`, 296 LOC)

| File | LOC | Contents & Assessment |
|---|---:|---|
| `lean-toolchain` | 1 | `leanprover/lean4:v4.12.0` (**24 minor versions behind** Formal Economics' `v4.36.0`). |
| `lakefile.lean` | 13 | Pulls full `mathlib4 @ v4.12.0` (gigabyte-scale dependency; Formal Economics deliberately uses zero external Lean dependencies). |
| `Prelude.lean` | 18 | Imports 18 Mathlib real-analysis / calculus / tactic modules (`Ring`, `FieldSimp`, `Linarith`, `Positivity`, `FDeriv`, `ExpDeriv`, `TrigDeriv`). |
| `Static.lean` | 49 | Defines `StaticFamily P := Discrete P ⥤ Type`, `ofFamily`, `ofMap`, `product`, `copy`, `discard`, `monoidal`, `symmetric`. Remarkably concise (49 lines!), and notice: the entire algebraic category interface could be replicated in **~40 lines of pure Mathlib-free Lean 4.36.0** without pulling Mathlib's `CategoryTheory`! |
| `Dyn.lean` | 150 | Defines `DynObjC`, `DynMorC` (with `HasFDerivAt` Jacobian uniqueness `DynMorC.ext`), `DynMorC.sim`, `Category DynObjC`, `tensor`, `tensor_id`, `interchange`. Requires Mathlib calculus. |
| `DynTest.lean` | 66 | Unit tests for `Dyn.lean`. |

### 1.3 Benchmarks, Scripts & Shipped Data (`benchmark/`, `scripts/`, `examples/`, `corpus/`)

| File | LOC | Audit Finding |
|---|---:|---|
| `benchmark/connection_screen.py` | 323 | Implements KG construction, typed signature filtering, exact `Fraction`-based linear constraint parsing, Z3 `Optimize` outer intervals (preserving open/closed flags!), and Z3 `QF_LRA` joint satisfiability with disjunctive bindings. **Self-contained, clean, directly adaptable.** |
| `benchmark/mutation_benchmark.py` | 322 | Controlled perturbation harness testing 6 single faults + equivalent rewrite + feature-off control across 4 screening layers (`kg`, `typed`, `composition`, `kg_contracts`), plus lossless graph round-trip test. **Directly adaptable pattern for Formal Economics' adversarial mutation tests.** |
| `scripts/run_example.py` & `replay_certificates.py` | 63 | Clean offline replay drivers for `examples/sunflower_bamboo` and archived `.lean` certificates. |

---

## 2. Critical Discrepancies & Subtle Limitations Found in Code (Not Obvious From Paper)

1. **Public repository ships 2 of 32 mechanisms and 1 of 5 benchmark families.**
   - Paper Figure 5 evaluates **32 mechanisms, 295 objects, 33,631 directed pairs, and 59,653 multi-mechanism proof-reuse chains**, and Section 4.2 evaluates **5 mutated designs (44 cases)**.
   - The public GitHub repo ships ONLY **2 source mechanisms** (`bamboo_radial_gradient` and `plant_phototropism`) in `examples/registry.json` and `benchmark/interfaces/`, **1 mutation case** (`sunflower_bamboo`) in `benchmark/example/`, and **zero proof-reuse chain-enumeration script** (the Figure 5e experiment cannot be re-run directly from this checkout).
   - `corpus/bioinspired.csv` and `corpus/physics.csv` contain metadata lists only (no PDFs, appropriately due to copyright).
2. **Dimensional analysis in `lean_static.py` is prefix-blind.**
   - Look at `formalgen/units.json`: `"mm": "m"`, `"cm": "m"`, `"um": "m"`, `"MPa": "kg/(m*s**2)"`, `"GPa": "kg/(m*s**2)"`, `"deg": "1"`, `"rad": "1"`.
   - `unit_claims()` checks only 6-vector SI base exponents (`Fin 6 → ℚ`), NOT numerical unit-prefix factors! Adding `mm + m` or `MPa + GPa` passes the Lean dimensional theorem silently unless explicitly converted (`scales.json` stores `magnitudes`, but `lean_static.py` never imports `scales.json`!). `docs/verification.md` candidly acknowledges this ("Equal dimensions establish neither equal physical quantities nor a numerical unit conversion"). In economics, confusing **billions vs. millions** or **annualized vs. quarterly rates** or **nominal vs. real dollars** would be fatal if left unchecked.
3. **Existential `nonempty_O_k` allows vacuous domain proofs at other parameter values.**
   - `lean_static.py:429` generates `∃ p : O0, ∃ x : O_k, ValidParameters p ∧ ValidO_k p x`. As `docs/verification.md` notes, proving non-emptiness at *one* parameter vector `p` does not guarantee that the object's domain is non-empty for *every* admissible parameter vector `p` (`∀ p, ValidParameters p → ∃ x, ValidO_k p x`).
4. **Static compositions are restricted to a single sequential path (`path: [...]`).**
   - Look at `prompts.py:238` and `examples/sunflower_bamboo/candidate.json`: because `emit_lean` compiles a single linear sequence `path`, parallel branches must be flattened into wide product objects carrying unmodified variables via explicit identity assignments (`"Theta_A": "Theta_A"`, `"clearance": "clearance"`, etc., up to 37 fields per object in `O4`!). That works for 11 maps but causes field bloat in large multi-sector economic models unless true DAG/monoidal wiring compilation is added.
5. **No support for implicit equilibrium systems, discrete time with expectations, or stochastic terms.**
   - `lean_static.py` handles explicit closed-form assignments `dst[f] = expr(src, params)` over `ℝ` (no implicit fixed points $F(x, y) = 0$, no `max`/`Piecewise` constraints like Zero Lower Bound $i_t = \max(0, \dots)$, no discrete-time expectations $\mathbb{E}_t[\pi_{t+1}]$, no random shocks $\varepsilon_t$).
6. **Live self-modifying supervisor (`supervisor.py`) & unsandboxed `simulation.py`.**
   - Allowing an LLM to edit `composition.py` or `prompts.py` mid-run breaks strict protocol reproducibility and creates an auditability hole if subtle logic outside the 9 `FIXED` names changes. Similarly, executing LLM-generated `test.py` via host `subprocess.Popen` requires container isolation.
7. **OpenAI-only, single-model lock-in (`gpt-6-astra` Responses API).**
   - `composition.py:120-165` hard-codes `api.responses.create` with `background=True`, `prompt_cache_options`, `reasoning={"effort": "max"}`, and `openai==3.13.0`. Formal Economics should remain model-agnostic and offline-testable.

---

## 3. Live Reproduction Results & Verification-Kind Distinction (Executed in Local Sandbox)

Using `research/milestone-5/.venv/bin/python` (Python `3.13.12`, `sympy==1.14.0`, `numpy==2.5.5`, `scipy==1.18.1`, `z3==5.5.0`, `networkx==3.7`), we ran offline reproductions from upstream commit `84c9d2a565a9c4be022d13d3ca33522b044030e4` with zero LLM API calls. We strictly distinguish four verification kinds:

| Verification Kind | Executed Here? | Exact Scope & Status |
|---|---|---|
| **Archived simulation replay** | **Yes** | `testing.replay()` re-parsed FormalGen's shipped, SHA-256-verified CalculiX `.dat` solver outputs (`flax_diagonal_*.dat`, `flax_aligned_*.dat`) against composed predictions (`passed`). |
| **Newly executed FEA/JAX simulations** | **No** | Neither CalculiX (`ccx`) nor JAX finite-strain solves were freshly executed on this machine. |
| **Generated Lean 4 certificates** | **Yes** | Both `formalgen.lean_static.emit_lean()` (1,665 lines, 239 theorems) and our PoC `emit_econ_lean436_certificate()` (73 lines, 10 theorems) generated source `.lean` files cleanly. |
| **Lean kernel-verified certificates** | **No (sandbox boundary)** | Neither FormalGen's Lean 4.12+Mathlib certificate nor the PoC's Lean 4.36.0 certificate was compiled by the `lean` binary in this sandbox (`~/.elan/bin` is outside workspace sandbox permissions). Kernel compilation remains an explicit verification step outside the sandbox. |

### Recorded Offline Reproduction Numbers

1. **Sunflower–Bamboo Case Integrity, Evaluation & CalculiX Replay (`examples/sunflower_bamboo`):**
   - `library.read_case()`: All **16 files** passed SHA-256 manifest verification.
   - `composition.evaluate_path()` vs `evaluate_reference()`: Exact agreement across all terminal fields within `rel_tol = 1e-10`.
   - `discovery.compare_outputs()`:
     - Outer-wall modulus $E_o$: `3.972 GPa` ($53^\circ$) → `10.750 GPa` ($0^\circ$) (`2.706×`)
     - Flexural rigidity $B_g$: `6,049.03 N·m²` → `14,882.38 N·m²` (**`2.4603×`**, matching paper's `2.46×`)
     - Beam stiffness $S_g$: `35.44 kN/m` → `87.20 kN/m` (**`2.4603×`**)
   - `testing.replay()` (re-parsing archived CalculiX `.dat` solver outputs with SHA-256 verification):
     - Status: **`passed`**
     - Fine mesh ($53^\circ$): observed `6,090.25` vs expected `6,049.03` (`+0.681%` error, mesh change `0.187%`)
     - Fine mesh ($0^\circ$): observed `14,903.38` vs expected `14,882.38` (`+0.141%` error, mesh change `0.108%`)
     - Rigidity ratio error: `-0.537%` (simulated **`2.4471×`** vs predicted `2.4603×`).
   - `lean_static.emit_lean()`: Emitted a **1,665-line Lean 4 certificate with 239 theorems** cleanly offline (before `verification.py` appends categorical family declarations to reach 246). *(Full `lake build` of FormalGen's Mathlib v4.12.0 certificate was not executed because Formal Economics' workspace pins Lean 4.36.0 without Mathlib and elan lives outside the sandbox.)*
2. **Compositional Connection Screen (`benchmark/connection_screen.py` on shipped 2-parent interfaces):**
   - Mechanisms: `2`, Objects: `23`, Proposed KG object pairs: `2` (`1` failed field signature, `1` unbound recipient input) → **`0` compositional graph links**, confirming quantitatively that sunflower phototropism and bamboo radial grading cannot be wired directly without an explicit intervening coupling law.
3. **Mutation Fault-Detection Benchmark (`benchmark/mutation_benchmark.py` on `benchmark/example/sunflower_bamboo`):**
   - 9 controlled variants (`original`, `equivalent_rewrite`, `unit_error`, `parent_law_change`, `constitutive_sign`, `balance_error`, `removal_error`, `binding_error`, `feature_off`):
     - Baseline KG retained `9/9` (`7` faulty; valid-target yield **`22.2%`**)
     - Typed KG retained `8/9` (`6` faulty; valid-target yield **`25.0%`**)
     - Compositional screen retained **`2/9`** (`original` + `equivalent_rewrite` ONLY, `0` faulty; valid-target yield **`100.0%`**, **`4.5×` enrichment**)
     - Lossless graph round-trip (`kg_contracts`): **`100.0%` identical** to `composition`.

---

## 4. License & Component Reuse Classification Matrix

Because **both FormalGen and Formal Economics use Apache License 2.0**, code adaptation or direct reuse is legally permitted provided we retain copyright notices, include a `NOTICE` attribution entry, and mark modified files per Section 4 of Apache 2.0.

| FormalGen Component | Decision | Rationale for Formal Economics |
|---|---|---|
| `formalgen/discovery.py` (`check_diagram_edit`, product-lift crossover, explicit `changes` diff) | **ADAPT** | Directly encodes immutability of retained parent mechanisms and monotonic regime strengthening. Needs extension to DAGs, T1–T8 epistemic tiers, and institutional regimes. |
| `benchmark/connection_screen.py` (signature screening + exact `Fraction` linear parser + Z3 `Optimize` & `QF_LRA` joint screen) | **ADAPT** | Cleanest, highest-ROI component for M9 search-space reduction. Must be extended with economic dimensions (`Currency`, `RealGood`, `Time`, `PriceIndex`), stock/flow/rate carriers, frequency, and institutional regime flags. |
| `formalgen/lean_static.py` (`guards()`, `_repair_source()`, `_REPAIR_FORBIDDEN`, `_DenyExternalSolvers`, `emit_lean` architecture) | **ADAPT** | Byte-preserving proof repair and pre-simplification guard extraction are best-in-class. Must be ported from Lean 4.12 + Mathlib (`ℝ`) to Formal Economics' **Lean 4.36.0** (exact `ℚ` / integer accounting or optional lightweight real arithmetic) and upgraded with prefix-aware economic units and universal fiber non-emptiness. |
| `formalgen/verification.py` (SHA-256 input/implementation hashing, subprocess isolation, axiom audit) | **ADAPT** | Directly solves **M7 Review Failure F1** (binding verdicts, datasets, code hashes, and certificates into tamper-evident manifests)! |
| `benchmark/mutation_benchmark.py` (controlled perturbation harness + lossless KG round-trip) | **ADAPT** | Excellent template for testing Formal Economics' compositional screening against adversarial economic faults (stock-flow error, nominal-real conflation, sign flip, omitted accounting identity). |
| `lean/Static.lean` (`StaticFamily P`) | **REIMPLEMENT (Mathlib-free)** | Only 49 lines; trivially reimplemented in pure Lean 4.36.0 without taking a multi-GB Mathlib dependency. |
| `formalgen/library.py` (`read_case` manifest verification, `corpus_discovery` quote-anchored novelty) | **ADAPT** | Pairs cleanly with Formal Economics' existing M2 `locate_corpus.py` verbatim-quote verifier. |
| `formalgen/interpret.py` (AST-only expression parser) | **REUSE / ADAPT** | Safe, `eval`-free symbolic expression ingestion preserving unsimplified denominators. |
| `formalgen/prompts.py` (withheld-reference discipline, `basis` vs `source_id` provenance) | **ADAPT** | Strong methodological patterns for future literature-extraction tooling, rewritten for economic claims and T1–T8 roles. |
| `formalgen/leangen.py`, `lean/Dyn.lean`, `fields.py` (continuous ODE Fréchet derivatives & PDE Galerkin) | **REJECT (for core macro)** | Macroeconomics is predominantly discrete-time, stochastic, expectation-driven, regime-switching, and simultaneous (equilibrium/accounting). Replace with discrete-time stochastic SFC/DSGE + SCM/SVAR representations. |
| `formalgen/simulation.py`, `testing.py` (CalculiX FEA & unsandboxed LLM script execution) | **REJECT** | Replace with Formal Economics' pre-registered econometric/causal identification, synthetic twin validation, and assumption-aware BOED engine (keeping only the pre-registration/blinding discipline). |
| `formalgen/supervisor.py` (autonomous mid-run source-code editing) | **REJECT** | Violates Formal Economics' frozen-protocol and independent-review guarantees. Only deterministic, read-only diagnostic routing should be used. |
| `formalgen/composition.py` (`ask()` OpenAI Responses API lock-in) | **REJECT (API layer)** | Keep Formal Economics model-agnostic and deterministic/offline-verifiable; reuse only the deterministic `digest()` / receipt-logging pattern. |
| `formalgen/units.json` (prefix-blind SI table) | **REJECT** | Replace with an explicit **Economic Dimensional & Unit-Scale Algebra** (tracking currency, price-level deflation, stock vs flow per period, scaling factors, and frequency). |
