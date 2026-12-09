# Milestone 7 — Independent Review Handoff: "Epistemic Integrity"

**Independent Reviewer:** Claude  
**Frozen Engine Version:** `7.0.1-frozen` (preserving `7.0.0-frozen` dynamic oil results verbatim in `results/m7_dynamic_oil_results_v7_0_0.json`)  
**Git Discipline:** Local commits only (**NOT pushed** to GitHub without approval)  
**Preservation Guarantee:**
- Milestone 4 prospective forecast register (`0210958`) is byte-identical (`git diff 0210958 HEAD` empty on register files).
- Independent review directories (`research/reviews/milestone-4/`, `milestone-5/`, `milestone-6/`) are strictly untouched.
- Sealed Milestone 6 answer keys (`/Volumes/projects/formal_economics_m6_sealed`) were NEVER accessed.
- All historical Milestone 4–6 JSON outputs and protocols remain preserved unmodified.

---

## 1. Chronological Git Commit Trail

1. **`1fffcd3`** — Standalone Milestone 6 documentation corrections, claim withdrawals/qualifications (Känzig approximate replication & conventional vs HC1 F; fiscal hypothetical withdrawal; language manual qualification; M6 `v6.0.0→v6.1.0` crossover & sealed-validation erratum; vacuous Z3 & lag-bug errata), and agreed Milestones 7–10 long-term discovery roadmap (`ROADMAP.md`).
2. **`a135d83`** — Core Milestone 7 `v7.0.0-frozen` engine (`m7.epistemology`, `m7.identification`, `m7.estimation`, `m7.audit`, `m7.inadequacy`, `m7.experiments`, `m7.oil_dynamic`), 25 unit/adversarial tests, and **pre-registered** dynamic oil integration protocol (`m7_dynamic_oil_protocol_frozen.yaml`, `DYNAMIC_OIL_EXPERIMENT_PROTOCOL.md`) committed **prior** to evaluation.
3. **`HEAD`** — Preserved `v7.0.0` evaluation (`14/15`, honest `s10_omitted_path_detection` failure), single-line `diagnostics.py` Stage 6 engine fix (`v7.0.1`: `15/15` on identical frozen protocol & seeds, bit-identical across `PYTHONHASHSEED=0` & `42`), M6-vs-M7 fixed regression comparison, frozen 6-mode independent blind-validation CLI (`run_m7_blind_interface.py` + tests), `verify_all.sh`, and all 8 consolidated Milestone 7 reports.

---

## 2. Deliverables Index (`research/milestone-7/`)

