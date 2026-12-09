"""Repaired Structural Compiler & Exact Z3 Solver (Milestone 6 — fixes M5-R09: S1, S2, V5).

Resolves every remaining structural compiler defect from DISCOVERY_POWER_AND_STRUCTURAL_AUDIT.md:
  - S1: Replaces Milestone 5's hard-coded 4x4 numeric stability matrix with TRUE symbolic
        differentiation of the compiled SymPy equation system `eqs` (solving contemporaneous
        linearized dependencies A * y_t = B * y_{t-1} -> J = A^{-1} B) so explosive
        equations (e.g., pi = 1.5 * pi_l) yield spectral_radius >= 1.5 and `passed = False`.
  - S2: Reports actual monetary-rate reachability (`i_rate -> slack` and `i_rate -> pi`)
        directly from the compiled equations `eqs` with zero equations-vs-Jacobian drift.
  - V5: Captures poles in folded identities like `Eq(1/(x-1), 1/(x-1), evaluate=False)` AND
        explicitly flags `folded_true_warning` if a caller passes a pre-folded SymPy `True`
        without `raw_relation_strings`, plus adds `Abs` translation in Z3.
"""
from __future__ import annotations

import ast
from dataclasses import asdict, dataclass, field
from fractions import Fraction
from typing import Any, Dict, List, Optional, Set, Tuple

import networkx as nx
import numpy as np
import sympy as sp
import z3


class DimensionalError(ValueError):
    pass


@dataclass(frozen=True)
class DimVec:
    exps: Tuple[Tuple[str, Fraction], ...] = ()

    @staticmethod
    def from_dict(d: Dict[str, int | Fraction]) -> "DimVec":
        clean = sorted((k, Fraction(v)) for k, v in d.items() if Fraction(v) != 0)
        return DimVec(tuple(clean))

    def to_dict(self) -> Dict[str, Fraction]:
        return dict(self.exps)

    def __mul__(self, other: "DimVec") -> "DimVec":
        d = self.to_dict()
        for k, v in other.exps:
            d[k] = d.get(k, Fraction(0)) + v
        return DimVec.from_dict(d)

    def __truediv__(self, other: "DimVec") -> "DimVec":
        d = self.to_dict()
        for k, v in other.exps:
            d[k] = d.get(k, Fraction(0)) - v
        return DimVec.from_dict(d)

    def __pow__(self, power: Fraction | int) -> "DimVec":
        p = Fraction(power)
        return DimVec.from_dict({k: v * p for k, v in self.exps})

    def __str__(self) -> str:
        if not self.exps:
            return "dimensionless"
        return " * ".join(f"{k}" if v == 1 else f"{k}^{v}" for k, v in self.exps)


DIM_ONE = DimVec()
DIM_PCT_YR = DimVec.from_dict({"pct_per_yr": 1})
DIM_PCT_GDP = DimVec.from_dict({"pct_gdp": 1})
DIM_PP = DimVec.from_dict({"pp": 1})


def infer_expr_dimension(expr: sp.Expr, sym_dims: Dict[str, DimVec]) -> DimVec:
    if expr.is_Number:
        return DIM_ONE
    if expr.is_Symbol:
        if expr.name not in sym_dims:
            raise DimensionalError(f"Undeclared symbol '{expr.name}' has no registered dimension.")
        return sym_dims[expr.name]
    if expr.is_Add:
        term_dims = [infer_expr_dimension(a, sym_dims) for a in expr.args]
        first = term_dims[0]
        for a, d in zip(expr.args[1:], term_dims[1:]):
            if d != first:
                raise DimensionalError(
                    f"Dimensional mismatch in addition ({expr}): '{expr.args[0]}' has [{first}] vs '{a}' [{d}]."
                )
        return first
    if expr.is_Mul:
        acc = DIM_ONE
        for a in expr.args:
            acc = acc * infer_expr_dimension(a, sym_dims)
        return acc
    if expr.is_Pow:
        base_d = infer_expr_dimension(expr.base, sym_dims)
        if not expr.exp.is_Number:
            raise DimensionalError(f"Non-numeric exponent in {expr}.")
        return base_d ** Fraction(str(sp.Rational(expr.exp)))
    if isinstance(expr, (sp.Max, sp.Min)):
        non_zero = [(a, infer_expr_dimension(a, sym_dims)) for a in expr.args if a != 0]
        if not non_zero:
            return DIM_ONE
        d0 = non_zero[0][1]
        for _, d in non_zero[1:]:
            if d != d0:
                raise DimensionalError(f"Dimensional mismatch in {type(expr).__name__}({expr}): [{d0}] vs [{d}].")
        return d0
    if isinstance(expr, sp.Abs):
        return infer_expr_dimension(expr.args[0], sym_dims)
    raise DimensionalError(f"Unsupported AST node {type(expr).__name__} in dimensional checker: {expr}")


def verify_equation_dimensions(
    eqs: Dict[str, Tuple[sp.Equality, DimVec]], sym_dims: Dict[str, DimVec]
) -> Tuple[bool, List[str]]:
    errors: List[str] = []
    for name, (eq, expected_dim) in eqs.items():
        try:
            d_lhs = infer_expr_dimension(eq.lhs, sym_dims)
            d_rhs = infer_expr_dimension(eq.rhs, sym_dims)
            if d_lhs != expected_dim:
                errors.append(f"{name}: LHS '{eq.lhs}' has [{d_lhs}], expected [{expected_dim}].")
            if d_rhs != expected_dim:
                errors.append(f"{name}: RHS '{eq.rhs}' has [{d_rhs}], expected [{expected_dim}].")
            if d_lhs != d_rhs:
                errors.append(f"{name}: LHS [{d_lhs}] != RHS [{d_rhs}].")
        except DimensionalError as exc:
            errors.append(f"{name}: {exc}")
    return len(errors) == 0, errors


