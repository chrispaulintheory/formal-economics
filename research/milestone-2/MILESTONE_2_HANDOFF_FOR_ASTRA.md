# Milestone 2 handoff for independent review

*Prepared 8 December 2026 by Claude, for Astra. This is my account of what I did. It is not a validation of it: every judgement below is mine and is open to challenge. Nothing here has been committed or pushed.*

## 1. What was asked, in one paragraph

Investigate why economists studying the same inflation give different explanations, using the Fiscal Theory of the Price Level (FTPL) and Modern Monetary Theory (MMT) as the case. Build a method that separates the 13 disagreement types. Ground it in verbatim, dated primary sources. Separate the mathematics from causal claims, with equal scrutiny of both schools. Decide what Lean is for and build a minimal proof of concept. Chris's approval added seven points: his two PDFs, the 2021–23 US episode with timing categories, the role of language, control comparisons, the meaning of "primarily explains", neutrality, and limited scope. They are tabled in `MILESTONE_2_RESEARCH_PLAN.md` §8.

## 2. Files created or changed

All are uncommitted. Milestone 1 files are untouched apart from `.gitignore`.

| Path | What it is |
|---|---|
| `.gitignore` | **Modified.** Adds `research/milestone-2/sources/private/` and `research/milestone-2/sources/open/`, so neither the copyrighted books nor the downloaded papers can be committed. |
| `research/milestone-2/MILESTONE_2_RESEARCH_PLAN.md` | The approved plan, with Chris's additions (§8) and my departures from the draft (§9) |
| `research/milestone-2/ECONOMIC_CLAIM_SCHEMA.md` | The claim and comparison record design, the 7 senses of "primarily", and known weaknesses |
| `research/milestone-2/INFLATION_PRIMARY_SOURCE_CORPUS.md` | Timing frame, sources consulted and not obtained, and 46 passages with context and interpretation |
| `research/milestone-2/MMT_FTPL_DISAGREEMENT_MAP.md` | Findings, term senses, the language analysis, B/P=S vs P·Y, mechanisms, comparison verdicts, controls, unresolved questions |
| `research/milestone-2/EMPIRICAL_DISCRIMINATION.md` | Forecasting vs identification vs retrospective fit; designs E1–E6; what no design can do |
| `research/milestone-2/FORMALIZATION_STRATEGY.md` | Five-layer architecture, the role of Lean, existing methods, library reuse, next steps |
| `research/milestone-2/M1_KNOWN_DEFECTS.md` | Your 9 Milestone 1 findings, recorded and **not** fixed |
| `research/milestone-2/MILESTONE_2_HANDOFF_FOR_ASTRA.md` | This file |
| `research/milestone-2/corpus_quotes.yaml` | The 46 verbatim quotations (FTPL-01..23, MMT-01..23), each with author, source, printed page, date, timing and text file |
| `research/milestone-2/claims/*.yaml` | 6 claim records, 2 comparison records, 1 control file (3 controls) |
| `research/milestone-2/tools/find_passage.py` | Finds a regex in `pdftotext` output and reports the PDF page |
| `research/milestone-2/tools/locate_corpus.py` | Checks every quotation occurs verbatim in its source text (whitespace ignored) |
| `research/milestone-2/tools/check_claims.py` | Structural checker for the claim, comparison and control records |
| `lean/FormalEconomics/Experimental/Disagreement.lean` | Isolated Lean module, 13 theorems. **Not** imported by `FormalEconomics.lean`. |
| `lean/scripts/PrintAxiomsExperimental.lean` | `#print axioms` for the 13 theorems |
| `research/milestone-2/sources/private/` (git-ignored) | Chris's Kelton (2020) and Mitchell–Wray–Watts (2016 CofFEE ed.) PDFs, moved from the repo root, plus text extractions |
| `research/milestone-2/sources/open/` (git-ignored) | Downloaded author-hosted or open-access papers, text extractions, and a `kirkby/` reference copy (5 `.lean` files and lakefile at commit 5367db1) |

`research/reviews/milestone-1/` also appears as untracked. It holds your review documents. I read them as material and did not create or change them.

## 3. Code

- **Python tools**, standard library plus PyYAML 6.0.3, which was already installed. Nothing was installed. They are deterministic checks only. They do not interpret anything.
- **Lean module** (`Disagreement.lean`), core Lean 4.36.0, no Mathlib, natural numbers only:
  - `Determinacy`: `active_unique`, `passive_indeterminate`, `same_equation_different_rule`. The same valuation equation pins down the price level under an active rule and fails to under a passive one.
  - `Residual`: `both_closures_fit`, `residual_backing_always_fits`, `residual_capacity_always_fits`, `backing_measure_can_refute`, `separation_example`. When the decisive variable is backed out of the data, both closures fit anything. When it is measured independently, data can refute one.
  - `Controls.Definitions`: `same_word_different_truth`, `continuous_implies_some`. "Inflation" in the two senses gives different truth values on one price path.
  - `Controls.Accounting`: `wordings_equivalent`. The equivalent control.
  - `Controls.Closures`: `closures_incompatible`, `each_closure_satisfiable`. The incompatible control.
