"""Matched statistical benchmarks, information-matched conditional benchmarks, and FTPL-proxy robustness
for the US 2020-2025 retrospective tournament (reviewer-authored; frozen M4 code used read-only).

Question: do the structural models beat statistical models that use the SAME variables, the SAME
information set (incl. realised future oil/import/fiscal paths in conditional mode), the SAME target
anchoring and the SAME bounds/ridge - but none of the 'structure' (no slack/Taylor/fiscal/debt system)?

Run (repo root):
  research/milestone-4/.venv/bin/python -I research/reviews/milestone-4/review_code/matched_benchmarks.py
Output: research/reviews/milestone-4/outputs/matched_benchmarks.json
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t as student_t

ROOT = Path(__file__).resolve().parents[4]
M4 = ROOT / "research" / "milestone-4"
sys.path.insert(0, str(M4 / "src"))
from m4.compiler.catalog_models import MODEL_BY_ID  # noqa: E402
from m4.estimation.structural_model import _fit_bounded_ridge, _compute_unfunded_proxy  # noqa: E402
from m4.tournament.engine import run_rolling_tournament  # noqa: E402
from m4.tournament.scoring import diebold_mariano_hln  # noqa: E402

OUT = ROOT / "research" / "reviews" / "milestone-4" / "outputs"
US = pd.read_csv(M4 / "data" / "processed" / "US_rich_quarterly.csv", index_col=0)
Q = list(US.index)
ORIGINS = [q for q in Q if "2019Q4" <= q <= "2025Q3"]
H = (1, 4, 8)


def dm_rect(e1, e2, h):
    """Conservative DM variant: rectangular (truncated uniform) kernel at lag h-1, HLN factor,
    and Student-t with N/h - 1 degrees of freedom (non-overlapping effective sample)."""
    e1, e2 = np.asarray(e1), np.asarray(e2)
    d = e1 ** 2 - e2 ** 2
    T = len(d)
    dc = d - d.mean()
    lrv = dc @ dc / T + 2 * sum(dc[k:] @ dc[:-k] / T for k in range(1, h))
    if lrv <= 0:  # fall back to Bartlett if the truncated estimate is not positive
        lrv = dc @ dc / T + 2 * sum((1 - k / h) * (dc[k:] @ dc[:-k] / T) for k in range(1, h))
    stat = d.mean() / math.sqrt(max(lrv, 1e-12) / T)
    stat *= math.sqrt(max(1e-6, (T + 1 - 2 * h + h * (h - 1) / T) / T))
    dof = max(1, int(T / h) - 1)
    return {"stat": round(float(stat), 3), "p": round(float(2 * student_t.sf(abs(stat), dof)), 4), "dof": dof}


# ---------------------------------------------------------------------------------------------
# Iterated single-equation ARX "statistical twins"
# ---------------------------------------------------------------------------------------------
def ar1(x):
    x = np.asarray(x, float)
    ok = np.isfinite(x[1:]) & np.isfinite(x[:-1])
    X = np.column_stack([np.ones(ok.sum()), x[:-1][ok]])
    b, *_ = np.linalg.lstsq(X, x[1:][ok], rcond=None)
    b[1] = float(np.clip(b[1], -0.3, 0.95))
    return b


def unfunded_series(df, end_pos):
    """M7's unfunded proxy built with the engine's own function and training-window baselines."""
    tr = df.iloc[: end_pos + 1]
    s = tr["primary_surplus_gdp"].values
    b = tr["gov_debt_gdp"].values
    d_bar = -float(np.nanmedian(s))
    b_bar = float(np.nanmedian(b))
    return lambda sv, bv, dbv: _compute_unfunded_proxy(np.asarray(sv), np.asarray(bv), np.asarray(dbv), d_bar, b_bar, 0.0)


TWINS = {
    # name: (regressor list, estimator, bounds/pen spec for bounded ridge or None)
    "TW_AR1_OLS": (["pi_l"], "ols"),
    "TW_ANCHOR_OLS": (["pi_l", "pe_l"], "ols"),
    "TW_T02_VARS_OLS": (["pi_l", "pe_l", "gap_l", "oil", "oil_l", "imp_l"], "ols"),
    "TW_T02_VARS_SAME_BOUNDS_RIDGE": (["pi_l", "pe_l", "gap_l", "oil", "oil_l", "imp_l"], "bounded_ridge"),
    "TW_H01_VARS_OLS": (["pi_l", "pe_l", "oil", "oil_l", "imp_l"], "ols"),
    "TW_DEFICIT_LAG_OLS": (["pi_l", "def_l"], "ols"),
    "TW_UNFUNDED_LAG_OLS": (["pi_l", "unf_l"], "ols"),
    "TW_TRANSFERS_LAG_OLS": (["pi_l", "trf_l"], "ols"),
    "TW_DDEBT_LAG_OLS": (["pi_l", "ddebt_l"], "ols"),
    "TW_ANCHOR_UNFUNDED_GAP_OLS": (["pi_l", "pe_l", "gap_l", "unf_l"], "ols"),  # T05's variables
}
BR_SPEC = {  # T02's bounds & penalties (structural_model.py) for the same regressors
    "const": (-2.5, 5.0, 0.0), "pi_l": (0.0, 0.90, 0.2), "pe_l": (0.0, 0.95, 0.2), "gap_l": (0.0, 2.5, 1.0),
    "oil": (0.0, 0.15, 1.0), "oil_l": (0.0, 0.10, 1.0), "imp_l": (0.0, 0.45, 1.0),
}


def build_design(df, unf_fn):
    pi = df["pi_cpi"].values
    pe = df["pi_exp_adaptive"].values
    gap = df["u_gap"].values
    oil = df["pi_oil"].values
    imp = df["pi_import"].values
    deficit = -df["primary_surplus_gdp"].values
    b = df["gov_debt_gdp"].values
    db = df["d_debt_gdp"].fillna(0).values
    trf = df["gov_transfers_gdp"].values
    unf = unf_fn(-deficit, b, db)
    cols = {"pi_l": pi[:-1], "pe_l": pe[:-1], "gap_l": gap[:-1], "oil": oil[1:], "oil_l": oil[:-1], "imp_l": imp[:-1],
            "def_l": deficit[:-1], "unf_l": unf[:-1], "trf_l": trf[:-1], "ddebt_l": db[:-1]}
    return pi[1:], cols


def twin_forecast(df, pos, name, mode):
    regs, est = TWINS[name]
    tr = df.iloc[: pos + 1]
    unf_fn = unfunded_series(df, pos)
    y, cols = build_design(tr, unf_fn)
    X = np.column_stack([np.ones(len(y))] + [cols[r] for r in regs])
    ok = np.isfinite(y) & np.all(np.isfinite(X), axis=1)
    if est == "ols":
        beta, *_ = np.linalg.lstsq(X[ok], y[ok], rcond=None)
    else:
        names = ["const"] + regs
        lb = np.array([BR_SPEC[n][0] for n in names]); ub = np.array([BR_SPEC[n][1] for n in names])
        pen = np.array([BR_SPEC[n][2] for n in names])
        beta, _ = _fit_bounded_ridge(X[ok], y[ok], lb, ub, x0=(lb + ub) / 2, ridge=0.75, penalize_mask=pen)
    coef = dict(zip(["const"] + regs, beta))
    # stability guard comparable to the engine (cap persistence)
    pers = coef.get("pi_l", 0) + coef.get("pe_l", 0) * 0.15
    # auxiliary AR(1) forecasts for regressors that are not supplied
    aux = {k: ar1(tr[c].values) for k, c in [("gap", "u_gap"), ("oil", "pi_oil"), ("imp", "pi_import"),
                                              ("def", "primary_surplus_gdp"), ("trf", "gov_transfers_gdp"),
                                              ("db", "d_debt_gdp")]}
    st = {"pi": tr["pi_cpi"].iloc[-1], "pe": tr["pi_exp_adaptive"].iloc[-1], "gap": tr["u_gap"].iloc[-1],
          "oil": tr["pi_oil"].iloc[-1], "imp": tr["pi_import"].iloc[-1], "s": tr["primary_surplus_gdp"].iloc[-1],
          "b": tr["gov_debt_gdp"].iloc[-1], "db": tr["d_debt_gdp"].iloc[-1], "trf": tr["gov_transfers_gdp"].iloc[-1]}
    path = []
    for k in range(max(H)):
        fut = df.iloc[pos + 1 + k] if pos + 1 + k < len(df) else None
        if mode == "conditional" and fut is not None:
            oil_t, imp_t, s_t = float(fut["pi_oil"]), float(fut["pi_import"]), float(fut["primary_surplus_gdp"])
        else:
            oil_t = aux["oil"][0] + aux["oil"][1] * st["oil"]
            imp_t = aux["imp"][0] + aux["imp"][1] * st["imp"]
            s_t = aux["def"][0] + aux["def"][1] * st["s"]
        unf_l = float(unf_fn(np.array([st["s"]]), np.array([st["b"]]), np.array([st["db"]]))[0])
        x = {"pi_l": st["pi"], "pe_l": st["pe"], "gap_l": st["gap"], "oil": oil_t, "oil_l": st["oil"], "imp_l": st["imp"],
             "def_l": -st["s"], "unf_l": unf_l, "trf_l": st["trf"], "ddebt_l": st["db"]}
        pi_t = coef["const"] + sum(coef[r] * x[r] for r in regs)
        pi_t = float(np.clip(pi_t, -15, 35))
        path.append(pi_t)
        b_t = st["b"] + 0.0 * k  # debt held at last value for proxy purposes (twins have no debt law)
        st.update(pi=pi_t, pe=0.60 * st["pe"] + 0.15 * pi_t + 0.25 * 2.0, gap=aux["gap"][0] + aux["gap"][1] * st["gap"],
                  oil=oil_t, imp=imp_t, s=s_t, db=aux["db"][0] + aux["db"][1] * st["db"], b=b_t,
                  trf=aux["trf"][0] + aux["trf"][1] * st["trf"])
    return {h: float(np.mean(path[:h])) for h in H}, coef, pers


def twin_records(df, name, mode):
    recs = {h: [] for h in H}
    coefs = {}
    for oi, oq in enumerate(ORIGINS):
        pos = Q.index(oq)
        fc, coef, _ = twin_forecast(df, pos, name, mode)
        if oq in ("2019Q4", "2022Q4", "2025Q3"):
            coefs[oq] = {k: round(float(v), 4) for k, v in coef.items()}
        for h in H:
            if pos + h >= len(df):
                continue
            act = float(np.mean(df["pi_cpi"].iloc[pos + 1: pos + 1 + h]))
            recs[h].append({"origin": oq, "actual": act, "point": fc[h]})
    return recs, coefs


def rmse(recs):
    e = np.array([r["point"] - r["actual"] for r in recs])
    return round(float(np.sqrt(np.mean(e ** 2))), 4)


def compare(recA, recB, h):
    a = {r["origin"]: r["point"] - r["actual"] for r in recA}
    b = {r["origin"]: r["point"] - r["actual"] for r in recB}
    c = sorted(set(a) & set(b))
    ea, eb = np.array([a[o] for o in c]), np.array([b[o] for o in c])
    return {"engine_dm_p": diebold_mariano_hln(ea, eb, horizon=h)["p_value"], "conservative_dm": dm_rect(ea, eb, h), "n": len(c)}


def main():
    out = {"origins": f"{ORIGINS[0]}-{ORIGINS[-1]}", "target": "pi_cpi (CPIAUCSL), cumulative h-quarter annualized"}
    struct_ids = ["S01_Core_Accounting_Inertial", "T02_Conventional_NK_Supply", "H01_Supply_Expectations_Only",
                  "T05_FTPL_Inspired_Core", "S06_Fiscal_Valuation_FTPL", "T06_FTPL_Inspired_Sticky_Supply",
                  "H08_Full_Composite_8Mech"]
    for mode in ("unconditional", "conditional"):
        print(f"[matched] structural models, {mode}")
        sres = run_rolling_tournament(US, [MODEL_BY_ID[m] for m in struct_ids], "US", "2019Q4", "2025Q3",
                                      estimation_scheme="expanding", forecast_mode=mode, horizons=H,
                                      include_benchmarks=(mode == "unconditional"), n_sim=140,
                                      spf_df=pd.read_csv(M4 / "data/processed/US_spf_benchmarks.csv", index_col=0) if mode == "unconditional" else None)
        recs = {k: v for k, v in sres["records"].items()}
        tw = {}
        for name in TWINS:
            print(f"[matched] twin {name} {mode}")
            r, coefs = twin_records(US, name, mode)
            recs[name] = r
            tw[name] = coefs
        tbl = {m: {h: rmse(recs[m][h]) for h in H if recs[m].get(h)} for m in recs}
        pairs = [
            ("S01_Core_Accounting_Inertial", "TW_AR1_OLS"),
            ("T02_Conventional_NK_Supply", "TW_T02_VARS_OLS"),
            ("T02_Conventional_NK_Supply", "TW_T02_VARS_SAME_BOUNDS_RIDGE"),
            ("H01_Supply_Expectations_Only", "TW_H01_VARS_OLS"),
            ("S06_Fiscal_Valuation_FTPL", "TW_UNFUNDED_LAG_OLS"),
            ("S06_Fiscal_Valuation_FTPL", "TW_DEFICIT_LAG_OLS"),
            ("S06_Fiscal_Valuation_FTPL", "TW_TRANSFERS_LAG_OLS"),
            ("S06_Fiscal_Valuation_FTPL", "TW_DDEBT_LAG_OLS"),
            ("T05_FTPL_Inspired_Core", "TW_ANCHOR_UNFUNDED_GAP_OLS"),
            ("TW_DEFICIT_LAG_OLS", "TW_AR1_OLS"),
            ("TW_T02_VARS_OLS", "TW_AR1_OLS"),
            ("TW_ANCHOR_OLS", "TW_AR1_OLS"),
        ]
        if mode == "unconditional":
            pairs += [("T05_FTPL_Inspired_Core", "B07_SPF_Vintage_Matched"), ("TW_DEFICIT_LAG_OLS", "B07_SPF_Vintage_Matched"),
                      ("T05_FTPL_Inspired_Core", "B01b_RW_AtkesonOhanian_4Q")]
        cmp = {}
        for a, b in pairs:
            cmp[f"{a}__vs__{b}"] = {h: {"rmse_a": tbl[a].get(h), "rmse_b": tbl[b].get(h), **compare(recs[a][h], recs[b][h], h)}
                                    for h in H if recs[a].get(h) and recs[b].get(h)}
        # sub-period split for the fiscal models: origins up to 2021Q4 vs from 2022Q1
        split = {}
        for m in ("S06_Fiscal_Valuation_FTPL", "T05_FTPL_Inspired_Core", "S01_Core_Accounting_Inertial", "TW_DEFICIT_LAG_OLS", "TW_AR1_OLS"):
            split[m] = {}
            for h in (4,):
                early = [r for r in recs[m][h] if r["origin"] <= "2021Q4"]
                late = [r for r in recs[m][h] if r["origin"] >= "2022Q1"]
                split[m][h] = {"origins_2019Q4_2021Q4": rmse(early), "origins_2022Q1_2025Q3": rmse(late)}
        out[mode] = {"rmse": tbl, "comparisons": cmp, "twin_coefficients": tw, "fiscal_subperiod_rmse": split}
    # FTPL-proxy measurement robustness: alternative debt measure and debt-law-implied primary balance
    print("[matched] FTPL measurement robustness")
    alt = {}
    variants = {
        "baseline_GFDEGDQ188S_NIPA_primary": US,
        "BIS_market_value_debt": US.assign(gov_debt_gdp=US["bis_gov_debt_gdp"], d_debt_gdp=US["bis_gov_debt_gdp"].diff()),
        "debt_law_implied_primary_balance": US.assign(primary_surplus_gdp=US["primary_surplus_debt_implied"]),
        "fiscal_inputs_lagged_4q_placebo": US.assign(primary_surplus_gdp=US["primary_surplus_gdp"].shift(4),
                                                    gov_debt_gdp=US["gov_debt_gdp"].shift(4), d_debt_gdp=US["d_debt_gdp"].shift(4)),
    }
    for vname, dfv in variants.items():
        r = run_rolling_tournament(dfv, [MODEL_BY_ID["S06_Fiscal_Valuation_FTPL"], MODEL_BY_ID["T05_FTPL_Inspired_Core"],
                                         MODEL_BY_ID["S01_Core_Accounting_Inertial"]], "US", "2019Q4", "2025Q3",
                                   estimation_scheme="expanding", forecast_mode="unconditional", horizons=H,
                                   include_benchmarks=False, n_sim=140)
        alt[vname] = {m: {h: r["scores"][m][h]["rmse"] for h in H} for m in r["scores"]}
        alt[vname]["phi_ftpl_trace_S06"] = [(e["origin"], e["params"].get("phi_ftpl")) for e in r["param_trace"]["S06_Fiscal_Valuation_FTPL"]]
    out["ftpl_measurement_robustness_uncond"] = alt
    # Full phi_ftpl path at every origin (S06, expanding)
    from m4.estimation.structural_model import fit_structural_model
    path = []
    for oq in ORIGINS:
        f = fit_structural_model(MODEL_BY_ID["S06_Fiscal_Valuation_FTPL"], US.loc[:oq], "US")
        b0 = f.baselines
        row = US.loc[oq]
        unf = float(_compute_unfunded_proxy(np.array([row["primary_surplus_gdp"]]), np.array([row["gov_debt_gdp"]]),
                                            np.array([row["d_debt_gdp"]]), b0["d_bar"], b0["b_bar"], max(0, f.params["gamma_b"]))[0])
        path.append({"origin": oq, "phi_ftpl": round(f.params["phi_ftpl"], 4), "unfunded_at_origin": round(unf, 3),
                     "direct_contribution_pp": round(f.params["phi_ftpl"] * unf, 3)})
    out["S06_phi_path_all_origins"] = path
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "matched_benchmarks.json").write_text(json.dumps(out, indent=1))
    for mode in ("unconditional", "conditional"):
        print(f"\n== {mode} 4Q RMSE")
        for m, v in sorted(out[mode]["rmse"].items(), key=lambda kv: kv[1].get(4, 9)):
            print(f"  {m:36s} {v}")
        for k, v in out[mode]["comparisons"].items():
            if 4 in v:
                print(f"  {k:80s} 4Q {v[4]['rmse_a']} vs {v[4]['rmse_b']} engineDM p={v[4]['engine_dm_p']} consDM p={v[4]['conservative_dm']['p']}")
    print(json.dumps(out["ftpl_measurement_robustness_uncond"], indent=1)[:3000])


if __name__ == "__main__":
    main()
