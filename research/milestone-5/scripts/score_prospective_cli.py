"""Command-line workflow for Milestone 5 Automated Prospective Forecast Scoring (§18).

Preserves the immutable Milestone 4 register at `0210958` byte-for-byte and appends
scored vintage records to `research/milestone-5/results/prospective_evaluation_ledger.jsonl`.
NOTE: No background monitoring daemon is running; run manually or via scheduled cron
after each official statistical release (e.g., mid-November 2027 for US 4Q first release).

Examples:
  # Self-test (synthetic complete + partial paths, does NOT mutate the ledger):
  research/milestone-5/.venv/bin/python research/milestone-5/scripts/score_prospective_cli.py --self-test

  # Score a real official vintage (first_release or revised):
  research/milestone-5/.venv/bin/python research/milestone-5/scripts/score_prospective_cli.py \
      --us-cpi path/to/CPIAUCSL_vintage.csv \
      --vintage-label US_CPI_2027Q3_first_release \
      --vintage-type first_release \
      --release-date 2027-11-14
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
M5_DIR = ROOT / "research" / "milestone-5"
sys.path.insert(0, str(M5_DIR / "src"))

from m5.prospective.scorer import (
    append_to_ledger,
    load_other_quarterly_vintage,
    load_us_cpi_monthly_vintage_with_meta,
    score_register_against_vintage,
    verify_immutable_register,
)

DEFAULT_LEDGER = M5_DIR / "results" / "prospective_evaluation_ledger.jsonl"


def main() -> int:
    ap = argparse.ArgumentParser(description="Score immutable Milestone 4 prospective forecasts (commit 0210958).")
    ap.add_argument("--us-cpi", type=Path, help="Path to official monthly US CPIAUCSL CSV vintage (FRED 2-col or ALFRED multi-vintage).")
    ap.add_argument("--vintage-col", default=None, help="Optional explicit value column name for ALFRED multi-vintage CSVs.")
    ap.add_argument("--other-quarterly", type=Path, help="Optional CSV with columns economy,quarter,pi_q.")
    ap.add_argument("--vintage-label", default="unspecified_vintage", help="Human-readable vintage label.")
    ap.add_argument("--vintage-type", choices=["first_release", "revised"], default="first_release")
    ap.add_argument("--release-date", default="unspecified", help="Official statistical release date (YYYY-MM-DD).")
    ap.add_argument("--ledger", type=Path, default=DEFAULT_LEDGER, help="Append-only JSONL ledger path.")
    ap.add_argument("--dry-run", action="store_true", help="Score and print summary without appending to ledger.")
    ap.add_argument("--self-test", action="store_true", help="Run full + partial synthetic self-tests without touching ledger.")
    args = ap.parse_args()

    ver = verify_immutable_register(ROOT)
    print(f"[Prospective Scorer] Register 0210958 integrity_ok={ver['integrity_ok']} sha256={ver['sha256'][:16]}...")
    if not ver["integrity_ok"]:
        print("ERROR: Working-copy prospective register differs from commit 0210958! Refusing to score.", file=sys.stderr)
        return 2
    reg = ver["register"]

    if args.self_test:
        fake = pd.Series(2.5, index=pd.period_range("2026Q3", "2028Q4", freq="Q"))
        res_full = score_register_against_vintage(
            reg, {e: fake for e in ("US", "GBR", "EA", "CAN", "AUS", "JPN")},
            vintage_label="self_test_complete_2028Q4", vintage_type="synthetic_self_test", release_date="2029-01-15",
        )
        assert res_full["n_scored"] == reg["n_records"] and res_full["n_pending_or_unavailable"] == 0
        uncond = [r for r in res_full["scored_records"] if str(r["forecast_type"]).upper() == "UNCONDITIONAL"]
        assert all(r["score_caveat"] is None for r in uncond), "Unconditional forecasts must NOT be flagged as conditional!"
        res_partial = score_register_against_vintage(
            reg, {"US": fake.loc[:"2027Q3"]},
            vintage_label="self_test_partial_2027Q3", vintage_type="synthetic_self_test", release_date="2027-11-15",
        )
        assert res_partial["n_scored"] > 0 and res_partial["n_pending_or_unavailable"] > 0
        print(
            f"[Prospective Scorer] SELF-TEST PASS: full={res_full['n_scored']}/84 scored; "
            f"partial_2027Q3={res_partial['n_scored']} scored, {res_partial['n_pending_or_unavailable']} pending."
        )
        return 0

    realised = {}
    file_hashes = {}
    incomplete_by_eco = {}
    if args.us_cpi:
        try:
            us_meta = load_us_cpi_monthly_vintage_with_meta(
                args.us_cpi,
                vintage_col=args.vintage_col,
                release_date=args.release_date,
            )
        except ValueError as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 3
        realised["US"] = us_meta["series"]
        incomplete_by_eco["US"] = us_meta["incomplete_elapsed_quarters"]
        file_hashes["us_cpi_sha256"] = hashlib.sha256(args.us_cpi.read_bytes()).hexdigest()
        file_hashes["us_cpi_path"] = str(args.us_cpi)
        file_hashes["us_cpi_selected_col"] = us_meta["selected_value_column"]
        file_hashes["us_cpi_max_obs_date"] = us_meta["max_observation_date"]
    if args.other_quarterly:
        realised.update(load_other_quarterly_vintage(args.other_quarterly))
        file_hashes["other_quarterly_sha256"] = hashlib.sha256(args.other_quarterly.read_bytes()).hexdigest()

    entry = score_register_against_vintage(
        reg,
        realised,
        vintage_label=args.vintage_label,
        vintage_type=args.vintage_type,
        release_date=args.release_date,
        incomplete_elapsed_quarters_by_economy=incomplete_by_eco,
    )
    entry["register_commit"] = ver["register_commit"]
    entry["register_git_blob"] = ver["git_blob_committed"]
    entry["register_sha256"] = ver["sha256"]
    entry["input_files"] = file_hashes

    if not args.dry_run:
        appended = append_to_ledger(args.ledger, entry)
        if appended:
            print(f"[Prospective Scorer] Appended ledger entry ({entry['n_scored']} scored, {entry['n_pending_or_unavailable']} pending) -> {args.ledger}")
        else:
            print(f"[Prospective Scorer] IDEMPOTENT SKIP: identical vintage already logged in {args.ledger}")
    else:
        print(f"[Prospective Scorer] DRY RUN: {entry['n_scored']} scored, {entry['n_pending_or_unavailable']} pending.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
