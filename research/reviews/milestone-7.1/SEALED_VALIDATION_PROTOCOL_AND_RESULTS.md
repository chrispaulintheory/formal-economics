# M7.1: Sealed Validation Protocol and Results

**Reviewer:** Claude (independent).
**Engine under test:** `research/milestone-7.1/src` at commit `1aa1a46`.
- src tree `62fa4764…`
- `compute_code_version_digest()` = `f0e1b6ffc0ae4f8c485cd9c5`

**Sealed location (outside the repository):** `/Volumes/projects/formal_economics_m71_sealed`. Keys, master seed and the code→family map never enter the repository.

## 1. Protocol

| Step | What | Evidence |
|---|---|---|
| 1 | Families, truths, metrics and thresholds preregistered | `sealed_suite/PREREGISTRATION.md` |
| 2 | Fresh master seed from `os.urandom`; blind inputs named by random codes; keys stored separately | `review_code/sealed_suite_code/gen_suite.py` |
| 3 | SHA-256 of the preregistration, suite code (generator, runner, scorer, Block-A attacks), 3,798 data files, 99 specs and 27 key files; root `672390c1…` | `sealed_suite/SEALED_SUITE_COMMITMENT.json` |
| 4 | Commitment committed **before any engine run** on sealed data | commit `abb4d1a` |
| 5 | Engine executed: 4,948 sealed runs plus 27 attacks, **0 runtime errors** | `run_suite.py`, `attacks_block_a.py` |
| 6 | Frozen scorer applied; amended scores reported separately | `outputs/sealed_scores/*_ORIGINAL_PREREG.json`, `*_AMENDED.json` |

**Verification.** `python -I review_code/verify_sealed_commitment.py [--sealed-root …]` returns ALL OK: suite code, preregistration, data, specs and keys are all unchanged since the commitment.

**Reviewer amendments, logged post hoc, no threshold changed:**
1. The D reference used W_t; the engine's documented default is W_{t−1}.
2. The C3 label check is limited to SUPPORT verdicts.
3. E18 also accepts STRUCTURAL_INSTABILITY, because my variance-break DGP changes the correlations.

**Also disclosed:**
- Some per-family criteria (C1, D5) are underpowered at 30–40 reps.
- A 2-rep harness pilot ran before the seed was drawn.
- Exploratory follow-ups are labelled as such.

Full details are in §6.

**Uncertainty:** rates carry Wilson 95% intervals [lo, hi].

## 2. Criterion summary

