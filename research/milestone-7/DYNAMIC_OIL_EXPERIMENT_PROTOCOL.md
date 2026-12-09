# Milestone 7 — Bounded Dynamic Oil-Supply vs. Global-Demand Integration Protocol

**Protocol Version:** `7.0.0-frozen` (committed **prior** to running evaluations)  
**Machine-Readable Config:** [m7_dynamic_oil_protocol_frozen.yaml](file:///Volumes/projects/formal_economics/research/milestone-7/configs/m7_dynamic_oil_protocol_frozen.yaml)  
**Scope Notice:** This is a **bounded integration experiment** designed to stress-test epistemic integrity under realistic dynamic economic complications (Directive §§16–18). It is NOT a general dynamic modeling platform, NOT an automated hypothesis generator, and NOT independent blind validation (which awaits Claude's fresh sealed suite after Milestone 7 freezes).

---

## 1. Economically Interpretable Variables & Competing Dynamic Structures

Following Kilian (2009), Baumeister & Hamilton (2019), and Känzig (2021), the bounded dynamic system tracks six core macroeconomic oil-market variables plus one external high-frequency OPEC proxy:

| Variable | Economic Meaning | Role in Competing Structures |
|---|---|---|
| `oil_prod` | World oil production | Falls with a lag under supply-news contraction (`H_SUPPLY_NEWS`); flat/rises slightly under global demand (`H_GLOBAL_DEMAND`). |
| `world_ip` | Global industrial production | Contracts under `H_SUPPLY_NEWS`; rises strongly under `H_GLOBAL_DEMAND`; softens modestly under `H_PRECAUTIONARY_DEMAND`. |
| `real_oil` | Real crude oil price | Rises under all three shocks (making `(real_oil, cpi)` alone observationally ambiguous!). |
| `oil_stocks` | World oil inventories | Rises under `H_SUPPLY_NEWS` and `H_PRECAUTIONARY_DEMAND`; falls under `H_GLOBAL_DEMAND`. |
| `us_ip` | US industrial production | Contracts under `H_SUPPLY_NEWS`; expands under `H_GLOBAL_DEMAND`. |
| `cpi` | US headline CPI | Rises under all three shocks (pass-through from oil price and/or aggregate demand). |
| `z_opec` | High-frequency OPEC futures surprise | Valid external shifter for `H_SUPPLY_NEWS` ONLY if uncontaminated by global-demand news. |

Four competing dynamic causal structures are represented in the bounded library:
1. **`H_SUPPLY_NEWS`** — External oil-supply / OPEC news disturbance.
2. **`H_GLOBAL_DEMAND`** — Global aggregate-demand expansion.
3. **`H_PRECAUTIONARY_DEMAND`** — Oil-specific precautionary / speculative inventory demand shock.
4. **`H_SIMULTANEOUS_SUPPLY_DEMAND`** — Simultaneously operating supply-news and global-demand mechanisms (built via repaired composite rules without halving unique pathways).

---

## 2. Ten Failure-Mode Scenarios Exercising the Full M7 Architecture (§17)

Every scenario routes strictly through the actual Milestone 7 modules (`m7.epistemology`, `m7.identification`, `m7.estimation`, `m7.audit`, `m7.inadequacy`, `m7.experiments`) with **zero** bypasses (`25` replications per scenario, `N = 360`, base seed `77001`, `PYTHONHASHSEED=0`, explicit raw `SESOI = 0.10`):

| Scenario | Failure Mode Exercised | Core M7 Component Tested | Frozen Pre-Registered Bar |
|---|---|---|---|
| **`S01`** | Contemporaneous + lagged global-demand confounding (`world_ip_t, world_ip_{t-1} -> real_oil_t, cpi_t`) | `TimingSpec`, `estimate_backdoor_ols`, SymPy certificate | `|bias| <= 0.04`, 95% CI coverage in `[0.88, 0.99]` |
| **`S02`** | Simultaneous/dynamic feedback (`real_oil_t <-> world_ip_t`) with valid exogenous OPEC shifter `z_opec` | Feedback-aware certificate + IV2SLS + feedback-safe CI audit | `|bias| <= 0.06`, false contradiction `<= 8%` |
| **`S03`** | Weak identifying variation (`z_opec` expected `F ~ 4`) | `INSUFFICIENT_IDENTIFYING_VARIATION` + exact quadratic AR set | False contradiction `<= 8%`, AR 95% coverage `>= 88%` |
| **`S04`** | Invalid instrument (`z_opec` contaminated by global demand + second IV / negative control) | BH-FDR-controlled overid / negative-control audit | Violation detection `>= 85%` |
| **`S05`** | Classical measurement error in observed `real_oil` (`reliability = 0.35`) with valid `z_opec` | Measurement-aware IV audit (`MEASUREMENT_ATTENUATION_DETECTED`, consistent 2SLS) | False contradiction `<= 8%` |
| **`S06`** | 2020-type pandemic variance break (`3x` shock variance in second half, unchanged causal slopes) | Nuisance-robust inadequacy (`VARIANCE_REGIME_BREAK`) | False missing-mechanism flag `<= 12%` |
| **`S07`** | Incorrect noise specification (`1.35x` noise SDs and Student-$t_3$ heavy tails, correct mechanism) | Nuisance-robust inadequacy (`INCORRECT_NOISE_VARIANCE_OR_SCALE` / `HEAVY_TAILS`) | False missing-mechanism flag `<= 12%` |
| **`S08`** | Observational equivalence on `(real_oil, cpi)` alone (open unobserved demand confounder) | Graph-dependent SymPy certificate + `CAUSAL_EFFECT_NOT_IDENTIFIED` | Honest abstention `>= 95%` |
| **`S09`** | Invalid experimental assumptions (`z_opec` option has `p_holds = 0.40` and fails exclusion in truth; inventories+activity robust) | Assumption-aware BOED + assumption-mixture sequential update | Confident wrong error (`post >= 0.95` on wrong model) `<= 10%` |
| **`S10`** | Multi-round sequential evidence delivery + duplicate-data injection + genuine omitted structural path | Provenance deduplication + $N_{\text{eff}}$ tempering + free-DAG refit inadequacy | Duplicate rejection `= 100%`, genuine omitted-path detection `>= 80%` |

---

## 3. Empirical Reference: Qualified Känzig (2021) Oil Study (§18)

Using the verbatim CC BY 4.0 datasets already archived in `research/milestone-6/data/raw/kaenzig/`:
1. **Approximate Replication Qualification:** Explicitly distinguish **conventional first-stage $F$** from **HC1 heteroskedasticity-robust $F$** across `1974–2017`, `1975–2017`, `1974–2019`, `1974–2025`, and `1974–2025 (2020M03–2021M12 censored)`, with moving-block bootstrap (`block = 24`, `200` reps). Never claim exact replication because `VARdata.xlsx` is current-vintage data.
2. **Pre-2000 Priors → Post-2000 Sequential Integration:** Calibrate impulse-response / reduced-form directional priors on pre-2000 data (`1975–1999`), then evaluate held-out post-2000 observations (`2000–2019` and `2000–2025`) sequentially through the Milestone 7 assumption-aware updater and inadequacy diagnostics, exposing every load-bearing assumption and warrant-validated `ScientificVerdict`.

---

## 4. Uncertainty & Reporting Discipline (§22, §24)

- All rates report **both** Wilson 95% CIs and cluster/replication uncertainty.
- Fixed regression comparisons evaluate Milestone 6 vs. Milestone 7 on the **exact same preserved regression scenarios** (`v6.0.0`, `v6.1.0`, and Claude's T1–T12) without altering scenarios or criteria after evaluation.
- All failed runs and shortfalls are preserved verbatim in machine-readable JSON (`results/m7_dynamic_oil_results.json`).
