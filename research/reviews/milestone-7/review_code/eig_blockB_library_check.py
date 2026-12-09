"""Oracle vs engine EIG for the reviewer's Block-B 3-hypothesis library (spec copied, no truth), experiment E4 (IV proxy)
under the declared assumption mixture. Usage: python -I eig_blockB_library_check.py <spec.json> <m7 src> <cli dir> <out>"""
import json, sys, numpy as np
sys.path.insert(0, sys.argv[0].rsplit("/", 1)[0])
from eig_audit import oracle_mi
spec = json.load(open(sys.argv[1])); sys.path.insert(0, sys.argv[2]); sys.path.append(sys.argv[3])
import run_m7_blind_interface as C
from m7.experiments.designer import compute_unbiased_eig
hs = spec["hypotheses"]; hyps = [C._parse_hypothesis(h) for h in hs]
res = {}
for e in spec["candidate_experiments"]:
    if e["experiment_id"] not in ("E2", "E3", "E4"): continue
    ex = C._parse_experiment(e); obs = e["observed_variables_after"]; n = e["sample_size_n"]
    items = e.get("assumption_items", [])
    ph = items[0]["prior_prob_holds"] if items else 1.0
    viol = {tuple(k.split("->")): v for k, v in items[0].get("violation_edge_sd", {}).items()} if items else None
    if items and not viol:
        viol = None  # distortion-type violation (not modelled by oracle) -> oracle nominal only
    o_nom = oracle_mi(hs, [1/3]*3, obs, n, 1.0, None, M=2000, N=2000)
    o_rob = oracle_mi(hs, [1/3]*3, obs, n, ph, viol, M=2000, N=2000) if viol else (None, None)
    eng = {}
    for (outer, inner) in [(36, 30), (48, 40), (96, 200)]:
        rr = [compute_unbiased_eig(ex, hyps, np.ones(3)/3, n_mc_outer=outer, n_param_inner=inner, seed=s) for s in (1, 2, 3)]
        eng[f"{outer}x{inner}"] = {"nominal": [r["nominal_eig_bits"] for r in rr], "robust": [r["assumption_robust_eig_bits"] for r in rr]}
    res[e["experiment_id"]] = {"p_hold": ph, "oracle_nominal": o_nom, "oracle_robust": o_rob, "engine": eng}
    print(e["experiment_id"], json.dumps(res[e["experiment_id"]]), flush=True)
json.dump(res, open(sys.argv[4], "w"), indent=1)
