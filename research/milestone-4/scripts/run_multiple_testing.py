"""Compute Holm-Bonferroni (FWER) and Benjamini-Hochberg (FDR) multiple-testing
corrections across the complete Milestone 4 US 2020-2025 DM test family and focused
sub-families, reading the unmodified committed result JSONs.

Excludes fixed_pre2020_unconditional because its benchmark starting points were stale
(reproducing the exact m = 583 audit family from DISCOVERY_AND_STATISTICAL_INFERENCE_AUDIT.md).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Dict, List

M4 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(M4 / "src"))

from m4.tournament.scoring import benjamini_hochberg, holm_bonferroni


def _adjust_family(entries: List[dict]) -> dict:
    pvals = [float(e["p_value"]) for e in entries]
    holms = holm_bonferroni(pvals)
    bhs = benjamini_hochberg(pvals)
    enriched = []
    for e, hp, bq in zip(entries, holms, bhs):
        row = dict(e)
        row["holm_p"] = hp
        row["bh_q"] = bq
        enriched.append(row)
    enriched.sort(key=lambda r: (r["p_value"], abs(r.get("dm_stat") or 0.0) * -1))
    return {
        "m_tests": len(enriched),
        "raw_p_lt_0.05": sum(1 for r in enriched if r["p_value"] < 0.05),
        "raw_p_lt_0.10": sum(1 for r in enriched if r["p_value"] < 0.10),
        "holm_lt_0.05": sum(1 for r in enriched if r["holm_p"] < 0.05),
        "holm_lt_0.10": sum(1 for r in enriched if r["holm_p"] < 0.10),
        "bh_lt_0.05": sum(1 for r in enriched if r["bh_q"] < 0.05),
        "bh_lt_0.10": sum(1 for r in enriched if r["bh_q"] < 0.10),
        "min_raw_p": enriched[0]["p_value"] if enriched else None,
        "min_holm_p": min(holms) if holms else None,
        "min_bh_q": min(bhs) if bhs else None,
        "top_15_smallest_p": enriched[:15],
    }


def compute_multiple_testing_summary(results_dir: Path) -> dict:
    tourn = json.loads((results_dir / "tournament_us_results.json").read_text())
    abl = json.loads((results_dir / "ablation_us_results.json").read_text())

    all_tests: List[dict] = []
    all_tests_including_self: List[dict] = []
    lomo_uncond_h4: List[dict] = []
    lomo_cond_h4: List[dict] = []
    pairwise_uncond_h4: List[dict] = []

    # 1. Expanding & rolling unconditional tournament DM tests vs benchmarks
    for regime in ("expanding_unconditional", "rolling_80q_unconditional"):
        dm_map = tourn[regime]["dm_tests"]
        for mid, hmap in dm_map.items():
            for h, bmap in hmap.items():
                for ref_b, stats in bmap.items():
                    pv = stats.get("p_value")
                    if pv is None:
                        continue
                    rec = {
                        "test": f"{regime}|{mid}|vs|{ref_b}|h{h}",
                        "p_value": float(pv),
                        "dm_stat": stats.get("dm_stat"),
                    }
                    all_tests_including_self.append(rec)
                    if mid != ref_b:
                        all_tests.append(rec)

    # 2. LOMO ablation DM tests (unconditional & conditional, h=1,4,8)
    for mode in ("unconditional", "conditional"):
        for mech, hmap in abl["lomo"][mode].items():
            for h, block in hmap.items():
                stats = block["dm_h08_vs_dropped"]
                pv = stats.get("p_value")
                if pv is None:
                    continue
                rec = {
                    "test": f"lomo|{mode}|{mech}|h{h}",
                    "p_value": float(pv),
                    "dm_stat": stats.get("dm_stat"),
                    "rmse_change_when_dropped": block["rmse_change_when_dropped"],
                }
                all_tests.append(rec)
                all_tests_including_self.append(rec)
                if str(h) == "4":
                    if mode == "unconditional":
                        lomo_uncond_h4.append(rec)
                    else:
                        lomo_cond_h4.append(rec)

    # 3. Pre-specified pairwise DM tests (expanding unconditional & conditional, h=1,4,8)
    for regime in ("expanding_unconditional", "expanding_conditional"):
        for pname, hmap in abl["pairwise"][regime].items():
            for h, block in hmap.items():
                stats = block["dm_new_vs_ref"]
                pv = stats.get("p_value")
                if pv is None:
                    continue
                rec = {
                    "test": f"pairwise|{regime}|{pname}|h{h}",
                    "p_value": float(pv),
                    "dm_stat": stats.get("dm_stat"),
                    "rmse_diff": round(block["new_rmse"] - block["ref_rmse"], 4),
                }
                all_tests.append(rec)
                all_tests_including_self.append(rec)
                if regime == "expanding_unconditional" and str(h) == "4":
                    pairwise_uncond_h4.append(rec)

    summary = {
        "note": (
            "Post-review multiple-testing correction over unmodified Milestone 4 US 2020-2025 "
            "DM test outputs (fixed_pre2020_unconditional excluded due to stale benchmark initial conditions). "
            "Reports both distinct model-vs-benchmark pairs (m=567) and all stored entries including self-tests "
            "(m=583, matching DISCOVERY_AND_STATISTICAL_INFERENCE_AUDIT.md). "
            "Monte Carlo simulation noise across structural models is ~0.02 RMSE; differences below 0.02 "
            "(e.g. H02 vs T02 at 0.006) are economically nil / numerically identical."
        ),
        "full_us_family_distinct": _adjust_family(all_tests),
        "full_us_family_all_stored": _adjust_family(all_tests_including_self),
        "subfamily_lomo_uncond_h4": _adjust_family(lomo_uncond_h4),
        "subfamily_lomo_cond_h4": _adjust_family(lomo_cond_h4),
        "subfamily_pairwise_uncond_h4": _adjust_family(pairwise_uncond_h4),
    }
    return summary


def main():
    res_dir = M4 / "results"
    summary = compute_multiple_testing_summary(res_dir)
    out_path = res_dir / "multiple_testing_summary.json"
    out_path.write_text(json.dumps(summary, indent=2))
    for k in ("full_us_family_distinct", "full_us_family_all_stored", "subfamily_lomo_uncond_h4", "subfamily_lomo_cond_h4", "subfamily_pairwise_uncond_h4"):
        sf = summary[k]
        print(
            f"  {k:30s}: m={sf['m_tests']:3d}, raw<0.05={sf['raw_p_lt_0.05']:2d}, "
            f"Holm<0.10={sf['holm_lt_0.10']} (min={sf['min_holm_p']}), "
            f"BH<0.10={sf['bh_lt_0.10']} (min={sf['min_bh_q']})"
        )
    print(f"Wrote {out_path}")


if __name__ == "__main__":
    main()