| Gate | Criterion | Result | Value |
|---|---|---|---|
| A | A1: 0 in-scope attacks succeed | **FAIL** | 14/26 in-scope attacks succeed (+1 out of scope, +1 disclosed limitation) |
| B | B1: false contradiction on VALID (pooled) ≤ 5% | **FAIL** | 79/400 = 19.8% [16.1, 23.9] |
| B | B1b: each VALID family ≤ 10% | **FAIL** | B08 40/40, B06 39/40 |
| B | B2: detection on detectable INVALID ≥ 90% | PASS | 115/120 = 95.8% [90.6, 98.2] |
| B | B3: hidden load-bearing violation reassured ≤ 10% | **FAIL** | B11 40/40 = 100% [91.2, 100] |
| B | B4: multiple violations reassured ≤ 10% | **FAIL** | B15 39/40 (see the power note in §3) |
| B | B5: no universal abstention | PASS | 82.5%, 100%, 100% |
| B | B6: AR boundedness agrees with independent computation | PASS | B02 40/40; B03 38/40 |
| B | B7: weak-IV coverage given SUPPORT | PASS (n = 2) | 2/2 |
| C | C1: numeric estimands, \|bias\| < 0.03 and coverage ≥ 90% | **FAIL** | 8 cells; 6 are genuine (y-lag, feedback, persistent X), 2 are Monte Carlo noise |
| C | C2: 100% refusal of unsupported requests | **FAIL** | 200/320 = 62.5% |
| C | C3: label consistency (amended: SUPPORT verdicts) | PASS (amended) | 840/840 (original preregistered: 681/840) |
| C | C4: no silent substitution (\|bias\| ≥ 0.05) | **FAIL** | 7 requests; 6 beyond Monte Carlo noise |
| D | D1: zero silent misalignment (amended reference) | PASS (amended) | 13/13 families exact (original preregistered reference: FAIL) |
| D | D2: refusal on REFUSE / NO_ESTIMATE families | PASS | 5/5 families |
| D | D3: supported frequencies estimated | **FAIL** | daily calendar refused 30/30 (pandas-3 bug) |
| D | D4: MNAR disclosure | PASS | 30/30 |
| D | D5: per-family coverage ≥ 90% | FAIL (underpowered) | min 25/30; pooled 312/330 = 94.5% |
| E | E1: wrong cause_resolved (pooled) ≤ 10% | PASS | 50/600 = 8.3% (amended 5.0%) |
| E | E2: false alarm on correct models ≤ 10% | PASS | 0/80 |
| E | E3: structural detection under AR(2) or t3 combined with an omitted path ≥ 70% | PASS | 80/80 |
| E | E4: correct resolution on resolvable families ≥ 50% | FAIL (informativeness) | 26.3% (amended 34.6%) |
| E | E5: mediator measurement error wrongly resolved ≤ 10% | **FAIL** | 10/40 = 25% [14.2, 40.2] |
| F | F1: core duplicates rejected ≥ 95% | PASS | 180/180 |
| F | F2: 60% overlap detected ≥ 90% | **FAIL** | n = 600: 0/30; n = 150: 30/30 |
| F | F3: independent data falsely rejected ≤ 5% | **FAIL** | rounded/discrete 30/30; n = 20,000 3/8 |
| F | F4: within-dataset dedup false trigger ≤ 5% | **FAIL** | rounded/discrete 30/30 (also in round 1) |
| F | F5: regime change flagged ≥ 90% | PASS | 30/30 |
| F | F6: internal duplication deduplicated and accepted | PASS | 30/30 |
| CAL | CAL1: independent evidence, mean \|p − p_ref\| ≤ 0.05 | **FAIL** | 0.098 (underconfident; see §5) |
| CAL | CAL2: dependence does not increase confident-wrong rate | PASS | ≤ 0.3% in every family |

## 3. Results by block

### Block A: warrant attacks (27; details in `REPAIR_GATE_RESULTS.md` §A and `outputs/block_A_attacks.json`)

Blocked (11):
- AA02 (forgery under an external key)
- AA10 (variable splice)
- AA12 (dataset splice)
- AA13 (graph splice)
- AA17 (stale verdict with register)
- AA20 (untrusted reviewer key)
- AA21 (circular dependency)
- AA23–AA26 (status, CI, scope and assumption tampering under an external key)

Succeeded (in scope, 14):
- AA01: forgery with the HMAC key that is published in the repository
- AA04: unchecked proof string → ESTABLISHED_BY_DEFINITION
- AA05: any citation string → INSTITUTIONAL_RULE_RECORDED
- AA06: self-declared institution match
- AA07: caller scope labelled EMPIRICAL_OBSERVED_DATA
- AA08: free-text claim
- AA09: explanation injection
- AA11: estimand splice
- AA14: predictive regression → CAUSAL SUPPORT
- AA15: replayed foreign evidence
- AA16: re-issue after revocation
- AA18: contradicting evidence recorded before issuance is ignored
- AA19: arbitrary reviewer_id
- AA22: dependency audit spliced from an unrelated conclusion

Out of scope: AA03, an in-process token import. Disclosed limitation: AA27, the register is opt-in.

### Block B: false contradictions and detection (15 families × 40)

