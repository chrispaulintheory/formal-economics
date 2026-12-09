"""Milestone 5 Automated Prospective Forecast Scoring Engine (§18).

Preserves the immutable Milestone 4 Prospective Forecast Register v1.0.0 (`0210958`,
`research/milestone-4/results/prospective_forecasts.json`, SHA-256 `f5913c51b958729f...`)
strictly untouched and verifies both git blob hash and SHA-256 before every scoring run.

Capabilities:
  - Preserves original forecast values, information sets, targets, horizons, and scoring rules.
  - Records official release dates, data vintages, and `vintage_type` (`first_release` vs `revised`).
  - Evaluates BOTH registered cumulative windows AND genuinely future (`>= 2027Q1`) sub-windows.
  - Compares every scored record against registered benchmarks (RW-AO, AR(4), SPF).
  - Explicitly logs pending / unavailable outcomes (`PENDING_FUTURE_RELEASE`) so nothing is hidden.
  - Appends immutable JSONL records to a historical evaluation ledger (never overwrites prior entries).
  - No background monitoring daemon is claimed; provides a reproducible CLI for manual or cron invocation.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import math
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

REG_REL_PATH = "research/milestone-4/results/prospective_forecasts.json"
REG_COMMIT = "0210958"
REGISTRATION_QUARTER = pd.Period("2026Q4", freq="Q")
FIRST_GENUINE_FUTURE_Q = pd.Period("2027Q1", freq="Q")


def verify_immutable_register(repo_root: Path) -> Dict[str, Any]:
    """Verify working-copy register is byte-identical to git commit `0210958`."""
    committed = subprocess.check_output(["git", "-C", str(repo_root), "show", f"{REG_COMMIT}:{REG_REL_PATH}"])
    working = (repo_root / REG_REL_PATH).read_bytes()
    blob_committed = subprocess.check_output(["git", "-C", str(repo_root), "rev-parse", f"{REG_COMMIT}:{REG_REL_PATH}"]).decode().strip()
    blob_working = subprocess.check_output(["git", "-C", str(repo_root), "hash-object", str(repo_root / REG_REL_PATH)]).decode().strip()
    sha_committed = hashlib.sha256(committed).hexdigest()
    sha_working = hashlib.sha256(working).hexdigest()
    ok = (committed == working) and (blob_committed == blob_working) and (sha_committed == sha_working)
    return {
        "integrity_ok": ok,
        "register_commit": REG_COMMIT,
        "git_blob_committed": blob_committed,
        "git_blob_working": blob_working,
        "sha256": sha_committed,
        "register": json.loads(committed),
    }


def load_us_cpi_monthly_vintage_with_meta(
    path: Path,
    vintage_col: Optional[str] = None,
    release_date: Optional[str] = None,
) -> Dict[str, Any]:
    """Build annualized quarterly log CPI inflation strictly from complete 3-month quarters.

    Supports both standard 2-column FRED CSVs and multi-column ALFRED vintage CSVs.
    Checks release_date vs. maximum observation date consistency when `release_date` is provided
    (YYYY-MM-DD), and explicitly identifies elapsed quarters with missing months (e.g., skipped BLS release).
    """
    raw = pd.read_csv(path)
    if raw.shape[1] < 2:
        raise ValueError(f"Expected at least 2 columns in CPI CSV {path}, got {raw.shape[1]}.")

    # Identify date column (standard FRED/ALFRED names or first column)
    date_candidates = [col for col in raw.columns if str(col).strip().lower() in ("observation_date", "date", "d")]
    date_col = date_candidates[0] if date_candidates else raw.columns[0]
    val_cols = [col for col in raw.columns if col != date_col]

    if vintage_col is not None:
        if vintage_col not in val_cols:
            raise ValueError(f"Requested vintage_col='{vintage_col}' not in columns {val_cols}.")
        chosen_col = vintage_col
    elif len(val_cols) == 1:
        chosen_col = val_cols[0]
    else:
        # Multi-column ALFRED vintage CSV: pick the latest vintage column <= release_date if column names embed YYYYMMDD,
        # otherwise use the rightmost value column (latest vintage in ALFRED export).
        chosen_col = val_cols[-1]
        if release_date and release_date != "unspecified":
            rel_digits = release_date.replace("-", "")
            dated_cols = []
            for col in val_cols:
                digits = "".join(ch for ch in str(col) if ch.isdigit())
                if len(digits) == 8 and digits <= rel_digits:
                    dated_cols.append((digits, col))
            if dated_cols:
                dated_cols.sort()
                chosen_col = dated_cols[-1][1]

    c = pd.DataFrame({
        "d": pd.to_datetime(raw[date_col], errors="coerce"),
        "v": pd.to_numeric(raw[chosen_col], errors="coerce"),
    }).dropna()
    if c.empty:
        raise ValueError(f"No valid (date, value) observations found in {path} (column '{chosen_col}').")

    max_obs_date = c["d"].max()
    if release_date and release_date != "unspecified":
        try:
            rel_ts = pd.Timestamp(release_date)
        except Exception as exc:
            raise ValueError(f"Invalid release_date '{release_date}'; expected YYYY-MM-DD.") from exc
        if max_obs_date > rel_ts:
            raise ValueError(
                f"Release-date consistency error: CSV '{path}' contains observation date "
                f"{max_obs_date.strftime('%Y-%m-%d')} which is AFTER stated release_date '{release_date}'."
            )

    s = pd.Series(c["v"].astype(float).values, index=c["d"]).sort_index()
    s = s[~s.index.duplicated(keep="last")]
    counts = s.resample("QE").count()
    max_q_with_data = counts[counts > 0].index.max() if (counts > 0).any() else None

    # Identify elapsed quarters that have 1 or 2 months (missing-month gap, e.g. skipped CPI release)
    incomplete_elapsed_quarters: List[str] = []
    if max_q_with_data is not None:
        for qe, cnt in counts.items():
            if 0 < int(cnt) < 3 and qe < max_q_with_data:
                incomplete_elapsed_quarters.append(str(qe.to_period("Q")))
            elif int(cnt) == 0 and qe < max_q_with_data and qe > counts[counts > 0].index.min():
                incomplete_elapsed_quarters.append(str(qe.to_period("Q")))

    q = s.resample("QE").mean()[counts == 3]
    q.index = q.index.to_period("Q")
    q = q.asfreq("Q")
    pi_q = 400.0 * np.log(q / q.shift(1))
    return {
        "series": pi_q,
        "selected_value_column": str(chosen_col),
        "n_columns_in_csv": int(raw.shape[1]),
        "max_observation_date": max_obs_date.strftime("%Y-%m-%d"),
        "incomplete_elapsed_quarters": sorted(set(incomplete_elapsed_quarters)),
    }


def load_us_cpi_monthly_vintage(
    path: Path,
    vintage_col: Optional[str] = None,
    release_date: Optional[str] = None,
) -> pd.Series:
    """Build annualized quarterly log CPI inflation strictly from complete 3-month quarters."""
    return load_us_cpi_monthly_vintage_with_meta(
        path, vintage_col=vintage_col, release_date=release_date
    )["series"]


def load_other_quarterly_vintage(path: Path) -> Dict[str, pd.Series]:
    d = pd.read_csv(path)
    out: Dict[str, pd.Series] = {}
    for eco, g in d.groupby("economy"):
        out[str(eco)] = pd.Series(g["pi_q"].astype(float).values, index=pd.PeriodIndex(g["quarter"], freq="Q"))
    return out


def gaussian_crps(y: float, mu: float, sd: float) -> float:
    s = max(float(sd), 1e-6)
    z = (y - mu) / s
    pdf = math.exp(-0.5 * z * z) / math.sqrt(2.0 * math.pi)
    cdf = 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))
    return float(s * (z * (2.0 * cdf - 1.0) + 2.0 * pdf - 1.0 / math.sqrt(math.pi)))


def score_register_against_vintage(
    register: Dict[str, Any],
    realised: Dict[str, pd.Series],
    vintage_label: str,
    vintage_type: str,
    release_date: str,
    incomplete_elapsed_quarters_by_economy: Optional[Dict[str, List[str]]] = None,
) -> Dict[str, Any]:
    """Score all 84 registered predictions, explicitly tracking completed vs pending outcomes."""
    assert vintage_type in ("first_release", "revised", "synthetic_self_test"), f"Invalid vintage_type: {vintage_type}"
    inc_map = {k: set(v) for k, v in (incomplete_elapsed_quarters_by_economy or {}).items()}
    scored_rows: List[Dict[str, Any]] = []
    pending_rows: List[Dict[str, Any]] = []

    for r in register["records"]:
        eco = r["economy"]
        origin = pd.Period(r["forecast_origin_quarter"], freq="Q")
        h = int(r["horizon_quarters"])
        window = [origin + k for k in range(1, h + 1)]
        future_subwindow = [q for q in window if q >= FIRST_GENUINE_FUTURE_Q]
        n_nowcast_q = sum(q <= REGISTRATION_QUARTER for q in window)

        s = realised.get(eco)
        if s is None:
            pending_rows.append({
                "economy": eco, "model_id": r["model_id"], "forecast_type": r["forecast_type"],
                "origin": str(origin), "h": h, "target_end_quarter": r["target_end_quarter"],
                "status": "PENDING_ECONOMY_DATA_NOT_SUPPLIED",
            })
            continue

        vals = [s.get(q, np.nan) for q in window]
        missing_qs = [str(q) for q, v in zip(window, vals) if not np.isfinite(v)]
        if missing_qs:
            eco_inc = inc_map.get(eco, set())
            # Also check if the missing quarter precedes the maximum observed quarter in `s`
            valid_qs = s.dropna().index
            max_valid_q = valid_qs.max() if len(valid_qs) > 0 else None
            has_missing_month_gap = any(
                (mq in eco_inc) or (max_valid_q is not None and pd.Period(mq, freq="Q") < max_valid_q)
                for mq in missing_qs
            )
            status = "PENDING_MISSING_MONTH_IN_QUARTER" if has_missing_month_gap else "PENDING_FUTURE_RELEASE"
            pending_rows.append({
                "economy": eco, "model_id": r["model_id"], "forecast_type": r["forecast_type"],
                "origin": str(origin), "h": h, "target_end_quarter": r["target_end_quarter"],
                "status": status,
                "missing_quarters": missing_qs,
                "scheduled_evaluation_date": r.get("scheduled_evaluation_date"),
            })
            continue

        y_cum = float(np.mean(vals))
        fut_vals = [float(s.get(q)) for q in future_subwindow] if future_subwindow else []
        y_future_sub = float(np.mean(fut_vals)) if fut_vals else None

        mu = float(r["point_cum_infl_pct"])
        sd = max(float(r["std_cum_infl_pct"]), 1e-6)
        z = (y_cum - mu) / sd
        pit = 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))
        log_score = -0.5 * math.log(2.0 * math.pi * sd * sd) - 0.5 * z * z
        crps = gaussian_crps(y_cum, mu, sd)

        # Unscoreable conditional scenario guard (case-insensitive check fixes M5-R11!)
        is_unconditional = str(r["forecast_type"]).strip().lower() == "unconditional"
        score_caveat = None if is_unconditional else "HYPOTHETICAL_CONDITIONAL_SCENARIO_NOT_EX_ANTE_SCOREABLE"

        scored_rows.append({
            "economy": eco,
            "model_id": r["model_id"],
            "forecast_type": r["forecast_type"],
            "origin": str(origin),
            "h": h,
            "target_end_quarter": r["target_end_quarter"],
            "registered_timing_label": r["epistemic_timing"],
            "n_nowcast_quarters_in_window": int(n_nowcast_q),
            "n_genuinely_future_quarters": int(len(future_subwindow)),
            "realised_cum_full_window": round(y_cum, 4),
            "realised_cum_future_subwindow_ge_2027Q1": round(y_future_sub, 4) if y_future_sub is not None else None,
            "point_registered": mu,
            "std_registered": round(sd, 4),
            "error": round(y_cum - mu, 4),
            "abs_error": round(abs(y_cum - mu), 4),
            "sq_error": round((y_cum - mu) ** 2, 4),
            "in_pi80": bool(r["pi80_lo_pct"] <= y_cum <= r["pi80_hi_pct"]),
            "in_pi95": bool(r["pi95_lo_pct"] <= y_cum <= r["pi95_hi_pct"]),
            "pit_gauss": round(pit, 4),
            "crps_gauss": round(crps, 4),
            "log_score_gauss": round(log_score, 4),
            "bench_rw_ao_abs_err": None if r.get("benchmark_rw_ao_pct") is None else round(abs(y_cum - float(r["benchmark_rw_ao_pct"])), 4),
            "bench_ar4_abs_err": None if r.get("benchmark_ar4_pct") is None else round(abs(y_cum - float(r["benchmark_ar4_pct"])), 4),
            "bench_spf_abs_err": None if r.get("benchmark_spf_2026Q4_pct") is None else round(abs(y_cum - float(r["benchmark_spf_2026Q4_pct"])), 4),
            "score_caveat": score_caveat,
        })

    # Aggregate summary across scored unconditional groups
    summary: Dict[str, Any] = {}
    if scored_rows:
        sdf = pd.DataFrame(scored_rows)
        for (eco, ftype, h), g in sdf.groupby(["economy", "forecast_type", "h"]):
            summary[f"{eco}|{ftype}|h{h}"] = {
                "n_models": int(len(g)),
                "realised_cum": float(g["realised_cum_full_window"].iloc[0]),
                "best_model": str(g.loc[g["abs_error"].idxmin(), "model_id"]),
                "mean_abs_error": round(float(g["abs_error"].mean()), 4),
                "mean_crps": round(float(g["crps_gauss"].mean()), 4),
                "pi80_coverage": round(float(g["in_pi80"].mean()), 4),
                "pi95_coverage": round(float(g["in_pi95"].mean()), 4),
                "rw_ao_abs_err": None if g["bench_rw_ao_abs_err"].isna().all() else float(g["bench_rw_ao_abs_err"].iloc[0]),
                "ar4_abs_err": None if g["bench_ar4_abs_err"].isna().all() else float(g["bench_ar4_abs_err"].iloc[0]),
                "spf_abs_err": None if g["bench_spf_abs_err"].isna().all() else float(g["bench_spf_abs_err"].iloc[0]),
            }

    return {
        "scored_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "vintage_label": vintage_label,
        "vintage_type": vintage_type,
        "official_release_date": release_date,
        "n_total_registered": int(register["n_records"]),
        "n_scored": int(len(scored_rows)),
        "n_pending_or_unavailable": int(len(pending_rows)),
        "summary_by_group": summary,
        "scored_records": scored_rows,
        "pending_records": pending_rows,
    }


def _ledger_entry_key(entry: Dict[str, Any]) -> str:
    """Deterministic idempotency key for a scored vintage ledger entry."""
    input_files = entry.get("input_files") or {}
    key_obj = {
        "vintage_label": entry.get("vintage_label"),
        "vintage_type": entry.get("vintage_type"),
        "official_release_date": entry.get("official_release_date"),
        "us_cpi_sha256": input_files.get("us_cpi_sha256"),
        "other_quarterly_sha256": input_files.get("other_quarterly_sha256"),
        "register_sha256": entry.get("register_sha256"),
    }
    return hashlib.sha256(json.dumps(key_obj, sort_keys=True).encode("utf-8")).hexdigest()


def append_to_ledger(ledger_path: Path, entry: Dict[str, Any], allow_duplicate: bool = False) -> bool:
    """Idempotent append-only historical evaluation log (never overwrites prior entries).

    Returns True if a new entry was appended, or False if an identical vintage entry already exists.
    """
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    new_key = _ledger_entry_key(entry)
    entry["idempotency_key"] = new_key

    if not allow_duplicate and ledger_path.exists():
        with open(ledger_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    existing = json.loads(line)
                except json.JSONDecodeError:
                    continue
                existing_key = existing.get("idempotency_key") or _ledger_entry_key(existing)
                if existing_key == new_key:
                    return False

    with open(ledger_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")
    return True
