"""Power and pinning check for the Milestone 4 bounded discovery screen (review section 12).

Injects a known interaction into US CPI inflation on the pre-2020 development sample only:
    pi_cpi_t <- pi_cpi_t + beta * feature_t
for two of the developer's own candidate features, with beta chosen so the injected term has
standard deviation k * sd(baseline structural residual), k in {0, 0.25, 0.5, 1.0}. Then it runs the
developer's run_bounded_discovery unchanged and records: whether the true candidate survives,
how many false candidates survive, and the fitted extra_interaction coefficient in the
structural refit (to test whether the [0, 1] bound with penalty pins it at zero).
Run: research/milestone-4/.venv/bin/python -I research/reviews/milestone-4/review_code/discovery_power.py
"""
import json, sys
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
M4 = ROOT / "research/milestone-4"
sys.path.insert(0, str(M4 / "src"))
from m4.discovery.search import run_bounded_discovery, _compute_interaction_feature  # noqa: E402
from m4.compiler.catalog_models import MODEL_BY_ID  # noqa: E402
from m4.estimation.structural_model import fit_structural_model  # noqa: E402

us = pd.read_csv(M4 / "data/processed/US_rich_quarterly.csv", index_col=0)
dev = us.loc[:"2019Q4"].copy()
base = fit_structural_model(MODEL_BY_ID["T02_Conventional_NK_Supply"], dev, country_code="US", ridge=0.75)
b0 = base.baselines
n = len(dev); idx = slice(1, n); lag = slice(0, n - 1)
resid_sd = 0.761  # developer's dev-val 1Q RMSE as residual scale proxy
pi = dev["pi_cpi"].values
out = {}
for cand in ("deficit_x_tight_capacity", "oil_x_tight_capacity"):
    feat = _compute_interaction_feature(cand, dev["u_gap"].values[lag], dev["pi_oil"].values[idx],
                                        dev["primary_surplus_gdp"].values[lag], b0["d_bar"],
                                        dev["pi_wage_ulc"].values[lag], b0["g_prod_bar"],
                                        dev["d_priv_credit_gdp"].values[lag])
    feat = np.nan_to_num(feat)
    sdf = float(np.std(feat))
    for k in (0.0, 0.25, 0.5, 1.0):
        beta = 0.0 if sdf == 0 else k * resid_sd / sdf
        d = dev.copy()
        d.loc[d.index[1:], "pi_cpi"] = pi[1:] + beta * feat
        r = run_bounded_discovery(d)
        fit = fit_structural_model(MODEL_BY_ID["T02_Conventional_NK_Supply"], d, country_code="US", ridge=0.75,
                                   extra_pi_interaction=cand)
        rec = next(c for c in r["candidates"] if c["candidate"] == cand)
        key = f"{cand}|k={k}"
        out[key] = {"beta_true": round(beta, 4), "feature_sd": round(sdf, 4),
                    "true_cand_hac_beta": rec["dev_hac_beta"], "true_cand_p": rec["dev_p_onesided"],
                    "true_cand_q": rec["dev_bh_fdr_q"], "true_cand_daicc": rec["dev_delta_aicc"],
                    "true_cand_devval_gain_1q": rec["dev_val_gain_1q_pct"], "true_cand_devval_gain_4q": rec["dev_val_gain_4q_pct"],
                    "structural_extra_coef": round(fit.extra_pi_coef, 5),
                    "survivors": r["surviving_candidates"],
                    "false_survivors": [s for s in r["surviving_candidates"] if s != cand]}
        print(key, out[key], flush=True)
(ROOT / "research/reviews/milestone-4/outputs/discovery_power.json").write_text(json.dumps(out, indent=1))
