#!/usr/bin/env python3
"""
Sync machine-readable artifacts from the Formal Economics repository into
website/src/data/generatedResearchSnapshot.json.

Strictly read-only with respect to all research milestones, Lean files, and
independent review directories. Never accesses any sealed answer keys.
"""
from __future__ import annotations

import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

WEBSITE_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = WEBSITE_DIR.parent
OUT_PATH = WEBSITE_DIR / "src" / "data" / "generatedResearchSnapshot.json"


def run_git(*args: str) -> str:
    try:
        res = subprocess.run(
            ["git", *args],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=True,
        )
        return res.stdout.strip()
    except Exception:
        return "unknown"


def load_json(rel_path: str) -> dict:
    p = REPO_ROOT / rel_path
    if not p.exists():
        return {}
    return json.loads(p.read_text(encoding="utf-8"))


def parse_lean_theorems(rel_path: str) -> list[dict]:
    p = REPO_ROOT / rel_path
    if not p.exists():
        return []
    text = p.read_text(encoding="utf-8")
    matches = re.findall(r"^\s*(theorem|lemma)\s+([A-Za-z0-9_']+)", text, flags=re.MULTILINE)
    return [{"kind": kind, "name": name} for kind, name in matches]


def main() -> None:
    commit_short = run_git("rev-parse", "--short", "HEAD")
    commit_full = run_git("rev-parse", "HEAD")
    branch = run_git("rev-parse", "--abbrev-ref", "HEAD")
    commit_date = run_git("log", "-1", "--format=%ci")

    m7_regression = load_json("research/milestone-7/results/m7_fixed_regression_comparison.json")
    m7_oil_v701 = load_json("research/milestone-7/results/m7_dynamic_oil_results.json")
    m7_oil_v700 = load_json("research/milestone-7/results/m7_dynamic_oil_results_v7_0_0.json")
    m6_sealed_agg = load_json("research/reviews/milestone-6/outputs/sealed_scores_aggregate.json")
    prospective = load_json("research/milestone-4/results/prospective_forecasts.json")
    lean_m1 = parse_lean_theorems("lean/FormalEconomics/MonetaryObligations.lean")

    # Compact summary of the 84 prospective forecasts so the frontend loads fast
    # while keeping all 84 exact records intact for the interactive explorer.
    prospective_records = []
    for rec in prospective.get("records", []):
        prospective_records.append(
            {
                "economy": rec.get("economy"),
                "currency_regime": rec.get("currency_regime"),
                "model_id": rec.get("model_id"),
                "forecast_type": rec.get("forecast_type"),
                "horizon_quarters": rec.get("horizon_quarters"),
                "target_end_quarter": rec.get("target_end_quarter"),
                "epistemic_timing": rec.get("epistemic_timing"),
                "point_cum_infl_pct": rec.get("point_cum_infl_pct"),
                "pi80_lo_pct": rec.get("pi80_lo_pct"),
                "pi80_hi_pct": rec.get("pi80_hi_pct"),
                "pi95_lo_pct": rec.get("pi95_lo_pct"),
                "pi95_hi_pct": rec.get("pi95_hi_pct"),
                "benchmark_rw_ao_pct": rec.get("benchmark_rw_ao_pct"),
                "benchmark_ar4_pct": rec.get("benchmark_ar4_pct"),
                "benchmark_spf_2026Q4_pct": rec.get("benchmark_spf_2026Q4_pct"),
                "scheduled_evaluation_date": rec.get("scheduled_evaluation_date"),
            }
        )

    snapshot = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "repository": {
            "commit_short": commit_short,
            "commit_full": commit_full,
            "branch": branch,
            "commit_date": commit_date,
            "m7_engine_version": "7.0.1-frozen",
            "prospective_register_commit": prospective.get("repository_commit", "b350886"),
        },
        "sources": {
            "m7_regression": "research/milestone-7/results/m7_fixed_regression_comparison.json",
            "m7_oil_v701": "research/milestone-7/results/m7_dynamic_oil_results.json",
            "m7_oil_v700": "research/milestone-7/results/m7_dynamic_oil_results_v7_0_0.json",
            "m6_independent_sealed_aggregate": "research/reviews/milestone-6/outputs/sealed_scores_aggregate.json",
            "prospective_register": "research/milestone-4/results/prospective_forecasts.json",
            "lean_m1": "lean/FormalEconomics/MonetaryObligations.lean",
        },
        "lean_m1": {
            "theorem_count": len(lean_m1),
            "theorems": lean_m1,
        },
        "m7_fixed_regression": m7_regression,
        "m7_oil": {
            "v7_0_0_criteria_passed": m7_oil_v700.get("criteria_passed", 14),
            "v7_0_0_criteria_total": m7_oil_v700.get("criteria_total", 15),
            "v7_0_1_criteria_passed": m7_oil_v701.get("criteria_passed", 15),
            "v7_0_1_criteria_total": m7_oil_v701.get("criteria_total", 15),
            "lp_iv_cpi_12m": m7_oil_v701.get("empirical_kaenzig_integration", {}).get(
                "lp_iv_cpi_12m_audit_summary", {}
            ),
            "proxy_svar_specifications": m7_oil_v701.get("empirical_kaenzig_integration", {}).get(
                "proxy_svar_specifications", {}
            ),
            "synthetic_summary": m7_oil_v701.get("synthetic_integration_summary", {}),
        },
        "m6_independent_review_aggregate": {
            "n_audit_runs": m6_sealed_agg.get("n_audit_runs"),
            "n_design_worlds": m6_sealed_agg.get("n_design_worlds"),
            "n_bars": m6_sealed_agg.get("n_bars"),
            "n_bars_passed": m6_sealed_agg.get("n_bars_passed"),
            "part_A_metrics": m6_sealed_agg.get("part_A_metrics", {}),
            "part_B_metrics": m6_sealed_agg.get("part_B_metrics", {}),
        },
        "prospective_forecast_register": {
            "version": prospective.get("register_version", "1.0.0"),
            "generated_utc": prospective.get("generated_utc"),
            "data_pull_utc": prospective.get("data_pull_utc"),
            "repository_commit": prospective.get("repository_commit"),
            "n_records": len(prospective_records),
            "records": prospective_records,
        },
    }

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(snapshot, indent=2) + "\n", encoding="utf-8")
    print(f"Synced research snapshot -> {OUT_PATH} (commit {commit_short}, {len(prospective_records)} forecasts, {len(lean_m1)} Lean theorems)")


if __name__ == "__main__":
    main()
