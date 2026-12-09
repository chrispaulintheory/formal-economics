# Milestone 4 Handoff & Post-Review Revision Summary

**Branch:** `claude/project-thread-enw0vd` (committed locally; **NOT pushed** to GitHub)  
**Post-Review Status:** **REVISED (Relabel, Don't Retune)** — All Milestone 4 independent review findings (`research/reviews/milestone-4/`, commits `01a5026`–`07e5ea4`) are resolved in [MILESTONE_4_REVIEW_RESOLUTION.md](file:///Volumes/projects/formal_economics/research/milestone-4/MILESTONE_4_REVIEW_RESOLUTION.md).

---

## 1. Executive Summary & Verifiable Commit Audit Trail

Milestone 4 delivered a fully reproducible, leak-free unconditional forecasting pipeline and immutable `2027–2028` prospective register, establishing one clean negative empirical result: **none of the 24 school-inspired models significantly outperformed professional forecasters (`SPF`), simple benchmarks, or matched OLS twins over `2020–2025`**. Independent review (`research/reviews/milestone-4/`) demonstrated that the engine **failed** blind synthetic identification (`58%` recovery vs `≥75%`, `28%` false causal ID vs `≤10%`), that pre-freeze diagnostic thresholds (`OOS R² < 0.35 → 0.45`, `RMSE > 1.50`) were adjusted after inspecting developer-authored Worlds A–E (making Worlds A–E part of development rather than independent validation), that compiler checks only audited a symbolic equation inventory (`C1–C6`), that cross-country debt-implied fiscal balances leaked realized inflation into conditional runs, that `0/583` full-family US DM tests survived Holm/BH correction (while `H02 vs T02` survived Holm correction at $p_{\text{Holm}}=0.023$ within the 5 pre-registered pairwise tests, its `0.006` RMSE gap is economically negligible and below `~0.02` simulation noise), and that the US FTPL proxy failed a 4-quarter timing placebo. All unsupported identification, verification, discovery-power, and cross-country conditional claims have been withdrawn or relabeled **without retuning any engine thresholds** on the 104 review worlds.

### Chronological Git Commit Verification Order (`git log`)
1. `e4b3983` — Original Milestone 3 submission.
2. **`ec0a886`** — Standalone Milestone 3 Review Resolution & Regression Tests.
3. **`b350886`** — Standalone Milestone 4 **Experimental Protocol Freeze** (`EXPERIMENTAL_PROTOCOL.md`, `configs/*.yaml`, `src/m4/`, `data/` — preserved unchanged).
4. **`0210958`** — Standalone Immutable **Prospective Forecast Register (`v1.0.0`)** (`PROSPECTIVE_FORECAST_REGISTER.md`, `results/prospective_forecasts.{json,csv}`, SHA-256 `f5913c51b958729f...` — preserved unchanged).
5. **`cd69ef2`** — Original Milestone 4 tournament results, discovery, evidence register, and reports.
6. **`01a5026` → `e404d0c` → `07e5ea4`** — Independent Milestone 4 Review (sealed 104 blind worlds, 8 audit reports, review code — preserved unmodified).
7. *HEAD (Standalone Milestone 4 Revision Commit)* — Withdraws/relabels unsupported claims across M4 reports & `evidence_register.json`, adds Holm/BH multiple-testing corrections (`results/multiple_testing_summary.json`), fixes the latent M3 repeated-root bug, adds `MILESTONE_4_REVIEW_RESOLUTION.md` and `tests/test_m4_review_revisions.py`, and locks zero retuning on the 104 review worlds. Milestone 5's redesigned identification engine will face a **fresh third-party sealed suite** authored by Chris.

---

## 2. Consolidated Deliverables Index (9 Required Reports)

| # | Report | Contents |
|---|---|---|
| 1 | [MILESTONE_3_REVIEW_RESOLUTION.md](file:///Volumes/projects/formal_economics/research/milestone-4/MILESTONE_3_REVIEW_RESOLUTION.md) | Complete register of all 9 M3 review items, reproductions, fixes, regression tests, commit `ec0a886`. |
| 2 | [EMPIRICAL_DATA_AND_MEASUREMENT.md](file:///Volumes/projects/formal_economics/research/milestone-4/EMPIRICAL_DATA_AND_MEASUREMENT.md) | 6-economy data catalog (71 files), accounting checks, 52 ALFRED vintages, measurement ontology. |
| 3 | [EXPERIMENTAL_PROTOCOL.md](file:///Volumes/projects/formal_economics/research/milestone-4/EXPERIMENTAL_PROTOCOL.md) | Frozen pre-evaluation protocol committed at `b350886`. |
| 4 | [MECHANISM_LIBRARY_AND_MODEL_COMPILER.md](file:///Volumes/projects/formal_economics/research/milestone-4/MECHANISM_LIBRARY_AND_MODEL_COMPILER.md) | 8 mechanisms, shared accounting substrate, SymPy+Z3+DM compiler, 5 negative defect tests. |
| 5 | [MODEL_TOURNAMENT_RESULTS.md](file:///Volumes/projects/formal_economics/research/milestone-4/MODEL_TOURNAMENT_RESULTS.md) | US 4-regime tournament, LOMO ablations, pairwise DM tests, measurement/ALFRED sensitivity, 6-country panel, LOCO transfer, common-shock PCA. |
| 6 | [SYNTHETIC_WORLD_RESULTS.md](file:///Volumes/projects/formal_economics/research/milestone-4/SYNTHETIC_WORLD_RESULTS.md) | 5 developer-authored synthetic worlds (`A`–`E` across seeds `42, 77, 137`) + blind-control CLI spec. |
| 7 | [AUTOMATED_DISCOVERY_AND_EVIDENCE.md](file:///Volumes/projects/formal_economics/research/milestone-4/AUTOMATED_DISCOVERY_AND_EVIDENCE.md) | Bounded pre-2020 discovery experiment (rigorous negative result) + multi-category Evidence Register. |
| 8 | [PROSPECTIVE_FORECAST_REGISTER.md](file:///Volumes/projects/formal_economics/research/milestone-4/PROSPECTIVE_FORECAST_REGISTER.md) | 84 immutable timestamped predictions for `2027–2028` (committed at `0210958`). |
| 9 | [MILESTONE_4_HANDOFF_FOR_REVIEW.md](file:///Volumes/projects/formal_economics/research/milestone-4/MILESTONE_4_HANDOFF_FOR_REVIEW.md) | This handoff document, reproduction commands, environment lockfile, and challenge list. |

Supporting files: [DECISION_LOG.md](file:///Volumes/projects/formal_economics/research/milestone-4/DECISION_LOG.md), [data_manifest.json](file:///Volumes/projects/formal_economics/research/milestone-4/data/data_manifest.json), [requirements-lock.txt](file:///Volumes/projects/formal_economics/research/milestone-4/requirements-lock.txt), [verify_all.sh](file:///Volumes/projects/formal_economics/research/milestone-4/verify_all.sh).

---

## 3. Environment, Dependencies & Full Offline Reproduction

- **Python Virtual Environment:** `research/milestone-4/.venv` (`Python 3.14.6`).
- **Key Pinned Dependencies (`requirements-lock.txt`):** `numpy==2.5.5`, `pandas==3.1.2`, `scipy==1.18.1`, `statsmodels==0.15.0`, `scikit-learn==1.9.1`, `z3-solver==5.5.0.0`, `sympy==1.14.0`, `networkx==3.7`, `pytest==9.2.0`, `PyYAML==6.0.4`, `openpyxl==3.1.5`.
- **Lean 4:** `v4.36.0` (core library only, no Mathlib).

### Exact Reproduction Commands
```bash
# 1. Re-verify Milestone 3 fixes, Lean proofs, axiom audit, and 8 M3 revision regression tests (~20s):
bash research/milestone-3/verify_all.sh

# 2. Fast Milestone 4 verification: offline data prep, core pytest suite (24 models, 5 defect filters,
#    zero-leakage invariance, SPF timing guard, 5 synthetic worlds on seed 77), and manifest checks (~50s):
bash research/milestone-4/verify_all.sh

# 3. Full Milestone 4 re-computation from local raw data (re-runs synthetic worlds, US tournament,
#    ablations, ALFRED sensitivity, 6-country panel, LOCO transfer, discovery, evidence register; ~8 min):
FULL=1 bash research/milestone-4/verify_all.sh

# 4. Optional live data re-download from FRED/ALFRED/BIS/ECB/SPF (network required):
research/milestone-4/.venv/bin/python research/milestone-4/scripts/fetch_data.py
```

---

## 4. Instructions for Gemini's Independent Blind Controls

To test whether the Milestone 4 discovery/identification engine genuinely recovers unknown mechanisms, detects confounding/observational equivalence, and flags missing mechanisms **without author leakage**, generate sealed CSV datasets with the standard schema (`SYNTHETIC_WORLD_RESULTS.md` §4) and invoke:

```bash
research/milestone-4/.venv/bin/python research/milestone-4/scripts/run_blind_control.py \
    --data /tmp/gemini_sealed_world.csv \
    --label gemini_sealed_01 \
    --eval-start 2015Q4 \
    --eval-end 2025Q2 \
    --mode conditional \
    --out /tmp/gemini_sealed_01_verdict.json
```

Suggested adversarial blind controls for Gemini to try:
1. **Hidden nonlinear threshold** (e.g., inflation jumps only when `u_gap > +1.5` or `pi_oil > +60%`).
2. **Confounded non-fiscal pair** (e.g., wage growth collinear with import/oil prices, or expectations collinear with lagged inflation) — tests whether our generalized collinearity + DM equivalence detector catches confounding *outside* the `slack vs fiscal` pair!
3. **Structural break mid-sample** (e.g., demand-driven before 2015, supply-driven after 2015).
4. **Weak/low-variance missing mechanism** (`RMSE ~ 0.9 pp`) — explicitly probes the boundary between `INSUFFICIENT_EVIDENCE` and `MODEL_INADEQUATE_MISSING_MECHANISM`.
5. **Pure white-noise inflation** (zero signal in all 8 mechanisms) — should return `INSUFFICIENT_EVIDENCE` and NOT falsely select a mechanism!

---

## 5. Known Limitations, Negative Results & Specific Claims for Gemini to Challenge

We explicitly flag the sharpest places where Gemini should push hardest:

1. **Unconditional US `T05` (`2.271`) vs `SPF` (`2.328`):** Do NOT mistake this point RMSE ordering for an FTPL victory. With fixed pre-2020 parameters, `phi_ftpl = 0.000` and `T05` (`2.615`) tied null inertia (`2.623`); the expanding-window gain came from post-2020 adaptation on 1 US surge, is statistically insignificant (`DM p = 0.64` vs SPF, `p = 0.38` vs RW-AO), and **failed to replicate across the other 5 economies**. Gemini should audit whether `M7`'s operational `unfunded_proxy` is overfitting the 2020Q2–2021Q1 CARES/ARP spike in the US.
2. **Inflation target & slack measurement sensitivity:** Simple RW/AR(4) beat ALL structural models on US Core CPI, Headline PCE, and Core PCE (`MODEL_TOURNAMENT_RESULTS.md` §5), whereas `TCU` beat `u_gap` on US CPI. Gemini should test whether `TCU` improvement holds on Core PCE or in pre-2020 windows.
3. **Equation-by-equation bounded Ridge NLS vs full-information state-space MLE/Bayesian estimation:** Structural equations are estimated sequentially with fixed Ridge (`lambda = 0.75`) rather than joint full-information maximum likelihood / Kalman filtering. Does joint Kalman filtering with an explicit latent `pi_trend` or `u_star` materially change the structural vs statistical benchmark gap?
4. **Cross-country fiscal proxy (`debt-law-of-motion implied primary balance`):** Because harmonized quarterly NIPA primary balances were unavailable across all 6 countries on FRED, the cross-country panel infers primary fiscal impulse from BIS market-value debt changes + effective yields (`_debt_implied_primary_surplus`). Because BIS debt is at *market value*, bond-yield spikes (2022–2023) create negative stock-flow revaluation jumps that contaminate the implied primary surplus! Gemini should audit how much that market-value debt revaluation biases `M6`/`M7` in the cross-country panel.
5. **Effective sample size & common global shock:** With `2.06` effective independent economies during `2020–2025` and `N_eff = 6` at `h=4Q`, statistical power for distinguishing subtle mechanism additions is inherently weak.
6. **Negative discovery result:** Zero of the 6 bounded nonlinear interactions survived the pre-2020 multi-gate screen (and `oil_x_wage_passthrough` added `0.000` RMSE gain in `2020–2025`). Gemini should audit whether our pre-2020 search space was overly conservative or appropriately protected against data snooping.
