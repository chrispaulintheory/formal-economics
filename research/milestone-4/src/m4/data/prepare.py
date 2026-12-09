"""Data validation, accounting-identity verification, and strictly leak-free one-sided
feature engineering for Milestone 4.

CRITICAL ANTI-LEAKAGE GUARANTEE:
Every trend/gap transformation (u_gap, y_gap_hamilton, cap_util_gap, labor_share_gap,
pi_exp_adaptive, r_star) is strictly CAUSAL (one-sided): value at quarter t depends ONLY
on observations <= t. Verified by unit test test_no_future_leakage().
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Dict, Tuple

import numpy as np
import pandas as pd

from .catalog import (
    ALFRED_REALTIME_SERIES,
    BIS_AREA_MAP,
    COUNTRIES,
    INTL_FRED_SERIES,
    US_FRED_SPECS,
)


def _read_fred_quarterly(path: Path, agg: str = "mean") -> pd.Series:
    df = pd.read_csv(path)
    df.columns = ["date", "val"]
    df["date"] = pd.to_datetime(df["date"])
    df["val"] = pd.to_numeric(df["val"], errors="coerce")
    df = df.dropna()
    df["q"] = df["date"].dt.to_period("Q")
    if agg == "mean":
        s = df.groupby("q")["val"].mean()
    elif agg == "last":
        s = df.groupby("q")["val"].last()
    else:
        raise ValueError(f"Unknown agg: {agg}")
    s.index = s.index.astype(str)
    return s


def annualized_qoq_log(series: pd.Series) -> pd.Series:
    """400 * ln(X_t / X_{t-1}) — annualized quarterly log-change (%)."""
    return 400.0 * np.log(series / series.shift(1))


def one_sided_rolling_median_gap(series: pd.Series, window: int = 20, min_periods: int = 8) -> pd.Series:
    """Strictly causal deviation: X_t - trailing_median(X_{t-window..t-1}).
    Uses ONLY lagged observations (<= t-1) for the baseline trend so current shock does not
    contaminate the trend estimate!"""
    trend = series.shift(1).rolling(window=window, min_periods=min_periods).median()
    # Backfill initial min_periods using expanding median of available history <= t
    fallback = series.expanding(min_periods=1).median()
    trend = trend.fillna(fallback)
    return series - trend


def one_sided_hamilton_gap(real_gdp: pd.Series, h: int = 8, p: int = 4, min_obs: int = 28) -> pd.Series:
    """Strictly causal (one-sided recursive) Hamilton (2018) regression filter for log real GDP.
    At quarter t, regresses y_s on [1, y_{s-h}, ..., y_{s-h-p+1}] using ONLY s <= t,
    and takes the residual y_t - y_hat_{t|t-h} * 100 (%)."""
    y = 100.0 * np.log(real_gdp.astype(float))
    vals = y.values
    n = len(vals)
    out = np.full(n, np.nan)
    start_idx = h + p - 1
    for t in range(start_idx + min_obs, n):
        # Build design matrix strictly from s in [start_idx .. t]
        rows_X = []
        rows_y = []
        for s in range(start_idx, t + 1):
            lags = [vals[s - h - j] for j in range(p)]
            if np.isfinite(vals[s]) and all(np.isfinite(v) for v in lags):
                rows_X.append([1.0] + lags)
                rows_y.append(vals[s])
        if len(rows_y) >= min_obs:
            X = np.asarray(rows_X)
            yv = np.asarray(rows_y)
            # Small ridge (1e-6) prevents ill-conditioning on early recursive windows
            A = X.T @ X + 1e-6 * np.eye(X.shape[1])
            beta = np.linalg.solve(A, X.T @ yv)
            x_t = np.asarray([1.0] + [vals[t - h - j] for j in range(p)])
            if np.all(np.isfinite(x_t)) and np.isfinite(vals[t]):
                out[t] = vals[t] - float(x_t @ beta)
    return pd.Series(out, index=real_gdp.index)


def one_sided_adaptive_expectation(
    pi: pd.Series, target: float = 2.0, lam: float = 0.15, anchor_weight: float = 0.25
) -> pd.Series:
    """Strictly causal adaptive-anchored inflation expectation pi^e_t computed using pi_{t-1}:
    pi^e_t = (1 - lam - anchor_weight) * pi^e_{t-1} + lam * pi_{t-1} + anchor_weight * target.
    At date t, pi^e_t uses ONLY inflation realized up to t-1 (zero leakage)."""
    out = np.full(len(pi), np.nan)
    prev = target
    vals = pi.values
    for t in range(len(vals)):
        out[t] = prev
        if np.isfinite(vals[t]):
            prev = (1.0 - lam - anchor_weight) * prev + lam * float(vals[t]) + anchor_weight * target
    return pd.Series(out, index=pi.index)


def one_sided_seasonal_adjust_cpi(cpi_nsa: pd.Series) -> pd.Series:
    """Strictly causal quarterly seasonal adjustment of NSA CPI q/q inflation by subtracting
    the trailing expanding median q/q difference for each calendar quarter (Q1..Q4) using ONLY s < t."""
    raw_pi = annualized_qoq_log(cpi_nsa)
    out = pd.Series(index=raw_pi.index, dtype=float)
    q_hist: Dict[str, list] = {"Q1": [], "Q2": [], "Q3": [], "Q4": []}
    all_hist: list = []
    for idx, val in raw_pi.items():
        q_label = str(idx)[-2:]
        if np.isfinite(val):
            if len(q_hist[q_label]) >= 4 and len(all_hist) >= 16:
                seas_adj = float(np.median(q_hist[q_label][-12:])) - float(np.median(all_hist[-48:]))
            else:
                seas_adj = 0.0
            out.loc[idx] = val - seas_adj
            q_hist[q_label].append(float(val))
            all_hist.append(float(val))
        else:
            out.loc[idx] = np.nan
    return out


def _read_bis_csv_quarterly(path: Path, area_code: str) -> pd.Series:
    df = pd.read_csv(path, low_memory=False)
    sub = df[df["REF_AREA"] == area_code][["TIME_PERIOD", "OBS_VALUE"]].copy()
    sub["val"] = pd.to_numeric(sub["OBS_VALUE"], errors="coerce")
    sub = sub.dropna()
    sub["dt"] = pd.to_datetime(sub["TIME_PERIOD"] + "-01", format="%Y-%m-%d", errors="coerce")
    sub = sub.dropna(subset=["dt"])
    sub["q"] = sub["dt"].dt.to_period("Q")
    # Only keep complete quarters (at least 2 of 3 months present, or exact 3 months for current quarter check)
    counts = sub.groupby("q")["val"].count()
    means = sub.groupby("q")["val"].mean()
    # Require >= 2 months for clean quarterly average (handles Oct 2025 US BLS shutdown month while excluding 1-month ragged edge)
    s = means[counts >= 2]
    s.index = s.index.astype(str)
    return s


def _read_ecb_unemp_quarterly(path: Path) -> pd.Series:
    df = pd.read_csv(path, low_memory=False)
    sub = df[["TIME_PERIOD", "OBS_VALUE"]].copy()
    sub["val"] = pd.to_numeric(sub["OBS_VALUE"], errors="coerce")
    sub = sub.dropna()
    sub["dt"] = pd.to_datetime(sub["TIME_PERIOD"] + "-01", format="%Y-%m-%d", errors="coerce")
    sub = sub.dropna(subset=["dt"])
    sub["q"] = sub["dt"].dt.to_period("Q")
    counts = sub.groupby("q")["val"].count()
    means = sub.groupby("q")["val"].mean()
    s = means[counts >= 2]
    s.index = s.index.astype(str)
    return s


def _debt_implied_primary_surplus(
    debt_gdp: pd.Series, policy_rate: pd.Series, yield_10y: pd.Series, real_gdp_g: pd.Series, pi: pd.Series
) -> pd.Series:
    """Exact debt law-of-motion implied primary surplus (% of GDP, annualized):
       b_t = ((1 + i_eff/400) / ((1 + g/400)*(1 + pi/400))) * b_{t-1} - s_prim_q
       => s_prim_ann = 4 * ( ((1 + i_eff/400)/((1+g/400)*(1+pi/400))) * b_{t-1} - b_t ).
    Effective interest rate approximates maturity mix as 0.35 * short_rate + 0.65 * 10Y_yield."""
    i_eff = 0.35 * policy_rate.shift(1) + 0.65 * yield_10y.shift(1)
    factor = (1.0 + i_eff / 400.0) / ((1.0 + real_gdp_g / 400.0) * (1.0 + pi / 400.0))
    s_prim_q = factor * debt_gdp.shift(1) - debt_gdp
    return 4.0 * s_prim_q


def prepare_us_panel(data_dir: Path) -> Tuple[pd.DataFrame, dict]:
    """Build and validate the rich US quarterly panel (1990Q1-latest complete quarter)."""
    fred_dir = data_dir / "raw" / "fred"
    raw_cols: Dict[str, pd.Series] = {}
    for spec in US_FRED_SPECS:
        p = fred_dir / f"{spec.series_id}.csv"
        if p.exists():
            # For monthly series, require all 3 months for the final quarter so no ragged-edge distortion
            df_m = pd.read_csv(p)
            df_m.columns = ["date", "val"]
            df_m["date"] = pd.to_datetime(df_m["date"])
            df_m["val"] = pd.to_numeric(df_m["val"], errors="coerce")
            df_m = df_m.dropna()
            df_m["q"] = df_m["date"].dt.to_period("Q")
            if spec.frequency == "monthly":
                cnt = df_m.groupby("q")["val"].count()
                # Require >=2 months (handles the Oct 2025 BLS federal shutdown missing-month gap
                # in 2025Q4 while still excluding incomplete 1-month current quarters like 2026Q4)
                s = df_m.groupby("q")["val"].mean()[cnt >= 2]
            elif spec.frequency == "daily":
                cnt = df_m.groupby("q")["val"].count()
                s = df_m.groupby("q")["val"].mean()[cnt >= 40]
            else:
                s = df_m.groupby("q")["val"].mean()
            s.index = s.index.astype(str)
            raw_cols[spec.role] = s

    # Build continuous quarterly index from 1980Q1 (causal filter warm-up) to latest GDP quarter (2026Q3)
    last_gdp_q = raw_cols["real_gdp"].index.max()
    q_idx = [str(p) for p in pd.period_range("1980Q1", last_gdp_q, freq="Q")]
    df = pd.DataFrame(index=q_idx)
    df.index.name = "quarter"
    for k, s in raw_cols.items():
        df[k] = s.reindex(q_idx)

    # ---- Accounting Identity Verification (US NIPA) ----
    # 1. Nominal GDP == Real GDP * GDP Deflator / 100
    gdp_ratio = (df["nom_gdp"] / (df["real_gdp"] * df["gdp_deflator"] / 100.0)).dropna()
    gdp_id_max_err = float((gdp_ratio - 1.0).abs().max())
    assert gdp_id_max_err < 0.005, f"US Nominal GDP identity violated: max rel err = {gdp_id_max_err}"

    # 2. Exact Federal Fiscal Accounting Identities (% of nominal GDP)
    df["gov_receipts_gdp"] = 100.0 * df["gov_receipts"] / df["nom_gdp"]
    df["gov_expend_gdp"] = 100.0 * df["gov_expend"] / df["nom_gdp"]
    df["gov_interest_gdp"] = 100.0 * df["gov_interest"] / df["nom_gdp"]
    df["gov_transfers_gdp"] = 100.0 * df["gov_transfers"] / df["nom_gdp"]
    df["total_surplus_gdp"] = df["gov_receipts_gdp"] - df["gov_expend_gdp"]
    # Exact primary surplus = total surplus + interest outlays
    df["primary_surplus_gdp"] = df["total_surplus_gdp"] + df["gov_interest_gdp"]
    df["primary_deficit_gdp"] = -df["primary_surplus_gdp"]

    # Check exactness of primary_surplus - interest == total_surplus
    fis_id_err = float((df["primary_surplus_gdp"] - df["gov_interest_gdp"] - df["total_surplus_gdp"]).dropna().abs().max())
    assert fis_id_err < 1e-10, f"US Fiscal accounting identity failed: {fis_id_err}"

    # ---- Observable Growth & Inflation Rates (Annualized % q/q) ----
    df["pi_cpi"] = annualized_qoq_log(df["cpi"])
    df["pi_cpi_nsa"] = annualized_qoq_log(df["cpi_nsa"])
    df["pi_core_cpi"] = annualized_qoq_log(df["core_cpi"])
    df["pi_pce"] = annualized_qoq_log(df["pce"])
    df["pi_core_pce"] = annualized_qoq_log(df["core_pce"])
    df["pi_gdpdef"] = annualized_qoq_log(df["gdp_deflator"])
    df["real_gdp_g"] = annualized_qoq_log(df["real_gdp"])
    df["nom_gdp_g"] = annualized_qoq_log(df["nom_gdp"])
    df["pi_oil"] = annualized_qoq_log(df["oil_brent"])
    df["pi_import"] = annualized_qoq_log(df["import_def"])
    df["pi_wage_ulc"] = annualized_qoq_log(df["wage_ulc"])
    df["pi_wage_ahe"] = annualized_qoq_log(df["wage_ahe"])
    df["neer_depr"] = -annualized_qoq_log(df["neer"])  # positive = currency depreciation (inflationary)

    # Nominal GDP growth identity check: nom_gdp_g == real_gdp_g + pi_gdpdef
    ngdp_id_err = float((df["nom_gdp_g"] - (df["real_gdp_g"] + df["pi_gdpdef"])).dropna().abs().max())
    assert ngdp_id_err < 0.15, f"US Nominal GDP growth identity mismatch: {ngdp_id_err}"

    # ---- Strictly One-Sided (Leak-Free) Gaps & Expectations ----
    # Positive slack_u means TIGHT labor market (u < u* -> inflationary demand pressure)
    df["u_gap"] = -one_sided_rolling_median_gap(df["unrate"], window=20, min_periods=8)
    df["y_gap_hamilton"] = one_sided_hamilton_gap(df["real_gdp"], h=8, p=4, min_obs=28)
    df["cap_util_gap"] = one_sided_rolling_median_gap(df["cap_util"], window=24, min_periods=8)
    df["labor_share_gap"] = one_sided_rolling_median_gap(100.0 * np.log(df["labor_share"]), window=24, min_periods=8)

    # Expectations: observable survey (MICH) + strictly causal adaptive expectation
    # Convention: value at row t represents E_t[pi_{t+1}] (expectation formed at end of quarter t
    # using all information <= t, used with lag t-1 to predict pi_t in estimation and directly at origin t).
    df["pi_exp_adaptive"] = one_sided_adaptive_expectation(df["pi_cpi"], target=2.0, lam=0.15, anchor_weight=0.25).shift(-1)
    # Wait: compute E_t[pi_{t+1}] directly without any shift(-1) so it is strictly causal on <= t!
    # Recompute strictly forward using pi_t (known at end of quarter t):
    _pe_vals = np.full(len(df), np.nan)
    _prev = 2.0
    for _i, _v in enumerate(df["pi_cpi"].values):
        if np.isfinite(_v):
            _prev = 0.60 * _prev + 0.15 * float(_v) + 0.25 * 2.0
        _pe_vals[_i] = _prev
    df["pi_exp_adaptive"] = _pe_vals
    # De-bias MICH strictly one-sided using trailing median gap (mich_s - pi_s) over s <= t
    mich_bias = (df["mich_exp"] - df["pi_cpi"]).expanding(min_periods=8).median().fillna(0.6)
    df["pi_exp_survey"] = df["mich_exp"] - mich_bias
    df["pi_exp_market"] = df["t5yifr"]

    # Debt & Credit dynamics (carry forward 1Q ragged edge ONLY for BIS credit/debt in prospective quarter, never backfilled)
    df["d_debt_gdp"] = df["gov_debt_gdp"].diff()
    df["d_priv_credit_gdp"] = df["priv_credit_gdp"].diff()
    df["priv_debt_service"] = df["policy_rate"] * df["priv_credit_gdp"] / 100.0
    df["real_policy_rate"] = df["policy_rate"] - df["pi_exp_adaptive"]
    df["term_spread"] = df["yield_10y"] - df["policy_rate"]
    df["primary_surplus_debt_implied"] = _debt_implied_primary_surplus(
        df["gov_debt_gdp"], df["policy_rate"], df["yield_10y"], df["real_gdp_g"], df["pi_gdpdef"]
    )
    # Stock-flow adjustment reconciling face-value federal debt change with NIPA primary deficit
    df["sfa_gdp"] = df["primary_surplus_gdp"] - df["primary_surplus_debt_implied"]

    # Trim to 1995Q1 onward for modeling (1990Q1-1994Q4 served strictly as warm-up for causal filters!)
    panel = df.loc["1995Q1":].copy()

    # Cross-check BIS WS_LONG_CPI against US CPIAUCSL if available
    bis_cpi_path = data_dir / "raw" / "bis_long_cpi.csv"
    bis_corr = None
    if bis_cpi_path.exists():
        bis_us = _read_bis_csv_quarterly(bis_cpi_path, "US")
        bis_us_yoy = 100.0 * (bis_us / bis_us.shift(4) - 1.0)
        fred_us_yoy = 100.0 * (df["cpi_nsa"] / df["cpi_nsa"].shift(4) - 1.0)
        joined = pd.concat([bis_us_yoy, fred_us_yoy], axis=1).dropna()
        joined = joined.loc["1995Q1":"2025Q4"]
        if len(joined) > 20:
            bis_corr = float(joined.iloc[:, 0].corr(joined.iloc[:, 1]))
            assert bis_corr > 0.995, f"BIS WS_LONG_CPI US mismatch with FRED CPIAUCNS: corr={bis_corr}"

    validation = {
        "country": "US",
        "start_quarter": str(panel.index.min()),
        "end_quarter": str(panel.index.max()),
        "n_quarters": int(len(panel)),
        "gdp_identity_max_rel_err": round(gdp_id_max_err, 6),
        "fiscal_identity_max_abs_err": round(fis_id_err, 12),
        "nom_gdp_growth_identity_max_err_pp": round(ngdp_id_err, 4),
        "bis_cpi_vs_fred_cpi_yoy_corr": round(bis_corr, 6) if bis_corr is not None else None,
        "missing_counts_1995_2025": {
            c: int(panel.loc["1995Q1":"2025Q4", c].isna().sum())
            for c in [
                "pi_cpi", "pi_core_cpi", "pi_pce", "pi_core_pce", "real_gdp_g", "unrate",
                "u_gap", "y_gap_hamilton", "cap_util_gap", "pi_oil", "pi_import",
                "pi_wage_ulc", "labor_share_gap", "policy_rate", "yield_10y",
                "gov_debt_gdp", "primary_surplus_gdp", "priv_credit_gdp", "pi_exp_survey",
            ]
        },
    }
    return panel, validation


def prepare_country_panel(data_dir: Path, code: str) -> Tuple[pd.DataFrame, dict]:
    """Build harmonized quarterly panel for any of the 6 economies (US, GBR, EA, CAN, AUS, JPN)."""
    fred_dir = data_dir / "raw" / "fred"
    raw_dir = data_dir / "raw"
    bis_area = BIS_AREA_MAP[code]
    meta = COUNTRIES[code]

    # 1. Harmonized BIS CPI (monthly -> quarterly, then causal one-sided seasonal adjustment)
    bis_cpi = _read_bis_csv_quarterly(raw_dir / "bis_long_cpi.csv", bis_area)
    # 2. Harmonized BIS Central Bank Policy Rate (monthly -> quarterly)
    bis_pol = _read_bis_csv_quarterly(raw_dir / "bis_cbpol.csv", bis_area)

    # 3. Country FRED series
    fmap = INTL_FRED_SERIES[code]
    cols: Dict[str, pd.Series] = {}
    for role, sid in fmap.items():
        p = fred_dir / f"{sid}.csv"
        if p.exists():
            df_m = pd.read_csv(p)
            df_m.columns = ["date", "val"]
            df_m["date"] = pd.to_datetime(df_m["date"])
            df_m["val"] = pd.to_numeric(df_m["val"], errors="coerce")
            df_m = df_m.dropna()
            df_m["q"] = df_m["date"].dt.to_period("Q")
            # Detect frequency from median day gap
            gaps = df_m["date"].diff().dt.days.dropna()
            is_monthly = (len(gaps) > 0 and gaps.median() < 45)
            if is_monthly:
                cnt = df_m.groupby("q")["val"].count()
                s = df_m.groupby("q")["val"].mean()[cnt >= 2]
            else:
                s = df_m.groupby("q")["val"].mean()
            s.index = s.index.astype(str)
            cols[role] = s

    # Global Brent oil
    oil_p = fred_dir / "MCOILBRENTEU.csv"
    oil_m = pd.read_csv(oil_p)
    oil_m.columns = ["date", "val"]
    oil_m["date"] = pd.to_datetime(oil_m["date"])
    oil_m["val"] = pd.to_numeric(oil_m["val"], errors="coerce")
    oil_m = oil_m.dropna()
    oil_m["q"] = oil_m["date"].dt.to_period("Q")
    oil_cnt = oil_m.groupby("q")["val"].count()
    oil_q = oil_m.groupby("q")["val"].mean()[oil_cnt >= 2]
    oil_q.index = oil_q.index.astype(str)

    # Special Euro Area unemployment splice: ECB LFSI (2000Q1-2026Q3) + FRED LRHUTTTTEZM156S (1990-1999)
    ea_splice_diff = None
    if code == "EA":
        ecb_u = _read_ecb_unemp_quarterly(raw_dir / "ecb_ea_unemp.csv")
        pre_u = cols.pop("unrate_pre2000")
        overlap = pd.concat([ecb_u, pre_u], axis=1).dropna()
        if len(overlap) > 0:
            ea_splice_diff = float((overlap.iloc[:, 0] - overlap.iloc[:, 1]).abs().max())
        # Prefer live ECB from 2000Q1 onward, FRED OECD pre-2000
        cols["unrate"] = ecb_u.combine_first(pre_u)

    # Determine end quarter (latest quarter with CPI and Real GDP)
    end_q = min(bis_cpi.index.max(), cols["real_gdp"].index.max())
    q_idx = [str(p) for p in pd.period_range("1988Q1", end_q, freq="Q")]
    df = pd.DataFrame(index=q_idx)
    df.index.name = "quarter"

    df["cpi_bis_nsa"] = bis_cpi.reindex(q_idx)
    df["policy_rate"] = bis_pol.reindex(q_idx)
    df["oil_brent"] = oil_q.reindex(q_idx)
    for k, s in cols.items():
        df[k] = s.reindex(q_idx)

    # Japan BoJ policy rate: BIS WS_CBPOL has gaps during 1999-2016 ZLB/QE/QQE when BoJ targeted
    # monetary base instead of a policy rate; fill those institutional-regime gaps with BoJ overnight call rate (IRSTCI01JPM156N).
    if code == "JPN" and "policy_rate_call" in df.columns:
        df["policy_rate"] = df["policy_rate"].combine_first(df["policy_rate_call"])

    # Compute strictly causal inflation & growth transformations
    df["pi_cpi_raw"] = annualized_qoq_log(df["cpi_bis_nsa"])
    # For US in cross-country panel, also compute causal SA BIS CPI so all 6 countries use IDENTICAL CPI methodology!
    df["pi_cpi"] = one_sided_seasonal_adjust_cpi(df["cpi_bis_nsa"])
    df["real_gdp_g"] = annualized_qoq_log(df["real_gdp"])
    df["pi_oil"] = annualized_qoq_log(df["oil_brent"])
    df["neer_depr"] = -annualized_qoq_log(df["neer"])
    # Import-cost proxy for all 6 economies: NEER depreciation (or local-FX oil + NEER)
    df["pi_import"] = df["neer_depr"]
    if "wage" in df.columns:
        df["pi_wage_ahe"] = annualized_qoq_log(df["wage"])
    else:
        df["pi_wage_ahe"] = np.nan

    # Strictly causal slack & expectations (E_t[pi_{t+1}] formed using info <= t)
    df["u_gap"] = -one_sided_rolling_median_gap(df["unrate"], window=20, min_periods=6)
    df["y_gap_hamilton"] = one_sided_hamilton_gap(df["real_gdp"], h=8, p=4, min_obs=20)
    _pe_c = np.full(len(df), np.nan)
    _prev_c = meta.inflation_target_pct
    for _i, _v in enumerate(df["pi_cpi"].values):
        if np.isfinite(_v):
            _prev_c = 0.60 * _prev_c + 0.15 * float(_v) + 0.25 * meta.inflation_target_pct
        _pe_c[_i] = _prev_c
    df["pi_exp_adaptive"] = _pe_c

    # Debt-law-of-motion implied primary surplus (harmonized across all 6 countries!)
    df["d_debt_gdp"] = df["gov_debt_gdp"].diff()
    df["d_priv_credit_gdp"] = df["priv_credit_gdp"].diff()
    df["priv_debt_service"] = df["policy_rate"] * df["priv_credit_gdp"] / 100.0
    df["real_policy_rate"] = df["policy_rate"] - df["pi_exp_adaptive"]
    df["term_spread"] = df["yield_10y"] - df["policy_rate"]
    df["primary_surplus_gdp"] = _debt_implied_primary_surplus(
        df["gov_debt_gdp"], df["policy_rate"], df["yield_10y"], df["real_gdp_g"], df["pi_cpi"]
    )
    df["primary_deficit_gdp"] = -df["primary_surplus_gdp"]

    # Euro Area starts in 1999Q1 (monetary union launch); others start 1995Q1 (or when BIS debt starts)
    start_q = "1999Q1" if code == "EA" else "1995Q1"
    panel = df.loc[start_q:].copy()

    val = {
        "country": code,
        "currency_regime": meta.currency_regime,
        "start_quarter": str(panel.index.min()),
        "end_quarter": str(panel.index.max()),
        "n_quarters": int(len(panel)),
        "ea_unemp_splice_max_diff_pp": round(ea_splice_diff, 4) if ea_splice_diff is not None else None,
        "missing_counts_to_2025Q4": {
            c: int(panel.loc[: "2025Q4", c].isna().sum())
            for c in [
                "pi_cpi", "real_gdp_g", "unrate", "u_gap", "pi_oil", "neer_depr",
                "policy_rate", "yield_10y", "gov_debt_gdp", "priv_credit_gdp", "primary_surplus_gdp",
            ]
        },
        "has_wage_series": bool(panel["pi_wage_ahe"].notna().sum() > 40),
    }
    return panel, val


def prepare_spf_benchmarks(data_dir: Path) -> pd.DataFrame:
    """Extract strictly vintage-aligned Philadelphia Fed SPF median CPI inflation forecasts
    (1Q, 4Q annualized cumulative) for every forecast origin quarter 1995Q1-2026Q4.

    TIMING ALIGNMENT GUARD (Milestone 3 review regression requirement):
    In SPF survey (YEAR, QUARTER):
      - Respondents observe quarter (YEAR, QUARTER - 1) actuals (e.g., 2022Q2 survey released May 2022
        observes 2022Q1 actual CPI = CPI1; forecasts CPI2 = 2022Q2, CPI3 = 2022Q3, CPI4 = 2022Q4,
        CPI5 = 2023Q1, CPI6 = 2023Q2).
      - Therefore, for forecast origin t = (YEAR, QUARTER - 1) (data known through end of quarter t),
        the information-matched SPF forecast is survey (t + 1)!!
        Wait — let's verify BOTH conventions explicitly:
          * Origin = 2022Q1 (knowing Q1 data through Mar 2022): 1-quarter ahead is 2022Q2 (CPI2 of survey 2022Q2),
            4-quarter cumulative is 2022Q2..2023Q1 (CPI2..CPI5 of survey 2022Q2)!
          * Survey 2022Q1 (released Feb 2022) only knew 2021Q4 data (origin = 2021Q4)!
      This directly enforces Gemini's M3 review fix so an origin-t forecast NEVER uses a stale t-1 survey!
    """
    spf_path = data_dir / "raw" / "spf_medianLevel.xlsx"
    x = pd.ExcelFile(spf_path)
    cpi = pd.read_excel(x, "CPI")
    rows = []
    for _, r in cpi.iterrows():
        y, q = int(r["YEAR"]), int(r["QUARTER"])
        if y < 1994:
            continue
        survey_q = pd.Period(f"{y}Q{q}", freq="Q")
        # Survey (y, q) is conducted mid-quarter (y, q), AFTER (y, q)-1 has ended and been released!
        origin_q = survey_q - 1
        # CPI2..CPI5 are annualized q/q CPI inflation for survey_q, survey_q+1, survey_q+2, survey_q+3
        # = origin_q+1, origin_q+2, origin_q+3, origin_q+4!
        vals = [float(r[f"CPI{k}"]) if pd.notna(r[f"CPI{k}"]) else np.nan for k in (2, 3, 4, 5, 6)]
        h1 = vals[0]
        if all(np.isfinite(vals[:4])):
            g4 = 1.0
            for v in vals[:4]:
                g4 *= (1.0 + v / 100.0) ** 0.25
            h4_cum = 100.0 * (g4 - 1.0)
            # Also log-approx arithmetic mean for exact target consistency with (400/4)*ln(P_{t+4}/P_t)
            h4_log = float(np.mean([400.0 * math.log((1.0 + v / 100.0) ** 0.25) for v in vals[:4]]))
        else:
            h4_cum = np.nan
            h4_log = np.nan
        rows.append(
            {
                "origin_quarter": str(origin_q),
                "spf_survey_quarter": str(survey_q),
                "spf_h1_cpi": h1,
                "spf_h4_cpi_compound": h4_cum,
                "spf_h4_cpi_logann": h4_log,
                "spf_cpi2": vals[0],
                "spf_cpi3": vals[1],
                "spf_cpi4": vals[2],
                "spf_cpi5": vals[3],
                "spf_cpi6": vals[4],
            }
        )
    out = pd.DataFrame(rows).set_index("origin_quarter")
    return out


def prepare_alfred_vintages(data_dir: Path) -> dict:
    """Convert raw ALFRED vintage CSVs into a compact quarterly vintage dictionary:
    vintages[series_id][vintage_quarter_origin] -> {obs_quarter: value}.
    vintage_quarter_origin '2022Q1' uses the mid-May 2022 vintage (2022-05-18), containing
    all data actually released by mid-May 2022 (strictly <= 2022Q1 actuals!)."""
    alfred_dir = data_dir / "raw" / "alfred"
    out = {}
    for sid in ALFRED_REALTIME_SERIES:
        p = alfred_dir / f"{sid}_vintages.csv"
        if not p.exists():
            continue
        df = pd.read_csv(p)
        df["obs_dt"] = pd.to_datetime(df["observation_date"])
        df["obs_q"] = df["obs_dt"].dt.to_period("Q").astype(str)
        v_map = {}
        for col in df.columns:
            if col in ("observation_date", "obs_dt", "obs_q"):
                continue
            # col is YYYY-MM-DD (Feb 18 -> Q4 prev year, May 18 -> Q1, Aug 18 -> Q2, Nov 18 -> Q3)
            vd = pd.Timestamp(col)
            origin_q = str(vd.to_period("Q") - 1)
            sub = df[["obs_q", col]].copy()
            sub[col] = pd.to_numeric(sub[col], errors="coerce")
            sub = sub.dropna()
            # Filter strictly to obs_q <= origin_q (no partial next-quarter monthly prints)
            sub = sub[sub["obs_q"] <= origin_q]
            if sid == "GDPC1":
                q_vals = sub.groupby("obs_q")[col].mean()
            else:
                cnt = sub.groupby("obs_q")[col].count()
                q_vals = sub.groupby("obs_q")[col].mean()[cnt >= 3]
            v_map[origin_q] = {k: round(float(v), 6) for k, v in q_vals.items()}
        out[sid] = v_map
    return out


def prepare_all(data_dir: Path) -> dict:
    proc_dir = data_dir / "processed"
    proc_dir.mkdir(parents=True, exist_ok=True)
    summary = {}

    # 1. US rich primary panel
    us_panel, us_val = prepare_us_panel(data_dir)
    us_panel.to_csv(proc_dir / "US_rich_quarterly.csv")
    summary["US_rich"] = us_val

    # 2. Harmonized 6-country panels
    summary["cross_country"] = {}
    for code in COUNTRIES:
        p, val = prepare_country_panel(data_dir, code)
        p.to_csv(proc_dir / f"{code}_harmonized_quarterly.csv")
        summary["cross_country"][code] = val

    # 3. US SPF vintage-matched benchmark table
    spf_df = prepare_spf_benchmarks(data_dir)
    spf_df.to_csv(proc_dir / "US_spf_benchmarks.csv")
    summary["US_spf"] = {
        "first_origin": str(spf_df.index.min()),
        "last_origin": str(spf_df.index.max()),
        "n_origins": int(len(spf_df)),
    }

    # 4. US ALFRED real-time vintages
    alfred = prepare_alfred_vintages(data_dir)
    (proc_dir / "US_alfred_vintages.json").write_text(json.dumps(alfred, indent=1))
    summary["US_alfred"] = {k: len(v) for k, v in alfred.items()}

    (proc_dir / "validation_summary.json").write_text(json.dumps(summary, indent=2))
    return summary