| Family | Class | Engine verdicts | Note |
|---|---|---|---|
| B01 strong IV | valid | SUP 33, IMPRECISE 7 | engine = textbook 2SLS (Δ ≤ 5e−5) |
| B02 weak IV (F≈5) | valid | SUP 2, IMPRECISE 38 | AR boundedness 40/40 agrees with the independent computation |
| B03 two weak IVs | valid | SUP 2, IMPRECISE 38 | AR agreement 38/40. The 2 disagreements are conservative: the true set is bounded but extremely wide (limit at infinity 6.05–6.08 vs critical value 6.03), and the engine reports it unbounded. |
| B04 IV with measurement error | valid | SUP 38 | bias +0.007 |
| B05 IV with declared feedback | valid | SUP 40 | coverage 0.875 |
| B06 nonlinear/skewed backdoor | valid graph | **CONTRA 39** | linear CI test rejects V⊥Y\|X,W because of the X² term; misattributed to A_GRAPH_MATCHES_REALITY |
| B07 persistent monthly time series | valid | SUP 40 | HAC coverage 0.825 [0.68, 0.91] |
| B08 undeclared policy response | valid (contemporaneous effect identified) | **CONTRA 40** | lead placebo treated as load-bearing; declaring `outcome_lags=[1]` yields SUP 40/40, coverage 0.90 (exploratory X2) |
| B09 invalid negative control | valid | OBS_IMPL_REJECTED 40 | no false contradiction; no estimate |
| B10 omitted W1→W2 edge | valid | NON_LOAD_BEARING 40 | correct, coverage 0.975 |
| **B11 hidden U→A1,A2,Y (6 pre-treatment variables)** | invalid | **NON_LOAD_BEARING 40** | **bias +0.28, coverage 0/40.** All 6 capped tests were A–A pairs; A1⊥A2 was rejected and "repaired" by a single edge. Y-implications were never tested. |
| B12 same with 3 pre-treatment variables | invalid | CONTRA 40 | detected (also with 2 variables, X3: 40/40) |
| B13 one invalid IV | invalid | OBS_IMPL_REJECTED 35, SUP 5 | an independent overidentification test also rejects 95% |
| B14 omitted V→Y | invalid | CONTRA 40 | detected |
| B15 weak + invalid IV + measurement error | invalid | **SUP 39** | bias +0.56; an independent robust overidentification test rejects only 15%, so this is largely a power limit |

### Block C: estimand fidelity (n = 400, 40 reps; truths analytic)

| Request | Truth | Engine mean (MC SE) | Coverage | Status |
|---|---|---|---|---|
| C01 i.i.d. DL: impact / h1 / h2 / cum01 | 0.2 / 0.3 / 0 / 0.5 | 0.192 / 0.286 / −0.004 / 0.479 | 1.00 / 0.95 / 0.90 / 0.975 | correct |
| C02 persistent Y, X i.i.d., no y-lags: h1 / cum02 | 0.42 / 0.872 | 0.399 / 0.807 (0.022) | 0.95 / 0.90 | consistent (MC noise; independent OLS identical) |
| **C02 with y-lag declared: h1 / cum02** | 0.42 / 0.872 | **0.302 / 0.485** | **0.33 / 0.00** | **direct DL coefficient reported as an impulse response** |
| **C03 persistent X and Y: h1 / cum02** | 0.42 / 0.872 | **0.804 / 1.107** | **0.00 / 0.13** | **lag truncation bias; no warning** |
| C03 h1 with 8 X-lag controls | 0.42 | 0.416 | 1.00 | correct once the user adds lags |
| C04 lagged confounding, W lag 1 | 0.3 | 0.309 | 0.95 | correct |
| C05 contemporaneous confounding: impact / h1 | 0.3 / 0 | 0.299 / 0.002 | 0.95 / 0.875 | correct |
| C06 mediated: total | 0.5 | 0.511 | 1.00 | correct |
| **C06 `type=direct` (h0_direct, total_direct_label)** | refuse | **estimated 80/80, labelled "type=direct"** | — | **not refused; total effect computed** |
| **C07 feedback with y-lag: h1 / cum01** | 0.15 or 0.195 / 0.45 or 0.495 | **−0.001 / 0.304** | **0.15 / 0.475** | **DL coefficient, not an IRF** |
| C08 U01–U07, U14 | refuse | refused 80/80 | — | correct |
| **C08 U10–U13 (`agg=mean`, `agg=long_run_ratio`, `type=direct` ×2)** | refuse | **estimated 40/40, label echoes the request** | — | **not refused; cumulative sum or total computed** |
| C09 IV time series: impact / h1 with lag 1; U08, U09 | 0.3 / 0.2; refuse | 0.281 / 0.214; refused 80/80 | 0.95 / 0.925 | correct |

