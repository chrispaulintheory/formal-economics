# Milestone 7 Independent Scientific Review — Epistemic Integrity

| | |
|---|---|
| **Reviewed** | Formal Economics Milestone 7 at `56ef107` (v7.0.1-frozen). Chronology: `1fffcd3` → `a135d83` → `56ef107`. |
| **Reviewer** | Claude (independent; did not author the M7 implementation) |
| **Sealed suite** | Fresh, outside the repository, separate from M6. Hash commitment `b2c5372` was committed before any engine execution. |
| **Implementation modified?** | No. All engine runs used an unmodified worktree at `56ef107`. Crossover variants were run from copies in the sealed directory. |
| **Evidence standard** | Developer summaries were not used as evidence. Every number in this review was produced by reviewer code or reviewer-run commands (see `README.md`), unless it is marked *inspected*. |

## 1. Verdict: **REVISE**

Milestone 7 is a large and real improvement:
- Every M6 false-contradiction class it targeted is gone on fresh worlds (weak IV, measurement error, feedback).
- Identification certificates are now substantive and graph-dependent, and agree with an independent plim oracle on 25 of 27 graphs.
- The sequential updater's assumption mixture prevents confident error after an IV experiment whose assumption failed (0 of 111 cases).
- Experiment selection beats meaningful baselines on a library the developer never saw.
- The development chronology is honest: the protocol was frozen first and the failing result was preserved.

The milestone's own question, however, is whether the system can **prevent itself from claiming more knowledge than its evidence warrants**. On fresh worlds, through ordinary public calls, it still issues confident, affirmative and false scientific statements. That happens in both directions:
- false causal support from a silently substituted estimand, or from misaligned lags
- false "identification contradicted" verdicts on valid designs
- false "cause resolved" inadequacy labels

The warrant layer that is meant to be the backstop cannot provide a guarantee, because every input it checks is self-reported and its digest excludes the verdict status. These are foundational failures for this milestone. The brief requires that they not be averaged away by the many tests that pass. The roadmap's own M8 entry condition ("passes without foundational defects") is not met.

## 2. What reproduces (summary; details in `MILESTONE_6_RESOLUTION_AND_PROTOCOL_AUDIT.md` §1)
All reported M7 results reproduce:

| Result | Reproduction |
|---|---|
| Test suites | 27/27 M7 tests and all historical suites pass |
| v7.0.1 oil experiment | 15/15, byte-identical to the committed results, across hash seeds |
| v7.0.0 oil experiment | 14/15, reproduced exactly |
| Fixed M6-vs-M7 regression | Byte-identical |
| Känzig numbers | Within 0.05 F of the reviewer's independent M6 replication |
| Prospective register | Intact |
| Blind CLI | Runs without truth and agrees with the in-process API |

What does **not** carry over from the developer's own tests is their *generality*. "13/13 adversarial patterns blocked" is true, but a reviewer-built set of 22 constructions succeeds in every case. And 15/15 on the developer's protocol becomes 23/39 families, with six foundational or serious families, on fresh sealed worlds.

## 3. Foundational failures (must be fixed before M8)

| # | Failure | Minimal evidence | Report |
|---|---|---|---|
| F1 | **No provenance in the warrant architecture.** Verdict-deciding fields are caller-asserted. The digest is an unkeyed checksum that excludes `verdict_status` and `explanation`. Verdicts cannot be revoked. The documented guarantee is false. | 22/22 attacks, e.g. W10: a genuine CONTRADICTED verdict is turned into SUPPORTED at β = 0.37 when the truth is 0, then re-digested; `warrant-check` reports `valid` | Warrant §2 |
| F2 | **False, misattributed contradictions on valid designs** | Six sealed families with CONTRA at 99–100%, each blaming a load-bearing identification assumption (exclusion, backdoor, graph) while the ci95 covers the truth | Sealed §2.1, Estimation §4 |
| F3 | **Silent estimand substitution** | Declared `dynamic_impulse_response`: the impact effect is reported as SUPPORTED in 99% of reps; CW 83% | Sealed §2.1 |
| F4 | **Implicit row-order / time-index assumption** | Missing periods: lag taken by row; SUPPORT 97%; CW 95%. The assumption appears nowhere in the warrant. | Sealed §2.1 |
| F5 | **Inadequacy resolved-cause overclaim and masking** | `cause_resolved=True` with a wrong cause in 52.8% [48.9, 56.7]; serial dependence masks an omitted path 50/50; out-of-library truth labelled "incorrect parameter values" 37/40 | Oil and inadequacy §3 |
| F6 | **Sequential evidence integrity** | Permuted, relabelled and jittered duplicates accepted 30/30 each. Out-of-library CW 22.5%; invalid intervention CW 30%; regime switch confident and unflagged 30%. | Design and sequential §3 |

