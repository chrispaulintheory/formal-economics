"""Download real-time data for the pre-registered forecast scoring (see PREREGISTRATION.md).

Usage (from research/milestone-3/forecast):  python3 -I fetch_data.py
Writes data/<SERIES>_vintages.csv (one column per vintage date) and data/<SERIES>_latest.csv.
Vintages are sampled on days 1, 8, 15, 22 and 28 of every month from Dec 2020 to Mar 2025.
Each statistical series is released at most once a month, so this weekly sampling recovers the
exact first-release value of every observation. Source: ALFRED/FRED CSV endpoints, no API key.
"""
import csv
import datetime as dt
import io
import time
import urllib.request
from pathlib import Path

SERIES = ["CPIAUCNS", "CPILFENS", "PCEPI", "PCEPILFE", "UNRATE"]
DAILY = ["T5YIFR"]          # market series: not revised; latest vintage suffices
OUT = Path(__file__).resolve().parent / "data"
UA = {"User-Agent": "Mozilla/5.0 (research script)"}


def get(url: str) -> str:
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return r.read().decode()
        except Exception as e:           # network hiccup: back off and retry
            time.sleep(2 ** attempt)
            last = e
    raise last


def vintage_dates():
    d = []
    for y in range(2020, 2026):
        for m in range(1, 13):
            if (y, m) < (2020, 12) or (y, m) > (2025, 3):
                continue
            for day in (1, 8, 15, 22, 28):
                d.append(dt.date(y, m, day).isoformat())
    return d


def main():
    OUT.mkdir(exist_ok=True)
    vds = vintage_dates()
    for s in SERIES:
        cols = {}
        for i in range(0, len(vds), 40):
            chunk = vds[i:i + 40]
            url = ("https://alfred.stlouisfed.org/graph/alfredgraph.csv?id=" + ",".join([s] * len(chunk))
                   + "&vintage_date=" + ",".join(chunk))
            rows = list(csv.reader(io.StringIO(get(url))))
            head = rows[0]
            for j, h in enumerate(head[1:], 1):
                vd = h.split("_")[-1]
                vd = f"{vd[:4]}-{vd[4:6]}-{vd[6:]}"
                cols[vd] = {r[0]: r[j] for r in rows[1:] if len(r) > j and r[j] not in ("", ".")}
        dates = sorted({d for c in cols.values() for d in c if d >= "2019-01-01"})
        with open(OUT / f"{s}_vintages.csv", "w", newline="") as f:
            w = csv.writer(f)
            vlist = sorted(cols)
            w.writerow(["observation_date"] + vlist)
            for d in dates:
                w.writerow([d] + [cols[v].get(d, "") for v in vlist])
        print(s, len(cols), "vintages,", len(dates), "observations")
    for s in SERIES + DAILY:
        txt = get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={s}")
        (OUT / f"{s}_latest.csv").write_text(txt)
        print(s, "latest", txt.strip().splitlines()[-1])
    (OUT / "FETCHED_AT.txt").write_text(dt.datetime.now(dt.timezone.utc).isoformat() + "\n")


if __name__ == "__main__":
    main()
