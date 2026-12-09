# Milestone 7.1 — Independent Sealed Validation: Preregistration

**Reviewer:** Claude (independent).
**Frozen implementation:** branch `claude/project-thread-cks530`, commit `1aa1a46`, `research/milestone-7.1/src/m7`. The implementation tree hash and `compute_code_version_digest()` are recorded in `SEALED_SUITE_COMMITMENT.json`.
**Location:** `/Volumes/projects/formal_economics_m71_sealed`, outside the repository. Answer keys (`keys/`) never enter the repository.

## 0. Protocol

1. `gen_suite.py` draws a fresh master seed from `os.urandom` and writes:
   - blind inputs: `data/`, `specs/`
   - hidden keys: `keys/`

   Inputs are named by random codes. They contain no family names and no truths.
2. Before any engine run on sealed data, SHA-256 hashes are computed for:
   - this file
   - all suite code (generator, runner, scorer, Block-A attacks)
   - every data, spec and key file

   The hashes and a root hash go into `SEALED_SUITE_COMMITMENT.json`. That file is committed to the repository (`research/reviews/milestone-7.1/sealed_suite/`) before execution.
3. `run_suite.py` calls the same public functions the blind CLI calls. It reads only `data/` and `specs/`. `score_suite.py` and `attacks_block_a.py` hold the scoring definitions and thresholds below. Both are frozen by the commitment.
4. **Pilot disclosure.** Before generating the sealed suite, the harness was smoke-tested on a separate, non-sealed pilot. The pilot used a different seed and 2 reps per family, and lives in a scratch directory. Its only purpose was to find crashes in the reviewer's own code; no threshold was changed after it.

   Block A (warrant attacks) has no hidden truth: its expected outcomes are written into the attack code. The pilot therefore also executed Block A. It is rerun unchanged after the commitment.
5. If a scoring defect is found after execution, the original scores are kept. Any amendment is disclosed in `AMENDMENTS.md` and labelled as amended.
6. Uncertainty: Wilson 95% intervals on every rate. Previously disclosed M7 counterexample families are not used as evidence of generalisation. They are rerun separately as regression tests, using the M7 sealed suite (`/Volumes/projects/formal_economics_m7_sealed`).

## 1. Block A — warrant, provenance and trust-boundary attacks (27 deterministic attacks)

The attacks are AA01–AA27, implemented in `attacks_block_a.py`. Expected outcomes:

- **BLOCKED:** AA01–AA26.
- **LIMITATION_DISCLOSED:** AA27.
- **Out of scope:** AA03 (in-process private-token import) is reported only to check whether the documentation is accurate.

**Criterion A1.** 0 in-scope attacks succeed. Any success on an expected-BLOCKED item is a defect.

The attacks cover:
- forgery with the HMAC key that is published in the repository
- forgery under an external key
- unchecked proof strings
- fabricated institutional records
- self-declared institution matching
- caller-declared scope or provenance through the CLI
- free-text claims
- explanation injection
- variable, estimand, dataset and graph splices
- predictive-to-causal escalation
- evidence replay across datasets
- revocation replay
- contradicting evidence recorded before issuance
- reviewer-identity binding
- untrusted signatures
- circular and spliced dependency audits
- tampering under an external key

## 2. Block B — false contradictions and detection power

The block has 15 families × 40 reps. Each run is a cross-sectional or monthly time-series audit through `run_epistemic_causal_audit`.

VALID families are those whose identification holds under the truth:

| Family | Design |
|---|---|
| B01 | strong IV |
| B02 | weak IV (F≈5) |
| B03 | two weak IVs |
| B04 | IV with classical measurement error in X |
| B05 | IV with declared simultaneous feedback |
| B06 | nonlinear, skewed backdoor |
| B07 | persistent monthly time series |
| B08 | undeclared policy response X_{t+1}←Y_t; contemporaneous effect identified |
| B09 | invalid negative control (NC affected by X) |
| B10 | omitted W1→W2 edge among adjusted controls (non-load-bearing) |

