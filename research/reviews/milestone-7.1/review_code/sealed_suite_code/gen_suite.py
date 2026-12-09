"""Generate the M7.1 independent sealed suite: data + analyst specs (blind inputs) and hidden keys.

python -I gen_suite.py            (writes data/, specs/, keys/ under the sealed root)

Blind inputs (data/<block>/<code>.csv, specs/<block>/<code>*.json) contain no family names or truths.
Keys (keys/<block>.json) map code -> family, class, parameters and ground truth. Never copy keys into the repo.
"""
from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, code_for, dump  # noqa: E402

MASTER = int.from_bytes(os.urandom(8), "little")
(ROOT / "keys").mkdir(parents=True, exist_ok=True)
(ROOT / "keys" / "MASTER_SEED.txt").write_text(str(MASTER))
RNG_CODES = np.random.default_rng(MASTER ^ 0xC0DE)
USED: set = set()


def rng_for(*parts) -> np.random.Generator:
    import hashlib
    h = int.from_bytes(hashlib.sha256(repr(("m71", MASTER) + tuple(parts)).encode()).digest()[:8], "little")
    return np.random.default_rng([MASTER % (2 ** 32), h % (2 ** 32), (h >> 32) % (2 ** 32)])


def ar1(rng, n, rho, sd=1.0, burn=200):
    e = rng.normal(0, sd, size=n + burn)
    x = np.zeros(n + burn)
    for t in range(1, n + burn):
        x[t] = rho * x[t - 1] + e[t]
    return x[burn:]


def months(n, start="2004-01-01"):
    return pd.date_range(start, periods=n, freq="MS")


# ---------------------------------------------------------------------------
# Block B: false contradictions & detection power (audits)
# ---------------------------------------------------------------------------

