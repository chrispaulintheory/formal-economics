# Milestone 7 Independent Review — reproduction guide

**Verdict: REVISE.** See `MILESTONE_7_INDEPENDENT_REVIEW.md`.

## Environment
- **Python:** `research/milestone-5/.venv/bin/python` (3.13), always run with `-I`.
- **Engine under test:** an unmodified git worktree at `56ef107`, e.g. `git worktree add ../formal_economics_m7_worktrees/frozen 56ef107`. Below, `FROZEN=../formal_economics_m7_worktrees/frozen` and `PY="research/milestone-5/.venv/bin/python -I"`.
- **Run location:** all commands run from the repository root unless noted.

## A. Developer results (reproduced)
```bash
(cd $FROZEN && bash research/milestone-7/verify_all.sh)            # 27 M7 tests + historical suites
(cd $FROZEN && FULL=1 bash research/milestone-7/verify_all.sh)     # dynamic oil 15/15 + Känzig; byte-identical results
(cd $FROZEN && PYTHONHASHSEED=42 FULL=1 bash research/milestone-7/verify_all.sh)   # hash-seed invariance
```

## B. Reviewer probes (public; no sealed access needed)
| Script | Command | Output |
|---|---|---|
| Warrant attacks W01–W22 | `$PY research/reviews/milestone-7/review_code/warrant_attacks.py --m7-root $FROZEN/research/milestone-7 --out …/outputs/warrant_attacks.json` | `outputs/warrant_attacks.json` |
| Certificate plim oracle | `$PY …/review_code/certificate_audit.py --m7-src $FROZEN/research/milestone-7/src --out …/outputs/certificate_audit.json` | `outputs/certificate_audit.json` |
| Dependency-graph probes | `$PY …/review_code/dependency_graph_audit.py --m7-src $FROZEN/research/milestone-7/src --out …/outputs/dependency_graph_audit.json` | `outputs/dependency_graph_audit.json` |
| EIG oracle | `$PY …/review_code/eig_audit.py --m7-src $FROZEN/research/milestone-7/src --cli-dir $FROZEN/research/milestone-7/scripts --out …/outputs/eig_audit.json` | `outputs/eig_audit.json`, `.log` |
| v7.0.0 / v7.0.1 crossover | `$PY …/review_code/crossover_v700_v701.py --src <variant src parent> --label <A_v700…E_v701> --out …/outputs/crossover/<label>.json` | `outputs/crossover/*.json` |

**Crossover variants.** Each variant is a copy of `research/milestone-7/src`:

| Variant | Source |
|---|---|
| A | `a135d83` |
| E | `56ef107` |
| B | E with the two v7.0.1 thresholds reverted (0.16→0.14, 0.10→0.18), so only `or→and` changes |
| C | A with `or→and` and 0.14→0.16 |
| D | A with only 0.18→0.10 |

All three changes are in `inadequacy/diagnostics.py`, Stage 6.

## C. Sealed blind validation (sealed access required)
The sealed suite is held outside this public repository at the reviewer's location (`formal_economics_m7_sealed/`). It contains the generators, data, hidden keys, runners, scorers and crossover variant engines. This repository contains only:

| File | Purpose |
|---|---|
| `sealed_suite/SEALED_SUITE_COMMITMENT.json` | Hash commitment (root `7e4b65de…`), committed in `b2c5372` before any engine execution |
| `sealed_suite/PREREGISTRATION.md` | Preregistration (copy) |
| `sealed_suite/AMENDMENTS.md` | Amendments (copy) |
| `outputs/sealed_scores/*.json` | Aggregate scores (no per-world truth) |

With access:
```bash
SEALED=/path/to/formal_economics_m7_sealed
$PY review_code/verify_sealed_commitment.py $SEALED sealed_suite/SEALED_SUITE_COMMITMENT.json  # → all OK
$PY $SEALED/suite_code/run_block_a.py      # 7,250 audits (≈ 9 workers)
$PY $SEALED/suite_code/run_block_bce.py    # Blocks B, C, E + variants
$PY $SEALED/suite_code/score_block_a.py && $PY $SEALED/suite_code/score_block_bce.py
$PY review_code/iv_coverage_replication.py $SEALED outputs/iv_coverage_replication.json
$PY review_code/eig_blockB_library_check.py $SEALED/data/B/<world>.spec.json $FROZEN/research/milestone-7/src $FROZEN/research/milestone-7/scripts outputs/eig_blockB_library_check.json
```

## D. Reproduced vs inspected
- **Reproduced (reviewer ran code):**
  - every number in the eight reports, unless it is marked otherwise
  - all developer headline results
  - all sealed results
  - all probes in section B
- **Inspected only (code or documents read, not independently exercised):**
  - composite/cycle handling (M6-R14)
  - the synonym normalizer (M5-R10)
  - the M6 fiscal withdrawals and Känzig wording (`1fffcd3`)
  - the source-level root causes named in the warrant and estimation reports (`auditor.py`, `verdicts.py`, `diagnostics.py`, `sequential.py`)
  - the mixture-tempering constant

## E. File map
| Path | Contents |
|---|---|
| `MILESTONE_7_INDEPENDENT_REVIEW.md` | Verdict, foundational failures, §24 gate, 21 answers |
| `MILESTONE_6_RESOLUTION_AND_PROTOCOL_AUDIT.md` | Reproduction ledger, chronology, classifications |
| `SCIENTIFIC_WARRANT_AND_EVIDENCE_AUDIT.md` | Warrant attacks, digest, dependency graph |
| `ESTIMATION_IDENTIFICATION_AND_ASSUMPTION_AUDIT.md` | Timing, certificates, coverage, assumption tests |
| `SEALED_BLIND_VALIDATION_RESULTS.md` | Sealed Blocks A/B/C/E |
| `EXPERIMENT_DESIGN_AND_SEQUENTIAL_LEARNING_AUDIT.md` | EIG, selection, sequential |
| `DYNAMIC_OIL_AND_MODEL_INADEQUACY_AUDIT.md` | Oil, crossover, inadequacy, Känzig |
| `MILESTONE_8_RECOMMENDATION.md` | Repair gate and the single M8 problem |
| `review_code/` | Independent reviewer code |
| `outputs/` | Machine-readable results |
| `sealed_suite/` | Public commitment, preregistration, amendments |
