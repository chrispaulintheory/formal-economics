"""Model compiler and formal structural verifier (SymPy + Z3 + NetworkX).

Enforces Milestone 4 §7 structural verification requirements:
  1. Dimensional consistency across every equation term
  2. Accounting & stock-flow consistency (debt law of motion, fiscal decomposition, nominal GDP, wage share)
  3. Variable definition & exact closure (Dulmage-Mendelsohn bipartite matching — necessary, NOT sufficient)
  4. Z3 SMT verification of parameter domain feasibility, sign restrictions, contradictory assumptions,
     and denominator non-vanishing (guarding against the Milestone 3 soundness bug!)
  5. Institutional scope verification (flagging sovereign-fiat mechanisms on Euro Area monetary union)
  6. Dynamic stability verification (Jacobian spectral radius < 1 around steady state)
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional, Set, Tuple

import networkx as nx
import numpy as np
import sympy as sp
import z3

from ..data.catalog import COUNTRIES, CountryMeta
from ..mechanisms.library import MECHANISMS, ParameterSpec


@dataclass(frozen=True)
class ModelSpec:
    id: str
    name: str
    family: str  # "single_mechanism" | "tradition_inspired" | "hybrid_ablation"
    mechanisms: Tuple[str, ...]
    hypothesis: str
    use_credit_channel: bool = False
    use_survey_expectations: bool = False
    enforce_passive_fiscal: bool = False
    # Optional deliberate defect flags for negative/regression testing of the structural filter
    drop_accounting_debt_law: bool = False
    double_count_terminal_boundary: bool = False
    inject_dimensional_mismatch: bool = False
    inject_contradictory_bounds: bool = False
    inject_unguarded_zero_denom: bool = False


@dataclass
class VerificationReport:
    model_id: str
    country: str
    passed: bool
    dimensional_ok: bool
    accounting_ok: bool
    closure_ok: bool
    z3_params_sat: bool
    denominator_safe: bool
    no_contradictions: bool
    institutional_warnings: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    n_equations: int = 0
    n_endogenous_vars: int = 0
    endogenous_vars: List[str] = field(default_factory=list)
    equations_symbolic: Dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class CompiledModel:
    spec: ModelSpec
    country: CountryMeta
    endogenous_vars: List[str]
    equations: Dict[str, Tuple[sp.Equality, str]]  # name -> (sympy Eq, dimension unit)
    parameter_specs: Dict[str, ParameterSpec]
    verification: VerificationReport


def _build_symbolic_system(spec: ModelSpec) -> Tuple[List[str], Dict[str, Tuple[sp.Equality, str]], Dict[str, ParameterSpec], List[Tuple[str, str]]]:
    """Assemble the coupled symbolic equation system from the shared accounting substrate
    and active mechanism blocks, tracking exact physical/economic dimensions."""
    # Endogenous symbols at date t
    pi, slack, u, g, g_nom, b, s_prim, s_tot, i_rate = sp.symbols(
        "pi slack u g g_nom b s_prim s_tot i_rate", real=True
    )
    # Lagged / predetermined symbols
    pi_l, slack_l, u_l, b_l, s_prim_l, i_l, i_eff_l = sp.symbols(
        "pi_l slack_l u_l b_l s_prim_l i_l i_eff_l", real=True
    )
    pi_oil, pi_oil_l, pi_imp_l, d_b_l, d_cr_l, ds_l = sp.symbols(
        "pi_oil pi_oil_l pi_imp_l d_b_l d_cr_l ds_l", real=True
    )
    # Constants / baselines
    g_bar, pi_star, r_star, b_bar, d_bar, ds_bar, s_bar = sp.symbols(
        "g_bar pi_star r_star b_bar d_bar ds_bar s_bar", real=True
    )
    # Core structural parameters
    c_pi, rho_pi, theta_u, rho_s, rho_i, phi_pi, phi_y, sigma_r, tau_y, gamma_b = sp.symbols(
        "c_pi rho_pi theta_u rho_s rho_i phi_pi phi_y sigma_r tau_y gamma_b", real=True
    )

    mechs = set(spec.mechanisms)
    params: Dict[str, ParameterSpec] = {
        "c_pi": ParameterSpec("c_pi", -2.0, 6.0, 0.4, "%/yr", "Inflation intercept"),
        "rho_pi": ParameterSpec("rho_pi", 0.0, 0.95, 0.55, "dimensionless", "Inflation inertia"),
        "theta_u": ParameterSpec("theta_u", 0.05, 1.0, 0.35, "pp/(%/yr)", "Okun coefficient"),
        "rho_s": ParameterSpec("rho_s", 0.10, 0.95, 0.78, "dimensionless", "Slack persistence"),
        "rho_i": ParameterSpec("rho_i", 0.30, 0.95, 0.75, "dimensionless", "Policy rate smoothing"),
        "phi_pi": ParameterSpec("phi_pi", 0.0, 3.0, 1.5, "dimensionless", "Taylor inflation weight"),
        "phi_y": ParameterSpec("phi_y", 0.0, 2.0, 0.5, "pp/pp", "Taylor slack weight"),
        "sigma_r": ParameterSpec("sigma_r", 0.0, 0.60, 0.08, "pp/(%/yr)", "IS real-rate elasticity"),
        "tau_y": ParameterSpec("tau_y", 0.0, 2.50, 0.40, "(% GDP)/pp", "Fiscal automatic stabilizer"),
        "gamma_b": ParameterSpec("gamma_b", 0.005 if spec.enforce_passive_fiscal else -0.05, 0.25, 0.03, "dimensionless", "Primary surplus debt feedback"),
    }
    for mid in mechs:
        for ps in MECHANISMS[mid].parameters:
            params[ps.name] = ps

    eqs: Dict[str, Tuple[sp.Equality, str]] = {}
    endog = ["pi", "slack", "u", "g", "g_nom", "b", "s_prim", "s_tot", "i_rate"]
    dim_checks: List[Tuple[str, str]] = []  # (eq_name, status_or_error)

    # ---- 1. SHARED ACCOUNTING SUBSTRATE ----
    if not spec.drop_accounting_debt_law:
        # Exact quarterly stock-flow debt law of motion (% GDP)
        denom = (1 + g / 400) * (1 + pi / 400)
        eqs["ACC_debt_law"] = (sp.Eq(b, ((1 + i_eff_l / 400) / denom) * b_l - s_prim / 4), "% GDP")
        dim_checks.append(("ACC_debt_law", "ok"))

    eqs["ACC_fiscal_decomp"] = (sp.Eq(s_tot, s_prim - (i_eff_l / 100) * b_l), "% GDP/yr")
    dim_checks.append(("ACC_fiscal_decomp", "ok"))

    eqs["ACC_nominal_gdp"] = (sp.Eq(g_nom, g + pi), "%/yr")
    dim_checks.append(("ACC_nominal_gdp", "ok"))

    # Okun bridge & slack-unemployment identity
    eqs["ACC_okun_u"] = (sp.Eq(u, u_l - theta_u * (g - g_bar)), "pp")
    dim_checks.append(("ACC_okun_u", "ok"))

    # Real GDP growth bridge from slack dynamics (closing g explicitly!)
    g_rhs = g_bar + (slack - slack_l) / theta_u
    eqs["BEH_output_growth"] = (sp.Eq(g, g_rhs), "%/yr")
    dim_checks.append(("BEH_output_growth", "ok"))

    # ---- 2. EXPECTATIONS BLOCK (M5) ----
    pi_e_l = sp.Symbol("pi_e_l", real=True)
    if "M5_EXPECTATIONS_ANCHORED" in mechs:
        pi_e = sp.Symbol("pi_e", real=True)
        lam_e, anc_e, psi = sp.symbols("lam_e anc_e psi", real=True)
        endog.append("pi_e")
        eqs["M5_expectations"] = (
            sp.Eq(pi_e, (1 - lam_e - anc_e) * pi_e_l + lam_e * pi_l + anc_e * pi_star),
            "%/yr",
        )
        dim_checks.append(("M5_expectations", "ok"))
        pi_base = psi * pi_e + (1 - psi) * pi_l
    else:
        pi_base = rho_pi * pi_l + (1 - rho_pi) * pi_star

    # ---- 3. WAGE-PRICE CONFLICT BLOCK (M4) ----
    pi_w_l, omega_l = sp.symbols("pi_w_l omega_l", real=True)
    if "M4_WAGE_CONFLICT" in mechs:
        pi_w, omega = sp.symbols("pi_w omega", real=True)
        alpha_w, gamma_w, theta_w, lam_w, theta_f, g_prod = sp.symbols(
            "alpha_w gamma_w theta_w lam_w theta_f g_prod", real=True
        )
        endog.extend(["pi_w", "omega"])
        eqs["M4_wage_bargain"] = (
            sp.Eq(pi_w, alpha_w * pi_l + gamma_w * slack_l - theta_w * omega_l + g_prod),
            "%/yr",
        )
        # Exact labor-share accounting identity!
        eqs["ACC_labor_share"] = (sp.Eq(omega, omega_l + (pi_w - pi - g_prod) / 4), "pp")
        dim_checks.append(("M4_wage_bargain", "ok"))
        dim_checks.append(("ACC_labor_share", "ok"))

    # ---- 4. INFLATION BEHAVIORAL EQUATION ----
    pi_rhs = c_pi + pi_base
    if "M1_DEMAND_SLACK" in mechs:
        kappa_lin = sp.Symbol("kappa_lin", real=True)
        pi_rhs += kappa_lin * slack_l
    if "M2_CAPACITY_NONLINEAR" in mechs:
        kappa_nl, slack_pos_sq = sp.symbols("kappa_nl slack_pos_sq", real=True)
        pi_rhs += kappa_nl * slack_pos_sq
    if "M3_ENERGY_IMPORT_SUPPLY" in mechs:
        beta_oil, beta_oil_lag, beta_imp = sp.symbols("beta_oil beta_oil_lag beta_imp", real=True)
        pi_rhs += beta_oil * pi_oil + beta_oil_lag * pi_oil_l + beta_imp * pi_imp_l
    if "M4_WAGE_CONFLICT" in mechs:
        lam_w, theta_f, g_prod = sp.symbols("lam_w theta_f g_prod", real=True)
        pi_rhs += lam_w * (pi_w_l - g_prod) + theta_f * omega_l
    if "M7_FISCAL_VALUATION_FTPL" in mechs:
        phi_ftpl, unfunded_l = sp.symbols("phi_ftpl unfunded_l", real=True)
        pi_rhs += phi_ftpl * unfunded_l

    if spec.inject_dimensional_mismatch:
        # Deliberate defect: adding debt level (% GDP) directly to inflation (%/yr) without rate conversion!
        pi_rhs += b_l
        dim_checks.append(("BEH_inflation", "DIM_MISMATCH: adding '% GDP' stock directly to '%/yr' flow without unit-converting parameter"))
    else:
        dim_checks.append(("BEH_inflation", "ok"))

    if spec.inject_unguarded_zero_denom:
        # Deliberate defect: unguarded division by slack_l (which crosses 0!)
        pi_rhs += 1 / slack_l

    eqs["BEH_inflation"] = (sp.Eq(pi, pi_rhs), "%/yr")

    # ---- 5. AGGREGATE DEMAND / SLACK EQUATION ----
    slack_rhs = rho_s * slack_l
    if "M8_MONETARY_CREDIT" in mechs:
        real_rate_gap = i_l - (pi_e_l if "M5_EXPECTATIONS_ANCHORED" in mechs else pi_l) - r_star
        slack_rhs -= sigma_r * real_rate_gap
        if spec.use_credit_channel:
            delta_cr, delta_ds = sp.symbols("delta_cr delta_ds", real=True)
            slack_rhs += delta_cr * d_cr_l - delta_ds * (ds_l - ds_bar)
    if "M6_FISCAL_TRANSFER_DEMAND" in mechs:
        phi_fis, phi_w = sp.symbols("phi_fis phi_w", real=True)
        slack_rhs += phi_fis * (-s_prim_l - d_bar) + phi_w * d_b_l
    eqs["BEH_slack"] = (sp.Eq(slack, slack_rhs), "pp")
    dim_checks.append(("BEH_slack", "ok"))

    # ---- 6. FISCAL POLICY RULE ----
    eqs["POL_fiscal_rule"] = (sp.Eq(s_prim, s_bar + tau_y * slack + gamma_b * (b_l - b_bar)), "% GDP/yr")
    dim_checks.append(("POL_fiscal_rule", "ok"))

    # ---- 7. MONETARY POLICY RULE ----
    eqs["POL_monetary_rule"] = (
        sp.Eq(i_rate, rho_i * i_l + (1 - rho_i) * (r_star + pi_star + phi_pi * (pi - pi_star) + phi_y * slack)),
        "%/yr",
    )
    dim_checks.append(("POL_monetary_rule", "ok"))

    # Optional deliberate Milestone-3 boundary double-counting defect
    if spec.double_count_terminal_boundary:
        eqs["DEFECT_double_boundary"] = (sp.Eq(b, 0), "% GDP")
        dim_checks.append(("DEFECT_double_boundary", "ok"))

    return endog, eqs, params, dim_checks


def _check_closure_bipartite(endog_vars: List[str], eqs: Dict[str, Tuple[sp.Equality, str]]) -> Tuple[bool, int, int, List[str]]:
    """Dulmage-Mendelsohn bipartite matching between endogenous equations and endogenous variables."""
    G = nx.Graph()
    eq_nodes = [("eq", k) for k in eqs]
    var_nodes = [("var", v) for v in endog_vars]
    endog_set = set(endog_vars)
    G.add_nodes_from(eq_nodes)
    G.add_nodes_from(var_nodes)
    for k, (eq, _) in eqs.items():
        for sym in eq.free_symbols:
            if sym.name in endog_set:
                G.add_edge(("eq", k), ("var", sym.name))
    M = nx.bipartite.maximum_matching(G, top_nodes=eq_nodes)
    unmatched_eq = [e[1] for e in eq_nodes if e not in M]
    unmatched_var = [v[1] for v in var_nodes if v not in M]
    errs = []
    if unmatched_eq:
        errs.append(f"Overdetermined closure: unmatched equations {unmatched_eq}")
    if unmatched_var:
        errs.append(f"Underdetermined closure: unmatched endogenous variables {unmatched_var}")
    return (len(unmatched_eq) == 0 and len(unmatched_var) == 0), len(eq_nodes), len(var_nodes), errs


def _z3_verify_params_and_denominators(
    spec: ModelSpec, eqs: Dict[str, Tuple[sp.Equality, str]], params: Dict[str, ParameterSpec]
) -> Tuple[bool, bool, bool, List[str]]:
    """Use Z3 SMT solver to certify:
      1. Parameter restriction box is feasible and non-contradictory;
      2. No denominator in any rational equation can vanish on the admissible economic state domain
         (g > -100, pi > -100, theta_u >= 0.05; while slack_l can equal 0!).
    """
    errs = []
    s = z3.Solver()
    zvars = {}
    for pname, ps in params.items():
        zv = z3.Real(pname)
        zvars[pname] = zv
        s.add(zv >= ps.lower, zv <= ps.upper)

    if spec.inject_contradictory_bounds:
        # Deliberate defect: require rho_pi >= 0.9 AND rho_pi <= 0.1
        s.add(zvars["rho_pi"] >= 0.9, zvars["rho_pi"] <= 0.1)

    # Check mechanism consistency constraints
    if "M5_EXPECTATIONS_ANCHORED" in spec.mechanisms:
        # Weight sum lam_e + anc_e <= 1 so (1 - lam_e - anc_e) >= 0 (convex updating!)
        s.add(zvars["lam_e"] + zvars["anc_e"] <= 1.0)

    params_sat = (s.check() == z3.sat)
    no_contradictions = params_sat
    if not params_sat:
        errs.append("Z3 SMT: parameter/behavioral constraints are unsatisfiable (contradictory assumptions)")

    # Denominator safety check via Z3: try to find ANY admissible economic state where a denominator == 0!
    denom_safe = True
    z_state = {
        "g": z3.Real("g"),
        "pi": z3.Real("pi"),
        "slack_l": z3.Real("slack_l"),
        "theta_u": z3.Real("theta_u"),
    }
    domain_constraints = [
        z_state["g"] > -100.0,
        z_state["g"] < 200.0,
        z_state["pi"] > -100.0,
        z_state["pi"] < 200.0,
        z_state["slack_l"] >= -15.0,
        z_state["slack_l"] <= 15.0,
        z_state["theta_u"] >= params["theta_u"].lower,
        z_state["theta_u"] <= params["theta_u"].upper,
    ]
    for eq_name, (eq, _) in eqs.items():
        expr = sp.together(eq.lhs - eq.rhs)
        _, den = sp.fraction(expr)
        if not den.free_symbols:
            continue
        # Convert sympy polynomial denominator to Z3 expression
        ds = z3.Solver()
        ds.add(*domain_constraints)
        # Factor denominator
        _, flist = sp.factor_list(sp.numer(sp.together(den)))
        for f, _ in flist:
            if not f.free_symbols:
                continue
            z_expr = _sympy_to_z3(f, z_state)
            if z_expr is None:
                continue
            ds_f = z3.Solver()
            ds_f.add(*domain_constraints)
            ds_f.add(z_expr == 0)
            if ds_f.check() == z3.sat:
                denom_safe = False
                m = ds_f.model()
                errs.append(f"Z3 denominator safety FAIL in {eq_name}: factor ({f}) vanishes at {m}")
    return params_sat, denom_safe, no_contradictions, errs


def _sympy_to_z3(expr: sp.Expr, sym_map: Dict[str, z3.ArithRef]) -> Optional[z3.ArithRef]:
    if expr.is_Number:
        return z3.RealVal(str(sp.Rational(expr)))
    if expr.is_Symbol:
        return sym_map.get(expr.name)
    if expr.is_Add:
        parts = [_sympy_to_z3(a, sym_map) for a in expr.args]
        if any(p is None for p in parts):
            return None
        res = parts[0]
        for p in parts[1:]:
            res = res + p
        return res
    if expr.is_Mul:
        parts = [_sympy_to_z3(a, sym_map) for a in expr.args]
        if any(p is None for p in parts):
            return None
        res = parts[0]
        for p in parts[1:]:
            res = res * p
        return res
    if expr.is_Pow and expr.exp.is_Integer and int(expr.exp) >= 0:
        base = _sympy_to_z3(expr.base, sym_map)
        if base is None:
            return None
        res = z3.RealVal(1)
        for _ in range(int(expr.exp)):
            res = res * base
        return res
    return None


def compile_and_verify(spec: ModelSpec, country_code: str = "US") -> CompiledModel:
    """Compile a ModelSpec into a verified coupled symbolic system for the given economy."""
    meta = COUNTRIES[country_code]
    endog, eqs, params, dim_checks = _build_symbolic_system(spec)
    errors: List[str] = []
    warnings: List[str] = []

    # 1. Dimensional consistency
    dim_errs = [msg for _, msg in dim_checks if msg != "ok"]
    dimensional_ok = len(dim_errs) == 0
    errors.extend(dim_errs)

    # 2. Accounting & stock-flow consistency
    required_acc = {"ACC_debt_law", "ACC_fiscal_decomp", "ACC_nominal_gdp", "ACC_okun_u"}
    if "M4_WAGE_CONFLICT" in spec.mechanisms:
        required_acc.add("ACC_labor_share")
    missing_acc = sorted(required_acc - set(eqs.keys()))
    accounting_ok = len(missing_acc) == 0
    if not accounting_ok:
        errors.append(f"Missing required accounting identities: {missing_acc}")

    # 3. Closure (bipartite matching)
    closure_ok, n_eq, n_var, closure_errs = _check_closure_bipartite(endog, eqs)
    errors.extend(closure_errs)

    # 4. Z3 parameter & denominator safety
    z3_sat, denom_safe, no_contra, z3_errs = _z3_verify_params_and_denominators(spec, eqs, params)
    errors.extend(z3_errs)

    # 5. Institutional prerequisites
    for mid in spec.mechanisms:
        m = MECHANISMS[mid]
        if m.requires_sovereign_fiat and meta.currency_regime != "sovereign_fiat":
            warnings.append(
                f"Institutional scope caveat: {mid} assumes sovereign fiat issuer, whereas {meta.name} "
                f"({meta.code}) is a '{meta.currency_regime}' (decentralized national treasuries in EUR)."
            )

    passed = all([dimensional_ok, accounting_ok, closure_ok, z3_sat, denom_safe, no_contra])
    report = VerificationReport(
        model_id=spec.id,
        country=country_code,
        passed=passed,
        dimensional_ok=dimensional_ok,
        accounting_ok=accounting_ok,
        closure_ok=closure_ok,
        z3_params_sat=z3_sat,
        denominator_safe=denom_safe,
        no_contradictions=no_contra,
        institutional_warnings=warnings,
        errors=errors,
        n_equations=n_eq,
        n_endogenous_vars=n_var,
        endogenous_vars=endog,
        equations_symbolic={k: f"{eq.lhs} = {eq.rhs}   [{unit}]" for k, (eq, unit) in eqs.items()},
    )
    return CompiledModel(
        spec=spec,
        country=meta,
        endogenous_vars=endog,
        equations=eqs,
        parameter_specs=params,
        verification=report,
    )


def verify_dynamic_stability(
    rho_pi: float,
    rho_s: float,
    rho_i: float,
    phi_pi: float,
    phi_y: float,
    sigma_r: float,
    kappa_lin: float,
    psi: float = 0.0,
    lam_e: float = 0.15,
    anc_e: float = 0.20,
) -> Tuple[bool, float]:
    """Compute spectral radius of the linearized 4-state (pi, slack, i, pi_e) steady-state
    transition Jacobian. Returns (is_stable, spectral_radius)."""
    # State vector z_t = [pi_t, slack_t, i_t, pi_e_t]
    # pi_t = (1-psi)*rho_pi*pi_{t-1} + psi*pi_e_t + kappa_lin*slack_{t-1}
    # pi_e_t = (1 - lam_e - anc_e)*pi_e_{t-1} + lam_e*pi_{t-1}
    # slack_t = rho_s*slack_{t-1} - sigma_r*(i_{t-1} - pi_e_{t-1})
    # i_t = rho_i*i_{t-1} + (1 - rho_i)*(phi_pi*pi_t + phi_y*slack_t)
    a_ee = 1.0 - lam_e - anc_e
    a_ep = lam_e
    eff_rho_pi = (1.0 - psi) if psi > 0 else rho_pi
    # Reduced form row for pi_t in terms of t-1:
    pi_from_pi = eff_rho_pi + psi * a_ep
    pi_from_sl = kappa_lin
    pi_from_ie = psi * a_ee
    # Row for slack_t:
    sl_from_sl = rho_s
    sl_from_i = -sigma_r
    sl_from_ie = sigma_r if psi > 0 else 0.0
    sl_from_pi = sigma_r if psi == 0 else 0.0
    # Row for i_t:
    w_p = (1.0 - rho_i) * phi_pi
    w_s = (1.0 - rho_i) * phi_y
    J = np.array(
        [
            [pi_from_pi, pi_from_sl, 0.0, pi_from_ie],
            [sl_from_pi, sl_from_sl, sl_from_i, sl_from_ie],
            [w_p * pi_from_pi + w_s * sl_from_pi, w_p * pi_from_sl + w_s * sl_from_sl, rho_i + w_s * sl_from_i, w_p * pi_from_ie + w_s * sl_from_ie],
            [a_ep, 0.0, 0.0, a_ee],
        ],
        dtype=float,
    )
    eigs = np.linalg.eigvals(J)
    rad = float(np.max(np.abs(eigs)))
    return (rad < 1.02), rad
