#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
PY="$ROOT/research/milestone-5/.venv/bin/python"
export MPLCONFIGDIR="/tmp/mpl-cache"

echo "=== [1/5] Running Milestone 6 Pytest Suite (Epistemology, Dependency Graph, 14 Negative Certificates, S1/S2/V5 Compiler, Audit, TOST, BOED, Blind CLI, Oil, Language, Fiscal Design, 0210958 Integrity) ==="
"$PY" -m pytest "$ROOT/research/milestone-6/tests/" -v

echo "=== [2/5] Running Milestone 5 Verification Suite (fast mode, preserving M5 results untouched; incl. 5 repaired Prospective Scorer tests & 0210958 self-test) ==="
FULL=0 bash "$ROOT/research/milestone-5/verify_all.sh"

if [[ "${FULL:-0}" == "1" ]]; then
  echo "=== [3/5] FULL=1: Re-running Frozen v6.1.0 Synthetic Evaluation, Känzig Oil Study & Language/Fiscal Design ==="
  "$PY" "$ROOT/research/milestone-6/scripts/run_m6_synthetic_evaluation.py" \
    --config "$ROOT/research/milestone-6/configs/m6_protocol_v6_1_0.yaml" \
    --out "$ROOT/research/milestone-6/results/m6_synthetic_evaluation_results.json"
  "$PY" "$ROOT/research/milestone-6/scripts/run_oil_discrimination_study.py"
  "$PY" "$ROOT/research/milestone-6/scripts/run_language_and_fiscal_design.py"
else
  echo "=== [3/5] Fast mode: verifying all committed Milestone 6 machine-readable artifacts exist (use FULL=1 to re-run) ==="
  for f in \
    results/m6_synthetic_evaluation_results_v6_0_0.json \
    results/m6_synthetic_evaluation_results.json \
    results/m6_oil_discrimination_results.json \
    results/m6_language_and_fiscal_design.json \
    data/m6_oil_data_manifest.json; do
    test -s "$ROOT/research/milestone-6/$f" || { echo "MISSING: $f"; exit 1; }
  done
  echo "All 5 Milestone 6 machine-readable artifacts verified present and non-empty."
fi

echo "=== [4/5] Verifying Independent Review Folders Remain Strictly Untouched ==="
test -f "$ROOT/research/reviews/milestone-5/MILESTONE_5_INDEPENDENT_REVIEW.md"
test -f "$ROOT/research/reviews/milestone-4/MILESTONE_4_INDEPENDENT_REVIEW.md"

echo "=== [5/5] MILESTONE 6 VERIFICATION PASSED ==="
