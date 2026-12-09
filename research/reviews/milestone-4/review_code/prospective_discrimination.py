"""How much can the v1.0.0 prospective register discriminate between registered models?

For each economy x forecast type x horizon: groups of bit-identical forecasts, the spread of
points, 80% interval overlap, and, for each model pair, the probability that the model that is
actually right (realised drawn from its own registered Gaussian) wins on absolute error:
P = Phi(|a-b| / (2 sd)).  P = 0.5 means the register cannot discriminate the pair.
Also: how many window quarters were already under way (or finished) at registration.
Run: research/milestone-4/.venv/bin/python -I research/reviews/milestone-4/review_code/prospective_discrimination.py
"""
import itertools, json, math
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
reg = json.loads((ROOT / "research/milestone-4/results/prospective_forecasts.json").read_text())
df = pd.DataFrame(reg["records"])
REGQ = pd.Period("2026Q4", freq="Q")
out = {"groups": {}, "window_status": {}}
for (eco, ft, h), g in df.groupby(["economy", "forecast_type", "horizon_quarters"]):
    key = f"{eco}|{ft}|h{h}"
    sig = g.groupby(["point_cum_infl_pct", "std_cum_infl_pct"])["model_id"].apply(list).tolist()
    pairs = []
    for (_, a), (_, b) in itertools.combinations(g.iterrows(), 2):
        sd = 0.5 * (a.std_cum_infl_pct + b.std_cum_infl_pct)
        d = abs(a.point_cum_infl_pct - b.point_cum_infl_pct)
        pairs.append({"a": a.model_id, "b": b.model_id, "abs_diff": round(d, 3),
                      "p_right_model_wins": round(0.5 * (1 + math.erf(d / (2 * sd) / math.sqrt(2))), 3)})
    lo, hi = g.pi80_lo_pct.max(), g.pi80_hi_pct.min()
    out["groups"][key] = {
        "n_models": len(g), "identical_forecast_groups": [s for s in sig if len(s) > 1],
        "n_distinct_forecasts": len(sig),
        "point_spread": round(g.point_cum_infl_pct.max() - g.point_cum_infl_pct.min(), 3),
        "common_80pct_overlap": [round(lo, 3), round(hi, 3)] if lo < hi else None,
        "max_p_right_model_wins": max((p["p_right_model_wins"] for p in pairs), default=None),
        "pairs": pairs,
    }
    o = pd.Period(g.forecast_origin_quarter.iloc[0], freq="Q")
    win = [o + k for k in range(1, h + 1)]
    out["window_status"][key] = {"origin": str(o), "window": f"{win[0]}..{win[-1]}",
        "quarters_completed_before_registration": sum(q < REGQ for q in win),
        "quarters_in_progress_at_registration": sum(q == REGQ for q in win),
        "label": g.epistemic_timing.iloc[0]}
(ROOT / "research/reviews/milestone-4/outputs/prospective_discrimination.json").write_text(json.dumps(out, indent=1))
for k, v in out["groups"].items():
    w = out["window_status"][k]
    print(f"{k:34s} distinct={v['n_distinct_forecasts']}/{v['n_models']} spread={v['point_spread']:.3f} "
          f"maxP={v['max_p_right_model_wins']} overlap80={v['common_80pct_overlap']} "
          f"done={w['quarters_completed_before_registration']} inprog={w['quarters_in_progress_at_registration']} {w['label']}")
