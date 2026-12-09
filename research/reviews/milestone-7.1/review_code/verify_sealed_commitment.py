"""Verify the M7.1 sealed-suite commitment.

python -I verify_sealed_commitment.py [--sealed-root /path/to/formal_economics_m71_sealed]

Without --sealed-root: checks that the suite code copied into review_code/sealed_suite_code matches the per-file
hashes committed (before execution) in sealed_suite/SEALED_SUITE_COMMITMENT.json, and that PREREGISTRATION.md matches.
With --sealed-root (sealed access): also recomputes the data/specs/keys group roots and the commitment root.
make_commitment.py and score_amended.py are excluded by design (the first builds the commitment, the second is a
disclosed post-execution amendment).
"""
import argparse, hashlib, json
from pathlib import Path

HERE = Path(__file__).resolve().parent
REV = HERE.parent
C = json.loads((REV / "sealed_suite" / "SEALED_SUITE_COMMITMENT.json").read_text())


def h(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


ok = True
for name, digest in C["groups"]["suite_code"]["files"].items():
    p = HERE / "sealed_suite_code" / name
    m = p.exists() and h(p) == digest
    ok &= m
    print(f"{'OK ' if m else 'BAD'} suite_code/{name}")
m = h(REV / "sealed_suite" / "PREREGISTRATION.md") == C["preregistration_sha256"]
ok &= m
print(f"{'OK ' if m else 'BAD'} PREREGISTRATION.md")

ap = argparse.ArgumentParser(); ap.add_argument("--sealed-root"); a = ap.parse_args()
if a.sealed_root:
    root = Path(a.sealed_root)
    roots = {}
    for g in ("suite_code", "data", "specs", "keys"):
        files = sorted(p for p in (root / g).rglob("*") if p.is_file() and "__pycache__" not in p.parts
                       and p.name not in ("make_commitment.py", "score_amended.py"))
        r = hashlib.sha256("".join(f"{p.relative_to(root).as_posix()}:{h(p)}\n" for p in files).encode()).hexdigest()
        roots[g] = r
        m = r == C["groups"][g]["root"] and len(files) == C["groups"][g]["n_files"]
        ok &= m
        print(f"{'OK ' if m else 'BAD'} group {g}: {len(files)} files")
    rr = hashlib.sha256((C["preregistration_sha256"] + "".join(roots[g] for g in sorted(roots))).encode()).hexdigest()
    m = rr == C["commitment_root_sha256"]
    ok &= m
    print(f"{'OK ' if m else 'BAD'} commitment root {rr[:16]}…")
print("ALL OK" if ok else "VERIFICATION FAILED")
raise SystemExit(0 if ok else 1)
