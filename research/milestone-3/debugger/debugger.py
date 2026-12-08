"""Scientific disagreement debugger (Milestone 3 research prototype).

Given a library of named assumption blocks (models/blocks.py), the debugger answers four
questions about competing models. Each answer comes from an established technique; nothing
here is a new algorithm.

1. Is a set of assumptions jointly satisfiable, and does it pin down a unique equilibrium?
   (exact algebra: Groebner bases over Q, exact root isolation; see solver.py)
2. If not satisfiable, which assumptions are responsible?
   Minimal unsatisfiable subsets (MUS) by increasing-size enumeration with superset pruning
   (complete for small libraries; cf. Liffiton and Sakallah 2008 for the general problem),
   and minimal correction sets (MCS) as minimal hitting sets of the MUSes
   (the "menu" of smallest changes that restore consistency).
3. Is the system structurally over- or under-determined before any numbers are used?
   Dulmage-Mendelsohn style analysis of the equation-variable incidence graph via maximum
   bipartite matching (networkx). A structurally over-determined block is generically
   inconsistent: it can only hold on a knife-edge set of parameters.
4. Two models reach different conclusions about the same intervention: which block
   differences are responsible?
   Shapley attribution over block substitutions: every order of swapping model A's blocks for
   model B's is considered, and each swap unit is credited with its average effect on the
   conclusion. Swaps that leave an intermediate model unsatisfiable or indeterminate are
   reported as such (a closure failure is itself a point of divergence).

Categories attached to blocks (Chris's M3 brief, sec. 7): definition, observation,
institutional, mathematical/accounting, behavioural, causal_structure, boundary, policy_rule,
closure, evidence_interpretation. Here: accounting, boundary, policy_rule, behavioural, scope.
"""
from __future__ import annotations

import itertools
import json
import math
from functools import lru_cache

import networkx as nx
import sympy as sp

import solver


