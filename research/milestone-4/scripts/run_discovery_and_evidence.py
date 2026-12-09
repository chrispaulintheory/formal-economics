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
    Post-review revision (relabel, do not retune): incorporates Milestone 4 independent review
    findings — blind-control failures, Holm/BH multiple-testing corrections (0/583 surviving),
    FTPL timing-placebo failure, withdrawal of cross-country conditional fiscal evidence, and
    explicit separation of 'INERT / NOT TESTED (bound-pinned)' from 'rejected by data'."""
    lomo_u = us_abl["lomo"]["unconditional"]
    lomo_c = us_abl["lomo"]["conditional"]
    xc_u = xc["panel_aggregates"]["unconditional"]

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

    # Explicit post-review epistemic metadata per mechanism (grounded in research/reviews/milestone-4/)
    review_meta = {
        "M1_DEMAND_SLACK": {
            "synthetic_blind_status": "Developer World A recovered, but failed independent blind World A (3/8 strong, 0/8 weak when lag structure differs); false-identified 2/8 in D1",
            "pred_uncond": "no_measurable_gain (not significant after Holm/BH)",
            "pred_cond": "no_measurable_gain (not significant after Holm/BH)",
            "xc_status": "unconditional spread within MC noise (~0.02); cross-country conditional WITHDRAWN (fiscal leak)",
            "disposition": "REVISE_MEASUREMENT_AND_LAGS",
            "review_caveat": "No measurable contribution in 2020-2025 with lagged u_gap; observable TCU performed better in US CPI sensitivity.",
        },
        "M2_CAPACITY_NONLINEAR": {
            "synthetic_blind_status": "Not isolated cleanly; blind World A recovery only 3/8 strong",
            "pred_uncond": "INERT_NOT_TESTED (kappa_nl pinned near 0 by bounds/penalties; H02 vs T02 diff 0.006 is below MC noise ~0.02)",
            "pred_cond": "INERT_NOT_TESTED (kappa_nl pinned near 0 by bounds/penalties)",
            "xc_status": "INERT_NOT_TESTED (collapsed to T02 in GBR/EA/CAN/JPN); cross-country conditional WITHDRAWN",
            "disposition": "NOT_TESTED_INERT_IN_M4_REBUILD_IN_M5",
            "review_caveat": "Switched off by estimator bounds/penalties and used unemployment^2 rather than physical capacity (TCU). Must NOT be reported as rejected by data.",
        },
        "M3_ENERGY_IMPORT_SUPPLY": {
            "synthetic_blind_status": "Recovered 8/8 in independent blind World B strong (3/8 weak); 1/8 false ID in D2",
            "pred_uncond": "harmful_unconditionally (-11.4% LOMO; unpredictable future oil via AR(1))",
            "pred_cond": "helpful_ONLY_given_realized_future_oil (+14.6% LOMO; NOT significant after Holm/BH; OLS twin beats T02 by 12-17%)",
            "xc_status": "unconditional H01 spread (0.065 vs null) small; cross-country conditional WITHDRAWN (fiscal leak)",
            "disposition": "RETAIN_CONDITIONAL_ENERGY_PASSTHROUGH_ONLY",
            "review_caveat": "Conditional gain is the value of perfect foresight of future oil/import prices, not unconditional forecast skill; OLS twin with same inputs outperforms structural T02.",
        },
        "M4_WAGE_CONFLICT": {
            "synthetic_blind_status": "FAILED blind confounder F1: false-recovered CONFLICT 8/8 (DM p<=0.021) when wages were a non-causal proxy!",
            "pred_uncond": "slight_drag (-1.0% LOMO; not significant after Holm/BH)",
            "pred_cond": "modest_point_gain_not_significant (+3.4% LOMO, raw p=0.16; fails Holm/BH)",
            "xc_status": "harmed by missing wage data in CAN/EA; cross-country conditional WITHDRAWN",
            "disposition": "RETAIN_AS_UNIDENTIFIED_REQUIRES_CAUSAL_DESIGN",
            "review_caveat": "Blind world F1 proves forecast improvement from wage series cannot separate wage-push conflict from a non-causal proxy responding to hidden shocks.",
        },
        "M5_EXPECTATIONS_ANCHORED": {
            "synthetic_blind_status": "Poor recovery in independent blind World C (3/8 conditional, 2/8 unconditional)",
            "pred_uncond": "unestablished (+1.2% LOMO, raw p=0.64; anchoring partly hard-coded in pi_exp_adaptive 0.60/0.15/0.25)",
            "pred_cond": "unestablished (+5.6% LOMO, raw p=0.41; fails Holm/BH; OLS twin beats H01 by 17%)",
            "xc_status": "unconditional H01 edge (0.065 vs null) reflects hard-coded 2% shrinkage; cross-country conditional WITHDRAWN",
            "disposition": "REBUILD_EXPECTATIONS_AND_TEST_PROSPECTIVELY",
            "review_caveat": "Anchoring is partly imposed by data construction (C6) rather than estimated; MICH is a 12-month expectation used as 1-quarter (horizon mismatch). Testable prospectively in US H09 vs adaptive (~1 pp spread).",
        },
        "M6_FISCAL_TRANSFER_DEMAND": {
            "synthetic_blind_status": "Not independently identifiable in current probe suite",
            "pred_uncond": "INERT_NOT_TESTED (+0.08% LOMO; C4 perturbation moves inflation only 0.005 pp)",
            "pred_cond": "INERT_NOT_TESTED (+0.79% LOMO; raw p=0.15)",
            "xc_status": "cross-country conditional WITHDRAWN (debt-implied surplus leaks realized inflation/GDP)",
            "disposition": "NOT_TESTED_INERT_IN_M4_REBUILD_IN_M5",
            "review_caveat": "Virtually inert under current bounds/penalties; needs disaggregated household transfers and cash-flow OECD/IMF primary balances with placebo tests in Milestone 5.",
        },
        "M7_FISCAL_VALUATION_FTPL": {
            "synthetic_blind_status": "FAILED blind confounder F2: false-recovered FISCAL_VALUATION 7/8 when deficits merely responded to a hidden shock!",
            "pred_uncond": "predictive_association_with_fiscal_size_one_episode_NOT_mechanism_specific (US 2020-2022 only; phi=-0.053 unconstrained pre-2020; survives 4Q timing placebo; fails Holm/BH: full-family BH q>=0.28, 8-test LOMO BH q=0.21; matched by plain lagged-proxy OLS)",
            "pred_cond": "not_significant (+3.4% LOMO, raw p=0.13; fails Holm/BH)",
            "xc_status": "does NOT generalize unconditionally; cross-country conditional WITHDRAWN (debt-implied surplus leaks realized inflation/GDP); EA category error",
            "disposition": "UNIDENTIFIED_PLACEBO_ROBUST_REBUILD_IN_M5",
            "review_caveat": "Predictive association with fiscal size in one episode; placebo-robust (shifting fiscal data 4Q late preserves ~3.5% gain), hence NOT mechanism-specific evidence for FTPL. Requires public debt (FYGFDPUN), CBO expected-surplus vintages, and dated policy-event tests.",
        },
        "M8_MONETARY_CREDIT": {
            "synthetic_blind_status": "Embedded in closure; credit channel not isolated",
            "pred_uncond": "INERT_NOT_TESTED (delta_cr = delta_ds = 0 on bound; T07 identical to T01)",
            "pred_cond": "INERT_NOT_TESTED (+0.01% LOMO)",
            "xc_status": "INERT_NOT_TESTED; cross-country conditional WITHDRAWN",
            "disposition": "NOT_TESTED_INERT_IN_M4_REBUILD_IN_M5",
            "review_caveat": "Credit/debt-service parameters pinned at zero by bounds/penalties; must NOT be reported as rejected by the data.",
        },
    }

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
        rm = review_meta[mid]

        register.append({
            "mechanism_id": mid,
            "name": mspec.name,
            "categories": {
                "symbolic_equation_inventory_checked": True,
                "estimated_model_verified_accounting_coupled": (
                    "partial_via_M6_or_M7_only (compiler verifies symbolic inventory, NOT estimated single-equation fits; accounting does not reach inflation in 13/24 models)"
                ),
                "institutionally_supported": (
                    "sovereign_fiat_only (explicit scope caveat in Euro Area monetary union)"
                    if mspec.requires_sovereign_fiat else "supported_across_all_6_economies"
                ),
                "independent_blind_synthetic_controls": rm["synthetic_blind_status"],
                "predictively_useful_unconditional_us": rm["pred_uncond"],
                "predictively_useful_conditional_us": rm["pred_cond"],
                "multiple_testing_survival_holm_bh_lt_0.10": "NONE (0 / 583 US DM tests survive Holm or BH < 0.10)",
                "cross_country_evidence": rm["xc_status"],
                "supported_by_causal_identification": (
                    "NOT_CAUSALLY_IDENTIFIED "
                    "(blind controls F1/F2 confirm forecast gain cannot distinguish causes from non-causal proxies)"
                ),
                "sensitive_to_measurement_choices": (
                    "high (uses u_gap^2 not TCU; latent NAIRU)" if mid in ("M1_DEMAND_SLACK", "M2_CAPACITY_NONLINEAR")
                    else "very_high (GFDEGDQ188S includes intragov debt; expected PV surpluses unmeasured; survives 4Q timing placebo)" if mid == "M7_FISCAL_VALUATION_FTPL"
                    else "high (hard-coded 0.60/0.15/0.25 anchoring; MICH 12M-as-1Q mismatch)" if mid == "M5_EXPECTATIONS_ANCHORED"
                    else "moderate (missing CAN/EA wages; ULC vs AHE)" if mid == "M4_WAGE_CONFLICT"
                    else "low_to_moderate"
                ),
            },
            "quantitative_evidence_us_2020_2025": {
                "lomo_uncond_1q_delta": lu1["rmse_change_when_dropped"],
                "lomo_uncond_4q_delta": lu4["rmse_change_when_dropped"],
                "lomo_uncond_4q_raw_dm_p": lu4["dm_h08_vs_dropped"]["p_value"],
                "lomo_cond_1q_delta": lc1["rmse_change_when_dropped"],
                "lomo_cond_4q_delta": lc4["rmse_change_when_dropped"],
                "lomo_cond_4q_raw_dm_p": lc4["dm_h08_vs_dropped"]["p_value"],
                "standalone_us_uncond_4q_rmse": us_u4,
                "standalone_us_cond_4q_rmse": us_c4,
                "panel6_uncond_4q_rmse": xc_m_u4,
                "panel6_cond_4q_rmse": "WITHDRAWN_DUE_TO_INFLATION_LEAK_IN_DEBT_IMPLIED_SURPLUS",
                "null_S01_us_uncond_4q_rmse": s01_us_u4,
                "null_S01_us_cond_4q_rmse": s01_us_c4,
            },
            "post_review_caveat": rm["review_caveat"],
            "specification_vs_mechanism_note": (
                f"Evidence reflects this specific parametric quarterly specification ({mspec.mathematical_representation}), "
                f"NOT a definitive verdict on the broader economic concept."
            ),
            "disposition": rm["disposition"],
        })
    return {
        "revision_status": "POST_M4_REVIEW_RELABELED_NOT_RETUNED",
        "multiple_testing_note": "0 / 583 US DM tests survive Holm or Benjamini-Hochberg adjustment at q < 0.10 (see results/multiple_testing_summary.json).",
        "cross_country_conditional_status": "WITHDRAWN (debt-implied primary surplus mathematically embeds realized CPI inflation, GDP growth, and market-value bond swings).",
        "mechanisms": register,
    }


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
