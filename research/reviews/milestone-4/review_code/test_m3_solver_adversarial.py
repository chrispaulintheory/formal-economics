"""Independent adversarial tests of the Milestone 3 exact solver after the ec0a886 fixes.

Reviewer-authored (Milestone 4 independent review). Does NOT modify research/milestone-3.
Each case records the mathematically correct answer and what solver.check / solver.eq_consistent
return. A case "fails" when the solver's answer is unsound (claims a solution exists where none
does, or claims none exists where one does) or crashes.

Semantics used for "correct": an equation containing a rational expression is defined only
where every denominator that the modeller WROTE is nonzero (the semantics the Rabinowitsch fix
is meant to enforce).

Run:  python3 -I research/reviews/milestone-4/review_code/test_m3_solver_adversarial.py
"""
from __future__ import annotations

import json
import sys
import time
import traceback
from pathlib import Path

import sympy as sp

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "research" / "milestone-3" / "debugger"))
import solver  # noqa: E402

x, y, z, w = sp.symbols("x y z w", real=True)
xp, yp = sp.symbols("xp yp", positive=True)


def _eq_cons(rel):
    try:
        return solver.eq_consistent(rel)
    except Exception as e:  # pragma: no cover - recorded as crash
        return f"CRASH: {type(e).__name__}: {e}"


def _check(rel):
    try:
        r = solver.check(rel)
        return r.status
    except Exception as e:
        return f"CRASH: {type(e).__name__}: {str(e)[:120]}"


CASES = []


def case(name, build, expect_check, expect_cons, why):
    CASES.append(dict(name=name, build=build, expect_check=expect_check, expect_cons=expect_cons, why=why))


# 1. Nested rational: inner denominator vanishes at the only algebraic solution.
#    1/(1 + 1/x) = 1/2  <=> x/(x+1) = 1/2 <=> x = 1 (fine).  Add x = -1 forcing inner 1+1/x = 0 path.
case("nested_inner_denominator_zero",
     lambda: [sp.Eq(1 / (1 + 1 / x), y), sp.Eq(x, -1)],
     "unsat", False,
     "At x=-1 the inner expression 1+1/x is 0, so 1/(1+1/x) is undefined; no admissible y exists.")

# 2. Three-level nesting with a genuine unique solution (soundness in the other direction).
case("nested_three_level_unique",
     lambda: [sp.Eq(1 / (1 + 1 / (1 + 1 / x)), sp.Rational(3, 5))],
     "unique", True,
     "1/(1+1/(1+1/x)) = 3/5  =>  x = 2 (check: 1+1/2=3/2; 1+2/3=5/3; 3/5). Must not be lost.")

# 3. Denominator that only vanishes at a complex point: must remain consistent.
case("denominator_vanishes_only_complex",
     lambda: [sp.Eq(x / (x**2 + 1), sp.Rational(1, 2))],
     "unique", True,
     "x/(x^2+1)=1/2 => (x-1)^2=0 => x=1; x^2+1 never 0 on reals.")

# 4. SymPy construction-time cancellation hides a written denominator.
case("autocancel_hidden_denominator",
     lambda: [sp.Eq(x * y / y, 2), sp.Eq(y, 0)],
     "unsat", False,
     "As written, x*y/y is undefined at y=0. SymPy auto-cancels x*y/y -> x before the solver sees it, "
     "so the written denominator is lost (construction-time, not solver, unsoundness).")

# 5. Same, but via (x**2 - 1)/(x - 1) which SymPy does NOT auto-cancel.
case("removable_singularity_not_autocancelled",
     lambda: [sp.Eq((x**2 - 1) / (x - 1), 2)],
     "unsat", False,
     "(x^2-1)/(x-1)=2 => x+1=2 => x=1, but x=1 makes the written denominator 0: no admissible solution.")

# 6. Two ratios forcing equality only at zero denominator, embedded in a positive-dimensional system.
case("ratio_conflict_with_free_dimension",
     lambda: [sp.Eq(x / y, z), sp.Eq(x / y, z + 1), sp.Eq(w, w)],
     "unsat", False,
     "x/y=z and x/y=z+1 contradict wherever defined (w free).")

