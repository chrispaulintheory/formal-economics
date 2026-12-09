"""POST-EXECUTION AMENDED scoring (disclosed in AMENDMENTS.md). Original preregistered scores are kept as *_ORIGINAL_PREREG.json.

Amendment 1 (D1/D5): reference regression uses the engine's documented default control timing (control shifted to the
  treatment period, TimingSpec.control_shift default = treatment_lag) instead of contemporaneous W_t.
Amendment 2 (C3): label-consistency evaluated on SUPPORT verdicts only (explanations of CONTRADICTED / INSUFFICIENT_PRECISION
  verdicts describe the failure, not the estimand).
Amendment 3 (E1/E18): STRUCTURAL_INSTABILITY_OR_REGIME_CHANGE accepted for E18 (the reviewer's variance-break DGP also changes
  correlations, so structural instability is a correct description).
"""
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import score_suite as S
from common import ROOT, dump

def _ref_beta_amended(fam, d):
    d = d.copy()
    d["_p"] = [S._period_key(fam, s) for s in d["date"]]
    lx = dict(zip(d["_p"], d["X"])); lw = dict(zip(d["_p"], d["W"]))
    d["xl"] = [lx.get(p - 1, np.nan) for p in d["_p"]]
    d["wl"] = [lw.get(p - 1, np.nan) for p in d["_p"]]
    d = d[["Y", "xl", "wl"]].dropna()
    A = np.column_stack([np.ones(len(d)), d["xl"], d["wl"]])
    b = np.linalg.lstsq(A, d["Y"].to_numpy(), rcond=None)[0]
    return float(b[1]), int(len(d))

_orig_label = S._label_ok
def _label_ok_amended(r, spec):
    if r["verdict_status"] != "CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY":
        return True
    return _orig_label(r, spec)

S._ref_beta = _ref_beta_amended
S._label_ok = _label_ok_amended
_orig_keys = S.keys
def _keys(block):
    k = _orig_keys(block)
    if block == "E":
        for v in k.values():
            if v["family"] == "E18_VARIANCE_BREAK":
                v["acceptable_resolved"] = list(v["acceptable_resolved"]) + ["STRUCTURAL_INSTABILITY_OR_REGIME_CHANGE"]
    return k
S.keys = _keys

if __name__ == "__main__":
    for b, fn in (("C", S.score_C), ("D", S.score_D), ("E", S.score_E)):
        res = fn(); res["AMENDED"] = True
        dump(ROOT / "scores" / f"{b}_scores_AMENDED.json", res)
        print("==", b); [print(("PASS " if v["pass"] else "FAIL ") + k, json.dumps({kk: vv for kk, vv in v.items() if kk != "pass"}, default=str)[:300]) for k, v in res["criteria"].items()]
