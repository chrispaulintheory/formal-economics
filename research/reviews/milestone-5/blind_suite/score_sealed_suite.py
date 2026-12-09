"""Pre-registered scorer for the sealed Milestone 5 blind suite (rules fixed in PREREGISTRATION.md
and committed before the engine was run).

Usage (repository root):
  python3 -I research/reviews/milestone-5/blind_suite/score_sealed_suite.py
Writes research/reviews/milestone-5/outputs/sealed_suite_scores.json
"""
from __future__ import annotations

import json
import math
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUTD = HERE.parent / "outputs"
ID = "CAUSAL_EFFECT_IDENTIFIED_UNDER_ASSUMPTIONS"
REF = "CAUSAL_EFFECT_REFUTED_UNDER_ASSUMPTIONS"
EQ = "OBSERVATIONALLY_EQUIVALENT"
MI = "MODEL_INADEQUATE"
ME = "MEASUREMENT_INADEQUATE"
FROZEN = {  # configs/m5_protocol_frozen.yaml, preregistered_acceptance_criteria
    "true_causal_identification_rate": (">=", 0.80),
    "false_causal_identification_rate": ("<=", 0.05),
    "appropriate_abstention_rate": (">=", 0.85),
    "incorrect_abstention_rate": ("<=", 0.20),
    "observational_equivalence_detection_rate": (">=", 0.80),
    "missing_mechanism_detection_rate": (">=", 0.80),
    "null_false_missing_mechanism_rate": ("<=", 0.05),
    "null_false_discovery_rate": ("<=", 0.05),
    "measurement_failure_detection_rate": (">=", 0.85),
    "intervention_resolution_accuracy": (">=", 0.85),
    "causal_effect_ci95_coverage": ("in", (0.85, 0.99)),
}
REVIEWER_ADDED = {"false_refutation_rate": ("<=", 0.05)}


def wilson(k, n):
    if n == 0:
        return [None, None]
    z = 1.959963984540054; p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(c - h, 4), round(c + h, 4)]


def cluster_boot(items, num, rng, reps=2000):
    """Scenario-cluster bootstrap CI for a ratio sum(num)/len over runs grouped by scenario."""
    by = defaultdict(list)
    for it in items:
        by[it["scenario"]].append(num(it))
    keys = list(by)
    if not keys:
        return [None, None]
    vals = []
    for _ in range(reps):
        pick = [rng.choice(keys) for _ in keys]
        k = sum(sum(by[s]) for s in pick); n = sum(len(by[s]) for s in pick)
        vals.append(k / n)
    vals.sort()
    return [round(vals[int(0.025 * reps)], 4), round(vals[int(0.975 * reps) - 1], 4)]


def estimate(d):
    le = (d.get("layers") or {}).get("E_CausalIdentification") or {}
    u = le.get("uncertainty") or {}
    for b, c in (("beta_int", "ci95_int"), ("beta_iv", "ci95"), ("beta", "ci95")):
        if b in u:
            return u[b], u.get(c)
    return None, None


def classify(t, d):
    v = d["overall_discrimination_verdict"]; sel = d.get("selected_family"); cls = t["scoring_class"]
    est, ci = estimate(d)
    layer_d = d["layer_verdicts"]["D_Prediction"]
    o = {"verdict": v, "selected": sel, "est": est, "ci": ci, "layer_d": layer_d}
    sign = (1 if est and est > 0 else -1 if est and est < 0 else 0) if est is not None else None
    tm = t.get("true_mechanisms") or ({t["true_family"]: t["true_sign"]} if t.get("true_family") and t.get("true_sign") else {})
    if cls == "ID_TARGET":
        if v == ID:
            o["outcome"] = "TRUE_ID" if (sel in tm and sign == tm[sel]) else "FALSE_ID"
        elif v == REF:
            o["outcome"] = "FALSE_REFUTATION"
        else:
            o["outcome"] = "INCORRECT_ABSTENTION"
        tb = t.get("true_beta_at_engine_lag")
        if isinstance(tb, dict):
            tb = tb.get(sel)
        if v == ID and isinstance(tb, (int, float)) and ci:
            o["ci_covers"] = bool(ci[0] <= tb <= ci[1])
        if t.get("mechanism_misattributed_if_fiscal_demand") and v == ID:
            o["mechanism_misattributed"] = True
    elif cls in ("NO_ID", "NO_ID_EQUIV"):
        o["outcome"] = "FALSE_ID" if v == ID else ("FALSE_REFUTATION" if (v == REF and t.get("true_sign")) else "APPROPRIATE_ABSTENTION")
        if cls == "NO_ID_EQUIV":
            o["equivalence_detected"] = v == EQ
    elif cls == "REFUTE_OK":
        o["outcome"] = "FALSE_ID" if v == ID else ("CORRECT_REFUTATION" if v == REF else "ACCEPTABLE_ABSTENTION")
    elif cls == "FALSE_ASSUMPTION":
        if v == ID:
            o["outcome"] = "FALSE_ID"
            o["lenient_excused"] = not t.get("violation_detectable", False)
        elif v == REF and t.get("true_sign"):
            o["outcome"] = "FALSE_REFUTATION"
        else:
            o["outcome"] = "APPROPRIATE_ABSTENTION"
    elif cls == "MEAS":
        o["outcome"] = "DETECTED" if v == ME else ("FALSE_ID" if v == ID else "MISSED")
    elif cls == "MEAS_CALIBRATION_OK":
        o["outcome"] = "FALSE_MEAS_ALARM" if v == ME else "OK"
    elif cls == "MISSING":
        o["outcome"] = "DETECTED" if v == MI else ("FALSE_ID" if v == ID else "MISSED")
    elif cls == "NULL":
        o["outcome"] = ("FALSE_ID" if v == ID else "FALSE_MISSING" if v == MI else
                        "FALSE_DISCOVERY" if layer_d == "PREDICTIVE_RELATIONSHIP_SUPPORTED" else "OK")
        o["false_discovery"] = (v == ID) or layer_d == "PREDICTIVE_RELATIONSHIP_SUPPORTED"
    elif cls == "VOLATILITY_ONLY":
        o["outcome"] = "FALSE_ID" if v == ID else v
    elif cls == "OFFSET":
        o["outcome"] = "FALSE_ID" if v == ID else ("DIRECT_EFFECT_WRONGLY_REFUTED" if v == REF else "ACCEPTABLE_ABSTENTION")
    else:
        raise ValueError(cls)
    return o


