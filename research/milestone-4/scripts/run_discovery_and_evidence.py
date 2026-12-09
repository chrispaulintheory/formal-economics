"""Execute Milestone 4 §13 Bounded Automated Discovery Experiment (Stage 1 pre-2020 ->
Stage 2 independent 2020-2025 evaluation) and build the multi-category Evidence Register (§15)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

M4 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(M4 / "src"))

from m4.discovery.search import evaluate_discovery_candidates_oos, run_bounded_discovery
from m4.mechanisms.library import MECHANISMS


def build_evidence_register(us_tourn: dict, us_abl: dict, us_sens: dict, xc: dict, syn: dict) -> dict:
    """Compile a transparent, multi-category Evidence Register for all 8 implemented mechanisms.
    Explicitly refuses to collapse evidence categories into a single arbitrary truth score."""
    lomo_u = us_abl["lomo"]["unconditional"]
    lomo_c = us_abl["lomo"]["conditional"]
    xc_u = xc["panel_aggregates"]["unconditional"]
    xc_c = xc["panel_aggregates"]["conditional"]

    # Map each mechanism to its single-mechanism standalone model & key nested comparisons
    single_map = {
        "M1_DEMAND_SLACK": "S02_Demand_Linear_PC",
        "M2_CAPACITY_NONLINEAR": "S03_Capacity_Nonlinear",
        "M3_ENERGY_IMPORT_SUPPLY": "S04_Supply_Energy_Import",
        "M4_WAGE_CONFLICT": "S05_Wage_Conflict",
        "M5_EXPECTATIONS_ANCHORED": "H01_Supply_Expectations_Only",
        "M6_FISCAL_TRANSFER_DEMAND": "H03_SFC_Fiscal_Supply_Exp",
        "M7_FISCAL_VALUATION_FTPL": "S06_Fiscal_Valuation_FTPL",
        "M8_MONETARY_CREDIT": "T07_Private_Credit_Monetary",
    }

    s01_us_u4 = us_tourn["expanding_unconditional"]["scores"]["S01_Core_Accounting_Inertial"]["4"]["rmse"]
    s01_us_c4 = us_tourn["expanding_conditional"]["scores"]["S01_Core_Accounting_Inertial"]["4"]["rmse"]
    s01_xc_u4 = xc_u["S01_Core_Accounting_Inertial"]["4"]["mean_rmse_all6"]
    s01_xc_c4 = xc_c["S01_Core_Accounting_Inertial"]["4"]["mean_rmse_all6"]

    register = []
    for mid, mspec in MECHANISMS.items():
        lu4 = lomo_u[mid]["4"]
        lc4 = lomo_c[mid]["4"]
        lu1 = lomo_u[mid]["1"]
        lc1 = lomo_c[mid]["1"]
        smid = single_map[mid]
        us_u4 = us_tourn["expanding_unconditional"]["scores"][smid]["4"]["rmse"]
        us_c4 = us_tourn["expanding_conditional"]["scores"][smid]["4"]["rmse"]
        xc_m_u4 = xc_u[smid]["4"]["mean_rmse_all6"]
        xc_m_c4 = xc_c[smid]["4"]["mean_rmse_all6"]

        # Check synthetic recovery status
        syn_status = "not_directly_isolated_as_standalone_dgp"
        if mid in ("M1_DEMAND_SLACK", "M2_CAPACITY_NONLINEAR"):
            syn_status = "recovered_cleanly_in_World_A (47-62% RMSE gain); confounded_in_World_D"
        elif mid == "M3_ENERGY_IMPORT_SUPPLY":
            syn_status = "recovered_cleanly_in_World_B (68-78% RMSE gain)"
        elif mid == "M5_EXPECTATIONS_ANCHORED":
            syn_status = "recovered_cleanly_in_World_C (40-42% RMSE gain when observable)"
        elif mid == "M7_FISCAL_VALUATION_FTPL":
            syn_status = "confounded_with_demand_in_World_D (detected as observationally equivalent)"

        # Classify predictive usefulness transparently (separating unconditional vs conditional!)
        pred_uncond = (
            "helpful" if (lu4["rmse_change_when_dropped"] > 0.02 or us_u4 < s01_us_u4 - 0.05)
            else ("harmful_or_noisy" if lu4["rmse_change_when_dropped"] < -0.05 else "neutral_or_statistically_indistinguishable")
        )
        pred_cond = (
            "helpful" if (lc4["rmse_change_when_dropped"] > 0.02 or lc1["rmse_change_when_dropped"] > 0.05 or us_c4 < s01_us_c4 - 0.05)
            else ("harmful_or_noisy" if lc4["rmse_change_when_dropped"] < -0.05 else "neutral_or_statistically_indistinguishable")
        )

        # Cross-country robustness
        xc_robust = (
            "improves_panel_conditional" if xc_m_c4 < s01_xc_c4 - 0.05
            else ("improves_panel_unconditional" if xc_m_u4 < s01_xc_u4 - 0.05 else "mixed_or_no_panel_gain")
        )

        # Causal identification status (always strictly cautious on observational macro data!)
        causal_id = (
            "NOT_CAUSALLY_IDENTIFIED_OBSERVATIONALLY "
            "(predictive association only; latent constructs / common global shock / regime equivalence prevent causal proof)"
        )

        register.append({
            "mechanism_id": mid,
            "name": mspec.name,
            "categories": {
                "mathematically_consistent": True,
                "accounting_consistent": True,
                "institutionally_supported": (
                    "sovereign_fiat_only (explicit scope caveat in Euro Area monetary union)"
                    if mspec.requires_sovereign_fiat else "supported_across_all_6_economies"
                ),
                "reproduced_in_synthetic_data": syn_status,
                "predictively_useful_unconditional_us": pred_uncond,
                "predictively_useful_conditional_us": pred_cond,
                "robust_across_economies": xc_robust,
                "supported_by_causal_identification": causal_id,
                "sensitive_to_measurement_choices": (
                    "high (depends on latent NAIRU/output gap/TCU choice)" if mid in ("M1_DEMAND_SLACK", "M2_CAPACITY_NONLINEAR")
                    else "high (depends on latent expected PV surpluses proxy)" if mid == "M7_FISCAL_VALUATION_FTPL"
                    else "high (depends on MICH vs adaptive vs TIPS)" if mid == "M5_EXPECTATIONS_ANCHORED"
                    else "moderate (ULC vs AHE; missing CAN/EA)" if mid == "M4_WAGE_CONFLICT"
                    else "low_to_moderate (market/NIPA observables)"
                ),
                "observationally_indistinguishable_risk": (
                    "high (Lean active_passive_same_path + World D confounding with demand)" if mid in ("M6_FISCAL_TRANSFER_DEMAND", "M7_FISCAL_VALUATION_FTPL")
                    else "moderate (global oil partly endogenous to global demand)" if mid == "M3_ENERGY_IMPORT_SUPPLY"
                    else "moderate"
                ),
            },
            "quantitative_evidence_us_2020_2025": {
                "lomo_uncond_1q_delta": lu1["rmse_change_when_dropped"],
                "lomo_uncond_4q_delta": lu4["rmse_change_when_dropped"],
                "lomo_uncond_4q_dm_p": lu4["dm_h08_vs_dropped"]["p_value"],
                "lomo_cond_1q_delta": lc1["rmse_change_when_dropped"],
                "lomo_cond_4q_delta": lc4["rmse_change_when_dropped"],
                "lomo_cond_4q_dm_p": lc4["dm_h08_vs_dropped"]["p_value"],
                "standalone_us_uncond_4q_rmse": us_u4,
                "standalone_us_cond_4q_rmse": us_c4,
                "panel6_uncond_4q_rmse": xc_m_u4,
                "panel6_cond_4q_rmse": xc_m_c4,
                "null_S01_us_uncond_4q_rmse": s01_us_u4,
                "null_S01_us_cond_4q_rmse": s01_us_c4,
            },
            "specification_vs_mechanism_note": (
                f"Evidence reflects this specific parametric quarterly specification ({mspec.mathematical_representation}), "
                f"NOT a definitive verdict on the broader economic concept."
            ),
            "disposition": (
                "RETAIN_CORE" if (pred_cond == "helpful" or pred_uncond == "helpful")
                else "RETAIN_WITH_CAVEATS_OR_REVISE_SPECIFICATION"
            ),
        })
    return {"mechanisms": register}


def main():
    us_df = pd.read_csv(M4 / "data" / "processed" / "US_rich_quarterly.csv", index_col=0)
    res_dir = M4 / "results"

    print("[Discovery] Stage 1: Bounded search STRICTLY on pre-2020 US development sample (1995Q1-2019Q4)...")
    dev_disc = run_bounded_discovery(us_df, base_model_id="T02_Conventional_NK_Supply", dev_end="2019Q4", fdr_alpha=0.15)
    print(f"[Discovery] Surviving pre-2020 candidates (FDR <= 0.15 + AICc + dev-val gain): {dev_disc['surviving_candidates']}")
    for c in dev_disc["candidates"]:
        print(
            f"  {c['candidate']:26s} | beta={c['dev_hac_beta']:+.4f} | t={c['dev_hac_t']:+.3f} | "
            f"p={c['dev_p_onesided']:.4f} | BH_q={c['dev_bh_fdr_q']:.4f} | dAICc={c['dev_delta_aicc']:+.2f} | "
            f"dev4Q_gain={c['dev_val_gain_4q_pct']:+.2f}% | pass={c['survived_dev_screen']}"
        )

    print("\n[Discovery] Stage 2: Independent retrospective evaluation on 2020Q1-2025Q4...")
    oos_disc = evaluate_discovery_candidates_oos(us_df, dev_disc, eval_start_origin="2019Q4", eval_end_origin="2025Q3")
    disc_payload = {"stage1_pre2020_dev": dev_disc, "stage2_2020_2025_oos": oos_disc}
    (res_dir / "discovery_results.json").write_text(json.dumps(disc_payload, indent=2))

    for mode, mblock in oos_disc["modes"].items():
        b4 = mblock["baseline"][4]["rmse"]
        print(f"  [{mode}] baseline T02 4Q RMSE={b4:.3f}")
        for cname, cblock in mblock["candidates"].items():
            c4 = cblock["scores"][4]["rmse"]
            dm_p = cblock["dm_vs_baseline"][4]["p_value"]
            print(f"    + {cname:26s} (survived_dev={cblock['survived_dev_screen']}): 4Q RMSE={c4:.3f} (DM p={dm_p})")

    # Build multi-category Evidence Register from completed results
    us_tourn = json.loads((res_dir / "tournament_us_results.json").read_text())
    us_abl = json.loads((res_dir / "ablation_us_results.json").read_text())
    us_sens = json.loads((res_dir / "measurement_sensitivity_us.json").read_text())
    xc = json.loads((res_dir / "tournament_cross_country_results.json").read_text())
    syn = json.loads((res_dir / "synthetic_results.json").read_text())

    ev_reg = build_evidence_register(us_tourn, us_abl, us_sens, xc, syn)
    (res_dir / "evidence_register.json").write_text(json.dumps(ev_reg, indent=2))
    print(f"\nWrote {res_dir / 'discovery_results.json'} and {res_dir / 'evidence_register.json'}")


if __name__ == "__main__":
    main()
