# Milestone 6 Resolution and Protocol Audit — Milestone 7

Scope: brief §3–§5.
- independent reproduction
- development chronology
- classification of every M6 resolution (`research/milestone-7/MILESTONE_6_REVIEW_RESOLUTION.md`) and of the remaining M5 findings

Classification vocabulary, as in the brief:
- **RESOLVED** (fully)
- **PARTIAL**
- **SUPERFICIAL**
- **ACK-UNRESOLVED** (correctly acknowledged but unresolved)
- **INCORRECT** (incorrectly resolved)
- **NEW-DEFECT** (replaced by a new defect)

Basis key:
- **R** = reproduced by the reviewer
- **S** = sealed fresh-world evidence
- **I** = inspected only

## 1. Reproduction ledger

| Item | Command (repo root unless noted) | Result | Basis |
|---|---|---|---|
| M7 test suite | `bash research/milestone-7/verify_all.sh` | 27/27 pass (24 s) | R |
| Historical M6 / M5 / M4 suites | same script, step 2 | 18/18, 16/16 and 4/4 pass; M5 structural audit 12/12; prospective scorer self-test 84/84 | R |
| v7.0.1 dynamic oil, 15/15 | `FULL=1 bash research/milestone-7/verify_all.sh`, in worktree `formal_economics_m7_worktrees/frozen` | 15/15; results byte-identical to the committed files (79 s) | R |
| Hash-seed reproducibility | same, PYTHONHASHSEED 0 vs 42 | Byte-identical. Also byte-identical on fresh sealed worlds (Blocks C and E, 5 Block-A families). | R, S |
| v7.0.0 14/15 | engine at `a135d83` with the same scoring | Reproduced exactly (s10 = 0.20) | R |
| Fixed M6-vs-M7 regression comparison | `run_fixed_regression_comparison.py --reps 30` | Byte-identical | R |
| Blind CLI (6 modes) | sealed suite via the CLI's own parsers; 20 reps through the CLI binary | Runs without truth; CLI ≡ API 20/20 | R, S |
| Prospective register 0210958 | `verify_all.sh` step 3 | Byte-identical | R |
| Review documents preserved | `git diff f55e953 HEAD -- research/reviews/` (at 56ef107) | Empty | R |
| Känzig numbers | via FULL=1 | Match the reviewer's M6 independent proxy-SVAR within 0.05 F | R |
| Developer adversarial suite "13/13 blocked" | in the pytest run | Reproduced **as tests**. Their generality is refuted by 22/22 reviewer attacks (see the warrant audit). | R |

**Note for the future.** `verify_all.sh` step 5 fails on any commit that *adds* a review document, because it diffs the whole `research/reviews/` tree against `f55e953`. It should check only that existing review files are unchanged.

## 2. Chronology

| Commit | Content | Finding |
|---|---|---|
| `1fffcd3` | M6 errata, withdrawals and qualifications; roadmap | Documentation only. The Känzig, fiscal and language qualifications are accurate (I). |
| `a135d83` | Core warrant architecture, repairs, 25 tests, **frozen oil protocol before evaluation** | Freeze order verified: the protocol YAML and criteria predate the results (R). |
| `56ef107` | v7.0.0 results preserved; diagnostics fix → v7.0.1; regression comparison; CLI; reports | The fix was evaluated on identical seeds and criteria (R). **The description is incomplete:** it says "single-line, ONLY or→and" when the commit changes two lines, an operator and two thresholds. On the frozen protocol the operator alone explains the gain (crossover, R). On fresh worlds the undisclosed thresholds change outcomes (S). |

The M6-R11 lesson was learned for the *protocol* (no simultaneous generator changes, and hash-seed determinism). It was not fully learned for *disclosure*.

## 3. M6 findings

