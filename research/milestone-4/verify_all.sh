#!/usr/bin/env bash
# Milestone 4: Reproducible verification script.
# Usage (from repository root):
#   bash research/milestone-4/verify_all.sh          # Fast (~50s, offline): data prep, pytest suite, manifest & artifact checks
#   FULL=1 bash research/milestone-4/verify_all.sh   # Full (~8m, offline): also re-runs synthetic worlds, US & 6-country tournaments, discovery
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
M4="$ROOT/research/milestone-4"
PY="$M4/.venv/bin/python"
PT="$M4/.venv/bin/pytest"
step() { printf '\n=== %s\n' "$*"; }

step "1. Offline data validation & leak-free quarterly panel preparation"
$PY "$M4/scripts/prepare_data.py" >/dev/null
echo "Data validation & accounting checks PASSED (6 economies + 52 ALFRED vintages + SPF)"

step "2. Milestone 4 core & post-review revision pytest suites"
$PY "$M4/scripts/run_multiple_testing.py" >/dev/null
$PT -v "$M4/tests/test_m4_core.py" "$M4/tests/test_m4_review_revisions.py"

step "3. Verify all frozen configs, machine-readable results, and required reports exist"
for f in \
  MILESTONE_3_REVIEW_RESOLUTION.md \
  MILESTONE_4_REVIEW_RESOLUTION.md \
  EMPIRICAL_DATA_AND_MEASUREMENT.md \
  EXPERIMENTAL_PROTOCOL.md \
  MECHANISM_LIBRARY_AND_MODEL_COMPILER.md \
  MODEL_TOURNAMENT_RESULTS.md \
  SYNTHETIC_WORLD_RESULTS.md \
  AUTOMATED_DISCOVERY_AND_EVIDENCE.md \
  PROSPECTIVE_FORECAST_REGISTER.md \
  MILESTONE_4_HANDOFF_FOR_REVIEW.md \
  DECISION_LOG.md \
  configs/protocol_frozen.yaml \
  configs/models_frozen.yaml \
  configs/mechanisms_frozen.yaml \
  data/data_manifest.json \
  results/synthetic_results.json \
  results/dev_validation_pre2020.json \
  results/tournament_us_results.json \
  results/ablation_us_results.json \
  results/multiple_testing_summary.json \
  results/measurement_sensitivity_us.json \
  results/tournament_cross_country_results.json \
  results/discovery_results.json \
  results/evidence_register.json \
  results/prospective_forecasts.json \
  results/prospective_forecasts.csv; do
  test -s "$M4/$f" || { echo "MISSING OR EMPTY: $f"; exit 1; }
done
echo "All 9 reports, frozen configs, data manifest, and machine-readable results verified present."

step "4. Verify blind-control CLI on a quick exported sample"
TMP_CSV="$(mktemp /tmp/m4_blind_smoke_XXXX.csv)"
TMP_OUT="$(mktemp /tmp/m4_blind_out_XXXX.json)"
$PY -c "
import sys; sys.path.insert(0, '$M4/src')
from m4.synthetic.worlds import _build_synthetic_panel
df, _ = _build_synthetic_panel('supply_driven', seed=99)
df.to_csv('$TMP_CSV')
"
$PY "$M4/scripts/run_blind_control.py" --data "$TMP_CSV" --label smoke_supply --eval-start 2018Q4 --eval-end 2025Q2 --mode conditional --out "$TMP_OUT" >/dev/null
$PY -c "
import json
v = json.loads(open('$TMP_OUT').read())
assert v['identification_status'] == 'MECHANISM_RECOVERED_IN_SYNTHETIC_WORLD', v
assert v['top_family'] == 'SUPPLY', v
print('Blind-control CLI smoke test PASSED:', v['top_model'], v['identification_status'])
"
rm -f "$TMP_CSV" "$TMP_OUT"

if [ "${FULL:-0}" = "1" ]; then
  step "5. Full offline re-computation (synthetic, US tournament, cross-country, discovery)"
  $PY "$M4/scripts/run_synthetic.py"
  $PY "$M4/scripts/run_us_tournament.py"
  $PY "$M4/scripts/run_cross_country.py"
  $PY "$M4/scripts/run_discovery_and_evidence.py"
fi

step "Milestone 4 verification complete"
