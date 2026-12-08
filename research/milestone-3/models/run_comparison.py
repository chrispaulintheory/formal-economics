"""Milestone 3 dynamic comparison: reproducible runs behind DYNAMIC_MODEL_COMPARISON.md.

Usage:  python3 -I models/run_comparison.py [section ...]
Sections: baseline joint sweep statics shapley   (default: all). Writes models/results/<section>.json.
Exact arithmetic throughout (sympy Rationals, Groebner bases); floats appear only in reports.
"""
import json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "debugger")]
import sympy as sp
import blocks
from blocks import MODELS, instance, R
import debugger as dbg

OUT = os.path.join(HERE, "results"); os.makedirs(OUT, exist_ok=True)
_D = {}


def D(**over):
    key = tuple(sorted((k, str(v)) for k, v in over.items()))
    if key not in _D:
        _D[key] = dbg.Debugger(blocks.make_blocks(instance(**over)))
    return _D[key]


def summary(res):
    out = dict(status=res.status, note=res.note)
    if res.status == "unique":
        out["solution"] = dbg.solution_floats(res)
    elif res.solutions:
        out["candidates"] = [{str(k): float(sp.re(sp.N(v, 20))) for k, v in s.items()} for s in res.solutions[:4]]
    if res.free:
        out["free_or_reasons"] = [str(x) for x in res.free][:10]
    return out


def save(name, obj):
    with open(os.path.join(OUT, name + ".json"), "w") as f:
        json.dump(obj, f, indent=1, default=str)
    print("wrote", name, flush=True)


def baseline():
    d = D(); out = {}
    for m, names in MODELS.items():
        t = time.time(); r = d.check(names)
        out[m] = dict(blocks=names, **summary(r), seconds=round(time.time() - t, 1),
                      structure=d.structure(names))
        print(m, r.status, round(time.time() - t, 1), flush=True)
    save("baseline", out)


def joint():
    d = D(); out = {}
    for m in ["JOINT_PREDET", "JOINT_DEMAND"]:
        names = MODELS[m]
        out[m] = dict(algebraic_consistent=d.eq_sat(names), deletion_mus=d.deletion_mus(names),
                      single_block_repairs=d.single_block_repairs(names), structure=d.structure(names))
        # If every block of the MUS is a single-block repair, every MUS contains every one of them,
        # so the MUS is unique.
        mus = out[m]["deletion_mus"]
        out[m]["mus_unique"] = bool(mus) and set(mus) <= set(out[m]["single_block_repairs"])
        print(m, out[m]["deletion_mus"], flush=True)
    names = MODELS["JOINT_DEMAND_OPEN"]
    out["JOINT_DEMAND_OPEN"] = dict(with_capacity=summary(d.check(names)),
                                    without_capacity=summary(d.check([n for n in names if n != "CAPACITY"])))
    save("joint", out)


def sweep():
    """Coexistence region of JOINT_DEMAND_OPEN: vary the final active surplus s3 (sbar[2])."""
    names = MODELS["JOINT_DEMAND_OPEN"]; nc = [n for n in names if n != "CAPACITY"]
    out = []
    for s3 in [50, 60, 65, 70, 75, 80, 90, 100]:
        t = time.time()
        d = D(sbar=(R(10), R(20), R(s3)))
        r = d.check(nc); row = dict(s3=s3, without_capacity=summary(r))
        if r.status == "unique":
            sol = row["without_capacity"]["solution"]
            row["max_Y"] = max(sol[f"Y{i}"] for i in (1, 2, 3))
            row["within_capacity"] = row["max_Y"] <= 100
        out.append(row); print("s3", s3, r.status, row.get("max_Y"), round(time.time() - t, 1), flush=True)
    save("sweep", out)


STATIC_MODELS = ["FTPL_FLEX", "FTPL_STICKY", "MMT_CONFLICT", "MMT_SFC"]
SHOCKS = {
    "transfer_date1": dict(transfer=(R(5), R(0), R(0))),
    "worker_target_up": dict(omega_w=R(7, 10)),
}


