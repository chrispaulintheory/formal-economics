"""Discovery demo (Milestone 3): enumerate every model that can be assembled from the block
library, classify each one exactly, and induce the shortest block-level rules that separate
the classes. Nothing is fitted to data; the 'discoveries' are theorems about the model space.

Usage: python3 -I discovery/enumerate_closures.py   -> discovery/closures.json, prints rules
Classes (algebraic layer, exact):
  overdetermined  - Groebner basis {1}: no solution even complex (inconsistent closure)
  determinate     - consistent and structurally exactly determined (equations matched 1-1)
  underdetermined - consistent with free unknowns (indeterminacy)
"""
import itertools, json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "models"), os.path.join(HERE, "..", "debugger")]
import blocks, debugger as dbg

SLOTS = {
    "fiscal": {"active_all": ["FISCAL_ACTIVE_EARLY", "FISCAL_ACTIVE_LATE", "TERMINAL"],
               "active_early_passive_late": ["FISCAL_ACTIVE_EARLY", "TERMINAL"],
               "tax_rule": ["TAX_RULE"],
               "tax_rule_terminal": ["TAX_RULE", "TERMINAL"]},
    "monetary": {"peg": ["PEG"], "taylor": ["TAYLOR"]},
    "households": {"euler": ["EULER"], "sfc": ["CONSFN"]},
    "prices": {"flex_endowment": ["ENDOWMENT", "WAGES_FIXED"],
               "sticky_pc": ["STICKY_PC", "WAGES_FIXED"],
               "conflict_predet": ["PRICES_CONFLICT", "WAGES_CONFLICT"],
               "conflict_demand": ["PRICES_CONFLICT_DEMAND", "WAGES_CONFLICT"]},
    "horizon": {"open": [], "output_returns": ["TERMINAL_OUTPUT"]},
}
BASE = ["BUDGET", "GOODS"]

def main():
    D = dbg.Debugger(blocks.make_blocks())
    rows = []
    t0 = time.time()
    for combo in itertools.product(*[SLOTS[k].items() for k in SLOTS]):
        choice = {k: c[0] for k, c in zip(SLOTS, combo)}
        names = BASE + [b for c in combo for b in c[1]]
        if choice["prices"] == "flex_endowment" and choice["horizon"] == "output_returns":
            continue  # TERMINAL_OUTPUT duplicates ENDOWMENT
        st = D.structure(names)
        cons = D.eq_sat(names)
        cls = ("overdetermined" if not cons else
               "underdetermined" if st["free_unknowns"] else
               "determinate" if st["surplus_equations"] == 0 else "consistent_knife_edge")
        rows.append(dict(choice=choice, blocks=names, cls=cls, surplus=st["surplus_equations"], free=st["free_unknowns"]))
    json.dump(rows, open(os.path.join(HERE, "closures.json"), "w"), indent=1)
    from collections import Counter
    print(f"{len(rows)} models classified in {time.time()-t0:.1f}s:", dict(Counter(r['cls'] for r in rows)))
    # Rule induction: smallest conjunctions of slot choices that imply a class (100% precision, support >= 2)
    feats = sorted({(k, v) for r in rows for k, v in r["choice"].items()})
    rules = []
    for size in (1, 2, 3):
        for conj in itertools.combinations(feats, size):
            if len({k for k, _ in conj}) < size:
                continue
            match = [r for r in rows if all(r["choice"][k] == v for k, v in conj)]
            if len(match) < 2:
                continue
            classes = {r["cls"] for r in match}
            if len(classes) == 1:
                c = classes.pop()
                if any(set(prev) <= set(conj) and pc == c for prev, pc, _ in rules):
                    continue  # implied by a shorter rule
                rules.append((conj, c, len(match)))
    print("Induced rules (exact over the enumerated space):")
    for conj, c, n in rules:
        print("  IF " + " AND ".join(f"{k}={v}" for k, v in conj) + f"  THEN {c}   (n={n})")
    json.dump([dict(conditions=[list(x) for x in conj], cls=c, support=n) for conj, c, n in rules],
              open(os.path.join(HERE, "rules.json"), "w"), indent=1)

if __name__ == "__main__":
    main()
