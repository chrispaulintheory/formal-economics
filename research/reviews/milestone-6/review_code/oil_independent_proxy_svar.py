"""Reviewer's independent proxy-SVAR re-estimation of Känzig (2021) from the raw files (no engine code used).

VAR in 100*log levels of [real oil price = POIL/CPI, OILPROD, OILSTOCKS, WORLDIP, IP, CPI], constant, p lags.
Proxy: monthly 'Oil supply surprise series' (zeros outside OPEC months / before 1983, as in Känzig's censoring).
Impact vector s = Cov(u, z)/Cov(u_oil, z), normalised to +10% real oil price. First stage: u_oil on [1, z],
conventional and HC1 F. Bands: moving-block bootstrap (block 24, Jentsch-Lunsford style, residuals and proxy
resampled jointly), 68/90%.

Usage: python oil_independent_proxy_svar.py <kaenzig_dir> <out_json> [--boot 500]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

KD = Path(sys.argv[1]); OUT = Path(sys.argv[2])
NB = int(sys.argv[4]) if len(sys.argv) > 4 else 500
LABELS = ["real_oil", "oil_prod", "oil_stocks", "world_ip", "ip", "cpi"]


def load(vintage):
    v = pd.read_excel(KD / "VARdata.xlsx", sheet_name="Monthly")
    v.index = pd.PeriodIndex(v["Date"].str.replace("M", "-"), freq="M")
    Y = pd.DataFrame({"real_oil": 100 * np.log(v["POIL"] / v["CPI"]), "oil_prod": 100 * np.log(v["OILPROD"]),
                      "oil_stocks": 100 * np.log(v["OILSTOCKS"]), "world_ip": 100 * np.log(v["WORLDIP"]),
                      "ip": 100 * np.log(v["IP"]), "cpi": 100 * np.log(v["CPI"])}, index=v.index)
    f = "oilSupplyNewsShocks_2017M12.xlsx" if vintage == "2017" else "oilSupplyNewsShocks_2025M12.xlsx"
    s = pd.read_excel(KD / f, sheet_name="Monthly")
    dcol = [c for c in s.columns if c.lower() == "date"][0]
    s.index = pd.PeriodIndex(s[dcol].str.replace("M", "-"), freq="M")
    Y["z"] = s["Oil supply surprise series"].reindex(Y.index)
    return Y


def fit(Y, z, p, H=48):
    T, K = Y.shape
    X = np.hstack([np.ones((T - p, 1))] + [Y[p - l:T - l] for l in range(1, p + 1)])
    B = np.linalg.lstsq(X, Y[p:], rcond=None)[0]
    U = Y[p:] - X @ B
    ze = z[p:]
    m = ~np.isnan(ze)
    zc = ze[m] - ze[m].mean()
    cov = U[m].T @ zc / m.sum()
    s = cov / cov[0] * 10.0
    fs = sm.OLS(U[m, 0], sm.add_constant(ze[m])).fit()
    fsr = sm.OLS(U[m, 0], sm.add_constant(ze[m])).fit(cov_type="HC1")
    A = [B[1 + (l - 1) * K:1 + l * K].T for l in range(1, p + 1)]
    irf = np.zeros((H + 1, K)); irf[0] = s
    for h in range(1, H + 1):
        irf[h] = sum(A[l - 1] @ irf[h - l] for l in range(1, min(h, p) + 1))
    return irf, float(fs.tvalues[1] ** 2), float(fsr.tvalues[1] ** 2), int(m.sum()), B, U


def boot(Y, z, p, B, U, nb, rng, block=24, H=48):
    T, K = Y.shape; Te = T - p
    ze = np.nan_to_num(z[p:])
    out = np.zeros((nb, H + 1, K))
    nblk = int(np.ceil(Te / block))
    for b in range(nb):
        starts = rng.integers(0, Te - block + 1, size=nblk)
        idx = np.concatenate([np.arange(s0, s0 + block) for s0 in starts])[:Te]
        Ub = U[idx] - U[idx].mean(0)
        zb = ze[idx]
        Yb = np.zeros_like(Y); Yb[:p] = Y[:p]
        for t in range(p, T):
            x = np.concatenate([[1.0]] + [Yb[t - l] for l in range(1, p + 1)])
            Yb[t] = x @ B + Ub[t - p]
        zfull = np.concatenate([np.full(p, np.nan), zb])
        out[b] = fit(Yb, zfull, p, H)[0]
    return out


def run(vintage, start, end, p=12, exclude=None, nb=NB, seed=1):
    D = load(vintage).loc[start:end].copy()
    if exclude:
        D.loc[exclude[0]:exclude[1], "z"] = 0.0  # censor proxy in excluded window (VAR still estimated on all months)
    D["z"] = D["z"].fillna(0.0)
    Y = D[LABELS].values; z = D["z"].values.astype(float)
    irf, F, Fr, nz, B, U = fit(Y, z, p)
    bs = boot(Y, z, p, B, U, nb, np.random.default_rng(seed))
    res = {"sample": f"{start}..{end}", "lags": p, "proxy_obs": nz, "F_conventional": round(F, 2), "F_HC1": round(Fr, 2), "irf": {}}
    for k, lab in enumerate(LABELS):
        rows = {}
        for h in (0, 6, 12, 18, 24, 36, 48):
            d = bs[:, h, k]
            rows[h] = {"pt": round(float(irf[h, k]), 3), "ci68": [round(float(np.percentile(d, 16)), 3), round(float(np.percentile(d, 84)), 3)],
                       "ci90": [round(float(np.percentile(d, 5)), 3), round(float(np.percentile(d, 95)), 3)]}
        pk = int(np.argmax(np.abs(irf[:49, k])))
        res["irf"][lab] = {"by_horizon": rows, "peak_h": pk, "peak": round(float(irf[pk, k]), 3)}
    return res


def main():
    specs = {
        "baseline_1974M01_2017M12_p12_v2017proxy": dict(vintage="2017", start="1974-01", end="2017-12"),
        "baseline_p6": dict(vintage="2017", start="1974-01", end="2017-12", p=6),
        "baseline_p24": dict(vintage="2017", start="1974-01", end="2017-12", p=24),
        "gemini_start_1975M01_2017M12_p12": dict(vintage="2017", start="1975-01", end="2017-12"),
        "precovid_1974M01_2019M12_v2025proxy": dict(vintage="2025", start="1974-01", end="2019-12"),
        "full_1974M01_2025M12_v2025proxy": dict(vintage="2025", start="1974-01", end="2025-12"),
        "full_excluding_proxy_2020M03_2021M12": dict(vintage="2025", start="1974-01", end="2025-12", exclude=("2020-03", "2021-12")),
    }
    out = {"published_reference_MPRA_106249_Nov2020": {
        "F_conventional": 22.67, "F_robust": 10.55, "proxy_obs": 516, "var_sample": "1974M01-2017M12", "lags": 12,
        "peak_responses_per_10pct_oil": {"oil_prod": -0.7, "inventories": 1.2, "world_ip": -0.6, "ip": -1.0, "cpi": 0.4},
        "bands": "68/90% moving block bootstrap, block 24, 10,000 reps"}}
    for k, v in specs.items():
        out[k] = run(**v)
        print(k, out[k]["F_conventional"], out[k]["F_HC1"], {l: out[k]["irf"][l]["peak"] for l in LABELS}, flush=True)
    OUT.write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