| # | Deliverable | Focus |
|---|---|---|
| 1 | [MILESTONE_6_REVIEW_RESOLUTION.md](file:///Volumes/projects/formal_economics/research/milestone-7/MILESTONE_6_REVIEW_RESOLUTION.md) | Complete resolution register for every M6 finding (`M6-R01`–`M6-R14`) & unresolved M5 finding (`M5-R01`–`M5-R18`). |
| 2 | [SCIENTIFIC_WARRANT_ARCHITECTURE.md](file:///Volumes/projects/formal_economics/research/milestone-7/SCIENTIFIC_WARRANT_ARCHITECTURE.md) | Unified Charter T1–T8 schema, 10 non-linear dimensions, controlled verdict construction, JSON re-validation, Python vs Lean guarantee. |
| 3 | [ESTIMATION_AND_IDENTIFICATION_REPAIRS.md](file:///Volumes/projects/formal_economics/research/milestone-7/ESTIMATION_AND_IDENTIFICATION_REPAIRS.md) | `TimingSpec`, repaired OLS/IV2SLS/LIML/exact quadratic AR, SymPy graph-dependent certificates, FDR-controlled auditing & revisable history. |
| 4 | [ROBUST_EXPERIMENT_DESIGN.md](file:///Volumes/projects/formal_economics/research/milestone-7/ROBUST_EXPERIMENT_DESIGN.md) | Unbiased EIG (`0.000` on identical hypotheses), assumption-aware BOED, deduplicated/$N_{\text{eff}}$-tempered sequential updates, 5-stage nuisance-robust inadequacy. |
| 5 | [DYNAMIC_OIL_EXPERIMENT_PROTOCOL.md](file:///Volumes/projects/formal_economics/research/milestone-7/DYNAMIC_OIL_EXPERIMENT_PROTOCOL.md) | Frozen integration protocol committed before evaluation (`S01–S10` + empirical Känzig reference). |
| 6 | [DYNAMIC_OIL_EXPERIMENT_RESULTS.md](file:///Volumes/projects/formal_economics/research/milestone-7/DYNAMIC_OIL_EXPERIMENT_RESULTS.md) | Reproducible `v7.0.0` (`14/15`) & `v7.0.1` (`15/15`) results, candid analysis of `S01`/`S06`/`S10`, and qualified Känzig approximate replication. |
| 7 | [EPISTEMIC_INTEGRITY_VALIDATION.md](file:///Volumes/projects/formal_economics/research/milestone-7/EPISTEMIC_INTEGRITY_VALIDATION.md) | Adversarial warrant tests (`13/13`), M6-vs-M7 fixed regression comparison, calibration, and unresolved defects. |
| 8 | [MILESTONE_7_HANDOFF_FOR_REVIEW.md](file:///Volumes/projects/formal_economics/research/milestone-7/MILESTONE_7_HANDOFF_FOR_REVIEW.md) | This handoff, dependencies, reproduction commands, frozen blind CLI spec, and recommended independent tests. |
| + | [ROADMAP.md](file:///Volumes/projects/formal_economics/research/milestone-7/ROADMAP.md) | Agreed Milestones 7–10 long-term roadmap and compositional discovery primitives principle. |

---

## 3. Environment, Dependencies & Exact Reproduction Commands

Uses the existing project-local virtual environment `research/milestone-5/.venv/bin/python` (`Python 3.13.12`; `numpy 2.5.5`, `scipy 1.18.1`, `pandas 3.1.2`, `statsmodels 0.15.0`, `linearmodels 7.1`, `networkx 3.7`, `sympy 1.14.0`, `z3-solver 5.5.0.0`, `pytest 9.2.0`, `PyYAML 6.0.4`, `openpyxl 3.1.5`). Zero new external dependencies were required.

```bash
# Fast end-to-end verification (M7 27/27 pytest + M6 + M5 + M4 + 0210958 register integrity + untouched review dirs):
bash research/milestone-7/verify_all.sh

# Full regeneration + hash-seed bit-identity check (takes ~60s):
FULL=1 bash research/milestone-7/verify_all.sh
```

---

## 4. Frozen Independent Blind Reviewer Interface (`scripts/run_m7_blind_interface.py`)

Requires **zero** hidden ground truth and supports all 6 independent testing modes:

```bash
PY=research/milestone-5/.venv/bin/python
CLI=research/milestone-7/scripts/run_m7_blind_interface.py

# 1. Causal audit (certificate + timing + estimator + AR + FDR audit + dependency graph + ScientificVerdict)
PYTHONHASHSEED=0 $PY $CLI audit --data <obs.csv> --spec <audit_spec.json> --out <audit_out.json>

# 2. Standalone graph-dependent SymPy + NetworkX + Z3 identification certificate
PYTHONHASHSEED=0 $PY $CLI certificate --spec <cert_spec.json> [--data <obs.csv>] --out <cert_out.json>

# 3. Unbiased assumption-aware Bayesian experimental design
PYTHONHASHSEED=0 $PY $CLI design --spec <design_spec.json> [--data <obs.csv>] --out <design_out.json>

# 4. Repaired sequential evidence updating (deduplication, N_eff, assumption mixture, inadequacy, verdict)
PYTHONHASHSEED=0 $PY $CLI update --new-data <exp.csv> --spec <design_spec.json> --experiment-id <OPT_k> [--prior-report <prev.json>] --out <upd_out.json>

# 5. Standalone nuisance-robust model inadequacy diagnosis
PYTHONHASHSEED=0 $PY $CLI inadequacy --data <obs.csv> --spec <inad_spec.json> --out <inad_out.json>

# 6. Strict JSON warrant enforcement & tamper detection (exits 0 if valid, 2 if WarrantViolationError)
PYTHONHASHSEED=0 $PY $CLI warrant-check --verdict-json <verdict.json> --out <check_out.json>
```

---

## 5. Recommended Independent Blind Tests for Claude (Fresh Sealed Suite)

1. **Adversarial Warrant & JSON Forgery Fuzzing:** Feed tampered/forged verdict JSONs to `warrant-check` and test promotion attacks across every `ClaimType` and `VerdictStatus`.
2. **Graph-Pair Certificate Discrimination:** Supply pairs of graphs differing by a single edge (direct $Z \to Y$, latent $U \to (Z, Y)$, M-bias collider, length-12 backdoor, simultaneous feedback $X \leftrightarrow Y$ with/without shifter) and verify `symbolic_algebraic_check` and `graph_hash` distinguish every pair.
3. **Timing & Estimator Stress Suite:** Contemporaneous backdoor, explicitly lagged confounders, post-treatment/mediator/collider traps, unsupported time-varying treatment-confounder feedback, heavy-tailed/heteroskedastic/autocorrelated errors, weak IVs ($F \in [2, 15]$), classical measurement error, and simultaneous feedback.
4. **Assumption-Failure Experiment Design & Sequential Learning:** Fresh worlds with contaminated IVs, intervention spillovers, AR(0.9) rows, duplicate CSV delivery, and miscalibrated priors on `prior_prob_holds` (testing sensitivity when the user overestimates `prior_prob_holds`!).
5. **Nuisance vs. Omitted-Mechanism Discrimination:** Fresh worlds mixing noise-scale shifts, Student-$t_3$ innovations, AR(0.85) dependence, 2020-type variance breaks, mild omitted causal paths, and nonlinear functional forms.
6. **Dynamic Oil Blind Worlds:** Simulated dynamic SVAR/state-space worlds with proxy demand-info contamination and regime breaks.
