"""Reproducible empirical data fetcher for Milestone 4.

Downloads (no API keys required):
  1. All US FRED series (catalog.US_FRED_SPECS)
  2. Real-time ALFRED quarterly vintages (2014Q1-2026Q3) for CPIAUCNS, PCEPI, PCEPILFE, UNRATE, GDPC1
  3. Philadelphia Fed Survey of Professional Forecasters (medianLevel.xlsx)
  4. BIS official SDMX v2 API: WS_LONG_CPI & WS_CBPOL for all 6 economies (US, GB, XM, CA, AU, JP)
  5. International FRED series (BIS debt/credit/NEER, IMF/OECD GDP, OECD unemployment, 10Y yields, wages)
  6. ECB official Data API: Euro Area harmonized unemployment rate (2000-2026)

Records SHA-256 hashes, UTC pull timestamp, and exact endpoints in data/data_manifest.json.
"""
from __future__ import annotations

import csv
import datetime as dt
import hashlib
import io
import json
import time
import urllib.request
from pathlib import Path
from typing import Dict, List

import pandas as pd

from .catalog import (
    ALFRED_REALTIME_SERIES,
    BIS_AREA_MAP,
    INTL_FRED_SERIES,
    US_FRED_SPECS,
)

UA = {"User-Agent": "Mozilla/5.0 (FormalEconomics-M4/1.0)"}

SPF_URL = (
    "https://www.philadelphiafed.org/-/media/FRBP/Assets/Surveys-And-Data/"
    "survey-of-professional-forecasters/historical-data/medianLevel.xlsx"
)
BIS_CPI_URL = (
    "https://stats.bis.org/api/v2/data/dataflow/BIS/WS_LONG_CPI/1.0/"
    "M.US+GB+XM+CA+AU+JP.628?startPeriod=1993-01&format=csv"
)
BIS_CBPOL_URL = (
    "https://stats.bis.org/api/v2/data/dataflow/BIS/WS_CBPOL/1.0/"
    "M.US+GB+XM+CA+AU+JP?startPeriod=1993-01&format=csv"
)
ECB_EA_UNEMP_URL = (
    "https://data-api.ecb.europa.eu/service/data/LFSI/"
    "M.I9.S.UNEHRT.TOTAL0.15_74.T?startPeriod=1999-01&format=csvdata"
)
EUROSTAT_EA_UNEMP_URL = (
    "https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/une_rt_m/"
    "M.SA.TOTAL.PC_ACT.T.EA19?startPeriod=1999-01&format=SDMX-CSV"
)


def _get_bytes(url: str, timeout: int = 45, retries: int = 5) -> bytes:
    last_err = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception as e:
            last_err = e
            time.sleep(2.0 * (2 ** attempt))
    raise RuntimeError(f"Failed to fetch {url}: {last_err}")


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _alfred_vintage_dates() -> List[str]:
    """Quarter-end + 45d (mid-quarter release snapshot, e.g., May 15 for Q1, Aug 15 for Q2,
    Nov 15 for Q3, Feb 15 for Q4) from 2014Q1 through 2026Q3, matching SPF release timing!"""
    dates = []
    # Map (year, quarter) -> mid-next-quarter vintage date (approx when SPF + advance GDP + CPI are released)
    for y in range(2014, 2027):
        for m, d in ((2, 18), (5, 18), (8, 18), (11, 18)):
            vd = dt.date(y, m, d)
            if vd <= dt.date(2026, 12, 8):
                dates.append(vd.isoformat())
    return dates


