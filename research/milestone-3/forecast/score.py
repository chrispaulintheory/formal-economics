"""Score the pre-registered forecasts (PREREGISTRATION.md, committed in d23ae65 before data).

Usage (from research/milestone-3/forecast):  python3 -I score.py
Reads data/ (fetch_data.py output) and writes results.json and results.md.
Every number in EMPIRICAL_FORECAST_EVALUATION.md comes from results.json.
"""
import csv
import json
from pathlib import Path

import pandas as pd

D = Path(__file__).resolve().parent / "data"


def vintages(series):
    with open(D / f"{series}_vintages.csv") as f:
        rows = list(csv.reader(f))
    head = rows[0][1:]
    table = {r[0][:7]: {head[i]: float(v) for i, v in enumerate(r[1:]) if v} for r in rows[1:]}
    return head, table


def first_release(series):
    """month 'YYYY-MM' -> (first vintage date, value)."""
    _, t = vintages(series)
    return {m: min(vals.items()) for m, vals in t.items() if vals}


def vintage_at(series, date):
    """Index values in the last vintage on or before `date`."""
    head, t = vintages(series)
    v = max(h for h in head if h <= date)
    return {m: vals[v] for m, vals in t.items() if v in vals}


def latest(series):
    df = pd.read_csv(D / f"{series}_latest.csv")
    return {r[0][:7]: float(r[1]) for r in df.itertuples(index=False) if str(r[1]) not in (".", "nan")}


def shift(m, k):
    y, mo = int(m[:4]), int(m[5:7])
    n = y * 12 + mo - 1 + k
    return f"{n // 12:04d}-{n % 12 + 1:02d}"


def months(a, b):
    out, m = [], a
    while m <= b:
        out.append(m)
        m = shift(m, 1)
    return out


def yoy_first(series, m):
    """12-month rate (%) for month m from the vintage of m's FIRST release (same vintage for
    the base month, so the rate is internally consistent)."""
    vd, _ = first_release(series)[m]
    v = vintage_at(series, vd)
    return 100 * (v[m] / v[shift(m, -12)] - 1)


def yoy_latest(series, m):
    v = latest(series)
    return 100 * (v[m] / v[shift(m, -12)] - 1)


def unrate_first(m):
    return first_release("UNRATE")[m][1]


R = {}


def rec(key, **kw):
    R[key] = kw
    return kw


# ---------------- F1: not accelerating / gradually fall (Wray, 6 Dec 2022) ----------------
def f1(series, label, horizon_end, fall_month):
    x0 = yoy_first(series, "2022-10")
    path = {m: yoy_first(series, m) for m in months("2022-11", horizon_end)}
    not_acc = all(v <= x0 + 1e-9 for v in path.values())
    fall_v = yoy_first(series, fall_month)
    falls = fall_v < x0 and fall_v > 2.0
    rw_not_acc, rw_falls = True, False      # no-change forecast: never above x0, never falls
    return rec(label, series=series, x0=round(x0, 2), max_after=round(max(path.values()), 2),
               argmax=max(path, key=path.get), not_accelerating=not_acc,
               fall_month=fall_month, value_at_fall_month=round(fall_v, 2), gradually_fall=falls,
               RW_not_accelerating=rw_not_acc, RW_gradually_fall=rw_falls,
               latest_vintage_value_at_fall_month=round(yoy_latest(series, fall_month), 2))


f1("CPIAUCNS", "F1-a", "2023-12", "2023-10")
f1("CPILFENS", "F1-b", "2023-12", "2023-10")
f1("PCEPI", "F1-c", "2023-12", "2023-10")
f1("CPIAUCNS", "F1-d", "2023-06", "2023-04")

# ---------------- F2: takes time to reach 2% (PCE) ----------------------------------------
for lab, end in (("F2-a", "2023-12"), ("F2-b", "2023-06")):
    path = {m: yoy_first("PCEPI", m) for m in months("2022-12", end)}
    rec(lab, min_pce_yoy=round(min(path.values()), 2), argmin=min(path, key=path.get),
        passes=all(v > 2.0 for v in path.values()))

# ---------------- F3: stagflation ------------------------------------------------------------
u0 = unrate_first("2022-10")
u0_nov = unrate_first("2022-11")


def f3(label, rise, infl_series, infl_thr, end, base=u0):
    hits = []
    for m in months("2022-11", end):
        try:
            u = unrate_first(m)
            pi = yoy_first(infl_series, m)
        except KeyError:
            continue
        if u >= base + rise - 1e-9 and pi > infl_thr:
            hits.append((m, u, round(pi, 2)))
    umax_m = max(months("2022-11", end), key=lambda m: unrate_first(m))
    return rec(label, u0=base, rise_needed=rise, inflation=f"{infl_series} > {infl_thr}%",
               horizon_end=end, passes=bool(hits), first_hit=hits[0] if hits else None,
               max_unrate=unrate_first(umax_m), max_unrate_month=umax_m,
               RW_passes=False)  # no-change forecast never shows rising unemployment


f3("F3-a", 1.0, "CPILFENS", 3.0, "2024-12")
f3("F3-b", 0.5, "CPIAUCNS", 2.0, "2024-12")
f3("F3-c", 0.5, "CPIAUCNS", 2.0, "2023-12")
f3("F3-d", 1.0, "CPIAUCNS", 2.0, "2024-12")
f3("F3-b-robust-Nov-base", 0.5, "CPIAUCNS", 2.0, "2024-12", base=u0_nov)

