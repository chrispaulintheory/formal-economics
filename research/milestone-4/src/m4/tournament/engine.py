"""Rolling-origin tournament execution engine (strictly separating fixed pre-2020 parameters,
expanding-window re-estimation, unconditional ex-ante forecasts, and conditional forecasts)."""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from ..benchmarks.models import forecast_benchmarks
from ..compiler.structural import ModelSpec
from ..estimation.structural_model import FittedStructuralModel, fit_structural_model, forecast_structural_model
from .scoring import diebold_mariano_hln, score_forecast_records


def _realized_cum_inflation(df: pd.DataFrame, origin_pos: int, h: int, target_col: str) -> Optional[float]:
    if origin_pos + h >= len(df):
        return None
    seg = df[target_col].iloc[origin_pos + 1 : origin_pos + 1 + h].astype(float).values
    if len(seg) < h or not np.all(np.isfinite(seg)):
        return None
    return float(np.mean(seg))


def run_rolling_tournament(
    df: pd.DataFrame,
    models: List[ModelSpec],
    country_code: str = "US",
    eval_start_origin: str = "2019Q4",
    eval_end_origin: str = "2025Q3",
    fixed_train_end: Optional[str] = "2019Q4",
    estimation_scheme: str = "expanding",  # "fixed" | "expanding" | "rolling"
    rolling_window_q: int = 80,
    forecast_mode: str = "unconditional",  # "unconditional" | "conditional"
    horizons: Tuple[int, ...] = (1, 4, 8),
    target_col: str = "pi_cpi",
    slack_col: str = "u_gap",
    ridge: float = 0.75,
    spf_df: Optional[pd.DataFrame] = None,
    include_benchmarks: bool = True,
    n_sim: int = 160,
    extra_interaction_map: Optional[Dict[str, str]] = None,
) -> dict:
    """Execute rolling-origin forecasts strictly honoring chronological cutoffs (zero leakage)."""
    quarters = list(df.index)
    q_to_pos = {q: i for i, q in enumerate(quarters)}
    origins = [q for q in quarters if eval_start_origin <= q <= eval_end_origin]

    records: Dict[str, Dict[int, List[dict]]] = {}
    for m in models:
        records[m.id] = {h: [] for h in horizons}

    # Pre-fit fixed pre-2020 parameters if scheme == "fixed"
    fixed_fitted: Dict[str, FittedStructuralModel] = {}
    if estimation_scheme == "fixed":
        assert fixed_train_end is not None
        train_fixed = df.loc[:fixed_train_end]
        for m in models:
            extra_term = extra_interaction_map.get(m.id) if extra_interaction_map else None
            fixed_fitted[m.id] = fit_structural_model(
                m, train_fixed, country_code=country_code,
                target_col=target_col, slack_col=slack_col, ridge=ridge,
                extra_pi_interaction=extra_term,
            )

    param_trace: Dict[str, List[dict]] = {m.id: [] for m in models}
    bench_names_seen: set = set()

    for oi, origin_q in enumerate(origins):
        pos = q_to_pos[origin_q]
        hist_df = df.iloc[: pos + 1]  # STRICTLY <= origin_q!
        if estimation_scheme == "rolling":
            train_df = hist_df.iloc[-rolling_window_q:]
        elif estimation_scheme == "fixed":
            train_df = df.loc[:fixed_train_end]
        else:
            train_df = hist_df

        origin_pi = float(hist_df[target_col].iloc[-1]) if np.isfinite(hist_df[target_col].iloc[-1]) else np.nan
        max_h = max(horizons)
        future_exog = df.iloc[pos + 1 : pos + 1 + max_h] if forecast_mode == "conditional" else None

        # Structural models
        for m in models:
            if estimation_scheme == "fixed":
                fitted = fixed_fitted[m.id]
            else:
                extra_term = extra_interaction_map.get(m.id) if extra_interaction_map else None
                fitted = fit_structural_model(
                    m, train_df, country_code=country_code,
                    target_col=target_col, slack_col=slack_col, ridge=ridge,
                    extra_pi_interaction=extra_term,
                )
            if oi in (0, len(origins) // 2, len(origins) - 1):
                param_trace[m.id].append({
                    "origin": origin_q,
                    "spectral_radius": round(fitted.spectral_radius, 4),
                    "params": {k: round(v, 4) for k, v in fitted.params.items()},
                })

            fc = forecast_structural_model(
                fitted, hist_df, horizons=horizons, mode=forecast_mode,
                future_exog_df=future_exog, n_sim=n_sim, seed=20260401 + oi * 17,
            )
            for h in horizons:
                act = _realized_cum_inflation(df, pos, h, target_col)
                if act is None:
                    continue
                fh = fc["horizons"][h]
                records[m.id][h].append({
                    "origin": origin_q,
                    "target_end": quarters[pos + h],
                    "actual": act,
                    "point": fh["point_cum"],
                    "std": fh["std_cum"],
                    "lo80": fh["lo80_cum"],
                    "hi80": fh["hi80_cum"],
                    "lo95": fh["lo95_cum"],
                    "hi95": fh["hi95_cum"],
                    "origin_pi": origin_pi,
                })

        # Statistical & professional benchmarks (always strictly unconditional!)
        if include_benchmarks:
            b_fc = forecast_benchmarks(
                hist_df if estimation_scheme != "fixed" else df.loc[:fixed_train_end],
                horizons=horizons, target_col=target_col, slack_col=slack_col,
                spf_df=spf_df, origin_quarter=origin_q,
            )
            for bname, bobj in b_fc.items():
                if bname not in records:
                    records[bname] = {h: [] for h in horizons}
                    bench_names_seen.add(bname)
                for h in horizons:
                    if h not in bobj["horizons"]:
                        continue
                    act = _realized_cum_inflation(df, pos, h, target_col)
                    if act is None:
                        continue
                    fh = bobj["horizons"][h]
                    records[bname][h].append({
                        "origin": origin_q,
                        "target_end": quarters[pos + h],
                        "actual": act,
                        "point": fh["point_cum"],
                        "std": fh["std_cum"],
                        "lo80": fh["lo80_cum"],
                        "hi80": fh["hi80_cum"],
                        "lo95": fh["lo95_cum"],
                        "hi95": fh["hi95_cum"],
                        "origin_pi": origin_pi,
                    })

    # Aggregate scores & DM tests against key benchmarks (B01b_RW_AtkesonOhanian_4Q, B04_AR4, B07_SPF_Vintage_Matched)
    scores: Dict[str, Dict[int, dict]] = {}
    dm_tests: Dict[str, Dict[int, dict]] = {}
    for mid, hmap in records.items():
        scores[mid] = {}
        dm_tests[mid] = {}
        for h, recs in hmap.items():
            scores[mid][h] = score_forecast_records(recs)
            dm_tests[mid][h] = {}
            for ref_b in ("B01b_RW_AtkesonOhanian_4Q", "B04_AR4", "B07_SPF_Vintage_Matched"):
                if ref_b in records and records[ref_b].get(h):
                    # Align strictly on matching origin quarters!
                    m_by_o = {r["origin"]: r["point"] - r["actual"] for r in recs}
                    b_by_o = {r["origin"]: r["point"] - r["actual"] for r in records[ref_b][h]}
                    common = sorted(set(m_by_o) & set(b_by_o))
                    if len(common) >= 5:
                        e_m = np.array([m_by_o[o] for o in common])
                        e_b = np.array([b_by_o[o] for o in common])
                        dm_tests[mid][h][ref_b] = diebold_mariano_hln(e_m, e_b, horizon=h, loss="mse")

    return {
        "meta": {
            "country": country_code,
            "eval_start_origin": eval_start_origin,
            "eval_end_origin": eval_end_origin,
            "estimation_scheme": estimation_scheme,
            "fixed_train_end": fixed_train_end,
            "forecast_mode": forecast_mode,
            "target_col": target_col,
            "slack_col": slack_col,
            "n_origins": len(origins),
            "horizons": list(horizons),
        },
        "scores": scores,
        "dm_tests": dm_tests,
        "param_trace": param_trace,
        "records": records,
    }
