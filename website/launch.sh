#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
VENV_PY="$REPO_ROOT/research/milestone-5/.venv/bin/python"

echo "=== Formal Economics — The Economic Discovery Lab ==="
python3 "$SCRIPT_DIR/scripts/sync_research_data.py"

if [[ "${1:-}" == "--dev" ]]; then
  BRIDGE_PID=""
  cleanup() {
    if [[ -n "$BRIDGE_PID" ]]; then
      kill "$BRIDGE_PID" 2>/dev/null || true
    fi
  }
  trap cleanup EXIT INT TERM
  if [[ -x "$VENV_PY" ]]; then
    echo "Starting Milestone 7 Python bridge on http://127.0.0.1:8765 ..."
    PYTHONHASHSEED=0 "$VENV_PY" "$SCRIPT_DIR/server/m7_bridge.py" &
    BRIDGE_PID=$!
  fi
  echo "Starting Vite dev server on http://127.0.0.1:5173 ..."
  cd "$SCRIPT_DIR"
  exec pnpm run dev:ui
fi

if [[ ! -d "$SCRIPT_DIR/dist" ]]; then
  echo "Building frontend bundle..."
  (cd "$SCRIPT_DIR" && pnpm run build)
fi

if [[ -x "$VENV_PY" ]]; then
  echo "Serving complete website + LIVE Milestone 7 Python research engine at:"
  echo "  http://127.0.0.1:8765"
  exec env PYTHONHASHSEED=0 "$VENV_PY" "$SCRIPT_DIR/server/m7_bridge.py"
else
  echo "Note: research/milestone-5/.venv not found; launching frontend in standalone browser mode on http://127.0.0.1:4173 ..."
  cd "$SCRIPT_DIR"
  exec pnpm run preview
fi
