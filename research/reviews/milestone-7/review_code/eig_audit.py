"""Independent verification of M7 `compute_unbiased_eig`.

Oracle: I(H; Y) for linear-Gaussian SEM hypotheses with Gaussian edge priors (and an optional assumption-failure
mixture with a random violation edge), estimated by high-precision nested Monte Carlo using sufficient statistics
(zero-mean Gaussian: loglik depends on data only via the scatter matrix). Inner M=3000, outer N=3000 by default.
The oracle is written from scratch (own SEM algebra, own sampler) and does not import engine code.

Usage: python -I eig_audit.py --m7-src <src> --cli-dir <scripts dir> --out <json>
"""
from __future__ import annotations

import argparse
import copy
import json
import math
import sys
import time

import numpy as np
from scipy.special import logsumexp


# ------------------------------------------------------------------ oracle
def cov_of(hjson, edges_val, obs, do=None):
    nodes = hjson["scm"]["nodes"]
    idx = {n: i for i, n in enumerate(nodes)}
    k = len(nodes)
    B = np.zeros((k, k))
    for (u, v), w in edges_val.items():
        B[idx[v], idx[u]] += w
    d = np.array([hjson["scm"]["noise_sd"][n] ** 2 for n in nodes])
    if do:
        for t, (m, s) in do.items():
            B[idx[t], :] = 0
            d[idx[t]] = s ** 2
    A = np.linalg.inv(np.eye(k) - B)
    S = (A * d) @ A.T
    ii = [idx[o] for o in obs]
    return S[np.ix_(ii, ii)]


def draw_cov(hjson, rng, obs, do=None, viol=None, reliab=None):
    e = {tuple(k.split("->")): float(v) for k, v in hjson["scm"]["edges"].items()}
    psd = {tuple(k.split("->")): float(v) for k, v in hjson["scm"].get("edge_prior_sd", {}).items()}
    ev = {k: v + (rng.normal(0, psd[k]) if psd.get(k, 0) > 0 else 0.0) for k, v in e.items()}
    if viol:
        for k, s in viol.items():
            ev[k] = ev.get(k, 0.0) + rng.normal(0, s)
    S = cov_of(hjson, ev, obs, do)
    if reliab:
        for i, o in enumerate(obs):
            if o in reliab:
                S[i, i] = S[i, i] / reliab[o]
    return S


def oracle_mi(hyps, priors, obs, n, p_hold=1.0, viol=None, do=None, reliab=None, M=3000, N=3000, seed=0):
    rng = np.random.default_rng(seed)
    K = len(hyps)
    d = len(obs)
    # inner grids (joint over theta and, w.p. 1-p_hold, violation)
    inner_logdet, inner_inv, inner_logw = [], [], []
    for h in hyps:
        Ls, Is, Ws = [], [], []
        for m in range(M):
            fail = (rng.random() > p_hold) if p_hold < 1 else False
            S = draw_cov(h, rng, obs, do, viol if fail else None, reliab)
            Ls.append(np.linalg.slogdet(S)[1]); Is.append(np.linalg.inv(S))
        inner_logdet.append(np.array(Ls)); inner_inv.append(np.array(Is))
    lp = np.log(np.asarray(priors, float))
    vals = []
    cnt = np.random.default_rng(seed + 1).multinomial(N, priors)
    for k in range(K):
        for _ in range(cnt[k]):
            fail = (rng.random() > p_hold) if p_hold < 1 else False
            S = draw_cov(hyps[k], rng, obs, do, viol if fail else None, reliab)
            X = rng.multivariate_normal(np.zeros(d), S, size=n)
            T = X.T @ X
            lm = np.zeros(K)
            for j in range(K):
                ll = -0.5 * (n * (d * math.log(2 * math.pi) + inner_logdet[j]) + np.einsum("mij,ji->m", inner_inv[j], T))
                lm[j] = logsumexp(ll) - math.log(M)
            post = lp + lm - logsumexp(lp + lm)
            vals.append((post[k] - lp[k]) / math.log(2))
    v = np.array(vals)
    return float(v.mean()), float(v.std(ddof=1) / math.sqrt(len(v)))