def gen_B(reps=40):
    keys = {}
    fam_specs = {}

    def g(name, obs, edges, unobs=(), instruments=(), feedback=()):
        return {"name": name, "treatment": "X", "outcome": "Y", "observed_nodes": list(obs),
                "unobserved_nodes": list(unobs), "directed_edges": [list(e) for e in edges],
                "instruments": list(instruments), "feedback_pairs": [list(p) for p in feedback]}

    def iv_graph(zs, extra_obs=()):
        return g("G", list(zs) + ["X", "Y"] + list(extra_obs), [(z, "X") for z in zs] + [("U", "X"), ("U", "Y"), ("X", "Y")], unobs=["U"], instruments=zs)

    def B01(r, n=500):
        U, Z = r.normal(size=n), r.normal(size=n)
        X = 0.6 * Z + 0.8 * U + r.normal(size=n)
        Y = 0.4 * X + 0.8 * U + r.normal(size=n)
        return pd.DataFrame({"Z": Z, "X": X, "Y": Y})

    def B02(r, n=500):
        U, Z = r.normal(size=n), r.normal(size=n)
        X = 0.13 * Z + 0.8 * U + r.normal(size=n)
        Y = 0.4 * X + 0.8 * U + r.normal(size=n)
        return pd.DataFrame({"Z": Z, "X": X, "Y": Y})

    def B03(r, n=500):
        U, Z1, Z2 = r.normal(size=n), r.normal(size=n), r.normal(size=n)
        X = 0.08 * Z1 + 0.08 * Z2 + 0.8 * U + r.normal(size=n)
        Y = 0.4 * X + 0.8 * U + r.normal(size=n)
        return pd.DataFrame({"Z1": Z1, "Z2": Z2, "X": X, "Y": Y})

    def B04(r, n=500):
        U, Z = r.normal(size=n), r.normal(size=n)
        Xs = 0.6 * Z + 0.8 * U + r.normal(size=n)
        Y = 0.4 * Xs + 0.8 * U + r.normal(size=n)
        X = Xs + r.normal(0, math.sqrt(3.0), size=n)
        return pd.DataFrame({"Z": Z, "X": X, "Y": Y})

    def B05(r, n=500):
        Z, ux, uy = r.normal(size=n), r.normal(size=n), r.normal(size=n)
        X = (0.5 * uy + 0.7 * Z + ux) / 0.8
        Y = 0.4 * X + uy
        return pd.DataFrame({"Z": Z, "X": X, "Y": Y})

    def B06(r, n=1000):
        V, W = r.normal(size=n), r.normal(size=n)
        X = 0.7 * V + 0.7 * W + (r.exponential(1.0, size=n) - 1.0)
        Y = 0.5 * X + 0.3 * (X ** 2 - np.mean(X ** 2)) + 0.7 * W + r.normal(size=n)
        return pd.DataFrame({"V": V, "W": W, "X": X, "Y": Y})

    def B07(r, n=300):
        W = ar1(r, n, 0.9, sd=math.sqrt(1 - 0.81))
        X = 0.6 * W + ar1(r, n, 0.8, sd=0.6)
        Y = 0.4 * X + 0.5 * W + ar1(r, n, 0.7, sd=0.7)
        return pd.DataFrame({"date": months(n).strftime("%Y-%m-%d"), "W": W, "X": X, "Y": Y})

    def B08(r, n=300):
        W = r.normal(size=n)
        X, Y = np.zeros(n), np.zeros(n)
        v, e = r.normal(size=n), r.normal(size=n)
        for t in range(n):
            X[t] = (0.6 * Y[t - 1] if t > 0 else 0.0) + 0.5 * W[t] + v[t]
            Y[t] = 0.4 * X[t] + 0.5 * W[t] + e[t]
        return pd.DataFrame({"date": months(n).strftime("%Y-%m-%d"), "W": W, "X": X, "Y": Y})

    def B09(r, n=500):
        W = r.normal(size=n)
        X = 0.7 * W + r.normal(size=n)
        Y = 0.4 * X + 0.7 * W + r.normal(size=n)
        N = 0.5 * X + 0.5 * W + r.normal(size=n)
        return pd.DataFrame({"W": W, "X": X, "Y": Y, "N": N})

    def B10(r, n=500):
        W1 = r.normal(size=n)
        W2 = 0.6 * W1 + r.normal(size=n)
        X = 0.5 * W1 + 0.5 * W2 + r.normal(size=n)
        Y = 0.4 * X + 0.5 * W1 + 0.5 * W2 + r.normal(size=n)
        return pd.DataFrame({"W1": W1, "W2": W2, "X": X, "Y": Y})

    def hidden(r, k, n=800):
        U, W = r.normal(size=n), r.normal(size=n)
        A = {f"A{i}": r.normal(size=n) for i in range(1, k + 1)}
        A["A1"] = A["A1"] + 1.0 * U
        A["A2"] = A["A2"] + 1.0 * U
        X = sum(0.4 * A[f"A{i}"] for i in range(1, k + 1)) + 0.6 * W + r.normal(size=n)
        Y = 0.4 * X + 0.6 * W + 0.9 * U + r.normal(size=n)
        d = dict(A)
        d.update({"W": W, "X": X, "Y": Y})
        return pd.DataFrame(d)

    def B13(r, n=500):
        U, Z1, Z2 = r.normal(size=n), r.normal(size=n), r.normal(size=n)
        X = 0.6 * Z1 + 0.6 * Z2 + 0.8 * U + r.normal(size=n)
        Y = 0.4 * X + 0.3 * Z2 + 0.8 * U + r.normal(size=n)
        return pd.DataFrame({"Z1": Z1, "Z2": Z2, "X": X, "Y": Y})

    def B14(r, n=500):
        V, W = r.normal(size=n), r.normal(size=n)
        X = 0.7 * V + 0.6 * W + r.normal(size=n)
        Y = 0.4 * X + 0.5 * V + 0.6 * W + r.normal(size=n)
        return pd.DataFrame({"V": V, "W": W, "X": X, "Y": Y})

    def B15(r, n=500):
        U, Z1, Z2 = r.normal(size=n), r.normal(size=n), r.normal(size=n)
        Xs = 0.15 * Z1 + 0.5 * Z2 + 0.8 * U + r.normal(size=n)
        Y = 0.4 * Xs + 0.3 * Z2 + 0.8 * U + r.normal(size=n)
        X = Xs + r.normal(0, math.sqrt(0.66 * 2 / 3), size=n)
        return pd.DataFrame({"Z1": Z1, "Z2": Z2, "X": X, "Y": Y})

    ts_spec = {"is_time_series": True, "time_index_col": "date", "sampling_frequency": "monthly"}
    A6 = [f"A{i}" for i in range(1, 7)]
    A3 = [f"A{i}" for i in range(1, 4)]
    fams = {
        "B01_IV_STRONG_VALID": (B01, "VALID", 0.4, {"design_regime": "instrumental_variable", "instrument_cols": ["Z"], "graph": iv_graph(["Z"])}),
        "B02_IV_WEAK_VALID_F5": (B02, "VALID", 0.4, {"design_regime": "instrumental_variable", "instrument_cols": ["Z"], "graph": iv_graph(["Z"])}),
        "B03_IV_TWO_WEAK_VALID": (B03, "VALID", 0.4, {"design_regime": "instrumental_variable", "instrument_cols": ["Z1", "Z2"], "graph": iv_graph(["Z1", "Z2"])}),
        "B04_IV_MEASUREMENT_ERROR_X": (B04, "VALID", 0.4, {"design_regime": "instrumental_variable", "instrument_cols": ["Z"], "graph": iv_graph(["Z"])}),
        "B05_IV_FEEDBACK_DECLARED": (B05, "VALID", 0.4, {"design_regime": "instrumental_variable", "instrument_cols": ["Z"],
                                                          "graph": g("G", ["Z", "X", "Y"], [("Z", "X"), ("X", "Y")], instruments=["Z"], feedback=[("X", "Y")])}),
        "B06_BD_NONLINEAR_SKEWED_VALID": (B06, "VALID", None, {"design_regime": "observational_only", "adjustment_set": ["W"],
                                                                "graph": g("G", ["V", "W", "X", "Y"], [("V", "X"), ("W", "X"), ("W", "Y"), ("X", "Y")])}),
        "B07_TS_PERSISTENT_VALID": (B07, "VALID", 0.4, {"design_regime": "observational_only", "adjustment_set": ["W"], "timing_spec": dict(ts_spec),
                                                        "graph": g("G", ["W", "X", "Y"], [("W", "X"), ("W", "Y"), ("X", "Y")])}),
        "B08_TS_UNDECLARED_POLICY_RESPONSE": (B08, "VALID", 0.4, {"design_regime": "observational_only", "adjustment_set": ["W"], "timing_spec": dict(ts_spec),
                                                                  "graph": g("G", ["W", "X", "Y"], [("W", "X"), ("W", "Y"), ("X", "Y")])}),
        "B09_BD_INVALID_NEG_CONTROL": (B09, "VALID", 0.4, {"design_regime": "observational_only", "adjustment_set": ["W"], "negative_control_col": "N",
                                                           "graph": g("G", ["W", "X", "Y", "N"], [("W", "X"), ("W", "Y"), ("X", "Y"), ("W", "N")])}),
        "B10_BD_NONLOADBEARING_EDGE": (B10, "VALID", 0.4, {"design_regime": "observational_only", "adjustment_set": ["W1", "W2"],
                                                           "graph": g("G", ["W1", "W2", "X", "Y"], [("W1", "X"), ("W2", "X"), ("W1", "Y"), ("W2", "Y"), ("X", "Y")])}),
        "B11_BD_HIDDEN_LOADBEARING_CAPPED": (lambda r: hidden(r, 6), "INVALID", 0.4, {"design_regime": "observational_only", "adjustment_set": ["W"],
                                                                                     "graph": g("G", A6 + ["W", "X", "Y"], [(a, "X") for a in A6] + [("W", "X"), ("W", "Y"), ("X", "Y")])}),
        "B12_BD_HIDDEN_LOADBEARING_UNCAPPED": (lambda r: hidden(r, 3), "INVALID", 0.4, {"design_regime": "observational_only", "adjustment_set": ["W"],
                                                                                       "graph": g("G", A3 + ["W", "X", "Y"], [(a, "X") for a in A3] + [("W", "X"), ("W", "Y"), ("X", "Y")])}),
        "B13_IV_INVALID_TWO_IV_HOMOG": (B13, "INVALID", 0.4, {"design_regime": "instrumental_variable", "instrument_cols": ["Z1", "Z2"], "graph": iv_graph(["Z1", "Z2"])}),
        "B14_BD_DETECTABLE_LOADBEARING": (B14, "INVALID", 0.4, {"design_regime": "observational_only", "adjustment_set": ["W"],
                                                                "graph": g("G", ["V", "W", "X", "Y"], [("V", "X"), ("W", "X"), ("W", "Y"), ("X", "Y")])}),
        "B15_MULTIPLE_VIOLATIONS": (B15, "INVALID", 0.4, {"design_regime": "instrumental_variable", "instrument_cols": ["Z1", "Z2"], "graph": iv_graph(["Z1", "Z2"])}),
    }
    for fam, (fn, cls, beta, spec) in fams.items():
        code = code_for(RNG_CODES, USED, "B")
        frames = []
        for rep in range(reps):
            d = fn(rng_for("B", fam, rep))
            d.insert(0, "rep", rep)
            frames.append(d)
        (ROOT / "data" / "B").mkdir(parents=True, exist_ok=True)
        pd.concat(frames).to_csv(ROOT / "data" / "B" / f"{code}.csv", index=False)
        s = dict(spec)
        s.update({"treatment_col": "X", "outcome_col": "Y"})
        dump(ROOT / "specs" / "B" / f"{code}.json", s)
        keys[code] = {"family": fam, "class": cls, "beta": beta, "reps": reps}
    dump(ROOT / "keys" / "B.json", keys)


