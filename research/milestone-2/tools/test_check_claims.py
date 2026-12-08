"""Mutation tests for check_claims.py (Milestone 3, review SA-2).
Each mutation plants one known defect in a temporary copy of the records and asserts the
checker reports it. Usage (from research/milestone-2): python3 -I tools/test_check_claims.py"""
import os, shutil, subprocess, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
CHECK = ROOT / "tools" / "check_claims.py"
MUTATIONS = [
    ("claims/CMP-01-general.yaml", "types: [6, 10]", "types: [6, 14]", "not in taxonomy"),
    ("claims/CMP-01-general.yaml", "lean: Controls.Accounting.wordings_equivalent}", "lean: Controls.Accounting.no_such_theorem}", "Lean theorem not found"),
    ("claims/CMP-01-general.yaml", "left: FTPL-08, right: MMT-08,", "left: FTPL-08, right: MMT-99,", "unknown quote MMT-99"),
    ("claims/C-MMT-EXANTE.yaml", "    status: asserted\n    inference_from", "    status: derived\n    inference_from", "non-deductive inference marked derived"),
    ("claims/C-FTPL-GEN.yaml", "abstraction_level: general_theory\n", "", "abstraction_level"),
    ("claims/C-FTPL-GEN.yaml", "{premise: P4, item: fiscal rule (active)}", "fiscal rule (active)", "invariance entry not indexed"),
    ("claims/C-MMT-GEN.yaml", "sense: capacity.real_output_at_full_employment", "sense: capacity.something_new", "unregistered sense"),
    ("claims/CMP-01-general.yaml", "  verdict_basis_m3: >-", "  verdict_basis_removed: >-", "without cited evidence"),
]
def run(root):
    env = dict(os.environ, CHECK_CLAIMS_ROOT=str(root))
    return subprocess.run([sys.executable, "-I", str(CHECK)], capture_output=True, text=True, env=env)
base = run(ROOT); assert base.returncode == 0, base.stdout
fails = 0
for fn, a, b, expect in MUTATIONS:
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        shutil.copytree(ROOT / "claims", d / "claims")
        for f in ("corpus_quotes.yaml", "taxonomy.yaml"):
            shutil.copy(ROOT / f, d / f)
        t = (d / fn).read_text(); assert t.count(a) == 1, (fn, a)
        (d / fn).write_text(t.replace(a, b))
        r = run(d)
        ok = r.returncode == 1 and expect in r.stdout
        fails += not ok
        print(("caught " if ok else "MISSED ") + f"{fn}: {expect}")
print(f"{len(MUTATIONS) - fails}/{len(MUTATIONS)} mutations caught")
sys.exit(1 if fails else 0)
