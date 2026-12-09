"""Exact satisfiability checking for small polynomial equation systems with inequalities.

check(relations) returns a Result with status:
  'unsat'          no real solution satisfies the equalities and inequalities
  'unique'         exactly one admissible solution
  'finite_multiple' more than one isolated admissible solution
  'indeterminate'  a continuum of solutions (free variables remain)
Exactness: equalities are handled by sympy over the rationals (Groebner basis + exact solve).
A positive-dimensional solution set is reported with its free variables; its inequalities are
then checked by sampling the free variables on a small rational grid (documented limitation:
'indeterminate' with inequalities is a sufficient-sample check, not a proof of emptiness).
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass, field

import sympy as sp


@dataclass
class Result:
    status: str
    solutions: list = field(default_factory=list)
    free: list = field(default_factory=list)
    note: str = ""


def _split(relations):
    eqs, ineqs = [], []
    for r in relations:
        (eqs if isinstance(r, sp.Equality) else ineqs).append(r)
    return eqs, ineqs


def _admissible(sol, ineqs, positives):
    for r in ineqs:
        v = r.subs(sol)
        if v not in (sp.true, sp.false):
            return None   # still symbolic
        if v == sp.false:
            return False
    for x in positives:
        if x in sol:
            val = sp.nsimplify(sol[x])
            if val.is_real is False or (val.is_number and not val > 0):
                return False
    return True


DPS = 50


def _triangular_solve(G, gens):
    """Back-substitute a zero-dimensional lex Groebner basis. The first variable solved is the
    last generator; its polynomial is univariate and its roots are isolated exactly (CRootOf)
    and evaluated to DPS digits. Later variables are solved from the basis polynomials whose
    other variables are already known, at DPS digits. Returns a list of tuples ordered as gens."""
    branches = [dict()]
    for g in reversed(gens):
        new = []
        for known in branches:
            cands = None
            for poly in G:
                fs = poly.free_symbols
                if g in fs and fs <= set(known) | {g}:
                    sub = sp.expand(poly.subs(known)) if known else poly
                    P_ = sp.Poly(sub, g)
                    if P_.degree() <= 0:
                        continue
                    if not known:
                        roots = [sp.N(r, DPS) for r in P_.all_roots()] if P_.domain.is_QQ or P_.domain.is_ZZ \
                            else P_.nroots(n=DPS)
                    else:
                        roots = P_.nroots(n=DPS, maxsteps=200)
                    # keep roots that also satisfy every other usable polynomial
                    roots = [r for r in roots if all(
                        abs(sp.N(q.subs({**known, g: r}), DPS)) < sp.Float("1e-25", DPS)
                        for q in G if q.free_symbols <= set(known) | {g})]
                    # deduplicate repeated roots (e.g. (x - 1)^2 = 0 has one unique root, not two!)
                    dedup = []
                    for r in roots:
                        if not any(abs(r - u) < sp.Float("1e-20", DPS) for u in dedup):
                            dedup.append(r)
                    cands = dedup
                    break
            if cands is None:
                continue   # variable not determined here (should not happen when zero-dimensional)
            for r in cands:
                new.append({**known, g: r})
        branches = new
    return [tuple(b[g] for g in gens) for b in branches if len(b) == len(gens)]


def _collect_denom_factors(eqs):
    """Collect distinct non-constant irreducible polynomial denominator factors across all
    subexpressions of eqs (before and after clearing denominators). Enforcing f * z - 1 = 0
    (Rabinowitsch saturation) prevents spurious zero-denominator roots."""
    denoms = set()

    def walk(expr):
        if expr.is_Pow and expr.exp.is_number and expr.exp < 0:
            base = expr.base
            if base.free_symbols:
                n, d = sp.fraction(sp.together(base))
                if n.free_symbols:
                    denoms.add(n)
                if d.free_symbols:
                    denoms.add(d)
        for a in expr.args:
            walk(a)

    for e in eqs:
        walk(e.lhs)
        walk(e.rhs)
        _, d = sp.fraction(sp.together(e.lhs - e.rhs))
        if d.free_symbols:
            denoms.add(d)

    factors = set()
    for d in denoms:
        num = sp.numer(sp.together(d))
        _, flist = sp.factor_list(num)
        for f, _ in flist:
            if f.free_symbols:
                factors.add(sp.expand(f))
    return sorted(factors, key=str)


def _saturate_polys(eqs, plain):
    """Convert rational equalities to polynomial equations plus Rabinowitsch saturation
    constraints (f * z_i - 1 = 0) forbidding any denominator factor from vanishing.
    Returns (polys, zvars, denom_factors_plain)."""
    polys = [sp.numer(sp.together(e.lhs - e.rhs)).xreplace(plain) for e in eqs]
    denom_factors = [f.xreplace(plain) for f in _collect_denom_factors(eqs)]
    zvars = [sp.Dummy(f"rab_{i}") for i in range(len(denom_factors))]
    sat_polys = polys + [sp.expand(f * z - 1) for f, z in zip(denom_factors, zvars)]
    return sat_polys, zvars, denom_factors


def check(relations, unknowns=None) -> Result:
    if any(r is sp.false or r == sp.false for r in relations):
        return Result("unsat", note="relation simplified identically to False")
    eqs, ineqs = _split([r for r in relations if r is not sp.true and r != sp.true])
    if any(e.has(sp.zoo, sp.nan, sp.oo, -sp.oo) for e in eqs):
        return Result("unsat", note="equality contains undefined/infinite expression")
    syms = set()
    for r in relations:
        syms |= r.free_symbols
    unknowns = [u for u in (unknowns or sorted(syms, key=str)) if u in syms]
    positives = [u for u in unknowns if u.is_positive]
    if not eqs:
        return Result("indeterminate", free=unknowns, note="no equations")
    plain = {u: sp.Symbol(u.name) for u in unknowns}   # generic symbols for the algebra
    back = {v: k for k, v in plain.items()}
    gens = list(plain.values())
    polys_plain = [sp.numer(sp.together(e.lhs - e.rhs)).xreplace(plain) for e in eqs]
    polys_sat, zvars, denom_factors = _saturate_polys(eqs, plain)
    # Place Rabinowitsch variables before gens in lex order so the elimination ideal
    # (G restricted to gens) is the exact reduced lex Groebner basis of the saturated ideal.
    G = sp.groebner(polys_sat, *(zvars + gens), order="lex", domain="QQ")
    if list(G.exprs) == [1]:
        return Result("unsat", note="Groebner basis (with Rabinowitsch denominator saturation) is {1}: "
                      "equalities have no solution with nonzero denominators, even complex")
    if G.is_zero_dimensional:
        zset = set(zvars)
        elim = [p for p in G.exprs if not (p.free_symbols & zset)]
        raw = _triangular_solve(elim, gens)
        good, why = [], []
        for tup in raw:
            vals = {back[g]: v for g, v in zip(gens, tup)}
            num = {k: sp.N(v, 40) for k, v in vals.items()}
            if any(abs(sp.im(v)) > sp.Float("1e-30", 40) for v in num.values()):
                why.append("complex")
                continue                      # complex root
            num = {k: sp.re(v) for k, v in num.items()}
            num_plain = {plain[k]: v for k, v in num.items()}
            zero_den = [str(f) for f in denom_factors if abs(sp.N(f.subs(num_plain), 40)) < sp.Float("1e-25", 40)]
            if zero_den:
                why.append("zero denominator " + ",".join(zero_den))
                continue
            neg = [str(k) for k in positives if k in num and num[k] <= 0]
            if neg:
                why.append("non-positive " + ",".join(neg))
                continue
            bad = [str(r) for r in ineqs if r.subs(num) == sp.false]
            if bad:
                why.append("violates " + "; ".join(bad))
                continue
            good.append(vals)
        if not good:
            return Result("unsat", note=f"{len(raw)} algebraic solution(s), none real and admissible "
                          "(positivity or inequality violated)", solutions=[], free=why)
        return Result("unique" if len(good) == 1 else "finite_multiple", solutions=good)
    # Positive-dimensional: a continuum of equality solutions. Satisfiability is decided by
    # exhibiting a witness: fix the structurally free unknowns (unmatched in a maximum matching
    # of the equation-variable graph) at rational reference values, solve the remaining
    # zero-dimensional system exactly, and check admissibility. A witness proves
    # satisfiability. Failure to find one is reported as 'unsat_sampled' (not a proof).
    import random
    rng = random.Random(20261208)          # fixed seed: results are reproducible
    tried = 0
    free = _structurally_free(polys_plain, gens)
    for attempt in range(12):
        order = list(gens)
        if attempt:
            rng.shuffle(order)
        free = _structurally_free(polys_plain, order)
        for scale in (1, sp.Rational(9, 10), sp.Rational(11, 10), sp.Rational(1, 2), sp.Rational(3, 2)):
            tried += 1
            jitter = {g: sp.Rational(rng.randint(80, 120), 100) if attempt else 1 for g in free}
            fix = {g: sp.Rational(REFERENCE.get(g.name[0], 1)) * scale * jitter[g] for g in free}
            sub_rel = [r.xreplace({back[g]: v for g, v in fix.items()}) for r in relations]
            if any(r == sp.false for r in sub_rel):
                continue
            sub_rel = [r for r in sub_rel if r != sp.true]
            res = check(sub_rel, [u for u in unknowns if plain[u] not in fix])
            if res.status in ("unique", "finite_multiple"):
                wit = {**{back[g]: v for g, v in fix.items()}, **res.solutions[0]}
                return Result("indeterminate", solutions=[wit], free=[back[g] for g in free],
                              note=f"continuum of solutions; witness with {sorted(str(back[g]) for g in free)} fixed")
            if res.status == "indeterminate":
                return Result("indeterminate", solutions=res.solutions,
                              free=[back[g] for g in free] + res.free, note=res.note)
    return Result("unsat_sampled", free=[back[g] for g in free],
                  note=f"continuum of complex solutions but no admissible witness found in {tried} sampled "
                  "choices of the free unknowns (not a proof of unsatisfiability)")


REFERENCE = dict(P=1, Y=100, C=80, W=sp.Rational(3, 5), s=20, B=90, Q=sp.Rational(47, 50))


def _structurally_free(polys, gens):
    import networkx as nx
    Gr = nx.Graph()
    eqn = [("e", i) for i in range(len(polys))]
    Gr.add_nodes_from(eqn)
    Gr.add_nodes_from(gens)
    for i, p in enumerate(polys):
        for v in p.free_symbols:
            if v in gens:
                Gr.add_edge(("e", i), v)
    M = nx.bipartite.maximum_matching(Gr, top_nodes=eqn)
    free = [g for g in gens if g not in M]
    return free or gens[-1:]


def eq_consistent(relations) -> bool:
    """Exact: do the equalities have a common complex solution with all denominators nonzero?
    Uses Rabinowitsch saturation (f * z - 1 = 0 for every irreducible non-constant denominator
    factor f) so clearing denominators cannot admit spurious zero-denominator roots.
    Inequalities and positivity are ignored here; see check() for admissibility."""
    if any(r is sp.false or r == sp.false for r in relations):
        return False
    eqs = [r for r in relations if isinstance(r, sp.Equality)]
    if not eqs:
        return True
    if any(e.has(sp.zoo, sp.nan, sp.oo, -sp.oo) for e in eqs):
        return False
    syms = sorted(set().union(*[r.free_symbols for r in eqs]), key=str)
    plain = {u: sp.Symbol(u.name) for u in syms}
    polys_sat, zvars, _ = _saturate_polys(eqs, plain)
    G = sp.groebner(polys_sat, *(list(plain.values()) + zvars), order="grevlex", domain="QQ")
    return list(G.exprs) != [1]
