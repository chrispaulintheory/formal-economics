"""Re-verify the public hash commitment for the M7 sealed suite.

Usage (needs access to the sealed directory, which is NOT in this repository):
    python -I verify_sealed_commitment.py <sealed_root> <path/to/SEALED_SUITE_COMMITMENT.json>

Recomputes per-file SHA-256 over PREREGISTRATION.md, suite_code/, data/, keys/, variants/ (excluding __pycache__),
exactly as at freeze time, then the group digests and the root digest
(sha256 of the sorted "relpath:sha256\n" lines). Files added after the freeze (the scorers in suite_code/) are
listed separately and excluded, so they cannot hide a change to a committed file.
"""
import hashlib, json, pathlib, sys

POST_FREEZE = {"suite_code/score_block_a.py", "suite_code/score_block_bce.py", "suite_code/inadequacy_equivalence_check.py"}
GROUPS = ["PREREGISTRATION.md", "suite_code", "data", "keys", "variants"]

def main(root, commitment):
    R = pathlib.Path(root); pub = json.load(open(commitment))
    files = {}
    for sub in GROUPS:
        p = R / sub
        for f in ([p] if p.is_file() else sorted(x for x in p.rglob("*") if x.is_file() and "__pycache__" not in x.parts)):
            rel = str(f.relative_to(R))
            if rel in POST_FREEZE:
                continue
            files[rel] = hashlib.sha256(f.read_bytes()).hexdigest()
    digest = lambda items: hashlib.sha256("".join(f"{k}:{v}\n" for k, v in sorted(items)).encode()).hexdigest()
    ok = True
    for g in GROUPS:
        items = [(k, v) for k, v in files.items() if k.startswith(g)]
        got, want = {"sha256": digest(items), "n_files": len(items)}, pub["groups"][g]
        match = got == want; ok &= match
        print(f"{g:20s} n={got['n_files']:5d} {'OK' if match else 'MISMATCH ' + str(want)}")
    root_d = digest(files.items()); ok &= root_d == pub["root_digest"]
    print("root", root_d, "OK" if root_d == pub["root_digest"] else "MISMATCH")
    present = sorted(x for x in POST_FREEZE if (R / x).exists())
    print("post-freeze files excluded (written after the runs, see AMENDMENTS §6):", present)
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
