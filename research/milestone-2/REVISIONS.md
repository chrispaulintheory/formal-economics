# Milestone 2: revisions made in Milestone 3

The Milestone 2 state is preserved at git tag `m2-original`; `git diff m2-original -- research/milestone-2` shows every change. Each change answers a finding in `research/reviews/milestone-2/` (unmodified); reasons and verification are in `research/milestone-3/MILESTONE_2_REVIEW_RESOLUTION.md`.

| File | Change | Finding |
|---|---|---|
| `taxonomy.yaml` (new) | 13 disagreement types (names from Chris's M2 brief §3) with decision tests, the 12 questions of §11, the verdict vocabulary, registered term senses, abstraction levels | SA-1, M3-own-1 |
| `tools/check_claims.py` | Loads the taxonomy; checks `shared[]`, senses, abstraction level, mechanism presence and premise indexing, the basis of derived premises, non-deductive inferences, and evidence for strong verdicts; reads both Lean files; root overridable for tests | SA-2 |
| `tools/test_check_claims.py` (new) | Eight planted defects; all must be caught | SA-2 |
| `lean_correspondence.yaml` (new) | What each Lean theorem proves, what it is cited for, what it does not establish | Lean-3, SA-2 |
| `claims/C-FTPL-GEN.yaml` | Symmetric question types; `abstraction_level`; N1→N2 edge flagged non-causal; invariance list indexed; P3 derivation + Lean reference; PR2 quote FTPL-29 | SA-3, SA-6, PS-4 |
| `claims/C-MMT-GEN.yaml` | `equilibrium_determinant` added; `abstraction_level`; invariance indexed | SA-3 |
| `claims/C-FTPL-EXANTE.yaml` | Sense `inflation.persistent`; mechanism block (non-causal) | PS-3, SA-3 |
| `claims/C-FTPL-EP.yaml` | Mechanism block | SA-3 |
| `claims/C-MMT-EXANTE.yaml` | P3 no longer `derived`: `asserted`, non-deductive, three missing premises named; mechanism block | SA-6, SA-3 |
| `claims/C-MMT-RETRO.yaml` | Explanandum widened to the whole episode; sources MMT-28/29/36; mechanism block | PS-6, SA-3 |
| `claims/CMP-01-general.yaml` | Question alignment re-encoded; tax receivability moved from shared to new D8; D1 reopened; D2 open; D7 cites the joint model; verdict basis and conditions rewritten from the joint-model results | SA-3, SA-4, SA-5, SA-7, PS-2 |
| `claims/CMP-02-episode.yaml` | D1 types [9, 12]; D2 partly open | PS-6, SA-5 |
| `claims/CTRL-controls.yaml` | CTRL-C cites `compatible_with_cost_shock` and states the unit-cost hypothesis | Lean-1 |
| `corpus_quotes.yaml` | 23 quotations appended (FTPL-24..32, MMT-24..37) | PS-1, PS-2, PS-4..7 |
| `MMT_FTPL_DISAGREEMENT_MAP.md`, `EMPIRICAL_DISCRIMINATION.md`, `INFLATION_PRIMARY_SOURCE_CORPUS.md` | Addenda appended; original text untouched | SA-4, SA-7, PS-5..8, EI-1..5 |
| `lean/.../Disagreement.lean` | Rewritten over exact rationals; existence + uniqueness; three senses of inflation; revaluation term; mark-up on unit cost | Lean-1, Lean-2, Lean-3, PS-5 |
