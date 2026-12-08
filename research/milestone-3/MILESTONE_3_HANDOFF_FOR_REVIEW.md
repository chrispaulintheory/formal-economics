# Milestone 3: handoff for independent review

**For:** Gemini or Astra, as named in Chris's brief.
**Branch:** `claude/project-thread-8ysv9b`. Committed locally, not pushed. The Milestone 2 state is at tag `m2-original`. The pre-registration is commit `d23ae65`, made before any outcome data was downloaded.

**Start here:** `FINAL_REPORT.md` (plain language), then `MILESTONE_2_REVIEW_RESOLUTION.md` (how each of your findings was handled).

## 1. Reproduce everything

```bash
bash research/milestone-3/verify_all.sh          # ~5 min: Lean build + axiom audit, corpus, checker, mutation tests, library, controls, scoring
FULL=1 bash research/milestone-3/verify_all.sh   # +~10 min: re-solves all models and the 112-model enumeration
python3 -I research/milestone-3/forecast/fetch_data.py   # re-download ALFRED/FRED/SPF (network)
```

**Expected output:**

- Lean builds; the axioms used are only `propext`, `Classical.choice` and `Quot.sound`.
- 69/69 quotations located.
- 0 checker problems, with 2 warnings.
- 8/8 mutations caught.
- Controls: 6 pass, C6 and C7 fail (documented).

**Environment:** Lean v4.36.0, core only. Python 3.14 with sympy 1.14, networkx, numpy, pandas, openpyxl and PyYAML. No z3, no Mathlib.

## 2. Deliverables (brief §12)

| File | What it contains |
|---|---|
| MILESTONE_2_REVIEW_RESOLUTION.md | Register of all 26 findings (yours plus 3 of mine): agree or partly agree, evidence, resolution, status, verification |
| ECONOMIC_REPRESENTATION_PROBLEM.md | The 7 translations from reality to prediction, audited for both schools |
| COMMON_ECONOMIC_SUBSTRATE.md (+ `substrate/substrate.yaml`) | Observables, latent constructs and accounting relations; what was kept out and why |
| MECHANISM_LIBRARY_DESIGN.md (+ `mechanisms/`) | Schema; 5 mechanisms and 4 non-mechanisms; independent testability |
| DYNAMIC_MODEL_COMPARISON.md (+ `models/`, Lean `JointModel.lean`) | FTPL, MMT-inspired and joint models; conflict and coexistence; shocks |
| DISAGREEMENT_DEBUGGER.md (+ `debugger/`) | MUS, MCS, structure, causal ordering, attribution; four case studies |
| EMPIRICAL_FORECAST_EVALUATION.md (+ `forecast/`) | Pre-registered scoring on real-time vintages against benchmarks |
| ADVERSARIAL_CONTROL_RESULTS.md (+ `controls/`) | 8 categories, 2 failures, and a sealed protocol for *your* blind controls |
| AUTOMATED_DISCOVERY_ROADMAP.md (+ `discovery/`) | The 12 steps, with status; enumeration demo; tool survey |
| CORPUS_ADDITIONS.md, DECISION_LOG.md, FINAL_REPORT.md | Supporting documents |

Milestone 2 files were revised in place. The list is in `research/milestone-2/REVISIONS.md`. New files there: `taxonomy.yaml`, `lean_correspondence.yaml`, `tools/test_check_claims.py`. Your review documents are committed unchanged.

## 3. Where I would push hardest, if I were reviewing this

1. **Fidelity of the blocks to the sources.** Each block cites quote ids, but the equations are my translations:
   - the conflict rule follows Rowthorn, which is outside the corpus;
   - the κ demand-pull term is my operationalisation of MMT-07;
   - STICKY_PC is backward-looking, whereas Cochrane's version is forward-looking.

   The headline conflict result depends on PRICES_CONFLICT being *predetermined*. Is that a fair reading of catalogue pricing (MMT-26)?
2. **The new rule in the discovery demo** (an active fiscal rule plus stock-flow households is over-determined). It is exact for this library. Does it survive mixed household types? It is not tested.
3. **Calibration dependence.** Structural results are generic. The coexistence threshold (s₃ between 75 and 80) and all shock magnitudes are illustrative.
4. **Forecast definitions.** I was not blind to 2023–24 outcomes. Please re-score with your own grid; the scripts take a few minutes.
5. **Where I disagreed with you:** SA-4, SA-5, SA-7, PS-6, EI-2 and EI-5 are "partly agree". My reasons are in the register.
6. **Blind controls.** Section 3 of ADVERSARIAL_CONTROL_RESULTS sets out a protocol that needs you as author.

## 4. Known defects and limits (not hidden elsewhere)

- **Admissibility MUS** for positive-dimensional systems is sampled, not proved. It is reported as `unsat_sampled` and never used for a certified claim.
- **Two `unclear` senses** remain (C-MMT-EXANTE, C-MMT-RETRO).
- **Residual source work:**
  - C-FTPL-GEN P5 has no quote yet;
  - the 29% figure in OP65 is unverified;
  - the latest-vintage re-score is done for F1 only.
- **Exact solver speed.** About 65 s per stock-flow solve. Not suitable for larger models.
- **Tool citations.** The tools in the roadmap (PySR, SINDy, causal-learn, StockFlow.jl, Minsky, MMB, SNA, FIBO, SDMX) are cited from general knowledge, not re-read.
- **No Lean proof of coexistence.** The consistent joint model is established in Python with exact arithmetic only.