# 7. Denominator inside an inequality (not saturated): should not crash and must respect definedness.
case("denominator_in_inequality",
     lambda: [sp.Eq(y, 0), sp.Eq(x, 1), sp.StrictGreaterThan(x / y, 0)],
     "unsat", True,
     "x/y > 0 is undefined at y=0. Equalities alone are consistent (eq_consistent ignores inequalities).")

# 8. Non-polynomial function (Max) in an equality: must refuse or handle, not silently mis-answer.
case("max_in_equality",
     lambda: [sp.Eq(sp.Max(x, 0), 1), sp.Eq(x, 1)],
     "unique", True,
     "Max(x,0)=1 with x=1 has the unique solution x=1. Groebner bases cannot represent Max.")

# 9. Square-root (fractional power) denominator.
case("sqrt_denominator",
     lambda: [sp.Eq(1 / sp.sqrt(xp), yp), sp.Eq(xp, 4)],
     "unique", True,
     "1/sqrt(4)=1/2, unique positive solution.")

# 10. Positive-dimensional system whose admissible set is empty only because of positivity.
case("positive_dimension_positivity_infeasible",
     lambda: [sp.Eq(xp + yp, 0)],
     "unsat_or_unsat_sampled", False,
     "xp+yp=0 has no solution with xp,yp>0. SymPy's assumption system folds Eq(xp+yp,0) to False at "
     "construction, so both entry points answer correctly (although eq_consistent's docstring says positivity is ignored).")

# 10b. Repeated (multiple) root: one solution must be reported as 'unique', not 'finite_multiple'.
case("double_root_counted_twice",
     lambda: [sp.Eq(x**2 - 2 * x + 1, 0), sp.Eq(y, 2 * x)],
     "unique", True,
     "(x-1)^2=0 has exactly one solution x=1, y=2. all_roots() returns roots with multiplicity, so the "
     "zero-dimensional branch counts it twice (determinacy misclassification; present since e4b3983).")

# 11. Large-coefficient near-cancellation (numerical root filter tolerance 1e-25 at 50 digits).
case("near_degenerate_roots",
     lambda: [sp.Eq((x - sp.Rational(1, 10**30)) * (x + sp.Rational(1, 10**30)), 0), sp.Eq(y * x, 1)],
     "finite_multiple", True,
     "x = +/-1e-30 are distinct admissible roots; y=1/x is defined at both.")


def main():
    rows = []
    n_bad = 0
    for c in CASES:
        t0 = time.time()
        try:
            rel = c["build"]()
            built = [str(r) for r in rel]
        except Exception as e:
            built = f"BUILD CRASH {e}"
            rel = None
        got_check = _check(rel) if rel is not None else "n/a"
        got_cons = _eq_cons(rel) if rel is not None else "n/a"
        exp_c = c["expect_check"]
        ok_check = (got_check == exp_c) or (exp_c == "unsat_or_unsat_sampled" and got_check in ("unsat", "unsat_sampled"))
        ok_cons = (got_cons == c["expect_cons"])
        sound = ok_check and ok_cons
        n_bad += (not sound)
        rows.append(dict(case=c["name"], relations_as_seen_by_solver=built, expected_check=exp_c, got_check=got_check,
                         expected_eq_consistent=c["expect_cons"], got_eq_consistent=got_cons,
                         sound=sound, seconds=round(time.time() - t0, 2), why=c["why"]))
        print(f"{'OK  ' if sound else 'FAIL'} {c['name']:42s} check={got_check!s:18s} (expect {exp_c}) "
              f"eq_consistent={got_cons!s:6s} (expect {c['expect_cons']})")
    out = ROOT / "research" / "reviews" / "milestone-4" / "outputs" / "m3_solver_adversarial.json"
    out.write_text(json.dumps(rows, indent=2, default=str))
    print(f"\n{len(CASES) - n_bad}/{len(CASES)} adversarial cases answered soundly; details -> {out}")


if __name__ == "__main__":
    main()
