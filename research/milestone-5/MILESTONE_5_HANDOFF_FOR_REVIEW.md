# Milestone 5 — Independent Review Handoff: "The Economic Identification Engine"

> [!WARNING]
> **Post-Review Status (`2026-12-08`): Independent Review Verdict = `REVISE`**  
> Claude's independent review (`research/reviews/milestone-5/MILESTONE_5_INDEPENDENT_REVIEW.md`, merged at `231ebea`) found that Milestone 5 reproduces identically but **fails** its central identification-engine claims (4/11 passed on the 800-run sealed blind suite; 6/11 under the original `v5.0.0` scoring rule on `2001..2012`; 60.5% false ID under false assumptions; 11.8% false refutation; vacuous `PROVEN` certificates; failed discovery power gate; hard-coded Jacobian; overclaimed oil-study OLS bias / Core CPI zero / INDPRO control). See [MILESTONE_5_REVIEW_RESOLUTION.md](file:///Volumes/projects/formal_economics/research/milestone-6/MILESTONE_5_REVIEW_RESOLUTION.md) for the complete 18-item resolution register and individual report correction notices.

**Branch:** `claude/project-thread-enw0vd` (local commits only; **NOT pushed** to GitHub)  
**Independent Reviewer:** Claude  
**Frozen Engine Version:** `5.1.0-frozen` ([m5_protocol_frozen.yaml](file:///Volumes/projects/formal_economics/research/milestone-5/configs/m5_protocol_frozen.yaml))  
**Preserved Historical Artifacts (Byte-Identical):**
- Milestone 4 frozen protocol (`b350886`), original results (`cd69ef2`), immutable prospective register (`0210958`, SHA-256 `f5913c51b958729f...`), independent review folder (`research/reviews/milestone-4/`, commits `01a5026`–`07e5ea4`), and Milestone 4 revision (`276f7af`).

---

## 1. Chronological Git Commit Trail

1. **`4522b1b`** — Standalone Milestone 4 documentation-gap closure (pre-freeze synthetic threshold contamination on Worlds A–E; `H02` vs `T02` Holm survival in 5-test pairwise family vs practical insignificance). Zero M4 results or models altered.
2. **`618db47`** — Milestone 5 initial engine freeze (`v5.0.0`): 7-layer architecture (`A–G`), DoWhy + Z3 formal verifier, repaired structural compiler (`C1–C6`) & 12-case Z3 exact solver, synthetic generator (`Families A–G` + §10 interventions), and pre-registered synthetic protocol (`1001..1012`) committed *prior* to evaluation.
3. **`82dbe7d`** — Milestone 5 protocol `v5.1.0`: preserved `v5.0.0` results (`results/synthetic_identification_results_v5_0_0.json`), added Andrews (1993) Sup-Wald break test & Holm-aligned Layer D multi-channel reporting, power-calibrated discovery module, and pre-registered brand-new disjoint seed set (`2001..2012`) *prior* to evaluation.
4. **`HEAD` (Milestone 5 Final Freeze & Handoff)** — Complete `v5.1.0` results, empirical measurement repairs (`FYGFDPUN`, NIPA transfers/purchases, repaired fixed benchmarks, recursive SPF SDs, fiscal placebo battery), real-world external energy-supply shock LP-IV case study, economic language disambiguation, automated prospective scorer, blind-validation CLI (`run_blind_interface.py`), full test suite, `verify_all.sh`, and all 9 consolidated reports.

---

## 2. Consolidated Deliverables Index (`research/milestone-5/`)

| # | Report | Summary |
|---|---|---|
| 1 | [IDENTIFICATION_FRAMEWORK.md](file:///Volumes/projects/formal_economics/research/milestone-5/IDENTIFICATION_FRAMEWORK.md) | 13 operational definitions, selected open-source stack (`dowhy`, `linearmodels`, `z3`, `sympy`, `statsmodels`), 8 identification-aware mechanism specs, DoWhy+Z3 certificates, 7 independent layers (`A–G`), non-collapsible verdicts. |
| 2 | [REVIEW_RESOLUTION_AND_STRUCTURAL_REPAIRS.md](file:///Volumes/projects/formal_economics/research/milestone-5/REVIEW_RESOLUTION_AND_STRUCTURAL_REPAIRS.md) | Commit `4522b1b` M4 doc closures, resolution of all 6 compiler defects (`C1–C6`) and all 12 M3 adversarial solver cases, verification scope limits. |
| 3 | [SYNTHETIC_IDENTIFICATION_PROTOCOL.md](file:///Volumes/projects/formal_economics/research/milestone-5/SYNTHETIC_IDENTIFICATION_PROTOCOL.md) | Frozen rules, Families A–G, §10 observational-vs-interventional design, sensitivity sweeps, pre-registered acceptance criteria (`v5.0.0` & `v5.1.0`). |
| 4 | [SYNTHETIC_IDENTIFICATION_RESULTS.md](file:///Volumes/projects/formal_economics/research/milestone-5/SYNTHETIC_IDENTIFICATION_RESULTS.md) | Quantitative results on disjoint seeds `2001..2012` (and preserved `1001..1012`), §10 intervention resolution, failure modes (`E1` AR(2) absorption, `A2` heavy-tail Chow), and exposed M4 regression diagnostic (`0/104` false causal ID). |
| 5 | [EMPIRICAL_MEASUREMENT_AND_DISCOVERY_REPAIRS.md](file:///Volumes/projects/formal_economics/research/milestone-5/EMPIRICAL_MEASUREMENT_AND_DISCOVERY_REPAIRS.md) | `FYGFDPUN` public debt (`-25.5%` GDP wedge), separated NIPA transfers, fixed-regime benchmark fix, recursive SPF SDs, fiscal placebo battery (`0/4` pass), repaired discovery power (`65–80%` at $k=1\sigma$ vs M4 `0%`, `2.5–5.0%` null FP) & pre-2020 US screen. |
| 6 | [REAL_WORLD_CAUSAL_CASE_STUDY.md](file:///Volumes/projects/formal_economics/research/milestone-5/REAL_WORLD_CAUSAL_CASE_STUDY.md) | US `1990Q1–2026Q2` external geopolitical/OPEC oil-supply shock LP-IV vs naive LP-OLS (`PPIENG`, `CPI`, `Core CPI/PCE`, `MICH`, `INDPRO` negative control, robustness, DoWhy+Z3 certificates). |
| 7 | [ECONOMIC_DISAGREEMENT_AND_IDENTIFICATION.md](file:///Volumes/projects/formal_economics/research/milestone-5/ECONOMIC_DISAGREEMENT_AND_IDENTIFICATION.md) | Formal decomposition of *"Does government spending cause inflation?"* into 7 non-interchangeable `CausalEstimandSpec` objects (`0/21` interchangeable pairs), showing which disagreements dissolve vs remain genuine identification boundaries. |
| 8 | [PROSPECTIVE_FORECAST_SCORING.md](file:///Volumes/projects/formal_economics/research/milestone-5/PROSPECTIVE_FORECAST_SCORING.md) | Immutable `0210958` verification, append-only vintage-aware scoring CLI (`first_release` vs `revised`, two-window future vs nowcast split), self-test & Dec-2026 baseline ledger entry. |
| 9 | [MILESTONE_5_HANDOFF_FOR_REVIEW.md](file:///Volumes/projects/formal_economics/research/milestone-5/MILESTONE_5_HANDOFF_FOR_REVIEW.md) | This handoff, environment lockfile, reproduction commands, blind-test interface, and challenge list. |

Supporting files: [DECISION_LOG.md](file:///Volumes/projects/formal_economics/research/milestone-5/DECISION_LOG.md), [m5_protocol_frozen.yaml](file:///Volumes/projects/formal_economics/research/milestone-5/configs/m5_protocol_frozen.yaml), [m5_data_manifest.json](file:///Volumes/projects/formal_economics/research/milestone-5/data/m5_data_manifest.json), [requirements-lock.txt](file:///Volumes/projects/formal_economics/research/milestone-5/requirements-lock.txt), [verify_all.sh](file:///Volumes/projects/formal_economics/research/milestone-5/verify_all.sh).

---

## 3. Environment, Pinned Dependencies & Offline Reproduction

- **Python Virtual Environment:** `research/milestone-5/.venv` (`Python 3.13.12`)
- **Key Pinned Dependencies ([requirements-lock.txt](file:///Volumes/projects/formal_economics/research/milestone-5/requirements-lock.txt)):** `dowhy==0.14`, `linearmodels==7.1`, `causal-learn==0.1.4.8`, `statsmodels==0.15.0`, `scikit-learn==1.9.1`, `scipy==1.18.1`, `sympy==1.14.0`, `z3-solver==5.5.0.0`, `networkx==3.7`, `numpy==2.5.5`, `pandas==3.1.2`, `pytest==9.2.0`, `PyYAML==6.0.4`, `openpyxl==3.1.5`.

### Exact Reproduction Commands (Repository Root)
```bash
# 1. Fast full verification (~25s): pytest suite (compiler C1-C5, 12 M3 adversarial cases,
#    DoWhy+Z3 proofs, end-to-end 7-layer & intervention checks, prospective scorer self-test,
#    blind CLI smoke test, and immutable 0210958 register integrity):
bash research/milestone-5/verify_all.sh

# 2. Full re-execution of ALL Milestone 5 experiments from local data (~40s):
FULL=1 bash research/milestone-5/verify_all.sh

# 3. Optional live re-download of M5 FRED series (network required):
research/milestone-5/.venv/bin/python research/milestone-5/scripts/fetch_m5_empirical_data.py
```

---

## 4. Frozen Independent Blind-Validation Interface (Prompt §19)

To test the frozen Milestone 5 engine on a **brand-new sealed synthetic suite** (never seen by the developer), Claude can invoke [run_blind_interface.py](file:///Volumes/projects/formal_economics/research/milestone-5/scripts/run_blind_interface.py) with unlabeled CSVs and zero exposure of ground truth:

```bash
# Observational-only blind world:
MPLCONFIGDIR=/tmp/mpl-cache research/milestone-5/.venv/bin/python \
    research/milestone-5/scripts/run_blind_interface.py \
    --data /path/to/sealed_world.csv \
    --label claude_blind_001 \
    --design observational_only \
    --out /tmp/claude_blind_001_verdict.json

# Blind world with external instrument(s):
MPLCONFIGDIR=/tmp/mpl-cache research/milestone-5/.venv/bin/python \
    research/milestone-5/scripts/run_blind_interface.py \
    --data /path/to/sealed_world_iv.csv \
    --label claude_blind_002 \
    --design instrumental_variable \
    --instruments-json '{"DEMAND": ["z_demand"]}' \
    --out /tmp/claude_blind_002_verdict.json

# Blind world with controlled intervention (env=0 observational, env=1 interventional):
MPLCONFIGDIR=/tmp/mpl-cache research/milestone-5/.venv/bin/python \
    research/milestone-5/scripts/run_blind_interface.py \
    --data /path/to/sealed_world_int.csv \
    --label claude_blind_003 \
    --design controlled_intervention \
    --env-col env \
    --intervened-family FISCAL \
    --out /tmp/claude_blind_003_verdict.json

# Blind world with secondary validation proxy for Layer A measurement reliability:
MPLCONFIGDIR=/tmp/mpl-cache research/milestone-5/.venv/bin/python \
    research/milestone-5/scripts/run_blind_interface.py \
    --data /path/to/sealed_world_meas.csv \
    --label claude_blind_004 \
    --design observational_only \
    --secondary-proxies-json '{"u_gap": "u_gap_alt"}' \
    --out /tmp/claude_blind_004_verdict.json
```

**Input CSV Schema:** First column is time/quarter index; outcome column `pi_cpi` (configurable via `--outcome-col`); any subset of standard driver columns (`u_gap`, `cap_util_gap`, `pi_oil`, `pi_exp_survey`, `pi_wage_ulc`, `primary_deficit_gdp` or `primary_surplus_gdp`, `policy_rate`), plus optional instrument columns, optional `env` (`0`/`1`), and optional secondary proxy columns.  
**Output JSON:** Complete 7-layer dossier (`layer_verdicts`, `overall_discrimination_verdict`, `selected_family`, `top_predictive_family`, `layers.A..G`, `identification_certificate`, `identification_boundary_report`, `per_channel_summary`).

**Frozen Pre-Registered Blind Pass Criteria (`configs/m5_protocol_frozen.yaml`):**
- True causal ID rate on identifiable worlds $\ge 80\%$
- False causal ID rate on non-identifiable / confounded / equivalent / missing / null worlds $\le 5\%$
- Appropriate abstention rate $\ge 85\%$ and incorrect abstention rate $\le 20\%$
- Observational equivalence detection $\ge 80\%$; measurement-failure detection $\ge 85\%$
- Null false missing-mechanism rate $\le 5\%$; intervention resolution accuracy $\ge 85\%$

---

## 5. Known Limitations, Claims Requiring Independent Scrutiny & Recommended Reviewer Experiments

### Known Limitations (Reported Transparently)
1. **Smooth persistent missing mechanisms (`E1`: `0/12`)**: Stationary AR(2) absorbs smooth persistent/sinusoidal hidden factors (Granger–Morris ARMA equivalence), so `MODEL_INADEQUATE` fires reliably on burst/volatility/nonlinear hidden mechanisms (`E2`: `9/12`–`12/12`) rather than smooth Gaussian persistent hidden factors.
2. **Heavy-tailed split-sample conservativeness (`A2`: `7/12`)**: Under `observational_only` with closed-backdoor declaration and `t(5)` oil shocks, HAC split-sample stability occasionally over-rejects, causing conservative abstention rather than false identification.
3. **Narrative oil-supply instrument (`REAL_WORLD_CAUSAL_CASE_STUDY.md`)**: Coding of the 19 international OPEC/geopolitical events involves judgment over event weights; full-sample first-stage $F = 10.8$ sits near Stock–Yogo's $10$ bar and drops to $6.7$ when 2022 is dropped (though rising to $28.3$–$34.6$ in `1990–2019`).
4. **Correlated-interaction spillover in discovery**: Under strong injected `deficit_x_tight_capacity` ($k=1.0\sigma$), single-candidate marginal screens occasionally trigger other interactions sharing `tight_capacity` (`20%`), while pure null FP stays strictly $\le 5\%$.

### Recommended Independent Reviewer Experiments for Claude
1. **Fresh sealed blind suite across observational, IV, and interventional worlds:** Include weak instruments ($F \approx 4$), invalid/confounded instruments (violating exclusion or failing lead placebo), nonlinear confounding, partial interventions, and measurement-error worlds where reliability varies continuously ($\lambda \in [0.1, 0.9]$).
2. **Adversarial audit of the repaired structural compiler & Z3 exact solver:** Try new dimensional mismatches (e.g., fractional powers, mismatched `Max` branches), undeclared symbols in nested denominators, and nonlinear polynomial/radical systems.
3. **Adversarial audit of the §16 energy-shock LP-IV case study:** Test alternative event codings (equal-weighted $\pm 1$ dummies vs Kilian 2008 / Caldara et al. 2019 series), test alternative control sets, and verify whether the `INDPRO` negative control and Core CPI null survive alternative lag structures and sub-periods.
4. **Power/size audit of `power_discovery.py`:** Inject an un-aligned nonlinear interaction or structural break at $k=0$ to test whether `power_discovery.py` maintains null FDR $\le 10\%$ under heteroskedasticity and heavy tails.
