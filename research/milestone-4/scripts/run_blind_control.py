"""Independent Blind-Control Evaluation CLI for Gemini (Milestone 4 §14).

Usage:
  research/milestone-4/.venv/bin/python research/milestone-4/scripts/run_blind_control.py \
      --data /path/to/sealed_world.csv \
      --eval-start 2019Q4 --eval-end 2025Q2 --mode conditional \
      --out /path/to/verdict.json

Required CSV columns (indexed by 'quarter' e.g. '1995Q1'):
  pi_cpi, u_gap, unrate, real_gdp_g, gov_debt_gdp, d_debt_gdp, primary_surplus_gdp,
  policy_rate, yield_10y, pi_oil, pi_import, pi_exp_adaptive, pi_exp_survey,
  pi_wage_ulc, labor_share_gap, d_priv_credit_gdp, priv_credit_gdp, priv_debt_service
"""
import argparse
import json
import sys
from pathlib import Path

import pandas as pd

M4 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(M4 / "src"))

from m4.synthetic.worlds import evaluate_world_dataframe


def main():
    ap = argparse.ArgumentParser(description="Run Formal Economics M4 discovery/identification engine on a blind synthetic CSV.")
    ap.add_argument("--data", required=True, help="Path to CSV file with quarterly panel")
    ap.add_argument("--label", default="blind_control", help="Label for output report")
    ap.add_argument("--eval-start", default="2019Q4", help="First evaluation origin quarter")
    ap.add_argument("--eval-end", default="2025Q2", help="Last evaluation origin quarter")
    ap.add_argument("--mode", default="conditional", choices=["conditional", "unconditional"])
    ap.add_argument("--out", default=None, help="Optional path to write JSON verdict")
    args = ap.parse_args()

    df = pd.read_csv(args.data, index_col=0)
    verdict = evaluate_world_dataframe(
        df=df,
        world_label=args.label,
        eval_start_origin=args.eval_start,
        eval_end_origin=args.eval_end,
        forecast_mode=args.mode,
    )
    txt = json.dumps(verdict, indent=2)
    if args.out:
        Path(args.out).write_text(txt)
        print(f"Wrote verdict to {args.out}")
    print(txt)


if __name__ == "__main__":
    main()