def fetch_all(data_dir: Path, include_intl: bool = True, include_alfred: bool = True, force: bool = False) -> dict:
    raw_dir = data_dir / "raw"
    fred_dir = raw_dir / "fred"
    alfred_dir = raw_dir / "alfred"
    raw_dir.mkdir(parents=True, exist_ok=True)
    fred_dir.mkdir(parents=True, exist_ok=True)
    alfred_dir.mkdir(parents=True, exist_ok=True)

    manifest: Dict[str, dict] = {
        "fetched_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "files": {},
    }

    # 1. Collect unique FRED series IDs (US + international)
    fred_ids = sorted({s.series_id for s in US_FRED_SPECS})
    if include_intl:
        for cmap in INTL_FRED_SERIES.values():
            fred_ids.extend(cmap.values())
        fred_ids = sorted(set(fred_ids))

    print(f"[fetch] Ensuring {len(fred_ids)} FRED series...")
    for sid in fred_ids:
        url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}"
        out = fred_dir / f"{sid}.csv"
        if out.exists() and not force and out.stat().st_size > 20:
            data = out.read_bytes()
        else:
            data = _get_bytes(url)
            out.write_bytes(data)
        lines = data.decode("utf-8", errors="replace").strip().splitlines()
        manifest["files"][f"raw/fred/{sid}.csv"] = {
            "source": "FRED",
            "series_id": sid,
            "url": url,
            "sha256": _sha256(data),
            "bytes": len(data),
            "rows": max(0, len(lines) - 1),
            "first_obs": lines[1].split(",")[0] if len(lines) > 1 else None,
            "last_obs": lines[-1].split(",")[0] if len(lines) > 1 else None,
        }

    # 2. Download latest Philadelphia Fed SPF Excel
    spf_path = raw_dir / "spf_medianLevel.xlsx"
    if spf_path.exists() and not force and spf_path.stat().st_size > 10000:
        spf_bytes = spf_path.read_bytes()
    else:
        print("[fetch] Downloading Philadelphia Fed SPF medianLevel.xlsx...")
        spf_bytes = _get_bytes(SPF_URL)
        spf_path.write_bytes(spf_bytes)
    manifest["files"]["raw/spf_medianLevel.xlsx"] = {
        "source": "Philadelphia Fed SPF",
        "url": SPF_URL,
        "sha256": _sha256(spf_bytes),
        "bytes": len(spf_bytes),
    }

    # 3. Download BIS official CPI & Central Bank Policy Rates + ECB/Eurostat Euro Area Unemployment
    if include_intl:
        for fname, src, url in [
            ("bis_long_cpi.csv", "BIS WS_LONG_CPI", BIS_CPI_URL),
            ("bis_cbpol.csv", "BIS WS_CBPOL", BIS_CBPOL_URL),
        ]:
            p = raw_dir / fname
            if p.exists() and not force and p.stat().st_size > 1000:
                b = p.read_bytes()
            else:
                print(f"[fetch] Downloading {src}...")
                b = _get_bytes(url, timeout=60)
                p.write_bytes(b)
            manifest["files"][f"raw/{fname}"] = {
                "source": src,
                "url": url,
                "sha256": _sha256(b),
                "bytes": len(b),
            }

        # Euro Area unemployment: try ECB LFSI first, fall back to Eurostat SDMX-CSV if ECB returns 503
        ea_p = raw_dir / "ecb_ea_unemp.csv"
        ea_src, ea_url = "ECB LFSI", ECB_EA_UNEMP_URL
        if ea_p.exists() and not force and ea_p.stat().st_size > 1000:
            b = ea_p.read_bytes()
        else:
            try:
                print("[fetch] Downloading ECB LFSI...")
                b = _get_bytes(ECB_EA_UNEMP_URL, timeout=60, retries=3)
            except Exception as e:
                print(f"[fetch] ECB LFSI unavailable ({e}); falling back to Eurostat SDMX-CSV...")
                ea_src, ea_url = "Eurostat une_rt_m (EA19)", EUROSTAT_EA_UNEMP_URL
                b = _get_bytes(EUROSTAT_EA_UNEMP_URL, timeout=60, retries=4)
            ea_p.write_bytes(b)
        manifest["files"]["raw/ecb_ea_unemp.csv"] = {
            "source": ea_src,
            "url": ea_url,
            "sha256": _sha256(b),
            "bytes": len(b),
        }

    # 4. Download real-time quarterly ALFRED vintages for US pseudo-real-time evaluation
    if include_alfred:
        vds = _alfred_vintage_dates()
        print(f"[fetch] Downloading ALFRED real-time vintages ({len(vds)} quarterly snapshots) for {ALFRED_REALTIME_SERIES}...")
        for sid in ALFRED_REALTIME_SERIES:
            cols: Dict[str, Dict[str, str]] = {}
            for i in range(0, len(vds), 10):
                chunk = vds[i : i + 10]
                url = (
                    "https://alfred.stlouisfed.org/graph/alfredgraph.csv?id="
                    + ",".join([sid] * len(chunk))
                    + "&vintage_date="
                    + ",".join(chunk)
                )
                txt = _get_bytes(url, timeout=60).decode("utf-8", errors="replace")
                rows = list(csv.reader(io.StringIO(txt)))
                head = rows[0]
                for j, h in enumerate(head[1:], 1):
                    vd_raw = h.split("_")[-1]
                    vd = f"{vd_raw[:4]}-{vd_raw[4:6]}-{vd_raw[6:]}"
                    cols[vd] = {
                        r[0]: r[j]
                        for r in rows[1:]
                        if len(r) > j and r[j] not in ("", ".") and r[0] >= "1993-01-01"
                    }
            all_dates = sorted({d for c in cols.values() for d in c})
            vlist = sorted(cols)
            out_path = alfred_dir / f"{sid}_vintages.csv"
            with open(out_path, "w", newline="") as f:
                w = csv.writer(f)
                w.writerow(["observation_date"] + vlist)
                for d in all_dates:
                    w.writerow([d] + [cols[v].get(d, "") for v in vlist])
            raw_b = out_path.read_bytes()
            manifest["files"][f"raw/alfred/{sid}_vintages.csv"] = {
                "source": "ALFRED",
                "series_id": sid,
                "n_vintages": len(vlist),
                "first_vintage": vlist[0] if vlist else None,
                "last_vintage": vlist[-1] if vlist else None,
                "sha256": _sha256(raw_b),
                "bytes": len(raw_b),
            }

    manifest_path = data_dir / "data_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2))
    print(f"[fetch] Done. Wrote manifest to {manifest_path} ({len(manifest['files'])} files).")
    return manifest