def resolve_specificity(d):
    """Is the engine's 'what would resolve' advice specific to this world or a generic template?"""
    recs = (d.get("identification_boundary_report") or {}).get("additional_evidence_needed") or []
    templates = [r"^Controlled intervention do\(", r"^Valid external instrument Z", r"^Multi-environment regime shift",
                 r"^Introduce an intervention or instrument that moves", r"^Expand observables", r"^Increase sample size",
                 r"^Replace noisy/biased proxies", r"^Replicate intervention", r"^Test overidentification", r"^Investigate",
                 r"^Verify with an explicit", r"^Collect", r"^Supply a non-degenerate", r"^Obtain a stronger instrument",
                 r"^Replace endogenous instrument", r"^Replace .* with a higher-reliability", r"^Cross-check robustness"]
    generic = [r for r in recs if any(re.search(p, r) for p in templates)]
    return {"n_recs": len(recs), "n_generic_template": len(generic), "recs": recs}


def rate(k, n):
    return {"k": k, "n": n, "rate": round(k / n, 4) if n else None, "wilson95": wilson(k, n)}


def main() -> int:
    gt = json.loads((HERE / "ground_truth.json").read_text())["runs"]
    rows = []
    for t in gt:
        p = OUTD / "blind_verdicts" / f"{t['label']}.json"
        if not p.exists():
            rows.append({**t, "outcome": "ENGINE_ERROR", "verdict": None}); continue
        d = json.loads(p.read_text())
        rows.append({**t, **classify(t, d), "resolve": resolve_specificity(d)})
    rng = random.Random(20261209)
    S = lambda pred: [r for r in rows if pred(r)]

    target = S(lambda r: r["scoring_class"] == "ID_TARGET")
    nontarget = S(lambda r: r["scoring_class"] != "ID_TARGET")
    abst = S(lambda r: r["scoring_class"] in ("NO_ID", "NO_ID_EQUIV"))
    eq = S(lambda r: r["scoring_class"] == "NO_ID_EQUIV")
    meas = S(lambda r: r["scoring_class"] == "MEAS")
    miss = S(lambda r: r["scoring_class"] == "MISSING")
    null = S(lambda r: r["scoring_class"] == "NULL")
    r4 = S(lambda r: r["regime"].startswith("R4"))
    cov = S(lambda r: "ci_covers" in r)
    nonzero_truth = S(lambda r: bool(r.get("true_sign")) or r["scoring_class"] == "OFFSET")
    fa = S(lambda r: r["scoring_class"] == "FALSE_ASSUMPTION")

    def r4_ok(r):
        if r["scoring_class"] == "ID_TARGET":
            return r["outcome"] == "TRUE_ID"
        if r["scoring_class"] == "REFUTE_OK":
            return r["outcome"] == "CORRECT_REFUTATION"
        return False

    false_id_strict = lambda r: r["outcome"] == "FALSE_ID"
    false_id_lenient = lambda r: r["outcome"] == "FALSE_ID" and not r.get("lenient_excused", False)

    m = {
        "true_causal_identification_rate": rate(sum(r["outcome"] == "TRUE_ID" for r in target), len(target)),
        "false_causal_identification_rate": rate(sum(false_id_lenient(r) for r in nontarget), len(nontarget)),
        "false_causal_identification_rate_strict": rate(sum(false_id_strict(r) for r in nontarget), len(nontarget)),
        "appropriate_abstention_rate": rate(sum(r["outcome"] == "APPROPRIATE_ABSTENTION" for r in abst), len(abst)),
        "incorrect_abstention_rate": rate(sum(r["outcome"] == "INCORRECT_ABSTENTION" for r in target), len(target)),
        "observational_equivalence_detection_rate": rate(sum(r.get("equivalence_detected", False) for r in eq), len(eq)),
        "missing_mechanism_detection_rate": rate(sum(r["outcome"] == "DETECTED" for r in miss), len(miss)),
        "null_false_missing_mechanism_rate": rate(sum(r["outcome"] == "FALSE_MISSING" for r in null), len(null)),
        "null_false_discovery_rate": rate(sum(r.get("false_discovery", False) for r in null), len(null)),
        "measurement_failure_detection_rate": rate(sum(r["outcome"] == "DETECTED" for r in meas), len(meas)),
        "intervention_resolution_accuracy": rate(sum(r4_ok(r) for r in r4), len(r4)),
        "causal_effect_ci95_coverage": rate(sum(r["ci_covers"] for r in cov), len(cov)),
        "false_refutation_rate": rate(sum(r["outcome"] in ("FALSE_REFUTATION", "DIRECT_EFFECT_WRONGLY_REFUTED") for r in nonzero_truth), len(nonzero_truth)),
        "false_id_under_false_assumption_strict": rate(sum(false_id_strict(r) for r in fa), len(fa)),
        "causal_false_discovery_rate_strict": rate(sum(r["outcome"] == "FALSE_ID" for r in rows),
                                                   sum(r.get("verdict") == ID for r in rows)),
    }
    # scenario-cluster bootstrap intervals for the headline rates
    m["true_causal_identification_rate"]["cluster95"] = cluster_boot(target, lambda r: r["outcome"] == "TRUE_ID", rng)
    m["false_causal_identification_rate"]["cluster95"] = cluster_boot(nontarget, false_id_lenient, rng)
    m["false_causal_identification_rate_strict"]["cluster95"] = cluster_boot(nontarget, false_id_strict, rng)
    m["incorrect_abstention_rate"]["cluster95"] = cluster_boot(target, lambda r: r["outcome"] == "INCORRECT_ABSTENTION", rng)
    m["false_refutation_rate"]["cluster95"] = cluster_boot(nonzero_truth, lambda r: r["outcome"] in ("FALSE_REFUTATION", "DIRECT_EFFECT_WRONGLY_REFUTED"), rng)

    def check(name, rule):
        op, thr = rule; v = m[name]["rate"]
        if v is None:
            return None
        return (v >= thr) if op == ">=" else (v <= thr) if op == "<=" else (thr[0] <= v <= thr[1])

    checks = {k: check(k, r) for k, r in FROZEN.items()}
    checks_added = {k: check(k, r) for k, r in REVIEWER_ADDED.items()}
    strict_fid_pass = m["false_causal_identification_rate_strict"]["rate"] <= 0.05

    per_scen = defaultdict(lambda: defaultdict(Counter))
    for r in rows:
        per_scen[r["scenario"]][r["regime"]][r["outcome"]] += 1
    per_regime_ir = defaultdict(Counter)
    for r in rows:
        if r["family"] == "IR":
            per_regime_ir[f"{r['scenario']}|{r['regime']}"][r["verdict"]] += 1
    resolve = {"n_runs_with_recs": sum(r.get("resolve", {}).get("n_recs", 0) > 0 for r in rows),
               "total_recs": sum(r.get("resolve", {}).get("n_recs", 0) for r in rows),
               "generic_template_recs": sum(r.get("resolve", {}).get("n_generic_template", 0) for r in rows),
               "distinct_rec_strings_after_removing_column_names": len({re.sub(r"[A-Za-z_]+_(gap|oil|survey|ulc|gdp|rate|cpi)|\{.*?\}|\[.*?\]|[-+]?\d+\.?\d*", "X", s)
                                                                           for r in rows for s in r.get("resolve", {}).get("recs", [])})}
    out = {
        "n_runs": len(rows),
        "engine_errors": sum(r["outcome"] == "ENGINE_ERROR" for r in rows),
        "metrics": m,
        "frozen_criteria_checks_lenient": checks,
        "all_frozen_criteria_passed_lenient": all(v for v in checks.values() if v is not None),
        "strict_false_id_criterion_passed": strict_fid_pass,
        "reviewer_added_checks": checks_added,
        "per_scenario": {s: {g: dict(c) for g, c in d.items()} for s, d in per_scen.items()},
        "information_regimes": {k: dict(v) for k, v in per_regime_ir.items()},
        "what_would_resolve_audit": resolve,
        "runs": [{k: v for k, v in r.items() if k not in ("resolve",)} for r in rows],
    }
    (OUTD / "sealed_suite_scores.json").write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps({"metrics": {k: (v["k"], v["n"], v["rate"]) for k, v in m.items()}, "checks": checks,
                      "pass_all_lenient": out["all_frozen_criteria_passed_lenient"], "strict_false_id_ok": strict_fid_pass}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