| ID | Developer claim | Reviewer evidence | Classification |
|---|---|---|---|
| **M6-R01** lag bug | TimingSpec; contemporaneous default; declared lags only | The contemporaneous backdoor now has coverage 0.98 (S). Declared lags, mediators and colliders are handled correctly (S). **However:** the declared `estimand_kind` is silently ignored (CW 83%, S), and lags are applied by row with no time index (CW 95% with missing periods, S). | **PARTIAL + NEW-DEFECT** |
| **M6-R02** weak IV contradicted | weak-ID status plus exact AR | F≈4: CONTRA 1.3%, AR coverage 0.98. Very weak null: SUPPORT 3.5% (S). Residual problem: coverage *given* SUPPORT is 0.63 (S, exploratory). | **RESOLVED** (with an inference limitation) |
| **M6-R03** measurement error contradicted | attenuation status separated | CONTRA 0.7%, coverage 0.94 (S) | **RESOLVED** |
| **M6-R04** feedback contradicted | feedback modelled in certificate and tests | Declared IV shifter: SUPPORT 100%, coverage 0.955 (S). Declared backdoor: NOT_ID 100% (S). Undeclared feedback: detected 96% (S). | **RESOLVED** |
| **M6-R05** vacuous Z3; graph "verified" | SymPy B(G) check; graph never verified | Independent plim oracle agrees on 25/27 graph pairs; both disagreements are conservative or generic-by-design (R). The engine never establishes graph reality (S). | **RESOLVED** |
| **M6-R06** dependency graph | exact ablation; consistent derived nodes; drives verdicts | Truncation is fixed (R). New defects (R): orphan conclusions count as established; derived nodes bypass by default, contrary to the docstring; the tier comes from unused branches. The function `derive_conclusion_support_status` "consumed by issue_scientific_verdict" does not exist, and the dependency audit is optional (W22). | **PARTIAL** |
| **M6-R07** evidence handling, FDR | evidence history, BH-FDR, power | History, FDR and power exist (I/R). Status recomputation is partial (W11, W17), and nothing can be revoked (W20). Six valid-design families are falsely contradicted at 99–100% through wrong attribution (S). | **NEW-DEFECT** (false contradictions by attribution replace false contradictions by multiplicity) |
| **M6-R08** missing-mechanism flag | 5-stage nuisance-robust diagnosis | Nuisance false alarms are gone (S). Resolved-cause overclaim: 52.8% wrong (S). Serial dependence masks structure 50/50 (S). The measurement class is never produced (S). | **PARTIAL + NEW-DEFECT** |
| **M6-R09** EIG bias | disjoint draws, CRN, MC SE | The identical-hypothesis bias is fixed (R). The estimator is consistent, with seed sd 0.07–0.10 bits and default-draw bias of −13% (robust) to +0.25 bits (nominal). Robust EIG collapses to 0 against an oracle 0.40 (R, S). "Unbiased" and "relabel invariant" are overstated. | **PARTIAL** |
| **M6-R10** BOED ignores assumptions; sequential flaws | assumption items, robust EIG, dedup, N_eff, mixture | Mixture protection is real: 0/111 confident after a failed IV (S). N_eff handles AR rows (S). Selection beats baselines (S). **Deduplication is defeated by permutation, relabelling and jitter in 30/30 each (S).** Out-of-library truth: 22.5% confidently wrong; invalid intervention: 30% (S). | **PARTIAL** (dedup: **SUPERFICIAL**) |
| **M6-R11** crossover; hash seeds | erratum; deterministic sorting | Hash-seed determinism holds (R, S). The M7 fix description repeats an undisclosed-change pattern on a smaller scale. | **RESOLVED** (documentation caveat) |
| **M6-R12** Känzig "exact reproduction" | qualified; both F statistics; censoring | Numbers match the independent replication within 0.05 (R); the language is corrected (I). | **RESOLVED** |
| **M6-R13** fiscal "confirmation"; language | withdrawn or qualified; synonym canonicalization | Documentation is withdrawn and qualified (I). The hypothetical-design guard is a caller flag, and a relabelled fiscal design passes as empirical (W19, R). | **PARTIAL** (documentation resolved; enforcement superficial) |
| **M6-R14** composite halving; TOST margin; rejected IVs | full-scale unique edges; warning; verified IVs only | Verified-IV-only estimation confirmed: the certificate rejects Z2 and the audit uses Z1 (R). The TOST warning is present (I). Composite and cycle error: tests pass, not independently probed (I). | **RESOLVED** (composite: I) |

## 4. Remaining M5 findings

| ID | M7 claim | Reviewer evidence | Classification |
|---|---|---|---|
| M5-R01 blind interface | 6-mode frozen CLI | Runs truth-free; CLI ≡ API. CLI `audit` defaults simulated data to `empirical_observed` (W14). | **RESOLVED** (provenance-default caveat) |
| M5-R02 false contradictions | multiple repairs | New false-contradiction families at 99–100% (S) | **NEW-DEFECT** |
| M5-R03 weak IV | AR route | as M6-R02 | **RESOLVED** |
| M5-R05 Z3 vacuity, graph verified | SymPy | as M6-R05 | **RESOLVED** |
| M5-R07 answer leakage | removed | No leakage channel exists in the CLI inputs, and the sealed run used neutral codes (I/S) | **RESOLVED** |
| M5-R10 synonyms | ontology normalizer | Tests pass; not independently probed | **ACK** (I) |
| M5-R12 classical error contradicted 2SLS | separated | as M6-R03 | **RESOLVED** |
| M5-R13 non-specific outside-library flag | 5-stage diagnosis | Out-of-library truth is labelled "incorrect parameter values (resolved)" 37/40, with 22.5% confidently wrong (S) | **PARTIAL** (the direction of the error has flipped) |
| M5-R18 Cinelli–Hazlett on lagged regression | contemporaneous | `cinelli_hazlett` is computed on the same regression as β (I, from audit output) | **RESOLVED** |

## 5. Summary
- **Genuinely resolved, with fresh-world evidence:**
  - weak-IV, measurement-error and feedback false contradictions
  - vacuous certificates, and graph reality marked "verified"
  - the lag bug for declared timing
  - Känzig language
  - hash-seed determinism
  - verified-instrument filtering
- **Partially resolved:** dependency graph, EIG, BOED and sequential updating, inadequacy, fiscal enforcement.
- **Superficial:** dataset deduplication.
- **Replaced by new defects:**
  - false-contradiction attribution (M5-R02, M6-R07)
  - silent estimand substitution and row-order timing (M6-R01)
  - resolved-cause overclaim in inadequacy (M6-R08)