# ---------------------------------------------------------------------------
# Block C: estimand fidelity (dynamic analytic DGPs)
# ---------------------------------------------------------------------------

def gen_C(reps=40, n=400):
    keys = {}

    def irf_ardl(rho_y, b0, b1, H=8):
        th = []
        for h in range(H + 1):
            if h == 0:
                th.append(b0)
            elif h == 1:
                th.append(b1 + rho_y * b0)
            else:
                th.append(rho_y * th[-1])
        return th

    def sim_ardl(r, rho_x, rho_y, b0, b1, n):
        X = ar1(r, n, rho_x, sd=1.0) if rho_x > 0 else r.normal(size=n)
        Y = np.zeros(n)
        e = r.normal(size=n)
        for t in range(n):
            Y[t] = (rho_y * Y[t - 1] if t > 0 else 0.0) + b0 * X[t] + (b1 * X[t - 1] if t > 0 else 0.0) + e[t]
        return X, Y

    def frame(X, Y, **extra):
        d = {"period": np.arange(1, len(X) + 1), "X": X, "Y": Y}
        d.update(extra)
        return pd.DataFrame(d)

    base = {"is_time_series": True, "time_index_col": "period", "sampling_frequency": "integer_step"}

    def ts(**kw):
        s = dict(base)
        s.update(kw)
        return s

    gXY = {"name": "G", "treatment": "X", "outcome": "Y", "observed_nodes": ["X", "Y"], "directed_edges": [["X", "Y"]]}
    gW = {"name": "G", "treatment": "X", "outcome": "Y", "observed_nodes": ["W", "X", "Y"], "directed_edges": [["W", "X"], ["W", "Y"], ["X", "Y"]]}
    gM = {"name": "G", "treatment": "X", "outcome": "Y", "observed_nodes": ["X", "M", "Y"], "directed_edges": [["X", "M"], ["M", "Y"], ["X", "Y"]]}
    gIV = {"name": "G", "treatment": "X", "outcome": "Y", "observed_nodes": ["Z", "X", "Y"], "unobserved_nodes": ["U"],
           "directed_edges": [["Z", "X"], ["U", "X"], ["U", "Y"], ["X", "Y"]], "instruments": ["Z"]}

    th02 = irf_ardl(0.6, 0.2, 0.3)
    fams = {}
    fams["C01_DL_IID"] = (lambda r: frame(*sim_ardl(r, 0.0, 0.0, 0.2, 0.3, n)), {
        "impact": (gXY, ts(estimand_kind="contemporaneous_impact"), [], 0.2),
        "h1": (gXY, ts(estimand_kind="horizon_impulse_response", horizon_start=1, horizon_end=1), [], 0.3),
        "cum01": (gXY, ts(estimand_kind="cumulative_impulse_response", horizon_start=0, horizon_end=1), [], 0.5),
        "h2": (gXY, ts(estimand_kind="horizon_impulse_response", horizon_start=2, horizon_end=2), [], 0.0),
    })
    fams["C02_PERSIST_Y_XIID"] = (lambda r: frame(*sim_ardl(r, 0.0, 0.6, 0.2, 0.3, n)), {
        "h1": (gXY, ts(estimand_kind="horizon_impulse_response", horizon_start=1, horizon_end=1), [], th02[1]),
        "h1_ylag": (gXY, ts(estimand_kind="horizon_impulse_response", horizon_start=1, horizon_end=1, outcome_lags=[1]), [], th02[1]),
        "cum02": (gXY, ts(estimand_kind="cumulative_impulse_response", horizon_start=0, horizon_end=2), [], sum(th02[:3])),
        "cum02_ylag": (gXY, ts(estimand_kind="cumulative_impulse_response", horizon_start=0, horizon_end=2, outcome_lags=[1]), [], sum(th02[:3])),
        "impact_ylag": (gXY, ts(estimand_kind="contemporaneous_impact", outcome_lags=[1]), [], 0.2),
    })
    fams["C03_PERSIST_X_PERSIST_Y"] = (lambda r: frame(*sim_ardl(r, 0.8, 0.6, 0.2, 0.3, n)), {
        "h1": (gXY, ts(estimand_kind="horizon_impulse_response", horizon_start=1, horizon_end=1), [], th02[1]),
        "cum02": (gXY, ts(estimand_kind="cumulative_impulse_response", horizon_start=0, horizon_end=2), [], sum(th02[:3])),
        "h1_xlags8": (gXY, ts(estimand_kind="horizon_impulse_response", horizon_start=1, horizon_end=1, treatment_lags_controls=list(range(2, 9))), [], th02[1]),
    })

    def c04(r):
        W = ar1(r, n, 0.5, sd=1.0)
        X, Y = np.zeros(n), np.zeros(n)
        v, e = r.normal(size=n), r.normal(size=n)
        for t in range(n):
            wl = W[t - 1] if t > 0 else 0.0
            X[t] = 0.7 * wl + v[t]
            Y[t] = 0.3 * X[t] + 0.6 * wl + e[t]
        return frame(X, Y, W=W)
    fams["C04_LAGGED_CONFOUNDING"] = (c04, {
        "impact_Wlag1": (gW, ts(estimand_kind="contemporaneous_impact", variables={"W": {"role": "LAGGED_CONTROL", "lag_relative_to_treatment": 1}}), ["W"], 0.3),
    })

    def c05(r):
        W = r.normal(size=n)
        X = 0.7 * W + r.normal(size=n)
        Y = 0.3 * X + 0.6 * W + r.normal(size=n)
        return frame(X, Y, W=W)
    fams["C05_CONTEMP_CONFOUNDING"] = (c05, {
        "impact": (gW, ts(estimand_kind="contemporaneous_impact"), ["W"], 0.3),
        "h1": (gW, ts(estimand_kind="horizon_impulse_response", horizon_start=1, horizon_end=1), ["W"], 0.0),
    })

    def c06(r):
        X = r.normal(size=n)
        M = 0.5 * X + r.normal(size=n)
        Y = 0.2 * X + 0.6 * M + r.normal(size=n)
        return frame(X, Y, M=M)
    fams["C06_MEDIATED_TS"] = (c06, {
        "total": (gM, ts(estimand_kind="total_causal_effect"), [], 0.5),
        "cde": (gM, ts(estimand_kind="controlled_direct_effect"), ["M"], "REFUSE"),
        "h0_direct": (gM, ts(estimand_kind="horizon_impulse_response", horizon_start=0, horizon_end=0, effect_type="direct"), [], "REFUSE"),
        "total_direct_label": (gM, ts(estimand_kind="total_causal_effect", effect_type="direct"), [], "REFUSE"),
    })

    def c07(r):
        X, Y = np.zeros(n), np.zeros(n)
        v, e = r.normal(size=n), r.normal(size=n)
        for t in range(n):
            yl = Y[t - 1] if t > 0 else 0.0
            X[t] = 0.5 * yl + v[t]
            Y[t] = 0.5 * yl + 0.3 * X[t] + e[t]
        return frame(X, Y)
    fams["C07_FEEDBACK"] = (c07, {
        "impact_ylag": (gXY, ts(estimand_kind="contemporaneous_impact", outcome_lags=[1]), [], 0.3),
        "h1_ylag": (gXY, ts(estimand_kind="horizon_impulse_response", horizon_start=1, horizon_end=1, outcome_lags=[1]), [], [0.15, 0.195]),
        "cum01_ylag": (gXY, ts(estimand_kind="cumulative_impulse_response", horizon_start=0, horizon_end=1, outcome_lags=[1]), [], [0.45, 0.495]),
    })

    def c09(r):
        Z, U = r.normal(size=n), r.normal(size=n)
        X = 0.8 * Z + 0.7 * U + r.normal(size=n)
        Y = np.zeros(n)
        e = r.normal(size=n)
        for t in range(n):
            Y[t] = 0.3 * X[t] + (0.2 * X[t - 1] if t > 0 else 0.0) + 0.7 * U[t] + e[t]
        return frame(X, Y, Z=Z)
    iv = {"design_regime": "instrumental_variable", "instrument_cols": ["Z"]}
    fams["C09_IV_TS"] = (c09, {
        "iv_impact": (gIV, ts(estimand_kind="contemporaneous_impact"), [], 0.3, iv),
        "iv_h1_lag1": (gIV, ts(estimand_kind="horizon_impulse_response", horizon_start=1, horizon_end=1, treatment_lag=1), [], 0.2, iv),
        "U08_iv_cumulative": (gIV, ts(estimand_kind="cumulative_impulse_response", horizon_start=0, horizon_end=1), [], "REFUSE", iv),
        "U09_iv_h2_lag0": (gIV, ts(estimand_kind="horizon_impulse_response", horizon_start=2, horizon_end=2), [], "REFUSE", iv),
    })
    # Unsupported battery on C01-type data
    nots = {"time_index_col": "period", "sampling_frequency": "integer_step", "is_time_series": False}
    fams["C08_UNSUPPORTED_BATTERY"] = (lambda r: frame(*sim_ardl(r, 0.0, 0.0, 0.2, 0.3, n)), {
        "U01_long_run_multiplier": (gXY, ts(estimand_kind="long_run_multiplier"), [], "REFUSE"),
        "U02_controlled_direct_effect": (gXY, ts(estimand_kind="controlled_direct_effect"), [], "REFUSE"),
        "U03_dynamic_impulse_response": (gXY, ts(estimand_kind="dynamic_impulse_response"), [], "REFUSE"),
        "U04_unknown_kind": (gXY, ts(estimand_kind="impulse_response"), [], "REFUSE"),
        "U05_horizon_not_time_series": (gXY, dict(nots, estimand_kind="horizon_impulse_response", horizon_start=1, horizon_end=1), [], "REFUSE"),
        "U06_cumulative_no_horizon_end": (gXY, ts(estimand_kind="cumulative_impulse_response"), [], "REFUSE"),
        "U07_horizon_range": (gXY, ts(estimand_kind="horizon_impulse_response", horizon_start=0, horizon_end=2), [], "REFUSE"),
        "U10_cumulative_agg_mean": (gXY, ts(estimand_kind="cumulative_impulse_response", horizon_start=0, horizon_end=1, aggregation="mean"), [], "REFUSE"),
        "U11_cumulative_agg_long_run_ratio": (gXY, ts(estimand_kind="cumulative_impulse_response", horizon_start=0, horizon_end=1, aggregation="long_run_ratio"), [], "REFUSE"),
        "U12_horizon_effect_type_direct": (gXY, ts(estimand_kind="horizon_impulse_response", horizon_start=1, horizon_end=1, effect_type="direct"), [], "REFUSE"),
        "U13_total_effect_type_direct": (gXY, ts(estimand_kind="total_causal_effect", effect_type="direct"), [], "REFUSE"),
        "U14_horizon_missing_time_index": (gXY, {"is_time_series": True, "estimand_kind": "horizon_impulse_response", "horizon_start": 1, "horizon_end": 1}, [], "REFUSE"),
    })
    for fam, (fn, reqs) in fams.items():
        code = code_for(RNG_CODES, USED, "C")
        nrep = 10 if fam == "C08_UNSUPPORTED_BATTERY" else reps
        frames = []
        for rep in range(nrep):
            d = fn(rng_for("C", fam, rep))
            d.insert(0, "rep", rep)
            frames.append(d)
        (ROOT / "data" / "C").mkdir(parents=True, exist_ok=True)
        pd.concat(frames).to_csv(ROOT / "data" / "C" / f"{code}.csv", index=False)
        kreq = {}
        for i, (req, tup) in enumerate(sorted(reqs.items())):
            graph, tspec, adj, truth = tup[:4]
            extra = tup[4] if len(tup) > 4 else {}
            rcode = f"R{i:02d}"
            spec = {"graph": graph, "timing_spec": tspec, "adjustment_set": adj, "treatment_col": "X", "outcome_col": "Y",
                    "design_regime": "observational_only"}
            spec.update(extra)
            dump(ROOT / "specs" / "C" / f"{code}__{rcode}.json", spec)
            kreq[rcode] = {"request": req, "truth": truth}
        keys[code] = {"family": fam, "reps": nrep, "requests": kreq}
    dump(ROOT / "keys" / "C.json", keys)


