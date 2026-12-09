# Milestone 2 review: resolution register

**Scope.** Every finding in the five review documents in `research/reviews/milestone-2/`. I read the documents, reproduced each finding from the repository and the primary sources, and only then decided whether I agree. The review documents themselves are unchanged.

**Provenance note.** The review documents name "Astra" as reviewer. Chris's Milestone 3 brief says Gemini wrote them. I record both and draw no conclusion.

**How Milestone 2 was preserved.** The Milestone 2 state is tagged `m2-original` in git, so every original file is still available. Revised files carry a one-line header pointing to `research/milestone-2/REVISIONS.md`. Superseded text is marked as superseded and left in place rather than deleted.

**How to verify.** Run `tools/verify_all.sh` from the repository root. It runs the Lean build and axiom audit, `check_claims.py`, the mutation tests, `locate_corpus.py`, the model runs and the forecast scoring.

## Summary

| Verdict on the finding | Count | IDs |
|---|---|---|
| Agree, reproduced | 16 | SA-1, SA-2, SA-3, SA-6, PS-1, PS-2, PS-3, PS-4, PS-5, PS-7, PS-8, Lean-1, Lean-2, Lean-3, EI-1, EI-3 |
| Partly agree | 6 | SA-4, SA-5, SA-7, PS-6, EI-2, EI-5 |
| Agree, minor | 1 | EI-4 |
| Disagree | 0 | none |
| New findings during reproduction | 3 | M3-own-1, M3-own-2, M3-own-3 |

"Partly agree" means the defect is real, but the review's stated reason or its size needs qualifying. The evidence column says how.

## Register

Columns:

- **Sev**: the review's own severity.
- **Agree?**: my verdict after reproducing the finding.
- **Status**: one of *done* (changed and verified), *partial* (changed, with residual work named) or *deferred* (not changed, with the reason given).

### Claim schema (CLAIM_SCHEMA_ADVERSARIAL_AUDIT.md)

