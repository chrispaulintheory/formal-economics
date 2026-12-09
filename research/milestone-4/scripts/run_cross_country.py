"""Cross-Country 6-Economy Mechanism Tournament (US, GBR, EA, CAN, AUS, JPN),
Pooled & Leave-One-Country-Out (LOCO) Transfer, Institutional Regime Analysis,
and Common Global Shock Decomposition (Milestone 4 §12)."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd

M4 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(M4 / "src"))

from m4.compiler.catalog_models import CANDIDATE_MODELS, MODEL_BY_ID
from m4.data.catalog import COUNTRIES
from m4.estimation.structural_model import fit_structural_model, forecast_structural_model
from m4.tournament.engine import run_rolling_tournament
from m4.tournament.scoring import diebold_mariano_hln, score_forecast_records


# Harmonized 14-model cross-country suite (excludes US-only MICH survey models H09/H10;
# note M4 wage conflict automatically activates on US/GBR/AUS/JPN where harmonized OECD wages exist!)
XC_MODEL_IDS = [
    "S01_Core_Accounting_Inertial",
    "S02_Demand_Linear_PC",
    "S03_Capacity_Nonlinear",
    "S04_Supply_Energy_Import",
    "S05_Wage_Conflict",
    "S06_Fiscal_Valuation_FTPL",
    "T01_Conventional_NK_Lite",
    "T02_Conventional_NK_Supply",
    "T03_MMT_Inspired_SFC_Capacity",
    "T04_MMT_Inspired_SFC_Full",
    "T05_FTPL_Inspired_Core",
    "T06_FTPL_Inspired_Sticky_Supply",
    "T07_Private_Credit_Monetary",
    "H01_Supply_Expectations_Only",
    "H02_Nonlinear_PC_Supply_Exp",
    "H03_SFC_Fiscal_Supply_Exp",
    "H05_Dual_Fiscal_Demand_Valuation",
    "H08_Full_Composite_8Mech",
]


def load_panels() -> Dict[str, pd.DataFrame]:
    pdir = M4 / "data" / "processed"
    return {code: pd.read_csv(pdir / f"{code}_harmonized_quarterly.csv", index_col=0) for code in COUNTRIES}


def run_country_tournaments(panels: Dict[str, pd.DataFrame]) -> dict:
    models = [MODEL_BY_ID[mid] for mid in XC_MODEL_IDS]
    out = {}
    for code, df in panels.items():
        print(f"[Cross-Country] Running {code} ({COUNTRIES[code].currency_regime})...")
        out[code] = {"currency_regime": COUNTRIES[code].currency_regime}
        for mode, inc_b in (("unconditional", True), ("conditional", False)):
            # Use latest origin allowing at least 1Q target within 2025Q4
            res = run_rolling_tournament(
                df=df,
                models=models,
                country_code=code,
                eval_start_origin="2019Q4",
                eval_end_origin="2025Q3",
                estimation_scheme="expanding",
                forecast_mode=mode,
                horizons=(1, 4, 8),
                target_col="pi_cpi",
                slack_col="u_gap",
                ridge=0.75,
                include_benchmarks=inc_b,
                n_sim=100,
            )
            out[code][mode] = {
                "meta": res["meta"],
                "scores": res["scores"],
                "dm_tests": res["dm_tests"],
            }
    return out


def run_loco_and_pooled_transfer(panels: Dict[str, pd.DataFrame]) -> dict:
    """Leave-One-Country-Out (LOCO) cross-economy transfer test:
    Estimate structural parameters on the OTHER 5 economies (strictly <= 2019Q4, pooled panel),
    then forecast the held-out 6th economy over 2020Q1-2025Q4 (using ONLY the target country's
    pre-2020 baselines b_bar/g_bar/pi_star) and compare against country-specific estimation!"""
    print("[Cross-Country] Running Leave-One-Country-Out (LOCO) transfer experiment...")
    test_models = [
        MODEL_BY_ID["S01_Core_Accounting_Inertial"],
        MODEL_BY_ID["T02_Conventional_NK_Supply"],
        MODEL_BY_ID["H02_Nonlinear_PC_Supply_Exp"],
        MODEL_BY_ID["H03_SFC_Fiscal_Supply_Exp"],
        MODEL_BY_ID["T06_FTPL_Inspired_Sticky_Supply"],
    ]
    loco_out = {}
    for target_code in COUNTRIES:
        t_df = panels[target_code]
        # Build pooled pre-2020 training DataFrame from the OTHER 5 countries (strictly <= 2019Q4)
        # Concatenate with 1-row NaN separator between countries so lag boundaries NEVER cross countries!
        other_dfs = []
        for c, cdf in panels.items():
            if c == target_code:
                continue
            sub = cdf.loc[:"2019Q4"].copy()
            # Drop initial missing debt rows in JPN/EA
            sub = sub.dropna(subset=["pi_cpi", "u_gap", "primary_surplus_gdp", "gov_debt_gdp"])
            other_dfs.append(sub)
            nan_sep = pd.DataFrame(np.nan, index=[f"SEP_{c}"], columns=sub.columns)
            other_dfs.append(nan_sep)
        pooled_train = pd.concat(other_dfs, axis=0)
        own_train = t_df.loc[:"2019Q4"].dropna(subset=["pi_cpi", "u_gap", "primary_surplus_gdp", "gov_debt_gdp"])

        quarters = list(t_df.index)
        q_pos = {q: i for i, q in enumerate(quarters)}
        origins = [q for q in quarters if "2019Q4" <= q <= "2025Q3"]

        loco_out[target_code] = {}
        for m in test_models:
            # Fit on OTHER 5 countries (pooled LOCO) vs OWN country pre-2020
            fit_loco = fit_structural_model(m, pooled_train, country_code=target_code, ridge=0.75)
            fit_own = fit_structural_model(m, own_train, country_code=target_code, ridge=0.75)
            # Keep target country's own pre-2020 institutional steady-state baselines (b_bar, s_bar, r_star, pi_star)
            # while transferring ONLY the behavioral mechanism slope parameters from the other 5 countries!
            fit_loco.baselines = dict(fit_own.baselines)

            recs_loco = {4: [], 8: []}
            recs_own = {4: [], 8: []}
            for oi, oq in enumerate(origins):
                pos = q_pos[oq]
                hist = t_df.iloc[: pos + 1]
                fut = t_df.iloc[pos + 1 : pos + 9]
                fc_l = forecast_structural_model(fit_loco, hist, horizons=(4, 8), mode="conditional", future_exog_df=fut, n_sim=80, seed=700 + oi)
                fc_o = forecast_structural_model(fit_own, hist, horizons=(4, 8), mode="conditional", future_exog_df=fut, n_sim=80, seed=700 + oi)
                for h in (4, 8):
                    if pos + h >= len(quarters):
                        continue
                    act = float(np.mean(t_df["pi_cpi"].iloc[pos + 1 : pos + 1 + h].values))
                    for rd, fco in ((recs_loco, fc_l), (recs_own, fc_o)):
                        fh = fco["horizons"][h]
                        rd[h].append({
                            "origin": oq, "actual": act, "point": fh["point_cum"], "std": fh["std_cum"],
                            "lo80": fh["lo80_cum"], "hi80": fh["hi80_cum"], "lo95": fh["lo95_cum"], "hi95": fh["hi95_cum"],
                            "origin_pi": float(hist["pi_cpi"].iloc[-1]),
                        })
            loco_out[target_code][m.id] = {
                h: {
                    "loco_pooled_rmse": score_forecast_records(recs_loco[h])["rmse"],
                    "own_fixed_rmse": score_forecast_records(recs_own[h])["rmse"],
                    "transfer_gap_pct": round(
                        100.0 * (score_forecast_records(recs_loco[h])["rmse"] - score_forecast_records(recs_own[h])["rmse"])
                        / max(1e-6, score_forecast_records(recs_own[h])["rmse"]),
                        2,
                    ),
                }
                for h in (4, 8)
            }
    return loco_out


def compute_common_global_shock_diagnostics(panels: Dict[str, pd.DataFrame]) -> dict:
    """Measure cross-country inflation comovement in 2020-2025 vs 1999-2019 (PCA variance share
    of PC1 & mean pairwise correlation) to quantify effective independent country count!"""
    pi_df = pd.DataFrame({c: df["pi_cpi"] for c, df in panels.items()})
    out = {}
    for label, start, end in (("pre2020_1999_2019", "1999Q1", "2019Q4"), ("surge_2020_2025", "2020Q1", "2025Q4")):
        sub = pi_df.loc[start:end].dropna()
        corr = sub.corr().values
        n = corr.shape[0]
        off_diag = corr[np.triu_indices(n, k=1)]
        eigs = np.sort(np.linalg.eigvalsh(corr))[::-1]
        pc1_share = float(eigs[0] / np.sum(eigs))
        # Effective number of independent economies via Meff = (sum eig)^2 / sum(eig^2) (participation ratio)
        eff_countries = float((np.sum(eigs) ** 2) / np.sum(eigs ** 2))
        out[label] = {
            "n_quarters": int(len(sub)),
            "mean_pairwise_corr": round(float(np.mean(off_diag)), 4),
            "min_pairwise_corr": round(float(np.min(off_diag)), 4),
            "max_pairwise_corr": round(float(np.max(off_diag)), 4),
            "pc1_variance_share": round(pc1_share, 4),
            "effective_independent_economies": round(eff_countries, 2),
        }
    return out


def main():
    panels = load_panels()
    xc = run_country_tournaments(panels)
    loco = run_loco_and_pooled_transfer(panels)
    common = compute_common_global_shock_diagnostics(panels)

    # Compute cross-country panel averages (all 6 economies + sovereign-only 5 vs EA monetary union)
    agg = {}
    for mode in ("unconditional", "conditional"):
        mids = sorted(xc["US"][mode]["scores"].keys())
        agg[mode] = {}
        for mid in mids:
            agg[mode][mid] = {}
            for h in (1, 4, 8):
                vals_all = [xc[c][mode]["scores"][mid][h]["rmse"] for c in COUNTRIES if mid in xc[c][mode]["scores"]]
                vals_sov = [xc[c][mode]["scores"][mid][h]["rmse"] for c in COUNTRIES if c != "EA" and mid in xc[c][mode]["scores"]]
                val_ea = xc["EA"][mode]["scores"][mid][h]["rmse"] if mid in xc["EA"][mode]["scores"] else None
                agg[mode][mid][h] = {
                    "mean_rmse_all6": round(float(np.mean(vals_all)), 4),
                    "mean_rmse_sovereign5": round(float(np.mean(vals_sov)), 4),
                    "ea_monetary_union_rmse": val_ea,
                }

    payload = {
        "countries": xc,
        "panel_aggregates": agg,
        "loco_transfer": loco,
        "common_global_shock_diagnostics": common,
    }
    out_path = M4 / "results" / "tournament_cross_country_results.json"
    out_path.write_text(json.dumps(payload, indent=2))

    print("\n=== COMMON GLOBAL SHOCK DIAGNOSTICS (6 ECONOMIES) ===")
    print(json.dumps(common, indent=2))

    print("\n=== CROSS-COUNTRY 6-ECONOMY MEAN 4Q RMSE (UNCONDITIONAL, TOP 10) ===")
    for mid, hmap in sorted(agg["unconditional"].items(), key=lambda kv: kv[1][4]["mean_rmse_all6"])[:10]:
        s4 = hmap[4]
        print(f"  {mid:34s} | All6={s4['mean_rmse_all6']:.3f} | Sov5={s4['mean_rmse_sovereign5']:.3f} | EA={s4['ea_monetary_union_rmse']:.3f}")

    print("\n=== CROSS-COUNTRY 6-ECONOMY MEAN 4Q RMSE (CONDITIONAL, TOP 10) ===")
    for mid, hmap in sorted(agg["conditional"].items(), key=lambda kv: kv[1][4]["mean_rmse_all6"])[:10]:
        s4 = hmap[4]
        print(f"  {mid:34s} | All6={s4['mean_rmse_all6']:.3f} | Sov5={s4['mean_rmse_sovereign5']:.3f} | EA={s4['ea_monetary_union_rmse']:.3f}")


if __name__ == "__main__":
    main()