# ------------------------------------------------------------------ hypothesis library (CLI JSON format)
def H(hid, edges, psd=None, noise=None, nodes=("u", "z", "p", "q")):
    nz = {n: 1.0 for n in nodes}
    nz.update(noise or {})
    return {"hypothesis_id": hid, "treatment": "p", "outcome": "q", "observable_variables": [n for n in nodes if not n.startswith("u")],
            "latent_variables": [n for n in nodes if n.startswith("u")],
            "scm": {"nodes": list(nodes), "edges": {f"{a}->{b}": w for (a, b), w in edges.items()}, "noise_sd": nz,
                    "edge_prior_sd": {f"{a}->{b}": s for (a, b), s in (psd or {}).items()}}}


def E(eid, obs, n, p_hold=None, viol=None, do=None, reliab=None):
    d = {"experiment_id": eid, "kind": "ADDITIONAL_OBSERVABLE", "observed_variables_after": obs, "sample_size_n": n,
         "feasibility": "HIGH", "cost_score": 0.1}
    if p_hold is not None:
        d["kind"] = "NATURAL_EXPERIMENT_IV"
        d["assumption_items"] = [{"assumption_id": "A_X", "category": "IDENTIFICATION", "prior_prob_holds": p_hold,
                                  "failure_mode": "direct_effect", "violation_edge_sd": {f"{a}->{b}": s for (a, b), s in (viol or {}).items()}}]
    if do:
        d["kind"] = "EXOGENOUS_INTERVENTION"
        d["do_interventions"] = {k: list(v) for k, v in do.items()}
    if reliab:
        d["measurement_reliability"] = reliab
    return d


