#!/usr/bin/env bash
# Milestone 3: re-run every check behind the reports. From the repository root:
#   bash research/milestone-3/verify_all.sh            (fast: ~5 min, no network)
#   FULL=1 bash research/milestone-3/verify_all.sh     (also re-solves all models and the discovery enumeration: ~15 min)
# Data are not re-downloaded; run research/milestone-3/forecast/fetch_data.py for that (network).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
export PATH="/Volumes/projects/.elan/bin:$PATH"
PY="python3 -I"
step() { printf '\n=== %s\n' "$*"; }

step "Lean: default library, experimental modules, axiom audit"
cd "$ROOT/lean"; AX="$(mktemp)"
lake build
lake build FormalEconomics.Experimental.Disagreement FormalEconomics.Experimental.JointModel
lake env lean scripts/PrintAxiomsExperimental.lean | tee "$AX" >/dev/null
if grep -E "sorryAx|native_decide|Lean.ofReduceBool" "$AX"; then echo "FORBIDDEN AXIOM"; exit 1; fi
if grep -rnE "^\s*(axiom|sorry|admit)\b|native_decide" FormalEconomics/Experimental; then echo "FORBIDDEN TOKEN"; exit 1; fi
echo "axioms used: $(grep -oE '\[[^]]*\]' "$AX" | tr -d '[]' | tr ',' '\n' | sed 's/ //g' | sort -u | tr '\n' ' ')"

step "Milestone 2 records: corpus, claims checker, mutation tests"
cd "$ROOT/research/milestone-2"
$PY tools/locate_corpus.py | tail -1
$PY tools/check_claims.py | tail -1
$PY tools/test_check_claims.py | tail -1

step "Milestone 3: mechanism library, controls, forecast scoring, revision regression tests"
cd "$ROOT/research/milestone-3"
$PY mechanisms/check_library.py | head -1
$PY controls/run_controls.py
$PY forecast/score.py >/dev/null && echo "forecast/results.json regenerated"
$PY tests/test_m3_revisions.py
git -C "$ROOT" diff --stat -- research/milestone-3/forecast/results.json research/milestone-3/controls/results.json

if [ "${FULL:-0}" = "1" ]; then
  step "Models (exact; slow) and discovery enumeration"
  $PY models/run_comparison.py
  $PY discovery/enumerate_closures.py
  git -C "$ROOT" diff --stat -- research/milestone-3/models/results research/milestone-3/discovery
fi
step "done"
