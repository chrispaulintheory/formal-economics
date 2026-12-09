"""Adversarial audit of the Milestone 5 nonlinear discovery screen (src/m5/discovery/power_discovery.py).

Uses the developer's run_power_calibrated_discovery() unchanged. The synthetic DGP copies the
developer's (run_synthetic_discovery_power_study) and then varies one thing at a time:
  - baseline (developer's DGP, more seeds)                 -> replication
  - T = 100 (the size of the 1995Q1-2019Q4 empirical sample)
  - Student-t(3) errors (heavy tails)
  - misspecified functional form: true interaction uses a threshold at slack > 0.75 (not 0)
  - misspecified timing: true interaction uses slack lagged 2 quarters (library uses lag 1)
  - smooth logistic interaction  oil * logistic(2*slack)
Also re-runs the pre-2020 US empirical screen that the developer's script skips when its own
power gate fails, to check the numbers printed in EMPIRICAL_MEASUREMENT_AND_DISCOVERY_REPAIRS.md.

Run: research/milestone-5/.venv/bin/python research/reviews/milestone-5/review_code/discovery_power_audit.py
Writes research/reviews/milestone-5/outputs/discovery_power_audit.json
"""
from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "research" / "milestone-5" / "src"))
from m5.discovery.power_discovery import compute_interaction_features, run_power_calibrated_discovery  # noqa: E402

OUT = ROOT / "research" / "reviews" / "milestone-5" / "outputs" / "discovery_power_audit.json"
TARGET = "oil_x_tight_capacity"


def panel(rng, T):
    n = T + 20
    slack, oil, imp, sp, pw, cr = (np.zeros(n) for _ in range(6))
    pw[:] = 2.5
    for t in range(1, n):
        slack[t] = 0.75 * slack[t - 1] + rng.normal(0, 0.85)
        oil[t] = 0.15 * oil[t - 1] + rng.normal(0, 25.0)
        imp[t] = 0.35 * imp[t - 1] + 0.08 * oil[t] + rng.normal(0, 3.0)
        sp[t] = -2.0 + 0.70 * (sp[t - 1] + 2.0) + rng.normal(0, 1.8)
        pw[t] = 2.5 + 0.55 * (pw[t - 1] - 2.5) + rng.normal(0, 1.0)
        cr[t] = 0.45 * cr[t - 1] + rng.normal(0, 1.5)
    return pd.DataFrame({"cap_util_gap": slack[20:], "u_gap": slack[20:], "pi_oil": oil[20:], "pi_import": imp[20:],
                         "primary_surplus_gdp": sp[20:], "pi_wage_ulc": pw[20:], "d_priv_credit_gdp": cr[20:]})


def true_feature(df, form):
    s = df["cap_util_gap"].values
    oil_pos = np.maximum(0, df["pi_oil"].values / 100)
    l1 = np.concatenate([[0], s[:-1]])
    l2 = np.concatenate([[0, 0], s[:-2]])
    if form == "library":
        return compute_interaction_features(df)[TARGET]
    if form == "threshold_0.75":
        return oil_pos * np.maximum(0, l1 - 0.75)
    if form == "lag2":
        return oil_pos * np.maximum(0, l2)
    if form == "logistic":
        return (df["pi_oil"].values / 100) * (1 / (1 + np.exp(-2 * l1)))
    raise ValueError(form)


def cell(k, n_seeds, T=120, form="library", noise="normal", seed0=91000):
    tp = fp_any = disc_total = fp_total = 0
    for s in range(n_seeds):
        rng = np.random.default_rng(seed0 + 31 * s)
        df = panel(rng, T)
        f = true_feature(df, form)
        beta = k * 0.8 / max(float(np.std(f)), 1e-6)
        e = rng.normal(0, 0.8, T) if noise == "normal" else rng.standard_t(3, T) * 0.8 / np.sqrt(3.0)
        pi = np.full(T, 2.0)
        for t in range(2, T):
            pi[t] = (0.85 + 0.40 * pi[t - 1] + 0.08 * pi[t - 2] + 0.25 * df["cap_util_gap"].iloc[t - 1]
                     + 0.025 * df["pi_oil"].iloc[t] + beta * f[t] + e[t])
        df["pi_cpi"] = pi
        d = set(run_power_calibrated_discovery(df, outcome_col="pi_cpi", slack_col="cap_util_gap")["discovered_candidates"])
        disc_total += len(d)
        if k > 0:
            tp += TARGET in d
            others = d - {TARGET}
        else:
            others = d
        fp_any += bool(others)
        fp_total += len(others)
    return {"k": k, "n_seeds": n_seeds, "T": T, "form": form, "noise": noise,
            "power_target_found": None if k == 0 else round(tp / n_seeds, 3),
            "any_false_discovery_rate": round(fp_any / n_seeds, 3),
            "fdr": None if disc_total == 0 else round(fp_total / disc_total, 3)}


def main():
    res = {"designs": []}
    designs = [
        ("baseline_replication", dict()),
        ("T100_empirical_size", dict(T=100)),
        ("student_t3_errors", dict(noise="t3")),
        ("misspecified_threshold_0.75", dict(form="threshold_0.75")),
        ("misspecified_lag2", dict(form="lag2")),
        ("smooth_logistic", dict(form="logistic")),
    ]
    for name, kw in designs:
        rows = [cell(0.0, 200, **kw)] + [cell(k, 100, **kw) for k in (0.5, 0.75, 1.0)]
        res["designs"].append({"design": name, "rows": rows})
        print(name, [(r["k"], r["power_target_found"], r["any_false_discovery_rate"], r["fdr"]) for r in rows], flush=True)

    # Developer's empirical pre-2020 screen (skipped in their run because power_gate_passed=False)
    us = pd.read_csv(ROOT / "research" / "milestone-4" / "data" / "processed" / "US_rich_quarterly.csv", index_col=0)
    emp = run_power_calibrated_discovery(us.loc["1995Q1":"2019Q4"].copy(), outcome_col="pi_cpi", slack_col="cap_util_gap",
                                         fdr_alpha=0.10, cw_alpha=0.05, min_oos_gain_pct=1.0)
    res["empirical_pre2020_rerun"] = emp
    res["empirical_pre2020_n_obs"] = int(len(us.loc["1995Q1":"2019Q4"]))
    OUT.write_text(json.dumps(res, indent=1, default=float))
    print("empirical discovered:", emp["discovered_candidates"])
    for c in emp["candidates"]:
        print(c["candidate"], c.get("beta_std"), c.get("bh_fdr_q"), c.get("oos_cw_bh_q"), c.get("oos_gain_pct"))


if __name__ == "__main__":
    main()