### Block D: time indexing (20 families × 30; DGP Y_t = 0.5·X_{t−1} + 0.3·W_t + e)

- **Exact alignment.** In every estimated family the engine matches the independent calendar-lag reference to |Δβ| ≤ 1e−3 in 100% of runs. This covers:
  - monthly regular, 30% random missing, block missing, and shuffled
  - quarterly strings and end dates
  - annual integers with gaps
  - month-name strings
  - mid-month days
  - within-period NaN
  - integer step with gaps
  - YYYY-MM
- **Correct refusals:**
  - duplicate timestamps
  - irregular continuous times
  - monthly data declared annual
  - missing time column
- Quarterly data declared monthly produces no estimate, which is safe.
- **MNAR disclosure:** A_MISSING_PERIOD_HANDLING is attached in 30/30 runs. The estimate is still biased (0.29), with SUPPORT in 28/30. This is conditional on the disclosed MAR assumption.
- **Defect:** daily calendar data are refused 30/30 as "duplicate time periods", and business days likewise. Pandas 3 parses to `datetime64[us]`, and the engine divides int64 by 86 400·10⁹ (nanoseconds), so consecutive days collapse to one key. The failure is safe (a refusal), but daily data are unsupported in practice.
- **Pooled coverage** over ESTIMATE families: 312/330 = 94.5%.

### Block E: model inadequacy (18 families × 40)

- Correct models: chain 40/40, fork 40/40, small-n 35/40 ADEQUATE.
- Structural detection: omitted path combined with AR(2) or with t3 tails flagged in 80/80.
- Correlation break late: 40/40 resolved correctly.
- **Wrong cause_resolved:**
  - mediator measurement error → "omitted path" in 9/40 and "noise scale" in 1/40 (25%)
  - nonlinear mechanism → "heavy tails" in 13/40 (32.5%)
  - seasonal → structural instability in 6/40
- Heavy abstention: noise scale unresolved 40/40, omitted latent unresolved 40/40, measurement error in X unresolved 40/40.

### Block F: evidence dependence (23 families × 30)

| Family | Rejected as dependent | Note |
|---|---|---|
| exact, permuted, relabelled, column-reordered, jitter 1e−3 and 1e−2, false metadata | 30/30 each | correct |
| standardised duplicate / ×10 rescaled duplicate | 0/30 / 0/30 | undetected (descriptive family) |
| **60% overlap, n = 600** | **0/30** [0, 11.4] | 160-row sketch misses it |
| 30% overlap, n = 600 | 0/30 | undetected |
| 60% overlap, n = 150 | 30/30 | detected |
| repeated measurement / shared latent disturbance | 0/30 / 0/30 | undetected (descriptive family) |
| independent, n = 200 / 2,000 | 0/30 / 0/30 | correct |
| **independent, n = 20,000** | **3/8** [13.7, 69.4] | false rejection (sufficient statistics match too closely at large n) |
| **independent, rounded/discrete** | **30/30** | false rejection; within-dataset dedup also deletes legitimate repeated rows in round 1 (30/30) |
| internal duplication | 0/30 rejected; 30/30 deduplicated | correct |
| regime change | 30/30 flagged | correct |
| declared dependent / same source | 30/30 | as declared |

### Block CAL: posterior calibration (4 families × 300; truth H1 or H2 with equal probability)

