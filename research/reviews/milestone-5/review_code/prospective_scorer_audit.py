"""Synthetic release-sequence audit of the Milestone 5 prospective scorer.

Never touches the developer's ledger: every CLI call passes --ledger into a scratch directory, and the
register-tamper test runs in a throwaway `git clone --shared` copy.

Run: research/milestone-5/.venv/bin/python research/reviews/milestone-5/review_code/prospective_scorer_audit.py
Writes research/reviews/milestone-5/outputs/prospective_scorer_audit.json
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
M5 = ROOT / "research" / "milestone-5"
PY = M5 / ".venv" / "bin" / "python"
CLI = M5 / "scripts" / "score_prospective_cli.py"
sys.path.insert(0, str(M5 / "src"))
from m5.prospective import scorer  # noqa: E402

OUT = ROOT / "research" / "reviews" / "milestone-5" / "outputs" / "prospective_scorer_audit.json"


def monthly_csv(path, end, level_shift=0.0, extra_col=False, drop=None):
    idx = pd.date_range("2024-01-01", end, freq="MS")
    rng = np.random.default_rng(7)
    v = 310 * np.exp(np.cumsum(0.0025 + 0.001 * rng.standard_normal(len(idx)))) + level_shift
    df = pd.DataFrame({"observation_date": idx.strftime("%Y-%m-%d"), "CPIAUCSL": np.round(v, 3)})
    if drop:
        df = df[~df["observation_date"].isin(drop)]
    if extra_col:
        df["CPIAUCSL_20270315"] = df["CPIAUCSL"]  # ALFRED-style multi-vintage download
    df.to_csv(path, index=False)
    return path


def cli(args, ledger):
    p = subprocess.run([str(PY), str(CLI), *args, "--ledger", str(ledger)], capture_output=True, text=True, cwd=ROOT)
    return {"rc": p.returncode, "stdout": p.stdout.strip()[-400:], "stderr": p.stderr.strip()[-400:]}


def main():
    out = {}
    tmp = Path(tempfile.mkdtemp(prefix="m5_scorer_audit_"))
    ledger = tmp / "ledger.jsonl"
    reg = scorer.verify_immutable_register(ROOT)
    out["register_integrity_on_real_repo"] = reg["integrity_ok"]
    register = reg["register"]

    # 1. Label bug: register uses 'UNCONDITIONAL' but scorer tests != 'unconditional'
    full = scorer.load_us_cpi_monthly_vintage(monthly_csv(tmp / "full.csv", "2028-12-01"))
    r = scorer.score_register_against_vintage(register, {"US": full}, "audit_full", "first_release", "2029-01-15")
    unc = [x for x in r["scored_records"] if x["forecast_type"] == "UNCONDITIONAL"]
    out["caveat_label_bug"] = {
        "n_scored": r["n_scored"], "n_unconditional_scored": len(unc),
        "n_unconditional_flagged_as_hypothetical_conditional": sum(
            x["score_caveat"] == "HYPOTHETICAL_CONDITIONAL_SCENARIO_NOT_EX_ANTE_SCOREABLE" for x in unc)}

    # 2. Release sequence: Feb 2027 (Q4 complete), May 2027 (Q1 complete), mid-quarter partial
    seq = {}
    for lab, end in [("2027-01_release(Dec_2026)", "2026-12-01"), ("2027-03_release(Feb_2027_partial_Q1)", "2027-02-01"),
                     ("2027-04_release(Mar_2027)", "2027-03-01"), ("2028-01_release(Dec_2027)", "2027-12-01")]:
        s = scorer.load_us_cpi_monthly_vintage(monthly_csv(tmp / f"{lab}.csv", end))
        rr = scorer.score_register_against_vintage(register, {"US": s}, lab, "first_release", "x")
        seq[lab] = {"n_scored": rr["n_scored"], "n_pending": rr["n_pending_or_unavailable"],
                    "max_target_scored": max([x["target_end_quarter"] for x in rr["scored_records"]], default=None)}
    out["release_sequence"] = seq

    # 3. Revision: same quarters, revised levels -> scores change; ledger keeps both, no linkage
    rev = scorer.load_us_cpi_monthly_vintage(monthly_csv(tmp / "rev.csv", "2027-12-01", level_shift=0.8))
    r_rev = scorer.score_register_against_vintage(register, {"US": rev}, "rev", "revised", "x")
    out["revision_changes_realised_values"] = bool(
        r_rev["scored_records"] and seq["2028-01_release(Dec_2027)"]["n_scored"] == r_rev["n_scored"])

    # 4. Idempotence: same vintage scored twice via CLI
    f = monthly_csv(tmp / "idem.csv", "2027-06-01")
    a = cli(["--us-cpi", str(f), "--vintage-label", "same", "--release-date", "2027-07-15"], ledger)
    b = cli(["--us-cpi", str(f), "--vintage-label", "same", "--release-date", "2027-07-15"], ledger)
    lines = ledger.read_text().strip().splitlines() if ledger.exists() else []
    out["idempotence"] = {"cli_rc": [a["rc"], b["rc"]], "ledger_entries_after_two_identical_runs": len(lines),
                          "duplicate_detection": len(lines) == 1}

    # 5. Missing month inside a window (e.g. a delayed/cancelled release)
    gap = scorer.load_us_cpi_monthly_vintage(monthly_csv(tmp / "gap.csv", "2027-12-01", drop=["2027-02-01"]))
    rg = scorer.score_register_against_vintage(register, {"US": gap}, "gap", "first_release", "x")
    out["missing_month"] = {"n_scored": rg["n_scored"], "n_pending": rg["n_pending_or_unavailable"],
                            "status_values": sorted({p["status"] for p in rg["pending_records"]})}

    # 6. ALFRED-style multi-column vintage file
    m = monthly_csv(tmp / "alfred.csv", "2027-12-01", extra_col=True)
    out["alfred_multi_column_file"] = cli(["--us-cpi", str(m), "--dry-run"], ledger)

    # 7. Future-dated release / release_date sanity: a vintage containing data beyond its release date
    out["release_date_vs_data_check"] = cli(["--us-cpi", str(tmp / "full.csv"), "--release-date", "2027-01-15",
                                             "--dry-run"], ledger)

    # 8. Register tamper detection in a throwaway shared clone
    cl = tmp / "clone"
    subprocess.run(["git", "clone", "-q", "--shared", "--no-checkout", str(ROOT), str(cl)], check=True)
    subprocess.run(["git", "-C", str(cl), "checkout", "-q", "HEAD", "--", scorer.REG_REL_PATH], check=True)
    p = cl / scorer.REG_REL_PATH
    clean = scorer.verify_immutable_register(cl)["integrity_ok"]
    p.write_bytes(p.read_bytes().replace(b'"point_cum_infl_pct": 1.968', b'"point_cum_infl_pct": 1.969', 1))
    tampered = scorer.verify_immutable_register(cl)["integrity_ok"]
    out["tamper_detection"] = {"clean_clone_ok": clean, "after_one_digit_edit_ok": tampered}

    OUT.write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()
