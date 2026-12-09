"""Exploratory (not preregistered) follow-up checks on M7.1. python -I exploratory_checks.py --m71-src <src> --out <json>

X1: empty Anderson-Rubin set (k_Z=2, strongly invalid instrument) -> which verdict does the full audit issue?
X2: B08-type undeclared policy response, re-run with the feedback DECLARED via outcome_lags=[1] -> false contradiction removed?
X3: B11-type hidden load-bearing confounder with only 2 extra pre-treatment variables (A1..A2 + W) -> certified non-load-bearing?
"""
import argparse, json, sys
import numpy as np, pandas as pd


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--m71-src", required=True); ap.add_argument("--out", required=True); a = ap.parse_args()
    sys.path.insert(0, a.m71_src)
    from m7.audit import run_epistemic_causal_audit
    from m7.identification import CausalGraphSpec, TimingSpec
    out = {}
    # X1
    res = []
    for s in range(40):
        r = np.random.default_rng(1000 + s); n = 500
        U, Z1, Z2 = r.normal(size=(3, n)); X = 0.7 * Z1 + 0.7 * Z2 + 0.8 * U + r.normal(size=n)
        Y = 0.4 * X + 1.2 * Z2 - 0.6 * Z1 + 0.8 * U + r.normal(size=n)
        g = CausalGraphSpec(name="G", treatment="X", outcome="Y", observed_nodes=["Z1", "Z2", "X", "Y"], unobserved_nodes=["U"],
                            directed_edges=[("Z1", "X"), ("Z2", "X"), ("U", "X"), ("U", "Y"), ("X", "Y")], instruments=["Z1", "Z2"])
        o = run_epistemic_causal_audit(df=pd.DataFrame({"Z1": Z1, "Z2": Z2, "X": X, "Y": Y}), outcome_col="Y", treatment_col="X", graph_spec=g,
                                       design_regime="instrumental_variable", instrument_cols=["Z1", "Z2"])
        ar = (o.get("estimation") or {}).get("ar_ci95") or {}
        res.append({"verdict": o["verdict"]["verdict_status"], "ar_empty": ar.get("empty_set"), "ar_bounded": ar.get("bounded"), "ar_excl0": ar.get("excludes_zero")})
    out["X1_empty_AR_full_audit"] = {"n": len(res), "ar_empty": sum(bool(x["ar_empty"]) for x in res),
                                     "verdicts": {v: sum(x["verdict"] == v for x in res) for v in sorted({x["verdict"] for x in res})},
                                     "support_with_empty_AR": sum(x["verdict"] == "CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY" and bool(x["ar_empty"]) for x in res)}
    # X2
    def b08(r, n=300):
        W = r.normal(size=n); X = np.zeros(n); Y = np.zeros(n); v, e = r.normal(size=(2, n))
        for t in range(n):
            X[t] = (0.6 * Y[t - 1] if t > 0 else 0.0) + 0.5 * W[t] + v[t]; Y[t] = 0.4 * X[t] + 0.5 * W[t] + e[t]
        return pd.DataFrame({"t": np.arange(n), "W": W, "X": X, "Y": Y})
    g = CausalGraphSpec(name="G", treatment="X", outcome="Y", observed_nodes=["W", "X", "Y"], directed_edges=[("W", "X"), ("W", "Y"), ("X", "Y")])
    for label, extra in (("undeclared", {}), ("declared_outcome_lags_1", {"outcome_lags": [1]})):
        st, betas, cov = [], [], []
        for s in range(40):
            d = b08(np.random.default_rng(2000 + s))
            ts = TimingSpec.from_dict(dict({"is_time_series": True, "time_index_col": "t", "sampling_frequency": "integer_step",
                                            "variables": {"W": {"name": "W", "role": "CONTEMPORANEOUS_CONTROL", "lag_relative_to_treatment": 0}}}, **extra))
            o = run_epistemic_causal_audit(df=d, outcome_col="Y", treatment_col="X", graph_spec=g, adjustment_set=["W"], timing_spec=ts)
            st.append(o["verdict"]["verdict_status"]); e = o.get("estimation") or {}
            if e.get("beta") is not None:
                betas.append(e["beta"]); ci = e.get("verdict_ci95") or e.get("ci95"); cov.append(ci[0] <= 0.4 <= ci[1])
        out[f"X2_B08_{label}"] = {"verdicts": {v: st.count(v) for v in sorted(set(st))}, "mean_beta": round(float(np.mean(betas)), 4) if betas else None,
                                  "coverage": round(float(np.mean(cov)), 3) if cov else None}
    # X3
    st, betas = [], []
    for s in range(40):
        r = np.random.default_rng(3000 + s); n = 800
        U, W, A1, A2 = r.normal(size=(4, n)); A1 = A1 + U; A2 = A2 + U
        X = 0.4 * A1 + 0.4 * A2 + 0.6 * W + r.normal(size=n); Y = 0.4 * X + 0.6 * W + 0.9 * U + r.normal(size=n)
        g = CausalGraphSpec(name="G", treatment="X", outcome="Y", observed_nodes=["A1", "A2", "W", "X", "Y"],
                            directed_edges=[("A1", "X"), ("A2", "X"), ("W", "X"), ("W", "Y"), ("X", "Y")])
        o = run_epistemic_causal_audit(df=pd.DataFrame({"A1": A1, "A2": A2, "W": W, "X": X, "Y": Y}), outcome_col="Y", treatment_col="X",
                                       graph_spec=g, adjustment_set=["W"])
        st.append(o["verdict"]["verdict_status"]); betas.append((o.get("estimation") or {}).get("beta"))
    out["X3_hidden_confounder_two_preTx"] = {"verdicts": {v: st.count(v) for v in sorted(set(st))},
                                              "mean_beta": round(float(np.mean([b for b in betas if b is not None])), 4), "truth": 0.4}
    json.dump(out, open(a.out, "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
