# Formalization strategy: what belongs in Lean, and what does not

**Status:** Milestone 2 proposal, 8 December 2026.

**Principle.** Formalization does not establish empirical truth. A Lean proof shows that a conclusion follows from stated premises. It does not show that the premises are true, that they translate the author faithfully, or that they apply to an episode. The architecture below keeps those questions in separate places so they cannot be confused.

## 1. Minimal architecture

Five layers. They are linked by identifiers, not by software. Each layer has its own standard of evidence.

| Layer | Files | What it records | Standard of evidence | Checked by |
|---|---|---|---|---|
| **1. Provenance** | `corpus_quotes.yaml`, `INFLATION_PRIMARY_SOURCE_CORPUS.md`, `sources/` (git-ignored) | Verbatim passages, dates, context, author's qualifications | Exact match with the source text; publication date and version | `tools/locate_corpus.py` (exact match); human reading (context) |
| **2. Interpretation** | `claims/*.yaml` | Readings, labelled term senses, premises with role and status, mechanisms, predictions | A sympathetic reader from each school should accept the reading. Not yet tested. | `tools/check_claims.py` (form only); review by Astra and by school readers |
| **3. Formal** | `lean/FormalEconomics/Experimental/Disagreement.lean` | Definitions, identities, conditional theorems, equivalences, countermodels, incompatibility results | Kernel-checked derivation; axiom audit | `lake env lean`, `scripts/PrintAxiomsExperimental.lean` |
| **4. Causal** | `mechanism` blocks in claim records | Nodes, edges, stages, which premises license which edges, what is invariant under an intervention | Coherence with the premises. Identification needs layer 5. | Human review; no algorithm runs on the graphs yet |
| **5. Empirical** | `EMPIRICAL_DISCRIMINATION.md` (designs only) | Interventions, observables, estimands, identification arguments, forecast scoring rules | Pre-specified design; real-time data vintages; identification assumptions stated | Not executed this milestone |

**How the layers connect.** Each claim premise cites a quotation id (layer 1). A comparison's disagreement can cite a Lean theorem name (layer 3), and the checker confirms the theorem exists. Mechanism edges cite premises. Empirical designs cite disagreement ids. **A conclusion never moves up a layer without a stated bridge.** A Lean theorem about `ValuationFits` says nothing about the US in 2021 unless a layer 2 record argues that the definition translates a source and a layer 5 design supplies the data.

