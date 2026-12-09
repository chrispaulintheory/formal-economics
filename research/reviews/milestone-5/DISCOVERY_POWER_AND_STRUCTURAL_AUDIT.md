# Discovery Power and Structural Audit — Milestone 5 Independent Review

**Reviewer:** Claude · **Date:** 2026-12-08 · **Reviewed head:** `54f137f`

## 1. Discovery screen

### 1.1 The developer's own power gate failed

`scripts/run_discovery_power.py` defines a "mandatory pre-empirical power gate":

- power ≥ 75 % at k = 1σ for both targets;
- null false-discovery rate ≤ 12 %. The code comment says ≤ 10 %.

The committed result says `power_gate_passed: false`, because oil × tight-capacity power is 65 %. As designed, the script therefore **skips** the empirical screen (`empirical_us_pre2020_screen: null`).

The empirical pre-2020 screen in `EMPIRICAL_MEASUREMENT_AND_DISCOVERY_REPAIRS.md` comes from a *different* script, `run_empirical_repairs.py`. That script calls the same screen **without any gate**. Its table is reproducible: it matches `empirical_repairs_results.json` exactly. But the report's description, "Applied ONCE … after calibrating power", hides the fact that the calibration it cites failed its own pre-registered bar.

### 1.2 Power is only useful when the candidate library contains the truth

Script: `review_code/discovery_power_audit.py` → `outputs/discovery_power_audit.json`.

- The DGP copies the developer's. The developer's `run_power_calibrated_discovery` is used unchanged.
- Target: `oil_x_tight_capacity`.
- 200 null seeds and 100 seeds per effect size.

| Design | k = 0.5σ power | k = 0.75σ power | k = 1σ power | FDR at k = 1 | null any-FD |
|---|---|---|---|---|---|
| Developer's DGP (replication) | 36 % | 59 % | 69 % | 23 % | 2.5 % |
| T = 100 (size of the 1995–2019 empirical sample) | 21 % | **41 %** | 59 % | 17 % | 2.5 % |
| Student-t(3) errors | 46 % | 61 % | 69 % | 22 % | 2.5 % |
| True threshold at slack > 0.75 (library uses 0) | 26 % | 41 % | 51 % | 29 % | 2.5 % |
| True timing uses slack lag 2 (library uses lag 1) | 15 % | 26 % | 37 % | 21 % | 2.5 % |
| Smooth logistic interaction | 13 % | 22 % | **32 %** | 9 % | 2.5 % |

**Conclusions:**

1. **The null is well controlled** (2.5 % any false discovery).
2. **FDR is 17–29 % when a real interaction exists**, against the 10 % target. Correlated features that share the `tight_capacity` factor ride along with the true one. The developer notes this ("spillover") but still describes FDR as controlled.
3. **At the empirical sample size, power at k = 0.75σ is 41 %.** "Pre-2020 US data contain **no** large (k ≥ 0.75σ) nonlinear interaction" is therefore not supported. A miss is more likely than a hit even if such an interaction exists.
4. **Power collapses under modest misspecification of the form.** A one-quarter timing error halves it, and a smooth rather than kinked interaction cuts it by more than half. The screen finds an interaction only if its exact functional form is already in the six-item library. It tests listed hypotheses; it does not discover mechanisms.
5. **Sealed-suite H family** (`SEALED_BLIND_IDENTIFICATION_RESULTS.md` §4.5): hidden threshold 3/10, smooth hidden factor 0/10.

**Empirical sensitivity.** Re-running the same screen on the M4 `US_rich_quarterly.csv` panel instead of the M5 repaired panel leaves the conclusion unchanged: no discoveries. The point estimates move noticeably, though. For example, `wage_x_tight_capacity` goes from β_std = 0.046 to 0.138, and `oil_x_tight_capacity` from 0.011 to 0.065.

## 2. Structural compiler

### 2.1 Developer's repairs C1–C5 re-checked

The C1 denominator cases, the C2 units mismatch, C4 reachability and the C5 inert detector all behave as reported, and the 12 M3 adversarial solver cases reproduce. Fair credit: the compiler now has real dimensional algebra and Z3 denominator checks.

### 2.2 New adversarial cases

Script: `review_code/structural_audit.py` → `outputs/structural_audit.json`.

| Case | Expected | Result | Assessment |
|---|---|---|---|
| S1 inflation equation replaced by an **explosive** root (1.5·π₋₁) | flagged unstable | `passed=True`, spectral radius **0.8122** (same as the clean model), "dynamically_stable" | **Defect.** The "exact symbolic linearized Jacobian" is a **hand-coded 4×4 matrix of fixed numbers** (`verify_unified_model` §7). It never reads the equations, so stability is not verified |
| S2 does the policy rate affect activity or inflation? | a monetary transmission channel | `slack = ρ_s·slack₋₁`; `i_rate` feeds only the debt law. It reaches π only via debt → FTPL term, and never reaches slack | **Defect.** The "clean unified model" has **no interest-rate demand channel**, yet the hand-coded Jacobian includes one (σ_r) when M8 is active. Equations and stability check describe different models |
| S3a Max(0, b) added to inflation (wrong units) | caught | caught | sound |
| S3b–d exp, log, Abs inside an equation | caught or explained | rejected as "Unsupported AST node" | conservative and acceptable, but it blocks legitimate log-linear models |
| S4 denominator vanishing at an interior parameter combination (ρ_π + ψ = ¾) | caught | caught, with witness | sound |
| V1, V9, V11 continuum of solutions | "infinite" | `underdetermined_or_many` with 5 sample witnesses | acceptable, though the label conflates "many finite" with "continuum" |
| V2 irrational root, V4 circle ∩ line, V8 quartic | 1, 2, 4 roots | correct | sound |
| V3 \|x\| = 1, V10 eˣ = 2, V12 floor | 2 / unique / unique | `unsupported` | honest refusal |
| **V5** 1/(x−1) = 1/(x−1) with x = 1 | unsat (pole) | **`unique`, x = 1** | **Defect.** SymPy folds the identity before denominators are collected. The pole is caught only when the caller passes `raw_relation_strings`. That is the same class of bug as M3 case 4, which the developer fixed only on the raw-string path |

### 2.3 Verdict on structural verification

The repairs to the **algebraic** checks (units, denominators, distinct-root counting) are real and mostly sound.

The **dynamic** claims are not verified:

- stability comes from a hard-coded matrix;
- the monetary channel is missing from the verified equations;
- `passed` ignores stability entirely.

A model that explodes passes the compiler.

## 3. Reproduce

```bash
cd /Volumes/projects/formal_economics
P=research/milestone-5/.venv/bin/python
$P research/reviews/milestone-5/review_code/discovery_power_audit.py   # ~40 s
$P research/reviews/milestone-5/review_code/structural_audit.py
```
