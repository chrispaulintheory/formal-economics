"""Fetch additional public official FRED series for Milestone 5 Empirical Measurement Repairs (§13)
and Real-World Causal Identification Case Study (§16).

NEVER modifies research/milestone-4/data/. Saves strictly into research/milestone-5/data/raw/fred/
and records SHA-256 hashes, UTC pull timestamp, and exact URLs in data/m5_data_manifest.json.

Series fetched (all official public FRED endpoints, no API key required):
  US Fiscal Measurement Repairs (§13):
    - FYGFDPUN: Federal Debt Held by the Public (Treasury/OMB, Millions $, Quarterly)
    - GCE: Government Consumption Expenditures and Gross Investment (BEA NIPA, Billions $, Quarterly)
    - W019RCQ027SBEA: Federal Government Current Expenditures: Consumption Expenditures (BEA)
    - A084RC1Q027SBEA: Federal Social Benefits / Transfers to Persons (BEA, mirrored from M4 or fresh)
  Real-World Oil-Supply Causal Identification Case Study (§16):
    - IGREA: Index of Global Real Economic Activity (Kilian 2009 / Dallas Fed, Monthly)
    - INDPRO: Industrial Production: Total Index (Board of Governors, Monthly — negative-control activity outcome)
    - PPIENG: Producer Price Index by Commodity: Fuels and Related Products and Power (BLS, Monthly)
    - DCOILWTICO: Crude Oil Prices: West Texas Intermediate (EIA, Daily/Monthly)
    - MCOILWTICO: Crude Oil Prices: West Texas Intermediate - Cushing, OK (EIA, Monthly)
    - PCEPI, PCEPILFE, CPIAUCSL, CPILFESL, MICH, FEDFUNDS, GS10, TCU, UNRATE, GDP, GDPC1, MCOILBRENTEU
  Cross-country direct fiscal availability probe (OECD/IMF general government net lending/borrowing on FRED):
    - GGGNLBUSA188N / GBR / CAN / AUS / JPN (IMF WEO annual/quarterly check — documented honestly!)
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import time
import urllib.request
from pathlib import Path
from typing import Dict, List

M5_DIR = Path(__file__).resolve().parents[1]
RAW_FRED = M5_DIR / "data" / "raw" / "fred"
UA = {"User-Agent": "Mozilla/5.0 (FormalEconomics-M5/1.0)"}

REQUIRED_FRED_IDS: List[str] = [
    # New M5 US Fiscal Measurement Repair series
    "FYGFDPUN",          # Debt held by the public (replaces gross GFDEGDQ188S!)
    "GCE",               # Government consumption expenditures & gross investment
    "W019RCQ027SBEA",    # Federal consumption expenditures (non-transfer purchases)
    # New M5 Real-World Causal Case Study (External Energy-Supply Shock LP-IV) series
    "IGREA",             # Kilian Index of Global Real Economic Activity (Dallas Fed)
    "INDPRO",            # US Industrial Production (stagflationary negative control vs global demand!)
    "PPIENG",            # PPI Energy / Fuels (intermediate pass-through mediator)
    "MCOILWTICO",        # WTI Crude Oil Monthly (robustness vs Brent)
]

OPTIONAL_INTL_FISCAL_PROBES: Dict[str, str] = {
    # Probe official OECD/IMF general government primary/net balance series on FRED (annual/quarterly)
    "US_GG_NLB_IMF": "GGXONLB_G01_GDP_PT",
    "GBR_GG_NLB_OECD": "GBRGGNLB",
    "CAN_GG_NLB_OECD": "CANGGNLB",
    "AUS_GG_NLB_OECD": "AUSGGNLB",
    "JPN_GG_NLB_OECD": "JPNGGNLB",
    # Quarterly Eurostat / OECD direct government net lending/borrowing if hosted on FRED
    "US_FED_SURPLUS_NIPA": "M318501Q027NBEA",
    "US_GG_NET_LEND": "AD01RC1Q027SBEA",
}


def _fetch_fred(sid: str, timeout: int = 30, retries: int = 3) -> bytes:
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}"
    last = None
    for att in range(retries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception as exc:
            last = exc
            time.sleep(1.5 * (att + 1))
    raise RuntimeError(f"FRED fetch failed for {sid}: {last}")


def main() -> None:
    RAW_FRED.mkdir(parents=True, exist_ok=True)
    manifest: Dict[str, dict] = {
        "fetched_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "required_series": {},
        "cross_country_fiscal_probes": {},
    }

    for sid in REQUIRED_FRED_IDS:
        out = RAW_FRED / f"{sid}.csv"
        url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}"
        if out.exists() and out.stat().st_size > 100:
            data = out.read_bytes()
        else:
            print(f"[M5 fetch] Downloading required FRED series {sid}...")
            data = _fetch_fred(sid)
            out.write_bytes(data)
        lines = data.decode("utf-8", errors="replace").strip().splitlines()
        manifest["required_series"][sid] = {
            "url": url,
            "sha256": hashlib.sha256(data).hexdigest(),
            "rows": max(0, len(lines) - 1),
            "first_obs": lines[1].split(",")[0] if len(lines) > 1 else None,
            "last_obs": lines[-1].split(",")[0] if len(lines) > 1 else None,
        }
        print(f"  OK {sid}: {manifest['required_series'][sid]['rows']} rows ({manifest['required_series'][sid]['first_obs']} .. {manifest['required_series'][sid]['last_obs']})")

    # Probe international direct fiscal series honestly
    for label, sid in OPTIONAL_INTL_FISCAL_PROBES.items():
        try:
            data = _fetch_fred(sid, timeout=15, retries=1)
            lines = data.decode("utf-8", errors="replace").strip().splitlines()
            if len(lines) > 5 and "," in lines[0]:
                out = RAW_FRED / f"{sid}.csv"
                out.write_bytes(data)
                manifest["cross_country_fiscal_probes"][label] = {
                    "series_id": sid, "available": True, "rows": len(lines) - 1,
                    "first_obs": lines[1].split(",")[0], "last_obs": lines[-1].split(",")[0],
                    "sha256": hashlib.sha256(data).hexdigest(),
                }
                print(f"  PROBE OK {label} ({sid}): {len(lines)-1} rows")
            else:
                manifest["cross_country_fiscal_probes"][label] = {"series_id": sid, "available": False}
        except Exception as exc:
            manifest["cross_country_fiscal_probes"][label] = {"series_id": sid, "available": False, "error": str(exc)[:120]}
            print(f"  PROBE UNAVAILABLE {label} ({sid})")

    mp = M5_DIR / "data" / "m5_data_manifest.json"
    mp.write_text(json.dumps(manifest, indent=2))
    print(f"[M5 fetch] Wrote manifest -> {mp}")


if __name__ == "__main__":
    main()
