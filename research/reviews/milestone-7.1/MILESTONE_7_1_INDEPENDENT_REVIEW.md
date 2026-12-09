# Milestone 7.1: Independent Review of the Bounded Repair Gate

**Reviewer:** Claude (independent).
**Implementation reviewed:** commit `1aa1a46`, `research/milestone-7.1/`.
**Date:** 2026-12-09.

**Evidence base:**
- full code audit of the six repairs
- unmodified `verify_all.sh` (reproduced)
- a **fresh sealed suite**: 4,948 runs across 6 blocks plus 27 attacks. It was committed by hash in `abb4d1a` before any engine run, and its keys are held outside the repository.
- the M7 sealed suite rerun as a **regression set** (about 10,000 runs)
- exploratory probes, labelled as such

## Final verdict: **REVISE**

| Repair | Gate |
|---|---|
| A: evidence provenance and warrants | **REVISE** |
| B: false contradictions | **REVISE** |
| C: estimand fidelity | **REVISE** |
| D: time indexing | **PASS_WITH_LIMITATIONS** |
| E: model inadequacy | **PASS_WITH_LIMITATIONS** |
| F: evidence dependence | **REVISE** |

M7.1 contains real repairs:
- correct period-based lags
- refusal of unsupported estimand kinds
- elimination of several M7 false contradictions
- non-short-circuiting inadequacy detection
- duplicate detection
- tamper detection under an external key

However, four repairs still allow a **scientifically unsupported conclusion to be issued and authenticated**:
- A: forgery with the published default key; caller assertions minted as engine evidence; a predictive regression escalated to a causal SUPPORT
- B: an unsound "non-load-bearing" certification with 0% coverage
- C: impulse responses mislabelled when outcome lags are declared
- F: independent discrete data rejected, with rows silently deleted

All the required corrections are narrow. Most are refusals or scope restrictions, not new capabilities. The full list is in `REPAIR_GATE_RESULTS.md`.

**Milestone 8:** the bounded Känzig study **can proceed in a restricted, documented mode** (`MILESTONE_8_READINESS.md`). It needs only validated or established-external components, and the defective features can be excluded.

## Most consequential counterexamples

1. **AA01.** A genuine verdict is edited (β, CI, scope, statement), re-signed with the HMAC key printed in `provenance.py:39`, and accepted by `warrant-check` as `valid`.
2. **AA14.** An unadjusted predictive OLS (β = 1.00; truth 0.35) combined with a genuine certificate that requires adjustment for `w` produces an authenticated `CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY`.
3. **B11 (sealed).** A latent confounder is visible only through Y-implications. Those implications are never tested, because of the alphabetical cap at six tests. The single-edge argument certifies the confounder as non-load-bearing: β = 0.68 vs truth 0.40, coverage 0/40. The **M7 mediator-mislabel family regresses** from 100% CONTRADICTED under M7 to 100% NON_LOAD_BEARING with 0% coverage.
4. **C02 / C07 (sealed).** With `outcome_lags` declared, the "cumulative impulse response" is 0.485 vs 0.872 (coverage 0/40). Options such as `effect_type="direct"` and `aggregation="mean"` are echoed in the label but ignored (120/320 unsupported requests estimated).
5. **F18 (sealed).** Independent rounded/discrete data are rejected as dependent in 30/30 runs, and within-dataset deduplication deletes legitimate rows.
6. **D (sealed).** Daily dates are all refused under pandas 3, because the key arithmetic assumes nanoseconds. The failure is safe.

## Answers to the brief's 13 questions

1. **Which repairs passed?** None passed outright. D (time indexing) and E (model inadequacy) passed with limitations.
   - D aligns periods exactly in every supported family. Daily data are broken but refused.
   - E no longer hides structural problems behind nuisance labels and raises no false alarms. It still names a wrong cause for mediator measurement error (25%) and nonlinear mechanisms (33%).
2. **Which failed?** A, B, C and F need revision. None is a total failure: each fixed real M7 defects but left, or introduced, a path to authenticated wrong conclusions.
3. **Which previous defects are genuinely resolved?**
   - Row-order lags (M7 foundational): resolved.
   - Silent dynamic-estimand substitution for underspecified kinds: resolved by refusal.
   - Undetected permuted, relabelled and jittered duplicates: resolved.
   - Post-issuance tampering with status, CI, scope or explanation: resolved **when an external key is used**.
   - False contradictions under declared policy feedback, sorted cross-sections, heterogeneous LATE, invalid negative controls and omitted control-control edges: resolved.
   - Out-of-library overconfidence: resolved.
   - The inadequacy-overclaim rate is halved (52.8% → 26.5%) but not eliminated.
4. **Can unsupported scientific conclusions still pass the warrant system?** Yes.
   - Under the default configuration, anyone can forge a valid verdict.
   - Even with an external key, public APIs mint engine-attested T1/T3 evidence from caller assertions, accept a predictive regression as causal estimation, accept an estimand or dependency audit taken from another claim, and let a revoked warrant be re-issued.
   - Separately, the engine's own procedures produce authenticated wrong conclusions (B11, C02 with y-lags). A valid signature certifies content integrity at most. It does not certify computational correctness or warrant.