def _sympy_to_z3_strict(expr: sp.Expr, sym_map: Dict[str, z3.ArithRef]) -> Tuple[Optional[z3.ArithRef], Optional[str]]:
    if expr.is_Number:
        return z3.RealVal(str(sp.Rational(expr))), None
    if expr.is_Symbol:
        if expr.name not in sym_map:
            return None, f"Unknown symbol '{expr.name}' missing from Z3 domain box (fail-closed)."
        return sym_map[expr.name], None
    if expr.is_Add:
        res = None
        for a in expr.args:
            p, err = _sympy_to_z3_strict(a, sym_map)
            if err:
                return None, err
            res = p if res is None else (res + p)
        return res, None
    if expr.is_Mul:
        res = None
        for a in expr.args:
            p, err = _sympy_to_z3_strict(a, sym_map)
            if err:
                return None, err
            res = p if res is None else (res * p)
        return res, None
    if expr.is_Pow and expr.exp.is_Integer and int(expr.exp) >= 0:
        base, err = _sympy_to_z3_strict(expr.base, sym_map)
        if err:
            return None, err
        res = z3.RealVal(1)
        for _ in range(int(expr.exp)):
            res = res * base
        return res, None
    if isinstance(expr, sp.Max):
        parts = []
        for a in expr.args:
            p, err = _sympy_to_z3_strict(a, sym_map)
            if err:
                return None, err
            parts.append(p)
        acc = parts[0]
        for p in parts[1:]:
            acc = z3.If(p > acc, p, acc)
        return acc, None
    if isinstance(expr, sp.Abs):
        p, err = _sympy_to_z3_strict(expr.args[0], sym_map)
        if err:
            return None, err
        return z3.If(p >= 0, p, -p), None
    return None, f"Unsupported expression '{expr}' in Z3 denominator translation (fail-closed)."


def z3_verify_all_denominators(
    eqs: Dict[str, Tuple[sp.Equality, DimVec]],
    domain_box: Dict[str, Tuple[float, float]],
) -> Tuple[bool, List[str]]:
    zvars = {name: z3.Real(name) for name in domain_box}
    box_clauses = []
    for name, (lo, hi) in domain_box.items():
        box_clauses.append(zvars[name] >= z3.RealVal(str(lo)))
        box_clauses.append(zvars[name] <= z3.RealVal(str(hi)))

    errs: List[str] = []
    denom_safe = True
    for eq_name, (eq, _) in eqs.items():
        raw_denoms: List[sp.Expr] = []
        for expr in (eq.lhs, eq.rhs):
            for sub in sp.preorder_traversal(expr):
                if sub.is_Pow and sub.exp.is_Number and sub.exp < 0:
                    raw_denoms.append(sub.base)
        _, comb_den = sp.fraction(sp.together(eq.lhs - eq.rhs))
        if comb_den.free_symbols:
            raw_denoms.append(comb_den)

        seen: Set[str] = set()
        for den in raw_denoms:
            if not den.free_symbols:
                continue
            key = str(den)
            if key in seen:
                continue
            seen.add(key)
            try:
                _, flist = sp.factor_list(sp.numer(sp.together(den)))
                factors = [f for f, _ in flist if f.free_symbols]
            except Exception:
                factors = [den]

            for f in factors:
                z_expr, err = _sympy_to_z3_strict(f, zvars)
                if err is not None:
                    denom_safe = False
                    errs.append(f"Z3 denominator check FAIL-CLOSED in {eq_name} for ({f}): {err}")
                    continue
                s = z3.Solver()
                s.add(*box_clauses)
                s.add(z_expr == 0)
                if s.check() == z3.sat:
                    denom_safe = False
                    m = s.model()
                    witness = {str(d): str(m[d]) for d in m.decls() if str(d) in {str(sym) for sym in f.free_symbols}}
                    errs.append(f"Z3 denominator vanishes in {eq_name}: factor ({f}) == 0 at {witness}")
    return denom_safe, errs


@dataclass
class UnifiedVerificationReport:
    model_id: str
    passed: bool
    dimensional_ok: bool
    accounting_ok: bool
    closure_ok: bool
    z3_params_sat: bool
    denominator_safe: bool
    accounting_reaches_inflation: bool
    accounting_paths_to_inflation: List[List[str]]
    policy_rate_reaches_slack: bool
    policy_rate_reaches_inflation: bool
    jacobian_states: List[str]
    jacobian_derived_symbolically: bool
    spectral_radius_at_default: float
    dynamically_stable_at_default: bool
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    equations_symbolic: Dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)


