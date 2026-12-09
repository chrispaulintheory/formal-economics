"""Run every sealed world through the developer's FROZEN blind CLI (run_blind_interface.py).

The CLI's own main() is called in-process with the exact argv a shell invocation would use (this
avoids ~3 s of import time per world); --verify-subprocess N additionally re-runs N worlds as real
shell subprocesses and checks the dossiers are identical. The engine is never modified, and only
the opaque label, CSV and CLI flags listed in sealed_manifest.json reach it (ground_truth.json is
never opened by this script).

Usage (repository root):
  research/milestone-5/.venv/bin/python -I research/reviews/milestone-5/blind_suite/run_sealed_suite.py [--verify-subprocess 5]
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import importlib.util
import io
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
CLI = ROOT / "research" / "milestone-5" / "scripts" / "run_blind_interface.py"
PY = ROOT / "research" / "milestone-5" / ".venv" / "bin" / "python"
OUT = HERE.parent / "outputs" / "blind_verdicts"


def argv_for(entry: dict, out: Path) -> list[str]:
    c = entry["cli"]
    a = ["--data", str(HERE / "sealed_data" / entry["csv"]), "--label", entry["label"], "--design", c["design"], "--out", str(out)]
    if c["instruments_json"]:
        a += ["--instruments-json", json.dumps(c["instruments_json"])]
    if c["env_col"]:
        a += ["--env-col", c["env_col"]]
    if c["intervened_family"]:
        a += ["--intervened-family", c["intervened_family"]]
    if c["closed_backdoor_families"]:
        a += ["--closed-backdoor-families", ",".join(c["closed_backdoor_families"])]
    if c["secondary_proxies_json"]:
        a += ["--secondary-proxies-json", json.dumps(c["secondary_proxies_json"])]
    return a


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--verify-subprocess", type=int, default=5)
    args = ap.parse_args()
    os.environ.setdefault("MPLCONFIGDIR", str(HERE.parent / "outputs" / ".mpl"))
    man = json.loads((HERE / "sealed_manifest.json").read_text())
    OUT.mkdir(parents=True, exist_ok=True)

    spec = importlib.util.spec_from_file_location("frozen_blind_cli", CLI)
    cli = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cli)

    t0 = time.time()
    failures = []
    for k, e in enumerate(man["runs"]):
        csv = HERE / "sealed_data" / e["csv"]
        if hashlib.sha256(csv.read_bytes()).hexdigest() != e["sha256"]:
            raise SystemExit(f"SHA-256 mismatch for {csv.name}: sealed data altered")
        out = OUT / f"{e['label']}.json"
        sys.argv = ["run_blind_interface.py"] + argv_for(e, out)
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                rc = cli.main()
            if rc != 0:
                failures.append({"label": e["label"], "error": f"rc={rc}"})
        except Exception as ex:  # record engine crashes as outcomes, never hide them
            failures.append({"label": e["label"], "error": f"{type(ex).__name__}: {ex}"})
        if (k + 1) % 100 == 0:
            print(f"  {k + 1}/{len(man['runs'])} runs, {time.time() - t0:.0f}s")
    (HERE.parent / "outputs" / "blind_run_failures.json").write_text(json.dumps(failures, indent=1))
    print(f"ran {len(man['runs'])} sealed worlds in {time.time() - t0:.0f}s; engine errors: {len(failures)}")

    # Subprocess equivalence check on the first N runs
    checks = []
    for e in man["runs"][: args.verify_subprocess]:
        tmp = OUT.parent / f"_subprocess_{e['label']}.json"
        subprocess.run([str(PY), str(CLI)] + argv_for(e, tmp), check=True, stdout=subprocess.DEVNULL,
                       env=dict(os.environ))
        a = json.loads(tmp.read_text()); b = json.loads((OUT / f"{e['label']}.json").read_text())
        checks.append({"label": e["label"], "identical": a == b})
        tmp.unlink()
    (HERE.parent / "outputs" / "blind_subprocess_equivalence.json").write_text(json.dumps(checks, indent=1))
    print("subprocess equivalence:", all(c["identical"] for c in checks), f"({len(checks)} checked)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
