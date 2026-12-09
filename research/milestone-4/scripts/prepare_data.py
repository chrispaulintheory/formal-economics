"""Validate and prepare leak-free quarterly panels and ontology outputs (offline)."""
import json
import sys
from pathlib import Path

M4 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(M4 / "src"))

from m4.data.prepare import prepare_all

if __name__ == "__main__":
    summary = prepare_all(M4 / "data")
    print(json.dumps(summary, indent=2))
