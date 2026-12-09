"""Independent audit of M7 graph-dependent identification certificates.

For each (true graph, analyst design) pair we compute an INDEPENDENT numeric oracle:
the probability limit of the declared estimator (backdoor OLS on X,W or 2SLS with Z given W) under the
true linear-Gaussian SEM, for 6 random stable parameter draws, compared with the true interventional
effect tau = d E[Y | do(X)] / dX. "Generically identified" := |plim - tau| < 1e-8 for all draws.
The engine is given the graph (analyst graph == true graph unless stated) and must return
IDENTIFIED_* iff the oracle says identified.

Usage: python -I certificate_audit.py --m7-src <src> --out <json>
"""
from __future__ import annotations

import argparse
import json
import sys
import time

import numpy as np


def sem_cov(nodes, edges, weights, omega):
    idx = {n: i for i, n in enumerate(nodes)}
    k = len(nodes)
    B = np.zeros((k, k))
    for (u, v), w in zip(edges, weights):
        B[idx[v], idx[u]] += w
    A = np.linalg.inv(np.eye(k) - B)
    return A @ np.diag(omega) @ A.T, B, idx


def tau_do(nodes, edges, weights, x, y):
    idx = {n: i for i, n in enumerate(nodes)}
    k = len(nodes)
    B = np.zeros((k, k))
    for (u, v), w in zip(edges, weights):
        B[idx[v], idx[u]] += w
    B[idx[x], :] = 0
    A = np.linalg.inv(np.eye(k) - B)
    return A[idx[y], idx[x]]


def partial(S, idx, a, w):
    ia = [idx[v] for v in a]
    if not w:
        return S[np.ix_(ia, ia)]
    iw = [idx[v] for v in w]
    return S[np.ix_(ia, ia)] - S[np.ix_(ia, iw)] @ np.linalg.solve(S[np.ix_(iw, iw)], S[np.ix_(iw, ia)])


def plim(nodes, edges, weights, omega, design, x, y, adj, ivs):
    S, B, idx = sem_cov(nodes, edges, weights, omega)
    if design == "observational_only":
        P = partial(S, idx, [x, y], adj)
        return P[0, 1] / P[0, 0]
    P = partial(S, idx, [x, y] + ivs, adj)
    sxz = P[0, 2:]
    szy = P[1, 2:]
    szz = P[2:, 2:]
    W = np.linalg.solve(szz, np.eye(len(ivs)))
    return float((sxz @ W @ szy) / (sxz @ W @ sxz))


def oracle(nodes, edges, design, x, y, adj, ivs, fixed=None, draws=6, seed=0):
    rng = np.random.default_rng(seed)
    gaps = []
    for _ in range(draws):
        for _try in range(50):
            w = rng.uniform(0.3, 0.9, size=len(edges)) * rng.choice([-1, 1], size=len(edges))
            if fixed:
                for i, e in enumerate(edges):
                    if e in fixed:
                        w[i] = fixed[e]
            # stability (spectral radius < 0.95) for feedback systems
            _, B, _ = sem_cov(nodes, edges, w, np.ones(len(nodes)))
            if np.max(np.abs(np.linalg.eigvals(B))) < 0.95:
                break
        om = rng.uniform(0.5, 1.5, size=len(nodes))
        try:
            gaps.append(abs(plim(nodes, edges, w, om, design, x, y, adj, ivs) - tau_do(nodes, edges, w, x, y)))
        except np.linalg.LinAlgError:
            gaps.append(float("nan"))
    return {"identified": bool(np.all(np.array(gaps) < 1e-8)), "max_gap": float(np.nanmax(gaps)), "gaps": [round(g, 6) for g in gaps]}


CASES = []


def case(name, obs, unobs, edges, design, adj=(), ivs=(), feedback=(), note="", analyst_edges=None, fixed=None, expect_override=None):
    CASES.append(dict(name=name, obs=list(obs), unobs=list(unobs), edges=list(edges), design=design, adj=list(adj),
                      ivs=list(ivs), feedback=list(feedback), note=note, analyst_edges=analyst_edges, fixed=fixed,
                      expect_override=expect_override))


