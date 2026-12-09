"""Independent audit of the Milestone 5 oil-supply LP-IV case study.

Imports Gemini's dataset builder and LP-IV routine read-only (no modification), then:
  1. reproduces the headline numbers in results/real_world_oil_case_study.json;
  2. computes Anderson-Rubin (weak-IV robust) 95% confidence sets by test inversion,
     using the same HAC reduced form the developer uses for the AR p-value;
  3. re-runs the focal horizons under alternative instrument codings and samples;
  4. checks whether the naive OLS estimate lies inside the IV confidence interval
     (i.e. whether "OLS is biased" is actually supported);
  5. counts how many of the 6 outcomes x 7 horizons survive a Holm correction.

Run:  research/milestone-5/.venv/bin/python research/reviews/milestone-5/review_code/oil_iv_audit.py
Writes research/reviews/milestone-5/outputs/oil_iv_audit.json
"""
from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[4]
M5 = ROOT / "research" / "milestone-5"
sys.path.insert(0, str(M5 / "src"))

from m5.empirical import oil_supply_case_study as oc  # noqa: E402

OUT = ROOT / "research" / "reviews" / "milestone-5" / "outputs" / "oil_iv_audit.json"


def base_df():
    us = pd.read_csv(M5 / "data" / "processed" / "US_repaired_quarterly.csv", index_col=0)
    return oc.build_case_study_dataset(us)


def lp_frame(df, ycol, xcol, zcol, h, include_igrea=True, igrea_contemp=True):
    w = pd.DataFrame(index=df.index)
    w["y_h"] = df[ycol].shift(-h) - df[ycol].shift(1)
    w["x"] = df[xcol]
    w["z"] = df[zcol]
    w["const"] = 1.0
    w["pi_l1"] = df["pi_cpi"].shift(1)
    w["pi_l2"] = df["pi_cpi"].shift(2)
    w["ugap_l1"] = df["u_gap"].shift(1)
    w["ff_l1"] = df["policy_rate"].shift(1)
    w["oil_l1"] = df[xcol].shift(1)
    ex = ["const", "pi_l1", "pi_l2", "ugap_l1", "ff_l1", "oil_l1"]
    if include_igrea:
        if igrea_contemp:
            w["igrea_0"] = df["igrea"]
            ex.append("igrea_0")
        w["igrea_l1"] = df["igrea"].shift(1)
        ex.append("igrea_l1")
    return w.dropna(), ex, max(4, h + 2)


def ar_confidence_set(w, ex, bw, scale=10.0, grid=np.linspace(-3, 3, 6001)):
    """AR set {b : coef on z in regression of (y - b x) on [ex, z] has HAC p >= .05}. b is per 1% oil."""
    X = w[ex + ["z"]].values
    acc = []
    for b in grid / scale:
        r = sm.OLS(w["y_h"].values - b * w["x"].values, X).fit(cov_type="HAC", cov_kwds={"maxlags": bw})
        acc.append(r.pvalues[-1] >= 0.05)
    acc = np.array(acc)
    g = grid
    if not acc.any():
        return {"set": "empty", "bounded": True}
    bounded = not (acc[0] or acc[-1])
    # report as union of intervals
    ivs, start = [], None
    for i, a in enumerate(acc):
        if a and start is None:
            start = g[i]
        if (not a or i == len(acc) - 1) and start is not None:
            ivs.append([round(float(start), 3), round(float(g[i - 1] if not a else g[i]), 3)])
            start = None
    return {"intervals_per_10pct_oil": ivs, "bounded_within_grid_pm3": bounded}


def run(df, ycol, h, zcol="z_oil_supply", xcol="d_ln_brent_pct", include_igrea=True, igrea_contemp=True):
    if igrea_contemp:
        r = oc.run_lp_iv_horizon(df, ycol, xcol, zcol, h, include_igrea=include_igrea)
    else:
        # developer routine has no switch for lagged-only IGREA; replicate it with igrea_0 removed
        from linearmodels.iv import IV2SLS
        w, ex, bw = lp_frame(df, ycol, xcol, zcol, h, include_igrea, igrea_contemp=False)
        f = IV2SLS(w["y_h"], w[ex], w[["x"]], w[["z"]]).fit(cov_type="kernel", kernel="bartlett", bandwidth=bw)
        o = sm.OLS(w["y_h"], w[ex + ["x"]]).fit(cov_type="HAC", cov_kwds={"maxlags": bw})
        rf = sm.OLS(w["y_h"], w[ex + ["z"]]).fit(cov_type="HAC", cov_kwds={"maxlags": bw})
        ci = f.conf_int().loc["x"]
        r = {"n": len(w), "lp_iv_effect": round(10 * float(f.params["x"]), 4),
             "lp_iv_se": round(10 * float(f.std_errors["x"]), 4),
             "lp_iv_ci95": [round(10 * float(ci["lower"]), 4), round(10 * float(ci["upper"]), 4)],
             "lp_iv_p": round(float(f.pvalues["x"]), 5),
             "first_stage_f": round(float(f.first_stage.diagnostics.loc["x", "f.stat"]), 2),
             "anderson_rubin_p": round(float(rf.pvalues["z"]), 5),
             "naive_lp_ols_effect": round(10 * float(o.params["x"]), 4),
             "naive_lp_ols_se": round(10 * float(o.bse["x"]), 4)}
    w, ex, bw = lp_frame(df, ycol, xcol, zcol, h, include_igrea, igrea_contemp)
    r["ar_confidence_set"] = ar_confidence_set(w, ex, bw)
    lo, hi = r["lp_iv_ci95"]
    r["ols_inside_iv_ci95"] = bool(lo <= r["naive_lp_ols_effect"] <= hi)
    return {k: r[k] for k in ("n", "lp_iv_effect", "lp_iv_se", "lp_iv_ci95", "lp_iv_p", "first_stage_f",
                              "anderson_rubin_p", "naive_lp_ols_effect", "naive_lp_ols_se",
                              "ols_inside_iv_ci95", "ar_confidence_set")}