5. **Does the engine compute the requested estimand or explicitly refuse it?** For estimand *kinds*, yes: it refuses the unsupported ones and computes the supported ones correctly when there are no outcome lags. It fails for *options*:
   - `outcome_lags` turns impulse responses into direct-lag coefficients.
   - `effect_type` and `aggregation` are labelled but not implemented.
   - Persistent treatments without lag controls give truncation bias.
6. **Does it respect actual economic time periods?** Yes, for integer, monthly, quarterly and annual data, including gaps, shuffled rows and mid-month dates. It matches an independent calendar-lag reference exactly, and refuses duplicates, irregular times, wrong declarations and missing time columns. Daily data are currently unusable, though the failure is safe.
7. **Does it avoid unjustified attribution of model inadequacy?** Mostly. Pooled wrong attribution is 8.3%, false alarms 0/80 and structural detection 100%. It still names a wrong cause in known observationally-equivalent cases.
8. **Does it handle repeated and dependent evidence appropriately?** Partly.
   - It handles exact, permuted, relabelled, jittered and falsely labelled duplicates, and small-n overlap. It never becomes more confidently wrong than exact Bayes.
   - It misses overlap at moderate n, rejects independent discrete data and some very large samples, and deletes legitimate rows.
   - The tempering is a disclosed heuristic. It is underconfident, not calibrated, and its stated caps are inconsistent.
9. **Have previously validated capabilities been preserved?** Yes:
   - contemporaneous adjustment
   - weak-IV and measurement-error handling
   - certificates (25/27; the two disagreements are scope or labelling issues)
   - BOED selection (all M7 Block-B criteria pass)
   - sequential learning under failed interventions (improved)
   - reproducibility
   - the Känzig/oil code (byte-identical)

   The one regression is the mediator-mislabel family, flagged under M7 and now falsely reassured.
10. **Can the bounded Milestone 8 oil-market investigation proceed scientifically?** **Yes, in restricted mode.** Use:
    - validated time indexing
    - the preserved proxy-SVAR plus an LP-IV cross-check
    - a re-estimating bootstrap
    - weak-proxy-robust and joint bands
    - a frozen discrimination protocol in which "cannot distinguish" is a valid result
    - an external attestation key

    Do not use the engine's outcome-lag dynamic estimands or its non-load-bearing certifications. Do not present the result as an engine-certified verdict. **I recommend proceeding on that basis.**
11. **What is the smallest remaining correction?** To accept M7.1 itself, an M7.2 patch:
    - fail closed without an external key
    - no ENGINE_COMPUTED stamp on caller-asserted proofs or institutional records
    - allow-listed causal estimators with a mandatory graph and assumption binding that matches the certificate
    - full-estimand comparison
    - dependency audit bound to the claim
    - register lookup by warrant fingerprint
    - no positive verdict from a rejected implication unless every alternative repair preserves identification and nothing was left untested
    - refusal of outcome-lag, feedback, `effect_type` and `aggregation` options for dynamic estimands
    - flag-don't-delete within-dataset duplicates, plus row-level evidence for cross-round rejection
    - the one-line daily-key fix

    For Milestone 8 alone, enforcing the restricted-mode exclusions is enough.
12. **Which limitations can reasonably be deferred?**
    - daily frequency
    - HAC across gaps
    - inadequacy cause resolution
    - transformed or rescaled duplicate detection
    - calibrated dependence modelling (keep the heuristic, disclosed)
    - B06-type nonlinear CI tests
    - undetectable-premise families such as selection on outcome and proportional invalid IVs
    - reviewer registry
    - FormalGen/M9 integration (but fix the T1 derivation path before M9 uses it)
13. **Has any new economic knowledge been established?** **No.** This review validates and invalidates software behaviour on synthetic data. No claim about any economy was tested or established, and the earlier Känzig replication is only preserved, not extended.

## Disclosures

- I used the M7 sealed suite only for regression, because it was readable from the developer's filesystem.
- I made three post-execution scoring amendments, all in my own reference or keys:
  - D control timing
  - C3 limited to SUPPORT verdicts
  - E18 acceptable class

  Original and amended scores are both kept. No threshold was changed.
- The C1, D5 and B01 per-family criteria were underpowered at 30–40 reps. Those fails are attributed to Monte Carlo noise, with independent re-estimation as support.
- A harness pilot ran on a separate seed before sealing.
- The M7 scorer overwrote one M7 sealed score file with identical content.
- `verify_all.sh` step 6 trips on any committed `research/reviews/milestone-7.1` file.

See `SEALED_VALIDATION_PROTOCOL_AND_RESULTS.md` §6 and `REPRODUCTION_AND_REGRESSION_AUDIT.md`.

## Documents

| File | Content |
|---|---|
| `REPAIR_GATE_RESULTS.md` | Per-repair evidence, counterexamples, corrections; tempering audit |
| `SEALED_VALIDATION_PROTOCOL_AND_RESULTS.md` | Protocol, commitment, criterion table, block results, amendments |
| `REPRODUCTION_AND_REGRESSION_AUDIT.md` | Chronology, `verify_all`, M7 regression, preservation, FormalGen, website |
| `MILESTONE_8_READINESS.md` | Capability map and restricted-mode conditions |
| `sealed_suite/` | Preregistration and hash commitment (pre-execution, `abb4d1a`) |
| `review_code/` | Sealed-suite code (hash-verifiable), commitment verifier, AR probes, exploratory checks |
| `outputs/` | Aggregate machine-readable scores (no keys or world codes) |