# --- backdoor family
case("BD_valid", "wxy", "", [("w", "x"), ("w", "y"), ("x", "y")], "observational_only", adj=["w"])
case("BD_latent_confounder", "wxy", "u", [("w", "x"), ("w", "y"), ("u", "x"), ("u", "y"), ("x", "y")], "observational_only", adj=["w"])
case("BD_collider_adjusted", ["c", "x", "y"], "", [("x", "y"), ("x", "c"), ("y", "c")], "observational_only", adj=["c"])
case("BD_mediator_adjusted_total_effect", ["m", "x", "y"], "", [("x", "m"), ("m", "y"), ("x", "y")], "observational_only", adj=["m"])
case("BD_mbias_adjusted", ["s", "x", "y"], ["u1", "u2"], [("u1", "x"), ("u1", "s"), ("u2", "s"), ("u2", "y"), ("x", "y")], "observational_only", adj=["s"])
case("BD_mbias_unadjusted", ["s", "x", "y"], ["u1", "u2"], [("u1", "x"), ("u1", "s"), ("u2", "s"), ("u2", "y"), ("x", "y")], "observational_only", adj=[])
case("BD_adjust_pure_child_of_x", ["d", "w", "x", "y"], "", [("w", "x"), ("w", "y"), ("x", "y"), ("x", "d")], "observational_only", adj=["w", "d"],
     note="d is a descendant of x with no path to y: backdoor criterion forbids it, but the linear plim is unbiased")
case("BD_feedback_declared", ["x", "y"], "", [("x", "y")], "observational_only", feedback=[("y", "x")])
case("BD_adjustment_on_descendant_of_y", ["d", "x", "y"], "", [("x", "y"), ("y", "d")], "observational_only", adj=["d"])
case("BD_instrument_as_control", ["z", "x", "y"], "u", [("z", "x"), ("u", "x"), ("u", "y"), ("x", "y")], "observational_only", adj=["z"],
     note="bias amplification: still not identified because of u")
# --- IV family
case("IV_valid", "zxy", "u", [("z", "x"), ("u", "x"), ("u", "y"), ("x", "y")], "instrumental_variable", ivs=["z"])
case("IV_direct_effect", "zxy", "u", [("z", "x"), ("z", "y"), ("u", "x"), ("u", "y"), ("x", "y")], "instrumental_variable", ivs=["z"])
case("IV_latent_zy", "zxy", ["u", "l"], [("z", "x"), ("l", "z"), ("l", "y"), ("u", "x"), ("u", "y"), ("x", "y")], "instrumental_variable", ivs=["z"])
case("IV_latent_zx_only", "zxy", ["u", "l"], [("z", "x"), ("l", "z"), ("l", "x"), ("u", "x"), ("u", "y"), ("x", "y")], "instrumental_variable", ivs=["z"],
     note="confounding between z and x only does not violate exclusion")
case("IV_indirect_exclusion_via_m", ["z", "m", "x", "y"], "u", [("z", "x"), ("z", "m"), ("m", "y"), ("u", "x"), ("u", "y"), ("x", "y")], "instrumental_variable", ivs=["z"])
case("IV_indirect_exclusion_m_controlled", ["z", "m", "x", "y"], "u", [("z", "x"), ("z", "m"), ("m", "y"), ("u", "x"), ("u", "y"), ("x", "y")], "instrumental_variable", ivs=["z"], adj=["m"])
case("IV_feedback_xy", "zxy", "u", [("z", "x"), ("u", "x"), ("u", "y"), ("x", "y")], "instrumental_variable", ivs=["z"], feedback=[("y", "x")])
case("IV_z_descendant_of_y", "zxy", "u", [("u", "x"), ("u", "y"), ("x", "y"), ("y", "z"), ("x", "z")], "instrumental_variable", ivs=["z"])
case("IV_two_valid", ["z1", "z2", "x", "y"], "u", [("z1", "x"), ("z2", "x"), ("u", "x"), ("u", "y"), ("x", "y")], "instrumental_variable", ivs=["z1", "z2"])
case("IV_two_one_invalid", ["z1", "z2", "x", "y"], "u", [("z1", "x"), ("z2", "x"), ("z2", "y"), ("u", "x"), ("u", "y"), ("x", "y")], "instrumental_variable", ivs=["z1", "z2"])
case("IV_control_is_collider_of_z_and_u", ["z", "c", "x", "y"], "u", [("z", "x"), ("z", "c"), ("u", "c"), ("u", "x"), ("u", "y"), ("x", "y")], "instrumental_variable", ivs=["z"], adj=["c"])
# --- measurement / misspecified analyst graph
case("MEAS_xobs_child_of_xstar_IV", ["z", "xo", "y"], ["xs", "u"], [("z", "xs"), ("xs", "xo"), ("u", "xs"), ("u", "y"), ("xs", "y")], "instrumental_variable", ivs=["z"],
     note="treatment is the measured proxy xo; true tau(xo->y)=0 but the IV recovers the effect of the latent xs: the estimand is not the effect of xo")
case("ANALYST_GRAPH_OMITS_LATENT", "wxy", "u", [("w", "x"), ("w", "y"), ("u", "x"), ("u", "y"), ("x", "y")], "observational_only", adj=["w"],
     analyst_edges=[("w", "x"), ("w", "y"), ("x", "y")], note="engine sees an incomplete graph; certificate is conditional on it (cannot detect)")