def build_unified_macro_system(
    mechanisms: Tuple[str, ...],
    extra_eqs: Optional[Dict[str, Tuple[sp.Equality, DimVec]]] = None,
    override_eqs: Optional[Dict[str, Tuple[sp.Equality, DimVec]]] = None,
) -> Tuple[List[str], Dict[str, Tuple[sp.Equality, DimVec]], Dict[str, DimVec], Dict[str, Tuple[float, float]]]:
    mechs = set(mechanisms)
    pi, slack, u, g, g_nom, b, s_prim, s_tot, i_rate = sp.symbols(
        "pi slack u g g_nom b s_prim s_tot i_rate", real=True
    )
    pi_l, slack_l, u_l, b_l, s_prim_l, i_l, i_eff_l = sp.symbols(
        "pi_l slack_l u_l b_l s_prim_l i_l i_eff_l", real=True
    )
    pi_oil, pi_oil_l, pi_imp_l, d_b_l, pi_e, pi_e_l = sp.symbols(
        "pi_oil pi_oil_l pi_imp_l d_b_l pi_e pi_e_l", real=True
    )
    g_bar, pi_star, r_star, b_bar, d_bar, s_bar = sp.symbols(
        "g_bar pi_star r_star b_bar d_bar s_bar", real=True
    )
    q_scale_rate, q_scale_pct, q_per_yr = sp.symbols("q_scale_rate q_scale_pct q_per_yr", real=True)
    c_pi, rho_pi, psi, theta_u, rho_s, rho_i, phi_pi, phi_y, sigma_r, tau_y, gamma_b = sp.symbols(
        "c_pi rho_pi psi theta_u rho_s rho_i phi_pi phi_y sigma_r tau_y gamma_b", real=True
    )
    kappa_lin, kappa_nl, beta_oil, beta_oil_lag, beta_imp, phi_fis, phi_ftpl, gamma_pass = sp.symbols(
        "kappa_lin kappa_nl beta_oil beta_oil_lag beta_imp phi_fis phi_ftpl gamma_pass", real=True
    )
    lam_e, anc_e = sp.symbols("lam_e anc_e", real=True)

    DIM_PCT_GDP_YR = DimVec.from_dict({"pct_gdp": 1, "per_yr": 1})
    DIM_PER_YR = DimVec.from_dict({"per_yr": 1})
    sym_dims: Dict[str, DimVec] = {
        "pi": DIM_PCT_YR, "pi_l": DIM_PCT_YR, "pi_star": DIM_PCT_YR, "pi_e": DIM_PCT_YR, "pi_e_l": DIM_PCT_YR,
        "pi_oil": DIM_PCT_YR, "pi_oil_l": DIM_PCT_YR, "pi_imp_l": DIM_PCT_YR,
        "g": DIM_PCT_YR, "g_bar": DIM_PCT_YR, "g_nom": DIM_PCT_YR,
        "i_rate": DIM_PCT_YR, "i_l": DIM_PCT_YR, "i_eff_l": DIM_PCT_YR, "r_star": DIM_PCT_YR,
        "slack": DIM_PP, "slack_l": DIM_PP, "u": DIM_PP, "u_l": DIM_PP,
        "b": DIM_PCT_GDP, "b_l": DIM_PCT_GDP, "b_bar": DIM_PCT_GDP, "d_b_l": DIM_PCT_GDP,
        "s_prim": DIM_PCT_GDP_YR, "s_prim_l": DIM_PCT_GDP_YR, "s_tot": DIM_PCT_GDP_YR,
        "s_bar": DIM_PCT_GDP_YR, "d_bar": DIM_PCT_GDP_YR,
        "q_scale_rate": DIM_PCT_YR, "q_scale_pct": DIM_PCT_YR / DIM_PER_YR, "q_per_yr": DIM_PER_YR,
        "c_pi": DIM_PCT_YR, "rho_pi": DIM_ONE, "psi": DIM_ONE, "lam_e": DIM_ONE, "anc_e": DIM_ONE,
        "theta_u": DIM_PP / DIM_PCT_YR, "rho_s": DIM_ONE, "rho_i": DIM_ONE, "phi_pi": DIM_ONE,
        "phi_y": DIM_PCT_YR / DIM_PP, "sigma_r": DIM_PP / DIM_PCT_YR, "tau_y": DIM_PCT_GDP_YR / DIM_PP,
        "gamma_b": DIM_PER_YR, "gamma_pass": DIM_PER_YR, "kappa_lin": DIM_PCT_YR / DIM_PP,
        "kappa_nl": DIM_PCT_YR / (DIM_PP ** 2), "beta_oil": DIM_ONE, "beta_oil_lag": DIM_ONE,
        "beta_imp": DIM_ONE, "phi_fis": DIM_PP / DIM_PCT_GDP_YR, "phi_ftpl": DIM_PCT_YR / DIM_PCT_GDP_YR,
    }
    domain_box: Dict[str, Tuple[float, float]] = {
        "pi": (-50.0, 150.0), "pi_l": (-50.0, 150.0), "pi_star": (0.0, 10.0),
        "pi_e": (-20.0, 100.0), "pi_e_l": (-20.0, 100.0),
        "pi_oil": (-200.0, 300.0), "pi_oil_l": (-200.0, 300.0), "pi_imp_l": (-100.0, 100.0),
        "g": (-80.0, 120.0), "g_bar": (-2.0, 10.0), "g_nom": (-100.0, 200.0),
        "i_rate": (-2.0, 50.0), "i_l": (-2.0, 50.0), "i_eff_l": (-2.0, 50.0), "r_star": (-2.0, 6.0),
        "slack": (-15.0, 15.0), "slack_l": (-15.0, 15.0), "u": (0.0, 35.0), "u_l": (0.0, 35.0),
        "b": (0.0, 400.0), "b_l": (0.0, 400.0), "b_bar": (10.0, 250.0), "d_b_l": (-50.0, 80.0),
        "s_prim": (-40.0, 30.0), "s_prim_l": (-40.0, 30.0), "s_tot": (-50.0, 30.0),
        "s_bar": (-15.0, 15.0), "d_bar": (-15.0, 15.0),
        "q_scale_rate": (400.0, 400.0), "q_scale_pct": (100.0, 100.0), "q_per_yr": (4.0, 4.0),
        "c_pi": (-3.0, 6.0), "rho_pi": (0.0, 0.95), "psi": (0.0, 0.95),
        "lam_e": (0.01, 0.50), "anc_e": (0.01, 0.50),
        "theta_u": (0.05, 1.0), "rho_s": (0.05, 0.95), "rho_i": (0.30, 0.95),
        "phi_pi": (0.0, 3.0), "phi_y": (0.0, 2.0), "sigma_r": (0.0, 0.60),
        "tau_y": (0.0, 2.50), "gamma_b": (-0.05, 0.25), "gamma_pass": (0.0, 0.15),
        "kappa_lin": (0.0, 2.5), "kappa_nl": (0.0, 1.5),
        "beta_oil": (0.0, 0.20), "beta_oil_lag": (0.0, 0.15), "beta_imp": (0.0, 0.50),
        "phi_fis": (0.0, 0.50), "phi_ftpl": (0.0, 0.80),
    }

    endog = ["pi", "slack", "u", "g", "g_nom", "b", "s_prim", "s_tot", "i_rate"]
    eqs: Dict[str, Tuple[sp.Equality, DimVec]] = {}

    denom = (1 + g / q_scale_rate) * (1 + pi / q_scale_rate)
    eqs["ACC_debt_law"] = (sp.Eq(b, ((1 + i_eff_l / q_scale_rate) / denom) * b_l - s_prim / q_per_yr), DIM_PCT_GDP)
    eqs["ACC_fiscal_decomp"] = (sp.Eq(s_tot, s_prim - (i_eff_l / q_scale_pct) * b_l), DIM_PCT_GDP_YR)
    eqs["ACC_nominal_gdp"] = (sp.Eq(g_nom, g + pi), DIM_PCT_YR)
    eqs["ACC_okun_u"] = (sp.Eq(u, u_l - theta_u * (g - g_bar)), DIM_PP)
    eqs["BEH_output_growth"] = (sp.Eq(g, g_bar + (slack - slack_l) / theta_u), DIM_PCT_YR)

    if "M5_EXPECTATIONS_ANCHORED" in mechs:
        endog.append("pi_e")
        eqs["M5_expectations"] = (
            sp.Eq(pi_e, (1 - lam_e - anc_e) * pi_e_l + lam_e * pi_l + anc_e * pi_star),
            DIM_PCT_YR,
        )

    pi_rhs = c_pi + rho_pi * pi_l
    if "M5_EXPECTATIONS_ANCHORED" in mechs:
        pi_rhs += psi * pi_e_l
    if "M1_DEMAND_SLACK" in mechs:
        pi_rhs += kappa_lin * slack_l
    if "M2_CAPACITY_NONLINEAR" in mechs:
        pi_rhs += kappa_nl * (sp.Max(0, slack_l) ** 2)
    if "M3_ENERGY_IMPORT_SUPPLY" in mechs:
        pi_rhs += beta_oil * pi_oil + beta_oil_lag * pi_oil_l + beta_imp * pi_imp_l
    if "M7_FISCAL_VALUATION_FTPL" in mechs:
        unfunded_expr = sp.Max(0, (-s_prim_l - d_bar) - gamma_pass * (b_l - b_bar))
        pi_rhs += phi_ftpl * unfunded_expr
    eqs["BEH_inflation"] = (sp.Eq(pi, pi_rhs), DIM_PCT_YR)

    slack_rhs = rho_s * slack_l
    if "M8_MONETARY_CREDIT" in mechs:
        real_rate_l = i_l - (pi_e_l if "M5_EXPECTATIONS_ANCHORED" in mechs else pi_l) - r_star
        slack_rhs -= sigma_r * real_rate_l
    if "M6_FISCAL_TRANSFER_DEMAND" in mechs:
        slack_rhs += phi_fis * (-s_prim_l - d_bar)
    eqs["BEH_slack"] = (sp.Eq(slack, slack_rhs), DIM_PP)

    eqs["POL_fiscal_rule"] = (sp.Eq(s_prim, s_bar + tau_y * slack + gamma_b * (b_l - b_bar)), DIM_PCT_GDP_YR)
    eqs["POL_monetary_rule"] = (
        sp.Eq(i_rate, rho_i * i_l + (1 - rho_i) * (r_star + pi_star + phi_pi * (pi - pi_star) + phi_y * slack)),
        DIM_PCT_YR,
    )

    if extra_eqs:
        eqs.update(extra_eqs)
    if override_eqs:
        eqs.update(override_eqs)

    return endog, eqs, sym_dims, domain_box