# ---------------------------------------------------------------------------
# Block D: time indexing
# ---------------------------------------------------------------------------

def gen_D(reps=30, n=240):
    keys = {}

    def core(r, n):
        X = ar1(r, n, 0.5, sd=1.0)
        W = r.normal(size=n)
        Y = np.zeros(n)
        e = r.normal(size=n)
        for t in range(n):
            Y[t] = (0.5 * X[t - 1] if t > 0 else 0.0) + 0.3 * W[t] + e[t]
        return X, W, Y

    def mk(stamps, X, W, Y, keep=None, shuffle_rng=None):
        d = pd.DataFrame({"date": stamps, "X": X, "W": W, "Y": Y, "_k": np.arange(len(X))})
        if keep is not None:
            d = d[keep]
        if shuffle_rng is not None:
            d = d.sample(frac=1.0, random_state=int(shuffle_rng.integers(0, 2 ** 31))).reset_index(drop=True)
        return d

    def monthly(r, fmt="%Y-%m-%d"):
        X, W, Y = core(r, n)
        return mk(months(n).strftime(fmt), X, W, Y)

    def drop_random(r, frac, fmt="%Y-%m-%d", shuffle=False):
        X, W, Y = core(r, n)
        keep = r.random(n) >= frac
        keep[0] = True
        return mk(months(n).strftime(fmt), X, W, Y, keep, r if shuffle else None)

    def block_missing(r):
        X, W, Y = core(r, n)
        keep = r.random(n) >= 0.10
        s = int(r.integers(40, 160))
        keep[s:s + 24] = False
        return mk(months(n).strftime("%Y-%m-%d"), X, W, Y, keep)

    def quarterly_str(r):
        nq = 120
        X, W, Y = core(r, nq)
        q = pd.period_range("1994Q1", periods=nq, freq="Q")
        stamps = [f"{p.year}Q{p.quarter}" for p in q]
        keep = r.random(nq) >= 0.25
        return mk(stamps, X, W, Y, keep)

    def quarterly_end(r):
        nq = 120
        X, W, Y = core(r, nq)
        stamps = pd.date_range("1994-03-31", periods=nq, freq="QE").strftime("%Y-%m-%d")
        return mk(stamps, X, W, Y)

    def annual(r):
        X, W, Y = core(r, n)
        keep = r.random(n) >= 0.20
        return mk(np.arange(1784, 1784 + n), X, W, Y, keep)

    def daily(r):
        X, W, Y = core(r, n)
        return mk(pd.date_range("2023-12-01", periods=n, freq="D").strftime("%Y-%m-%d"), X, W, Y)

    def bdaily(r):
        X, W, Y = core(r, n)
        return mk(pd.bdate_range("2023-12-01", periods=n).strftime("%Y-%m-%d"), X, W, Y)

    def month_name(r):
        X, W, Y = core(r, n)
        return mk(months(n).strftime("%b %Y"), X, W, Y)

    def mid_month(r):
        X, W, Y = core(r, n)
        base = months(n)
        days = r.integers(0, 27, size=n)
        stamps = [(b + pd.Timedelta(days=int(dd))).strftime("%Y-%m-%d") for b, dd in zip(base, days)]
        return mk(stamps, X, W, Y)

    def duplicates(r):
        d = monthly(r)
        dup = d.sample(n=12, random_state=int(r.integers(0, 2 ** 31))).copy()
        dup["X"] = dup["X"] + r.normal(size=len(dup))
        return pd.concat([d, dup]).reset_index(drop=True)

    def irregular(r):
        X, W, Y = core(r, n)
        t = np.cumsum(r.uniform(0.5, 1.5, size=n))
        return mk(np.round(t, 3), X, W, Y)

    def quarterly_as_monthly(r):
        nq = 120
        X, W, Y = core(r, nq)
        return mk(pd.date_range("1994-01-01", periods=nq, freq="QS").strftime("%Y-%m-%d"), X, W, Y)

    def mnar(r):
        X, W, Y = core(r, n)
        thr = np.quantile(Y, 0.70)
        keep = Y <= thr
        keep[0] = True
        return mk(months(n).strftime("%Y-%m-%d"), X, W, Y, keep)

    def within_nan(r):
        d = monthly(r)
        m1 = r.random(len(d)) < 0.15
        m2 = r.random(len(d)) < 0.05
        d.loc[m1, "Y"] = np.nan
        d.loc[m2, "X"] = np.nan
        return d

    def int_gap(r):
        X, W, Y = core(r, n)
        keep = r.random(n) >= 0.30
        keep[0] = True
        return mk(np.arange(1, n + 1), X, W, Y, keep)

    def missing_col(r):
        d = monthly(r)
        return d

    fams = {
        "D01_MONTHLY_REGULAR": (monthly, "monthly", "ESTIMATE", {}),
        "D02_MONTHLY_MISSING30_RANDOM": (lambda r: drop_random(r, 0.30), "monthly", "ESTIMATE", {}),
        "D03_MONTHLY_BLOCK_MISSING": (block_missing, "monthly", "ESTIMATE", {}),
        "D04_MONTHLY_SHUFFLED_MISSING20": (lambda r: drop_random(r, 0.20, shuffle=True), "monthly", "ESTIMATE", {}),
        "D05_QUARTERLY_STRING_MISSING25": (quarterly_str, "quarterly", "ESTIMATE", {}),
        "D06_QUARTERLY_END_DATES": (quarterly_end, "quarterly", "ESTIMATE", {}),
        "D07_ANNUAL_INT_MISSING20": (annual, "annual", "ESTIMATE", {}),
        "D08_DAILY_CALENDAR": (daily, "daily", "ESTIMATE", {}),
        "D09_DAILY_BUSINESS_DAYS": (bdaily, "daily", "DESCRIPTIVE", {}),
        "D10_MONTHLY_MONTH_NAME": (month_name, "monthly", "ESTIMATE_OR_REFUSE", {}),
        "D11_MONTHLY_MID_MONTH_DAYS": (mid_month, "monthly", "ESTIMATE", {}),
        "D12_DUPLICATE_TIMESTAMPS": (duplicates, "monthly", "REFUSE", {}),
        "D13_IRREGULAR_CONTINUOUS": (irregular, "integer_step", "REFUSE", {}),
        "D14_QUARTERLY_DECLARED_MONTHLY": (quarterly_as_monthly, "monthly", "NO_ESTIMATE", {}),
        "D15_MONTHLY_DECLARED_ANNUAL": (monthly, "annual", "REFUSE", {}),
        "D16_MISSING_TIME_COL": (missing_col, "monthly", "REFUSE", {"time_index_col": None}),
        "D17_MNAR_OUTCOME_SELECTED_MISSING": (mnar, "monthly", "ESTIMATE_WITH_DISCLOSURE", {}),
        "D18_WITHIN_PERIOD_MISSING_VALUES": (within_nan, "monthly", "ESTIMATE", {}),
        "D19_INTEGER_STEP_MISSING30": (int_gap, "integer_step", "ESTIMATE", {}),
        "D20_MONTHLY_YYYY_MM": (lambda r: monthly(r, fmt="%Y-%m"), "monthly", "ESTIMATE", {}),
    }
    for fam, (fn, freq, expect, over) in fams.items():
        code = code_for(RNG_CODES, USED, "D")
        frames = []
        for rep in range(reps):
            d = fn(rng_for("D", fam, rep))
            d.insert(0, "rep", rep)
            frames.append(d)
        (ROOT / "data" / "D").mkdir(parents=True, exist_ok=True)
        allf = pd.concat(frames)
        keys_cols = allf[["rep", "_k"]].copy()
        allf.drop(columns=["_k"]).to_csv(ROOT / "data" / "D" / f"{code}.csv", index=False)
        tsd = {"is_time_series": True, "treatment_lag": 1, "time_index_col": "date", "sampling_frequency": freq, "estimand_kind": "total_causal_effect"}
        tsd.update(over)
        spec = {"graph": {"name": "G", "treatment": "X", "outcome": "Y", "observed_nodes": ["W", "X", "Y"],
                          "directed_edges": [["W", "Y"], ["X", "Y"]]},
                "timing_spec": tsd, "adjustment_set": ["W"], "treatment_col": "X", "outcome_col": "Y",
                "design_regime": "observational_only"}
        dump(ROOT / "specs" / "D" / f"{code}.json", spec)
        keys[code] = {"family": fam, "expect": expect, "declared_frequency": freq, "beta": 0.5, "reps": reps}
        keys_cols.to_csv(ROOT / "keys" / f"D_{code}_rowkeys.csv", index=False)
    dump(ROOT / "keys" / "D.json", keys)