def recode(df, name, mapping):
    d = df.copy()
    d[name] = 0.0
    for q, v in mapping.items():
        if q in d.index:
            d.loc[q, name] = v
    return d


def holm(pvals):
    items = sorted(pvals.items(), key=lambda kv: kv[1])
    m = len(items)
    rej, out = True, {}
    for i, (k, p) in enumerate(items):
        thr = 0.05 / (m - i)
        rej = rej and p < thr
        out[k] = rej
    return out


def main():
    df = base_df()
    ev = {q: v for q, (v, _) in oc.DATED_EXTERNAL_OIL_SUPPLY_EVENTS.items()}
    published = json.loads((M5 / "results" / "real_world_oil_case_study.json").read_text())

    outcomes = {"headline_cpi_pct": ("ln_cpi", True), "core_cpi_pct": ("ln_core_cpi", True),
                "core_pce_pct": ("ln_core_pce", True), "ppi_energy_pct": ("ln_ppi_eng", True),
                "mich_1y_exp_pp": ("mich_1y", False), "indpro_activity_neg_control_pct": ("ln_indpro", True)}
    horizons = [0, 1, 2, 3, 4, 6, 8]

    # 1+2. reproduce full IRF grid, add AR sets
    grid = {}
    pv = {}
    for lab, (col, _) in outcomes.items():
        grid[lab] = []
        for h in horizons:
            r = run(df, col, h)
            r["horizon_q"] = h
            grid[lab].append(r)
            pv[f"{lab}|h{h}"] = r["lp_iv_p"]
    repro = {}
    pub_irf = published["irfs_per_10pct_oil_shock"]
    for lab in outcomes:
        if lab in pub_irf:
            mism = [h for h, a, b in zip(horizons, grid[lab], pub_irf[lab])
                    if abs(a["lp_iv_effect"] - b["lp_iv_effect"]) > 1e-3]
            repro[lab] = "identical" if not mism else f"mismatch at h={mism}"
    hol = holm(pv)
    n_nominal = sum(p < 0.05 for p in pv.values())
    n_holm = sum(hol.values())

    # 3. robustness at focal horizons h=1 (headline) and h=4 (headline, core)
    codings = {
        "developer_weights": ev,
        "equal_weight_sign_only": {q: float(np.sign(v)) for q, v in ev.items()},
        "drop_katrina_2005Q3": {q: v for q, v in ev.items() if q != "2005Q3"},
        "drop_covid_2020": {q: v for q, v in ev.items() if not q.startswith("2020")},
        "drop_2022": {q: v for q, v in ev.items() if not q.startswith("2022")},
        "drop_katrina_covid_2022": {q: v for q, v in ev.items()
                                    if q != "2005Q3" and not q.startswith("2020") and not q.startswith("2022")},
        "disruptions_only_positive": {q: v for q, v in ev.items() if v > 0},
    }
    focal = [("headline_cpi_pct", "ln_cpi", 1), ("headline_cpi_pct", "ln_cpi", 4), ("core_cpi_pct", "ln_core_cpi", 4),
             ("indpro_activity_neg_control_pct", "ln_indpro", 1)]
    rob = {}
    for cname, mp in codings.items():
        d = recode(df, "z_alt", mp)
        rob[cname] = {f"{lab}|h{h}": run(d, col, h, zcol="z_alt") for lab, col, h in focal}
    samples = {
        "full_1990_2026": df,
        "pre2020_1990_2019": df.loc[:"2019Q4"],
        "pre2008_1990_2007": df.loc[:"2007Q4"],
        "post2000_2000_2026": df.loc["2000Q1":],
    }
    samp = {s: {f"{lab}|h{h}": run(d, col, h) for lab, col, h in focal} for s, d in samples.items()}
    ctrl = {
        "igrea_contemp_and_lag(developer)": {f"{lab}|h{h}": run(df, col, h) for lab, col, h in focal},
        "igrea_lag_only": {f"{lab}|h{h}": run(df, col, h, igrea_contemp=False) for lab, col, h in focal},
        "no_igrea": {f"{lab}|h{h}": run(df, col, h, include_igrea=False) for lab, col, h in focal},
    }
    # event-count sanity
    used = df.loc["1990Q2":"2024Q2", "z_oil_supply"]
    out = {
        "reproduction_of_published_irfs": repro,
        "irf_grid_with_ar_sets": grid,
        "multiple_testing": {"n_tests": len(pv), "nominal_p_lt_05": n_nominal, "holm_rejections": n_holm,
                             "holm_survivors": [k for k, v in hol.items() if v]},
        "instrument_codings": rob,
        "sample_splits": samp,
        "igrea_control_variants": ctrl,
        "instrument_nonzero_quarters_in_estimation_window": int((used != 0).sum()),
        "instrument_note": "19 judgment-weighted event quarters; weights are not derived from measured barrels.",
    }
    OUT.write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps({"repro": repro, "multiple_testing": out["multiple_testing"]}, indent=1))
    for block, d in (("codings", rob), ("samples", samp), ("controls", ctrl)):
        print("==", block)
        for k, v in d.items():
            print(k, {kk: (vv["lp_iv_effect"], vv["lp_iv_p"], vv["first_stage_f"], vv["naive_lp_ols_effect"],
                           vv["ols_inside_iv_ci95"], vv["ar_confidence_set"].get("intervals_per_10pct_oil"))
                      for kk, vv in v.items()})


if __name__ == "__main__":
    main()