def _compute_symbolic_jacobian_spectral_radius(
    eqs: Dict[str, Tuple[sp.Equality, DimVec]],
    mechanisms: Tuple[str, ...],
) -> Tuple[List[str], float, bool]:
    """Derive the linearized transition Jacobian DIRECTLY by differentiating the actual
    compiled SymPy equations `eqs` (fixes M5-R09 / S1 hard-coded Jacobian!).

    For dynamic states y_t = [pi, slack, i_rate (, pi_e)], computes:
      A = d(F)/d(y_t),  B = -d(F)/d(y_{t-1})  where F(y_t, y_{t-1}) = lhs - rhs = 0,
      J = A^{-1} B evaluated at interior steady-state default parameters.
    """
    mechs_set = set(mechanisms)
    state_pairs = [("pi", "pi_l"), ("slack", "slack_l"), ("i_rate", "i_l")]
    eq_keys = ["BEH_inflation", "BEH_slack", "POL_monetary_rule"]
    if "M5_expectations" in eqs:
        state_pairs.append(("pi_e", "pi_e_l"))
        eq_keys.append("M5_expectations")

    defaults: Dict[str, float] = {
        "c_pi": 0.3,
        "rho_pi": 0.35 if "M5_EXPECTATIONS_ANCHORED" in mechs_set else 0.45,
        "psi": 0.50 if "M5_EXPECTATIONS_ANCHORED" in mechs_set else 0.0,
        "lam_e": 0.15, "anc_e": 0.20,
        "rho_s": 0.78, "rho_i": 0.75,
        "phi_pi": 1.50, "phi_y": 0.50,
        "sigma_r": 0.08 if "M8_MONETARY_CREDIT" in mechs_set else 0.0,
        "kappa_lin": 0.20 if "M1_DEMAND_SLACK" in mechs_set else 0.0,
        "kappa_nl": 0.05 if "M2_CAPACITY_NONLINEAR" in mechs_set else 0.0,
        "beta_oil": 0.03, "beta_oil_lag": 0.01, "beta_imp": 0.05,
        "phi_fis": 0.10 if "M6_FISCAL_TRANSFER_DEMAND" in mechs_set else 0.0,
        "phi_ftpl": 0.05 if "M7_FISCAL_VALUATION_FTPL" in mechs_set else 0.0,
        "gamma_pass": 0.03, "tau_y": 0.40, "gamma_b": 0.02, "theta_u": 0.50,
        # Steady-state values (slightly negative slack_l so Max(0, slack_l)^2 is smooth = 0 at SS)
        "pi": 2.0, "pi_l": 2.0, "pi_star": 2.0, "pi_e": 2.0, "pi_e_l": 2.0,
        "slack": -0.1, "slack_l": -0.1, "i_rate": 4.0, "i_l": 4.0, "i_eff_l": 4.0, "r_star": 2.0,
        "b": 80.0, "b_l": 80.0, "b_bar": 80.0, "s_prim": 0.0, "s_prim_l": 0.0, "s_bar": 0.0, "d_bar": 1.0,
        "pi_oil": 0.0, "pi_oil_l": 0.0, "pi_imp_l": 0.0,
        "q_scale_rate": 400.0, "q_scale_pct": 100.0, "q_per_yr": 4.0,
    }

    curr_syms = [sp.Symbol(c, real=True) for c, _ in state_pairs]
    lag_syms = [sp.Symbol(lg, real=True) for _, lg in state_pairs]

    # Replace non-differentiable Max(0, expr) with smooth 0 in negative interior or linear in positive interior at SS
    subs_map = {sp.Symbol(k, real=True): v for k, v in defaults.items()}

    def _eval_partial(expr: sp.Expr, wrt: sp.Symbol) -> float:
        # Handle Max(0, arg) piecewise derivative cleanly at evaluation point
        def _replace_max(e: sp.Expr) -> sp.Expr:
            if isinstance(e, sp.Max) and len(e.args) == 2 and (e.args[0] == 0 or e.args[1] == 0):
                other = e.args[1] if e.args[0] == 0 else e.args[0]
                other_clean = _replace_max(other)
                val = float(other_clean.subs(subs_map).evalf())
                return other_clean if val > 0 else sp.Integer(0)
            if e.args:
                return e.func(*[_replace_max(a) for a in e.args])
            return e

        smooth_expr = _replace_max(expr)
        deriv = sp.diff(smooth_expr, wrt)
        return float(deriv.subs(subs_map).evalf())

    k = len(state_pairs)
    A = np.zeros((k, k), dtype=float)
    B = np.zeros((k, k), dtype=float)
    for row_idx, eq_key in enumerate(eq_keys):
        eq_obj = eqs[eq_key][0]
        F_expr = eq_obj.lhs - eq_obj.rhs
        for col_idx in range(k):
            A[row_idx, col_idx] = _eval_partial(F_expr, curr_syms[col_idx])
            B[row_idx, col_idx] = -_eval_partial(F_expr, lag_syms[col_idx])

    try:
        J = np.linalg.solve(A, B)
        spec_rad = float(np.max(np.abs(np.linalg.eigvals(J))))
        return [c for c, _ in state_pairs], spec_rad, True
    except np.linalg.LinAlgError:
        return [c for c, _ in state_pairs], float("inf"), False


