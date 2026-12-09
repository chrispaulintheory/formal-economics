"""Regression tests for all 5 operational defects found in PROSPECTIVE_FORECAST_SCORER_AUDIT.md (M5-R11)."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[3]
M5_DIR = ROOT / "research" / "milestone-5"
sys.path.insert(0, str(M5_DIR / "src"))

from m5.prospective.scorer import (
    append_to_ledger,
    load_us_cpi_monthly_vintage_with_meta,
    score_register_against_vintage,
    verify_immutable_register,
)


def _write_monthly_cpi(path: Path, end: str = "2028-12-01", drop_months: tuple[str, ...] = ()) -> None:
    dates = pd.date_range("2026-01-01", end, freq="MS")
    rows = []
    val = 310.0
    for d in dates:
        ds = d.strftime("%Y-%m-%d")
        val *= 1.002
        if ds in drop_months:
            continue
        rows.append({"observation_date": ds, "CPIAUCSL": round(val, 3)})
    pd.DataFrame(rows).to_csv(path, index=False)


def test_unconditional_caveat_label_fixed():
    ver = verify_immutable_register(ROOT)
    assert ver["integrity_ok"] is True
    reg = ver["register"]
    fake = pd.Series(2.5, index=pd.period_range("2026Q3", "2028Q4", freq="Q"))
    res = score_register_against_vintage(
        reg, {"US": fake}, vintage_label="test_caveat", vintage_type="synthetic_self_test", release_date="2029-01-15"
    )
    uncond = [r for r in res["scored_records"] if r["forecast_type"] == "UNCONDITIONAL"]
    cond = [r for r in res["scored_records"] if r["forecast_type"] != "UNCONDITIONAL"]
    assert len(uncond) == 48
    assert all(r["score_caveat"] is None for r in uncond)
    assert len(cond) == 6
    assert all(r["score_caveat"] == "HYPOTHETICAL_CONDITIONAL_SCENARIO_NOT_EX_ANTE_SCOREABLE" for r in cond)


def test_ledger_append_idempotence(tmp_path: Path):
    cpi_csv = tmp_path / "cpi.csv"
    ledger = tmp_path / "ledger.jsonl"
    _write_monthly_cpi(cpi_csv, end="2027-03-01")
    cmd = [
        sys.executable,
        str(M5_DIR / "scripts" / "score_prospective_cli.py"),
        "--us-cpi", str(cpi_csv),
        "--vintage-label", "US_2027Q1_first",
        "--vintage-type", "first_release",
        "--release-date", "2027-04-15",
        "--ledger", str(ledger),
    ]
    r1 = subprocess.run(cmd, capture_output=True, text=True, check=True)
    r2 = subprocess.run(cmd, capture_output=True, text=True, check=True)
    assert "Appended ledger entry" in r1.stdout
    assert "IDEMPOTENT SKIP" in r2.stdout
    lines = [ln for ln in ledger.read_text().splitlines() if ln.strip()]
    assert len(lines) == 1


def test_alfred_multi_vintage_csv_supported(tmp_path: Path):
    alfred_csv = tmp_path / "alfred_multi.csv"
    dates = pd.date_range("2026-01-01", "2027-06-01", freq="MS")
    df = pd.DataFrame({
        "observation_date": [d.strftime("%Y-%m-%d") for d in dates],
        "CPIAUCSL_20270415": [310.0 + 0.5 * i if d <= pd.Timestamp("2027-03-01") else float("nan") for i, d in enumerate(dates)],
        "CPIAUCSL_20270715": [310.0 + 0.6 * i for i, d in enumerate(dates)],
    })
    df.to_csv(alfred_csv, index=False)
    meta = load_us_cpi_monthly_vintage_with_meta(alfred_csv, release_date="2027-04-15")
    assert meta["selected_value_column"] == "CPIAUCSL_20270415"
    assert meta["max_observation_date"] == "2027-03-01"
    assert pd.Period("2027Q1", freq="Q") in meta["series"].dropna().index


def test_release_date_consistency_rejects_future_data(tmp_path: Path):
    cpi_csv = tmp_path / "future_leaked.csv"
    _write_monthly_cpi(cpi_csv, end="2028-12-01")
    with pytest.raises(ValueError, match="Release-date consistency error"):
        load_us_cpi_monthly_vintage_with_meta(cpi_csv, release_date="2027-01-15")

    cmd = [
        sys.executable,
        str(M5_DIR / "scripts" / "score_prospective_cli.py"),
        "--us-cpi", str(cpi_csv),
        "--vintage-label", "bad_date",
        "--vintage-type", "first_release",
        "--release-date", "2027-01-15",
        "--dry-run",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    assert proc.returncode == 3
    assert "Release-date consistency error" in proc.stderr


def test_missing_month_gets_distinct_pending_status(tmp_path: Path):
    cpi_csv = tmp_path / "missing_feb2027.csv"
    _write_monthly_cpi(cpi_csv, end="2027-12-01", drop_months=("2027-02-01",))
    meta = load_us_cpi_monthly_vintage_with_meta(cpi_csv, release_date="2028-01-15")
    assert "2027Q1" in meta["incomplete_elapsed_quarters"]
    reg = verify_immutable_register(ROOT)["register"]
    res = score_register_against_vintage(
        reg,
        {"US": meta["series"]},
        vintage_label="missing_feb",
        vintage_type="first_release",
        release_date="2028-01-15",
        incomplete_elapsed_quarters_by_economy={"US": meta["incomplete_elapsed_quarters"]},
    )
    statuses = {r["status"] for r in res["pending_records"]}
    assert "PENDING_MISSING_MONTH_IN_QUARTER" in statuses
