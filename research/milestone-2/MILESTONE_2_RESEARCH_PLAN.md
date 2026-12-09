# Milestone 2 research plan: the anatomy of economic disagreement

**Status:** Approved by Chris on 8 December 2026, with seven additions (listed in §8). This version incorporates them and records how the work departed from the draft. The draft I proposed earlier the same day is in git history once committed.

**Roles.** Claude is the primary researcher. Astra is the independent reviewer. Nothing in this milestone counts as independent validation.

## 1. Research question

Why do economists who study the same observable reality give different explanations of inflation? Can a transparent method sort each disagreement into the 13 kinds in Chris's brief, with "unresolved" allowed as a result?

**Hypothesis under test, not assumed.** Disagreement may start before the mathematics, in language and conceptualisation.

**Case study.** MMT and FTPL on inflation. The shared case is the 2021–23 US inflation (approved). Mechanisms are compared, not schools.

## 2. Scope

- A small verbatim corpus: 46 machine-checked passages from 11 sources (see the corpus file).
- Each statement is placed in information time: general theory, ex ante, during the episode, or retrospective (Chris's addition 2).
- Six claim records, two comparisons and three control comparisons (Chris's addition 4).
- One small isolated Lean module.
- Designs for empirical discrimination. No data analysis.

## 3. Methodology

Each comparison goes through the following steps in order.

1. **Question alignment.** Check that the two claims share the same explanandum and the same sense of "primarily" (addition 5).
2. **Sense labelling.** Label the sense of every contested term.
3. **Premise decomposition.** Record each premise's role and its status: asserted, assumed, derived or observed.
4. **Formal check.** Use Lean only where a check decides something.
5. **Mechanism staging.** Place each mechanism at a stage: trigger, transmission, absorption or propagation.
6. **Empirical discrimination.** Applied only to disagreements that survive steps 1 to 5.

Details are in [MMT_FTPL_DISAGREEMENT_MAP.md](MMT_FTPL_DISAGREEMENT_MAP.md) §1 and [ECONOMIC_CLAIM_SCHEMA.md](ECONOMIC_CLAIM_SCHEMA.md).

## 4. Existing scientific approaches used

The plan uses no new formalism. It combines these:

- mechanistic explanation;
- structural causal models and identification;
- theory equivalence and translation;
- observational equivalence, reusing Kirkby by citation;
- stock-flow accounting as shared ground;
- argument mapping with provenance.

Each is assessed in [FORMALIZATION_STRATEGY.md](FORMALIZATION_STRATEGY.md) §3: what it solves, what it cannot establish, how it applies, how it fits with Lean, and whether to adopt it. The literature there is cited from general knowledge and was flagged for Astra to check.

## 5. Primary sources selected

**FTPL**

- Cochrane's *Fiscal Theory of the Price Level*: the author-hosted partial manuscript. Chapter 21 is missing from it.
- Cochrane's JEP overview, dated 13 December 2021.
- *Fiscal Roots of Inflation*: the September 2020 draft and the May 2021 revision.
- Cochrane and Hassett, April 2021.
- Cochrane's Hoover paper, April 2022.

**MMT**

- Mitchell, Wray and Watts (2016), from Chris's copy.
- Kelton (2020), from Chris's copy.
- Tymoigne and Wray (2013).
- Levy One-Pager 65 (February 2021) and One-Pager 70 (December 2022).

**Not obtained**

- The FT Alphaville piece (needs FT access).
- Cochrane's chapter 21.
- The NBER versions of the Cochrane papers (automated download refused).
- Leeper (1991) and Sims (1994).
- An MMT statement written during the episode.

Details are in the corpus file, section 2.

## 6. Acceptance criteria (Chris's §16) and where each is addressed

| Criterion | Where |
|---|---|
| Authentic claims faithfully represented | Corpus file and `corpus_quotes.yaml`. 46 out of 46 quotations are located verbatim. Faithfulness of interpretation is not yet reviewed. |
| Definitions and assumptions explicit | Claim records (`terms`, `premises`); disagreement map §3 |
| Method distinguishes kinds of disagreement | Map §§1, 7. Controls CTRL-A/B/C returned three different correct verdicts. |
| Mathematics distinguished from causal claims | Map §5, applied with the same scrutiny to both schools; Lean `Determinacy` |
| At least one substantive MMT/FTPL comparison | CMP-01 (general theories) and CMP-02 (episode explanations) |
| Identifies what is genuinely unresolved | Map §9; EMPIRICAL_DISCRIMINATION.md §6 |
| Empirical tests not overstated | EMPIRICAL_DISCRIMINATION.md. Each design lists what it cannot show. |
| Transparent enough for Astra to reproduce | MILESTONE_2_HANDOFF_FOR_ASTRA.md, which lists the commands and checks |

## 7. Explicit exclusions

The following are out of scope:

- the deferred Treasury payment model;
- the macOS app;
- any fix to Milestone 1 (defects are recorded in [M1_KNOWN_DEFECTS.md](M1_KNOWN_DEFECTS.md));
- data download or estimation;
- verdicts on whole schools;
- normative rankings;
- OWL ontology tooling, and language-model claim extraction;
- new dependencies: Mathlib, building Kirkby's packages, and causal-inference libraries;
- pushing to GitHub.

## 8. Chris's additions (8 December 2026) and how each was handled

| Addition | Handling |
|---|---|
| 1. Use Chris's book PDFs; keep copyrighted books out of git; use legal sources | The books are in `sources/private/` and downloaded open sources in `sources/open/`. Both are git-ignored. Paywalls and server refusals were documented, not worked around. |
| 2. Distinguish general theory, episode explanation, ex ante prediction and retrospective; preserve dates | Every quotation carries a `timing` label and a date. The corpus file §1 uses archived BLS releases as the timing frame. The map and the empirical note keep forecasts separate from retrospectives. |
| 3. Investigate the role of language (seven patterns) | Map §4, one subsection per pattern, ending with a verdict: language accounts for part of the disagreement, not all of it. |
| 4. Control comparisons | `claims/CTRL-controls.yaml`, Lean `Controls`, map §8 |
| 5. What "primarily explains" means | `question_type` field (schema §4); map §2 |
| 6. Neutrality | No default verdict. Compatibility is decided disagreement by disagreement. Both schools get the same scrutiny tables (map §5.3). |
| 7. Scope restraint | Two small scripts and one Lean file. No application or framework. |

## 9. Departures from the draft plan

- **Lean.** The draft allowed at most two small results. The module has five short sections with 13 theorems, because the control comparisons were added. Each theorem is tied to a question in the map.
- **Explanandum.** The draft planned a single matched pair on the 2021–23 onset. Once the corpus was assembled, the MMT retrospective that could be obtained explains *continuing* pressure in late 2022, not the onset. So the episode comparison returns "insufficiently specified to compare" instead of a forced match.
- **Corpus size.** The corpus is 46 passages, against a target of about 12. The two textbooks supplied definitions that the language analysis needed. The extra passages are definitional or qualifying, not new claims.