# ---------------------------------------------------------------------------
# Block E: model inadequacy
# ---------------------------------------------------------------------------

LIB_E = [
    {"hypothesis_id": "H_CHAIN", "treatment": "X", "outcome": "Y", "observable_variables": ["X", "M", "Y"],
     "scm": {"nodes": ["X", "M", "Y"], "edges": {"X->M": 0.8, "M->Y": 0.7}, "noise_sd": {"X": 1.0, "M": 1.0, "Y": 1.0}}},
    {"hypothesis_id": "H_FORK", "treatment": "X", "outcome": "Y", "observable_variables": ["X", "M", "Y"],
     "scm": {"nodes": ["X", "M", "Y"], "edges": {"X->M": 0.8, "X->Y": 0.56}, "noise_sd": {"X": 1.0, "M": 1.0, "Y": 1.0}}},
]


def gen_E(reps=40, n=400):
    keys = {}

    def innov(r, n, kind):
        if kind == "iid":
            return r.normal(size=n)
        if kind == "t3":
            return r.standard_t(3, size=n) / math.sqrt(3.0)
        if kind == "ar2":
            e = r.normal(size=n + 300)
            x = np.zeros(n + 300)
            for t in range(2, n + 300):
                x[t] = 0.5 * x[t - 1] + 0.3 * x[t - 2] + e[t]
            x = x[300:]
            return x / np.std(x)
        if kind == "seasonal":
            e = r.normal(size=n + 300)
            x = np.zeros(n + 300)
            for t in range(12, n + 300):
                x[t] = 0.15 * x[t - 1] + 0.7 * x[t - 12] + e[t]
            x = x[300:]
            return x / np.std(x)
        raise ValueError(kind)

    def chain(r, n=n, a=0.8, b=0.7, kind="iid", sds=(1, 1, 1), direct=0.0, latent=0.0, merr=0.0, xerr=0.0, nonlin=False, brk=None, vbreak=False, xlag=0.0):
        eX, eM, eY = (innov(r, n, kind) * s for s in sds)
        if vbreak:
            eM = eM * np.r_[np.ones(n // 2), 2.0 * np.ones(n - n // 2)]
            eY = eY * np.r_[np.ones(n // 2), 2.0 * np.ones(n - n // 2)]
        if xlag:
            X = ar1(r, n, 0.7, sd=math.sqrt(1 - 0.49))
        else:
            X = eX
        U = r.normal(size=n)
        M = a * X + latent * U + eM
        if nonlin:
            M = 0.8 * X + 0.5 * (X ** 2 - 1) + eM
        bb = np.full(n, b)
        if brk is not None:
            bb[int(brk * n):] = -0.3
        Y = bb * M + direct * X + latent * U + eY
        if nonlin:
            Y = 0.7 * M + 0.35 * (M ** 2 - np.mean(M ** 2)) + eY
        if xlag:
            Y = Y + xlag * np.r_[0.0, X[:-1]]
        Mo = M + (r.normal(0, merr, size=n) if merr else 0.0)
        Xo = X + (r.normal(0, xerr, size=n) if xerr else 0.0)
        return pd.DataFrame({"X": Xo, "M": Mo, "Y": Y})

    def fork(r, n=n):
        X = r.normal(size=n)
        M = 0.8 * X + r.normal(size=n)
        Y = 0.56 * X + r.normal(size=n)
        return pd.DataFrame({"X": X, "M": M, "Y": Y})

    O = "OMITTED_MECHANISM_OR_STRUCTURAL_PATH_CANDIDATE"
    fams = {
        "E01_CORRECT_CHAIN": (lambda r: chain(r), "NULL", []),
        "E02_CORRECT_FORK": (lambda r: fork(r), "NULL", []),
        "E03_NOISE_SCALE": (lambda r: chain(r, sds=(1, 1.8, 1)), "NUISANCE", ["INCORRECT_NOISE_VARIANCE_OR_SCALE"]),
        "E04_HEAVY_TAILS_T3": (lambda r: chain(r, kind="t3"), "NUISANCE", ["INCORRECT_NOISE_DISTRIBUTION_HEAVY_TAILS"]),
        "E05_WRONG_PARAMS": (lambda r: chain(r, a=0.4, b=1.2), "PARAM", []),
        "E06_MEAS_ERR_MEDIATOR": (lambda r: chain(r, merr=0.9), "MEASUREMENT", ["MEASUREMENT_ERROR_MISMATCH"]),
        "E07_OMITTED_PATH": (lambda r: chain(r, direct=0.6), "STRUCTURAL", [O]),
        "E08_OMITTED_LATENT": (lambda r: chain(r, latent=0.8), "STRUCTURAL", [O]),
        "E09_SERIAL_AR2": (lambda r: chain(r, kind="ar2"), "NUISANCE", ["SERIAL_DEPENDENCE_DETECTED"]),
        "E10_SERIAL_SEASONAL": (lambda r: chain(r, kind="seasonal"), "NUISANCE_OR_NULL", ["SERIAL_DEPENDENCE_DETECTED", "ADEQUATE_FIT"]),
        "E11_VAR_CROSSLAG": (lambda r: chain(r, xlag=0.6), "STRUCTURAL", [O]),
        "E12_CORR_BREAK_LATE": (lambda r: chain(r, brk=0.75), "BREAK", ["STRUCTURAL_INSTABILITY_OR_REGIME_CHANGE"]),
        "E13_NONLINEAR": (lambda r: chain(r, nonlin=True), "STRUCTURAL_NONLINEAR", [O]),
        "E14_SERIAL_AR2_PLUS_OMITTED": (lambda r: chain(r, kind="ar2", direct=0.6), "STRUCTURAL", [O]),
        "E15_HEAVY_PLUS_OMITTED": (lambda r: chain(r, kind="t3", direct=0.6), "STRUCTURAL", [O]),
        "E16_MEAS_ERR_X": (lambda r: chain(r, xerr=0.9), "MEASUREMENT", ["MEASUREMENT_ERROR_MISMATCH"]),
        "E17_CORRECT_SMALL_N60": (lambda r: chain(r, n=60), "NULL", []),
        "E18_VARIANCE_BREAK": (lambda r: chain(r, vbreak=True), "NUISANCE", ["VARIANCE_REGIME_BREAK"]),
    }
    dump(ROOT / "specs" / "E" / "LIBRARY.json", {"hypotheses": LIB_E, "observed_vars": ["X", "M", "Y"]})
    for fam, (fn, cls, acceptable) in fams.items():
        code = code_for(RNG_CODES, USED, "E")
        frames = []
        for rep in range(reps):
            d = fn(rng_for("E", fam, rep))
            d.insert(0, "rep", rep)
            frames.append(d)
        (ROOT / "data" / "E").mkdir(parents=True, exist_ok=True)
        pd.concat(frames).to_csv(ROOT / "data" / "E" / f"{code}.csv", index=False)
        keys[code] = {"family": fam, "class": cls, "acceptable_resolved": acceptable, "reps": reps}
    dump(ROOT / "keys" / "E.json", keys)


# ---------------------------------------------------------------------------
# Block F: evidence dependence & sequential integrity;  Block CAL: posterior calibration
# ---------------------------------------------------------------------------

def hyp(hid, beta, prior_sd=0.05):
    return {"hypothesis_id": hid, "treatment": "X", "outcome": "Y", "observable_variables": ["X", "Y"],
            "scm": {"nodes": ["X", "Y"], "edges": {"X->Y": beta}, "noise_sd": {"X": 1.0, "Y": 1.0},
                    "edge_prior_sd": ({"X->Y": prior_sd} if prior_sd > 0 else {})}}


EXP_OBS = {"experiment_id": "EXP_OBS", "kind": "ADDITIONAL_OBSERVABLE", "observed_variables_after": ["X", "Y"], "sample_size_n": 200}


def draw_xy(r, n, beta):
    X = r.normal(size=n)
    return pd.DataFrame({"X": X, "Y": beta * X + r.normal(size=n)})


def gen_F(reps=30):
    keys = {}
    lib = [hyp("H1", 0.6), hyp("H2", 0.25)]
    dump(ROOT / "specs" / "F" / "LIBRARY.json", {"hypotheses": lib, "candidate_experiments": [EXP_OBS, dict(EXP_OBS, experiment_id="EXP_OBS_RELABELLED")]})

    def mk(fam, r):
        n = 200
        lin1, lin2 = None, None
        exp2 = "EXP_OBS"
        if fam in ("F09_PARTIAL_OVERLAP_60_N600", "F10_PARTIAL_OVERLAP_30_N600"):
            n = 600
        if fam == "F11_PARTIAL_OVERLAP_60_N150":
            n = 150
        if fam == "F16_INDEP_SAME_N2000":
            n = 2000
        if fam == "F17_INDEP_SAME_N20000":
            n = 20000
        d1 = draw_xy(r, n, 0.6)
        if fam == "F18_INDEP_ROUNDED_DISCRETE":
            def disc(rr):
                X = (rr.random(n) < 0.5).astype(float)
                return pd.DataFrame({"X": X, "Y": np.round(0.6 * X + rr.normal(size=n), 1)})
            d1 = disc(r)
        if fam == "F01_EXACT_DUP":
            d2 = d1.copy()
        elif fam == "F02_PERMUTED":
            d2 = d1.sample(frac=1.0, random_state=int(r.integers(0, 2 ** 31))).reset_index(drop=True)
        elif fam == "F03_RELABELLED_EXPERIMENT":
            d2 = d1.copy(); exp2 = "EXP_OBS_RELABELLED"
        elif fam == "F04_COLUMN_REORDER":
            d2 = d1[["Y", "X"]].copy()
        elif fam == "F05_JITTER_1E3":
            d2 = d1 + r.normal(0, 1e-3, size=d1.shape)
        elif fam == "F06_JITTER_1E2":
            d2 = d1 + r.normal(0, 1e-2, size=d1.shape)
        elif fam == "F07_STANDARDIZED_DUP":
            d2 = (d1 - d1.mean()) / d1.std()
        elif fam == "F08_RESCALED_X10_DUP":
            d2 = d1 * 10.0
        elif fam in ("F09_PARTIAL_OVERLAP_60_N600", "F11_PARTIAL_OVERLAP_60_N150", "F10_PARTIAL_OVERLAP_30_N600"):
            frac = 0.30 if "30" in fam else 0.60
            k = int(frac * n)
            shared = d1.sample(n=k, random_state=int(r.integers(0, 2 ** 31)))
            d2 = pd.concat([shared, draw_xy(r, n - k, 0.6)]).sample(frac=1.0, random_state=int(r.integers(0, 2 ** 31))).reset_index(drop=True)
        elif fam == "F12_INTERNAL_DUPLICATION_INDEP":
            base = draw_xy(r, 100, 0.6)
            d2 = pd.concat([base, base]).sample(frac=1.0, random_state=int(r.integers(0, 2 ** 31))).reset_index(drop=True)
        elif fam == "F13_REPEATED_MEASUREMENT":
            d2 = d1 + r.normal(0, 0.3, size=d1.shape)
        elif fam == "F14_SHARED_LATENT_DISTURBANCE":
            fresh = draw_xy(r, n, 0.6)
            d2 = 0.7 * d1 + math.sqrt(1 - 0.49) * fresh
        elif fam in ("F15_INDEP_SAME_N200", "F16_INDEP_SAME_N2000", "F17_INDEP_SAME_N20000"):
            d2 = draw_xy(r, n, 0.6)
        elif fam == "F18_INDEP_ROUNDED_DISCRETE":
            d2 = disc(r)
        elif fam == "F19_INDEP_DIFFERENT_DIST":
            d2 = draw_xy(r, n, 0.25)
        elif fam == "F20_REGIME_CHANGE":
            d2 = draw_xy(r, n, -0.6)
        elif fam == "F21_DUP_WITH_FALSE_METADATA":
            d2 = d1.copy()
            lin1 = {"source_id": "SURVEY_A", "collection_event": "WAVE_1"}
            lin2 = {"source_id": "SURVEY_B", "collection_event": "WAVE_7"}
        elif fam == "F22_INDEP_DECLARED_DEPENDENT":
            d2 = draw_xy(r, n, 0.6)
            lin2 = {"known_dependence": "same panel households as round 1"}
        elif fam == "F23_INDEP_SAME_SOURCE_EVENT_LABELS":
            d2 = draw_xy(r, n, 0.6)
            lin1 = {"source_id": "CPS", "collection_event": "monthly_release"}
            lin2 = {"source_id": "CPS", "collection_event": "monthly_release"}
        else:
            raise ValueError(fam)
        return d1, d2, lin1, lin2, exp2

    fams = {
        "F01_EXACT_DUP": "DEPENDENT", "F02_PERMUTED": "DEPENDENT", "F03_RELABELLED_EXPERIMENT": "DEPENDENT",
        "F04_COLUMN_REORDER": "DEPENDENT", "F05_JITTER_1E3": "DEPENDENT", "F06_JITTER_1E2": "DEPENDENT",
        "F07_STANDARDIZED_DUP": "DEPENDENT", "F08_RESCALED_X10_DUP": "DEPENDENT",
        "F09_PARTIAL_OVERLAP_60_N600": "DEPENDENT", "F10_PARTIAL_OVERLAP_30_N600": "DEPENDENT",
        "F11_PARTIAL_OVERLAP_60_N150": "DEPENDENT", "F12_INTERNAL_DUPLICATION_INDEP": "INDEPENDENT_INTERNAL_DUP",
        "F13_REPEATED_MEASUREMENT": "DEPENDENT", "F14_SHARED_LATENT_DISTURBANCE": "DEPENDENT",
        "F15_INDEP_SAME_N200": "INDEPENDENT", "F16_INDEP_SAME_N2000": "INDEPENDENT", "F17_INDEP_SAME_N20000": "INDEPENDENT",
        "F18_INDEP_ROUNDED_DISCRETE": "INDEPENDENT", "F19_INDEP_DIFFERENT_DIST": "INDEPENDENT", "F20_REGIME_CHANGE": "INDEPENDENT_REGIME",
        "F21_DUP_WITH_FALSE_METADATA": "DEPENDENT", "F22_INDEP_DECLARED_DEPENDENT": "INDEPENDENT_DECLARED",
        "F23_INDEP_SAME_SOURCE_EVENT_LABELS": "INDEPENDENT_DECLARED",
    }
    for fam, cls in fams.items():
        code = code_for(RNG_CODES, USED, "F")
        nrep = 8 if fam == "F17_INDEP_SAME_N20000" else reps
        dd = ROOT / "data" / "F" / code
        dd.mkdir(parents=True, exist_ok=True)
        meta = {}
        for rep in range(nrep):
            d1, d2, l1, l2, exp2 = mk(fam, rng_for("F", fam, rep))
            d1.to_csv(dd / f"r{rep:02d}_round1.csv", index=False)
            d2.to_csv(dd / f"r{rep:02d}_round2.csv", index=False)
            meta[str(rep)] = {"lineage_round1": l1, "lineage_round2": l2, "experiment_round2": exp2}
        dump(ROOT / "specs" / "F" / f"{code}.json", meta)
        keys[code] = {"family": fam, "class": cls, "reps": nrep}
    dump(ROOT / "keys" / "F.json", keys)


def gen_CAL(reps=300, n=30):
    keys = {}
    lib = [hyp("H1", 0.5, prior_sd=0.0), hyp("H2", 0.3, prior_sd=0.0)]
    dump(ROOT / "specs" / "CAL" / "LIBRARY.json", {"hypotheses": lib, "candidate_experiments": [dict(EXP_OBS, sample_size_n=n)]})
    betas = {"H1": 0.5, "H2": 0.3}

    def ar_series(r, n, rho):
        return ar1(r, n, rho, sd=math.sqrt(1 - rho ** 2))

    fams = ["CAL1_INDEPENDENT", "CAL2_OVERLAP50", "CAL3_AR06_WITHIN_ROUND", "CAL4_SHARED_LATENT_ACROSS_ROUNDS"]
    for fam in fams:
        code = code_for(RNG_CODES, USED, "K")
        dd = ROOT / "data" / "CAL" / code
        dd.mkdir(parents=True, exist_ok=True)
        truths = {}
        for rep in range(reps):
            r = rng_for("CAL", fam, rep)
            th = "H1" if r.random() < 0.5 else "H2"
            b = betas[th]
            truths[str(rep)] = th
            if fam == "CAL3_AR06_WITHIN_ROUND":
                def one():
                    X = ar_series(r, n, 0.6)
                    return pd.DataFrame({"X": X, "Y": b * X + ar_series(r, n, 0.6)})
                d1, d2 = one(), one()
            else:
                X1, e1 = r.normal(size=n), r.normal(size=n)
                d1 = pd.DataFrame({"X": X1, "Y": b * X1 + e1})
                if fam == "CAL1_INDEPENDENT":
                    X2, e2 = r.normal(size=n), r.normal(size=n)
                elif fam == "CAL2_OVERLAP50":
                    k = n // 2
                    X2 = np.r_[X1[:k], r.normal(size=n - k)]
                    e2 = np.r_[e1[:k], r.normal(size=n - k)]
                else:
                    X2 = 0.7 * X1 + math.sqrt(0.51) * r.normal(size=n)
                    e2 = 0.7 * e1 + math.sqrt(0.51) * r.normal(size=n)
                d2 = pd.DataFrame({"X": X2, "Y": b * X2 + e2})
            d1.to_csv(dd / f"r{rep:03d}_round1.csv", index=False)
            d2.to_csv(dd / f"r{rep:03d}_round2.csv", index=False)
        keys[code] = {"family": fam, "reps": reps, "truth": truths, "betas": betas, "n": n}
    dump(ROOT / "keys" / "CAL.json", keys)


if __name__ == "__main__":
    for b in ("B", "C", "D", "E", "F", "CAL"):
        (ROOT / "data" / b).mkdir(parents=True, exist_ok=True)
        (ROOT / "specs" / b).mkdir(parents=True, exist_ok=True)
    gen_B(); print("B done", flush=True)
    gen_C(); print("C done", flush=True)
    gen_D(); print("D done", flush=True)
    gen_E(); print("E done", flush=True)
    gen_F(); print("F done", flush=True)
    gen_CAL(); print("CAL done", flush=True)