# ---------------- F4: no entrenchment (Nersisyan and Wray, March 2022) -------------------------
cp = yoy_first("PCEPILFE", "2024-02")
rec("F4-a", core_pce_yoy_feb2024=round(cp, 2), passes=cp < 3.5)
t5 = pd.read_csv(D / "T5YIFR_latest.csv")
t5.columns = ["date", "v"]
t5 = t5[t5.v != "."]
t5["v"] = t5.v.astype(float)
t5["m"] = t5.date.str[:7]
mm = t5[(t5.m >= "2022-03") & (t5.m <= "2023-12")].groupby("m").v.mean()
rec("F4-b", max_monthly_5y5y=round(mm.max(), 2), argmax=mm.idxmax(), passes=bool(mm.max() <= 3.0))
cc = yoy_first("CPILFENS", "2024-02")
rec("F4-c", core_cpi_yoy_feb2024=round(cc, 2), passes=cc < 3.5)

# ---------------- F5: persistence (Cochrane, 29 Apr 2022) -------------------------------------
y0 = yoy_first("CPIAUCNS", "2022-03")
a = yoy_first("CPIAUCNS", "2023-03")
rec("F5-a", y0=round(y0, 2), cpi_yoy_mar2023=round(a, 2), passes=a > y0 / 2, RW_passes=True)
b = yoy_first("CPIAUCNS", "2023-09")
rec("F5-b", cpi_yoy_sep2023=round(b, 2), passes=b > 3.0, RW_passes=True)
c = yoy_first("PCEPILFE", "2023-03")
rec("F5-c", core_pce_yoy_mar2023=round(c, 2), passes=c > 4.0, RW_passes=yoy_first("PCEPILFE", "2022-03") > 4.0)

# ---------------- F6: proxy for MMT-18 -----------------------------------------------------------
path = {m: yoy_first("PCEPILFE", m) for m in months("2021-03", "2021-12")}
rec("F6-proxy", max_core_pce_yoy=round(max(path.values()), 2), argmax=max(path, key=path.get),
    passes=all(v <= 2.5 for v in path.values()))

# ---------------- SPF benchmark (survey before each forecast date) --------------------------
x = pd.ExcelFile(D / "spf_medianLevel.xlsx")


def spf(sheet, year, q):
    d = pd.read_excel(x, sheet)
    row = d[(d.YEAR == year) & (d.QUARTER == q)].iloc[0]
    return {c: float(row[c]) for c in d.columns if c not in ("YEAR", "QUARTER")}


s22q4_cpi = spf("CPI", 2022, 4)          # survey released mid-November 2022 (before 6 Dec 2022)
s22q4_u = spf("UNEMP", 2022, 4)
s22q1_cpi = spf("CPI", 2022, 1)          # survey released February 2022 (before March 2022 and April 2022)
s22q1_cpce = spf("COREPCE", 2022, 1)


def four_q(rates):
    g = 1.0
    for r in rates:
        g *= (1 + r / 100) ** 0.25
    return 100 * (g - 1)


# 2022Q4 survey: CPI2 = 2022Q4, CPI3..CPI6 = 2023Q1..Q4 (annualised q/q)
spf_cpi_2023q3_4q = four_q([s22q4_cpi["CPI2"], s22q4_cpi["CPI3"], s22q4_cpi["CPI4"], s22q4_cpi["CPI5"]])
rec("SPF-2022Q4", cpi_qq_path=[round(s22q4_cpi[k], 2) for k in ("CPI2", "CPI3", "CPI4", "CPI5", "CPI6")],
    implied_4q_cpi_to_2023Q3=round(spf_cpi_2023q3_4q, 2),
    unemp_path=[round(s22q4_u[k], 2) for k in ("UNEMP2", "UNEMP3", "UNEMP4", "UNEMP5", "UNEMP6")],
    note="SPF median, 2022Q4 survey. Predicts falling, non-accelerating CPI inflation above 2% and "
         "unemployment rising about 0.7 pp over 2023: the consensus already forecast F1, F2 and a "
         "mild version of F3.",
    predicts_F1=s22q4_cpi["CPI3"] < s22q4_cpi["CPI2"] and spf_cpi_2023q3_4q > 2,
    predicts_F3b_like=(s22q4_u["UNEMP6"] - s22q4_u["UNEMP2"]) >= 0.5)
spf_cpi_to_2023q1 = four_q([s22q1_cpi["CPI3"], s22q1_cpi["CPI4"], s22q1_cpi["CPI5"], s22q1_cpi["CPI6"]])
rec("SPF-2022Q1", cpi_qq_path=[round(s22q1_cpi[k], 2) for k in ("CPI2", "CPI3", "CPI4", "CPI5", "CPI6")],
    implied_4q_cpi_2022Q2_to_2023Q1=round(spf_cpi_to_2023q1, 2),
    core_pce_qq_path=[round(s22q1_cpce[k], 2) for k in ("COREPCE2", "COREPCE3", "COREPCE4", "COREPCE5", "COREPCE6")],
    F5a_threshold=round(y0 / 2, 2), SPF_passes_F5a=spf_cpi_to_2023q1 > y0 / 2,
    note="SPF median, 2022Q1 survey: CPI inflation back near 2.5-2.7% annualised within a year, i.e. "
         "little persistence; and no entrenchment (F4).")

(Path(__file__).resolve().parent / "results.json").write_text(json.dumps(R, indent=1, default=str))
lines = ["# Forecast scoring results (generated by score.py; do not edit)", ""]
for k, v in R.items():
    lines.append(f"- **{k}**: " + "; ".join(f"{a}={b}" for a, b in v.items()))
(Path(__file__).resolve().parent / "results.md").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