**Why not a single tool.** Each layer can be checked by Astra separately. A single application would hide the joins between them, and those joins are where most errors entered in Milestone 1 (Astra's M1 findings 1, 2 and 6 are all translation errors, not proof errors).

## 2. What Lean is used for, and why

| Component | Lean? | Reason | Milestone 2 example |
|---|---|---|---|
| Definitions of labelled senses | Yes, when two senses must be compared exactly | Makes "same word, different meaning" checkable | `Definitions.SomePeriodInflation` and `ContinuousRise` |
| Typed quantities | Partly | Nat and Int with fixed scaling avoid Mathlib. Real-valued work needs Mathlib (see §4). | Prices are index values × 100 |
| Mathematical and accounting identities | Yes | Identities are shared ground. Proving equivalence of different wordings shows that a disagreement is not about them. | `Accounting.wordings_equivalent` |
| Logical implications and conditional theorems | Yes | Locates which premise carries a conclusion | `Determinacy.active_unique` (needs the rule premise) |
| Equivalence relations | Yes | Type 2 outcomes | `wordings_equivalent` |
| Counterexamples and countermodels | Yes, and these are the most valuable | They refute a claimed universal within the formal language | `Determinacy.passive_indeterminate` (the equation alone does not determine P) |
| Compatibility and incompatibility | Yes, with a satisfiability witness | An incompatibility result is vacuous unless each side is satisfiable alone | `Closures.closures_incompatible` plus `each_closure_satisfiable` |
| Residual-inference traps | Yes | Shows formally when a fit is guaranteed by construction | `Residual.residual_backing_always_fits`, `backing_measure_can_refute` |
| Natural-language interpretation | **No** | Fidelity to an author is a judgement made by readers | Layer 2 |
| Source provenance | **No** | Dates, versions and context are document facts | Layer 1 |
| Causal graphs | **Not now** | Graphs are data. Identification theory in Lean would be a research project of its own. | Layer 4 |
| Statistical estimation, data analysis | **No** | A different standard of evidence; belongs in versioned scripts with data vintages | Layer 5 |
| Historical and institutional research | **No** | Needs documents and dates (compare Astra's M1 institutional table) | Layers 1 and 5 |
| Uncertainty | **No** | No credible numbers exist to encode. Words and open status are used instead. | Layer 2 |

**The Lean module.** It has 13 theorems. All check with core Lean 4.36.0. No `sorry`, `admit`, `native_decide` or added axiom appears. Axiom use: 7 theorems use none; 2 use `propext` only; 4 use `propext` and `Quot.sound`. The module is isolated: it imports nothing from `FormalEconomics` and is not in the default build target. The planning note said "at most two small Lean results". There are five small sections, because Chris added the three control comparisons after approving the plan. Every theorem answers a question named in the disagreement map. None was added to raise the count.

**What the Lean results do not show.** They do not show that the toy definitions translate Cochrane's or MWW's models faithfully. Prices are integers, there is no uncertainty, and models have one or two periods. `closures_incompatible` is about the two closures as defined, not about either theory as a whole.

## 3. Existing methods and research: what each offers

For each method, Chris's five questions are answered: what problem it solves, what it cannot establish, how it applies here, whether it fits Lean, and whether it is preferable to building our own. The literature references are standard works that I cite from general knowledge. I did **not** re-read them in this milestone, and Astra should check that each is characterized correctly.

| Method (key reference) | Solves | Cannot establish | Application here | Lean | Prefer to own approach? |
|---|---|---|---|---|---|
| **Mechanistic explanation** (Machamer, Darden and Craver 2000, *Philosophy of Science* 67) | Breaks an explanation into entities, activities, organisation and stages | Whether a mechanism operates or dominates | Mechanism stages in claim records; map §6 | Entities and types only | **Yes, adopted** for the mechanism field |
| **Structural causal models** (Pearl 2009, *Causality*; Peters, Janzing and Schölkopf 2017) | Separates association, intervention and counterfactual. Gives graphical identification criteria. | Which graph is true. Graphs that are Markov equivalent share one observed distribution. | `invariant_under_intervention`; E3–E5 designs | Possible in principle, costly; not attempted | **Yes, as a vocabulary.** Tools such as DoWhy or dagitty were **not** installed or evaluated. Deferred until a design needs automated identification. |
| **Observational equivalence and identification in econometrics** (Rothenberg 1971, *Econometrica*; Cochrane 2011, *JPE*, on Taylor-rule identification) | When parameters can be recovered from data | Anything outside the model class | FTPL versus passive regimes (FTPL-06; E5) | Already formalised by Kirkby (§4) | **Reuse Kirkby; don't duplicate** |
| **Theory equivalence and translation** (Glymour 1970; Barrett and Halvorson 2016, *J. Philosophical Logic*, on definitional and Morita equivalence) | When two theories in different vocabularies say the same thing | Whether a translation matches authors' intent | Type 1 and 2 detection; CTRL-A, CTRL-B | **Good fit.** Equivalence and translation maps are natural Lean objects. | **Yes**, in a light form: explicit sense maps (map §3), with Lean only for exact cases |
| **Theory reduction** (Nagel 1961, *The Structure of Science*) | Whether one theory's laws derive from another's via bridge laws | Usefulness of either theory | Could ask whether demand-pull "reduces" to a sticky-price FTPL model. Not attempted. | Possible | **Deferred.** Neither theory is stated precisely enough in the corpus. |
| **Underdetermination** (Laudan and Leplin 1991, *J. Philosophy*) | Whether empirical equivalence implies epistemic equivalence | No procedure | Frames "unresolved" as a legitimate result | No | Framing only |
| **Stock-flow consistent accounting** (Godley and Lavoie 2007, *Monetary Economics*) | Ensures every flow comes from somewhere and goes somewhere | Prices, behaviour or causation | Shared identity layer (CTRL-A); future check that a joint model conserves flows | **Good fit** for identities | **Yes, as shared ground.** Python SFC packages were not evaluated. |
| **Argument mapping and interchange** (Toulmin 1958; the Argument Interchange Format of Chesñevar et al. 2006) | Typed premises, warrants and attacks | Soundness | Premise roles and status; comparison records | No | **Borrowed the idea, not the format.** AIF tooling would add complexity without a clear gain at this size. |
| **Provenance standards** (W3C PROV-O, 2013) | Machine-readable who, what and when | Content correctness | Used only as a checklist for corpus fields | No | **Checklist only** |
| **Formal ontology** (for example BFO / OWL) | Shared typed vocabularies, reasoning over classes | Empirical truth. It also tends to force one definition per term. | Labelled senses do the job without forcing merger | Poor fit | **Not adopted.** It conflicts with Chris's rule not to force a universal definition. |
| **Formal verification** (Lean 4 core, as in M1) | Kernel-checked derivations | Truth of premises; fidelity of translation | Layer 3 | — | **Yes**, restrained |

**Recommendation.** No new formalism is needed. The combination used here (labelled senses, typed premises, staged mechanisms, small Lean checks, pre-specified empirical designs) covered every case in the corpus. The weakest part is layer 2 (interpretation), where review by readers sympathetic to each school, not more tooling, is what is missing.

## 4. Libraries worth reusing, and when

| Library | State checked | Reuse now? | When |
|---|---|---|---|
| **LeanEconomics/MonetaryEconomics** (Kirkby), commit `5367db1` | Five source files and the lakefile read on 8 Dec 2026. Astra's theorem names and line numbers all match: `flow_tvc_iff_pv` L121, `nominal_valuation_iff` L237, `foreign_default_required` L264, `cb_purchase_neutral` L37, `independence_default_vs_inflation` L78, `recipe` L466, `oe_both_ways` L476, `reverse_engineer_leeper` L277. No `sorry`, `admit` or `axiom` appears in those five files. **Not built.** | **Cite, do not import.** It pins Lean and Mathlib v4.34.0 (lakefile `rev = "v4.34.0"`). FE is on core Lean 4.36.0. Importing would add Mathlib and a version reconciliation. | When FE needs real-valued valuation results, for example to state the FTPL price-level result with expectations. Needs Chris's approval to add Mathlib. |
| **MathEconLib** (local clone, Lean and Mathlib 4.36.0) | Surveyed in Milestone 1 | No | If FE moves to Mathlib, it is the natural home for general economics results |
| **Mathlib** | Not a dependency | **No.** Not needed for this milestone's results. | Needed for ℝ, expectations, infinite sums. Ask before adding. |
| **Causal inference packages** (DoWhy, dagitty and others) | Not installed, not evaluated | No | When a layer 5 design reaches estimation |

## 5. Next formal steps (proposed, not done)

1. State the FTPL price-level result with Mathlib reals by importing or mirroring Kirkby's `nominal_valuation_iff`. This would replace the Nat toy in `Determinacy`. It needs approval for Mathlib.
2. Add a two-period sticky-price closure. Prove which impact predictions it shares with each of the two closures in `Controls.Closures`. That would test the "stages of a common process" hypothesis (map §6) formally instead of in prose.
3. Formalise a capacity-constrained supply block and check whether it can coexist with the valuation equation. That tests whether CMP-01 really is conditionally compatible.
