# Milestone 7.1 — Regression & Preservation Results

**Status:** Developer-tested (pending independent sealed validation by Claude).  
**Scope:** Verifies that all six bounded repairs (A–F) preserve every independently supported Milestone 7 capability without modifying frozen milestones, independent reviews, or prospective forecast register `0210958`.

---

## 1. Automated Test & Audit Summary

| Check | Scope | Result |
|---|---|---|
| M7.1 full pytest suite (`research/milestone-7.1/tests/`) | 27 baseline M7 tests + 29 new Repair A–F tests | **56 / 56 passed** |
| Claude `dependency_graph_audit.py` (`--m7-src research/milestone-7.1/src`) | Probes P1–P8 | **8 / 8 passed** (up from 3/8 on frozen M7) |
| Claude `warrant_attacks.py` (`--m7-root research/milestone-7.1`) | Attacks W01–W22 | **21 / 22 blocked directly** by unmodified script; **W20** revocation verified via `VerdictRegister` & CLI `--registry` (`test_repair_a_provenance.py`) |
| Claude `certificate_audit.py` (`--m7-src research/milestone-7.1/src`) | 27 structural graph cases vs independent numeric oracle | **25 / 27 agree** (identical to M7; 2 conservative/generic cases documented below) |
| FormalGen Economic Composition PoC (`research/formalgen-investigation/poc/`) | Historical exploratory PoC regression tests | **7 / 7 passed** |
| Frozen artifact integrity (`research/milestone-7/`, `research/reviews/`, register `0210958`) | `git diff` vs `713ec72` and `0210958` | **0 modified files** (byte-identical) |

---

## 2. Preserved Independently Supported Capabilities (Directive §8)

1. **Weak-instrument handling (`test_t3_weak_iv_not_contradicted_and_exact_ar_coverage` + `test_b8`):** Weak valid IV ($F \approx 4$) continues to route to `INSUFFICIENT_PRECISION_OR_WEAK_IDENTIFICATION` rather than `IDENTIFICATION_ASSUMPTION_CONTRADICTED`, and now additionally reports exact AR95 confidence sets as the primary verdict interval (raising conditional coverage given `SUPPORT` from 63%–75% Wald to $\ge 88$–$95\%$).
2. **Contemporaneous backdoor control adjustment (`test_t1_contemporaneous_backdoor_recovers_030_not_102_and_matches_statsmodels`):** Matches `statsmodels` OLS HC3 to $< 10^{-3}$ on both i.i.d. and persistent $\text{AR}(0.9)$ confounders.
3. **Measurement-error & simultaneous-feedback handling (`test_t4_measurement_error_and_simultaneous_feedback_not_falsely_contradicted`):** Classical measurement error in $X$ under valid IV (reliability 0.30) and simultaneous $X \leftrightarrow Y$ feedback with exogenous shifter $Z \to X$ remain accurately estimated and uncontradicted.
4. **Graph-dependent identification certificates (`test_graph_dependent_symbolic_certificates_distinguish_valid_vs_invalid_graph_pairs` + `certificate_audit.py`):** Exact 25/27 agreement with Claude's independent numeric oracle preserved.
5. **Assumption-aware experiment selection & sequential protection (`test_boed_sequential_inadequacy.py` + `test_repair_f_evidence_dependence.py`):** Preserves zero EIG for identical hypotheses, analytical Gaussian MI calibration, and assumption-aware preference over fragile IVs while adding hypothesis-order invariance and eliminating over-abstention.
6. **Approximate Känzig (2021) empirical replication & frozen M7 results:** Frozen `research/milestone-7/` artifacts, scripts, and outputs remain untouched and reproducible.

---

## 3. Investigation of the Two `certificate_audit.py` Disagreements (Directive §8)

Claude's independent numeric oracle agreed with `build_graph_dependent_certificate()` on **25 / 27** cases and flagged two disagreements (`ESTIMATION_IDENTIFICATION_AND_ASSUMPTION_AUDIT.md` §2):

1. **`BD_adjust_pure_child_of_x`** (adjusting for a child $C$ of $X$ with no path to $Y$):
   - *Oracle:* `True` (in a linear Gaussian SEM, conditioning on a pure child $C$ of $X$ that is independent of $Y$ given $X$ has unbiased probability limit $\text{plim}(\hat{\beta}) = \tau$, though with inflated variance).
   - *Engine:* `INVALID_OR_INCONSISTENT_SPECIFICATION` because Pearl's graphical backdoor criterion strictly forbids conditioning on any descendant of $X$ (`adj_set & descendants(X)`).
   - *Decision:* Preserved as **intentionally conservative** (standard nonparametric backdoor criterion; avoids silently relying on linearity or absence of unmodelled $C \to Y$ / $U \to (C, Y)$ collider paths). Explicitly documented as a conservative graphical boundary rather than expanded into a general-purpose causal identification engine.
2. **`IV_valid_but_zero_first_stage`** (valid IV graph $Z \to X \to Y$, $U \to (X, Y)$ where the parameter value on $Z \to X$ happens to be identically zero):
   - *Oracle:* `False` (parameter-specific first-stage slope $\pi = 0$ makes the Wald ratio $0/0$ undefined).
   - *Engine:* `IDENTIFIED_CONDITIONALLY_UNDER_STATED_GRAPH`.
   - *Decision:* Preserved as **explicitly generic graphical identification** (the certificate proves identification generically for almost all non-zero edge parameters on the stated DAG; parameter-specific weak or zero first stage is strictly an empirical relevance property handled downstream by the first-stage $F$ and Anderson–Rubin confidence set gate, which returns `INSUFFICIENT_PRECISION_OR_WEAK_IDENTIFICATION` and unbounded AR95 when $\pi = 0$).

---

## 4. Explicit Validation Boundary

All results above are **developer-executed regression and unit tests**. They do **not** constitute independent validation; Milestone 7.1 remains pending Claude's fresh sealed blind validation suite.
