"""Primary US Retrospective Out-of-Sample Tournament (2020Q1-2025Q4),
Mechanism Ablations (LOMO + Nested + Pairwise DM), Measurement Sensitivity,
and Pseudo-Real-Time ALFRED Vintage Check.

Strictly executes the frozen protocol committed in EXPERIMENTAL_PROTOCOL.md (commit b350886).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

M4 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(M4 / "src"))

from m4.compiler.catalog_models import CANDIDATE_MODELS, MODEL_BY_ID
from m4.compiler.structural import ModelSpec
from m4.data.prepare import annualized_qoq_log, one_sided_rolling_median_gap
from m4.estimation.structural_model import fit_structural_model, forecast_structural_model
from m4.tournament.engine import run_rolling_tournament
from m4.tournament.scoring import diebold_mariano_hln, score_forecast_records


ALL_MECHS = (
    "M1_DEMAND_SLACK", "M2_CAPACITY_NONLINEAR", "M3_ENERGY_IMPORT_SUPPLY",
    "M4_WAGE_CONFLICT", "M5_EXPECTATIONS_ANCHORED", "M6_FISCAL_TRANSFER_DEMAND",
    "M7_FISCAL_VALUATION_FTPL", "M8_MONETARY_CREDIT",
)


def _strip_records(res: dict) -> dict:
    return {
        "meta": res["meta"],
        "scores": res["scores"],
        "dm_tests": res["dm_tests"],
        "param_trace": res["param_trace"],
    }


def run_us_primary_tournament(us_df: pd.DataFrame, spf_df: pd.DataFrame) -> Tuple[dict, dict]:
    regimes = [
        ("fixed_pre2020_unconditional", "fixed", "unconditional", True),
        ("expanding_unconditional", "expanding", "unconditional", True),
        ("rolling_80q_unconditional", "rolling", "unconditional", True),
        ("expanding_conditional", "expanding", "conditional", False),  # NEVER mix benchmarks into conditional table!
    ]
    out = {}
    full_recs = {}
    for rname, scheme, mode, inc_bench in regimes:
        print(f"[US tournament] Running regime: {rname}...")
        res = run_rolling_tournament(
            df=us_df,
            models=CANDIDATE_MODELS,
            country_code="US",
            eval_start_origin="2019Q4",
            eval_end_origin="2025Q3",
            fixed_train_end="2019Q4",
            estimation_scheme=scheme,
            rolling_window_q=80,
            forecast_mode=mode,
            horizons=(1, 4, 8),
            target_col="pi_cpi",
            slack_col="u_gap",
            ridge=0.75,
            spf_df=spf_df if inc_bench else None,
            include_benchmarks=inc_bench,
            n_sim=140,
        )
        out[rname] = _strip_records(res)
        full_recs[rname] = res["records"]
    return out, full_recs


def run_mechanism_ablations(us_df: pd.DataFrame, full_recs: dict) -> dict:
    """1. Leave-One-Mechanism-Out (LOMO) from H08_Full_Composite_8Mech (unconditional & conditional).
       2. Nested single-mechanism additions over S01_Core_Accounting_Inertial.
       3. Five pre-specified pairwise DM tests."""
    print("[US ablations] Running LOMO (dropping each M1..M8 individually from H08)...")
    lomo_specs = [MODEL_BY_ID["H08_Full_Composite_8Mech"]]
    for drop_m in ALL_MECHS:
        kept = tuple(m for m in ALL_MECHS if m != drop_m)
        lomo_specs.append(
            ModelSpec(
                id=f"LOMO_drop_{drop_m}",
                name=f"H08 minus {drop_m}",
                family="hybrid_ablation",
                mechanisms=kept,
                hypothesis=f"LOMO ablation removing {drop_m} from H08 while preserving shared accounting substrate.",
                use_credit_channel=(drop_m != "M8_MONETARY_CREDIT"),
            )
        )

    lomo_out = {}
    for mode in ("unconditional", "conditional"):
        res = run_rolling_tournament(
            df=us_df, models=lomo_specs, country_code="US",
            eval_start_origin="2019Q4", eval_end_origin="2025Q3",
            estimation_scheme="expanding", forecast_mode=mode,
            horizons=(1, 4, 8), include_benchmarks=False, n_sim=120,
        )
        base_id = "H08_Full_Composite_8Mech"
        mode_tbl = {}
        for drop_m in ALL_MECHS:
            lid = f"LOMO_drop_{drop_m}"
            entry = {}
            for h in (1, 4, 8):
                base_rmse = res["scores"][base_id][h]["rmse"]
                drop_rmse = res["scores"][lid][h]["rmse"]
                # Positive delta_rmse_when_dropped => removing mechanism WORSENED forecasts (mechanism HELPED!)
                eb = np.array([r["point"] - r["actual"] for r in res["records"][base_id][h]])
                ed = np.array([r["point"] - r["actual"] for r in res["records"][lid][h]])
                dm = diebold_mariano_hln(eb, ed, horizon=h, loss="mse")  # negative dm => H08 better than dropped
                entry[h] = {
                    "h08_rmse": base_rmse,
                    "dropped_rmse": drop_rmse,
                    "rmse_change_when_dropped": round(drop_rmse - base_rmse, 4),
                    "pct_worsening_when_dropped": round(100.0 * (drop_rmse - base_rmse) / base_rmse, 3),
                    "dm_h08_vs_dropped": dm,
                }
            mode_tbl[drop_m] = entry
        lomo_out[mode] = mode_tbl

    # Five pre-specified pairwise comparisons from EXPERIMENTAL_PROTOCOL.md §6
    pairs = [
        ("T02_vs_H02_M2_convexity", "H02_Nonlinear_PC_Supply_Exp", "T02_Conventional_NK_Supply"),
        ("T02_vs_H03_M6_SFC_fiscal", "H03_SFC_Fiscal_Supply_Exp", "T02_Conventional_NK_Supply"),
        ("T02_vs_T06_M7_FTPL_val", "T06_FTPL_Inspired_Sticky_Supply", "T02_Conventional_NK_Supply"),
        ("T02_vs_H09_MICH_survey", "H09_US_Survey_Exp_NK_Supply", "T02_Conventional_NK_Supply"),
        ("T02_vs_B05_structural_vs_OLS", "T02_Conventional_NK_Supply", "B05_Simple_Phillips_Curve"),
    ]
    pairwise_out = {}
    for regime in ("expanding_unconditional", "expanding_conditional"):
        recs = full_recs[regime]
        pairwise_out[regime] = {}
        for pname, m_new, m_ref in pairs:
            if m_new not in recs or m_ref not in recs:
                continue
            pairwise_out[regime][pname] = {}
            for h in (1, 4, 8):
                en = np.array([r["point"] - r["actual"] for r in recs[m_new][h]])
                er = np.array([r["point"] - r["actual"] for r in recs[m_ref][h]])
                pairwise_out[regime][pname][h] = {
                    "new_model": m_new,
                    "ref_model": m_ref,
                    "new_rmse": score_forecast_records(recs[m_new][h])["rmse"],
                    "ref_rmse": score_forecast_records(recs[m_ref][h])["rmse"],
                    "dm_new_vs_ref": diebold_mariano_hln(en, er, horizon=h, loss="mse"),
                }

    return {"lomo": lomo_out, "pairwise": pairwise_out}


def run_measurement_sensitivity(us_df: pd.DataFrame) -> dict:
    """Test whether tournament rankings change under alternative defensible measurements:
      (a) Inflation targets: pi_core_cpi, pi_pce, pi_core_pce vs pi_cpi
      (b) Slack/capacity measures: y_gap_hamilton, cap_util_gap (TCU) vs u_gap
      (c) Pseudo-real-time ALFRED vintages vs latest-revised series."""
    print("[US sensitivity] Running target, capacity-measure, and ALFRED real-time vintage sensitivity...")
    core_subset = [
        MODEL_BY_ID["S01_Core_Accounting_Inertial"],
        MODEL_BY_ID["T02_Conventional_NK_Supply"],
        MODEL_BY_ID["T04_MMT_Inspired_SFC_Full"],
        MODEL_BY_ID["T06_FTPL_Inspired_Sticky_Supply"],
        MODEL_BY_ID["H02_Nonlinear_PC_Supply_Exp"],
        MODEL_BY_ID["H08_Full_Composite_8Mech"],
        MODEL_BY_ID["H09_US_Survey_Exp_NK_Supply"],
    ]

    target_sens = {}
    for tcol in ("pi_cpi", "pi_core_cpi", "pi_pce", "pi_core_pce"):
        r = run_rolling_tournament(
            us_df, core_subset, country_code="US",
            eval_start_origin="2019Q4", eval_end_origin="2025Q3",
            estimation_scheme="expanding", forecast_mode="unconditional",
            horizons=(1, 4, 8), target_col=tcol, slack_col="u_gap",
            include_benchmarks=True, n_sim=100,
        )
        target_sens[tcol] = {mid: {h: r["scores"][mid][h]["rmse"] for h in (1, 4, 8)} for mid in r["scores"]}

    slack_sens = {}
    for scol in ("u_gap", "y_gap_hamilton", "cap_util_gap"):
        r = run_rolling_tournament(
            us_df, core_subset, country_code="US",
            eval_start_origin="2019Q4", eval_end_origin="2025Q3",
            estimation_scheme="expanding", forecast_mode="unconditional",
            horizons=(1, 4, 8), target_col="pi_cpi", slack_col=scol,
            include_benchmarks=False, n_sim=100,
        )
        slack_sens[scol] = {mid: {h: r["scores"][mid][h]["rmse"] for h in (1, 4, 8)} for mid in r["scores"]}

    # Pseudo-real-time ALFRED vintage experiment on PCEPI (which undergoes non-trivial NIPA revisions!)
    alfred = json.loads((M4 / "data" / "processed" / "US_alfred_vintages.json").read_text())
    pce_v = alfred["PCEPI"]
    u_v = alfred["UNRATE"]
    gdp_v = alfred["GDPC1"]
    origins = [q for q in sorted(pce_v.keys()) if "2019Q4" <= q <= "2024Q4"]
    rt_recs = {m.id: {1: [], 4: []} for m in core_subset}
    rev_recs = {m.id: {1: [], 4: []} for m in core_subset}

    quarters = list(us_df.index)
    q_pos = {q: i for i, q in enumerate(quarters)}

    for oi, oq in enumerate(origins):
        if oq not in q_pos or oq not in u_v or oq not in gdp_v:
            continue
        pos = q_pos[oq]
        # Construct strictly real-time history snapshot at origin oq
        hist_rev = us_df.iloc[: pos + 1].copy()
        hist_rt = hist_rev.copy()
        s_pce = pd.Series(pce_v[oq]).reindex(hist_rt.index)
        s_u = pd.Series(u_v[oq]).reindex(hist_rt.index)
        s_gdp = pd.Series(gdp_v[oq]).reindex(hist_rt.index)
        # Overwrite revised columns with real-time ALFRED vintage values where available
        pi_pce_rt = annualized_qoq_log(s_pce)
        g_rt = annualized_qoq_log(s_gdp)
        ugap_rt = -one_sided_rolling_median_gap(s_u, window=20, min_periods=8)
        hist_rt["pi_pce"] = pi_pce_rt.combine_first(hist_rt["pi_pce"])
        hist_rt["unrate"] = s_u.combine_first(hist_rt["unrate"])
        hist_rt["u_gap"] = ugap_rt.combine_first(hist_rt["u_gap"])
        hist_rt["real_gdp_g"] = g_rt.combine_first(hist_rt["real_gdp_g"])

        # Score BOTH against first-release actuals (from ALFRED vintage at oq+h) AND latest actuals!
        for m in core_subset:
            f_rt = fit_structural_model(m, hist_rt, country_code="US", target_col="pi_pce", slack_col="u_gap", ridge=0.75)
            fc_rt = forecast_structural_model(f_rt, hist_rt, horizons=(1, 4), mode="unconditional", n_sim=80, seed=500 + oi)
            f_rv = fit_structural_model(m, hist_rev, country_code="US", target_col="pi_pce", slack_col="u_gap", ridge=0.75)
            fc_rv = forecast_structural_model(f_rv, hist_rev, horizons=(1, 4), mode="unconditional", n_sim=80, seed=500 + oi)
            for h in (1, 4):
                if pos + h >= len(quarters):
                    continue
                act_rev = float(np.mean(us_df["pi_pce"].iloc[pos + 1 : pos + 1 + h].values))
                # First-release actual from ALFRED vintage at target_end quarter
                tq = quarters[pos + h]
                if tq in pce_v and tq in pce_v[tq] and oq in pce_v[tq]:
                    act_rt = (400.0 / h) * float(np.log(pce_v[tq][tq] / pce_v[tq][oq]))
                else:
                    act_rt = act_rev
                for recs_dict, fc_obj, act_v in ((rt_recs, fc_rt, act_rt), (rev_recs, fc_rv, act_rev)):
                    fh = fc_obj["horizons"][h]
                    recs_dict[m.id][h].append({
                        "origin": oq, "actual": act_v, "point": fh["point_cum"], "std": fh["std_cum"],
                        "lo80": fh["lo80_cum"], "hi80": fh["hi80_cum"], "lo95": fh["lo95_cum"], "hi95": fh["hi95_cum"],
                        "origin_pi": float(hist_rt["pi_pce"].iloc[-1]),
                    })

    alfred_comp = {
        "n_origins": len(origins),
        "origin_range": f"{origins[0]}-{origins[-1]}" if origins else None,
        "realtime_alfred_pce": {mid: {h: score_forecast_records(rt_recs[mid][h]) for h in (1, 4)} for mid in rt_recs},
        "revised_latest_pce": {mid: {h: score_forecast_records(rev_recs[mid][h]) for h in (1, 4)} for mid in rev_recs},
    }
    return {
        "target_sensitivity_rmse": target_sens,
        "slack_measure_sensitivity_rmse": slack_sens,
        "alfred_realtime_vs_revised_pce": alfred_comp,
    }


def main():
    us_df = pd.read_csv(M4 / "data" / "processed" / "US_rich_quarterly.csv", index_col=0)
    spf_df = pd.read_csv(M4 / "data" / "processed" / "US_spf_benchmarks.csv", index_col=0)
    out_dir = M4 / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    tourn, full_recs = run_us_primary_tournament(us_df, spf_df)
    (out_dir / "tournament_us_results.json").write_text(json.dumps(tourn, indent=2))

    abl = run_mechanism_ablations(us_df, full_recs)
    (out_dir / "ablation_us_results.json").write_text(json.dumps(abl, indent=2))

    sens = run_measurement_sensitivity(us_df)
    (out_dir / "measurement_sensitivity_us.json").write_text(json.dumps(sens, indent=2))

    # Print crisp executive readout
    print("\n=== US EXPANDING UNCONDITIONAL (2020-2025) — TOP 12 BY 4Q RMSE ===")
    sc_u = tourn["expanding_unconditional"]["scores"]
    for mid, hmap in sorted(sc_u.items(), key=lambda kv: kv[1][4]["rmse"])[:12]:
        s1, s4, s8 = hmap[1], hmap[4], hmap.get(8, {})
        r8 = f"{s8['rmse']:.3f}" if "rmse" in s8 else "  n/a"
        print(f"  {mid:34s} | 1Q={s1['rmse']:.3f} | 4Q={s4['rmse']:.3f} (CRPS={s4['crps']:.3f}, Cov80={s4['cov80']:.2f}) | 8Q={r8}")

    print("\n=== US EXPANDING CONDITIONAL (2020-2025, Realized Oil/Imp/Fiscal) — TOP 10 BY 4Q RMSE ===")
    sc_c = tourn["expanding_conditional"]["scores"]
    for mid, hmap in sorted(sc_c.items(), key=lambda kv: kv[1][4]["rmse"])[:10]:
        s1, s4, s8 = hmap[1], hmap[4], hmap[8]
        print(f"  {mid:34s} | 1Q={s1['rmse']:.3f} | 4Q={s4['rmse']:.3f} (CRPS={s4['crps']:.3f}) | 8Q={s8['rmse']:.3f}")

    print("\n=== US LOMO ABLATION (4Q RMSE worsening when mechanism dropped from H08) ===")
    for mode in ("unconditional", "conditional"):
        print(f"  [{mode}]")
        for m, hmap in abl["lomo"][mode].items():
            d4 = hmap[4]
            print(f"    drop {m:26s}: {d4['rmse_change_when_dropped']:+.4f} ({d4['pct_worsening_when_dropped']:+.2f}%, DM p={d4['dm_h08_vs_dropped']['p_value']})")


if __name__ == "__main__":
    main()
