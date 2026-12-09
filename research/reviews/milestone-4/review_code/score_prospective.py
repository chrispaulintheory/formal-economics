"""Independent, append-only scorer for the Milestone 4 prospective register (v1.0.0, commit 0210958).

Written by the independent reviewer. It never edits the register. It:
  1. verifies that the working-copy register is byte-identical to the blob committed in 0210958
     (git object hash and SHA-256), and refuses to score otherwise;
  2. builds realised quarterly annualised log q/q inflation from a user-supplied vintage file
     (US: a FRED/ALFRED monthly CPIAUCSL CSV; others: a quarterly CSV economy,quarter,pi_q);
  3. scores only records whose whole target window is complete in that vintage
     (window = origin+1 .. target_end_quarter, matching the engine's cumulative definition
     point_cum = mean of quarterly annualised inflation over the h quarters);
  4. reports error, |error|, 80%/95% interval hits, PIT under the registered Gaussian
     (mean=point_cum, sd=std_cum), Gaussian CRPS and log score, and splits every
     window into NOWCAST share (quarters <= 2026Q4, already under way at registration)
     versus genuinely future quarters;
  5. appends one JSON line per scoring run to a ledger, carrying the register hash, the
     vintage-file SHA-256 and the vintage label, so earlier scores are never overwritten.

Usage (repo root):
  research/milestone-4/.venv/bin/python -I research/reviews/milestone-4/review_code/score_prospective.py \
      --us-cpi path/to/CPIAUCSL_vintage.csv --vintage-label first_release_2027-10 \
      [--other-quarterly path/to/other.csv] [--ledger research/reviews/milestone-4/outputs/prospective_score_ledger.jsonl]

  --self-test   runs a synthetic check (fake realised path) without touching the ledger.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
REG_PATH = "research/milestone-4/results/prospective_forecasts.json"
REG_COMMIT = "0210958"
REGISTRATION_QUARTER = pd.Period("2026Q4", freq="Q")  # register generated 2026-12-09 UTC
DEFAULT_LEDGER = ROOT / "research/reviews/milestone-4/outputs/prospective_score_ledger.jsonl"


def verify_register() -> dict:
    committed = subprocess.check_output(["git", "-C", str(ROOT), "show", f"{REG_COMMIT}:{REG_PATH}"])
    work = (ROOT / REG_PATH).read_bytes()
    blob_committed = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", f"{REG_COMMIT}:{REG_PATH}"]).decode().strip()
    blob_work = subprocess.check_output(["git", "-C", str(ROOT), "hash-object", REG_PATH]).decode().strip()
    ok = committed == work and blob_committed == blob_work
    return {
        "ok": ok,
        "git_blob_committed": blob_committed,
        "git_blob_working": blob_work,
        "sha256": hashlib.sha256(committed).hexdigest(),
        "register": json.loads(committed),
    }


def us_quarterly_from_monthly(path: Path) -> pd.Series:
    c = pd.read_csv(path)
    c.columns = ["d", "v"]
    c = c[pd.to_numeric(c["v"], errors="coerce").notna()]
    s = pd.Series(c["v"].astype(float).values, index=pd.to_datetime(c["d"]))
    counts = s.resample("QE").count()
    q = s.resample("QE").mean()[counts == 3]  # only complete quarters
    q.index = q.index.to_period("Q")
    q = q.asfreq("Q")
    return 400.0 * np.log(q / q.shift(1))


def other_quarterly(path: Path) -> dict[str, pd.Series]:
    d = pd.read_csv(path)
    out = {}
    for eco, g in d.groupby("economy"):
        out[eco] = pd.Series(g["pi_q"].astype(float).values, index=pd.PeriodIndex(g["quarter"], freq="Q"))
    return out


def crps_gauss(y: float, mu: float, sd: float) -> float:
    z = (y - mu) / sd
    pdf = math.exp(-0.5 * z * z) / math.sqrt(2 * math.pi)
    cdf = 0.5 * (1 + math.erf(z / math.sqrt(2)))
    return sd * (z * (2 * cdf - 1) + 2 * pdf - 1 / math.sqrt(math.pi))


def score(register: dict, realised: dict[str, pd.Series]) -> list[dict]:
    rows = []
    for r in register["records"]:
        eco = r["economy"]
        if eco not in realised:
            continue
        o = pd.Period(r["forecast_origin_quarter"], freq="Q")
        h = int(r["horizon_quarters"])
        window = [o + k for k in range(1, h + 1)]
        s = realised[eco]
        vals = [s.get(q, np.nan) for q in window]
        if any(not np.isfinite(v) for v in vals):
            continue
        y = float(np.mean(vals))
        mu, sd = float(r["point_cum_infl_pct"]), max(float(r["std_cum_infl_pct"]), 1e-6)
        z = (y - mu) / sd
        nowcast_q = sum(q <= REGISTRATION_QUARTER for q in window)
        rows.append({
            "economy": eco,
            "model_id": r["model_id"],
            "forecast_type": r["forecast_type"],
            "origin": str(o),
            "h": h,
            "target_end_quarter": r["target_end_quarter"],
            "registered_timing_label": r["epistemic_timing"],
            "window_quarters_already_under_way_at_registration": int(nowcast_q),
            "realised_cum": round(y, 4),
            "point": mu,
            "error": round(y - mu, 4),
            "abs_error": round(abs(y - mu), 4),
            "in_pi80": bool(r["pi80_lo_pct"] <= y <= r["pi80_hi_pct"]),
            "in_pi95": bool(r["pi95_lo_pct"] <= y <= r["pi95_hi_pct"]),
            "pit_gauss": round(0.5 * (1 + math.erf(z / math.sqrt(2))), 4),
            "crps_gauss": round(crps_gauss(y, mu, sd), 4),
            "log_score_gauss": round(-0.5 * math.log(2 * math.pi * sd * sd) - 0.5 * z * z, 4),
            "bench_rw_ao_error": None if r.get("benchmark_rw_ao_pct") is None else round(y - r["benchmark_rw_ao_pct"], 4),
            "bench_ar4_error": None if r.get("benchmark_ar4_pct") is None else round(y - r["benchmark_ar4_pct"], 4),
            "bench_spf_error": None if r.get("benchmark_spf_2026Q4_pct") is None else round(y - r["benchmark_spf_2026Q4_pct"], 4),
        })
    return rows


def summarise(rows: list[dict]) -> dict:
    if not rows:
        return {}
    df = pd.DataFrame(rows)
    out = {}
    for (eco, ftype, h), g in df.groupby(["economy", "forecast_type", "h"]):
        out[f"{eco}|{ftype}|h{h}"] = {
            "n_models": int(len(g)),
            "realised": float(g["realised_cum"].iloc[0]),
            "best_model": g.loc[g["abs_error"].idxmin(), "model_id"],
            "spread_of_points": round(float(g["point"].max() - g["point"].min()), 4),
            "all_models_same_side": bool((np.sign(g["error"]) == np.sign(g["error"].iloc[0])).all()),
            "pi80_hits": int(g["in_pi80"].sum()),
            "rw_ao_abs_error": None if g["bench_rw_ao_error"].isna().all() else abs(float(g["bench_rw_ao_error"].iloc[0])),
            "spf_abs_error": None if g["bench_spf_error"].isna().all() else abs(float(g["bench_spf_error"].iloc[0])),
        }
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--us-cpi", type=Path)
    ap.add_argument("--other-quarterly", type=Path)
    ap.add_argument("--vintage-label", default="unlabelled")
    ap.add_argument("--ledger", type=Path, default=DEFAULT_LEDGER)
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()

    v = verify_register()
    print(f"register blob committed={v['git_blob_committed']} working={v['git_blob_working']} sha256={v['sha256'][:16]} ok={v['ok']}")
    if not v["ok"]:
        print("REFUSING TO SCORE: working-copy register differs from the registered blob.", file=sys.stderr)
        return 2
    reg = v["register"]

    if a.self_test:
        fake = pd.Series(2.5, index=pd.period_range("2026Q3", "2028Q4", freq="Q"))
        rows = score(reg, {e: fake for e in ("US", "GBR", "EA", "CAN", "AUS", "JPN")})
        assert len(rows) == reg["n_records"], (len(rows), reg["n_records"])
        assert all(abs(r["realised_cum"] - 2.5) < 1e-12 for r in rows)
        partial = fake.loc[:"2027Q2"]
        rows_p = score(reg, {"US": partial})
        assert all(pd.Period(r["target_end_quarter"], freq="Q") <= pd.Period("2027Q2", freq="Q") for r in rows_p)
        print(f"self-test ok: {len(rows)} records scorable on a complete fake path; {len(rows_p)} US records on a path ending 2027Q2")
        return 0

    realised: dict[str, pd.Series] = {}
    hashes = {}
    if a.us_cpi:
        realised["US"] = us_quarterly_from_monthly(a.us_cpi)
        hashes["us_cpi_sha256"] = hashlib.sha256(a.us_cpi.read_bytes()).hexdigest()
    if a.other_quarterly:
        realised.update(other_quarterly(a.other_quarterly))
        hashes["other_sha256"] = hashlib.sha256(a.other_quarterly.read_bytes()).hexdigest()
    rows = score(reg, realised)
    entry = {
        "scored_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "vintage_label": a.vintage_label,
        "register_git_blob": v["git_blob_committed"],
        "register_sha256": v["sha256"],
        **hashes,
        "n_scored": len(rows),
        "summary": summarise(rows),
        "records": rows,
    }
    a.ledger.parent.mkdir(parents=True, exist_ok=True)
    with open(a.ledger, "a") as f:
        f.write(json.dumps(entry) + "\n")
    print(f"scored {len(rows)} records; appended to {a.ledger}")
    for k, s in entry["summary"].items():
        print(k, s)
    return 0


if __name__ == "__main__":
    sys.exit(main())