| ID | Sev | Files | Agree? | Evidence (my reproduction) | Resolution | Status | Verification |
|---|---|---|---|---|---|---|---|
| SA-1 | Critical | `ECONOMIC_CLAIM_SCHEMA.md`, `check_claims.py`, CMP-01/02 | Agree | `grep` finds no definition of types 3 to 6 anywhere in the repo. The 13 types exist only in Chris's M2 brief §3, in the project chat. | New `research/milestone-2/taxonomy.yaml` holds the 13 types (names verbatim from the brief), a decision test for each, the 12 questions and the verdict vocabulary. The checker loads it. The tests are my operational definitions, labelled as such. | done | `check_claims.py` validates types against the file; the mutation test plants type 14 and it is caught. |
| SA-2 | High | `tools/check_claims.py` | Agree | Confirmed: only `disagreements[].lean` and `controls[].lean` were checked. Senses, mechanisms, `shared[]` and the basis of derived premises were not checked. | The checker now validates: taxonomy lookup; `shared[]` Lean names and quote ids; registered senses; `abstraction_level`; that each claim has a mechanism block; that mechanism edges and the invariance list are indexed to premises; that a derived premise has a Lean theorem or a written derivation; that a non-deductive inference is not marked derived and lists its missing premises; that strong verdicts cite evidence. New `tools/test_check_claims.py` plants 8 known defects. | done | 8/8 mutations caught; 0 problems on the revised records; 2 warnings remain (two `unclear` senses, kept visible on purpose). |
| SA-3 | Critical | C-FTPL-GEN, C-MMT-GEN, CMP-01, Map §0.1 | Agree | C-FTPL-GEN had only `[equilibrium_determinant]`, although Cochrane gives a trigger and a transmission story (FTPL-07, FTPL-26). C-MMT-GEN omitted the level anchor (MMT-09, MMT-26). The asymmetry made type 8 easier to assign. | Both general claims now carry the same four question types except `policy_lever` (Cochrane's general theory does not make a policy recommendation). All six claims carry `abstraction_level`. C-FTPL-EXANTE's sense becomes `inflation.persistent` (with PS-3). C-MMT-RETRO's explanandum is widened (with PS-6). Mechanism blocks were added to all four episode claims. | done | Checker requires `abstraction_level` and mechanism blocks. CMP-01's `question_alignment` was regenerated. |
| SA-4 | High | CMP-01, Map §6 | Partly | Agree that the verdict was asserted without a joint model; the M2 record itself listed this under `not_established`. I do not agree that it "masks a GE contradiction" in general. The joint model shows a contradiction under one closure and coexistence under another (see `DYNAMIC_MODEL_COMPARISON.md`). | Built the joint model. The verdict stays `conditionally_compatible`, now with `verdict_basis_m3` citing the evidence. The conditions were rewritten to the two established cases. Added D8 (tax receivability). | done | Lean `JointModel.fiscal_core_unsat` and `fiscal_core_minimal`; the Python MUS is unique and matches; the coexistence region was found by an exact sweep. |
| SA-5 | High | CMP-01 D1, CMP-02 D2 | Partly | Agree for CMP-01 D1: relabelling separates the words, but FTPL with long debt and sticky prices (FTPL-29) predicts a multi-period rise, so the explananda overlap. Partly for CMP-02 D2: the verbal fix is real, but whether a relative-price shock propagates (FTPL-21) is still open. | CMP-01 D1 is now `open_after_relabelling`, D2 is `open`, and CMP-02 D2 is `partly_open`, each with a revision note. | done | Checker passes; the notes cite the quotes. |
| SA-6 | High | C-MMT-EXANTE P3, C-FTPL-GEN mechanism | Agree | P1 (low propensity to consume) and P2 (production recovered) do not entail P3 (no inflation) unless capacity is not binding in the relevant sectors and prices are cost-based below capacity. The N1→N2 edge compares two terms in one equation; it is not a cause. | P3 is now `asserted` with `inference: non_deductive` and three named missing premises. The N1→N2 edge is flagged `non_causal: true`. The invariance lists in both general claims are indexed to premises. | done | Mutation test: marking P3 `derived` is caught. |
| SA-7 | Medium | Map §4.2; CMP-01 shared | Partly | FTPL-08/MMT-08: agree. Cochrane says paying taxes in dollars is "not essential" (§1.2, now FTPL-24) and separates chartalism from price-level determination (§23.2, FTPL-27). FTPL-23/MMT-15: partly. The M2 Map already said "equivalent at the level of prediction, not of mechanism", but the review is right that the policy conclusions differ (fiscal tightening versus lower rates). | The shared entry becomes `partial_agreement` with a qualification, and a new disagreement D8 is added. The Map addendum states the FTPL-23/MMT-15 policy divergence. | done | Checker validates the `shared[]` quote ids. |

### Primary sources (PRIMARY_SOURCE_VERIFICATION.md)

| ID | Sev | Files | Agree? | Evidence | Resolution | Status | Verification |
|---|---|---|---|---|---|---|---|
| PS-1 | High | C-FTPL-GEN, C-FTPL-EP | Agree | Book §1.4 and JEP §4 contain multi-period, long-debt and sticky-price versions. | Added FTPL-25 (monetary policy sets expected inflation, fiscal policy unexpected), FTPL-29 (protracted inflation with long debt), and FTPL-30/31 (Hoover, persistence). The dynamic comparison includes FTPL_STICKY. | done | `locate_corpus.py`: 69/69 quotations found verbatim. |
| PS-2 | High | Book §1.2, §9.6, §23.2 | Agree, with a nuance | All three passages located. Nuance: Cochrane treats tax receivability as sufficient but not necessary, so it is not simply absent from his account. | Added FTPL-24, FTPL-26, FTPL-27 and FTPL-28 (Lerner). CMP-01 shared entry revised; D8 added. | done | verbatim check |
| PS-3 | High | C-FTPL-EXANTE | Agree | The essay asks about *persistent* inflation. | Sense is now `inflation.persistent` (newly registered). Mechanism block marked `non_causal` because the op-ed names conditions without linking them. | done | checker |
| PS-4 | Medium | `cochrane_rba_2023`; C-FTPL-GEN P5/PR2 | Agree | The RBA paper was on disk and unused. PR2 cited JEP §4 without a quote. | Added FTPL-32 (RBA 2023, timing retro). PR2 now cites FTPL-29. P5 already had a book chapter reference; its quote is still to be added (see residuals). | partial | verbatim check |
| PS-5 | High | MMT-01/02/03/10; Kelton pp. 45 to 47 | Agree | Three senses within three pages: "weren't accelerating" (MMT-24), "continuous rise" (MMT-10), and month-to-month basket changes (MMT-35). | Lean now defines three senses (`SomePeriodInflation`, `ContinuousRise`, `Accelerating`) and proves `continuous_but_not_accelerating`. The forecast pre-registration fixes the sense *before* scoring and reports every cell (F1a to F1d). | done | Lean build; pre-registration commit d23ae65 predates the data. |
| PS-6 | High | C-MMT-RETRO; CMP-02 D1 | Partly | OP70's "falsely claim" sentence (MMT-28) rejects a *conjunction*: that MMT guided the relief **and** that this caused the inflation. Wray attributes the continuing pressure "mostly" to supply and concedes restored demand added to it (MMT-29). So the conflict is real, but it is about largest contribution, not a flat denial of any fiscal role. | Explanandum widened to the whole episode. Sources now include MMT-28, MMT-29 and MMT-36. CMP-02 D1 types changed from [8, 9] to [9, 12]. | done | checker |
| PS-7 | Medium | Map §3; MWW §8.5, §11.8; Kelton pp. 51 to 53 | Agree | MWW give firms expectations about costs and about whether demand is permanent. | Added MMT-26 (catalogue pricing), MMT-27 (overtime and permanence) and MMT-37 (Kelton p. 53, the Fed infers the NAIRU from wage behaviour; she quotes Dudley that it is not directly observed). The Map addendum corrects "expectations of inflation (where at all)" and pairs MMT-37 with `Residual.residual_capacity_always_fits`. | done | verbatim check |
| PS-8 | Low | Corpus §4, MMT-17 | Agree | OP65 gives 29% and 34% in parentheses with no source. | The corpus addendum rewords this to "states, without citing a source". The figure is still unverified. | done | text |

### Lean (CLAIM_SCHEMA_ADVERSARIAL_AUDIT.md §3)

| ID | Sev | Files | Agree? | Evidence | Resolution | Status | Verification |
|---|---|---|---|---|---|---|---|
| Lean-1 | High | `Disagreement.lean` L72, L260 to 273 | Agree | Reproduced: `IsEq 1 (passiveRule 1) P` holds only at P = 1; for B = 4, only at P ∈ {1, 2, 4}. The closure control forced p1 = p0 below capacity. | Rewritten over `Rat`. `passive_every_price` proves every P > 0 is an equilibrium. The closure is now mark-up on unit labour cost, and `closures_incompatible` needs the explicit hypothesis `hulc`. `compatible_with_cost_shock` shows both closures fit when unit costs rise. | done | `lake build`; axiom audit shows only propext, Classical.choice and Quot.sound; no sorry, admit or native_decide. |
| Lean-2 | Medium | `active_unique`; CTRL-A | Agree | B = 5, s = 2 had no Nat solution. CTRL-A's stock/flow premise was implicit. | `active_exists_unique` (existence and uniqueness over Rat). `DeficitAddsNFA` now carries a revaluation term; `wordings_differ_with_revaluation` shows the wordings come apart. | done | build |
| Lean-3 | Low | `ContinuousRise` | Agree | Strict every-period increase is one reading among several. | Kept the strict reading but labelled it a modelling choice and added `Accelerating`. `lean_correspondence.yaml` records what each theorem does and does not support, including the D5 citation, which covers only B = P·s and not nominal spending = P·Y. | done | `lean_correspondence.yaml` |

### Empirical identification (EMPIRICAL_IDENTIFICATION_AUDIT.md)

| ID | Sev | Files | Agree? | Evidence | Resolution | Status | Verification |
|---|---|---|---|---|---|---|---|
| EI-1 | High | E1+E2 | Agree | A micro propensity to consume measures C-MMT-EXANTE premise P1, not the general-equilibrium inflation outcome. "Sufficiently" is undefined. The relief arrived as several treatments at once. | E1+E2 are reclassified as tests of a *premise*, not of the explanation. They are replaced as discriminating evidence by pre-registered scoring of explicit forecasts (`EMPIRICAL_FORECAST_EVALUATION.md`) and by model-based predictions that differ in sign (`DYNAMIC_MODEL_COMPARISON.md` §5). | done | pre-registration commit predates the data |
| EI-2 | High | E3 | Partly | Agree that a one-good flexible-price model is a straw man, and that sticky-price FTPL and catalogue pricing can coincide. M2 itself flagged this caveat (L69), so the defect is in the headline, not a hidden flaw. | E3 downgraded to "does not discriminate". The joint-model work identifies what does differ: the *sign* of the date-1 price response to a transfer, given the fiscal rule. | done | model runs |
| EI-3 | High | E4 | Agree | Book §22.5: discount-rate variation can absorb any surplus news. | E4 downgraded: it cannot refute FTPL without an identified discount-factor model. Recorded as an obstacle to a predictive framework in the final report. | done | text |
| EI-4 | Low | E5 | Agree | No coding protocol for an active versus passive regime. | Sketch protocol in `EMPIRICAL_FORECAST_EVALUATION.md` §6 (statutory rules, contingent tax legislation, stated off-equilibrium plans). `JointModel.active_passive_same_path` proves the two regimes can produce the same equilibrium path. | partial | Lean |
| EI-5 | Medium | E6 | Partly | Agree that conditioning on post-treatment sector demand is a bad control. Global input prices are partly endogenous, but energy supply events (the 2022 war) give some exogenous variation, so "cannot discriminate" is too strong. | E6 revised: no conditioning on post-treatment demand; use dated supply events as instruments, and state the exclusion restriction. | partial | text |

### Findings from my own reproduction

| ID | Sev (mine) | Finding | Resolution | Status |
|---|---|---|---|---|
| M3-own-1 | Low | `EMPIRICAL_DISCRIMINATION.md` says the brief has 11 questions; Chris's M2 brief §11 lists 12. | `taxonomy.yaml` lists 12 and notes the discrepancy. | done |
| M3-own-2 | Medium | MMT_CONFLICT, built with Euler households and a passive late surplus, makes transfers Ricardian-neutral, which is unfaithful to MMT. | MMT_SFC (stock-flow consumption, tax rule) is the faithful MMT model; MMT_CONFLICT is kept as a documented hybrid. | done |
| M3-own-3 | Medium | The M2 `CTRL-*` controls were written by the same author as the method, so passing them is a sanity check, not validation. The reviewer said the same; I agree and go further. | `ADVERSARIAL_CONTROL_RESULTS.md` runs 8 categories, documents failures, and sets out a sealed protocol for controls written by the reviewer. | done (protocol); blind run awaits the reviewer |

## Residuals carried to Milestone 4

1. Add a quote for C-FTPL-GEN P5 (book ch. 2).
2. Verify OP65's 29% figure against an external survey.
3. Two `sense_of_inflation: unclear` entries remain (C-MMT-EXANTE, C-MMT-RETRO). The sources do not fix a sense, and choosing one for them would be inventing it.
4. A coding protocol for the active versus passive regime needs a historian of US fiscal institutions.