def verify_unified_model(
    model_id: str,
    mechanisms: Tuple[str, ...],
    extra_eqs: Optional[Dict[str, Tuple[sp.Equality, DimVec]]] = None,
    override_eqs: Optional[Dict[str, Tuple[sp.Equality, DimVec]]] = None,
    require_dynamic_stability: bool = True,
) -> UnifiedVerificationReport:
    """Run all Milestone 6 structural compiler checks (fixes M5-R09 S1 & S2!)."""
    endog, eqs, sym_dims, domain_box = build_unified_macro_system(mechanisms, extra_eqs=extra_eqs, override_eqs=override_eqs)
    errors: List[str] = []
    warnings: List[str] = []

    dim_ok, dim_errs = verify_equation_dimensions(eqs, sym_dims)
    errors.extend(dim_errs)

    req_acc = {"ACC_debt_law", "ACC_fiscal_decomp", "ACC_nominal_gdp", "ACC_okun_u"}
    missing_acc = sorted(req_acc - set(eqs.keys()))
    acc_ok = len(missing_acc) == 0
    if not acc_ok:
        errors.append(f"Missing required accounting identities: {missing_acc}")

    G = nx.Graph()
    eq_nodes = [("eq", k) for k in eqs]
    var_nodes = [("var", v) for v in endog]
    endog_set = set(endog)
    G.add_nodes_from(eq_nodes)
    G.add_nodes_from(var_nodes)
    for k, (eq, _) in eqs.items():
        for sym in eq.free_symbols:
            if sym.name in endog_set:
                G.add_edge(("eq", k), ("var", sym.name))
    M = nx.bipartite.maximum_matching(G, top_nodes=eq_nodes)
    unmatched_eq = [e[1] for e in eq_nodes if e not in M]
    unmatched_var = [v[1] for v in var_nodes if v not in M]
    closure_ok = (len(unmatched_eq) == 0 and len(unmatched_var) == 0)
    if unmatched_eq:
        errors.append(f"Overdetermined closure: unmatched equations {unmatched_eq}")
    if unmatched_var:
        errors.append(f"Underdetermined closure: unmatched variables {unmatched_var}")

    s = z3.Solver()
    zp = {k: z3.Real(k) for k in domain_box}
    for k, (lo, hi) in domain_box.items():
        s.add(zp[k] >= z3.RealVal(str(lo)), zp[k] <= z3.RealVal(str(hi)))
    if "M5_EXPECTATIONS_ANCHORED" in mechanisms:
        s.add(zp["lam_e"] + zp["anc_e"] <= z3.RealVal("0.98"))
        s.add(zp["rho_pi"] + zp["psi"] <= z3.RealVal("0.99"))
    params_sat = (s.check() == z3.sat)
    if not params_sat:
        errors.append("Z3 SMT: parameter restriction box is unsatisfiable.")

    denom_safe, denom_errs = z3_verify_all_denominators(eqs, domain_box)
    errors.extend(denom_errs)

    # Directed state-dependency reachability (for both accounting AND policy rate!)
    DG = nx.DiGraph()
    lag_map = {
        "pi_l": "pi", "slack_l": "slack", "u_l": "u", "b_l": "b",
        "s_prim_l": "s_prim", "i_l": "i_rate", "i_eff_l": "i_rate", "pi_e_l": "pi_e",
    }
    for _, (eq, _) in eqs.items():
        lhs_name = eq.lhs.name if eq.lhs.is_Symbol else None
        if lhs_name:
            for sym in eq.rhs.free_symbols:
                src = lag_map.get(sym.name, sym.name)
                if src in endog_set and src != lhs_name:
                    DG.add_edge(src, lhs_name)

    acc_paths: List[List[str]] = []
    for src in ("b", "s_prim"):
        if src in DG and "pi" in DG and nx.has_path(DG, src, "pi"):
            acc_paths.append(nx.shortest_path(DG, src, "pi"))
    acc_reaches_pi = len(acc_paths) > 0
    if not acc_reaches_pi:
        warnings.append("Accounting reachability (C4): Neither b nor s_prim has a directed path to pi.")

    i_reaches_slack = ("i_rate" in DG and "slack" in DG and nx.has_path(DG, "i_rate", "slack"))
    i_reaches_pi = ("i_rate" in DG and "pi" in DG and nx.has_path(DG, "i_rate", "pi"))
    if not i_reaches_slack:
        warnings.append("Monetary reachability (S2): Policy rate i_rate has no directed path to slack in the compiled equations (add M8_MONETARY_CREDIT for interest-rate demand channel).")

    # TRUE symbolic Jacobian computed directly from compiled equations `eqs` (fixes S1!)
    jac_states, spec_rad, jac_ok = _compute_symbolic_jacobian_spectral_radius(eqs, mechanisms)
    stable = bool(jac_ok and np.isfinite(spec_rad) and spec_rad < 1.0)
    if require_dynamic_stability and not stable:
        errors.append(
            f"Dynamic instability detected from symbolic Jacobian of compiled equations: spectral_radius={round(spec_rad, 4)} >= 1.0."
        )

    passed = all([dim_ok, acc_ok, closure_ok, params_sat, denom_safe, (stable if require_dynamic_stability else True)])
    return UnifiedVerificationReport(
        model_id=model_id,
        passed=passed,
        dimensional_ok=dim_ok,
        accounting_ok=acc_ok,
        closure_ok=closure_ok,
        z3_params_sat=params_sat,
        denominator_safe=denom_safe,
        accounting_reaches_inflation=acc_reaches_pi,
        accounting_paths_to_inflation=acc_paths,
        policy_rate_reaches_slack=i_reaches_slack,
        policy_rate_reaches_inflation=i_reaches_pi,
        jacobian_states=jac_states,
        jacobian_derived_symbolically=jac_ok,
        spectral_radius_at_default=round(spec_rad, 4) if np.isfinite(spec_rad) else float("inf"),
        dynamically_stable_at_default=stable,
        errors=errors,
        warnings=warnings,
        equations_symbolic={k: f"{eq.lhs} = {eq.rhs}   [{dim}]" for k, (eq, dim) in eqs.items()},
    )


