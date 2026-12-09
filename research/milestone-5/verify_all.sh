#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
PY="$ROOT/research/milestone-5/.venv/bin/python"
export MPLCONFIGDIR="/tmp/mpl-cache"

echo "=== [1/5] Verifying Milestone 5 Core, Compiler (C1-C5), 12 M3 Solver Cases & End-to-End Tests ==="
"$PY" -m pytest "$ROOT/research/milestone-5/tests/" -v

echo "=== [2/5] Verifying Immutable Milestone 4 Register (0210958) & Prospective Scorer Self-Test ==="
"$PY" "$ROOT/research/milestone-5/scripts/score_prospective_cli.py" --self-test

echo "=== [3/5] Verifying Structural Compiler & Disagreement Analysis Outputs ==="
"$PY" "$ROOT/research/milestone-5/scripts/run_structural_verification_audit.py"
"$PY" "$ROOT/research/milestone-5/scripts/run_economic_disagreement_analysis.py"

if [[ "${FULL:-0}" == "1" ]]; then
  echo "=== [4/5] FULL=1: Re-running Synthetic Suite (288 runs + sweeps), Discovery Power, Empirical Repairs & Real-World Case Study ==="
  "$PY" "$ROOT/research/milestone-5/scripts/run_synthetic_experiments.py"
  "$PY" "$ROOT/research/milestone-5/scripts/run_discovery_power.py"
  "$PY" "$ROOT/research/milestone-5/scripts/run_empirical_repairs.py"
  "$PY" "$ROOT/research/milestone-5/scripts/run_real_world_case_study.py"
  "$PY" "$ROOT/research/milestone-5/scripts/run_m4_exposed_diagnostic.py"
else
  echo "=== [4/5] Fast mode: verifying all committed JSON result artifacts exist (use FULL=1 to re-run) ==="
  for f in \
    synthetic_identification_results.json \
    synthetic_identification_results_v5_0_0.json \
    m4_exposed_diagnostic_regression.json \
    discovery_power_results.json \
    empirical_repairs_results.json \
    real_world_oil_case_study.json \
    structural_verification_audit.json \
    economic_disagreement_analysis.json \
    prospective_evaluation_ledger.jsonl; do
    test -s "$ROOT/research/milestone-5/results/$f" || { echo "MISSING: $f"; exit 1; }
  done
  echo "All 9 machine-readable Milestone 5 result files verified present and non-empty."
fi

echo "=== [5/5] Verifying Milestone 4 Review Revision Tests Remain Green & Review Folder Untouched ==="
"$ROOT/research/milestone-4/.venv/bin/pytest" "$ROOT/research/milestone-4/tests/test_m4_review_revisions.py" -q
echo "=== MILESTONE 5 VERIFICATION PASSED ==="
