"""Reviewer probes of the M7.1 Anderson-Rubin set for k_Z >= 2 (bounded / unbounded / disjoint / empty).

python -I ar_set_probes.py --m71-src <research/milestone-7.1/src> --out <json>
Independent reference: robust AR statistic on a wide grid (+/-200) plus the analytic limit as beta -> +/-inf
(set is unbounded iff g_x' V_xx^{-1} g_x < crit). Not preregistered: exploratory, labelled as such in the report.
"""
import argparse, json, sys
import numpy as np
from scipy.stats import f as f_dist


def ref_ar(y, x, Z, alpha=0.05):
    n, k = Z.shape
    W = np.column_stack([np.ones(n), Z]); P = np.linalg.pinv(W.T @ W); dfr = n - k - 1
    crit = k * f_dist.ppf(1 - alpha, k, dfr)
    def parts(v):
        b = P @ W.T @ v; return b[1:], v - W @ b
    gy, ey = parts(y); gx, ex = parts(x); s = n / dfr
    V = lambda a, b: (P @ ((W * a[:, None]).T @ (W * b[:, None]) * s) @ P)[1:, 1:]
    Vyy, Vxx, Vyx = V(ey, ey), V(ex, ex), V(ey, ex)
    def stat(b0):
        g = gy - b0 * gx; Vb = Vyy - b0 * (Vyx + Vyx.T) + b0 * b0 * Vxx
        return float(g @ np.linalg.solve(Vb, g))
    def stat_vec(B):  # vectorised over a grid of beta values (k_Z x k_Z solves batched)
        G = gy[None, :] - B[:, None] * gx[None, :]
        VB = Vyy[None] - B[:, None, None] * (Vyx + Vyx.T)[None] + (B ** 2)[:, None, None] * Vxx[None]
        return np.einsum("ij,ij->i", G, np.linalg.solve(VB, G[..., None])[..., 0])
    lim = float(gx @ np.linalg.solve(Vxx, gx))
    grid = np.linspace(-200, 200, 80001); acc = stat_vec(grid) <= crit
    return {"unbounded": lim < crit, "empty": (not acc.any()) and lim >= crit, "transitions": int(np.abs(np.diff(acc.astype(int))).sum()),
            "lo": float(grid[acc].min()) if acc.any() else None, "hi": float(grid[acc].max()) if acc.any() else None, "contains0": stat(0.0) <= crit}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--m71-src", required=True); ap.add_argument("--out", required=True); a = ap.parse_args()
    sys.path.insert(0, a.m71_src)
    from m7.estimation.estimators import anderson_rubin_confidence_set
    rng = np.random.default_rng(20261209)
    rows, n = [], 400
    for i in range(3000):
        pi1, pi2 = rng.uniform(-0.15, 0.15, 2); d2 = rng.choice([0.0, 0.0, 0.3, 0.8]); beta = rng.uniform(-1, 1)
        U, Z1, Z2 = rng.normal(size=(3, n)); X = pi1 * Z1 + pi2 * Z2 + 0.8 * U + rng.normal(size=n)
        Y = beta * X + d2 * Z2 + 0.8 * U + rng.normal(size=n)
        Z = np.column_stack([Z1, Z2]); e = anderson_rubin_confidence_set(Y, X, Z, np.ones((n, 1)))
        r = ref_ar(Y, X, Z)
        rows.append({"i": i, "pi": [round(pi1, 3), round(pi2, 3)], "direct_Z2": d2, "beta": round(beta, 3),
                     "eng_bounded": e.get("bounded"), "eng_empty": e.get("empty_set"), "eng_disjoint": e.get("disjoint"), "eng_ci": e.get("ar_ci"),
                     "eng_excl0": e.get("excludes_zero"), "ref": r})
    def cnt(f): return int(sum(1 for r in rows if f(r)))
    summ = {
        "n": len(rows),
        "ref_unbounded": cnt(lambda r: r["ref"]["unbounded"]),
        "engine_bounded_when_ref_unbounded": cnt(lambda r: r["ref"]["unbounded"] and r["eng_bounded"] and not r["eng_empty"]),
        "engine_excludes0_when_ref_contains0": cnt(lambda r: r["eng_excl0"] and r["ref"]["contains0"]),
        "ref_empty": cnt(lambda r: r["ref"]["empty"]),
        "engine_empty": cnt(lambda r: r["eng_empty"]),
        "engine_empty_flagged_bounded_and_excludes0": cnt(lambda r: r["eng_empty"] and r["eng_bounded"] and r["eng_excl0"]),
        "ref_disjoint_bounded(transitions>2)": cnt(lambda r: r["ref"]["transitions"] > 2),
        "engine_disjoint": cnt(lambda r: r["eng_disjoint"]),
    }
    bad = [r for r in rows if (r["ref"]["unbounded"] and r["eng_bounded"] and not r["eng_empty"]) or (r["eng_excl0"] and r["ref"]["contains0"])][:10]
    json.dump({"summary": summ, "examples_disagreement": bad, "examples_empty": [r for r in rows if r["eng_empty"]][:5]}, open(a.out, "w"), indent=1, default=str)
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main()