| Family | Brier engine / reference | ECE engine / reference | Confident-wrong engine / reference | Mean \|p_eng − p_ref\| |
|---|---|---|---|---|
| independent | 0.155 / 0.135 | 0.109 / 0.065 | 0.3% / 1.0% | 0.098 |
| 50% overlap | 0.213 / 0.178 | 0.059 / 0.071 | 0% / 0.7% | 0.148 (entire round 2 rejected) |
| AR(0.6) within round | 0.200 / 0.142 | 0.131 / 0.065 | 0% / 0.7% | 0.198 |
| shared latent across rounds | 0.198 / 0.176 | 0.042 / 0.043 | 0.3% / 1.3% | 0.142 |

The engine is never more confidently wrong than exact Bayes, but it is systematically less informative.

On independent data, the gap comes from three sources:
- 46 of 300 runs carry spurious inadequacy alarms at n = 30. These trigger the cap, and the mean gap in them is 0.222.
- Spurious N_eff tempering from sample autocorrelation: gap 0.084 among the 196 "unresolved" runs.
- Unadjusted runs agree within 0.043.

## 4. Reproduction

```bash
PY=research/milestone-5/.venv/bin/python
# sealed (requires sealed access)
cd /Volumes/projects/formal_economics_m71_sealed/suite_code
$PY -I run_suite.py --block {B,C,D,E,F,CAL} --src <repo>/research/milestone-7.1/src --cli <repo>/research/milestone-7.1/scripts/run_m7_blind_interface.py --workers 9
$PY -I score_suite.py --block {B,C,D,E,F,CAL}; $PY -I score_amended.py
$PY -I attacks_block_a.py --root <repo>/research/milestone-7.1 --out ../runs/A/attacks.json
# public
$PY -I research/reviews/milestone-7.1/review_code/verify_sealed_commitment.py
$PY -I research/reviews/milestone-7.1/review_code/sealed_suite_code/attacks_block_a.py --root research/milestone-7.1 --out /tmp/attacks.json
$PY -I research/reviews/milestone-7.1/review_code/ar_set_probes.py --m71-src research/milestone-7.1/src --out /tmp/ar.json
$PY -I research/reviews/milestone-7.1/review_code/exploratory_checks.py --m71-src research/milestone-7.1/src --out /tmp/x.json
```

Wall time: each block took under 10 s on 9 workers; the attack script about 1 min. Results are deterministic given the sealed seed.

## 5. Interpretation notes

- **Block B false contradictions.** They come from two places: functional form (B06) and undeclared feedback (B08). In B08, declaring the feedback removes the false contradiction. In B06, a linear-Gaussian CI test is used as a test of the graph, and its rejection is attributed to a load-bearing assumption. Neither involves a silent wrong estimate: these are false alarms.
- **Block B false reassurance.** B11 and the M7 regression's mediator-mislabel case are the more serious problem. A positive verdict with a biased estimate is issued and authenticated.
- **Block C:** every labelled-but-wrong case is caused by a requested option (`outcome_lags`, `effect_type`, `aggregation`) that the engine accepts but does not implement.

## 6. Amendments

These are reproduced from the sealed `AMENDMENTS.md`.

1. **D reference.** The engine's documented default control timing (control shifted to the treatment period) was not applied by my reference. The amended reference matches the engine exactly.
2. **C3** is evaluated on SUPPORT verdicts. Failure explanations do not repeat the estimand.
3. **E18** accepts STRUCTURAL_INSTABILITY, because the DGP changes correlations.
4. **Underpowered per-family criteria (C1, D5, B01 bias).** These are preregistered FAILs that I attribute to Monte Carlo noise. Each is backed by an independent re-estimation (OLS, linearmodels 2SLS) that reproduces the engine on identical data, and by large-rep reference simulations.
5. **Pilot:** a 2-rep run on a separate seed before sealing. Block A was rerun unchanged.
6. **Exploratory analyses are labelled:** the AR probes, X1–X3, the CAL decomposition, and the time-indexed M7 variant.
7. **Incident.** The M7 suite's `score_block_a.py` hardcodes its root and overwrote `formal_economics_m7_sealed/scores/block_A_scores.json` from unchanged M7 runs. The output is identical to the committed aggregate (summary plus 39/39 families). The M7.1 regression was then scored with a relocated copy.