def detect_inert_mechanisms(
    fitted_params: Dict[str, float],
    param_bounds: Dict[str, Tuple[float, float]],
    feature_stds: Dict[str, float],
    bound_tol: float = 1e-4,
    min_contrib_sd: float = 0.01,
) -> Dict[str, Dict[str, Any]]:
    out: Dict[str, Dict[str, Any]] = {}
    for pname, val in fitted_params.items():
        if pname not in param_bounds:
            continue
        lb, ub = param_bounds[pname]
        sd_x = feature_stds.get(pname, 1.0)
        contrib_sd = abs(val) * sd_x
        at_lb = abs(val - lb) <= bound_tol
        at_ub = abs(val - ub) <= bound_tol
        inert = (at_lb and abs(lb) < 1e-9) or (contrib_sd < min_contrib_sd)
        out[pname] = {
            "estimate": round(float(val), 5),
            "bounds": [lb, ub],
            "at_lower_bound": bool(at_lb),
            "at_upper_bound": bool(at_ub),
            "contribution_sd": round(float(contrib_sd), 5),
            "status": "MECHANISM_NOT_TESTED_INERT" if inert else "ACTIVE",
        }
    return out


def extract_written_denominators_from_str(expr_str: str) -> List[str]:
    tree = ast.parse(expr_str, mode="eval")
    denoms: List[str] = []

    class _DivVisitor(ast.NodeVisitor):
        def visit_BinOp(self, node: ast.BinOp) -> None:
            if isinstance(node.op, ast.Div):
                denoms.append(ast.unparse(node.right))
            self.generic_visit(node)

    _DivVisitor().visit(tree)
    return denoms


