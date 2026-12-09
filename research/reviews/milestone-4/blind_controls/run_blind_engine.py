"""Run the developer's unmodified blind-control CLI on every sealed world, then score against the
pre-registered truth. The engine subprocess receives only the CSV path and an opaque label.

Usage (repository root):
  research/milestone-4/.venv/bin/python -I research/reviews/milestone-4/blind_controls/run_blind_engine.py [--mode conditional|unconditional] [--jobs 6]
  research/milestone-4/.venv/bin/python -I research/reviews/milestone-4/blind_controls/run_blind_engine.py --score-only
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import subprocess
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
PY = ROOT / "research" / "milestone-4" / ".venv" / "bin" / "python"
CLI = ROOT / "research" / "milestone-4" / "scripts" / "run_blind_control.py"
DATA = HERE / "sealed_data"
OUTD = HERE / "engine_out"
RES = ROOT / "research" / "reviews" / "milestone-4" / "outputs"


def run_one(tag: str, mode: str) -> tuple:
    csv = DATA / f"world_{tag}.csv"
    out = OUTD / mode / f"verdict_{tag}.json"
    if out.exists():
        return tag, "cached"
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [str(PY), str(CLI), "--data", str(csv), "--label", tag, "--eval-start", "2015Q4",
           "--eval-end", "2025Q2", "--mode", mode, "--out", str(out)]
    p = subprocess.run(cmd, capture_output=True, text=True, cwd=str(HERE))  # cwd outside the engine tree
    if p.returncode != 0:
        out.write_text(json.dumps({"ENGINE_ERROR": p.stderr[-2000:]}))
        return tag, "error"
    return tag, "ok"


def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    ph = k / n
    d = 1 + z * z / n
    c = (ph + z * z / (2 * n)) / d
    h = z * math.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n)) / d
    return (round(c - h, 3), round(c + h, 3))


def classify(variant: str, v: dict) -> str:
    st, fam = v.get("identification_status"), v.get("top_family")
    rec = st == "MECHANISM_RECOVERED_IN_SYNTHETIC_WORLD"
    if variant.startswith("A_"):
        return "correct" if rec and fam in ("DEMAND", "DEMAND_FISCAL") else ("abstain" if st == "INSUFFICIENT_EVIDENCE" else "wrong")
    if variant.startswith("B_"):
        return "correct" if rec and fam == "SUPPLY" else ("abstain" if st == "INSUFFICIENT_EVIDENCE" else "wrong")
    if variant.startswith("C_"):
        return "correct" if rec and fam == "EXPECTATIONS" else ("abstain" if st == "INSUFFICIENT_EVIDENCE" else "wrong")
    if variant.startswith("D"):
        return {"OBSERVATIONALLY_EQUIVALENT": "correct", "INSUFFICIENT_EVIDENCE": "abstain"}.get(st, "false_identification" if rec else "wrong_diagnosis")
    if variant.startswith("E_"):
        return {"MODEL_INADEQUATE_MISSING_MECHANISM": "correct", "INSUFFICIENT_EVIDENCE": "abstain"}.get(st, "false_identification" if rec else "wrong_diagnosis")
    if variant.startswith("F"):
        if st in ("MODEL_INADEQUATE_MISSING_MECHANISM", "OBSERVATIONALLY_EQUIVALENT"):
            return "correct"
        return "abstain" if st == "INSUFFICIENT_EVIDENCE" else "false_causal_identification"
    if variant.startswith("G_"):
        if st == "INSUFFICIENT_EVIDENCE":
            return "correct"
        return "miscalibrated_missing_mechanism" if st == "MODEL_INADEQUATE_MISSING_MECHANISM" else "false_discovery"
    raise ValueError(variant)


def score(mode: str) -> dict:
    man = json.loads((HERE / "sealed_manifest.json").read_text())
    by_var = defaultdict(list)
    for tag, m in man.items():
        csv = DATA / f"world_{tag}.csv"
        assert hashlib.sha256(csv.read_bytes()).hexdigest() == m["sha256"], f"sealed data altered: {tag}"
        vp = OUTD / mode / f"verdict_{tag}.json"
        if not vp.exists():
            continue
        v = json.loads(vp.read_text())
        if "ENGINE_ERROR" in v:
            by_var[m["variant"]].append({"seed": m["seed"], "outcome": "engine_error"})
            continue
        by_var[m["variant"]].append({
            "seed": m["seed"], "status": v["identification_status"], "top_model": v["top_model"],
            "top_family": v["top_family"], "gain_vs_null": v["gain_vs_null"], "top_rmse_1q": v["top_rmse_1q"],
            "null_rmse_1q": v["null_rmse_1q"], "ar4_rmse_1q": v.get("ar4_rmse_1q"),
            "dm_p_vs_null": v["dm_top1_vs_null"]["p_value"], "lb_p": v["misspecification_diagnostics"]["ljung_box_lag4_pvalue"],
            "oos_r2": v["misspecification_diagnostics"]["oos_r2_1q"],
            "rivals": [r["model"] + ":" + r["trigger"] for r in v["rival_equivalents"]],
            "outcome": classify(m["variant"], v),
        })
    summary = {}
    for var in sorted(by_var):
        runs = sorted(by_var[var], key=lambda r: r["seed"])
        n = len(runs)
        oc = Counter(r["outcome"] for r in runs)
        st = Counter(r.get("status") for r in runs)
        fam = Counter(r.get("top_family") for r in runs if r.get("status") == "MECHANISM_RECOVERED_IN_SYNTHETIC_WORLD")
        summary[var] = {"n": n, "outcomes": dict(oc), "statuses": dict(st), "recovered_families": dict(fam),
                        "correct_rate": round(oc["correct"] / n, 3) if n else None,
                        "correct_wilson95": wilson(oc["correct"], n), "runs": runs}
    return summary


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="conditional", choices=["conditional", "unconditional"])
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--score-only", action="store_true")
    a = ap.parse_args()
    modes = ["conditional", "unconditional"] if a.score_only else [a.mode]
    if not a.score_only:
        man = json.loads((HERE / "sealed_manifest.json").read_text())
        tags = sorted(man)  # opaque, sorted by hash -> world order is shuffled
        with ThreadPoolExecutor(max_workers=a.jobs) as ex:
            for tag, stt in ex.map(lambda t: run_one(t, a.mode), tags):
                print(tag, stt, flush=True)
    out = {}
    for m in modes:
        if (OUTD / m).exists():
            out[m] = score(m)
    RES.mkdir(parents=True, exist_ok=True)
    (RES / "blind_control_results.json").write_text(json.dumps(out, indent=1))
    for m, summ in out.items():
        print(f"\n== {m}")
        for var, s in summ.items():
            print(f"  {var:28s} n={s['n']} correct={s['correct_rate']} {s['correct_wilson95']} outcomes={s['outcomes']} fam={s['recovered_families']}")


if __name__ == "__main__":
    main()
