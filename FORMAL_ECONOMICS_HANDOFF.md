# Formal Economics — Project Handoff

Handoff from a planning conversation (8 Dec 2026), covering Claude, ChatGPT and the project owner, to a code project. It records what was decided, what was learned, and the exact next task. Read the whole file before writing code.

Full feasibility review (Claude Doc): https://claude.ai/artifact/JeHtyMbRWebcFuUSZs1d4Q

---

## 1. Where the project started

The original proposal was an **AI-powered economic discovery lab for macOS**. It was modeled on MIT's FormalGen (Marom & Buehler, arXiv 2611.41809, 30 Nov 2026), which uses agents, category theory and Lean to compose and verify physical mechanisms. The aim was to extract economic mechanisms from many schools (Fisher, Minsky, Keen, Godley, MMT, Shaikh, Nitzan–Bichler, Goodwin, Keynes, Brunnermeier, neoclassical, Austrian and others), combine them, and test which combinations predict reality, without allegiance to any school.

## 2. Key conclusions from the feasibility review

- **Verdict:** the infrastructure is buildable and worthwhile. A single "unified framework with strong predictive power" is very unlikely and should not be the success criterion. Reframe the project as a **mechanism tribunal**: claims are typed by certainty, tested out of sample against simple baselines, and logged permanently.
- **Why the ceiling is low:** about 300 quarterly US observations, about 12 postwar recessions, regime change and the Lucas critique, few natural experiments, and simple benchmarks (random walk, AR, yield curve, SPF) that are hard to beat.
- **What transfers from FormalGen:** typed mechanism interfaces, compatibility-ranked composition, a cumulative library. **What doesn't:** finite-element validation (economics has no trusted simulator), stable laws, clean mechanism boundaries. Lean proves well-formedness and conditional consequences, not truth.
- **The "60,000 verified chains" figure is unconfirmed.** The abstract reports 100 verified connections and a 27× increase in certified two-mechanism chains when going from 8 to 32 mechanisms.
- **GDP Dynamics** (gdpdynamics.com), inspected through its public JS data files:
  - It is a static site with server-precomputed JS bundles.
  - The Minsky Report is a threshold score over 12 indicators (Hedge / Speculative ≥3 / Ponzi ≥5) and is fully reproducible.
  - The Goodwin page gives z-scored employment, wage share and profit share since 1967, with a "geometric trajectory + ML correction" forecast and expanding-window forecasts archived since 1978Q4.
  - The Policy Simulator is a Steve Keen *Minsky*-format system-dynamics model that runs client-side (RK4; 49 stocks, 87 flows, 119 parameters, 53 named loops, Lorenz-attractor productivity shocks, baseline drift subtracted).
  - The Nowcast covers only 3 quarters, and its method is undisclosed.
  - Weaknesses: no real-time vintages, no published scoring, asserted thresholds, and the tools disagree with each other.
  - Useful as a source of design ideas. The Minsky Report is a good first rebuild-and-score candidate.
- **Epistemic tiers** (use everywhere):
  - T1 accounting identity
  - T2 physical constraint
  - T3 institutional/legal rule, dated and able to expire
  - T4 identified causal mechanism
  - T5 statistical regularity
  - T6 behavioral assumption
  - T7 untested hypothesis
  - T8 normative judgment

  A model's certainty is capped at its weakest load-bearing tier. Only T1–T3 can be hard constraints.
- **Empirical track (runs in parallel, independent of the Lean work).** The first experiment asks whether credit, debt, distribution and sectoral-balance mechanisms add out-of-sample information about recessions and crises beyond the yield curve.
  - Arm A: US real-time recessions using ALFRED vintages.
  - Arm B: 18-country JST crises.
  - Ten mechanisms (term spread, credit impulse, credit gap, debt service ratio, profit squeeze, private sector balance, fiscal stance, credit spreads, house prices, monetary tightening).
  - Pre-registered Brier skill vs. term-spread probit, sealed test era, model confidence set.
- **Architecture, when it's time:** a headless Python engine first (DuckDB/Parquet, bitemporal as-of data, hash-chained forecast archive). A SwiftUI app comes later as a client. Julia, Rust and Lean are separate processes.
- **On the owner's MMT preference:** the project's own rules require testing every school equally. Much of MMT's core is T1/T3 (sectoral balances; endogenous money as described by central banks). Its behavioral claims are empirical and go to the tribunal.

## 3. The pivot: formalization first