def _expr_to_z3_general(expr: sp.Expr, zmap: Dict[str, z3.ArithRef], extra_guards: List[Any]) -> Optional[z3.ArithRef]:
    if expr.is_Number:
        return z3.RealVal(str(sp.Rational(expr)))
    if expr.is_Symbol:
        return zmap[expr.name]
    if expr.is_Add:
        res = None
        for a in expr.args:
            p = _expr_to_z3_general(a, zmap, extra_guards)
            if p is None:
                return None
            res = p if res is None else (res + p)
        return res
    if expr.is_Mul:
        res = None
        for a in expr.args:
            p = _expr_to_z3_general(a, zmap, extra_guards)
            if p is None:
                return None
            res = p if res is None else (res * p)
        return res
    if expr.is_Pow:
        base_z = _expr_to_z3_general(expr.base, zmap, extra_guards)
        if base_z is None:
            return None
        if expr.exp.is_Integer:
            k = int(expr.exp)
            if k == 0:
                return z3.RealVal(1)
            if k > 0:
                acc = z3.RealVal(1)
                for _ in range(k):
                    acc = acc * base_z
                return acc
            extra_guards.append(base_z != 0)
            pos = z3.RealVal(1)
            for _ in range(-k):
                pos = pos * base_z
            return z3.RealVal(1) / pos
        if expr.exp == sp.Rational(1, 2) or expr.exp == sp.Rational(-1, 2):
            aux_name = f"__sqrt_{abs(hash(str(expr.base))) % 10**8}"
            if aux_name not in zmap:
                zmap[aux_name] = z3.Real(aux_name)
            r_var = zmap[aux_name]
            extra_guards.append(r_var >= 0)
            extra_guards.append(r_var * r_var == base_z)
            if expr.exp == sp.Rational(-1, 2):
                extra_guards.append(r_var > 0)
                return z3.RealVal(1) / r_var
            return r_var
        return None
    if isinstance(expr, sp.Max):
        parts = [_expr_to_z3_general(a, zmap, extra_guards) for a in expr.args]
        if any(p is None for p in parts):
            return None
        acc = parts[0]
        for p in parts[1:]:
            acc = z3.If(p > acc, p, acc)
        return acc
    if isinstance(expr, sp.Min):
        parts = [_expr_to_z3_general(a, zmap, extra_guards) for a in expr.args]
        if any(p is None for p in parts):
            return None
        acc = parts[0]
        for p in parts[1:]:
            acc = z3.If(p < acc, p, acc)
        return acc
    if isinstance(expr, sp.Abs):
        p = _expr_to_z3_general(expr.args[0], zmap, extra_guards)
        if p is None:
            return None
        return z3.If(p >= 0, p, -p)
    return None


