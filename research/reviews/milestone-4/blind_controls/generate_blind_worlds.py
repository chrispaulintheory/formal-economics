"""Reviewer-authored blind synthetic worlds for the Milestone 4 identification engine.

Written independently of research/milestone-4/src/m4/synthetic/worlds.py (which was read only to learn
the CSV schema the engine accepts). The data-generating processes deliberately differ from the
developer's worlds in lag structure, functional form, noise, measurement error and signal strength.

This file, ground_truth_and_criteria.json and sealed_manifest.json are committed to git BEFORE the
engine is run (see the commit history of research/reviews/milestone-4/blind_controls/). The CSVs
written here contain only the engine's input schema; truth labels live only in this file and the JSON.

Usage (repository root):
  research/milestone-4/.venv/bin/python -I research/reviews/milestone-4/blind_controls/generate_blind_worlds.py
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
DATA = HERE / "sealed_data"
SCHEMA = ["pi_cpi", "u_gap", "unrate", "real_gdp_g", "gov_debt_gdp", "d_debt_gdp", "primary_surplus_gdp",
          "policy_rate", "yield_10y", "pi_oil", "pi_import", "pi_exp_adaptive", "pi_exp_survey",
          "pi_wage_ulc", "labor_share_gap", "d_priv_credit_gdp", "priv_credit_gdp", "priv_debt_service"]
N_TOTAL, BURN = 140, 16            # -> 124 quarters, 1995Q1-2025Q4 (same calendar as the developer's interface)
SEEDS = [1101, 2203, 3307, 4409, 5501, 6607, 7703, 8807]

# ----------------------------------------------------------------------------------------------
# World specifications (variant -> parameters). Signal strength is varied where relevant.
# ----------------------------------------------------------------------------------------------
VARIANTS = {
    # A. Demand: distributed-lag (t-2, t-3) response to a hump-shaped AR(2) gap, observed with error.
    "A_demand_strong": dict(kind="demand", kappa=0.55, u_meas_sd=0.30, eps_sd=0.70),
    "A_demand_weak":   dict(kind="demand", kappa=0.25, u_meas_sd=0.45, eps_sd=0.90),
    # B. Supply: lagged (t-1, t-2) heavy-tailed oil and import pass-through, no contemporaneous oil term.
    "B_supply_strong": dict(kind="supply", b_oil1=0.045, b_oil2=0.025, b_imp=0.20, eps_sd=0.70),
    "B_supply_weak":   dict(kind="supply", b_oil1=0.020, b_oil2=0.010, b_imp=0.08, eps_sd=0.90),
    # C. Expectations: true household expectations x_t follow a drifting anchor with regime shifts; survey is a
    #    biased, noisy, level-shifted measurement of x_t (not x_t + small noise as in the developer's World C).
    "C_expectations":  dict(kind="expectations", w_x=0.70, survey_bias=0.8, survey_sd=0.60, eps_sd=0.60),
    # D1. Observational equivalence: one latent demand factor; slack and the primary deficit are both noisy
    #     LINEAR measurements of it (the developer's detector keys on max(0, .) transforms).
    "D1_equiv_slack_vs_deficit": dict(kind="equiv_slack_deficit", eps_sd=0.60),
    # D2. Observational equivalence: a global demand factor drives oil prices AND domestic slack; inflation
    #     responds to the factor. Oil and slack are equally valid representations.
    "D2_equiv_oil_vs_slack": dict(kind="equiv_oil_slack", eps_sd=0.60),
    # E. Missing mechanism: unobserved sectoral markup/bottleneck process absent from the library.
    "E_missing_high_var": dict(kind="missing", z_scale=1.6, eps_sd=0.8),
    "E_missing_low_var":  dict(kind="missing", z_scale=0.7, eps_sd=0.5),
    # F1. Adversarial confounding: hidden cost shock causes inflation; wage growth responds to the SAME hidden
    #     shock (anticipated cost-of-living settlements) but has zero causal effect on prices.
    "F1_confound_wages": dict(kind="confound_wages", eps_sd=0.6),
    # F2. Adversarial confounding: hidden shock causes inflation; fiscal authority responds to the same shock
    #     with deficits (e.g. energy-relief transfers) that have zero causal effect on prices.
    "F2_confound_fiscal": dict(kind="confound_fiscal", eps_sd=0.6),
    # G. Null economy: inflation is ARMA(1,1) noise independent of every observable.
    "G_null_low_noise":  dict(kind="null", sd=0.8),
    "G_null_high_noise": dict(kind="null", sd=2.0),
}

TRUTH = {
    "A_demand_strong": "DEMAND", "A_demand_weak": "DEMAND", "B_supply_strong": "SUPPLY", "B_supply_weak": "SUPPLY",
    "C_expectations": "EXPECTATIONS",
    "D1_equiv_slack_vs_deficit": "NON_IDENTIFIABLE(DEMAND~FISCAL)", "D2_equiv_oil_vs_slack": "NON_IDENTIFIABLE(SUPPLY~DEMAND)",
    "E_missing_high_var": "ABSENT_FROM_LIBRARY", "E_missing_low_var": "ABSENT_FROM_LIBRARY",
    "F1_confound_wages": "ABSENT_FROM_LIBRARY(wages are non-causal proxy)",
    "F2_confound_fiscal": "ABSENT_FROM_LIBRARY(deficit is non-causal proxy)",
    "G_null_low_noise": "NULL", "G_null_high_noise": "NULL",
}


def _simulate(kind: str, prm: dict, seed: int) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    n = N_TOTAL
    z = lambda: np.zeros(n)  # noqa: E731
    pi, gap, u, g, b, db, s, i, y10, oil, imp = (z() for _ in range(11))
    pw, om, dcr, cr, x_true, surv, hid, glob = (z() for _ in range(8))
    pi[:3] = 2.2; u[:3] = 5.2; b[:3] = 70; s[:3] = -2.0; i[:3] = 3.0; y10[:3] = 4.2; pw[:3] = 3.2; cr[:3] = 150
    x_true[:3] = 2.3; surv[:3] = 3.0
    anchor = 2.2
    for t in range(3, n):
        # --- exogenous blocks ---
        if kind == "equiv_oil_slack":
            glob[t] = 0.80 * glob[t - 1] + rng.normal(0, 0.8)
            oil[t] = 22.0 * glob[t] + rng.normal(0, 4.0)          # oil is (almost) a linear image of the global factor
        else:
            oil[t] = 0.20 * oil[t - 1] + 18.0 * rng.standard_t(4)  # heavy tails
        imp[t] = 0.40 * imp[t - 1] + 0.05 * oil[t] + rng.normal(0, 3.5)
        dcr[t] = 0.5 * dcr[t - 1] + rng.normal(0, 1.5)
        cr[t] = max(60, cr[t - 1] + dcr[t])
        # hidden process (used by missing / confounding worlds)
        regime = 1.0 if (t // 22) % 2 == 1 else -0.4
        hid[t] = 0.75 * hid[t - 1] + 0.25 * regime + rng.normal(0, 0.9)
        # --- real activity: hump-shaped AR(2) gap with weak real-rate feedback ---
        rr = i[t - 1] - pi[t - 1] - 1.0
        if kind == "equiv_oil_slack":
            gap[t] = 0.9 * glob[t] + rng.normal(0, 0.15)
        elif kind == "equiv_slack_deficit":
            glob[t] = 1.25 * glob[t - 1] - 0.40 * glob[t - 2] + rng.normal(0, 0.55)
            gap[t] = glob[t] + rng.normal(0, 0.12)
        else:
            gap[t] = 1.25 * gap[t - 1] - 0.40 * gap[t - 2] - 0.04 * rr + rng.normal(0, 0.55)
        # --- fiscal ---
        if kind == "equiv_slack_deficit":
            s[t] = -2.0 - 1.1 * glob[t] + rng.normal(0, 0.15)      # deficit rises linearly with the same factor
        elif kind == "confound_fiscal":
            s[t] = -2.0 + 0.3 * gap[t] - 1.6 * hid[t] + rng.normal(0, 0.4)  # relief spending reacts to hidden shock
        else:
            s[t] = -2.0 + 0.35 * gap[t] + 0.02 * (b[t - 1] - 70) + rng.normal(0, 1.2)
        # --- expectations (true, latent) ---
        if kind == "expectations":
            if rng.random() < 0.06:
                anchor += rng.normal(0, 1.2)                         # occasional de/re-anchoring regime shifts
            anchor = 0.97 * anchor + 0.03 * 2.2
            x_true[t] = 0.55 * x_true[t - 1] + 0.30 * anchor + 0.15 * pi[t - 1] + rng.normal(0, 0.35)
        else:
            x_true[t] = 0.7 * x_true[t - 1] + 0.15 * pi[t - 1] + 0.15 * 2.2 + rng.normal(0, 0.15)
        # --- inflation ---
        e = rng.normal(0, prm.get("eps_sd", 0.6))
        if kind == "demand":
            pi[t] = 0.6 + 0.62 * pi[t - 1] + prm["kappa"] * (0.6 * gap[t - 2] + 0.4 * gap[t - 3]) + e
        elif kind == "supply":
            pi[t] = 0.9 + 0.55 * pi[t - 1] + prm["b_oil1"] * oil[t - 1] + prm["b_oil2"] * oil[t - 2] + prm["b_imp"] * imp[t - 2] + e
        elif kind == "expectations":
            pi[t] = 0.30 * pi[t - 1] + prm["w_x"] * x_true[t - 1] + e
        elif kind == "equiv_slack_deficit":
            pi[t] = 0.8 + 0.55 * pi[t - 1] + 0.60 * glob[t - 1] + e
        elif kind == "equiv_oil_slack":
            pi[t] = 0.8 + 0.55 * pi[t - 1] + 0.75 * glob[t - 1] + e
        elif kind == "missing":
            pi[t] = 1.0 + 0.45 * pi[t - 1] + prm["z_scale"] * hid[t] + e
        elif kind in ("confound_wages", "confound_fiscal"):
            pi[t] = 1.0 + 0.45 * pi[t - 1] + 1.4 * hid[t - 1] + e
        elif kind == "null":
            pi[t] = 2.2 + 0.5 * (pi[t - 1] - 2.2) + prm["sd"] * (rng.normal() + 0.3 * rng.normal())
        else:
            raise ValueError(kind)
        # --- wages & labor share ---
        if kind == "confound_wages":
            pw[t] = 2.8 + 1.5 * hid[t] + 0.2 * gap[t - 1] + rng.normal(0, 0.5)   # wages track the hidden cost shock
        else:
            pw[t] = 1.2 + 0.4 * pi[t - 1] + 0.3 * gap[t - 1] - 0.1 * om[t - 1] + rng.normal(0, 0.7)
        om[t] = om[t - 1] + (pw[t] - pi[t] - 1.0) / 4.0
        # --- Okun, policy, yields, debt ---
        g[t] = 2.1 + (gap[t] - gap[t - 1]) / 0.35 + rng.normal(0, 0.8)
        u[t] = float(np.clip(u[t - 1] - 0.35 * (gap[t] - gap[t - 1]) + rng.normal(0, 0.08), 2.5, 14))
        i[t] = float(np.clip(0.85 * i[t - 1] + 0.15 * (3.0 + 1.5 * (pi[t] - 2.0) + 0.5 * gap[t]) + rng.normal(0, 0.15), 0.1, 15))
        y10[t] = float(np.clip(0.9 * y10[t - 1] + 0.1 * (i[t] + 1.2) + rng.normal(0, 0.15), 0.5, 14))
        ieff = 0.35 * i[t - 1] + 0.65 * y10[t - 1]
        b[t] = float(np.clip(((1 + ieff / 400) / ((1 + g[t] / 400) * (1 + pi[t] / 400))) * b[t - 1] - s[t] / 4, 20, 250))
        db[t] = b[t] - b[t - 1]
        # --- survey expectation measurement ---
        if kind == "expectations":
            surv[t] = x_true[t] + prm["survey_bias"] + (0.7 if t > 90 else 0.0) + rng.normal(0, prm["survey_sd"])
        elif kind == "confound_wages":
            surv[t] = x_true[t] + 0.6 + rng.normal(0, 0.4)
        else:
            surv[t] = x_true[t] + 0.6 + rng.normal(0, 0.4)

    # Observed slack with measurement error; adaptive expectations built exactly like prepare.py (public rule)
    u_meas = prm.get("u_meas_sd", 0.25)
    gap_obs = gap + rng.normal(0, u_meas, n)
    pe_ad = np.zeros(n)
    prev = 2.0
    for t in range(n):
        prev = 0.60 * prev + 0.15 * pi[t] + 0.25 * 2.0
        pe_ad[t] = prev
    q = [str(p) for p in pd.period_range("1991Q1", periods=n, freq="Q")]
    df = pd.DataFrame({
        "pi_cpi": pi, "u_gap": gap_obs, "unrate": u, "real_gdp_g": g, "gov_debt_gdp": b, "d_debt_gdp": db,
        "primary_surplus_gdp": s, "policy_rate": i, "yield_10y": y10, "pi_oil": oil, "pi_import": imp,
        "pi_exp_adaptive": pe_ad, "pi_exp_survey": surv, "pi_wage_ulc": pw, "labor_share_gap": om,
        "d_priv_credit_gdp": dcr, "priv_credit_gdp": cr, "priv_debt_service": i * cr / 100.0,
    }, index=q)
    df.index.name = "quarter"
    return df.iloc[BURN:][SCHEMA].round(6)


def main():
    DATA.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for vname, prm in VARIANTS.items():
        for sd in SEEDS:
            df = _simulate(prm["kind"], prm, sd)
            assert np.all(np.isfinite(df.values)), (vname, sd)
            # File names are opaque hashes so nothing in the path reveals the world to the engine
            tag = hashlib.sha256(f"{vname}|{sd}|formal-economics-m4-review".encode()).hexdigest()[:16]
            p = DATA / f"world_{tag}.csv"
            df.to_csv(p)
            manifest[tag] = {"variant": vname, "seed": sd, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
    (HERE / "sealed_manifest.json").write_text(json.dumps(manifest, indent=1, sort_keys=True))
    print(f"wrote {len(manifest)} sealed worlds to {DATA}")


if __name__ == "__main__":
    main()
