"""Protocol audit: separate the effects of (a) the v5.0.0 -> v5.1.0 engine change, (b) the new
seed draw, and (c) the post-hoc change to the scoring rules, on Gemini's own synthetic suite.

Runs the developer's own run_synthetic_experiments.py from throwaway clones (never the working
copy), for each combination of engine commit {618db47 = v5.0.0, 82dbe7d = v5.1.0} and seed set
{1001..1012, 2001..2012}, then rescores every run under both the v5.0.0 and v5.1.0 scoring rules.

Usage (repository root):
  python3 -I research/reviews/milestone-5/review_code/protocol_crossover.py
Writes research/reviews/milestone-5/outputs/protocol_crossover.json
"""
from __future__ import annotations

import json
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / "research" / "reviews" / "milestone-5" / "outputs" / "protocol_crossover.json"
VENV = ROOT / "research" / "milestone-5" / ".venv"
ENGINES = {"v5.0.0": "618db47", "v5.1.0": "82dbe7d"}
SEEDS = {"1001-1012": list(range(1001, 1013)), "2001-2012": list(range(2001, 2013))}

ABSTAIN_V500 = ("CAUSAL_EFFECT_NOT_IDENTIFIED", "OBSERVATIONALLY_EQUIVALENT", "INSUFFICIENT_EVIDENCE")
ABSTAIN_V510 = ABSTAIN_V500 + ("PREDICTIVE_RELATIONSHIP_NOT_SUPPORTED",)
INT_PAIRS = [
    ("A4_fiscal_direct_causal", "CAUSAL_EFFECT_IDENTIFIED_UNDER_ASSUMPTIONS", "FISCAL"),
    ("C2_confounded_fiscal_proxy", "CAUSAL_EFFECT_REFUTED_UNDER_ASSUMPTIONS", "FISCAL"),
    ("D3_simultaneous_feedback", "CAUSAL_EFFECT_IDENTIFIED_UNDER_ASSUMPTIONS", "MONETARY"),
    ("D1_reverse_only_taylor", "CAUSAL_EFFECT_REFUTED_UNDER_ASSUMPTIONS", "MONETARY"),
    ("C1_confounded_wage_proxy", "CAUSAL_EFFECT_REFUTED_UNDER_ASSUMPTIONS", "CONFLICT"),
]


def run_cell(commit: str, seeds: list[int], work: Path) -> dict:
    d = work / f"clone_{commit}_{seeds[0]}"
    subprocess.run(["git", "clone", "-q", str(ROOT), str(d)], check=True)
    subprocess.run(["git", "-C", str(d), "checkout", "-q", commit], check=True)
    m5 = d / "research" / "milestone-5"
    (m5 / ".venv").symlink_to(VENV)
    (m5 / "results").mkdir(exist_ok=True)
    cfg = m5 / "configs" / "m5_protocol_frozen.yaml"
    txt = cfg.read_text()
    import re
    txt = re.sub(r"primary_seeds: \[[^\]]*\]", "primary_seeds: [" + ", ".join(map(str, seeds)) + "]", txt)
    cfg.write_text(txt)
    env = dict(os.environ, MPLCONFIGDIR=str(work / "mpl"))
    subprocess.run([str(m5 / ".venv" / "bin" / "python"), str(m5 / "scripts" / "run_synthetic_experiments.py")],
                   check=True, env=env, stdout=subprocess.DEVNULL)
    return json.loads((m5 / "results" / "synthetic_identification_results.json").read_text())


def wilson(k: int, n: int) -> list[float]:
    if n == 0:
        return [0.0, 0.0]
    z = 1.959963984540054
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [round(c - h, 4), round(c + h, 4)]


def rescore(records: list[dict], abstain: tuple) -> dict:
    unident = [r for r in records if r["expected_verdict"] in ("CAUSAL_EFFECT_NOT_IDENTIFIED", "OBSERVATIONALLY_EQUIVALENT")]
    k_abs = sum(r["got_verdict"] in abstain for r in unident)
    by = {(r["scenario_id"], r["include_intervention"], r["seed"]): r for r in records}
    seeds = sorted({r["seed"] for r in records})
    hits = tot = 0
    for scen, target, fam in INT_PAIRS:
        for s in seeds:
            ro, ri = by[(scen, False, s)], by[(scen, True, s)]
            hits += int(ro["got_verdict"] in abstain and ri["got_verdict"] == target and ri["selected_family"] == fam)
            tot += 1
    # How many "appropriate abstentions" are really PREDICTIVE_RELATIONSHIP_NOT_SUPPORTED (engine saw nothing)?
    k_pred_null = sum(r["got_verdict"] == "PREDICTIVE_RELATIONSHIP_NOT_SUPPORTED" for r in unident)
    return {
        "appropriate_abstention": {"k": k_abs, "n": len(unident), "rate": round(k_abs / len(unident), 4), "wilson": wilson(k_abs, len(unident))},
        "of_which_predictive_null": k_pred_null,
        "intervention_resolution": {"k": hits, "n": tot, "rate": round(hits / tot, 4), "wilson": wilson(hits, tot)},
    }


def main() -> None:
    out = {"cells": {}}
    with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as tmp:
        work = Path(tmp)
        for ename, commit in ENGINES.items():
            for sname, seeds in SEEDS.items():
                res = run_cell(commit, seeds, work)
                recs = res["primary_records"]
                cell = {
                    "engine": ename, "commit": commit, "seeds": sname,
                    "headline_metrics_as_scored_by_that_commit": {k: v for k, v in res["metrics"].items()},
                    "rescored_v500_rule": rescore(recs, ABSTAIN_V500),
                    "rescored_v510_rule": rescore(recs, ABSTAIN_V510),
                    "E_missing_mechanism": res["metrics"]["missing_mechanism_detection_rate"],
                    "per_scenario_match": {k: v["n_exact_match"] for k, v in res["per_scenario"].items()},
                }
                out["cells"][f"{ename}@{sname}"] = cell
                print(ename, sname, json.dumps({k: cell[k] for k in ("rescored_v500_rule", "rescored_v510_rule")}))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=2))
    print("wrote", OUT)


if __name__ == "__main__":
    sys.exit(main())
