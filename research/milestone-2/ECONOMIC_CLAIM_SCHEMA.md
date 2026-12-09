# Economic claim schema (preliminary)

**Status:** Milestone 2 proposal, 8 December 2026. It was tested on six authentic claim records, two comparisons and three controls. It is not a final standard.

**Purpose.** The schema breaks one economic explanation into parts that can each be examined and challenged on their own. It keeps four epistemic statuses apart: **asserted**, **assumed**, **derived** and **observed**. That separation is the hard requirement in Chris's brief (§6).

**Format and tooling.** One YAML file per claim, stored in [`claims/`](claims/). YAML is used because the records are nested lists that a reviewer edits by hand, they need comments, and they must diff cleanly in git. PyYAML 6.0.3 was already installed, so no new dependency was added. JSON was rejected because it allows no comments and diffs badly. Lean was rejected as the container because most fields hold interpretation, provenance or open questions, which Lean has no reason to check (see FORMALIZATION_STRATEGY.md). Two checks support the records:

- `tools/check_claims.py` checks **form only**: vocabularies, references, quotation ids and Lean theorem names. It tallies premises by role and status. It never scores truth. It found 0 problems on the current records. A deliberately broken record produced the six expected errors (handoff §5).
- `tools/locate_corpus.py` checks that every cited quotation exists verbatim in its source.

## 1. Design principles

1. **Quotation and interpretation never share a field.** A record points to quotation ids in `corpus_quotes.yaml`. Each `readings` entry is labelled *stated*, *reconstructed* (my charitable reconstruction) or *added_for_testability*. So a reviewer can always see what is the author's and what is mine.
2. **Every premise has a role and a status, and the two are separate.** Role says what kind of statement it is (definition, identity, behavioural assumption and so on). Status says how it entered the argument (asserted, assumed, derived, observed). An accounting identity can be asserted. A causal claim can be derived. Tagging only one of the two loses information. The charter's single "tier" combined them, and Astra's M1 finding 8 recommended separating them.
3. **Question first, answer second.** Every claim states which question it answers (`question_type`, section 4) before its premises are compared. This puts Chris's point about "primarily" (addition 5) into the format itself.
4. **Labelled senses, never bare terms.** This carries charter rule 1 over to natural-language sources. Terms are given as `term` plus `sense`, for example `inflation.continuous_rise`. A cross-source mapping is recorded in the disagreement map, not forced into one definition.
5. **Fields earn their place.** I began with Chris's candidate list of 28 fields. A field stayed only if at least one worked example needed it to record something that would otherwise be lost (section 3).

## 2. Claim record fields

| Field | Required | Purpose | Why it is needed (worked example) |
|---|---|---|---|
| `id`, `kind`, `title` | yes | Identity and index | — |
| `school_label` | no | Index only | It is kept deliberately weak. The comparison is by mechanism, and CMP-01 shows the labels hide shared foundations. |
| `timing.label`, `timing.date` | yes | Puts the claim in information time: *general*, *ex_ante*, *during*, *retro* | Chris's addition 2. C-MMT-EXANTE (17 Feb 2021) and C-FTPL-EP (Dec 2021 and Apr 2022) have different evidential standing for prediction. |
| `sources` | yes | Quotation ids. Provenance is held in the corpus, not repeated here | Lets `locate_corpus.py` check every quotation |
| `readings` (`id`, `basis`, `text`) | yes | One or more interpretations, each marked *stated*, *reconstructed* or *added_for_testability* | C-FTPL-GEN R1 (the formal result) and R2 (the causal story) must be kept apart, as Cochrane himself keeps them apart (FTPL-02, FTPL-07). |
| `explanandum` (`phenomenon`, `sense_of_inflation`, `jurisdiction`, `horizon`) | yes | What exactly is being explained | It exposed level versus process (CMP-01) and onset versus continuing pressure (CMP-02). |
| `question_type` | yes | Which sense of "primarily explains" the claim answers (section 4) | CMP-01: FTPL answers *equilibrium_determinant*, MMT answers *initiating_cause*, *transmission_mechanism* and *policy_lever*. |
| `terms` (`term`, `sense`, `defined_by`, `quote` or `note`) | when the claim uses a contested term | Labelled sense and whether the author defined it or I inferred it | "inflation", "supply shock", "taxes", "aggregate demand" (map §3) |
| `premises` (`id`, `role`, `status`, `text`, `quote`, `from`) | yes | The decomposition itself. `from` is required when status is *derived*. | C-FTPL-GEN P3 is derived from P1 + P2. Without `from`, the equilibrium condition looks like an axiom. |
| `mechanism` (`nodes` with `observable`, `edges` with `premise` and `stage`, `invariant_under_intervention`) | for causal claims | A small causal graph. Each edge cites the premise that licenses it, and `stage` marks trigger, transmission, absorption or propagation. | Showed that FTPL-07 and MMT-12 share a transmission stage and differ at trigger and absorption |
| `predictions` (`under`, `outcome`, `horizon`, `falsifier`) | yes (may say "none") | What the claim forbids, and under which intervention | C-FTPL-EP PR1 records honestly that the claim is not falsifiable *as stated* |
| `unobservables` | when any premise relies on one | Quantities that must be estimated or measured independently | Expected backing, capacity, target shares. These drive EMPIRICAL_DISCRIMINATION.md. |
| `scope` | recommended | Domain the author asserts | MMT-09's price-level anchor needs a Job Guarantee |
| `ambiguities` | recommended | Unresolved readings, **not resolved silently** | Kelton's definition versus the measured indices |
| `depends_on` | when building on another record | Dependency between claims | Episode claims depend on general theories |

