#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
PY="$ROOT/research/milestone-5/.venv/bin/python"
export MPLCONFIGDIR="/tmp/mpl-cache"
export PYTHONHASHSEED=0

echo "=== [1/6] Running Milestone 7 Pytest Suite (Adversarial Warrants, Timing/Estimators, SymPy Certificates, Auditing, Unbiased BOED, Inadequacy, Blind CLI) ==="
"$PY" -m pytest "$ROOT/research/milestone-7/tests/" -v

echo "=== [2/6] Running Milestone 6 + Milestone 5 + Milestone 4 Verification Suites (fast mode, preserving all historical outputs) ==="
FULL=0 bash "$ROOT/research/milestone-6/verify_all.sh"

echo "=== [3/6] Verifying Prospective Forecast Register (commit 0210958) Byte-Identity ==="
DIFF_0210958="$(git -C "$ROOT" diff 0210958 HEAD -- \
  research/milestone-4/PROSPECTIVE_FORECAST_REGISTER.md \
  research/milestone-4/results/prospective_forecasts.csv \
  research/milestone-4/results/prospective_forecasts.json)"
if [[ -n "$DIFF_0210958" ]]; then
  echo "ERROR: Prospective forecast register at 0210958 was modified!"
  exit 1
fi
echo "Register 0210958 byte-identity verified."

if [[ "${FULL:-0}" == "1" ]]; then
  echo "=== [4/6] FULL=1: Regenerating Dynamic Oil Integration, Hash-Seed Bit-Identity Check, and M6-vs-M7 Fixed Regression Comparison ==="
  "$PY" "$ROOT/research/milestone-7/scripts/run_dynamic_oil_evaluation.py" \
    --out "$ROOT/research/milestone-7/results/m7_dynamic_oil_results.json"
  PYTHONHASHSEED=42 "$PY" "$ROOT/research/milestone-7/scripts/run_dynamic_oil_evaluation.py" \
    --out "/tmp/m7_dynamic_oil_hash42_verify.json"
  diff -q "$ROOT/research/milestone-7/results/m7_dynamic_oil_results.json" "/tmp/m7_dynamic_oil_hash42_verify.json"
  echo "Bit-identical reproducibility across PYTHONHASHSEED=0 and 42 verified."
  "$PY" "$ROOT/research/milestone-7/scripts/run_fixed_regression_comparison.py" \
    --reps 30 --out "$ROOT/research/milestone-7/results/m7_fixed_regression_comparison.json"
else
  echo "=== [4/6] Fast mode: verifying all committed Milestone 7 machine-readable artifacts exist (use FULL=1 to regenerate) ==="
  for f in \
    configs/m7_dynamic_oil_protocol_frozen.yaml \
    results/m7_dynamic_oil_results_v7_0_0.json \
    results/m7_dynamic_oil_results.json \
    results/m7_fixed_regression_comparison.json; do
    test -s "$ROOT/research/milestone-7/$f" || { echo "MISSING: $f"; exit 1; }
  done
  echo "All Milestone 7 machine-readable artifacts verified present and non-empty."
fi

echo "=== [5/6] Verifying Independent Review Directories Remain Strictly Untouched ==="
test -f "$ROOT/research/reviews/milestone-6/MILESTONE_6_INDEPENDENT_REVIEW.md"
test -f "$ROOT/research/reviews/milestone-5/MILESTONE_5_INDEPENDENT_REVIEW.md"
test -f "$ROOT/research/reviews/milestone-4/MILESTONE_4_INDEPENDENT_REVIEW.md"
REV_DIFF="$(git -C "$ROOT" diff f55e953 HEAD -- research/reviews/)"
if [[ -n "$REV_DIFF" ]]; then
  echo "ERROR: Independent review directory was modified!"
  exit 1
fi
echo "Independent review directories verified untouched since f55e953."

echo "=== [6/6] MILESTONE 7 VERIFICATION PASSED ==="
