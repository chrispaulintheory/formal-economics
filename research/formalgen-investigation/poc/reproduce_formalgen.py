"""Offline reproduction driver for FormalGen (github.com/lamm-mit/FormalGen).

Reproduces:
  1. Manifest SHA-256 verification of `examples/sunflower_bamboo` (16 files)
  2. Exact path vs. frozen reference evaluation & discovery ratios (2.4603x rigidity)
  3. Archived CalculiX FEA `.dat` replay (2.4471x rigidity, +0.68% / +0.14% error)
  4. Lean 4 static certificate emission (`lean_static.emit_lean`)
  5. Z3 connection screen (`benchmark/connection_screen.py` on shipped 2-parent interfaces)
  6. Mutation fault-detection benchmark (`benchmark/mutation_benchmark.py` on sunflower_bamboo)

Usage:
  python reproduce_formalgen.py /path/to/cloned/FormalGen
"""
from __future__ import annotations

import json
from math import isclose
from pathlib import Path
import subprocess
import sys


def reproduce(formalgen_root: Path, out_dir: Path) -> dict:
    formalgen_root = formalgen_root.resolve()
    out_dir = out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    sys.path.insert(0, str(formalgen_root))

    from formalgen import composition, discovery, lean_static, library, testing

    folder = formalgen_root / "examples" / "sunflower_bamboo"
    case = library.read_case(folder)
    point = case["point"]
    values = composition.evaluate_path(case["candidate"], point["parameters"], point["inputs"])
    ref = composition.evaluate_reference(case["reference"], point["parameters"], point["inputs"])
    assert all(isclose(values[k], v, rel_tol=1e-10, abs_tol=1e-10) for k, v in ref.items())

    comparisons = discovery.compare_outputs(values, case["workflow"]["comparisons"])
    replay = testing.replay(case["candidate"], point, case["test"], folder)
    lean_code = lean_static.emit_lean(case["candidate"], case["reference"])

    # Run shipped benchmarks as subprocesses
    conn_proc = subprocess.run(
        [sys.executable, str(formalgen_root / "benchmark" / "connection_screen.py")],
        cwd=formalgen_root,
        capture_output=True,
        text=True,
        check=True,
    )
    mut_out = out_dir / "mutation_benchmark"
    mut_proc = subprocess.run(
        [
            sys.executable,
            str(formalgen_root / "benchmark" / "mutation_benchmark.py"),
            str(formalgen_root / "benchmark" / "example"),
            str(mut_out),
        ],
        cwd=formalgen_root,
        capture_output=True,
        text=True,
        check=True,
    )
    conn_tally = json.loads((formalgen_root / "results" / "connection_screen" / "tally.json").read_text())
    mut_summary = json.loads((mut_out / "summary.json").read_text())

    report = {
        "formalgen_root": str(formalgen_root),
        "sunflower_bamboo": {
            "manifest_files_verified": len(case["manifest"]["files"]),
            "path_matches_frozen_reference": True,
            "comparisons": comparisons,
            "calculix_archived_replay_status": replay["status"],
            "calculix_ratio_errors": replay["ratio_errors"],
            "calculix_mesh_changes": replay["mesh_changes"],
            "emitted_lean_lines": len(lean_code.splitlines()),
            "emitted_lean_theorems": lean_code.count("\ntheorem "),
        },
        "connection_screen_tally": conn_tally,
        "mutation_benchmark_counts": mut_summary["counts"],
        "mutation_benchmark_enrichment": mut_summary["valid_target_enrichment_composition_vs_kg"],
    }
    (out_dir / "formalgen_reproduction_summary.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


if __name__ == "__main__":
    fg_root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/Users/chris/.gemini/antigravity/brain/084dcd69-aca4-40cc-bd14-733809dc8000/scratch/FormalGen")
    out = Path(__file__).resolve().parent / "outputs"
    print(json.dumps(reproduce(fg_root, out), indent=2))