### Premise roles (fixed vocabulary)

`definition`, `accounting_identity`, `equilibrium_condition`, `boundary_condition` (including transversality and perimeter), `policy_rule`, `behavioural_assumption`, `institutional_fact`, `causal_claim`, `empirical_claim`, `normative_judgment`, `scope_condition`.

**Why these and not fewer.** Merging `equilibrium_condition` into `accounting_identity` would reproduce the confusion Cochrane warns against in FTPL-04 ("not a government budget constraint"). Merging `policy_rule` into `behavioural_assumption` would hide the active or passive rule, which is the premise that actually determines the price level (Lean `Determinacy`). `scope_condition` is separate because both schools protect their mechanisms with scope limits (MMT-14, MMT-16, FTPL-02), and a missed scope limit is a common way to misattribute a claim.

### Premise status (fixed vocabulary)

| Status | Meaning | Who can change it |
|---|---|---|
| `asserted` | The author states it as true | The author's text |
| `assumed` | The author adopts it for the argument, often as a modelling assumption | The author's text |
| `derived` | It follows from other premises in the record (cite `from`) | A proof (Lean, where the derivation is formal) |
| `observed` | Reported as a measurement | Data provenance |

The current records hold 32 premises: 19 asserted, 10 assumed, 2 derived, 1 observed. The tally is printed by `check_claims.py`. Only one premise is observed. That small number is itself a finding: both sides' explanations of the episode rest mostly on assertion and assumption.

## 3. Candidate fields considered and their disposition

| Chris's candidate field | Disposition | Reason |
|---|---|---|
| Claim identifier, original source, original wording | Kept (`id`, `sources`, with wording in the corpus) | Wording is stored once, so duplicates cannot drift apart |
| Interpretation, alternative interpretations | Merged into `readings` with `basis` | One list handles both and records authorship |
| Phenomenon, explanatory objective | Merged into `explanandum` and `question_type` | "Objective" proved to be the question type |
| Definitions, variables, units | `terms` with labelled senses. Units go in the sense note where needed. | Units only mattered for debt (nominal or real, consolidated or not). A separate units field was empty for most claims. |
| Entities, system boundaries, institutional arrangements | Recorded as premises with roles `boundary_condition` and `institutional_fact` | They are premises, and they need a status like any other |
| Time horizon | `explanandum.horizon` and `predictions[].horizon` | Needed in two places |
| Accounting identities, mathematical relationships, behavioural assumptions, policy rules, equilibrium conditions, boundary conditions, scope conditions | Premise **roles** | As separate fields they would split one argument into seven lists and lose the order of derivation |
| Causal mechanisms | `mechanism` | Kept as a graph, because stages need comparing across claims |
| Empirical observations | Premises with status `observed` | — |
| Testable predictions, potential falsifiers | `predictions` | One entry each, so a falsifier is tied to its prediction |
| Unobservable quantities | `unobservables` and node flags | — |
| Dependencies | `depends_on` | — |
| Unresolved ambiguities | `ambiguities` | — |

**Not added:** numerical uncertainty or credence fields. Any number I put there would be invented. Uncertainty is recorded in words (ambiguities, open status) until someone can measure it.

## 4. The `question_type` vocabulary: what "primarily explains" can mean

Chris's addition 5. Each value is a distinct scientific question with its own standard of evidence:

| Value | Question | Evidence that bears on it |
|---|---|---|
| `initiating_cause` | What disturbance started it? | Timing, shocks identified independently of the outcome |
| `necessary_condition` | Without what could it not have happened? | Counterfactuals. Cross-episode comparison where the factor is absent. |
| `largest_contribution` | Which factor accounts for the most variance or level? | A decomposition. It needs a model, and the decomposition may be an identity (FTPL-14). |
| `transmission_mechanism` | Through what process did prices change? | Micro data on pricing, sectoral patterns, wages |
| `equilibrium_determinant` | Which condition pins down the equilibrium level? | Theory, plus institutional evidence on off-equilibrium policy (FTPL-05) |
| `predictive_power` | Which variable best forecasts it? | Out-of-sample forecasts at real-time data vintages |
| `policy_lever` | Which variable can policy most effectively move? | Policy experiments and institutional feasibility |

