"""Build SEALED_SUITE_COMMITMENT.json (hashes only; no keys, codes or family names)."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = Path(sys.argv[1])
sys.path.insert(0, str(REPO / "research" / "milestone-7.1" / "src"))
from m7.epistemology.provenance import compute_code_version_digest  # noqa: E402


def h(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


groups = {}
for g in ("suite_code", "data", "specs", "keys"):
    files = sorted(p for p in (ROOT / g).rglob("*") if p.is_file() and "__pycache__" not in p.parts and p.name != "make_commitment.py")
    groups[g] = {"n_files": len(files), "root": hashlib.sha256("".join(f"{p.relative_to(ROOT).as_posix()}:{h(p)}\n" for p in files).encode()).hexdigest()}
    if g == "suite_code":
        groups[g]["files"] = {p.name: h(p) for p in files}
prereg = h(ROOT / "PREREGISTRATION.md")
tree = subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD:research/milestone-7.1/src"], capture_output=True, text=True).stdout.strip()
head = subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
root = hashlib.sha256((prereg + "".join(groups[g]["root"] for g in sorted(groups))).encode()).hexdigest()
out = {
    "description": "M7.1 independent sealed validation suite commitment (made before any engine run on sealed data).",
    "implementation": {"commit": head, "src_tree_hash": tree, "m7_code_version_digest": compute_code_version_digest()},
    "preregistration_sha256": prereg,
    "groups": groups,
    "commitment_root_sha256": root,
    "counts": {"block_A_attacks": 27, "block_B_families": 15, "block_C_families": 9, "block_D_families": 20, "block_E_families": 18,
               "block_F_families": 23, "block_CAL_families": 4},
}
(ROOT / "SEALED_SUITE_COMMITMENT.json").write_text(json.dumps(out, indent=1, sort_keys=True))
print(json.dumps({"root": root, "impl": out["implementation"]}, indent=1))
