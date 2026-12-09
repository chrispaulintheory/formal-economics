#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
PY="${ROOT_DIR}/research/milestone-5/.venv/bin/python"
PYTEST="${ROOT_DIR}/research/milestone-5/.venv/bin/pytest"
TMP_OUT="$(mktemp -d)"
trap 'rm -rf "$TMP_OUT"' EXIT

echo "=== [1/6] Running Milestone 7.1 full pytest suite (baseline + Repairs A-F) ==="
"$PYTEST" "${ROOT_DIR}/research/milestone-7.1/tests" -q

echo "=== [2/6] Running Claude dependency_graph_audit.py (8 probes) ==="
"$PY" -I "${ROOT_DIR}/research/reviews/milestone-7/review_code/dependency_graph_audit.py" \
  --m7-src "${ROOT_DIR}/research/milestone-7.1/src" \
  --out "${TMP_OUT}/dep_audit.json"

echo "=== [3/6] Running Claude certificate_audit.py (27 graph oracle cases) ==="
"$PY" -I "${ROOT_DIR}/research/reviews/milestone-7/review_code/certificate_audit.py" \
  --m7-src "${ROOT_DIR}/research/milestone-7.1/src" \
  --out "${TMP_OUT}/cert_audit.json"

echo "=== [4/6] Running Claude warrant_attacks.py (22 attacks; W20 revocation tested via VerdictRegister in pytest) ==="
"$PY" -I "${ROOT_DIR}/research/reviews/milestone-7/review_code/warrant_attacks.py" \
  --m7-root "${ROOT_DIR}/research/milestone-7.1" \
  --out "${TMP_OUT}/warrant_attacks.json"

echo "=== [5/6] Verifying FormalGen exploratory PoC tests ==="
"$PYTEST" "${ROOT_DIR}/research/formalgen-investigation/poc/test_economic_composition_poc.py" -q

echo "=== [6/6] Verifying frozen milestones (M5-M7), reviews, and prospective register (0210958) are untouched ==="
DIFF_FROZEN="$(git -C "$ROOT_DIR" diff 713ec72 -- research/milestone-7 research/reviews research/milestone-6 research/milestone-5)"
if [ -n "$DIFF_FROZEN" ]; then
  echo "ERROR: Frozen milestones or review artifacts were modified!"
  exit 1
fi
DIFF_REG="$(git -C "$ROOT_DIR" diff 0210958 -- research/milestone-4/PROSPECTIVE_FORECAST_REGISTER.md research/milestone-4/results/prospective_forecasts.csv research/milestone-4/results/prospective_forecasts.json)"
if [ -n "$DIFF_REG" ]; then
  echo "ERROR: Prospective forecast register (0210958) was modified!"
  exit 1
fi
echo "OK: Frozen M7, reviews, and prospective forecast register 0210958 are byte-identical."
echo "=== Milestone 7.1 developer verification COMPLETE (awaiting independent sealed review by Claude) ==="
