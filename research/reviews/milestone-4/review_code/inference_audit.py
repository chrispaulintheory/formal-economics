"""Inference audit for Milestone 4 (review section 10).

Part A: size of the engine's DM test (Bartlett HAC lag h-1, HLN, t(T-1)) under the null of equal
        accuracy, with T=24 origins and overlapping h-step errors, compared with a conservative
        variant (rectangular kernel lag h-1, HLN, t with floor(T/h)-1 df). DGPs: Gaussian MA(h-1)
        errors; heavy-tailed (t3) errors; and a 'pandemic block' DGP where a common 6-quarter burst
        hits both forecasts with model-specific loadings that are equal in expectation.
Part B: nested / near-identical models: DM applied to two forecasts that differ by a tiny
        deterministic shift shows tiny-RMSE differences becoming 'significant'.
Part C: the multiple-testing family: every DM p-value the developer reports for the US 2020-2025
        evaluation (tournament dm_tests, LOMO, pairwise), Holm and BH adjustments.
Run: research/milestone-4/.venv/bin/python -I research/reviews/milestone-4/review_code/inference_audit.py
"""
import json, math, sys
from pathlib import Path
import numpy as np
from scipy.stats import t as student_t

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "research/milestone-4/src"))
from m4.tournament.scoring import diebold_mariano_hln  # noqa: E402

OUT = ROOT / "research/reviews/milestone-4/outputs/inference_audit.json"


def dm_conservative(e1, e2, h):
    d = e1 ** 2 - e2 ** 2
    T = len(d); dc = d - d.mean()
    lrv = dc @ dc / T
    for k in range(1, h):
        lrv += 2 * (dc[k:] @ dc[:-k]) / T
    if lrv <= 0:
        lrv = dc @ dc / T
    stat = d.mean() / math.sqrt(lrv / T) * math.sqrt(max(1e-6, (T + 1 - 2 * h + h * (h - 1) / T) / T))
    df = max(1, T // h - 1)
    return float(2 * student_t.sf(abs(stat), df=df))


def ma_errors(rng, T, h, kind):
    n = T + h
    if kind == "t3":
        eps = rng.standard_t(3, size=(2, n)) / math.sqrt(3)
    else:
        eps = rng.standard_normal((2, n))
    common = rng.standard_normal(n)
    eps = 0.6 * eps + 0.8 * common  # correlated forecasts, as for rival models
    ker = np.ones(h)
    e = np.vstack([np.convolve(eps[i], ker, "valid")[:T] for i in range(2)])
    if kind == "pandemic":
        start = rng.integers(0, T - 6)
        burst = rng.normal(0, 4.0, 6)
        load = rng.uniform(0.5, 1.5, 2)
        load = load / load.mean()  # equal in expectation... not on the realised draw
        for i in range(2):
            e[i, start:start + 6] += load[i] * burst
    return e


def size_sim(n_rep=4000, T=24, seed=7):
    rng = np.random.default_rng(seed)
    out = {}
    for kind in ("gauss", "t3", "pandemic"):
        for h in (1, 4, 8):
            Th = T if h < 8 else 20
            rej_e = rej_c = 0
            for _ in range(n_rep):
                e = ma_errors(rng, Th, h, kind)
                p = diebold_mariano_hln(e[0], e[1], horizon=h)["p_value"]
                rej_e += p is not None and p < 0.05
                rej_c += dm_conservative(e[0], e[1], h) < 0.05
            out[f"{kind}|h{h}"] = {"T": Th, "engine_size_at_5pct": rej_e / n_rep, "conservative_size_at_5pct": rej_c / n_rep}
    return out


def nested_demo(seed=11, T=24, h=4):
    rng = np.random.default_rng(seed)
    e = ma_errors(rng, T, h, "gauss")[0] * 2.5
    res = {}
    for shift in (0.005, 0.02, 0.05):
        e2 = e + shift  # model B = model A + constant tiny bias: practically identical forecasts
        r1 = math.sqrt(np.mean(e ** 2)); r2 = math.sqrt(np.mean(e2 ** 2))
        res[str(shift)] = {"rmse_a": round(r1, 4), "rmse_b": round(r2, 4),
                           "engine_p": diebold_mariano_hln(e, e2, horizon=h)["p_value"],
                           "conservative_p": round(dm_conservative(e, e2, h), 4)}
    return res


def collect_pvalues():
    res = ROOT / "research/milestone-4/results"
    fam = []
    t = json.loads((res / "tournament_us_results.json").read_text())
    for regime, block in t.items():
        if "unconditional" not in regime or regime.startswith("fixed"):
            continue  # fixed regime benchmarks are stale (see tournament report)
        for m, hs in block.get("dm_tests", {}).items():
            for h, bs in hs.items():
                for b, r in bs.items():
                    if r.get("p_value") is not None:
                        fam.append((f"{regime}|{m}|vs|{b}|h{h}", r["p_value"], r["dm_stat"]))
    a = json.loads((res / "ablation_us_results.json").read_text())
    for mode, mechs in a["lomo"].items():
        for mech, hs in mechs.items():
            for h, r in hs.items():
                d = r.get("dm_h08_vs_dropped", {})
                if d.get("p_value") is not None:
                    fam.append((f"lomo|{mode}|{mech}|h{h}", d["p_value"], d["dm_stat"]))
    for regime, pairs in a["pairwise"].items():
        for name, hs in pairs.items():
            for h, r in hs.items():
                d = r.get("dm_new_vs_ref", {})
                if d.get("p_value") is not None:
                    fam.append((f"pairwise|{regime}|{name}|h{h}", d["p_value"], d["dm_stat"]))
    return fam


def adjust(fam, alpha=0.10):
    p = np.array([f[1] for f in fam]); m = len(p)
    order = np.argsort(p)
    holm = np.empty(m); run = 0
    for rank, i in enumerate(order):
        run = max(run, min(1, (m - rank) * p[i])); holm[i] = run
    bh = np.empty(m); prev = 1.0
    for rank in range(m - 1, -1, -1):
        i = order[rank]; prev = min(prev, p[i] * m / (rank + 1)); bh[i] = prev
    rows = [{"test": f[0], "p": f[1], "dm_stat": f[2], "holm": round(float(holm[k]), 4), "bh": round(float(bh[k]), 4)}
            for k, f in enumerate(fam)]
    rows.sort(key=lambda r: r["p"])
    return {"m": m, "raw_p_lt_0.05": int((p < 0.05).sum()), "raw_p_lt_0.10": int((p < 0.10).sum()),
            f"holm_lt_{alpha}": int((holm < alpha).sum()), f"bh_lt_{alpha}": int((bh < alpha).sum()),
            "smallest_20": rows[:20]}


if __name__ == "__main__":
    out = {"dm_size": size_sim(), "nested_tiny_difference": nested_demo(), "multiple_testing": adjust(collect_pvalues())}
    OUT.write_text(json.dumps(out, indent=1))
    for k, v in out["dm_size"].items():
        print("size", k, v)
    print("nested", json.dumps(out["nested_tiny_difference"]))
    mt = out["multiple_testing"]
    print({k: v for k, v in mt.items() if k != "smallest_20"})
    for r in mt["smallest_20"]:
        print(f"  p={r['p']:.4f} holm={r['holm']:.3f} bh={r['bh']:.3f} dm={r['dm_stat']} {r['test']}")