def solve_exact_system_z3(
    relations: List[sp.Basic],
    written_denominator_exprs: Optional[List[sp.Expr]] = None,
    raw_relation_strings: Optional[List[str]] = None,
    symbol_map: Optional[Dict[str, sp.Symbol]] = None,
    reject_folded_boolean_true: bool = False,
) -> Dict[str, Any]:
    """Repaired exact real-algebraic Z3 solver (fixes M5-R09 / V5!).

    - Handles `sp.Eq(1/(x-1), 1/(x-1), evaluate=False)` by preserving both sides' denominators.
    - Supports `Abs(x)` directly (fixes V3).
    - Emits an explicit warning (or refuses if `reject_folded_boolean_true=True`) when a caller
      passes a pre-folded SymPy `S.true` without `raw_relation_strings` (warning that SymPy may
      have folded a pole identity like `1/(x-1) == 1/(x-1)` before the solver was called!).
    """
    folded_true_detected = False
    for rel in relations:
        if rel is sp.false or rel == False:  # noqa: E712
            return {"status": "unsat", "n_solutions_found": 0, "witnesses": [], "note": "Folded to False by symbol assumptions."}
        if rel is sp.true or rel == True:  # noqa: E712
            folded_true_detected = True

    if folded_true_detected and not raw_relation_strings and reject_folded_boolean_true:
        return {
            "status": "unsupported_folded_identity",
            "n_solutions_found": 0,
            "witnesses": [],
            "note": (
                "Input contained a pre-folded SymPy Boolean True without raw_relation_strings; "
                "SymPy may have cancelled a pole identity (e.g., 1/(x-1)=1/(x-1)) prior to solver invocation. "
                "Pass sp.Eq(..., evaluate=False) or raw_relation_strings."
            ),
        }

    all_syms: Set[sp.Symbol] = set()
    for rel in relations:
        if hasattr(rel, "free_symbols"):
            all_syms.update(rel.free_symbols)

    extra_denoms: List[sp.Expr] = list(written_denominator_exprs or [])
    if raw_relation_strings:
        loc = dict(symbol_map or {s.name: s for s in all_syms})
        for rs in raw_relation_strings:
            for dstr in extract_written_denominators_from_str(rs):
                d_expr = sp.sympify(dstr, locals=loc)
                extra_denoms.append(d_expr)
                all_syms.update(d_expr.free_symbols)

    user_sym_names = sorted(s.name for s in all_syms)
    zmap: Dict[str, z3.ArithRef] = {s.name: z3.Real(s.name) for s in all_syms}
    s = z3.Solver()
    extra_guards: List[Any] = []

    for sym in all_syms:
        if sym.is_positive:
            s.add(zmap[sym.name] > 0)
        elif sym.is_nonnegative:
            s.add(zmap[sym.name] >= 0)

    for de in extra_denoms:
        zd = _expr_to_z3_general(de, zmap, extra_guards)
        if zd is None:
            return {"status": "unsupported", "error": f"Cannot translate denominator {de}"}
        s.add(zd != 0)

    for rel in relations:
        if rel is sp.true or rel == True:  # noqa: E712
            continue
        if isinstance(rel, sp.Equality):
            zl = _expr_to_z3_general(rel.lhs, zmap, extra_guards)
            zr = _expr_to_z3_general(rel.rhs, zmap, extra_guards)
            if zl is None or zr is None:
                return {"status": "unsupported", "error": f"Cannot translate relation {rel}"}
            s.add(zl == zr)
        elif isinstance(rel, sp.StrictGreaterThan):
            zl = _expr_to_z3_general(rel.lhs, zmap, extra_guards)
            zr = _expr_to_z3_general(rel.rhs, zmap, extra_guards)
            if zl is None or zr is None:
                return {"status": "unsupported", "error": f"Cannot translate relation {rel}"}
            s.add(zl > zr)
        elif isinstance(rel, sp.GreaterThan):
            zl = _expr_to_z3_general(rel.lhs, zmap, extra_guards)
            zr = _expr_to_z3_general(rel.rhs, zmap, extra_guards)
            if zl is None or zr is None:
                return {"status": "unsupported", "error": f"Cannot translate relation {rel}"}
            s.add(zl >= zr)
        elif isinstance(rel, sp.StrictLessThan):
            zl = _expr_to_z3_general(rel.lhs, zmap, extra_guards)
            zr = _expr_to_z3_general(rel.rhs, zmap, extra_guards)
            if zl is None or zr is None:
                return {"status": "unsupported", "error": f"Cannot translate relation {rel}"}
            s.add(zl < zr)
        elif isinstance(rel, sp.LessThan):
            zl = _expr_to_z3_general(rel.lhs, zmap, extra_guards)
            zr = _expr_to_z3_general(rel.rhs, zmap, extra_guards)
            if zl is None or zr is None:
                return {"status": "unsupported", "error": f"Cannot translate relation {rel}"}
            s.add(zl <= zr)
        else:
            return {"status": "unsupported", "error": f"Unsupported relation type {type(rel).__name__}"}

    for g in extra_guards:
        s.add(g)

    if s.check() != z3.sat:
        return {"status": "unsat", "n_solutions_found": 0, "witnesses": []}

    witnesses: List[Dict[str, str]] = []
    max_enum = 5
    for _ in range(max_enum):
        m = s.model()
        w = {name: str(m.eval(zmap[name], model_completion=True)) for name in user_sym_names}
        witnesses.append(w)
        block = [zmap[name] != m.eval(zmap[name], model_completion=True) for name in user_sym_names]
        if not block:
            break
        s.add(z3.Or(*block))
        if s.check() != z3.sat:
            break

    status = "unique" if len(witnesses) == 1 else ("underdetermined_or_many" if len(witnesses) >= max_enum else "finite_multiple")
    out: Dict[str, Any] = {"status": status, "n_solutions_found": len(witnesses), "witnesses": witnesses}
    if folded_true_detected and not raw_relation_strings:
        out["warning"] = "Input contained pre-folded SymPy Boolean True; pass evaluate=False or raw_relation_strings to preserve cancelled poles."
    return out