PSD = 0.10
HA = H("HA", {("u", "p"): 0.7, ("p", "q"): -0.5, ("u", "z"): 0.8}, psd={("p", "q"): PSD, ("u", "p"): PSD})
HB = H("HB", {("u", "p"): 0.7, ("p", "q"): 0.1, ("u", "q"): -0.73, ("u", "z"): 0.8}, psd={("p", "q"): PSD, ("u", "q"): PSD})
HA_ren = copy.deepcopy(HA)  # renamed latent: u -> u_alt (observationally identical)
HA_ren["hypothesis_id"] = "HA_renamed"
HA_ren["scm"]["nodes"] = ["u_alt", "z", "p", "q"]
HA_ren["scm"]["edges"] = {k.replace("u->", "u_alt->"): v for k, v in HA["scm"]["edges"].items()}
HA_ren["scm"]["edge_prior_sd"] = {k.replace("u->", "u_alt->"): v for k, v in HA["scm"]["edge_prior_sd"].items()}
HA_ren["scm"]["noise_sd"] = {("u_alt" if k == "u" else k): v for k, v in HA["scm"]["noise_sd"].items()}
HA_ren["latent_variables"] = ["u_alt"]
HA_zero = copy.deepcopy(HA)  # adds an explicit zero-weight edge with zero prior sd (same distribution)
HA_zero["hypothesis_id"] = "HA_zero_edge"
HA_zero["scm"]["edges"]["z->q"] = 0.0
HA_near = copy.deepcopy(HA)
HA_near["hypothesis_id"] = "HA_near"
HA_near["scm"]["edges"]["p->q"] = -0.47
# Markov-equivalent pair over observables (p,q) with no latent: p->q vs q->p with matched covariance, no priors
ME1 = H("ME_pq", {("p", "q"): 0.6}, nodes=("p", "q"), noise={"p": 1.0, "q": 0.8})
# q->p: Var(q)=0.36+0.64=1.0, Cov=0.6 -> p = 0.6 q + e, Var(e)=1-0.36=0.64
ME2 = H("ME_qp", {("q", "p"): 0.6}, nodes=("q", "p"), noise={"q": 1.0, "p": 0.8})
ME1p = H("ME_pq_prior", {("p", "q"): 0.6}, psd={("p", "q"): 0.1}, nodes=("p", "q"), noise={"p": 1.0, "q": 0.8})
ME2p = H("ME_qp_prior", {("q", "p"): 0.6}, psd={("q", "p"): 0.1}, nodes=("q", "p"), noise={"q": 1.0, "p": 0.8})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--m7-src", required=True)
    ap.add_argument("--cli-dir", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args()
    sys.path.insert(0, a.m7_src)
    sys.path.append(a.cli_dir)
    import run_m7_blind_interface as C
    from m7.experiments.designer import compute_unbiased_eig

    Mo = 800 if a.quick else 3000

    def eng(hs, exp, priors=None, outer=48, inner=40, seed=2026, mixture=True):
        hyps = [C._parse_hypothesis(h) for h in hs]
        ex = C._parse_experiment(exp)
        pr = np.array(priors if priors else [1.0 / len(hs)] * len(hs))
        t = time.time()
        r = compute_unbiased_eig(ex, hyps, pr, n_mc_outer=outer, n_param_inner=inner, seed=seed, include_assumption_mixture=mixture)
        r["seconds"] = round(time.time() - t, 2)
        return r

    out = {}

    def rec(name, hs, exp, priors=None, p_hold=1.0, viol=None, do=None, reliab=None, seeds=(2026, 7, 99, 1234, 555), outer=48, inner=40):
        pr = priors if priors else [1.0 / len(hs)] * len(hs)
        obs = exp["observed_variables_after"]
        o_nom = oracle_mi(hs, pr, obs, exp["sample_size_n"], 1.0, None, do, reliab, M=Mo, N=Mo)
        o_rob = oracle_mi(hs, pr, obs, exp["sample_size_n"], p_hold, viol, do, reliab, M=Mo, N=Mo) if p_hold < 1 else o_nom
        er = [eng(hs, exp, pr, outer, inner, s) for s in seeds]
        out[name] = {
            "oracle_nominal_bits": round(o_nom[0], 4), "oracle_nominal_se": round(o_nom[1], 4),
            "oracle_robust_bits": round(o_rob[0], 4), "oracle_robust_se": round(o_rob[1], 4),
            "engine_nominal_bits_by_seed": [r["nominal_eig_bits"] for r in er],
            "engine_robust_bits_by_seed": [r["assumption_robust_eig_bits"] for r in er],
            "engine_reported_se": [r["nominal_mc_se_bits"] for r in er],
            "engine_identical_shortcut": [r.get("identical_hypotheses_detected") for r in er],
            "engine_zero_clamp": [r.get("statistically_indistinguishable_from_zero_mc") for r in er],
            "outer": outer, "inner": inner,
        }
        print(name, json.dumps(out[name]), flush=True)

    e3 = E("E_pqz", ["p", "q", "z"], 100)
    # 1. identical / equivalent / near-identical
    rec("identical_HA_HA", [HA, copy.deepcopy(HA) | {"hypothesis_id": "HA2"}], e3)
    rec("renamed_latent_HA_vs_HA_renamed", [HA, HA_ren], e3)
    rec("zero_edge_HA_vs_HA_zero_edge", [HA, HA_zero], e3)
    rec("near_identical_HA_vs_HA_near", [HA, HA_near], e3)
    rec("markov_equiv_no_prior", [ME1, ME2], E("E_pq", ["p", "q"], 100))
    rec("markov_equiv_with_prior", [ME1p, ME2p], E("E_pq", ["p", "q"], 100))
    # 2. distinct hypotheses, convergence & sample size
    for n in (30, 100, 300):
        rec(f"distinct_HA_HB_n{n}", [HA, HB], E("E_pqz", ["p", "q", "z"], n))
    rec("distinct_HA_HB_n100_unequal_prior_0.9", [HA, HB], e3, priors=[0.9, 0.1])
    rec("relabel_order_HB_HA", [HB, HA], e3)
    rec("duplicate_HA_HA_HB", [HA, copy.deepcopy(HA) | {"hypothesis_id": "HA2"}, HB], e3)
    rec("measurement_degraded_q_rel0.4", [HA, HB], E("E_pqz", ["p", "q", "z"], 100, reliab={"q": 0.4}), reliab={"q": 0.4})
    rec("intervention_do_p", [HA, HB], E("E_do", ["p", "q", "z"], 100, do={"p": (0.0, 1.0)}), do={"p": (0.0, 1.0)})
    # 3. assumption-mixture (robust) EIG vs oracle, and inner-draw convergence
    viol = {("z", "q"): 0.6}
    ex_iv = E("E_iv", ["p", "q", "z"], 100, p_hold=0.6, viol=viol)
    rec("robust_iv_phold0.6_default_draws", [HA, HB], ex_iv, p_hold=0.6, viol=viol)
    rec("robust_iv_phold0.6_inner400", [HA, HB], ex_iv, p_hold=0.6, viol=viol, inner=400, outer=96, seeds=(2026, 7, 99))
    ex_iv9 = E("E_iv", ["p", "q", "z"], 100, p_hold=0.9, viol=viol)
    rec("robust_iv_phold0.9_default_draws", [HA, HB], ex_iv9, p_hold=0.9, viol=viol)
    json.dump(out, open(a.out, "w"), indent=1)


if __name__ == "__main__":
    main()
