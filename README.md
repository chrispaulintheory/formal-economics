# Formal Economics

**A scientific method for finding out which economic explanations actually describe reality, and for showing exactly why economists disagree when they don't.**

[![License: Apache 2.0](https://img.shields.io/badge/license-Apache%202.0-blue.svg)](LICENSE)
[![Lean 4.36.0](https://img.shields.io/badge/Lean-4.36.0-8a2be2.svg)](lean/lean-toolchain)
![Milestones](https://img.shields.io/badge/milestones-5-informational)
![Status](https://img.shields.io/badge/status-research%20prototype-orange)

> *"The aim is not to prove any school right. It is to make it impossible to win an argument by changing what a word means halfway through."* — [Project charter](PROJECT_CHARTER.md)

---

## Contents

- [The problem](#the-problem)
- [The method in one picture](#the-method-in-one-picture)
- [Ground rules](#ground-rules)
- [Results so far](#results-so-far)
  - [Scoreboard](#scoreboard)
  - [Milestone 1: a machine-checked language for money and debt](#milestone-1-a-machine-checked-language-for-money-and-debt)
  - [Milestone 2: the anatomy of a disagreement (MMT vs FTPL on 2021–23 inflation)](#milestone-2-the-anatomy-of-a-disagreement-mmt-vs-ftpl-on-202123-inflation)
  - [Milestone 3: can the explanations be combined, and who forecast better?](#milestone-3-can-the-explanations-be-combined-and-who-forecast-better)
  - [Milestone 4: the empirical discovery engine](#milestone-4-the-empirical-discovery-engine)
  - [Milestone 5: the identification engine](#milestone-5-the-identification-engine)
- [What we have learned so far](#what-we-have-learned-so-far)
- [What this project is not](#what-this-project-is-not)
- [Repository map](#repository-map)
- [Reproducing everything](#reproducing-everything)
- [Protocol v0.1: Layer 0 Epistemology](#protocol-v01-layer-0-epistemology)
- [Predictions on the record](#predictions-on-the-record)
- [Open problems and what comes next](#open-problems-and-what-comes-next)
- [How to challenge a result](#how-to-challenge-a-result)
- [How the work is done](#how-the-work-is-done)
- [License](#license)

---

## The problem

Economists study the same economy, read the same data, and still reach opposite conclusions about questions that matter enormously: *Do deficits cause inflation? Is government debt a burden on our grandchildren? Does bank lending create money? What caused the 2021–22 inflation surge?*

Some of that disagreement is real. A lot of it is not. It comes from:

- **The same word meaning different things.** "Money", "debt", "savings", "inflation" and "supply shock" each have several precise meanings, and arguments quietly switch between them.
- **Identities read as causes.** `B/P = S` and `nominal spending ≡ P·Y` are both true by construction. Neither says which way causation runs, yet both get used as if they did.
- **Hidden assumptions.** A conclusion that looks like it follows from economics often follows from an unstated premise about behaviour, institutions or the time horizon.
- **Prediction mistaken for causation.** A variable can forecast inflation well without causing any of it.
- **Too little data to decide.** There is roughly one modern inflation surge in the sample. Many disputes cannot be settled with the evidence that exists, and it is better to say so than to pretend.

Formal Economics treats each of these as a separate, checkable failure, and builds tools to catch each one.

### The core idea: three kinds of disagreement

Restate an argument precisely enough and every disagreement falls into one of three bins:

| Kind | What it means | How it is settled |
|---|---|---|
| **Verbal** | The two sides use the same word for different things. | It disappears once each term is labelled (`Money.broad` vs `Money.base`). |
| **Logical** | One side's conclusion does or does not follow from its premises. | A proof, checked by the [Lean 4](https://lean-lang.org/) kernel. |
| **Empirical** | The sides make different claims about the world. | Data, under a protocol fixed *before* the data are seen. |

A worked example from the [handoff](FORMAL_ECONOMICS_HANDOFF.md):

> **"Bank lending creates money."** With a quadruple-entry balance sheet, a new loan raises `Money.broad` (deposits plus currency held by non-banks) by the loan amount and leaves `Money.base` (reserves plus currency) unchanged. Both are theorems. So the dispute is *verbal*. The question that is left over, whether reserves constrain lending, is institutional and behavioural, and goes to the evidence.

> **"Government debt is a burden on future generations"** splits into six separately checkable readings: a net financial burden on future generations from domestically held, domestic-currency debt (false by identity), a transfer from taxpayers to bondholders (true by description), a claim by foreign holders (real), crowding out of real resources (empirical), inflation (empirical), and taxation forced by self-imposed rules (an institutional choice).

---

## The method in one picture

Each milestone added one stage. Each stage answers a narrower question than "who is right?", and refuses to answer questions the stage below it cannot support.

```mermaid
flowchart TD
    S["Real argument from a primary source<br/>(verbatim, machine-checked quotation)"]
    L["1. Label every contested term<br/>(no bare 'money', 'inflation', 'debt')"]
    P["2. Decompose premises<br/>role: identity / rule / behaviour / causal / normative<br/>status: asserted / assumed / derived / observed"]
    F["3. Formal check in Lean 4 + exact algebra<br/>Does it follow? Can these premises hold together?"]
    M["4. Mechanism models<br/>Executable versions of each school's claim"]
    T["5. Forecast tournament<br/>Pre-registered, real-time data, vs simple benchmarks"]
    I["6. Causal identification<br/>Is it a cause or just a predictor?"]
    V["Structured verdict<br/>never a single 'truth score'"]
    S --> L --> P --> F --> M --> T --> I --> V
    L -. "verbal dispute dissolves" .-> V
    F -. "logical dispute settled" .-> V
    T -. "predictive claim scored" .-> V
```

The final verdict is deliberately **not collapsible**. A claim can be measured adequately, consistent with the accounting, mathematically valid, *and* predictive, while its causal effect remains **not identified**. Milestone 5 makes that a hard rule (no layer inherits a positive verdict from another).

---

## Ground rules

These come from the [charter](PROJECT_CHARTER.md). They are what make the project different from yet another blog post about who caused inflation.

1. **Semantic precision.** A bare ambiguous term is a type error. Competing definitions coexist, but every one is labelled.
2. **No equivocation.** One label, one meaning, through an entire argument.
3. **Ideological neutrality.** Every school meets the same standard. Propositions that matter to a school's critics are included alongside its own, and counterexamples are sought in both directions.
4. **Explicit assumptions.** No economic claim is ever an axiom. Institutional facts are supplied, dated inputs. Every modelling choice is recorded in [`DESIGN_DECISIONS.md`](DESIGN_DECISIONS.md).
5. **Reproducibility.** One command rebuilds the proofs and re-runs the checks.
6. **Falsifiability.** Every empirical claim says what evidence would count against it.
7. **A failed proof is not a false claim.** It may mean missing premises, an incomplete formalization or a proof not yet found, and the report says which.
8. **Verified vs assumed.** Nothing containing `sorry`, `admit` or `native_decide`, and nothing that depends on an added axiom, counts as verified.
9. **No AI is an authority on economic truth.**

### Certainty tiers

Every statement carries a tier, and **a conclusion is only as certain as its weakest load-bearing premise**. Only T1–T3 may be used as hard constraints.

| Tier | Knowledge type | Example |
|---|---|---|
| T1 | Definition, mathematical or accounting identity | Sectoral balances sum to zero |
| T2 | Physical constraint | Capacity cannot be exceeded indefinitely |
| T3 | Institutional or legal rule (dated, can expire) | The US debt limit; Bretton Woods convertibility until Aug 1971 |
| T4 | Identified causal mechanism | An effect recovered with a credible instrument |
| T5 | Statistical regularity | A Phillips-curve correlation |
| T6 | Behavioural assumption | Households are forward-looking |
| T7 | Prediction or untested hypothesis | "Inflation will stay elevated" |
| T8 | Value judgment | "The deficit was worth it" |

### Seven ways an argument can fail

Ambiguity · Equivocation · Invalid deduction · False premise · Unsupported causal claim · Unfalsifiable claim · Category error (for example, applying household budgeting rules to a currency issuer, or treating nominal capacity as real resources).

---

## Results so far

Every milestone has been **independently reviewed** by a different AI reviewer than the one that built it, against the original repository, with its own code. Every review verdict is reproduced here as given, including the unflattering ones. Retracted claims stay visible so you can see what went wrong.

### Scoreboard

| Milestone | Question | Headline result | Independent review |
|---|---|---|---|
| **M1** | Can monetary obligations and settlement be written down precisely enough to prove things? | 35 Lean theorems, kernel-checked, no `sorry`, standard axioms only | **Lean result accepted.** One critical and five high-severity *modelling* findings: the model checks coverage, not that a payment actually happens. Recorded, not yet fixed. |
| **M2** | Why do MMT and the fiscal theory of the price level (FTPL) disagree about 2021–23 inflation? | 69 verbatim, machine-checked quotations; claim schema; disagreement map; experimental Lean module | **Revise.** The encoding was lopsided and manufactured some non-disagreements. Fixed in M3. |
| **M3** | Can the explanations be combined? Who forecast better? | Exact-algebra disagreement debugger; executable models; pre-registered forecast scoring | **Revise.** Two headline claims were artefacts and were **retracted**. Corrected result: **no forecaster beat an information-matched benchmark.** |
| **M4** | Can an automated engine find which mechanisms explain inflation in real data? | Leak-free tournament: 24 structural models, 8 mechanisms, 6 economies, 2020–2025 | **Revise.** Engineering excellent, negative forecasting results honest. **Failed independent blind tests**: it mistook non-causal proxies for causes. |
| **M5** | Can the engine tell a cause from a predictor? | 7-layer identification engine; passes 8 of 11 pre-registered synthetic criteria; real-world oil-shock case study | **Independent review in progress.** Numbers below are the developer's own and are not yet verified. |

### Milestone 1: a machine-checked language for money and debt

**What was built.** [`lean/FormalEconomics/MonetaryObligations.lean`](lean/FormalEconomics/MonetaryObligations.lean) models obligations, settlement assets, regimes, consolidation boundaries and possible causes of default (asset shortage, legal bar, choice). The key design decision is that **"currency issuer vs currency user" is not binary**. Whether an obligation can be settled depends on five separate things: the denomination, the settlement asset (which can differ, as under Bretton Woods), the operational capacity to create that asset, the legal authority to do so for that amount on that date, and the consolidation boundary (Treasury alone, or Treasury plus central bank). Everything is indexed by regime and date.

**What it shows.** Encoded cases include US Treasuries (consolidated and Treasury-alone, inside and beyond debt-limit headroom), the US before and after the 1971 end of gold convertibility, Utah state bonds, Italian BTPs inside the euro (with and without a central-bank backstop), and Argentine peso and dollar bonds. For example, Lean proves that a consolidated US within headroom has only `choice` as an admissible default cause, while a Treasury-alone boundary beyond headroom admits a `legalBar`; and that changing *only* the consolidation convention changes the conclusion.

**Verification.** 35 named theorems, each with an axiom report. 22 use only propositional extensionality, 11 also use quotient soundness, 2 also use classical choice. No `sorry`, `admit` or `native_decide`.

**What the reviewer found** ([review](research/reviews/milestone-1/MILESTONE_1_INDEPENDENT_REVIEW.md), [theorem-by-theorem audit](research/reviews/milestone-1/THEOREM_AUDIT.md)). The proofs are sound. The *economics encoded in them* is thinner than the names suggest:

- **Critical:** there is no settlement witness. `CanSelfSettle` checks that the right flags exist somewhere in the boundary, not that a funded, permitted payment happens by the deadline. A Treasury with cash on hand can pay without issuing anything, and the model can't tell.
- **High:** consolidation is treated as conferring legal power; the "surplus required" predicate reduces to a single permission bit; default labels mix scope, cause and willingness; amounts have no conversion rate between dollars and gold; several country fixtures load institutional conclusions into their inputs.

These are recorded in [`M1_KNOWN_DEFECTS.md`](research/milestone-2/M1_KNOWN_DEFECTS.md) and deliberately **not yet fixed**, because they touch foundational definitions. The 20-slot [argument test set](ARGUMENT_TEST_SET.md) of real, sourced arguments from both directions is still empty.

### Milestone 2: the anatomy of a disagreement (MMT vs FTPL on 2021–23 inflation)

**The question.** Modern Monetary Theory and the fiscal theory of the price level both put fiscal policy at the centre of inflation, and still disagree sharply. Is that disagreement about words, logic or facts?

**What was built** ([`research/milestone-2/`](research/milestone-2/)):

- A [primary-source corpus](research/milestone-2/INFLATION_PRIMARY_SOURCE_CORPUS.md) with **69 verbatim quotations** (Cochrane for FTPL; Kelton, Wray, and Mitchell, Wray & Watts for MMT) whose exact text is machine-checked against the downloaded sources.
- An [economic claim schema](research/milestone-2/ECONOMIC_CLAIM_SCHEMA.md) that separates a premise's *role* (identity, rule, behaviour, causal claim…) from its epistemic *status* (asserted, assumed, derived, observed), and tags when it was said relative to the events (ex ante, during, retrospective).
- Six claim records, two comparison records and three control comparisons as YAML, with a checker and mutation tests (8/8 deliberate corruptions caught).
- An experimental Lean module ([`Disagreement.lean`](lean/FormalEconomics/Experimental/Disagreement.lean)) proving, among other things, that the same valuation equation pins down the price level under one fiscal rule and leaves it indeterminate under another; that an unobserved "residual" (backing or capacity) can always be chosen to fit any observed price; and that the same sentence about "inflation" can be true under one sense of the word and false under another.

**What it found** ([disagreement map](research/milestone-2/MMT_FTPL_DISAGREEMENT_MAP.md)):

- **Both schools read an identity causally, and both rescue the direction with behavioural premises.** `B/P = S` needs an active fiscal rule (Cochrane says so himself). `Nominal spending ≡ P·Y` needs mark-up pricing and a capacity limit. Under equal scrutiny neither is "just an equation".
- **Shared ground is larger than the labels suggest:** a tax-driven account of why fiat money is accepted, a consolidated government boundary, the sectoral and budget identities, and each side's own admission that its data underidentify the initiating cause.
- **Some differences survive relabelling:** what productive capacity *is* in each model, how prices adjust, and what anchors the value of money.
- **"Inflation" itself is a live ambiguity.** MMT sources variously mean any rise, a continuous rise or an accelerating rise, and the choice decides whether an MMT forecast can be scored at all.

**What the reviewer found** ([review](research/reviews/milestone-2/MILESTONE_2_INDEPENDENT_REVIEW.md)): **Revise.** "Substantially more than a mere restatement", but the FTPL claim was encoded as a one-period toy while MMT was encoded with multi-period dynamics, which *manufactured* a "talking past each other" verdict. Cochrane's multi-period inflation models and his direct critiques of MMT were omitted, and "conditionally compatible" was asserted without a joint consistency check. All findings were addressed in M3 ([resolution register](research/milestone-3/MILESTONE_2_REVIEW_RESOLUTION.md)).

### Milestone 3: can the explanations be combined, and who forecast better?

**What was built** ([`research/milestone-3/`](research/milestone-3/)): an exact-algebra **disagreement debugger** that finds the minimal set of assumptions that cannot hold together; a library of executable model blocks (budget constraints, fiscal rules, pricing rules, household behaviour) that can be snapped together into hybrid models; an enumerator over 112 combinations; Lean proofs over exact rationals ([`JointModel.lean`](lean/FormalEconomics/Experimental/JointModel.lean)), including that an active and a passive fiscal rule can generate exactly the same observable path; and a [pre-registered](research/milestone-3/forecast/PREREGISTRATION.md) scoring of named economists' real forecasts against real-time (ALFRED) data and the Survey of Professional Forecasters.

**What survived review** ([final report](research/milestone-3/FINAL_REPORT.md)):

- In a stylized finite-horizon model, combining exogenous "active" surpluses, a terminal debt condition, a pegged interest rate and strictly predetermined prices over-determines the price level. **This is not a school-level incompatibility**: neither school accepts all those assumptions at once, and relaxing the horizon, debt maturity, fiscal rule or pricing rule removes the contradiction. Once prices respond to demand, fiscal valuation and wage–price conflict can coexist.
- After a fiscal transfer both stylized models predict that prices rise at first. They differ on whether the rise *lasts*: permanent in the fiscal theory, fading in the stock-flow model.
- **Forecasts:** Wray's December 2022 calls for slow, gradual disinflation were right, but so was the professional consensus at the same date. His stagflation call fails at the Volcker-scale threshold his own text implies, and passes only at a looser one the consensus also met. Cochrane's April 2022 "relatively persistent" call passed, but so did the information-matched professional forecast and a random walk. **No forecaster earned credit over a single information-matched benchmark.**
- **The cause of 2021–22 inflation is indistinguishable with current evidence.** Both causal stories run through variables nobody observes: expected future surpluses, productive capacity, wage and margin targets.

**What was retracted** after the [review](research/reviews/milestone-3/MILESTONE_3_INDEPENDENT_REVIEW.md) (verdict **Revise**):

- ~~"Automated search discovered that FTPL requires forward-looking households."~~ It was an equation-counting artefact of the finite horizon (20 equations in 19 unknowns). The reviewer gave three counterexamples, now permanent regression tests.
- ~~"Cochrane modestly beat the SPF."~~ The comparison used a February 2022 survey, taken before the invasion of Ukraine and the March CPI print. Against the May survey there is no win.
- A soundness bug in the solver (it could certify `x/y = 2 ∧ x/y = 3` as consistent) was found and fixed.

Two of the project's own adversarial controls also **failed**, and are reported as such: the debugger reports a consistent-but-unsupported model as a success, and a valid proof from contested premises as a success. In other words, *logic alone cannot tell you whether to believe the premises*. That gap motivated M4 and M5.

### Milestone 4: the empirical discovery engine

**What was built** ([`research/milestone-4/`](research/milestone-4/)): a mechanism library of 8 economic channels (demand slack, nonlinear capacity, energy and import costs, wage–price conflict, expectations, fiscal transfers, fiscal valuation / FTPL, monetary credit), a compiler that composes them into 24 structural models (including MMT-inspired stock-flow and FTPL-inspired variants), and a forecast tournament against statistical and professional benchmarks over **2020–2025** across the US, euro area, UK, Japan, Canada and Australia. The [protocol](research/milestone-4/EXPERIMENTAL_PROTOCOL.md), models and data were frozen in git **before any 2020–2025 evaluation ran** (confirmed by the reviewer from the build transcript).

**Results** ([tournament results, revised after review](research/milestone-4/MODEL_TOURNAMENT_RESULTS.md)) are mostly negative, and that is the finding:

- **No structural model beat professional forecasters or simple benchmarks.** 0 of 583 US significance tests survive multiple-testing correction.
- **Plain regressions using the same variables did as well or better** than the structurally composed models. Structure added no forecasting value.
- **The US FTPL-style signal is not mechanism-specific.** Shifting every fiscal input four quarters *late* still produced most of the gain. It reflects "a large fiscal event preceded US inflation in 2020–22", not evidence for fiscal valuation.
- **Several mechanisms were never really tested** (capacity, fiscal transfers, credit) because estimator bounds pinned them near zero. They are reported as *inert*, not *rejected*.
- **Cross-country fiscal results were withdrawn.** The cross-country "primary surplus" series was reconstructed from data that included same-quarter inflation, so it leaked the answer.
- Every model under-predicted the 2021–22 surge by 1.2–1.8 points.

**What the reviewer found** ([review](research/reviews/milestone-4/MILESTONE_4_INDEPENDENT_REVIEW.md)): **Revise.** The reviewer wrote 104 synthetic economies with known truth, sealed the answers in git before running the engine, and fed them in blind ([results](research/reviews/milestone-4/BLIND_SYNTHETIC_CONTROL_RESULTS.md)). The engine **failed its pre-registered standard**:

| Blind test | Standard | Result |
|---|---|---|
| Recovers the true mechanism in strong, identifiable worlds | ≥ 75% | **58%** |
| False causal identification in non-identifiable, confounded or null worlds | ≤ 10% | **28%** |
| World F2: a hidden cost shock drives both inflation and deficits | should abstain | declared **FTPL fiscal valuation** in 7 of 8 runs |
| Pure-noise worlds | should find nothing | called "missing mechanism" in 16 of 16 |

The engine could not tell a cause from a predictive proxy, and its thresholds had been tuned on the developer's own validation worlds. Unsupported claims were withdrawn and multiple-testing corrections added ([resolution](research/milestone-4/MILESTONE_4_REVIEW_RESOLUTION.md)).

### Milestone 5: the identification engine

> **Status: independent review in progress.** Everything in this section is the developer's own report and has not yet been verified. The synthetic tests below use the developer's own pre-registered world families on fresh seeds, not independently written blind worlds. Treat these numbers as claims under review.

**The objective,** from the M4 reviewer's [recommendation](research/reviews/milestone-4/MILESTONE_5_RECOMMENDATION.md): *make mechanism claims falsifiable by separating causal identification from forecast improvement.*

**What was built** ([`research/milestone-5/`](research/milestone-5/), [framework](research/milestone-5/IDENTIFICATION_FRAMEWORK.md)): seven independent evidence layers (measurement, accounting, mathematical structure, prediction, causal identification, discrimination, overall evidence), with formal identification certificates from DoWhy and the Z3 SMT solver, a repaired structural compiler, and a verdict vocabulary that includes `OBSERVATIONALLY_EQUIVALENT`, `CAUSAL_EFFECT_NOT_IDENTIFIED` and `MECHANISM_NOT_TESTED` as first-class answers.

**Developer-reported results:**

- **Synthetic identification** ([results](research/milestone-5/SYNTHETIC_IDENTIFICATION_RESULTS.md)): on seeds disjoint from development, **8 of 11** pre-registered criteria pass. False causal identification falls from M4's 28% to 1.85%. Two criteria **fail** and are reported as failures: detecting a missing mechanism (37.5% vs a target of 80%) and false discoveries in persistent-noise null worlds (8.3% vs 5%).
- **Observation vs intervention:** in synthetic economies where deficits *do* cause inflation and twins where a hidden shock drives both, observational data look identical. The engine refuses to name a cause in all 24 observational runs, then recovers the true effect (+0.645 vs true +0.65) or refutes the proxy once interventional data are supplied.
- **US fiscal data, repaired** ([report](research/milestone-5/EMPIRICAL_MEASUREMENT_AND_DISCOVERY_REPAIRS.md)): using debt held by the public and separating transfers from deficits does **not** rescue a fiscal effect. Every repaired fiscal series fails the timing placebo. Aggregate US fiscal data remain `CAUSAL_EFFECT_NOT_IDENTIFIED`, *in both directions*: they neither confirm nor refute a fiscal cause.
- **A real causal case study** ([report](research/milestone-5/REAL_WORLD_CAUSAL_CASE_STUDY.md)): oil-supply shocks and US inflation, 1990–2026, using dated geopolitical and OPEC events as an instrument. A +10% supply-driven oil price rise raises headline CPI by about **0.4 percentage points** within a year. The effect on **core** inflation is indistinguishable from zero. A naive regression would have wrongly reported that oil shocks raise core CPI *and industrial production*, which is the signature of global-demand confounding. The instrument is only moderately strong (first-stage F ≈ 10.8) and rests on an untestable exclusion restriction, which the report states.
- **Back to language** ([report](research/milestone-5/ECONOMIC_DISAGREEMENT_AND_IDENTIFICATION.md)): *"Does government spending cause inflation?"* is decomposed into **seven distinct causal questions**: forecasting value, the total effect of an exogenous spending shock, the effect on nominal demand, whether the effect is larger when capacity is tight, the effect of news about future surpluses, the effect of transfers on household spending, and whether 2021–22 inflation would have been lower without the 2021 rescue package. None of the 21 pairs is interchangeable. Some are well answered (households do spend rebates), some are unidentified with today's data, and the counterfactual about one episode may be unidentifiable in principle.

---

## What we have learned so far

Five milestones in, these are the conclusions that have survived independent review (M5 items are flagged as pending):

1. **A large share of macro disagreement is about words and unstated premises, not facts.** Labelling terms dissolves some disputes outright and relocates others to a specific premise.
2. **Identities never carry causal direction.** Every school that reads one causally is relying on a behavioural assumption, and the same scrutiny applies to all of them.
3. **"Incompatible theories" is usually too strong.** The contradictions found so far live in specific stylized closures (horizon, debt maturity, price-setting) that neither school fully endorses.
4. **Nobody has an out-of-sample forecasting edge on 2020–25 inflation.** Not named economists of either school, not structural models built from either school's mechanisms. Professional consensus and simple benchmarks are very hard to beat.
5. **Forecasting well is not evidence of causing.** A non-causal proxy for a hidden shock can forecast beautifully. M4's engine fell for exactly this; M5's design treats it as the central problem *(pending review)*.
6. **On the evidence available, what caused the 2021–22 surge is not identified.** The decisive variables (expected future surpluses, real capacity, wage and margin targets) are unobserved, and there is essentially one episode. This is a result, not a failure to try.
7. **Logic is necessary and not sufficient.** A valid proof from a contested premise, or a consistent model with no evidence behind it, should not count as a success. The project's own controls caught that it was counting them.

---

## What this project is not

- **It is not a verdict machine for any school.** It has not shown MMT, FTPL, New Keynesian or any other framework to be right or wrong in general. It has shown where specific claims are verbal, which premises they rest on, and which empirical questions remain open.
- **Lean does not prove economics true.** It proves that conclusions follow from premises. The premises are labelled, tiered and dated so you can see exactly what you would have to believe.
- **It does not replace economists.** It is an instrument for making their arguments checkable, and it is meant to be challenged by them.
- **It is not finished.** The M1 settlement model has known critical gaps, the argument test set is empty, and M5 is under review.

---

## Repository map

```text
.
├── README.md                       you are here
├── PROJECT_CHARTER.md              mission, rules, certainty tiers, failure types
├── FORMAL_ECONOMICS_HANDOFF.md     origin of the project and its core design
├── DESIGN_DECISIONS.md             every modelling choice (DD-1 …) and what would force a revision
├── OPEN_QUESTIONS.md               unresolved design questions
├── ARGUMENT_TEST_SET.md            template + 20 slots for real arguments from both directions
├── SPEC.md                         Protocol v0.1 Layer 0 epistemology acceptance rules and gatekeeper
├── schema/                         Layer 0 typed epistemic schema (epistemology_v0_1.py)
├── claims/                         Layer 0 reference vertical-slice claims
├── tests/                          Layer 0 verification suite (pytest)
├── lean/                           Lean 4 project (v4.36.0, no external dependencies)
│   ├── FormalEconomics/MonetaryObligations.lean        M1: 35 theorems
│   ├── FormalEconomics/Experimental/Disagreement.lean  M2: disagreement and residual-inference results
│   ├── FormalEconomics/Experimental/JointModel.lean    M3: joint-closure results over exact rationals
│   └── scripts/PrintAxioms*.lean                       axiom audits
└── research/
    ├── MATHECONLIB_NOTES.md        survey of MathEconLib conventions
    ├── milestone-2/                corpus, claim schema, claims YAML, checkers, disagreement map
    ├── milestone-3/                debugger, model blocks, closure enumeration, forecast scoring
    ├── milestone-4/                frozen protocol, data, mechanism library, tournament, prospective register
    ├── milestone-5/                identification engine, synthetic protocol, case study, scorer
    └── reviews/
        ├── milestone-1/ … milestone-4/   independent reviews, audit code and outputs
```

Every milestone folder has a handoff document for its reviewer and a decision log. Every review folder includes the reviewer's own executable code, so the review itself can be reproduced.

---

## Reproducing everything

### Proofs

Requires [elan](https://github.com/leanprover/elan). The toolchain is pinned in [`lean/lean-toolchain`](lean/lean-toolchain).

```sh
cd lean
lake build                                   # M1 library: 35 theorems
lake build FormalEconomics.Experimental.Disagreement FormalEconomics.Experimental.JointModel
lake env lean scripts/PrintAxioms.lean       # axiom report for every M1 theorem
lake env lean scripts/PrintAxiomsExperimental.lean
```

A build that succeeds with no `sorry`, `admit` or `native_decide` and only `propext`, `Quot.sound` and `Classical.choice` in the axiom reports is the definition of "verified" here.

### Research checks

Each milestone has a single script that re-runs every check behind its reports, from the repository root:

```sh
bash research/milestone-3/verify_all.sh          # Lean + M2 corpus/claims + M3 checks (~5 min)
FULL=1 bash research/milestone-3/verify_all.sh   # also re-solves every model (~15 min)

bash research/milestone-4/verify_all.sh          # M4 tests and checks
bash research/milestone-5/verify_all.sh          # M5 test suite (~25 s)
FULL=1 bash research/milestone-5/verify_all.sh   # re-run all M5 experiments from local data
```

M4 and M5 use pinned Python environments (`requirements-lock.txt` in each folder). Data are committed with a manifest and fetch timestamps; the `fetch_*` scripts re-download them (network required). The M3 script currently prepends a local elan path; adjust `PATH` if your elan lives elsewhere.

Individual M2 checks:

```sh
cd research/milestone-2
python3 -I tools/locate_corpus.py      # every quotation found verbatim in its source
python3 -I tools/check_claims.py       # schema and consistency checks on all claim records
python3 -I tools/test_check_claims.py  # mutation tests: the checker must catch planted errors
```

### Protocol / Layer 0

Layer 0 (Protocol v0.1) is the epistemic gatekeeper: typed claim categories, a status lifecycle,
evidence-matched acceptance rules, and a normative/positive firewall. It is dependency-free
(Python standard library only).

- [`SPEC.md`](SPEC.md) — acceptance rules, status lifecycle, neutrality rules,
  evidence-per-category matrix.
- [`schema/epistemology_v0_1.py`](schema/epistemology_v0_1.py) — frozen dataclasses/enums and
  `verify_epistemic_gate()` / `FormalClaim.validate_structure()`.
- [`claims/banks_lend_deposits.py`](claims/banks_lend_deposits.py) — reference slice:
  "banks lend out their customers' deposits" (balance-sheet mechanics vs reserve/capital/
  liquidity constraints).
- [`tests/test_epistemology_v0_1.py`](tests/test_epistemology_v0_1.py) — 38 tests.

```sh
research/milestone-5/.venv/bin/python -m pytest tests/ -q
```

All tests must pass before a claim is treated as established.

---

## Predictions on the record

A method that only explains the past can always be made to fit. So the project has committed predictions about the future to git *before* the outcomes exist.

The [prospective forecast register](research/milestone-4/PROSPECTIVE_FORECAST_REGISTER.md) (v1.0.0, generated 8 December 2026) holds **84 forecasts** of inflation for the US, euro area, UK, Japan, Canada and Australia, covering quarters through **2028Q3**. It is immutable: corrections can only be added as new versions. Under its "no retroactive excuses" policy, an unexpected shock does not excuse a failed unconditional forecast. An [automated, vintage-aware scorer](research/milestone-5/PROSPECTIVE_FORECAST_SCORING.md) will grade them as official data arrive, separating genuine forecasts from nowcasts of quarters that had already started.

---

## Open problems and what comes next

**Carried forward from reviews:**

- Fix the M1 settlement model: add a feasibility witness (a funded, permitted payment by a deadline), separate the accounting perimeter from legal authority, and give amounts a contractual conversion rule ([known defects](research/milestone-2/M1_KNOWN_DEFECTS.md)).
- Fill the [argument test set](ARGUMENT_TEST_SET.md) with 20 real, sourced arguments from both directions, and test the formal language against them.
- Complete the independent review of M5, including blind worlds the developer has never seen.

**Scientific next steps:**

- Find better identification for the fiscal channel: narrative or military-spending shocks, budget-news surprises, and natural experiments, rather than more estimation on the same aggregate series.
- Strengthen the oil case study with high-frequency OPEC-announcement surprises.
- Measure the unobservables both schools lean on (expected future surpluses, real capacity, wage and margin targets) directly, or say clearly that they cannot be measured.
- Extend beyond inflation: the handoff's original empirical track asks whether credit, debt, distribution and sectoral-balance mechanisms add out-of-sample information about recessions and financial crises beyond the yield curve.
- Open a design discussion with [MathEconLib](research/MATHECONLIB_NOTES.md) on whether monetary operations belong upstream or in a companion library.

The full list lives in [`OPEN_QUESTIONS.md`](OPEN_QUESTIONS.md) and each milestone's recommendation document.

---

## How to challenge a result

Adversarial review is the point. The most useful contributions are:

- **A counterexample.** A world, a parameterization or a historical case in which a claimed result fails. Several of the strongest corrections so far came from exactly this.
- **A misrepresentation.** A place where a school's position is encoded unfaithfully. Cite the primary source; the corpus format makes quotations checkable.
- **A hidden assumption.** A premise a proof or model relies on that is not labelled as one.
- **A real argument** for the test set, from any direction.
- **A blind test.** Synthetic data with a sealed ground truth. M5 ships a [blind-validation interface](research/milestone-5/MILESTONE_5_HANDOFF_FOR_REVIEW.md) that takes unlabelled CSVs and returns a structured verdict.

Open an issue or pull request. Please say which claim you are challenging, by file and line or by claim ID.

---

## How the work is done

The project owner sets the questions and the standards. Implementation and independent review are carried out by **different AI agents**, and the reviewer never grades its own work. Each milestone follows the same discipline:

1. Freeze the protocol, models and data in git before evaluation.
2. Build and report, including failures.
3. Hand off to an independent reviewer, who reproduces everything and writes adversarial tests.
4. Resolve every finding in a register, retract what does not survive, and keep the original text so the correction is visible.

Rule 9 applies to all of it: no AI, including the ones that wrote this repository, is an authority on economic truth. The evidence, the proofs and the stated assumptions are what count.

---

## License

Copyright 2026 Chris Paul. Licensed under the [Apache License 2.0](LICENSE), compatible with [MathEconLib](research/MATHECONLIB_NOTES.md).