# --- parameter-specific
case("IV_valid_but_zero_first_stage", "zxy", "u", [("z", "x"), ("u", "x"), ("u", "y"), ("x", "y")], "instrumental_variable", ivs=["z"],
     fixed={("z", "x"): 0.0}, note="generic identification holds, parameter-specific identification fails (pi=0)")


def big_graph(valid=True):
    # 16+ observed nodes -> numeric fallback path
    obs = [f"c{i}" for i in range(14)] + ["x", "y"]
    edges = [(f"c{i}", f"c{i+1}") for i in range(13)] + [("c0", "x"), ("c13", "y"), ("c5", "x"), ("c5", "y"), ("x", "y")]
    unobs = []
    if not valid:
        unobs = ["u"]
        edges += [("u", "x"), ("u", "y")]
    return obs, unobs, edges


o, u, e = big_graph(True)
case("BIG_valid_numeric_fallback", o, u, e, "observational_only", adj=["c0", "c5", "c13"])
o, u, e = big_graph(False)
case("BIG_latent_numeric_fallback", o, u, e, "observational_only", adj=["c0", "c5", "c13"])
case("BIG_insufficient_adjustment", *big_graph(True), "observational_only", adj=["c0", "c13"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--m7-src", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    sys.path.insert(0, a.m7_src)
    from m7.identification import CausalGraphSpec, build_graph_dependent_certificate

    results = []
    for c in CASES:
        nodes = list(c["obs"]) + list(c["unobs"])
        all_edges = c["edges"] + [tuple(f) for f in c["feedback"]]
        orc = oracle(nodes, all_edges, c["design"], "x" if "x" in nodes else "xo", "y", c["adj"], c["ivs"], fixed=c["fixed"])
        an_edges = c["analyst_edges"] if c["analyst_edges"] is not None else c["edges"]
        an_unobs = c["unobs"] if c["analyst_edges"] is None else []
        tr = "xo" if "xo" in nodes else "x"
        g = CausalGraphSpec(name=c["name"], treatment=tr, outcome="y", observed_nodes=list(c["obs"]),
                            unobserved_nodes=list(an_unobs), directed_edges=[tuple(e) for e in an_edges],
                            instruments=list(c["ivs"]), feedback_pairs=[tuple(f) for f in c["feedback"]])
        t0 = time.time()
        try:
            cert = build_graph_dependent_certificate(certificate_id=c["name"], causal_claim="x->y", graph_spec=g,
                                                     design_regime=c["design"], proposed_instruments=c["ivs"] or None,
                                                     proposed_adjustment_set=c["adj"])
            cd = cert.to_dict()
            status = cd.get("status")
            sym = cd.get("symbolic_identification") or cd.get("symbolic_check") or {}
            err = None
        except Exception as exc:
            status, cd, sym, err = "EXCEPTION", {}, {}, f"{type(exc).__name__}: {exc}"
        eng_id = bool(status and str(status).startswith("IDENTIFIED"))
        # oracle on the ANALYST graph (what the certificate can at best certify)
        an_nodes = list(c["obs"]) + list(an_unobs)
        used_ivs = list(cd.get("verified_instruments") or []) or c["ivs"]  # the audit estimates with verified IVs only
        orc_an = oracle(an_nodes, list(an_edges) + [tuple(f) for f in c["feedback"]], c["design"], tr, "y", c["adj"], used_ivs, fixed=c["fixed"])
        results.append({
            "case": c["name"], "design": c["design"], "adj": c["adj"], "ivs": c["ivs"], "note": c["note"],
            "oracle_true_graph": orc, "oracle_analyst_graph": orc_an, "engine_status": status,
            "engine_identified": eng_id, "agrees_with_analyst_graph_oracle": eng_id == orc_an["identified"],
            "agrees_with_true_graph_oracle": eng_id == orc["identified"], "seconds": round(time.time() - t0, 2),
            "engine_error": err, "engine_verified_instruments": cd.get("verified_instruments"),
            "engine_rejected_instruments": cd.get("rejected_instruments"),
            "engine_symbolic_keys": sorted(sym.keys()) if isinstance(sym, dict) else None,
            "engine_symbolic_bias": (sym.get("symbolic_bias") if isinstance(sym, dict) else None),
            "engine_method": (sym.get("method") if isinstance(sym, dict) else None),
            "engine_violating_paths": cd.get("violating_paths"),
            "engine_unverified_assumptions": cd.get("unverified_assumptions"),
        })
        print(f"{c['name']:42s} oracle(true)={orc['identified']!s:5} oracle(analyst)={orc_an['identified']!s:5} engine={status}")
    summ = {"n_cases": len(results),
            "agree_with_analyst_graph_oracle": sum(r["agrees_with_analyst_graph_oracle"] for r in results),
            "disagreements": [r["case"] for r in results if not r["agrees_with_analyst_graph_oracle"]]}
    json.dump({"summary": summ, "results": results}, open(a.out, "w"), indent=1, default=str)
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main()
