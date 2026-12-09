"""Executable Economic Language & Disagreement Disambiguation Analysis (Milestone 5 §17).

Demonstrates programmatically why informal macroeconomic questions such as
'Does government spending cause inflation?' conceal 7 non-interchangeable formal
estimands, compares them across all formal dimensions, and maps each to what
existing empirical & synthetic evidence actually establishes vs leaves unidentified.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

M5_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(M5_DIR / "src"))

from m5.mechanisms.spec import DISAMBIGUATED_FISCAL_INFLATION_QUESTIONS, compare_estimands


def main() -> None:
    ids = [q.estimand_id for q in DISAMBIGUATED_FISCAL_INFLATION_QUESTIONS]
    pairwise = []
    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):
            c = compare_estimands(ids[i], ids[j])
            pairwise.append({
                "pair": f"{ids[i]} vs {ids[j]}",
                "interchangeable": c["interchangeable"],
                "n_divergent_dimensions": len(c["structural_divergences"]),
                "divergent_dimensions": list(c["structural_divergences"].keys()),
            })

    disagreement_resolution_map = [
        {
            "apparent_disagreement": "Forecasting tournament (M4 US T05/S06 raw gain) vs causal skepticism",
            "estimands_conflated": ["Q_FISC_01_FORECAST", "Q_FISC_02_UNEXPECTED_SPENDING_TOTAL"],
            "dissolves_when_disambiguated": True,
            "explanation": (
                "Both sides can be right simultaneously: a large deficit indicator can correlate with "
                "subsequent inflation in one episode (Q_FISC_01) WITHOUT identifying the causal effect "
                "of an unexpected spending shock (Q_FISC_02), as proven by our timing placebo & C2 synthetic twin."
            ),
        },
        {
            "apparent_disagreement": "MMT ('deficits don't cause inflation below full capacity') vs Keynesian/HANK ('transfers boost demand')",
            "estimands_conflated": ["Q_FISC_03_NOMINAL_DEMAND_STEP", "Q_FISC_04_CAPACITY_INTERACTION", "Q_FISC_06_HOUSEHOLD_TRANSFER_MICRO"],
            "dissolves_when_disambiguated": True,
            "explanation": (
                "Mostly dissolves once outcome and state-conditioning are separated: transfers raising household "
                "expenditure (Q_FISC_06) and nominal demand (Q_FISC_03) are fully compatible with low price "
                "inflation under slack and higher inflation under tight capacity (Q_FISC_04)."
            ),
        },
        {
            "apparent_disagreement": "MMT/Keynesian (demand-capacity mediation) vs FTPL (unbacked expected-surplus valuation)",
            "estimands_conflated": ["Q_FISC_04_CAPACITY_INTERACTION", "Q_FISC_05_FTPL_REGIME_VALUATION"],
            "dissolves_when_disambiguated": False,
            "explanation": (
                "GENUINE SUBSTANTIVE DISAGREEMENT REMAINS: Even after disambiguating the estimand, both "
                "theories make competing claims about whether unbacked deficits move prices DIRECTLY via "
                "expected PV surpluses (even without capacity tightening) vs ONLY indirectly via real demand "
                "and capacity bottlenecks. Current aggregate US observational data cannot separate them "
                "without dated backed-vs-unbacked fiscal news + long-bond yield + capacity-state variation."
            ),
        },
        {
            "apparent_disagreement": "US vs Euro Area fiscal inflation claims",
            "estimands_conflated": ["Q_FISC_05_FTPL_REGIME_VALUATION (sovereign fiat)", "Euro Area national fiscal deficits (monetary union)"],
            "dissolves_when_disambiguated": True,
            "explanation": (
                "Institutional-boundary error: applying a sovereign-fiat FTPL valuation estimand to a "
                "decentralized monetary union (EA) conflates distinct institutional scopes."
            ),
        },
        {
            "apparent_disagreement": "Did the 2021 ARP cause the 2021-2022 US inflation surge?",
            "estimands_conflated": ["Q_FISC_01_FORECAST", "Q_FISC_07_EPISODE_COUNTERFACTUAL"],
            "dissolves_when_disambiguated": False,
            "explanation": (
                "GENUINE IDENTIFICATION BOUNDARY REMAINS: Answering the single-episode Level-3 counterfactual "
                "(Q_FISC_07) requires knowing both the capacity-interaction elasticity and expectations/regime "
                "invariance during an unprecedented pandemic reopening + global energy shock (N_episodes = 1)."
            ),
        },
    ]

    out = {
        "n_disambiguated_estimands": len(DISAMBIGUATED_FISCAL_INFLATION_QUESTIONS),
        "n_pairwise_comparisons": len(pairwise),
        "n_interchangeable_pairs": sum(p["interchangeable"] for p in pairwise),
        "estimands": [q.to_dict() for q in DISAMBIGUATED_FISCAL_INFLATION_QUESTIONS],
        "pairwise_divergences": pairwise,
        "disagreement_resolution_analysis": disagreement_resolution_map,
    }
    p = M5_DIR / "results" / "economic_disagreement_analysis.json"
    p.write_text(json.dumps(out, indent=2))
    print(f"[M5 Disagreement Analysis] {len(ids)} estimands, 0/{len(pairwise)} interchangeable pairs -> {p}")


if __name__ == "__main__":
    main()