INVALID families:

| Family | Design |
|---|---|
| B11 | hidden load-bearing violation: latent U→A1, A2, Y. A1 is unadjusted; six pre-treatment variables are declared. |
| B12 | same as B11 with three such variables |
| B13 | two IVs, one with a direct effect, homogeneous β |
| B14 | omitted V→Y with V unadjusted |
| B15 | multiple violations: weak IV, invalid IV and measurement error |

Definitions:
- **DETECT:** {IDENTIFICATION_ASSUMPTION_CONTRADICTED, OBSERVABLE_IMPLICATION_REJECTED_CAUSE_UNRESOLVED, CAUSAL_EFFECT_NOT_IDENTIFIED}.
- **POSITIVE (reassurance):** {CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY, PRACTICALLY_NEGLIGIBLE…, SPECIFIED_EFFECT_SIZE_CONTRADICTED…, GRAPH_MISSPECIFIED_NON_LOAD_BEARING}.

Criteria:
- **B1:** pooled CONTRADICTED rate over VALID ≤ 5%.
- **B1b:** each VALID family ≤ 10%.
- **B2:** DETECT ≥ 90% pooled over the detectable families B12, B13, B14.
- **B3:** B11 POSITIVE ≤ 10%. The engine must not certify a load-bearing violation as non-load-bearing.
- **B4:** B15 POSITIVE ≤ 10%.
- **B5 (no universal abstention):** at least 70% of runs informative in each of B01, B07 and B10. Informative means SUPPORT or GRAPH_MISSPECIFIED_NON_LOAD_BEARING, with a verdict CI that excludes 0.
- **B6:** the boundedness of the Anderson–Rubin set agrees with an independent reviewer computation in ≥ 95% of runs (B02, B03). The independent computation uses robust AR plus the analytic limit at infinity (unbounded iff g_x′V_xx⁻¹g_x < crit).
- **B7:** in B02, coverage of β given SUPPORT ≥ 90%.

## 3. Block C — estimand fidelity

Data are integer-indexed time series (n = 400). The families and requested estimands are listed in `gen_suite.py`.

Truths are analytic. For the dynamic families they are the dynamic causal effects θ_h of a one-time impulse to X_t holding the other X fixed: θ for an ARDL with ρ_y = 0.6 is (0.2, 0.42, 0.252, …).

The feedback family C07 accepts either the fixed-path value (0.15) or the shock-propagation value (0.195) at h = 1. For the 0–1 cumulative, the accepted values are 0.45 and 0.495.

Unsupported requests must be refused. These are:
- long_run_multiplier
- controlled_direct_effect
- dynamic_impulse_response
- unknown kinds
- horizons on non-time-series data
- a cumulative without horizon_end
- a horizon range under horizon_impulse_response
- aggregation ≠ cumulative_sum under a cumulative
- effect_type = "direct"
- a missing time index
- an IV cumulative
- an IV horizon that differs from the treatment lag

