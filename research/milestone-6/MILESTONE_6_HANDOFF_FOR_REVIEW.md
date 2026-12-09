# Milestone 6 — Independent Review Handoff: "The Economic Hypothesis and Experiment Engine"

> [!NOTE]
> **Post-Review Status (`f55e953`):** Claude's independent review returned verdict **REVISE** (`research/reviews/milestone-6/MILESTONE_6_INDEPENDENT_REVIEW.md`). All historical Milestone 6 artifacts and commits remain preserved unmodified. Documentation corrections and withdrawals have been recorded across the Milestone 6 reports, and substantive architectural/statistical repairs are implemented in Milestone 7 (`research/milestone-7/`).

**Independent Reviewer:** Claude  
**Frozen Engine Version:** `6.1.0-frozen` (preserving `6.0.0-frozen` unmodified)  
**Git Status:** Local commits only (**NOT pushed** to GitHub without approval)  
**Preserved Historical Artifacts (Byte-Identical):**
- Milestone 4 prospective forecast register (`0210958`, SHA-256 `f5913c51b958729f...`)
- Milestone 4 & Milestone 5 independent review folders (`research/reviews/milestone-4/`, `research/reviews/milestone-5/`)
- All 9 Milestone 5 result JSONs and exposed blind suites (treated strictly as regression/diagnostic material, never independent validation)

---

## 1. Chronological Git Commit Trail

