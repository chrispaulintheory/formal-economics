"""Frozen Independent Blind-Validation CLI for Milestone 5 (Prompt §19).

Allows an independent reviewer (Claude) to feed any fresh, sealed synthetic CSV world
into the frozen Milestone 5 Economic Identification Engine WITHOUT exposing ground truth,
and receive the complete 7-layer structured JSON verdict dossier and IdentificationCertificate.

Usage examples (from repository root):
  # 1. Pure observational blind world:
  MPLCONFIGDIR=/tmp/mpl-cache research/milestone-5/.venv/bin/python \
      research/milestone-5/scripts/run_blind_interface.py \
      --data /path/to/sealed_world.csv \
      --label blind_001 \
      --design observational_only \
      --out /tmp/blind_001_verdict.json

  # 2. Blind world with external instrument(s):
  MPLCONFIGDIR=/tmp/mpl-cache research/milestone-5/.venv/bin/python \
      research/milestone-5/scripts/run_blind_interface.py \
      --data /path/to/sealed_world_iv.csv \
      --label blind_002 \
      --design instrumental_variable \
      --instruments-json '{"DEMAND": ["z_demand"]}' \
      --out /tmp/blind_002_verdict.json

  # 3. Blind world with controlled intervention (env=0 observational, env=1 interventional):
  MPLCONFIGDIR=/tmp/mpl-cache research/milestone-5/.venv/bin/python \
      research/milestone-5/scripts/run_blind_interface.py \
      --data /path/to/sealed_world_int.csv \
      --label blind_003 \
      --design controlled_intervention \
      --env-col env \
      --intervened-family FISCAL \
      --out /tmp/blind_003_verdict.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List

import pandas as pd
import yaml

M5_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(M5_DIR / "src"))

from m5.engine import run_identification_engine
from m5.layers.layer_f_discrimination import CandidateChannel


def _build_channels(df: pd.DataFrame, secondary_proxies: Dict[str, str]) -> List[CandidateChannel]:
    """Automatically map standard macroeconomic observable columns into CandidateChannels."""
    fiscal_col = "primary_deficit_gdp" if "primary_deficit_gdp" in df.columns else (
        "primary_surplus_gdp" if "primary_surplus_gdp" in df.columns else "gov_spending"
    )
    slack_col = "cap_util_gap" if "cap_util_gap" in df.columns else "u_gap"
    specs = [
        ("M1_DEMAND_SLACK", "DEMAND", slack_col, (1, 2), False, 1),
        ("M3_ENERGY_IMPORT_SUPPLY", "SUPPLY", "pi_oil", (1,), True, 0),
        ("M5_EXPECTATIONS_ANCHORED", "EXPECTATIONS", "pi_exp_survey", (1,), False, 1),
        ("M4_WAGE_CONFLICT", "CONFLICT", "pi_wage_ulc", (1, 2), False, 1),
        ("M6_FISCAL_TRANSFER_DEMAND", "FISCAL", fiscal_col, (1, 2), False, 1),
        ("M8_MONETARY_CREDIT", "MONETARY", "policy_rate", (1, 2), False, 1),
    ]
    out = []
    for mid, fam, col, lags, contemp, plag in specs:
        if col in df.columns:
            out.append(CandidateChannel(
                mechanism_id=mid,
                family=fam,
                driver_col=col,
                lags=lags,
                include_contemporaneous=contemp,
                primary_lag=plag,
                secondary_proxy_col=secondary_proxies.get(col),
            ))
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="Frozen Milestone 5 Independent Blind-Validation CLI.")
    ap.add_argument("--data", type=Path, required=True, help="Path to sealed CSV dataset (first column = quarter/time index).")
    ap.add_argument("--label", required=True, help="Opaque blind world identifier.")
    ap.add_argument("--outcome-col", default="pi_cpi", help="Outcome column name (default: pi_cpi).")
    ap.add_argument(
        "--design",
        choices=["observational_only", "instrumental_variable", "controlled_intervention", "multi_environment_invariance"],
        default="observational_only",
    )
    ap.add_argument("--instruments-json", default="{}", help="Optional JSON mapping family -> [instrument_col, ...].")
    ap.add_argument("--env-col", default=None, help="Optional environment indicator column (0=obs, 1=intervention).")
    ap.add_argument("--intervened-family", default=None, help="Optional intervened mechanism family name.")
    ap.add_argument("--closed-backdoor-families", default="", help="Optional comma-separated families with declared closed backdoor.")
    ap.add_argument("--secondary-proxies-json", default="{}", help="Optional JSON mapping driver_col -> secondary_proxy_col for Layer A reliability audit.")
    ap.add_argument("--out", type=Path, required=True, help="Path to write structured JSON verdict dossier.")
    args = ap.parse_args()

    cfg = yaml.safe_load((M5_DIR / "configs" / "m5_protocol_frozen.yaml").read_text())
    ep = cfg["engine_parameters_frozen"]

    df = pd.read_csv(args.data, index_col=0)
    inst_map = json.loads(args.instruments_json)
    sec_proxies = json.loads(args.secondary_proxies_json)
    closed_fams = [s.strip() for s in args.closed_backdoor_families.split(",") if s.strip()]
    channels = _build_channels(df, sec_proxies)

    dossier = run_identification_engine(
        df=df,
        outcome_col=args.outcome_col,
        channels=channels,
        design_regime=args.design,
        instrument_map=inst_map,
        env_col=args.env_col,
        intervened_family=args.intervened_family,
        closed_backdoor_families=closed_fams,
        alpha=ep["alpha_statistical"],
        min_gain_pct=ep["min_oos_rmse_gain_pct"],
        collinearity_threshold=ep["collinearity_equiv_threshold"],
    )
    dossier["blind_label"] = args.label
    dossier["protocol_version"] = cfg["protocol_version"]

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(dossier, indent=2))
    print(
        f"[M5 Blind CLI] label={args.label} design={args.design} "
        f"verdict={dossier['overall_discrimination_verdict']} selected={dossier['selected_family']} -> {args.out}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