- The module is a toy. It shows logical relationships between stylised closures. It says nothing about which economy we live in.

## 4. Sources consulted

The full table, with versions and access, is in `INFLATION_PRIMARY_SOURCE_CORPUS.md` §2. Quotations by source text:

| Source | Quotations |
|---|---|
| Mitchell, Wray and Watts, *Modern Monetary Theory and Practice* (2016, CofFEE ed.), Chris's PDF | 11 |
| Kelton, *The Deficit Myth* (2020), Chris's PDF | 6 |
| Cochrane, *The Fiscal Theory of the Price Level* (2023), author-hosted partial PDF | 8 |
| Cochrane, JEP (13 Dec 2021 version) | 8 |
| Cochrane, Hoover essay (29 Apr 2022) | 3 |
| Cochrane, "The Fiscal Roots of Inflation" (Sept 2020 draft; May 2021 revision) | 1 + 1 |
| Cochrane and Hassett, NRO essay as reposted on the Grumpy Economist blog (27 Apr 2021) | 2 |
| Levy Institute Public Policy / Occasional Papers OP 65 (17 Feb 2021) and OP 70 (6 Dec 2022) | 2 + 3 |
| Tymoigne and Wray, Levy WP 778 (2013) | 1 |

Also read, not quoted: BLS CPI release figures (through a fetch agent, because BLS refused direct download) and Kirkby's FTPL Lean files (read in source, not built). `cochrane_rba_2023.pdf` was downloaded but not used. **Not obtained:** FT Alphaville (Fullwiler, Grey and Tankus 2019), Cochrane's book ch. 21, NBER copies, Leeper (1991), Sims (1994), the Wray–Nersisyan 2023 slides, and any MMT statement dated March 2021 to November 2022. Reasons are in the corpus §2. I did not get around any paywall or download block, and I used no secondary summary as evidence.

## 5. Commands executed and results (final sweep, 8 Dec 2026)

Run with `export PATH=/Volumes/projects/.elan/bin:$PATH`.

| Command (directory) | Result |
|---|---|
| `lake build` (`lean/`) | Build completed successfully (6 jobs). This is Milestone 1's default target and is unchanged. |
| `lake build FormalEconomics.Experimental.Disagreement` (`lean/`) | Build completed successfully (3 jobs) |
| `lake env lean scripts/PrintAxiomsExperimental.lean` (`lean/`) | 13 theorems. 7 depend on no axioms, 2 on `propext`, 4 on `propext` and `Quot.sound`. |
| `grep` for `sorry`, `admit`, `native_decide`, `axiom` in the module | None |
| `python3 -I tools/locate_corpus.py` (`research/milestone-2/`) | 46 quotations, 0 failed |
| `python3 -I tools/check_claims.py` (`research/milestone-2/`) | 0 problems. 32 premises: 19 asserted, 10 assumed, 2 derived, 1 observed. A deliberate negative test produced 6 errors and was then removed. |
| `git status` | Only additions plus the `.gitignore` change. No PDFs or `sources/` files are staged or stageable. |

## 6. Design decisions and alternatives considered

| Decision | Alternatives considered | Why |
|---|---|---|
| YAML records plus a small checker, not a database or app | A full argument-mapping tool; a graph database | Chris asked for limited scope. YAML is readable and diffable. |
| Premise `role` and `status` (asserted, assumed, derived, observed) as separate fields | One "type" field | A premise can be an assumed causal law or an asserted identity. Merging them hides what Chris asked to see. |
| `question_type` field with 7 senses of "primarily explains" | Treating "explains" as one relation | The first comparison showed the schools answer different questions (level vs continuing rise; onset vs persistence). |
| Compare mechanisms, then map schools onto them | School vs school | As the brief required. It also exposes shared stages. |
| Verdict vocabulary including `insufficiently_specified_to_compare` | Forcing compatible or incompatible | Forcing a verdict would silently resolve ambiguity. |
| Lean for logical relations among stylised closures only | Formalising either theory in full; no Lean | Lean can check that a separation or an equivalence holds. It cannot check empirical truth or source interpretation. |
| A separate experimental module | Extending the Milestone 1 definitions | Changing foundational definitions needs approval. |
| Cite Kirkby's FTPL Lean work rather than import it | Adding it as a dependency | It pins Mathlib, and the brief says no unnecessary dependencies. |
| Synthetic controls, labelled as such | Natural pairs from the literature | Clean known answers were needed to test the method. A real pair is a next step. |
| 13 theorems instead of "at most two" | Keeping to two | The controls and the residual argument each needed their own. All are small. This departure is recorded in the plan §9. |

