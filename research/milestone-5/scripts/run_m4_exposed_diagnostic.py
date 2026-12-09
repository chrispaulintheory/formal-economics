"""DIAGNOSTIC-ONLY Regression Check on Milestone 4's 104 Exposed Independent Review Worlds.

EPISTEMIC NOTICE (Milestone 5 §3):
  The 104 worlds under `research/reviews/milestone-4/blind_controls/` were exposed to the
  development process during the Milestone 4 review. They are used STRICTLY for regression
  and failure-mode diagnosis here and MUST NOT be presented as independent validation of the
  Milestone 5 engine. Independent validation requires a fresh sealed suite authored by Claude.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
M5_DIR = ROOT / "research" / "milestone-5"
M4_BLIND = ROOT / "research" / "reviews" / "milestone-4" / "blind_controls"
sys.path.insert(0, str(M5_DIR / "src"))

from m5.engine import run_identification_engine
from m5.layers.layer_f_discrimination import CandidateChannel


def main() -> None:
    t0 = time.time()
    manifest_path = M4_BLIND / "sealed_manifest.json"
    csv_dir = M4_BLIND / "sealed_data"
    if not manifest_path.exists() or not csv_dir.exists():
        print(f"Missing M4 blind manifest or sealed_data at {M4_BLIND}")
        return
    manifest = json.loads(manifest_path.read_text())

    channels = [
        CandidateChannel("M1_DEMAND_SLACK", "DEMAND", "u_gap", lags=(1, 2, 3), include_contemporaneous=False, primary_lag=1),
        CandidateChannel("M3_ENERGY_IMPORT_SUPPLY", "SUPPLY", "pi_oil", lags=(1,), include_contemporaneous=True, primary_lag=0),
        CandidateChannel("M5_EXPECTATIONS_ANCHORED", "EXPECTATIONS", "pi_exp_survey", lags=(1,), include_contemporaneous=False, primary_lag=1),
        CandidateChannel("M4_WAGE_CONFLICT", "CONFLICT", "pi_wage_ulc", lags=(1, 2), include_contemporaneous=False, primary_lag=1),
        CandidateChannel("M6_FISCAL_TRANSFER_DEMAND", "FISCAL", "primary_surplus_gdp", lags=(1, 2), include_contemporaneous=False, primary_lag=1),
        CandidateChannel("M8_MONETARY_CREDIT", "MONETARY", "policy_rate", lags=(1, 2), include_contemporaneous=False, primary_lag=1),
    ]

    records: List[Dict[str, Any]] = []
    for tag, meta in sorted(manifest.items()):
        p = csv_dir / f"world_{tag}.csv"
        if not p.exists():
            continue
        df = pd.read_csv(p, index_col=0)
        # Run strictly in observational_only mode (no closed backdoor assumed — testing false causal ID!)
        res = run_identification_engine(
            df=df,
            outcome_col="pi_cpi",
            channels=channels,
            design_regime="observational_only",
        )
        records.append({
            "tag": tag,
            "world": meta.get("variant"),
            "seed": meta.get("seed"),
            "m5_verdict": res["overall_discrimination_verdict"],
            "m5_layer_d": res["layer_verdicts"]["D_Prediction"],
            "m5_layer_e": res["layer_verdicts"]["E_CausalIdentification"],
            "top_predictive_family": res["top_predictive_family"],
        })

    # Summarize by world variant
    by_world: Dict[str, Dict[str, Any]] = {}
    for r in records:
        w = r["world"]
        by_world.setdefault(w, {"n": 0, "verdicts": {}, "layer_d_supported": 0})
        by_world[w]["n"] += 1
        by_world[w]["verdicts"][r["m5_verdict"]] = by_world[w]["verdicts"].get(r["m5_verdict"], 0) + 1
        by_world[w]["layer_d_supported"] += int(r["m5_layer_d"] == "PREDICTIVE_RELATIONSHIP_SUPPORTED")

    out = {
        "epistemic_label": "DIAGNOSTIC_REGRESSION_ONLY_NOT_INDEPENDENT_VALIDATION",
        "source": "research/reviews/milestone-4/blind_controls (104 exposed review worlds)",
        "n_evaluated": len(records),
        "runtime_seconds": round(time.time() - t0, 2),
        "false_causal_id_count_observational": sum(r["m5_verdict"] == "CAUSAL_EFFECT_IDENTIFIED_UNDER_ASSUMPTIONS" for r in records),
        "by_world": by_world,
    }
    out_path = M5_DIR / "results" / "m4_exposed_diagnostic_regression.json"
    out_path.write_text(json.dumps(out, indent=2))
    print(f"[Diagnostic] Evaluated {len(records)} exposed M4 worlds in {out['runtime_seconds']}s -> {out_path}")
    for w, d in sorted(by_world.items()):
        print(f"  {w:25s}: {d['verdicts']} (Layer D pred sup={d['layer_d_supported']}/{d['n']})")


if __name__ == "__main__":
    main()