## 4. Carry-forward limitations (fix during or alongside M8; not blocking on their own)

| # | Limitation |
|---|---|
| L1 | **EIG precision:** seed sd 0.07–0.10 bits at the defaults. Biased in both directions at the defaults: nominal EIG on the Block-B library is 0.15–0.25 bits high, and robust EIG reads 13% low on the oracle cases and is clamped to exactly 0 in 48.6% of Block-B worlds. The reported SE is too small. "Unbiased" and "relabel-invariant" are overstated. |
| L2 | **Post-selection inference:** the Wald interval reported after the weak-ID gate covers only 63% (F≈4) and 75% (F≈12) given SUPPORT. The AR set is computed but not used as the verdict interval. |
| L3 | **Dependency-graph semantics:** orphan conclusions count as established; derived nodes bypass by default; tier taken from unused branches; the audit is optional and does not drive verdicts as documented. |
| L4 | **Over-abstention in design:** "hypothetical only, no feasible experiment" in 100% of the misspecified-p_holds worlds, where a feasible experiment was informative. "Validate first" is given with no validation experiment available. |
| L5 | **Documentation accuracy:** the v7.0.1 change is described as "single-line / ONLY or→and" (it is one operator and two thresholds); "zero false missing-mechanism alarms" on real data; "dynamic" for a static-SCM integration test; the "No public API can…" guarantee. |
| L6 | **Uninformative tiers:** every one of the 7,250 sealed verdicts is T6. This is safe, but it never separates strong from weak warrant. |
| L7 | **Conditional exposure:** SUPPORT on a design whose premise the data cannot reveal is wrong 93–99.5% of the time *when the premise fails*. This is correct conditional behaviour, but users must understand it. Linearity and homogeneity are not even listed as premises. |

## 5. Validation gate (brief §24)

| Dimension | Status | Basis |
|---|---|---|
| Scientific warrant | **FAIL** | F1. Correct for honest in-process use, unenforceable otherwise. |
| Estimation | **FAIL** (foundational) | F3, F4. Otherwise sound: β matches an independent 2SLS in 100% of reps, and coverage is about 0.92–0.98. |
| Identification | **PASS with limitations** | Certificates are substantive: 25/27 against the oracle, conditional language preserved. They are generic rather than parameter-specific, linear only, and assume diagonal Ω. |
| Assumption auditing | **FAIL** | F2. The M6 directions are fixed, but new false contradictions occur at 99–100%. |
| Experiment design | **PASS with limitations** | Beats random by +0.237 [0.158, 0.312] log score; 0% CW under misspecified p_holds. Limited by L1 and L4. |
| Sequential learning | **FAIL** | F6. Mixture and N_eff work; deduplication is superficial; out-of-library and invalid-intervention errors. |
| Model inadequacy | **FAIL** | F5. Nuisance false alarms are fixed. |
| Integration | **PASS with limitations** | Coherent and reproducible on the developer's protocol. Not dynamic; S09 and S10 test easier cases than their names say. |

## 6. Answers to the 21 questions

1. **Which reported M7 results reproduce?** All of them, exactly: tests, 15/15 and 14/15, the regression comparison, Känzig numbers, hash-seed determinism, the prospective register, and the CLI. The developer's *generalisations* from those results do not survive fresh validation; see the other answers.

2. **Which previous defects are genuinely resolved?**
   - M6-R02 weak-IV, M6-R03 measurement-error and M6-R04 feedback false contradictions
   - M6-R05 vacuous certificates and graph reality marked "verified"
   - M6-R12 Känzig language
   - M6-R11 hash-seed nondeterminism
   - M6-R14 rejected-instrument estimation
   - M5-R01, R03, R05, R07, R12 and R18
   - the contemporaneous-timing core of M6-R01

3. **Which remain unresolved?**
   - **Partial:** M6-R06, R08, R09, R10 and R13, and M5-R13.
   - **Superficial:** the deduplication part of M6-R10.
   - **Replaced by new defects:** M6-R07 and M5-R02 (false contradictions by misattribution); M6-R01 (estimand substitution, row-order lags); M6-R08 (resolved-cause overclaim).

4. **Does the engine survive fresh independent blind validation?** **No, not as a whole.**
   - **Block B (design) passes** all preregistered criteria.
   - **Block A** (23/39 families) has two foundational and six serious failure families.
   - **Block C** fails 8 of 10 scored probe types. One of them, exact duplicate, fails only on a 1e-5 rounding artefact.
   - **Block E** fails its resolved-cause criterion under every variant.
   - Eight Block-A failures are calibration artefacts of the reviewer's own criterion and are not counted against the engine (AMENDMENTS §3).