def statics():
    out = {}
    base = {m: D().check(MODELS[m]) for m in STATIC_MODELS}
    for sname, over in SHOCKS.items():
        out[sname] = {}
        for m in STATIC_MODELS:
            t = time.time(); r = D(**over).check(MODELS[m])
            row = dict(shocked=summary(r))
            if r.status == "unique" and base[m].status == "unique":
                b, s_ = dbg.solution_floats(base[m]), dbg.solution_floats(r)
                row["delta"] = {k: s_[k] - b[k] for k in b if abs(s_[k] - b[k]) > 1e-12}
            out[sname][m] = row; print(sname, m, r.status, round(time.time() - t, 1), flush=True)
    save("statics", out)


def shapley():
    """Why do FTPL_FLEX and MMT_SFC disagree about the date-1 price effect of a transfer?"""
    units = {
        "fiscal_rule": (["FISCAL_ACTIVE_EARLY", "FISCAL_ACTIVE_LATE", "TERMINAL"], ["TAX_RULE"]),
        "consumption": (["EULER"], ["CONSFN"]),
        "price_output": (["ENDOWMENT"], ["PRICES_CONFLICT_DEMAND", "CAPACITY"]),
        "wages": (["WAGES_FIXED"], ["WAGES_CONFLICT"]),
    }
    d0, d1 = D(), D(**SHOCKS["transfer_date1"])
    status = {}

    def concl(names):
        t0 = time.time()
        # Classify first with the fast exact layers; run the (slow) admissibility solver only on
        # models that are algebraically consistent and structurally determinate.
        st = d0.structure(names)
        if not d0.eq_sat(names):
            status["+".join(sorted(names))] = ("unsat (algebraic)", "")
            print("  shapley model", "+".join(sorted(set(names) - set(MODELS["FTPL_FLEX"]))) or "(FTPL_FLEX)", "unsat (algebraic)", flush=True)
            return None
        if st["free_unknowns"] or st["surplus_equations"]:
            status["+".join(sorted(names))] = (f"structurally {'under' if st['free_unknowns'] else 'over'}determined", "")
            print("  shapley model", "+".join(sorted(set(names) - set(MODELS["FTPL_FLEX"]))) or "(FTPL_FLEX)", "structurally not determinate", st["free_unknowns"], st["surplus_equations"], flush=True)
            return None
        a, b = d0.check(names), d1.check(names)
        print("  shapley model", "+".join(sorted(set(names) - set(MODELS["FTPL_FLEX"]))) or "(FTPL_FLEX)",
              a.status, b.status, round(time.time() - t0, 1), flush=True)
        status["+".join(sorted(names))] = (a.status, b.status)
        if a.status == "unique" and b.status == "unique":
            return dbg.solution_floats(b)["P1"] - dbg.solution_floats(a)["P1"]
        return None

    res = d0.attribute(MODELS["FTPL_FLEX"], units, concl)
    res["statuses"] = status
    save("shapley", res)


def kappa_zero():
    """Fidelity check: MMT_SFC with no same-period demand-pull (pure reverse-L below capacity)."""
    out = {}
    for label, over in [("base", {}), ("transfer_date1", SHOCKS["transfer_date1"])]:
        r = D(kappa=R(0), **over).check(MODELS["MMT_SFC"]); out[label] = summary(r)
        print("kappa0", label, r.status, flush=True)
    if out["base"]["status"] == out["transfer_date1"]["status"] == "unique":
        b, s_ = out["base"]["solution"], out["transfer_date1"]["solution"]
        out["delta"] = {k: s_[k] - b[k] for k in b if abs(s_[k] - b[k]) > 1e-12}
    save("kappa_zero", out)


if __name__ == "__main__":
    secs = sys.argv[1:] or ["baseline", "joint", "sweep", "statics", "shapley", "kappa_zero"]
    for s in secs:
        t = time.time(); globals()[s](); print(s, "done", round(time.time() - t, 1), flush=True)
