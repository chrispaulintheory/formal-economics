"""Compare regenerated Milestone 6 result JSONs against the committed versions.

Usage:
  python reproduction_compare.py <committed_dir> <regenerated_dir> <out_json> [--runs N]

Reports, for every result file, the number of leaf values that differ, ignoring
fields that are inherently non-deterministic (runtime, timestamps, absolute paths).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

IGNORE_KEYS = {"runtime_seconds", "generated_at", "generated_utc", "timestamp", "run_timestamp_utc"}
FILES = [
    "results/m6_synthetic_evaluation_results.json",
    "results/m6_oil_discrimination_results.json",
    "results/m6_language_and_fiscal_design.json",
    "data/m6_oil_data_manifest.json",
]


def leaves(obj, path=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in IGNORE_KEYS:
                continue
            yield from leaves(v, f"{path}/{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from leaves(v, f"{path}[{i}]")
    else:
        yield path, obj


def compare(a, b):
    la, lb = dict(leaves(a)), dict(leaves(b))
    diffs = []
    for k in sorted(set(la) | set(lb)):
        va, vb = la.get(k, "<missing>"), lb.get(k, "<missing>")
        if va != vb:
            if isinstance(va, str) and isinstance(vb, str) and ("/Volumes/" in va or "/Volumes/" in vb):
                continue  # absolute path differences between worktrees
            diffs.append({"path": k, "committed": va, "regenerated": vb})
    return len(la), diffs


def main():
    committed, regen, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    report = {}
    for f in FILES:
        a = json.loads((committed / f).read_text())
        b = json.loads((regen / f).read_text())
        n, diffs = compare(a, b)
        report[f] = {"n_leaf_values": n, "n_differing": len(diffs), "first_differences": diffs[:25]}
        print(f"{f}: {len(diffs)}/{n} leaf values differ")
    out.write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