The owner's deepest frustration is **language**: economists use the same words ("money," "debt," "capital," "savings," "investment") for different concepts and switch between them mid-argument. The project's first component is therefore a **formal language for economic reasoning**, built Lean-style.

Principles agreed so far:

- **Competing definitions coexist, but every one must be labeled** (`Money.broad`, `Money.base`). A bare term is a type error. Do not impose a single standard definition.
- Formalizing an argument splits disputes into **verbal** (they disappear once terms are labeled), **logical** (settled by proof) and **empirical** (sent to the data).
- **Prevent invalid inferences** rather than renaming words. Euphemisms get relabeled; an explicit inference chain can't be dodged.
- **No conclusion may inherit assumptions from the ordinary-language meaning of a word.**
- **A failed Lean proof does not show a claim is false.** The premises may be insufficient, the formalization incomplete, or the proof not yet found.
- An argument can fail in distinct ways that the system must tell apart: ambiguity, equivocation, invalid deduction, false premise, unsupported causal claim, unfalsifiable claim, category error.

### Worked example: "Bank lending creates money"

With quadruple-entry balance sheets, `Money.broad` (deposits plus currency held by non-banks) rises by the loan amount, while `Money.base` (reserves plus currency) is unchanged. Both are theorems, so the dispute is verbal. The empirical residue is whether reserves constrain lending, which is an institutional and behavioral question.

### Worked example: "Government debt is a burden on future generations"

The sentence splits into separately checkable readings:

| Reading | Status |
|---|---|
| Net financial burden on future generations (domestic-currency debt held domestically) | False by identity |
| Distributional transfer from taxpayers to bondholders | True by description |
| Foreign-held or foreign-currency debt | A real external claim |
| Crowding out of real resources | Empirical |
| Inflation | Empirical |
| Forced taxation via self-imposed rules | Institutional choice |

### Formalizing debt types (the core design)

"Issuer vs. user" is **not binary**. Whether an obligation can be settled depends on five things:

1. Denomination.
2. **Settlement asset.** This can differ from the denomination, as under Bretton Woods gold convertibility.
3. **Operational capacity** to create that asset.
4. **Legal authority** for that amount on that date.
5. **Consolidation boundary.** For example, Treasury alone vs. Treasury + Fed. Since 1981 the Fed hasn't bought Treasuries directly from the Treasury, and the debt ceiling is a statutory cap.

Everything is **indexed by regime and date**. The US in 1970 owed gold to foreign official holders, and convertibility ended in August 1971.

Key structure (sketch, not yet compiled):

```lean
structure Regime where
  date         : Nat
  canCreate    : Entity → Asset → Prop        -- operational capacity (T3, cited, dated)
  legallyMay   : Entity → Asset → Nat → Prop  -- statutory permission by amount
  consolidates : Entity → Entity → Prop       -- a MODELING CHOICE, documented
  convertsTo   : Asset → Option Asset         -- convertibility promises

inductive DefaultCause | assetShortage | legalBar | choice

-- core result: if CanSelfSettle R o, default cannot be caused by assetShortage
-- explicitly NOT implied: settlement is costless (inflation/FX/distribution = empirical layer)
```

Expected case classification:

| Case | Possible default causes |
|---|---|
| US Treasuries, consolidated | legalBar, choice |
| US Treasury alone at the debt ceiling | legalBar, choice |
| US 1970, gold convertibility | assetShortage possible |
| Japan, UK | legalBar, choice |
| Utah state bonds | all three |
| Italy, Greece (euro) | all three, unless ECB backstop (contingent premise) |
| Argentina dollar bonds | all three |
| Hong Kong currency board | gold-standard-like constraint |

**Neutrality test cases:** the UK 2022 gilt crisis (an issuer facing market turmoil, modeled as a `SettlementEffects` event, not insolvency), and the "deficits never matter" argument, which hits the same validator wall (missing premises about real resources).

Current context (as of Dec 2026): debt subject to the limit was about $40.33T on 30 Oct 2026, against a $41.1T limit. BPC projects hitting the ceiling around Feb–Mar 2027. GAO finds that debt-limit impasses raise Treasury borrowing costs.

## 4. Existing projects (verified on 8 Dec 2026 unless marked)