class Debugger:
    def __init__(self, blocks: dict):
        self.blocks = blocks
        self._cache: dict = {}

    # ---------- 1. satisfiability -------------------------------------------------------
    def check(self, names) -> solver.Result:
        key = tuple(sorted(names))
        if key not in self._cache:
            rel = [r for n in key for r in self.blocks[n].relations]
            self._cache[key] = solver.check(rel)
        return self._cache[key]

    def sat(self, names) -> bool:
        """Full admissibility (equalities, positivity, inequalities). Exact for zero-dimensional
        systems; for continua it relies on finding a witness (see solver.check)."""
        return self.check(names).status not in ("unsat", "unsat_sampled")

    def eq_sat(self, names) -> bool:
        """Algebraic layer only: exact, Groebner-certified."""
        key = ("eq",) + tuple(sorted(names))
        if key not in self._cache:
            rel = [r for n in sorted(names) for r in self.blocks[n].relations]
            self._cache[key] = solver.eq_consistent(rel)
        return self._cache[key]

    # ---------- 2. MUS and MCS --------------------------------------------------------------
    def mus(self, names, max_size=None, layer="algebraic"):
        """layer='algebraic': exact MUSes of the equality system (blocks with no equations are
        skipped). layer='admissible': MUSes including positivity and inequalities, exact only
        where every subset checked is zero-dimensional."""
        test = self.eq_sat if layer == "algebraic" else self.sat
        if layer == "algebraic":
            names = [n for n in names if any(isinstance(r, sp.Equality) for r in self.blocks[n].relations)]
        names = sorted(names)
        found: list[frozenset] = []
        sat_sets: list[frozenset] = []
        n = len(names)
        for k in range(1, (max_size or n) + 1):
            for combo in itertools.combinations(names, k):
                s = frozenset(combo)
                if any(m <= s for m in found):
                    continue          # contains a known MUS: not minimal
                if any(s <= t for t in sat_sets):
                    continue          # subset of a satisfiable set: satisfiable
                if test(s):
                    sat_sets.append(s)
                else:
                    found.append(s)   # all proper subsets were checked earlier, so minimal
        return [sorted(m) for m in found]

    def deletion_mus(self, names, layer="algebraic"):
        """One MUS with len(names) checks (deletion filter; Chinneck's IIS deletion method).
        Used when full enumeration is too expensive."""
        test = self.eq_sat if layer == "algebraic" else self.sat
        cur = sorted(n for n in names if layer != "algebraic" or
                     any(isinstance(r, sp.Equality) for r in self.blocks[n].relations))
        if test(cur):
            return None
        for n in list(cur):
            trial = [x for x in cur if x != n]
            if not test(trial):
                cur = trial
        return cur

    def single_block_repairs(self, names, layer="algebraic"):
        """Blocks whose removal alone restores consistency (single-element correction sets)."""
        test = self.eq_sat if layer == "algebraic" else self.sat
        return [n for n in sorted(names) if test([x for x in names if x != n])]

    @staticmethod
    def mcs_from_mus(muses):
        """Minimal hitting sets of the MUSes = minimal correction sets."""
        universe = sorted({x for m in muses for x in m})
        hits = []
        for k in range(1, len(universe) + 1):
            for combo in itertools.combinations(universe, k):
                s = set(combo)
                if any(h <= s for h in hits):
                    continue
                if all(s & set(m) for m in muses):
                    hits.append(s)
        return [sorted(h) for h in hits]

    # ---------- 3. structural analysis ------------------------------------------------------
    def structure(self, names):
        eqs = [(n, i, r) for n in sorted(names) for i, r in enumerate(self.blocks[n].relations)
               if isinstance(r, sp.Equality)]
        G = nx.Graph()
        eq_nodes = [("eq", n, i) for n, i, _ in eqs]
        var_nodes = set()
        for (n, i, r) in eqs:
            for v in r.free_symbols:
                G.add_edge(("eq", n, i), ("var", str(v)))
                var_nodes.add(("var", str(v)))
        G.add_nodes_from(eq_nodes)
        M = nx.bipartite.maximum_matching(G, top_nodes=eq_nodes)
        unmatched_eq = [e for e in eq_nodes if e not in M]
        unmatched_var = [v for v in var_nodes if v not in M]
        # over-determined part: equations reachable from unmatched equations by alternating paths
        over = set()
        frontier = list(unmatched_eq)
        while frontier:
            e = frontier.pop()
            if e in over:
                continue
            over.add(e)
            for v in G.neighbors(e):
                m = M.get(v)
                if m is not None and m not in over:
                    frontier.append(m)
        under_vars = set()
        frontier = list(unmatched_var)
        while frontier:
            v = frontier.pop()
            if v in under_vars:
                continue
            under_vars.add(v)
            for e in G.neighbors(v):
                m = M.get(e)
                if m is not None and m not in under_vars:
                    frontier.append(m)
        return dict(
            equations=len(eq_nodes), unknowns=len(var_nodes),
            surplus_equations=len(unmatched_eq), free_unknowns=len(unmatched_var),
            overdetermined_blocks=sorted({e[1] for e in over}),
            underdetermined_vars=sorted(v[1] for v in under_vars),
        )

    # ---------- 4. attribution of a changed conclusion --------------------------------------
    def attribute(self, base: list, units: dict, conclusion):
        """units: {unit_name: (blocks_removed_from_A, blocks_added_from_B)}.
        conclusion(names) -> number or None (None if the model does not close).
        Returns per-unit Shapley values over all orders plus the table of intermediate models."""
        unit_names = sorted(units)
        values = {}
        table = {}
        for k in range(len(unit_names) + 1):
            for combo in itertools.combinations(unit_names, k):
                names = set(base)
                for u in combo:
                    rem, add = units[u]
                    names -= set(rem)
                    names |= set(add)
                values[frozenset(combo)] = conclusion(sorted(names))
                table["+".join(combo) or "(model A)"] = values[frozenset(combo)]
        n = len(unit_names)
        shap = {}
        for u in unit_names:
            tot, cnt, undefined = 0.0, 0, 0
            for perm in itertools.permutations(unit_names):
                before = frozenset(perm[:perm.index(u)])
                a, b = values[before], values[before | {u}]
                if a is None or b is None:
                    undefined += 1
                    continue
                tot += b - a
                cnt += 1
            shap[u] = dict(mean_effect=(tot / cnt if cnt else None),
                           orders_defined=cnt, orders_undefined=undefined,
                           total_orders=math.factorial(n))
        return dict(shapley=shap, intermediate=table)


def solution_floats(res: solver.Result):
    if res.status != "unique":
        return None
    return {str(k): float(sp.re(sp.N(v, 30))) for k, v in res.solutions[0].items()}
