# Formal Economics: project charter

## Mission

Build an open, machine-verifiable language for economic reasoning. Real arguments are restated in it, so that each disagreement can be sorted into one of three kinds: **verbal** (it disappears once terms are labelled), **logical** (settled by proof) or **empirical** (sent to the data). The aim is not to prove any school right. It is to make it impossible to win an argument by changing what a word means halfway through.

## Knowledge types and certainty tiers

Every statement carries a knowledge type and a tier. A conclusion's certainty is capped at its weakest load-bearing tier. Only T1–T3 may be used as hard constraints.

| Knowledge type | Tier |
|---|---|
| Definition, mathematical identity | T1 (by construction) |
| Accounting identity | T1 |
| Physical constraint | T2 |
| Institutional or legal rule (dated, can expire) | T3 |
| Conditional theorem | Inherits the weakest tier among its premises |
| Causal hypothesis, once identified | T4 |
| Empirical hypothesis or statistical regularity | T5 |
| Behavioural assumption | T6 |
| Prediction, untested hypothesis | T7 |
| Value judgment | T8 |

## Rules

1. **Semantic precision.** A formal statement may not use a bare ambiguous term. Competing definitions coexist, but each one is labelled (`Money.broad`, `Money.base`), and a bare `Money` is a type error. No conclusion may inherit an assumption from the everyday meaning of a word.
2. **No equivocation.** One label, one meaning, throughout an argument.
3. **Ideological neutrality.** Every school meets the same standard. Propositions that matter to MMT's critics are included alongside MMT's own, and counterexamples are sought in both directions.
4. **Explicit assumptions.** No economic claim is ever an axiom. Institutional facts are supplied, dated inputs. Every modelling choice is recorded in `DESIGN_DECISIONS.md`.
5. **Reproducibility.** Anyone can rebuild the Lean files with one command and get the same verification report. Sources are cited with dates.
6. **Falsifiability.** Every empirical claim says what evidence would count against it. Every design decision says what would force a revision.
7. **A failed proof is not a false claim.** If a proof fails, we say which of these it is: missing premises, an incomplete formalization, or a proof not yet found.
8. **Verified vs. assumed.** Every report separates what the Lean kernel checked from what was assumed. Nothing containing `sorry`, `admit` or `native_decide`, and nothing depending on an added axiom, counts as verified.
9. **No AI is an authority on economic truth.**

## Seven ways an argument can fail

| Failure | Meaning |
|---|---|
| Ambiguity | A term has several readings and the argument does not say which. |
| Equivocation | A term changes meaning between premise and conclusion. |
| Invalid deduction | The conclusion does not follow from the premises. |
| False premise | A premise contradicts an identity, a rule or the evidence. |
| Unsupported causal claim | A causal link is asserted without identification. |
| Unfalsifiable claim | No possible evidence could count against it. |
| Category error | A property of one kind of thing is applied to another (e.g. household budgeting rules to a currency issuer, or nominal capacity to real resources). |

## Licence

Apache License 2.0, compatible with MathEconLib. Copyright 2026 Chris Paul.

## Milestone 1 is complete when

- [ ] this charter is agreed
- [x] the git repository exists with an Apache-2.0 licence
- [x] Lean is installed and the MathEconLib conventions have been surveyed (its build is skipped until disk space allows)
- [ ] the foundational monetary concepts are defined (first draft in `MonetaryObligations.lean`; under review)
- [x] `MonetaryObligations.lean` compiles, with a verification report
- [ ] real-world monetary arrangements are documented (six cases encoded; source checks still pending)
- [ ] 20 real, sourced arguments are collected from **both** directions (`ARGUMENT_TEST_SET.md`)
- [ ] the formal language is tested against them
- [ ] adversarial review is done (ChatGPT, then external economists)
- [ ] a MathEconLib design discussion has been opened on whether monetary operations are in scope or belong in a companion library