| Project | Status | Relevance |
|---|---|---|
| **MathEconLib** (mathecon.dev, github.com/matheconlib/matheconlib) | Verified. Lean 4 + Mathlib, Apache-2.0, co-founded 2026 by academic economists + Axiom Math (contributors include Dworczak, Kominers, Garg, Ken Ono, Daniel Lyng). Content so far: auctions/pricing. Monetary/fiscal theory is long-term scope only and empty. | **Primary contribution target.** Foundational changes need a design issue first; PRs must have no `sorry`/`admit`/`native_decide` and no extra axioms. |
| **Econlib** (github.com/danlyng/Econlib) | Verified. Lean 4, Apache-2.0, 4 stars, 1 commit. Proves Arrow, Gibbard–Satterthwaite, Walrasian existence/welfare, Nash, etc. Principle: "Invalid constructs should be impossible to express." | Design reference; same community as MathEconLib |
| **ROME** (Reference Ontology of Money; Amaral, Sales, Guizzardi, Porello, Guarino, 2020+) | Verified. OntoUML + OWL at purl.org/krdb-core/money-ontology, repo unibz-core/money-ontology | Vocabulary source; descriptive, not a prover |
| **FIBO** (edmcouncil/fibo) | Well established | Financial instruments/contracts; weak on macro |
| **Minsky** (Keen, GPLv3) | Verified | Godley tables generate SFC ODEs |
| **StockFlow.jl / AlgebraicJulia** | Verified | Category-theoretic composition of stock-flow models; closest thing to FormalGen-for-SFC |
| **Macroeconomic Model Data Base** (macromodelbase.com, Wieland) | Verified | 160+ structural models on a common platform; mainstream comparator |
| Amor Fati (Polish SFC "verified ledger") | **Unverified** (fetch rate-limited, no search hits) | Check before relying on it |
| andenick/macromodeling ("53 models, 11 traditions") | **Unverified** | Check before relying on it |

Nobody found so far has formalized **monetary sovereignty** or built an **ordinary-language argument validator**. Absence of evidence is not proof; keep checking.

## 5. Agreed plan

- **Option C, in sequence:** an open-source scientific foundation first (Apache-2.0, compatible with MathEconLib), the native macOS app later.
- **Immediate objective:** demonstrate that formal economic language resolves ambiguities in *real* arguments. Not a full theory, not an app, not "prove MMT."
- **Roles:**
  - Owner: direction, economic questions, final decisions.
  - Claude: Lean implementation, architecture, technical research.
  - ChatGPT: independent adversarial review, counterexamples, methodology.
  - Lean: verification.
  - External economists: criticism.
  - Neither AI is the authority on economic truth.
- **Proposition triage** (from Claude's review of ChatGPT's MON-001…008):
  - MON-001 and MON-003 are definitional choices.
  - MON-002, 004, 005, 007 and 008 are short but useful theorems.
  - MON-006 is not a theorem; it marks where the formal layer stops and the empirical layer begins.
  - The proofs will be short. The valuable, contestable work is the **modeling choices**.