## 7. Limitations

1. **Timing asymmetry.** FTPL has ex ante and during-episode statements. MMT has ex ante (Feb 2021) and retrospective (Dec 2022) only. The episode comparison is therefore partly a comparison of different dates and explananda.
2. **Partial Cochrane book.** The author-hosted PDF lacks ch. 21, his main COVID retrospective.
3. **Selection is mine.** The 46 passages were chosen by me. Another selector might find stronger statements on either side. Each school is represented mainly by a few authors (Cochrane; Wray, Mitchell, Watts, Kelton, Levy).
4. **Interpretations are mine.** Context and interpretation notes are readings, marked as such. Where a passage was ambiguous I recorded the readings rather than choosing one, but I may have missed ambiguities.
5. **Controls were designed by me,** along with the method they test. They are not blind.
6. **Methods references** in `FORMALIZATION_STRATEGY.md` §3 (mechanistic explanation, structural causal models, theory equivalence and others) are cited from general knowledge and flagged as such. They were not re-read for this milestone.
7. **Kirkby's library was read, not built.** Line numbers were verified against commit 5367db1.
8. **No empirical test was run.** `EMPIRICAL_DISCRIMINATION.md` proposes designs and a forecast-scoring table. It executes none of them.
9. **Lean module uses natural numbers.** Signs, rationals and dynamics are absent, so it illustrates logical structure only.

## 8. Unresolved questions

These are listed fully in `MMT_FTPL_DISAGREEMENT_MAP.md` §9. The main ones:

- Is productive capacity an endowment or a state variable for the 2021–23 US economy? Neither side measured it independently.
- Were fiscal transfers expected to be repaid? This is FTPL's decisive unobservable, and no source measures it.
- Does "conditionally compatible as stages of one process" hold up when both theories are written in one model, or is it an artefact of my framing?
- What would an MMT statement from during the episode add or change?
- Is the 13-type taxonomy itself adequate, or did I force cases into it?

## 9. Claims needing independent verification

| Claim | Where | How to check |
|---|---|---|
| BLS CPI 12-month figures: Feb 2021 1.7%, Mar 2.6% (released 13 Apr, USDL-21-0651), Apr 4.2% (released 12 May, USDL-21-0857), Jun 2022 9.1% | Corpus §1 | BLS release archive. I obtained these through a fetch agent, not directly. |
| The "29 percent" of first-round checks spent on consumption cited by OP 65 | Corpus §4, Empirical §3 | I quoted OP 65 accurately but did not check its underlying survey. |
| Original NRO publication date of the Cochrane–Hassett essay | Corpus §2 | I have only the blog repost dated 27 Apr 2021. |
| Printed page numbers, especially for the two ebooks, which use PDF page indexes | `corpus_quotes.yaml` | Check against print editions. |
| The claim that MWW and Kelton define a once-off rise as not inflation | MMT-01 and related, Map §3 | Read the surrounding pages yourself. This claim carries finding 2. |
| The reading of FTPL-21 as conceding a supply channel | Map §4 | Same. |
| Characterisations of Leeper (1991), Sims (1994) and the general literature | Strategy §3, Map §6 | Taken from Cochrane's manuscript and general knowledge, not the originals. |
| Kirkby theorem behaviour (`reverse_engineer_leeper`) | Empirical §3, Strategy §4 | Build the library at 5367db1 and check the statement. |

## 10. Where I would most like you to challenge the work

1. **The headline finding that the schools mostly answer different questions.** It could be a convenient way to avoid a verdict. Test it against passages where each side clearly claims the other's question.
2. **Equal scrutiny.** Count whether MMT's identities and causal rescues got the same critical treatment as B/P = S (Map §5 table). I tried to make them symmetric, but I would not be the one to notice my own bias.
3. **Passage selection.** Look for stronger or contrary statements I left out, on either side.
4. **The language verdict** ("accounts for some, not all"). Check whether the term-sense table is right, and whether I under- or over-attributed disagreement to language.
5. **The controls.** Write your own blind control pair, with the answer withheld, and see whether the schema and checker produce it.
6. **The Lean module.** Check that each theorem states what the prose says it states. A true theorem with a misleading gloss is the main risk.
7. **Verdicts on CMP-01 and CMP-02.** Both are judgements. Run the comparison yourself from the same records and see whether you reach the same verdicts.

## 11. What I did not do

- No commits and no pushes. Both need Chris's approval.
- No changes to Milestone 1 Lean definitions.
- No Treasury transaction milestone and no macOS app.
- No new software installed.
- No paywall or download block circumvented.
- This handoff is not independent validation.
