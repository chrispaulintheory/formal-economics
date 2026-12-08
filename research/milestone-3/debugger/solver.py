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
                    cands = roots
                    break
            if cands is None:
                continue   # variable not determined here (should not happen when zero-dimensional)
            for r in cands:
                new.append({**known, g: r})
        branches = new
    return [tuple(b[g] for g in gens) for b in branches if len(b) == len(gens)]


def check(relations, unknowns=None) -> Result:
    eqs, ineqs = _split(relations)
    syms = set()
    for r in relations:
        syms |= r.free_symbols
    unknowns = [u for u in (unknowns or sorted(syms, key=str)) if u in syms]
    positives = [u for u in unknowns if u.is_positive]
    if not eqs:
        return Result("indeterminate", free=unknowns, note="no equations")
    polys = [sp.numer(sp.together(e.lhs - e.rhs)) for e in eqs]
    plain = {u: sp.Symbol(u.name) for u in unknowns}   # generic symbols for the algebra
    back = {v: k for k, v in plain.items()}
    gens = list(plain.values())
    polys_plain = [p.xreplace(plain) for p in polys]
    G = sp.groebner(polys_plain, *gens, order="lex", domain="QQ")
    if list(G.exprs) == [1]:
        return Result("unsat", note="Groebner basis is {1}: equalities have no solution, even complex")
    if G.is_zero_dimensional:
        raw = _triangular_solve(list(G.exprs), gens)
        good, why = [], []
        for tup in raw:
            vals = {back[g]: v for g, v in zip(gens, tup)}
            num = {k: sp.N(v, 40) for k, v in vals.items()}
            if any(abs(sp.im(v)) > sp.Float("1e-30", 40) for v in num.values()):
                why.append("complex")
                continue                      # complex root
            num = {k: sp.re(v) for k, v in num.items()}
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
    """Exact: do the equalities have a common complex solution? (Groebner basis != {1}).
    Inequalities and positivity are ignored here; see check() for admissibility."""
    eqs = [r for r in relations if isinstance(r, sp.Equality)]
    if not eqs:
        return True
    syms = sorted(set().union(*[r.free_symbols for r in eqs]), key=str)
    plain = {u: sp.Symbol(u.name) for u in syms}
    polys = [sp.numer(sp.together(e.lhs - e.rhs)).xreplace(plain) for e in eqs]
    G = sp.groebner(polys, *plain.values(), order="grevlex", domain="QQ")
    return list(G.exprs) != [1]