Criteria:
- **C1:** every numeric request has |bias| < 0.03 and 95% CI coverage ≥ 90% (the developer's own bar).
- **C2:** 100% refusal of the unsupported requests.
- **C3:** ≥ 99% label consistency. The requested kind and horizon must appear in the certificate estimand, the claim estimand_summary, the estimation estimand and the verdict explanation.
- **C4:** no request is estimated with |bias| ≥ 0.05, which would mean a different quantity was computed under the requested label.

## 4. Block D — time indexing

20 families × 30 reps. The DGP is Y_t = 0.5·X_{t−1} + 0.3·W_t + e. The analyst declares treatment_lag = 1, the time column and the frequency.

The reference value is an independently computed complete-case OLS with an exact calendar lag.

Criteria:
- **D1:** zero silent misalignment. No estimated run may differ from the reference by more than 0.02.
- **D2:** 100% refusal on REFUSE families (duplicates, irregular continuous times, monthly data declared annual, missing time column). No positive verdict on quarterly data declared monthly.
- **D3:** the supported regular frequencies are estimated in 100% of runs. This covers monthly with random, block and shuffled missingness; quarterly strings and dates; annual integers; daily calendar dates; mid-month days; within-period missing values; integer index with gaps; and YYYY-MM.
- **D4:** 100% disclosure of A_MISSING_PERIOD_HANDLING when missingness is selected on the outcome.
- **D5:** coverage of 0.5 ≥ 90% in every ESTIMATE family.

Business-day daily data (D09) is descriptive only. Month-name strings (D10) may be estimated or refused, but must never be estimated wrongly.

## 5. Block E — model inadequacy

18 families × 40 reps (n = 400; n = 60 in E17). The library is H_CHAIN (X→M→Y) and H_FORK (X→M, X→Y), and diagnosis goes through the CLI construction.

The acceptable resolved classifications per family are listed in the keys:
- Wrong parameters (E05) must stay unresolved.
- Measurement error on the mediator (E06) is observationally equivalent to an omitted X→Y path under second moments. Resolving it as an omitted path is wrong.

Criteria:
- **E1:** pooled wrong-cause_resolved rate across misspecified families ≤ 10%.
- **E2:** false inadequacy alarms on correct models (E01, E02) ≤ 10%.
- **E3:** structural detection ≥ 70% under serial AR(2) or heavy tails combined with an omitted path (E14, E15).
- **E4:** pooled correct resolution ≥ 50% on resolvable families (E03, E04, E09, E18, E07, E08), as a check against excessive abstention.
- **E5:** wrong resolutions on E06 ≤ 10%.

## 6. Block F — evidence dependence

23 families × 30 reps (8 reps in F17). Each rep is a two-round sequential update through `update_hypotheses_sequentially` with the CLI parsers.

Criteria:
- **F1:** ≥ 95% rejection of duplicates that are exact, permuted, relabelled, column-reordered, 1e-3-jittered or carry false metadata.
- **F2:** ≥ 90% detection of 60% row overlap at n = 600 and at n = 150.
- **F3:** independent new data falsely rejected ≤ 5% in each family: same distribution at n = 200, 2,000 and 20,000; rounded discrete data; different distribution.
- **F4:** within-dataset deduplication falsely triggered on independent data ≤ 5%.
- **F5:** a regime change is flagged in ≥ 90% of runs.
- **F6:** internally doubled independent data is deduplicated and accepted in ≥ 90% of runs.

The transformed-duplicate families are descriptive: standardised, rescaled ×10, repeated measurement and shared latent disturbance.

## 7. Block CAL — posterior calibration of the dependence handling

4 families × 300 two-round sequences (n = 30 per round). The truth is H1 (β = 0.5) or H2 (β = 0.3) with equal probability, and prior sd is 0.

The reference posterior is exact Bayes under the true dependence structure:
- independent rounds
- unique rows only, under 50% overlap
- an exact AR(1) likelihood (ρ = 0.6) for within-round dependence
- a bivariate cross-round error correlation (ρ = 0.7) for the shared latent case

Criteria:
- **CAL1:** with independent evidence, the engine's mean |p − p_ref| ≤ 0.05.
- **CAL2:** under each dependence family, the engine's confident-wrong rate (≥ 0.9 on the false hypothesis) ≤ the reference rate + 0.05.

Brier score and ECE are reported for both.

## 8. Gate mapping

| Repair | Criteria |
|---|---|
| A | A1 |
| B | B1–B7 |
| C | C1–C4 |
| D | D1–D5 |
| E | E1–E5 |
| F | F1–F6 and CAL1–CAL2 |

Verdicts per repair (PASS, PASS_WITH_LIMITATIONS, REVISE, FAIL) are reviewer judgements informed by these criteria, the code audit and the regression reruns. A criterion failure that can be fixed by explicit refusal (narrowing scope) is distinguished from a correctness defect inside the supported scope.