The records show that the sources answer **different** questions. The general FTPL claim answers `equilibrium_determinant`. The general MMT claim answers `initiating_cause`, `transmission_mechanism` and `policy_lever`. Neither general claim answers `predictive_power`. An apparent conflict between two answers to different questions is a type 8 outcome, not a type 9 outcome. The disagreement map applies this test before classifying anything else.

## 5. Comparison record fields

| Field | Purpose |
|---|---|
| `left`, `right` | Claim ids |
| `question_alignment` | **Checked first.** Are the explananda and question types the same? |
| `shared` | Shared definitions, facts, identities, mechanism stages and methodological admissions, each with references to both sides |
| `disagreements[]` | `aspect` (semantic, ontological, institutional, mathematical, behavioural, causal, empirical, normative), `types` (Chris's list 1–13, more than one allowed), `left` and `right` (claim plus premise or term), `summary`, `resolvable_by` (definition, proof, data, identification, institutional research, value judgment), `status`, and optional `lean` |
| `compatibility.verdict` | One of: logically equivalent, compatible but different, complementary, conditionally compatible, logically incompatible, empirically distinguishable, observationally equivalent, insufficiently specified to compare. Conditions and non-established points are listed with it. |
| `unresolved` | Open questions, stated as such |
| `predictive_record` | For episode claims: whether each prediction can be scored, and whether it has been |

## 6. Worked example (excerpt of `claims/C-FTPL-GEN.yaml`)

```yaml
premises:
  - id: P1
    role: accounting_identity
    status: asserted
    text: 'Budget relation at any price: B0 = P1*s1 + M1 (book eq. 1.15).'
    quote: FTPL-04
  - id: P2
    role: behavioural_assumption
    status: assumed
    text: Nobody wants to hold money or bonds after the last date (M1 = 0 is demanded).
  - id: P3
    role: equilibrium_condition
    status: derived
    from: [P1, P2]
    text: 'B0/P1 = s1 (eq. 1.1 / 1.14); not a budget constraint.'
  - id: P4
    role: policy_rule
    status: assumed
    text: Active fiscal policy ... (excludes s1 = B0/P1).
  - id: P8
    role: causal_claim
    status: asserted
    text: Given P1, P2, P4 and predetermined B0, the price level adjusts to satisfy P3.
```

Read in order: an identity (P1), plus a behavioural assumption (P2), gives an equilibrium condition (P3). On its own, P3 determines nothing. Adding the policy rule P4 gives determinacy (Lean `Determinacy.active_unique`). Replacing P4 with a passive rule gives indeterminacy (`passive_indeterminate`). The causal claim P8 is a separate assertion on top. It is neither the identity nor the equilibrium condition.

The MMT record `C-MMT-GEN` has the same shape. The identity is nominal spending = P·Y (P1). The behavioural assumption is mark-up pricing below capacity (P2). The scope condition is a capacity limit (P3). The causal claims are demand-pull (P4) and conflict (P6). Under the schema, both schools turn out to move from an identity to a causal claim **through behavioural premises**. That is the symmetric scrutiny Chris asked for (§8).

## 7. Known weaknesses

- **Reading choice is mine.** `readings` marked *stated* still involve my judgement of what was stated. The corpus keeps the full quotation so a reviewer can disagree.
- **Granularity is uneven.** C-FTPL-GEN has nine premises and C-MMT-EXANTE has three. The difference reflects the sources (a book chapter versus a one-page note), but it may bias how "rigorous" each looks.
- **`mechanism` graphs are informal.** Edges are not structural equations, and no identification algorithm runs on them (FORMALIZATION_STRATEGY.md §3).
- **Vocabularies are closed.** A new kind of premise means changing the schema and the checker together, which is deliberate friction.

---

## Milestone 3 addendum: schema changes

- **Disagreement types and verdicts** are now defined in `taxonomy.yaml`. It holds the 13 type names from Chris's M2 brief §3, an operational decision test for each, the 12 empirical-design questions (§11), and the verdicts. `types:` values must be ids from that file. The decision tests are Milestone 3 additions and are not taken from the brief.
- **New claim fields:**
  - `abstraction_level`: one of `general_theory`, `episode_explanation` or `episode_forecast`. Required.
  - `mechanism`: required on every claim. Episode claims may use `inherits: <claim id>` and add `episode_specific_edges`.
  - Edges may carry `non_causal: true` when they record a relation inside an equation rather than a cause.
  - `invariant_under_intervention` entries are `{premise, item}`.
- **Premise fields:**
  - A `derived` premise must give `lean:` or `derivation:`.
  - An inference that does not follow deductively uses `status: asserted`, `inference: non_deductive`, `inference_from` and `missing_premises`.
- **Term senses** must be registered in `taxonomy.yaml`. `unclear` is allowed but reported as a warning.
- **Comparisons:** `shared[]` entries may be `partial_agreement` with a `qualification`. The verdicts `conditionally_compatible`, `logically_incompatible` and `observationally_equivalent` must cite evidence.