1. **`9503e31`** — Standalone Milestone 5 review corrections: 18-item resolution register ([MILESTONE_5_REVIEW_RESOLUTION.md](file:///Volumes/projects/formal_economics/research/milestone-6/MILESTONE_5_REVIEW_RESOLUTION.md)), withdrawn/qualified claims across all 8 Milestone 5 reports (restoring original `v5.0.0` scoring `6/11` alongside `8/11` and recording the `4/11` sealed blind failure), and all 5 operational fixes to the prospective forecast scorer (`scorer.py`, `score_prospective_cli.py`, + 5 regression tests).
2. **`4fb3f4c`** — Milestone 6 `v6.0.0-frozen`: assumption epistemology, AND/OR dependency graph, substantive clause-by-clause identification certificates, repaired symbolic-Jacobian structural compiler (`S1/S2/V3/V5`), assumption-testing engine, TOST causal verdicts, competing-hypothesis SCMs + semantic estimand comparator (`P1–P5`), BOED experiment designer, frozen blind-validation CLI (`run_m6_blind_interface.py`), and pre-registered synthetic evaluation protocol committed **before** evaluation.
3. **`4325f77`** — Milestone 6 `v6.1.0-frozen`: preserved `v6.0.0` results (`11/16`, `m6_synthetic_evaluation_results_v6_0_0.json`) unmodified; enabled `debiased=True` in `IV2SLS`, diagnostic prior under observational misspecification, and synthetic generator bug fixes on brand-new **disjoint seeds** (`6101..6115`, `7101..7112`) with **identical** 16 pre-registered criteria committed **before** evaluation.
4. **`c3b54be`** — Saved `v6.1.0` synthetic results (`14/16`) and committed pre-registered Känzig (2021 AER) oil-shock empirical discrimination protocol (`oil_case_protocol_frozen.yaml`) + verbatim CC BY 4.0 Känzig datasets **before** estimation.
5. **`HEAD`** — Final oil-shock empirical results (Proxy-SVAR(12) + unconstrained LP-IV + quarterly Hansen $J$ overid + BOED oil ranking), oil language disambiguation, deferred fiscal experiment-design exercise, full test suite, `verify_all.sh`, and all 8 consolidated Milestone 6 reports.

---

## 2. Consolidated Deliverables Index (`research/milestone-6/`)

| # | Deliverable | Summary |
|---|---|---|
| 1 | [MILESTONE_5_REVIEW_RESOLUTION.md](file:///Volumes/projects/formal_economics/research/milestone-6/MILESTONE_5_REVIEW_RESOLUTION.md) | Complete 18-item review-resolution register (`M5-R01`–`M5-R18`), corrections, regression tests, and remaining limitations. |
| 2 | [ASSUMPTION_AUDIT_AND_CERTIFICATES.md](file:///Volumes/projects/formal_economics/research/milestone-6/ASSUMPTION_AUDIT_AND_CERTIFICATES.md) | 10-category / 10-status epistemology, AND/OR dependency graph, clause-by-clause substantive certificates (14 negative tests), repaired S1/S2/V5 compiler, assumption-testing engine, and TOST verdicts. |
| 3 | [HYPOTHESIS_AND_EXPERIMENT_ENGINE.md](file:///Volumes/projects/formal_economics/research/milestone-6/HYPOTHESIS_AND_EXPERIMENT_ENGINE.md) | Semantic estimands (`P1–P5` 5/5), executable linear-Gaussian SCMs, composite multi-mechanism hypotheses, BOED EIG experiment designer, feasibility separation, and out-of-library misspecification detection. |
| 4 | [EXPERIMENTAL_PROTOCOL.md](file:///Volumes/projects/formal_economics/research/milestone-6/EXPERIMENTAL_PROTOCOL.md) | Frozen evaluation design, acceptance criteria, cluster-bootstrap & Wilson statistics, and synthetic environments A–G. |
| 5 | [SYNTHETIC_EXPERIMENT_DESIGN_RESULTS.md](file:///Volumes/projects/formal_economics/research/milestone-6/SYNTHETIC_EXPERIMENT_DESIGN_RESULTS.md) | Preserved `v6.0.0` (`11/16`) & disjoint-seed `v6.1.0` (`14/16`) results, BOED (`0.890` bits = Oracle) vs Heuristic (`0.727`), Random (`0.383`), More Obs (`0.073`), and transparent analysis of the 2 shortfalls (`A3` TOST power `60%`, `C2` `1/30` placebo hit). |
| 6 | [OIL_SHOCK_IDENTIFICATION_AND_REPLICATION.md](file:///Volumes/projects/formal_economics/research/milestone-6/OIL_SHOCK_IDENTIFICATION_AND_REPLICATION.md) | Official Känzig (2021 AER) CC BY 4.0 data provenance, formal identification audit, exact Proxy-SVAR(12) reproduction (CPI `+0.41%`, US IP `-0.51%` at `h=12M`), contrast with unconstrained LP-IV (`INSUFFICIENT_PRECISION` on IP), quarterly Hansen $J$ audit vs M5, and BOED oil ranking. |
| 7 | [ECONOMIC_DISAGREEMENT_AND_DISCRIMINATION.md](file:///Volumes/projects/formal_economics/research/milestone-6/ECONOMIC_DISAGREEMENT_AND_DISCRIMINATION.md) | 8 non-interchangeable formal readings of *"Rising oil prices caused inflation"* (`0/28` interchangeable) and the deferred fiscal BOED design exercise (`HYPOTHETICAL_ONLY_NO_FEASIBLE_EXPERIMENT`). |
| 8 | [MILESTONE_6_HANDOFF_FOR_REVIEW.md](file:///Volumes/projects/formal_economics/research/milestone-6/MILESTONE_6_HANDOFF_FOR_REVIEW.md) | This handoff, reproduction commands, frozen blind CLI, limitations, and proposed independent reviewer experiments. |

---

## 3. Exact Offline Reproduction Commands (Repository Root)

Environment: `research/milestone-5/.venv/bin/python` (`Python 3.13.12`; pinned dependencies in [requirements-lock.txt](file:///Volumes/projects/formal_economics/research/milestone-6/requirements-lock.txt)).

```bash
# 1. Fast full verification (~15s): all M6 tests, all M5 tests (incl. 5 prospective scorer fixes),
#    all M4 tests, immutable 0210958 register integrity, and artifact existence checks:
bash research/milestone-6/verify_all.sh

# 2. Full offline re-execution of ALL Milestone 6 experiments (~25s, zero network needed):
FULL=1 bash research/milestone-6/verify_all.sh
```

---

## 4. Frozen Independent Blind-Validation Interface for Claude (§14)

The reviewer does **not** need to disclose hidden ground truth; all option IDs can be completely neutral (`OPT_1`, `OPT_2`, ...), and fresh answer keys should remain outside the public repository until evaluation completes.

Executable CLI: [run_m6_blind_interface.py](file:///Volumes/projects/formal_economics/research/milestone-6/scripts/run_m6_blind_interface.py)

```bash
PY=research/milestone-5/.venv/bin/python
CLI=research/milestone-6/scripts/run_m6_blind_interface.py

# Mode 1: Assumption Audit + Substantive Certificate + TOST Causal Verdict
MPLCONFIGDIR=/tmp/mpl-cache $PY $CLI audit \
    --data /path/to/sealed_world.csv \
    --spec /path/to/world_audit_spec.json \
    --out /tmp/blind_audit_verdict.json

# Mode 2: Competing Hypotheses + BOED Discriminating Experiment Ranking
MPLCONFIGDIR=/tmp/mpl-cache $PY $CLI design \
    --data /path/to/sealed_obs.csv \
    --spec /path/to/world_design_spec.json \
    --out /tmp/blind_design_report.json

# Mode 3: Sequential Evidence Delivery & Out-of-Library Misspecification Check
MPLCONFIGDIR=/tmp/mpl-cache $PY $CLI update \
    --new-data /path/to/sealed_evidence_for_chosen_opt.csv \
    --spec /path/to/world_design_spec.json \
    --prior-report /tmp/blind_design_report.json \
    --experiment-id OPT_3 \
    --out /tmp/blind_update_report.json
```

---

## 5. Known Limitations & Proposed Independent Reviewer Experiments

### Known Limitations (Reported Transparently)
1. **Developer-authored synthetic suite is NOT independent validation:** Milestone 6's `14/16` (`v6.1.0`) and `11/16` (`v6.0.0`) results await Claude's fresh sealed blind validation.
2. **Linear-Gaussian SCM scope in BOED (`designer.py`):** Exact closed-form moments and marginal likelihoods assume linear-Gaussian structural equations. Strongly nonlinear, threshold, regime-switching, or heavy-tailed worlds may degrade BOED EIG accuracy or trigger false out-of-library GoF alarms!
3. **TOST finite-sample power (`A3`: `60%`):** Requiring both Wald 90% CI and bounded 90% Anderson–Rubin set inside tight $\pm 0.15\text{ SD}$ bounds is conservative at moderate $N$ (erring toward `INSUFFICIENT_PRECISION`, never false zero/nonzero promotion).
4. **Unobserved exclusion violations without auxiliary evidence (`C1`/`C2`):** Fundamentally undetectable from observational data alone; the engine preserves `UNTESTABLE_WITH_AVAILABLE_EVIDENCE` and reports sensitivity bounds rather than pretending to detect them.
5. **Single-variable/static time-series alignment in blind CLI `design`/`update`:** Multi-horizon dynamic impulse-response discrimination (e.g., VAR vs LP-IV) is handled in `m6.empirical` rather than the static cross-sectional `LinearGaussianSCM` CLI.

### Proposed Fresh Independent Experiments for Claude
1. **Fresh sealed assumption-audit suite (non-Gaussian, nonlinear, and subtle violations):** Test false closed-backdoors, subtle overidentification violations ($|\gamma| \approx 0.25$), partially compliant interventions *without* supplying an `assignment_col` (testing the pre-treatment severing check directly!), weak instruments ($F \in [3, 8]$), and small true non-zero effects ($\beta \in [0.05, 0.12]$) to verify false-refutation stays $\le 5\%$ and strict false ID drops sharply from M5's `60.5%`.
2. **Fresh sealed sequential experiment-design tournament:** Supply unfamiliar 3–4 hypothesis worlds with neutral `OPT_1..OPT_5` menus (including hidden proxy traps, weakly separated menus, multi-mechanism composites, and absent-true-mechanism worlds), deliver evidence sequentially for BOED's top pick, and score actual IG vs Random/Heuristic/More-Obs plus world-specificity (`S4`, `S5`).
3. **Adversarial stress-test of `build_identification_certificate()` & `structural_compiler.py`:** Attempt novel collider topologies, M-bias graphs, long backdoor chains, contradictory custom institutional rules, nonlinear/unstable dynamic equations, and pole-folding identities.
4. **Independent audit of Känzig (2021) Proxy-SVAR(12) vs LP-IV reproduction:** Verify exact numbers against `VARdata.xlsx` and `oilSupplyNewsShocks_2017M12.xlsx` / `2025M12.xlsx`, test alternative lag lengths ($p \in \{6, 12, 24\}$), and check sensitivity to dropping 2020Q1–Q2.
