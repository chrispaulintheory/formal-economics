"""Data and measurement checks for the Milestone 4 review (section 4).

D1  Cross-country primary balance is debt-implied with the SAME-quarter CPI inflation in the
    denominator. Quantify (a) the mechanical inflation term
        s_mech_t = 4*b_{t-1}*(1+i/400)/(1+g/400) * [1/(1+pi_t/400) - 1/(1+pibar/400)]
    (pibar = 2%) and (b) its correlation with pi_t and with the published s_prim. In conditional
    mode the realised future s_prim path is handed to the model, so this term is realised
    inflation passed in as a 'fiscal' regressor.
D2  US: compare NIPA primary surplus with the debt-implied one (sfa_gdp) around 2020.
D3  SPF benchmark timing: origin t is matched to the survey of quarter t+1, whose h1 entry is a
    nowcast of a quarter already under way when the survey is taken.
D4  MICH is a 12-month-ahead household expectation used as E_t[pi_{t+1}] for a quarter.
Run: research/milestone-4/.venv/bin/python -I research/reviews/milestone-4/review_code/data_audit.py
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
P = ROOT / "research/milestone-4/data/processed"
OUT = ROOT / "research/reviews/milestone-4/outputs/data_audit.json"
out = {"D1_cross_country_debt_implied_surplus": {}}

for c in ("US", "GBR", "EA", "CAN", "AUS", "JPN"):
    d = pd.read_csv(P / f"{c}_harmonized_quarterly.csv", index_col=0)
    b1 = d["gov_debt_gdp"].shift(1)
    i_eff = 0.35 * d["policy_rate"].shift(1) + 0.65 * d["yield_10y"].shift(1)
    base = 4 * b1 * (1 + i_eff / 400) / (1 + d["real_gdp_g"] / 400)
    mech = base * (1 / (1 + d["pi_cpi"] / 400) - 1 / (1 + 2.0 / 400))
    s = d["primary_surplus_gdp"]
    k = pd.concat([s, mech, d["pi_cpi"]], axis=1, keys=["s", "mech", "pi"]).dropna()
    sub = k.loc["2020Q1":]
    out["D1_cross_country_debt_implied_surplus"][c] = {
        "n": len(k),
        "corr_s_prim_pi_full": round(k.s.corr(k.pi), 3),
        "corr_s_prim_pi_2020on": round(sub.s.corr(sub.pi), 3),
        "share_var_s_prim_explained_by_mech_term_2020on": round(float(np.corrcoef(sub.s, sub.mech)[0, 1] ** 2), 3),
        "mech_term_pp_gdp_per_1pp_pi_at_mean_debt": round(float(-4 * b1.mean() / 400), 3),
        "s_prim_sd": round(float(k.s.std()), 2),
        "s_prim_min": round(float(k.s.min()), 2), "s_prim_min_q": str(k.s.idxmin()),
        "s_prim_max": round(float(k.s.max()), 2), "s_prim_max_q": str(k.s.idxmax()),
    }

us = pd.read_csv(P / "US_rich_quarterly.csv", index_col=0)
w = us.loc["2019Q1":"2023Q4", ["primary_surplus_gdp", "primary_surplus_debt_implied", "sfa_gdp", "pi_cpi"]].round(2)
out["D2_us_nipa_vs_debt_implied"] = {
    "corr_full": round(us["primary_surplus_gdp"].corr(us["primary_surplus_debt_implied"]), 3),
    "sd_sfa": round(float(us["sfa_gdp"].std()), 2),
    "window_2019_2023": w.to_dict(orient="index"),
}

spf = pd.read_csv(P / "US_spf_benchmarks.csv", index_col=0)
lag = (pd.PeriodIndex(spf["spf_survey_quarter"], freq="Q") - pd.PeriodIndex(spf.index, freq="Q"))
out["D3_spf_timing"] = {
    "survey_minus_origin_quarters": sorted(set(int(x.n) for x in lag)),
    "note": "h1 benchmark = survey(t+1) forecast for quarter t+1: a mid-quarter nowcast. The structural models at origin t have no data from quarter t+1. SPF h1 therefore has an information advantage; h4 uses quarters t+1..t+4 from the same mid-quarter survey.",
    "spf_sd_hardcoded": {"h1": 1.2, "h4": 0.9},
}

mi = us[["pi_exp_survey", "pi_cpi"]].dropna() if "pi_exp_survey" in us else None
if mi is not None:
    yoy_fwd = us["pi_cpi"].rolling(4).mean().shift(-4)
    q_fwd = us["pi_cpi"].shift(-1)
    k = pd.concat([us["pi_exp_survey"], yoy_fwd, q_fwd], axis=1, keys=["mich", "yoy_next4", "q_next"]).dropna()
    out["D4_mich_horizon"] = {"corr_with_next_quarter": round(k.mich.corr(k.q_next), 3),
                              "corr_with_next_4q_average": round(k.mich.corr(k.yoy_next4), 3)}

OUT.write_text(json.dumps(out, indent=1, default=str))
for c, v in out["D1_cross_country_debt_implied_surplus"].items():
    print(c, v)
print("D2 corr", out["D2_us_nipa_vs_debt_implied"]["corr_full"], "sd sfa", out["D2_us_nipa_vs_debt_implied"]["sd_sfa"])
for q, r in out["D2_us_nipa_vs_debt_implied"]["window_2019_2023"].items():
    if q[:4] in ("2020", "2021"):
        print(" ", q, r)
print("D3", out["D3_spf_timing"]["survey_minus_origin_quarters"])
print("D4", out.get("D4_mich_horizon"))
