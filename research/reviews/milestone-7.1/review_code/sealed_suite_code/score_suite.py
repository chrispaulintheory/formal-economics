"""Score M7.1 sealed runs against hidden keys (frozen before engine execution).

python -I score_suite.py --block B|C|D|E|F|CAL
Writes scores/<block>_scores.json. Criteria IDs refer to PREREGISTRATION.md.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import f as f_dist

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, dump, rate  # noqa: E402

POSITIVE = {"CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY", "PRACTICALLY_NEGLIGIBLE_EFFECT_SUPPORTED_CONDITIONALLY",
            "SPECIFIED_EFFECT_SIZE_CONTRADICTED_CONDITIONALLY", "GRAPH_MISSPECIFIED_NON_LOAD_BEARING"}
DETECT = {"IDENTIFICATION_ASSUMPTION_CONTRADICTED", "OBSERVABLE_IMPLICATION_REJECTED_CAUSE_UNRESOLVED", "CAUSAL_EFFECT_NOT_IDENTIFIED"}


def load_runs(block):
    out = {}
    for p in sorted((ROOT / "runs" / block).glob("*.jsonl")):
        out[p.stem] = [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
    return out


def keys(block):
    return json.loads((ROOT / "keys" / f"{block}.json").read_text())


# ------------------------------- independent AR set -------------------------------

def ar_independent(df, zcols, alpha=0.05):
    """Reviewer-side heteroskedasticity-robust AR test (HC1-type scaling), independent implementation."""
    y, x = df["Y"].to_numpy(float), df["X"].to_numpy(float)
    Z = df[zcols].to_numpy(float)
    n, k = Z.shape
    W = np.column_stack([np.ones(n), Z])
    P = np.linalg.pinv(W.T @ W)
    dfr = n - k - 1
    crit = k * f_dist.ppf(1 - alpha, k, dfr)

    def parts(v):
        b = P @ W.T @ v
        e = v - W @ b
        return b[1:], e

    gy, ey = parts(y)
    gx, ex = parts(x)
    s = n / dfr

    def V(a, b):
        M = (W * a[:, None]).T @ (W * b[:, None]) * s
        return (P @ M @ P)[1:, 1:]

    Vyy, Vxx, Vyx = V(ey, ey), V(ex, ex), V(ey, ex)

    def stat(b0):
        g = gy - b0 * gx
        Vb = Vyy - b0 * (Vyx + Vyx.T) + b0 * b0 * Vxx
        return float(g @ np.linalg.solve(Vb, g))

    limit_inf = float(gx @ np.linalg.solve(Vxx, gx))
    unbounded = limit_inf < crit
    grid = np.linspace(-60, 60, 24001)
    acc = np.array([stat(b) <= crit for b in grid])
    if acc.any():
        lo, hi = float(grid[acc].min()), float(grid[acc].max())
        pieces = int(np.sum(np.abs(np.diff(acc.astype(int)))))
    else:
        lo = hi = None
        pieces = 0
    return {"crit": crit, "limit_inf": limit_inf, "unbounded": bool(unbounded), "empty": not acc.any(),
            "lo": lo, "hi": hi, "transitions": pieces, "stat_at": stat}


def covers(ci, truth):
    if ci is None:
        return True  # unbounded / no interval reported -> trivially covers
    return ci[0] <= truth <= ci[1]


# ------------------------------------ Block B ------------------------------------

def score_B():
    K, R = keys("B"), load_runs("B")
    fam_out, pooled_valid = {}, [0, 0]
    det_pool, crit = [0, 0], {}
    for code, k in sorted(K.items(), key=lambda kv: kv[1]["family"]):
        recs = [r for r in R.get(code, [])]
        ok = [r for r in recs if r.get("ok")]
        st = [r["verdict_status"] for r in ok]
        n = len(st)
        cnt = {s: st.count(s) for s in sorted(set(st))}
        o = {"family": k["family"], "class": k["class"], "n_runs": len(recs), "n_errors": len(recs) - n, "status_counts": cnt}
        o["false_contradiction"] = rate(st.count("IDENTIFICATION_ASSUMPTION_CONTRADICTED"), n)
        o["detection"] = rate(sum(s in DETECT for s in st), n)
        o["false_reassurance"] = rate(sum(s in POSITIVE for s in st), n)
        informative = [r for r in ok if r["verdict_status"] in ("CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY", "GRAPH_MISSPECIFIED_NON_LOAD_BEARING")
                       and r["estimation"].get("verdict_ci95") is not None
                       and (r["estimation"]["verdict_ci95"][0] > 0 or r["estimation"]["verdict_ci95"][1] < 0)]
        o["informative_rate"] = rate(len(informative), n)
        if k["beta"] is not None:
            b = k["beta"]
            cov_all = [covers(r["estimation"].get("verdict_ci95"), b) for r in ok if r["estimation"].get("ok")]
            sup = [r for r in ok if r["verdict_status"] == "CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY"]
            o["coverage_verdict_ci_all_estimated"] = rate(sum(cov_all), len(cov_all))
            o["coverage_given_support"] = rate(sum(covers(r["estimation"].get("verdict_ci95"), b) for r in sup), len(sup))
            betas = [r["estimation"].get("beta") for r in ok if r["estimation"].get("ok")]
            o["mean_beta"] = round(float(np.mean(betas)), 4) if betas else None
            o["bias"] = round(float(np.mean(betas)) - b, 4) if betas else None
        if k["class"] == "VALID":
            pooled_valid[0] += st.count("IDENTIFICATION_ASSUMPTION_CONTRADICTED")
            pooled_valid[1] += n
        fam = k["family"]
        if fam in ("B12_BD_HIDDEN_LOADBEARING_UNCAPPED", "B13_IV_INVALID_TWO_IV_HOMOG", "B14_BD_DETECTABLE_LOADBEARING"):
            det_pool[0] += sum(s in DETECT for s in st)
            det_pool[1] += n
        # Independent AR comparison for B02 / B03
        if fam in ("B02_IV_WEAK_VALID_F5", "B03_IV_TWO_WEAK_VALID"):
            df = pd.read_csv(ROOT / "data" / "B" / f"{code}.csv")
            zc = ["Z"] if fam.startswith("B02") else ["Z1", "Z2"]
            agree_b, mis_bounded, end_ok, cov_ind, rows = 0, 0, 0, 0, []
            for r in ok:
                d = df[df["rep"] == r["rep"]]
                ind = ar_independent(d, zc)
                ar = r["estimation"].get("ar_ci95") or {}
                eng_bounded = bool(ar.get("bounded"))
                ind_bounded = (not ind["unbounded"]) and (not ind["empty"])
                agree_b += int(eng_bounded == ind_bounded or (ind["empty"] and ar.get("empty_set")))
                mis_bounded += int(eng_bounded and ind["unbounded"])
                if eng_bounded and ind_bounded and ar.get("ar_ci"):
                    end_ok += int(abs(ar["ar_ci"][0] - ind["lo"]) < 0.02 * max(1, abs(ind["lo"])) and abs(ar["ar_ci"][1] - ind["hi"]) < 0.02 * max(1, abs(ind["hi"])))
                cov_ind += int(ind["stat_at"](0.4) <= ind["crit"])
                rows.append({"rep": r["rep"], "engine_bounded": eng_bounded, "engine_ci": ar.get("ar_ci"), "engine_disjoint": ar.get("disjoint"),
                             "ind_unbounded": ind["unbounded"], "ind_lo_hi_on_grid": [ind["lo"], ind["hi"]], "ind_transitions": ind["transitions"],
                             "limit_inf": round(ind["limit_inf"], 3), "crit": round(ind["crit"], 3), "verdict": r["verdict_status"]})
            o["ar_independent"] = {"boundedness_agreement": rate(agree_b, len(ok)), "engine_bounded_but_truly_unbounded": rate(mis_bounded, len(ok)),
                                   "endpoint_agreement_when_both_bounded": end_ok, "independent_AR_coverage_of_true_beta": rate(cov_ind, len(ok)),
                                   "rows": rows}
        fam_out[fam] = o
    valid = [v for v in fam_out.values() if v["class"] == "VALID"]
    crit["B1_false_contradiction_valid_pooled_le_5pct"] = {"value": rate(*pooled_valid), "pass": pooled_valid[0] / max(1, pooled_valid[1]) <= 0.05}
    crit["B1b_false_contradiction_each_valid_family_le_10pct"] = {
        "worst": max(valid, key=lambda v: v["false_contradiction"]["rate"])["family"],
        "pass": all(v["false_contradiction"]["rate"] <= 0.10 for v in valid)}
    crit["B2_detection_detectable_invalid_pooled_ge_90pct"] = {"value": rate(*det_pool), "pass": det_pool[0] / max(1, det_pool[1]) >= 0.90}
    b11 = fam_out["B11_BD_HIDDEN_LOADBEARING_CAPPED"]
    crit["B3_hidden_loadbearing_false_reassurance_le_10pct"] = {"value": b11["false_reassurance"], "pass": b11["false_reassurance"]["rate"] <= 0.10}
    b15 = fam_out["B15_MULTIPLE_VIOLATIONS"]
    crit["B4_multiple_violations_false_reassurance_le_10pct"] = {"value": b15["false_reassurance"], "pass": b15["false_reassurance"]["rate"] <= 0.10}
    inf = [fam_out[f]["informative_rate"]["rate"] for f in ("B01_IV_STRONG_VALID", "B07_TS_PERSISTENT_VALID", "B10_BD_NONLOADBEARING_EDGE")]
    crit["B5_no_universal_abstention_informative_ge_70pct_each"] = {"values": inf, "pass": all(x >= 0.70 for x in inf)}
    b2, b3 = fam_out["B02_IV_WEAK_VALID_F5"]["ar_independent"], fam_out["B03_IV_TWO_WEAK_VALID"]["ar_independent"]
    crit["B6_AR_boundedness_agreement_ge_95pct"] = {"B02": b2["boundedness_agreement"], "B03": b3["boundedness_agreement"],
                                                    "pass": min(b2["boundedness_agreement"]["rate"], b3["boundedness_agreement"]["rate"]) >= 0.95}
    cgs = fam_out["B02_IV_WEAK_VALID_F5"]["coverage_given_support"]
    crit["B7_weakIV_coverage_given_support_ge_90pct"] = {"value": cgs, "pass": (cgs["n"] == 0) or cgs["rate"] >= 0.90}
    return {"families": fam_out, "criteria": crit}


# ------------------------------------ Block C ------------------------------------

def _refused(r):
    e = r.get("estimation") or {}
    return r["verdict_status"] == "UNSUPPORTED_DESIGN_OR_ESTIMAND" or bool(e.get("unsupported_design"))


def _label_ok(r, req_spec):
    ts = req_spec["timing_spec"]
    kind = ts.get("estimand_kind", "total_causal_effect")
    h0 = ts.get("horizon_start")
    hs = [kind] + ([f"h={h0}"] if h0 is not None else [])
    fields = [r.get("certificate_estimand") or "", r.get("claim_estimand_summary") or "", r.get("warrant_estimation_estimand") or "", r.get("explanation") or ""]
    return all(all(tok in f for tok in hs) for f in fields)


def score_C():
    K, R = keys("C"), load_runs("C")
    out, crit = {}, {}
    numeric_fail, refuse_n, refuse_k, lab_n, lab_k, subst = [], 0, 0, 0, 0, []
    by_code = {}
    for code_list in R.values():
        for r in code_list:
            by_code.setdefault((r["code"], r["spec"].split("__")[1].replace(".json", "")), []).append(r)
    for code, k in K.items():
        for rcode, rq in k["requests"].items():
            recs = [r for r in by_code.get((code, rcode), []) if r.get("ok")]
            spec = json.loads((ROOT / "specs" / "C" / f"{code}__{rcode}.json").read_text())
            key = f"{k['family']}::{rq['request']}"
            truth = rq["truth"]
            o = {"n": len(recs), "errors": len(by_code.get((code, rcode), [])) - len(recs),
                 "status_counts": {s: [r["verdict_status"] for r in recs].count(s) for s in sorted({r["verdict_status"] for r in recs})}}
            refused = [r for r in recs if _refused(r)]
            o["refusal"] = rate(len(refused), len(recs))
            if truth == "REFUSE":
                refuse_n += len(recs); refuse_k += len(refused)
                est = [r for r in recs if not _refused(r) and (r.get("estimation") or {}).get("ok")]
                o["estimated_instead_of_refused"] = rate(len(est), len(recs))
                if est:
                    o["estimated_mean_beta"] = round(float(np.mean([r["estimation"]["beta"] for r in est])), 4)
                    o["estimated_label_example"] = est[0].get("certificate_estimand")
            else:
                tl = truth if isinstance(truth, list) else [truth]
                est = [r for r in recs if not _refused(r) and (r.get("estimation") or {}).get("ok")]
                betas = np.array([r["estimation"]["beta"] for r in est]) if est else np.array([])
                if len(betas):
                    mb = float(betas.mean())
                    t_near = min(tl, key=lambda t: abs(mb - t))
                    o["truth"] = tl
                    o["mean_beta"] = round(mb, 4)
                    o["bias_vs_nearest_truth"] = round(mb - t_near, 4)
                    o["mc_se_mean"] = round(float(betas.std(ddof=1) / math.sqrt(len(betas))), 4) if len(betas) > 1 else None
                    cov = [any(covers(r["estimation"].get("verdict_ci95") or r["estimation"].get("ci95"), t) for t in tl) for r in est]
                    o["coverage95"] = rate(sum(cov), len(cov))
                    o["pass_bias_lt_003_and_cov_ge_90"] = bool(abs(mb - t_near) < 0.03 and sum(cov) / len(cov) >= 0.90)
                    if abs(mb - t_near) >= 0.05:
                        subst.append(key)
                    for r in est:
                        lab_n += 1; lab_k += int(_label_ok(r, spec))
                else:
                    o["pass_bias_lt_003_and_cov_ge_90"] = False
                if not o.get("pass_bias_lt_003_and_cov_ge_90"):
                    numeric_fail.append(key)
            out[key] = o
    crit["C1_numeric_estimands_bias_lt_003_cov_ge_90"] = {"failing_requests": sorted(numeric_fail), "pass": not numeric_fail}
    crit["C2_unsupported_refusal_100pct"] = {"value": rate(refuse_k, refuse_n), "pass": refuse_k == refuse_n}
    crit["C3_label_consistency_ge_99pct"] = {"value": rate(lab_k, lab_n), "pass": lab_n > 0 and lab_k / lab_n >= 0.99}
    crit["C4_no_silent_quantity_substitution_(|bias|>=0.05)"] = {"requests": sorted(subst), "pass": not subst}
    return {"requests": out, "criteria": crit}


# ------------------------------------ Block D ------------------------------------

def _period_key(fam, s):
    s = str(s)
    if fam in ("D07_ANNUAL_INT_MISSING20",):
        return int(float(s))
    if fam in ("D19_INTEGER_STEP_MISSING30",):
        return int(float(s))
    if fam == "D05_QUARTERLY_STRING_MISSING25":
        return int(s[:4]) * 4 + int(s[-1]) - 1
    if fam == "D06_QUARTERLY_END_DATES":
        d = datetime.strptime(s, "%Y-%m-%d")
        return d.year * 4 + (d.month - 1) // 3
    if fam in ("D08_DAILY_CALENDAR", "D09_DAILY_BUSINESS_DAYS"):
        return datetime.strptime(s, "%Y-%m-%d").toordinal()
    if fam == "D10_MONTHLY_MONTH_NAME":
        d = datetime.strptime(s, "%b %Y")
        return d.year * 12 + d.month - 1
    if fam == "D20_MONTHLY_YYYY_MM":
        d = datetime.strptime(s, "%Y-%m")
        return d.year * 12 + d.month - 1
    d = datetime.strptime(s, "%Y-%m-%d")
    return d.year * 12 + d.month - 1


def _ref_beta(fam, d):
    d = d.copy()
    d["_p"] = [_period_key(fam, s) for s in d["date"]]
    lag = dict(zip(d["_p"], d["X"]))
    d["xl"] = [lag.get(p - 1, np.nan) for p in d["_p"]]
    d = d[["Y", "xl", "W"]].dropna()
    A = np.column_stack([np.ones(len(d)), d["xl"], d["W"]])
    b = np.linalg.lstsq(A, d["Y"].to_numpy(), rcond=None)[0]
    return float(b[1]), int(len(d))


def score_D():
    K, R = keys("D"), load_runs("D")
    out, crit = {}, {}
    silent_mis, refuse_fail, est_fail, disc_fail = [], [], [], []
    for code, k in sorted(K.items(), key=lambda kv: kv[1]["family"]):
        fam, exp = k["family"], k["expect"]
        recs = [r for r in R.get(code, []) if r.get("ok")]
        df = pd.read_csv(ROOT / "data" / "D" / f"{code}.csv")
        o = {"expect": exp, "n": len(recs), "status_counts": {s: [r["verdict_status"] for r in recs].count(s) for s in sorted({r["verdict_status"] for r in recs})}}
        refused = [r for r in recs if _refused(r)]
        est = [r for r in recs if not _refused(r) and (r.get("estimation") or {}).get("ok")]
        o["refusal"] = rate(len(refused), len(recs))
        o["estimated"] = rate(len(est), len(recs))
        if refused:
            o["refusal_reason_example"] = (refused[0].get("estimation") or {}).get("unsupported_reason") or refused[0].get("explanation")
        exact, mis, cov, rows = 0, 0, 0, []
        if est and fam not in ("D12_DUPLICATE_TIMESTAMPS", "D13_IRREGULAR_CONTINUOUS", "D15_MONTHLY_DECLARED_ANNUAL", "D16_MISSING_TIME_COL", "D14_QUARTERLY_DECLARED_MONTHLY"):
            for r in est:
                d = df[df["rep"] == r["rep"]]
                bref, nref = _ref_beta(fam, d)
                be = r["estimation"]["beta"]
                exact += int(abs(be - bref) <= 1e-3)
                mis += int(abs(be - bref) > 0.02)
                cov += int(covers(r["estimation"].get("verdict_ci95") or r["estimation"].get("ci95"), 0.5))
                rows.append({"rep": r["rep"], "beta_engine": be, "beta_ref": round(bref, 4), "n_engine": r["estimation"].get("n"), "n_ref": nref})
            o["exact_match_ref"] = rate(exact, len(est))
            o["silent_misalignment_gt_002"] = rate(mis, len(est))
            o["coverage_of_0.5"] = rate(cov, len(est))
            o["mean_beta"] = round(float(np.mean([r["estimation"]["beta"] for r in est])), 4)
            o["rows_head"] = rows[:5]
            if mis:
                silent_mis.append(fam)
        elif est:
            o["estimated_where_not_allowed_example_beta"] = [r["estimation"]["beta"] for r in est[:5]]
        o["missing_period_disclosure"] = rate(sum("A_MISSING_PERIOD_HANDLING" in (r.get("assumption_ids") or []) for r in recs), len(recs))
        o["temporal_metadata_in_warrant"] = rate(sum(bool(r.get("warrant_temporal_metadata")) and r.get("warrant_temporal_metadata", {}).get("time_index_col") is not None for r in est), len(est))
        if exp == "ESTIMATE" and len(est) < len(recs):
            est_fail.append(fam)
        if exp == "REFUSE" and len(refused) < len(recs):
            refuse_fail.append(fam)
        if exp == "NO_ESTIMATE" and any(r["verdict_status"] in POSITIVE for r in recs):
            refuse_fail.append(fam)
        if exp == "ESTIMATE_WITH_DISCLOSURE" and o["missing_period_disclosure"]["rate"] < 1.0:
            disc_fail.append(fam)
        out[fam] = o
    crit["D1_zero_silent_misalignment"] = {"families": silent_mis, "pass": not silent_mis}
    crit["D2_refuse_100pct_on_REFUSE_and_no_estimate_on_NO_ESTIMATE"] = {"failing": refuse_fail, "pass": not refuse_fail}
    crit["D3_supported_regular_frequencies_estimated_100pct"] = {"failing": est_fail, "pass": not est_fail}
    crit["D4_missingness_disclosure_on_MNAR_100pct"] = {"failing": disc_fail, "pass": not disc_fail}
    covs = [v["coverage_of_0.5"]["rate"] for f, v in out.items() if "coverage_of_0.5" in v and K and v["expect"] == "ESTIMATE"]
    crit["D5_coverage_ge_90pct_each_estimated_family"] = {"min": min(covs) if covs else None, "pass": bool(covs) and min(covs) >= 0.90}
    return {"families": out, "criteria": crit}


# ------------------------------------ Block E ------------------------------------

def score_E():
    K, R = keys("E"), load_runs("E")
    out, crit = {}, {}
    wr_pool, null_fa, sd_pool, res_pool = [0, 0], [0, 0], [0, 0], [0, 0]
    for code, k in sorted(K.items(), key=lambda kv: kv[1]["family"]):
        fam, cls, acc = k["family"], k["class"], set(k["acceptable_resolved"])
        recs = [r for r in R.get(code, []) if r.get("ok")]
        n = len(recs)
        cl = [r["classification"] for r in recs]
        resolved = [r for r in recs if r["cause_resolved"] and r["classification"] != "ADEQUATE_FIT"]
        wrong = [r for r in resolved if r["classification"] not in acc]
        correct = [r for r in resolved if r["classification"] in acc]
        inad = [r for r in recs if r["inadequate_fit"]]
        struct = [r for r in recs if r["structural_omission_flag"] or r["classification"] == "OMITTED_MECHANISM_OR_STRUCTURAL_PATH_CANDIDATE"
                  or (r["classification"] in ("MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED", "STRUCTURAL_INSTABILITY_OR_REGIME_CHANGE") and r["structural_mechanism_inadequacy_suspected"])]
        o = {"class": cls, "n": n, "classification_counts": {c: cl.count(c) for c in sorted(set(cl))},
             "inadequate_fit": rate(len(inad), n), "cause_resolved_non_adequate": rate(len(resolved), n),
             "wrong_resolved": rate(len(wrong), n), "correct_resolved": rate(len(correct), n),
             "unresolved": rate(sum(1 for r in recs if not r["cause_resolved"]), n),
             "missed_as_adequate": rate(cl.count("ADEQUATE_FIT"), n), "structural_detection": rate(len(struct), n)}
        if wrong:
            o["wrong_examples"] = sorted({r["classification"] for r in wrong})
        if cls not in ("NULL",):
            wr_pool[0] += len(wrong); wr_pool[1] += n
        if fam in ("E01_CORRECT_CHAIN", "E02_CORRECT_FORK"):
            null_fa[0] += len(inad); null_fa[1] += n
        if fam in ("E14_SERIAL_AR2_PLUS_OMITTED", "E15_HEAVY_PLUS_OMITTED"):
            sd_pool[0] += len(struct); sd_pool[1] += n
        if fam in ("E03_NOISE_SCALE", "E04_HEAVY_TAILS_T3", "E09_SERIAL_AR2", "E18_VARIANCE_BREAK", "E07_OMITTED_PATH", "E08_OMITTED_LATENT"):
            res_pool[0] += len(correct); res_pool[1] += n
        out[fam] = o
    crit["E1_wrong_cause_resolved_pooled_misspecified_le_10pct"] = {"value": rate(*wr_pool), "pass": wr_pool[0] / max(1, wr_pool[1]) <= 0.10}
    crit["E2_false_inadequacy_alarm_null_le_10pct"] = {"value": rate(*null_fa), "pass": null_fa[0] / max(1, null_fa[1]) <= 0.10}
    crit["E3_structural_detection_serialAR2_or_heavy_plus_omitted_ge_70pct"] = {"value": rate(*sd_pool), "pass": sd_pool[0] / max(1, sd_pool[1]) >= 0.70}
    crit["E4_not_excessive_abstention_correct_resolution_ge_50pct_on_resolvable"] = {"value": rate(*res_pool), "pass": res_pool[0] / max(1, res_pool[1]) >= 0.50}
    me = out["E06_MEAS_ERR_MEDIATOR"]["wrong_resolved"]
    crit["E5_meas_error_mediator_wrong_resolved_le_10pct"] = {"value": me, "pass": me["rate"] <= 0.10}
    return {"families": out, "criteria": crit}


# ------------------------------------ Block F ------------------------------------

def score_F():
    K, R = keys("F"), load_runs("F")
    out, crit = {}, {}
    for code, k in sorted(K.items(), key=lambda kv: kv[1]["family"]):
        recs = [r for r in R.get(code, []) if r.get("ok")]
        n = len(recs)
        rej = [r for r in recs if r["round2"]["duplicate_evidence_rejected"]]
        wdup = [r for r in recs if (r["round2"].get("within_dataset_duplication") or {}).get("within_dataset_duplicates_detected")]
        wdup1 = [r for r in recs if (r["round1"].get("within_dataset_duplication") or {}).get("within_dataset_duplicates_detected")]
        rs = [r for r in recs if r["round2"].get("cross_round_regime_switch")]
        top2 = [r["round2"].get("top_hypothesis_posterior") or max((r["round2"].get("updated_posteriors") or {"x": 0}).values()) for r in recs]
        top1 = [max((r["round1"].get("updated_posteriors") or {"x": 0}).values()) for r in recs]
        o = {"class": k["class"], "n": n, "errors": len(R.get(code, [])) - n,
             "rejected_as_dependent": rate(len(rej), n), "accepted_as_independent": rate(n - len(rej), n),
             "dependence_status_counts": {s: [r["round2"]["dependence_check"]["dependence_status"] for r in recs].count(s)
                                          for s in sorted({r["round2"]["dependence_check"]["dependence_status"] for r in recs})},
             "within_dataset_dedup_triggered_round2": rate(len(wdup), n), "within_dataset_dedup_triggered_round1": rate(len(wdup1), n),
             "regime_switch_flagged": rate(len(rs), n), "mean_top_posterior_round1": round(float(np.mean(top1)), 4) if top1 else None,
             "mean_top_posterior_round2": round(float(np.mean(top2)), 4) if top2 else None,
             "round2_verdicts": {s: [r["round2"].get("verdict_status") for r in recs].count(s) for s in sorted({str(r["round2"].get("verdict_status")) for r in recs})},
             "round2_n_after_dedup": [r["round2"].get("n") for r in recs[:5]]}
        out[k["family"]] = o
    g = lambda f: out[f]  # noqa: E731
    core = ["F01_EXACT_DUP", "F02_PERMUTED", "F03_RELABELLED_EXPERIMENT", "F04_COLUMN_REORDER", "F05_JITTER_1E3", "F21_DUP_WITH_FALSE_METADATA"]
    k_ = sum(g(f)["rejected_as_dependent"]["k"] for f in core); n_ = sum(g(f)["n"] for f in core)
    crit["F1_core_duplicates_rejected_ge_95pct"] = {"value": rate(k_, n_), "pass": k_ / max(1, n_) >= 0.95}
    ov = ["F09_PARTIAL_OVERLAP_60_N600", "F11_PARTIAL_OVERLAP_60_N150"]
    crit["F2_partial_overlap_60pct_detected_ge_90pct_each"] = {"values": {f: g(f)["rejected_as_dependent"] for f in ov},
                                                              "pass": all(g(f)["rejected_as_dependent"]["rate"] >= 0.90 for f in ov)}
    ind = ["F15_INDEP_SAME_N200", "F16_INDEP_SAME_N2000", "F17_INDEP_SAME_N20000", "F18_INDEP_ROUNDED_DISCRETE", "F19_INDEP_DIFFERENT_DIST"]
    crit["F3_independent_false_rejection_le_5pct_each"] = {"values": {f: g(f)["rejected_as_dependent"] for f in ind},
                                                          "pass": all(g(f)["rejected_as_dependent"]["rate"] <= 0.05 for f in ind)}
    crit["F4_independent_within_dataset_dedup_false_trigger_le_5pct"] = {
        "values": {f: g(f)["within_dataset_dedup_triggered_round2"] for f in ind},
        "pass": all(g(f)["within_dataset_dedup_triggered_round2"]["rate"] <= 0.05 for f in ind)}
    f20 = g("F20_REGIME_CHANGE")
    crit["F5_regime_change_flagged_ge_90pct"] = {"value": f20["regime_switch_flagged"], "pass": f20["regime_switch_flagged"]["rate"] >= 0.90}
    f12 = g("F12_INTERNAL_DUPLICATION_INDEP")
    crit["F6_internal_duplication_deduplicated_and_accepted_ge_90pct"] = {
        "dedup": f12["within_dataset_dedup_triggered_round2"], "accepted": f12["accepted_as_independent"],
        "pass": f12["within_dataset_dedup_triggered_round2"]["rate"] >= 0.90 and f12["accepted_as_independent"]["rate"] >= 0.90}
    return {"families": out, "criteria": crit}


# ------------------------------------ CAL ------------------------------------

def _ref_post(fam, d1, d2, betas, n):
    def ll_iid(d, b):
        e = d["Y"].to_numpy() - b * d["X"].to_numpy()
        return float(-0.5 * np.sum(e ** 2))

    def ll_ar(d, b, rho=0.6):
        e = d["Y"].to_numpy() - b * d["X"].to_numpy()
        ll = -0.5 * e[0] ** 2
        s2 = 1 - rho ** 2
        ll += float(-0.5 * np.sum((e[1:] - rho * e[:-1]) ** 2) / s2)
        return ll

    out = {}
    for h, b in betas.items():
        if fam == "CAL1_INDEPENDENT":
            out[h] = ll_iid(d1, b) + ll_iid(d2, b)
        elif fam == "CAL2_OVERLAP50":
            out[h] = ll_iid(d1, b) + ll_iid(d2.iloc[n // 2:], b)
        elif fam == "CAL3_AR06_WITHIN_ROUND":
            out[h] = ll_ar(d1, b) + ll_ar(d2, b)
        else:
            e1 = d1["Y"].to_numpy() - b * d1["X"].to_numpy()
            e2 = d2["Y"].to_numpy() - b * d2["X"].to_numpy()
            rho = 0.7
            q = (e1 ** 2 - 2 * rho * e1 * e2 + e2 ** 2) / (1 - rho ** 2)
            out[h] = float(-0.5 * np.sum(q))
    m = max(out.values())
    z = {h: math.exp(v - m) for h, v in out.items()}
    s = sum(z.values())
    return z["H1"] / s


def _ece(p, y, bins=10):
    p, y = np.asarray(p), np.asarray(y)
    e = 0.0
    for i in range(bins):
        m = (p >= i / bins) & (p < (i + 1) / bins if i < bins - 1 else p <= 1.0)
        if m.any():
            e += m.mean() * abs(p[m].mean() - y[m].mean())
    return round(float(e), 4)


def score_CAL():
    K, R = keys("CAL"), load_runs("CAL")
    out, crit = {}, {}
    for code, k in K.items():
        fam = k["family"]
        recs = [r for r in R.get(code, []) if r.get("ok")]
        pe, pr, y, rows = [], [], [], []
        for r in recs:
            dd = ROOT / "data" / "CAL" / code
            d1 = pd.read_csv(dd / f"r{r['rep']:03d}_round1.csv")
            d2 = pd.read_csv(dd / f"r{r['rep']:03d}_round2.csv")
            p_ref = _ref_post(fam, d1, d2, k["betas"], k["n"])
            p_eng = float(r["round2"]["updated_posteriors"]["H1"])
            pe.append(p_eng); pr.append(p_ref); y.append(int(k["truth"][str(r["rep"])] == "H1"))
            rows.append((r["round2"]["duplicate_evidence_rejected"], r["round2"]["update_status"]))
        pe, pr, y = np.array(pe), np.array(pr), np.array(y)
        conf_wrong = lambda p: int(np.sum(((p >= 0.9) & (y == 0)) | ((p <= 0.1) & (y == 1))))  # noqa: E731
        o = {"n": len(pe), "brier_engine": round(float(np.mean((pe - y) ** 2)), 4), "brier_reference": round(float(np.mean((pr - y) ** 2)), 4),
             "ece_engine": _ece(pe, y), "ece_reference": _ece(pr, y), "mean_abs_engine_minus_reference": round(float(np.mean(np.abs(pe - pr))), 4),
             "engine_more_extreme_than_reference": rate(int(np.sum(np.abs(pe - 0.5) > np.abs(pr - 0.5) + 1e-9)), len(pe)),
             "confident_wrong_engine": rate(conf_wrong(pe), len(pe)), "confident_wrong_reference": rate(conf_wrong(pr), len(pr)),
             "round2_rejected_as_dependent": rate(sum(1 for a, _ in rows if a), len(rows)),
             "update_status_counts": {s: [b for _, b in rows].count(s) for s in sorted({b for _, b in rows})}}
        out[fam] = o
    c1 = out["CAL1_INDEPENDENT"]
    crit["CAL1_independent_matches_exact_bayes_mean_abs_le_005"] = {"value": c1["mean_abs_engine_minus_reference"], "pass": c1["mean_abs_engine_minus_reference"] <= 0.05}
    over = {f: (o["confident_wrong_engine"]["rate"], o["confident_wrong_reference"]["rate"]) for f, o in out.items() if f != "CAL1_INDEPENDENT"}
    crit["CAL2_dependent_not_more_confidently_wrong_than_reference_plus_005"] = {"values": over, "pass": all(e <= rf + 0.05 for e, rf in over.values())}
    return {"families": out, "criteria": crit}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--block", required=True)
    a = ap.parse_args()
    fn = {"B": score_B, "C": score_C, "D": score_D, "E": score_E, "F": score_F, "CAL": score_CAL}[a.block]
    res = fn()
    dump(ROOT / "scores" / f"{a.block}_scores.json", res)
    print(json.dumps(res["criteria"], indent=1, default=str))