5. **Does the warrant architecture prevent unsupported scientific conclusions?** **Only for honest, in-process use.** It enforces internal consistency of the labels it is given. It does not check that those labels are true, and the engine itself feeds it misattributed contradictions (F2) and substituted estimands (F3).

6. **Can scientifically invalid evidence pass the warrant architecture?** **Yes.** It does so in 22 of 22 adversarial constructions and through the normal pipeline (F2–F4). The digest does not cover the verdict status, and the CLI accepts verdicts with no digest at all.

7. **Does the corrected estimator generalize to unseen designs?** **For the estimand it actually computes, yes:**
   - unbiased under contemporaneous, declared-lag, simultaneous-IV and heavy-tail designs
   - β identical to an independent 2SLS
   - Wald coverage 0.91–0.98

   **It does not generalize to declared dynamic estimands (F3) or irregular time indices (F4).**

8. **Are confidence intervals appropriately calibrated?** **Unconditionally, approximately:**
   - 0.91–0.98, with mild HAC undercoverage under serial correlation
   - AR coverage 0.93–0.98 under weak IV

   **Conditional on a SUPPORT verdict with weak or moderate instruments, no:** 0.63 at F≈4 and 0.75 at F≈12.

9. **Are identification certificates genuinely substantive?** **Yes.** They are graph-dependent and agree with an independent numeric plim oracle in 25/27 cases. Both disagreements are conservative or generic-by-design. This is the clearest success of M7.

10. **Does the engine distinguish weak identification from invalid identification?** **For weak IV, yes:**
    - F≈4: 1.3% contradiction, 89.7% IMPRECISE
    - two IVs with one invalid: 100% CONTRADICTED
    - AR sets are correctly empty, unbounded or bounded

    **It does not distinguish invalid identification from heterogeneity or from invalid auxiliary tests (F2).**

11. **Does it preserve the conditional nature of causal conclusions?** **In language and tiers, yes.** Every verdict is "…_CONDITIONALLY", graph reality is never verified, and the tier is T6. **In substance, not fully:**
    - the warrant omits linearity, homogeneity and row order
    - "cause resolved" inadequacy labels assert causes that the evidence cannot establish
    - the T6 tier is the same for every verdict, so it carries no information

12. **Is expected information gain correctly implemented?** **Consistently, but not precisely:**
    - zero for identical hypotheses
    - correct on average against an independent oracle for distinct, Markov-equivalent and measurement-degraded cases

    **Limitations:**
    - seed sd 0.07–0.10 bits
    - biased at the defaults on a 3-observable library: nominal +0.15–0.25 bits; robust down, collapsing to 0 against an oracle 0.40
    - the reported SE is too small
    - order-dependent for a fixed seed

    It is not "unbiased" as claimed.

13. **Does experiment selection outperform meaningful alternatives?** **Yes:**
    - +0.237 [0.158, 0.312] log score over random
    - more than +0.45 over more-data and cheapest
    - assumption-aware ranking +0.048 over nominal-EIG ranking

    An oracle is still about +0.25 better.

14. **Does experiment selection remain useful under misspecified assumptions?** **It remains *safe*:**
    - 0% confident-wrong under overconfident p_holds and an unknown violation pathway
    - the ranking avoids the fragile IV experiment

    **Its recommendation layer abstains in 100% of those worlds** ("hypothetical only"), although a feasible experiment was informative. Safety comes more from the updater's mixture likelihood than from the selection.

15. **Does sequential learning remain appropriately calibrated?** **Within the library and with honest data, yes:** confident updates are 98.5% correct, and N_eff handles autocorrelation. **It does not remain calibrated under**:
    - re-presented data (permutation, relabelling, jitter)
    - out-of-library truth (22.5% CW)
    - invalid interventions (30% CW)
    - regime switches (30% confident and unflagged)

16. **Can the engine distinguish model inadequacy from missing-mechanism discovery?** **Partly:**
    - it no longer manufactures missing-mechanism claims: 0–10% structural flags under nuisance-only misspecification
    - where a structural omission is detectable in principle, it detects it

    It errs the other way: it labels misfit "incorrect parameter values, cause resolved" when only observational equivalence was shown (52.8% wrong), and serial dependence masks structural omissions.