- **Milestone 1 (about 2 weeks):**
  - [ ] Agree a one-page charter
  - [ ] Git repo + Apache-2.0
  - [ ] Install Lean (`elan` appears to be on the owner's Mac already) and build MathEconLib
  - [ ] Define the foundational monetary concepts
  - [ ] Implement and **compile** `MonetaryObligations.lean`
  - [ ] Document real-world monetary arrangements (about 6 cases)
  - [ ] Collect 20 real, sourced arguments from **both** directions
  - [ ] Test the formal language against them
  - [ ] Adversarial review (ChatGPT, then external economists)
  - [ ] Open a MathEconLib design discussion on whether monetary operations are in scope or belong in a companion library

Status at handoff: **none of the five files exist yet, and nothing has been compiled.** A cloud attempt to install Lean was stopped. Do the compile locally.

Suggested repo layout (provisional; align with MathEconLib conventions after inspecting them):

```
FormalEconomics/
├── PROJECT_CHARTER.md
├── DESIGN_DECISIONS.md
├── OPEN_QUESTIONS.md
├── ARGUMENT_TEST_SET.md
├── LICENSE                      # Apache-2.0
├── lean/
│   ├── lakefile.lean / lean-toolchain
│   └── FormalEconomics/MonetaryObligations.lean
└── research/                    # sources, institutional docs, review notes
```

---

## 6. PROMPT: create the five Milestone 1 files

Paste this into the coding agent in the project folder:

> We are starting Milestone 1 of **Formal Economics**, an open-source (Apache-2.0) project to build a machine-verifiable language for economic reasoning. Read `FORMAL_ECONOMICS_HANDOFF.md` first; it contains the decisions and design to follow. Keep everything minimal. We are demonstrating a scientific method, not building a platform. Do not build the Mac app.
>
> Create these five files:
>
> **1. `PROJECT_CHARTER.md`** (one page). Cover:
> - The mission.
> - The knowledge types: definition, mathematical identity, accounting identity, institutional rule (dated, can expire), conditional theorem, empirical hypothesis, causal hypothesis, prediction, value judgment. Map them to the T1–T8 tiers.
> - Semantic precision and the ban on equivocation: no bare ambiguous terms in formal statements.
> - Ideological neutrality: every school meets the same standard, and propositions important to MMT's critics are included alongside MMT's.
> - Explicit assumptions.
> - Reproducibility and falsifiability.
> - The rule that a failed proof ≠ a false claim.
> - The seven argument-failure types (ambiguity, equivocation, invalid deduction, false premise, unsupported causal claim, unfalsifiable claim, category error).
> - Apache-2.0.
> - The Milestone 1 completion criteria from section 5 of the handoff.
>
> **2. `lean/FormalEconomics/MonetaryObligations.lean`**, plus a minimal Lake project (`lakefile`, `lean-toolchain`). This is the smallest useful formal system for monetary obligations. Prefer core Lean 4 (no Mathlib) for this first file if that keeps the build fast, and note in DESIGN_DECISIONS how it would port to MathEconLib/Mathlib.
> - Define: entities, currencies, monetary instruments/settlement assets, obligations (debtor, creditor, denomination, settlement asset, amount, due date), issuance capacity, legal authority (by amount and date), consolidation, convertibility, a dated `Regime`, and `DefaultCause` (`assetShortage | legalBar | choice`).
> - Keep these distinctions explicit:
>   - denomination vs. settlement asset
>   - issuance capacity vs. legal spending authority
>   - Treasury vs. central bank
>   - consolidated vs. unconsolidated government
>   - nominal payment capacity vs. real economic constraints (the last as an explicit *out-of-scope marker* for the empirical layer, never an axiom)
> - Prove, for both sides of the debate:
>   - (a) A financial obligation alone does not imply insolvency.
>   - (b) If the debtor or a consolidated entity can create, and may legally create, the settlement asset, default cannot be caused by asset shortage.
>   - (c) Issuance capacity does not imply legal authority (debt-ceiling `legalBar` remains possible).
>   - (d) Outstanding obligations alone do not imply a budget-balance requirement.
>   - (e) Obligations settled in an asset the debtor cannot create (foreign currency, gold under convertibility) admit asset-shortage default, even for a government that issues its own currency.
>   - (f) Consolidation changes conclusions: the same obligation can be self-settleable for the consolidated government and not for the Treasury alone.
> - Encode at least these concrete cases as examples or `decide`-checked instances: US consolidated today; US Treasury at the debt ceiling; US 1970 with gold convertibility; Utah state bonds; Italy in the euro; Argentina dollar bonds.
> - Do **not** encode controversial economic claims as axioms. Every substantive modeling choice gets a comment pointing to its DESIGN_DECISIONS entry. No `sorry`, `admit`, `native_decide`, or extra axioms in anything reported as verified.
> - **Compile it** (`lake build`). Then report exactly which theorems were machine-verified, which failed, and why. Put that report at the top of the file as a comment and in your reply.
>
> **3. `DESIGN_DECISIONS.md`.** For each important definition or modeling choice (e.g. the consolidation boundary, treating legal authority as amount- and date-indexed, the settlement asset as separate from the denomination, the three default causes, real constraints kept out of the formal layer, core Lean vs. Mathlib), record:
> - the decision
> - its justification
> - alternative formulations
> - likely objections, from MMT advocates **and** critics
> - supporting sources: primary institutional ones where possible (Fed, Treasury, statute, BoE 2014 "Money creation in the modern economy", SNA)
> - what evidence would force a revision
>
> **4. `OPEN_QUESTIONS.md`.** Unresolved conceptual, institutional, mathematical and empirical questions, grouped by type. Examples:
> - How should a contingent central-bank backstop (ECB TPI/OMT) be represented?
> - Is consolidation a fact or a modeling convention?
> - How should one model a choice-default versus a legalBar?
> - How should one represent the 2022 gilt crisis?
> - Is MathEconLib the right home?
>
> **5. `ARGUMENT_TEST_SET.md`.** A template (no invented arguments) for collecting about 20 authentic, sourced arguments from **both** directions (e.g. "the US will go bankrupt" and "deficits never matter"). Fields per argument:
> - ID, original wording (verbatim, short), source + URL + date, speaker/context
> - possible interpretations (labeled readings)
> - explicit and hidden premises, with tier labels
> - proposed formalization (which Lean definitions and theorems apply)
> - logical assessment, using the seven failure types
> - what remains empirical
> - reviewer notes
>
> Include one fully worked example using a clearly marked illustrative paraphrase (not attributed to anyone) so the format is clear. Leave the real entries blank for the owner to fill.
>
> When done, list the files, the exact verification report, and anything you were unsure about. These files will go to ChatGPT for independent adversarial review before anything is proposed to MathEconLib.

---

## 7. Reminders for whoever picks this up

- The owner prefers MMT, but the project's credibility depends on applying identical standards to every school. Surface critic-side propositions and counterexamples proactively.
- Distinguish what was **verified** from what was **assumed** in every report.
- Keep the empirical forecasting track (section 2) separate. It doesn't depend on the Lean work.
- Don't treat any AI, including the one reading this, as the authority on economic truth.

## 8. Layer 0 — Protocol v0.1 (complete)

Delivered the executable Layer 0 epistemology foundation as a standalone, additive
layer (no existing files modified; the two pre-existing `website/...` edits were
left untouched and unstaged).

**What was delivered**
- `SPEC.md` — Layer 0 Epistemological Acceptance Rules: the 9 epistemic categories
  (`definition`, `theorem`, `accounting_identity`, `physical_constraint`,
  `institutional_rule`, `empirical_observation`, `causal_mechanism`, `prediction`,
  `normative_preference`); the status lifecycle
  (`draft` → `pending_review` → `accepted`, with `contested` / `falsified`);
  school-neutrality rules (no `accepted` by authority or self-assigned label;
  evidence matched to category; normative preferences cannot derive positive
  conclusions); the evidence-per-category matrix; and T1–T8 tier mapping aligned
  with Milestone 7.1 and the Project Charter.
- `schema/epistemology_v0_1.py` — stdlib-only, frozen, strictly typed dataclasses
  and enums: `EpistemicCategory`, `VerificationStatus`, `UnitKind`
  (`REAL` vs `NOMINAL`), `Unit`, `SystemBoundary`; `RealAsset` (no counterparty
  liability) vs `FinancialClaim` (explicit `holder`, `issuer`, `settlement_unit`,
  `accounting_standard`); `InstitutionalRule` with documentary citations and
  effective dates (never booleans); six typed evidence artifacts
  (`LeanProofArtifact`, `AccountingDerivationArtifact`,
  `DocumentaryEvidenceArtifact`, `EmpiricalSeriesArtifact`,
  `CausalIdentificationArtifact`, `FalsificationSpecArtifact`); deterministic
  `verify_epistemic_gate()` and `FormalClaim.validate_structure()` that reject
  category errors, missing definitions, unverified `ACCEPTED` claims, and
  unfalsifiable predictions.
- `claims/banks_lend_deposits.py` — reference vertical slice encoding
  "banks lend out their customers' deposits": explicit term definitions
  (`bank_deposit`, `central_bank_reserve`, `commercial_bank_loan`); double-entry
  loan-origination rule vs reserve / capital / liquidity-coverage / settlement
  constraints; where the colloquial claim fails on balance-sheet mechanics versus
  where constraints genuinely bind. Left at `pending_review` (T4) — structure and
  gate pass, but `accepted` is a review decision.
- `tests/test_epistemology_v0_1.py` — 38 tests covering valid `ACCEPTED`
  statements per category, `sorry`/non-zero-exit theorem rejection, the
  normative→positive firewall, unfalsifiable-prediction rejection, category
  errors, institutional-rule citation/date requirements, the reference slice,
  status lifecycle, immutability, and content-hash determinism. **All 38 pass.**

**Boundaries left for the next task (Layers 3–4)**
- Wire `schema/ledger_v0_1.py`: a double-entry Transaction Flow Matrix verifier
  (accounts, entries, balancing check) for the accounting layer.
- Wire `schema/lean_verifier.py`: real Lean file/build verification (invoke
  `lake build`, parse `PrintAxioms` output, detect `sorry`/non-zero exit) to
  back the `LeanProofArtifact` checks currently placeholder-constants.
- Add the next macro claims: `claims/romney_2011_greece.py` and
  `claims/ai_profit_paradox.py`, each built on `FormalClaim` with
  category-matched evidence and passing `verify_epistemic_gate()`.
- Extend `tests/` with ledger, Lean-verifier, and macro-claim suites.

Run the Layer 0 gate from the repository root:

```sh
research/milestone-5/.venv/bin/python -m pytest tests/ -q
```
