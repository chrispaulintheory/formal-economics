"""Run the frozen M7.1 engine on sealed blind inputs (reads data/ and specs/ only; never reads keys/).

python -I run_suite.py --block B|C|D|E|F|CAL --src <m7.1 src dir> --cli <run_m7_blind_interface.py> [--workers 8]

Calls the same public functions the blind CLI calls (run_epistemic_causal_audit, diagnose_model_inadequacy
with the CLI's library construction, update_hypotheses_sequentially with the CLI's hypothesis/experiment
parsers). Writes runs/<block>/<code>.jsonl.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys
import traceback
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(os.environ.get("M71S_ROOT", Path(__file__).resolve().parents[1]))
_G = {}


def _init(src, cli):
    sys.path.insert(0, src)
    spec = importlib.util.spec_from_file_location("m71cli", cli)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    _G["cli"] = mod


def _graph(d):
    from m7.identification import CausalGraphSpec
    return CausalGraphSpec(name=d.get("name", "G"), treatment=d["treatment"], outcome=d["outcome"],
                           observed_nodes=list(d["observed_nodes"]), unobserved_nodes=list(d.get("unobserved_nodes", [])),
                           directed_edges=[tuple(e) for e in d.get("directed_edges", [])], instruments=list(d.get("instruments", [])),
                           feedback_pairs=[tuple(p) for p in d.get("feedback_pairs", [])])


def _audit(df, spec):
    from m7.audit import run_epistemic_causal_audit
    from m7.identification import TimingSpec
    ts = TimingSpec.from_dict(spec.get("timing_spec"))
    res = run_epistemic_causal_audit(
        df=df, outcome_col=spec["outcome_col"], treatment_col=spec["treatment_col"], graph_spec=_graph(spec["graph"]),
        design_regime=spec.get("design_regime", "observational_only"), instrument_cols=spec.get("instrument_cols"),
        adjustment_set=spec.get("adjustment_set"), negative_control_col=spec.get("negative_control_col"),
        regime_col=spec.get("regime_col"), secondary_proxy_col=spec.get("secondary_proxy_col"), timing_spec=ts,
        sesoi_raw=spec.get("sesoi_raw"))
    v = res["verdict"]
    est = {k: val for k, val in (res.get("estimation") or {}).items() if k not in ("cinelli_hazlett", "conley_hansen_rossi")}
    w = v.get("warrant") or {}
    return {
        "verdict_status": v["verdict_status"], "effective_tier": v["effective_tier"], "explanation": v.get("explanation"),
        "validation_provenance": v.get("validation_provenance"), "claim_statement": (w.get("claim") or {}).get("statement"),
        "claim_estimand_summary": (w.get("claim") or {}).get("estimand_summary"),
        "warrant_estimation_estimand": (w.get("estimation") or {}).get("estimand"),
        "warrant_estimation_ci95": (w.get("estimation") or {}).get("ci95"),
        "warrant_temporal_metadata": (w.get("estimation") or {}).get("temporal_metadata"),
        "certificate_estimand": (res.get("certificate") or {}).get("causal_estimand"),
        "certificate_status": (res.get("certificate") or {}).get("status"),
        "estimation": est,
        "ci_checks": res.get("conditional_independence_checks"),
        "joint_rejections": res.get("joint_observable_implication_rejections"),
        "non_load_bearing": res.get("non_load_bearing_graph_misspecifications"),
        "assumption_ids": [a.get("assumption_id") for a in res.get("assumptions", [])],
        "assumption_status": {a.get("assumption_id"): a.get("status") for a in res.get("assumptions", [])},
        "contradicted": (res.get("dependency_graph_audit") or {}).get("contradicted_assumptions"),
    }


def _job_audit(args):
    block, code, spec_name, rep = args
    import pandas as pd
    spec = json.loads((ROOT / "specs" / block / spec_name).read_text())
    df = _G.setdefault(("df", block, code), pd.read_csv(ROOT / "data" / block / f"{code}.csv"))
    d = df[df["rep"] == rep].drop(columns=["rep"]).reset_index(drop=True)
    try:
        rec = _audit(d, spec)
        rec.update({"ok": True})
    except Exception as exc:  # recorded, never hidden
        rec = {"ok": False, "error": f"{type(exc).__name__}: {exc}", "tb": traceback.format_exc()[-1500:]}
    rec.update({"code": code, "spec": spec_name, "rep": rep})
    return rec


def _job_E(args):
    code, rep = args
    import pandas as pd
    from m7.inadequacy import diagnose_model_inadequacy
    cli = _G["cli"]
    lib = json.loads((ROOT / "specs" / "E" / "LIBRARY.json").read_text())
    df = _G.setdefault(("df", "E", code), pd.read_csv(ROOT / "data" / "E" / f"{code}.csv"))
    d = df[df["rep"] == rep].drop(columns=["rep"]).reset_index(drop=True)
    try:
        hyps = [cli._parse_hypothesis(h) for h in lib["hypotheses"]]
        obs = list(lib["observed_vars"])
        cm = {h.hypothesis_id: [h.scm.moments(obs)[1:]] for h in hyps}
        ff = {h.hypothesis_id: (lambda X_in, scm=h.scm: scm.fit_free_dag_correlation(X_in, obs)) for h in hyps}
        diag = diagnose_model_inadequacy(d, obs, cm, candidate_free_corr_fn=ff)
        keep = ("inadequate_fit", "nuisance_flags", "structural_omission_flag", "discriminating_nested_test_passed", "cause_resolved",
                "free_dag_refit_improves_fit", "simultaneous_causes", "competing_explanations", "classification",
                "structural_mechanism_inadequacy_suspected", "is_nuisance_only", "max_abs_lag1_autocorr", "n_eff", "note")
        rec = {k: diag.get(k) for k in keep}
        rec["ok"] = True
    except Exception as exc:
        rec = {"ok": False, "error": f"{type(exc).__name__}: {exc}", "tb": traceback.format_exc()[-1500:]}
    rec.update({"code": code, "rep": rep})
    return rec


def _upd(cli, lib, exp_id, df, prior_report, lineage):
    from m7.experiments import EvidenceLineageMetadata, update_hypotheses_sequentially
    hyps = [cli._parse_hypothesis(h) for h in lib["hypotheses"]]
    cands = {e["experiment_id"]: cli._parse_experiment(e) for e in lib["candidate_experiments"]}
    if prior_report:
        priors = prior_report.get("updated_posteriors")
        seen = prior_report.get("seen_dataset_fingerprints", [])
        ss = prior_report.get("seen_evidence_summaries", [])
    else:
        priors = {h.hypothesis_id: 1.0 / len(hyps) for h in hyps}
        seen, ss = [], []
    lin = EvidenceLineageMetadata.from_dict(lineage) if lineage else None
    return update_hypotheses_sequentially(hyps, priors, cands[exp_id], df, seen_dataset_fingerprints=seen,
                                          seen_evidence_summaries=ss, evidence_lineage=lin, seed=9999)


def _slim(u):
    keep = ("duplicate_evidence_rejected", "dependence_check", "within_dataset_duplication", "cross_round_regime_switch",
            "invalid_intervention_detected", "update_status", "prior_posteriors", "updated_posteriors", "top_hypothesis_id",
            "top_hypothesis_posterior", "tempering_disclosure", "n", "n_eff", "assumption_failure_favored", "dataset_fingerprint")
    out = {k: u.get(k) for k in keep}
    inad = u.get("inadequacy_diagnosis") or {}
    out["inadequacy_classification"] = inad.get("classification")
    out["inadequacy_cause_resolved"] = inad.get("cause_resolved")
    out["verdict_status"] = (u.get("verdict") or {}).get("verdict_status")
    return out


def _job_seq(args):
    block, code, rep = args
    import pandas as pd
    cli = _G["cli"]
    lib = json.loads((ROOT / "specs" / block / "LIBRARY.json").read_text())
    dd = ROOT / "data" / block / code
    width = 2 if block == "F" else 3
    try:
        meta = json.loads((ROOT / "specs" / block / f"{code}.json").read_text())[str(rep)] if block == "F" else {}
        d1 = pd.read_csv(dd / f"r{rep:0{width}d}_round1.csv")
        d2 = pd.read_csv(dd / f"r{rep:0{width}d}_round2.csv")
        u1 = _upd(cli, lib, "EXP_OBS", d1, None, meta.get("lineage_round1"))
        u2 = _upd(cli, lib, meta.get("experiment_round2", "EXP_OBS"), d2, u1, meta.get("lineage_round2"))
        rec = {"ok": True, "round1": _slim(u1), "round2": _slim(u2)}
    except Exception as exc:
        rec = {"ok": False, "error": f"{type(exc).__name__}: {exc}", "tb": traceback.format_exc()[-1500:]}
    rec.update({"code": code, "rep": rep})
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--block", required=True)
    ap.add_argument("--src", required=True)
    ap.add_argument("--cli", required=True)
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    out = ROOT / "runs" / a.block
    out.mkdir(parents=True, exist_ok=True)
    import pandas as pd
    jobs = []
    if a.block in ("B", "C", "D"):
        for sp in sorted((ROOT / "specs" / a.block).glob("*.json")):
            code = sp.stem.split("__")[0]
            reps = sorted(pd.read_csv(ROOT / "data" / a.block / f"{code}.csv", usecols=["rep"])["rep"].unique())
            jobs += [(a.block, code, sp.name, int(r)) for r in reps]
        fn = _job_audit
    elif a.block == "E":
        for p in sorted((ROOT / "data" / "E").glob("*.csv")):
            reps = sorted(pd.read_csv(p, usecols=["rep"])["rep"].unique())
            jobs += [(p.stem, int(r)) for r in reps]
        fn = _job_E
    else:
        for dd in sorted(p for p in (ROOT / "data" / a.block).iterdir() if p.is_dir()):
            reps = sorted({int(f.name[1:].split("_")[0]) for f in dd.glob("r*_round1.csv")})
            jobs += [(a.block, dd.name, r) for r in reps]
        fn = _job_seq
    results = {}
    with ProcessPoolExecutor(max_workers=a.workers, initializer=_init, initargs=(a.src, a.cli)) as ex:
        for rec in ex.map(fn, jobs, chunksize=4):
            results.setdefault(rec["code"], []).append(rec)
    for code, recs in results.items():
        with (out / f"{code}.jsonl").open("w") as fh:
            for r in recs:
                fh.write(json.dumps(r, sort_keys=True, default=str) + "\n")
    n_err = sum(1 for rs in results.values() for r in rs if not r.get("ok"))
    print(f"block {a.block}: {sum(len(v) for v in results.values())} runs, {n_err} errors")


if __name__ == "__main__":
    main()