17. **Does the dynamic oil experiment establish coherent scientific integration?** **It establishes coherent, reproducible *software* integration** on a bounded protocol, with honest chronology. It does not establish *scientific* integration of dynamic economics:
    - the hypotheses are static SCMs over aggregated variables
    - S09 does not exercise the mixture protection it names
    - S10 uses large, easily detected omissions
    - the "single-line" fix description is inaccurate

18. **Has any new economic knowledge been discovered?** **No.** The Känzig results are an approximate replication on current-vintage data, and the held-out post-2000 analysis is correctly inconclusive. The developer's documents also make no discovery claim.

19. **What is the most consequential remaining obstacle?** **The engine can confidently assert things its evidence does not establish, and the warrant layer cannot catch it**, because:
    - verdict inputs are self-reported and not bound to data or computation (F1)
    - test failures are attributed to whatever assumption the code maps them to, not to the assumption they actually test (F2)

    Until verdicts are computed and bound, and contradictions are relevance-aware, no real-data conclusion from the system can be trusted without redoing the analysis.

20. **Is Formal Economics ready for Milestone 8?** **No.** It needs first the bounded M7.2 repair gate in `MILESTONE_8_RECOMMENDATION.md` §2 (six repairs with fresh sealed acceptance tests).

21. **What specific economic discrimination experiment should M8 undertake?** **Only after the repair gate passes:** a preregistered discrimination of the Känzig OPEC-announcement oil surprise. Is it an *oil supply news* shock, or *demand anticipation* (an exclusion violation)? The test uses the opposite-signed short-horizon responses of global activity, production and inventories, with:
    - a 1975–2007 estimation sample and a 2008–2019 held-out sample
    - a sealed synthetic counterpart that must pass first
    - NOT_DISCRIMINATED as an acceptable outcome

    Nothing broader.

## 7. Smallest corrections (ordered)

| # | Correction | Fixes |
|---|---|---|
| 1 | Computed, bound verdicts: in-process issuance from engine results with a data fingerprint; recompute derived flags; digest over the full verdict; mandatory digest; verdict register with revocation | F1 |
| 2 | Relevance-aware contradiction attribution; NC validity, homogeneity, linearity and row order as named assumptions; lead placebo only with a declared time index | F2 |
| 3 | Honour or refuse `estimand_kind`; require a time index and lag by period | F3, F4 |
| 4 | `cause_resolved` only after a nested structural-vs-nuisance comparison; no stage short-circuit | F5 |
| 5 | Content-level, order-invariant deduplication; out-of-library and intervention failures routed to "unresolved" | F6 |
| 6 | AR set as the IV verdict interval; adaptive-precision EIG with honest SE and no zero clamp; documentation corrections | L1, L2, L5 |

## 8. Limitations of this review
- **The sealed suite is the reviewer's construction.** Its linear-Gaussian libraries limit what it can say about nonlinear or dynamic economics. Two preregistered criteria were mis-calibrated; this is disclosed, and the conclusions are adjudicated separately.
- **Some items were inspected, not reproduced:** composite and cycle handling (M6-R14), synonym canonicalization (M5-R10), and M6 fiscal withdrawals.
- **The scorers were written after the runs.** They are bound to the preregistered definitions, and the raw runs are preserved (AMENDMENTS §6).
- **Monte Carlo uncertainty is reported as Wilson or bootstrap 95% intervals.** Family-level rates have half-widths of about 2–6 points.
- **The sealed data and keys stay private,** to keep the suite usable for regression. Their integrity can be checked against the public commitment (`review_code/verify_sealed_commitment.py`, root `7e4b65de…`).

## 9. Report index
| Report | Contents |
|---|---|
| `MILESTONE_6_RESOLUTION_AND_PROTOCOL_AUDIT.md` | Reproduction ledger, chronology, M6/M5 classifications |
| `SCIENTIFIC_WARRANT_AND_EVIDENCE_AUDIT.md` | T1–T8, 22 attacks, digest, dependency graph, evidence revision |
| `ESTIMATION_IDENTIFICATION_AND_ASSUMPTION_AUDIT.md` | Timing, certificates (plim oracle), coverage/AR, assumption tests |
| `SEALED_BLIND_VALIDATION_RESULTS.md` | Sealed Blocks A/B/C/E: construction, freeze, full tables |
| `EXPERIMENT_DESIGN_AND_SEQUENTIAL_LEARNING_AUDIT.md` | EIG oracle, selection vs baselines, sequential probes |
| `DYNAMIC_OIL_AND_MODEL_INADEQUACY_AUDIT.md` | Oil reproduction, crossover, inadequacy, Känzig |
| `MILESTONE_8_RECOMMENDATION.md` | Repair gate and the single M8 problem |
| `README.md` | Commands, file map, reproduced-vs-inspected index |
