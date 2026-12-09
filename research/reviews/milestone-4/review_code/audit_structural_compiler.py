"""Reviewer counterexamples and checks for the Milestone 4 structural compiler and estimator.

Does not modify research/milestone-4. Imports its frozen code read-only and probes it.

Run (repository root):
  research/milestone-4/.venv/bin/python -I research/reviews/milestone-4/review_code/audit_structural_compiler.py

Writes research/reviews/milestone-4/outputs/structural_compiler_audit.json
"""
from __future__ import annotations

import inspect
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import sympy as sp

ROOT = Path(__file__).resolve().parents[4]
M4 = ROOT / "research" / "milestone-4"
sys.path.insert(0, str(M4 / "src"))

from m4.compiler import structural as S  # noqa: E402
from m4.compiler.catalog_models import MODEL_BY_ID, CANDIDATE_MODELS  # noqa: E402
from m4.estimation.structural_model import fit_structural_model, forecast_structural_model, _fit_bounded_ridge  # noqa: E402

OUT = ROOT / "research" / "reviews" / "milestone-4" / "outputs"
US = pd.read_csv(M4 / "data" / "processed" / "US_rich_quarterly.csv", index_col=0)
res = {}


# ---------------------------------------------------------------------------------------------
# C1. Z3 denominator check silently skips any factor containing a symbol outside {g, pi, slack_l, theta_u}
# ---------------------------------------------------------------------------------------------
def c1_z3_denominator_blind_spot():
    spec = MODEL_BY_ID["T02_Conventional_NK_Supply"]
    _, eqs, params, _ = S._build_symbolic_system(spec)
    phi_pi, b_l, b_bar, pi = sp.symbols("phi_pi b_l b_bar pi", real=True)
    cases = {
        # phi_pi is admissible on [0, 3], so phi_pi - 1 = 0 is admissible
        "parameter_denominator_phi_pi_minus_1": sp.Eq(pi, 1 / (phi_pi - 1)),
        # debt gap can be zero at any date
        "state_denominator_debt_gap": sp.Eq(pi, 1 / (b_l - b_bar)),
        # control: the developer's own injected defect (slack_l is in the Z3 symbol map)
        "control_slack_l": sp.Eq(pi, 1 / sp.Symbol("slack_l", real=True)),
    }
    out = {}
    for name, eq in cases.items():
        eqs2 = dict(eqs)
        eqs2["REVIEW_extra"] = (eq, "%/yr")
        sat, denom_safe, _, errs = S._z3_verify_params_and_denominators(spec, eqs2, params)
        out[name] = {"denominator_can_vanish_on_domain": True, "z3_denominator_safe_reported": denom_safe,
                     "errors": errs}
    out["finding"] = ("_sympy_to_z3 returns None for any factor with a symbol outside "
                      "{g, pi, slack_l, theta_u}; the caller then `continue`s, so such denominators are "
                      "certified safe without any check. Only the control case is caught.")
    return out


# ---------------------------------------------------------------------------------------------
# C2. 'Dimensional consistency' is not computed: every check string is the literal "ok"
# ---------------------------------------------------------------------------------------------
def c2_dimensional_check_is_vacuous():
    src = inspect.getsource(S._build_symbolic_system)
    n_ok = src.count('"ok"))')
    spec = MODEL_BY_ID["T02_Conventional_NK_Supply"]
    _, eqs, _, dim_checks = S._build_symbolic_system(spec)
    # Construct a genuinely dimension-inconsistent inflation equation WITHOUT the inject flag
    b_l = sp.Symbol("b_l", real=True)
    pi_eq, unit = eqs["BEH_inflation"]
    eqs["BEH_inflation"] = (sp.Eq(pi_eq.lhs, pi_eq.rhs + b_l), unit)  # adds a %GDP stock to a %/yr rate
    dim_errs = [m for _, m in dim_checks if m != "ok"]
    closure_ok, *_ = S._check_closure_bipartite(list(S._build_symbolic_system(spec)[0]), eqs)
    return {
        "literal_ok_strings_in_builder": n_ok,
        "units_algebra_present": ("Unit" in src) or ("dimension" in src.lower() and "def " in src.lower() and "units" in src.lower()),
        "inconsistent_equation_added": str(eqs["BEH_inflation"][0]),
        "dimensional_errors_reported": dim_errs,
        "closure_still_ok": closure_ok,
        "finding": ("No unit algebra exists. dimensional_ok is False only when spec.inject_dimensional_mismatch is "
                    "set, because that branch appends a hand-written error string. The negative test "
                    "therefore tests the flag, not a dimensional checker. Same for accounting_ok, which only "
                    "checks that equation NAMES are present in a dict."),
    }


# ---------------------------------------------------------------------------------------------
# C3. The verified symbolic system is not the system that is estimated and simulated
# ---------------------------------------------------------------------------------------------
def c3_verified_vs_estimated_mismatch():
    spec = MODEL_BY_ID["T02_Conventional_NK_Supply"]
    comp = S.compile_and_verify(spec, "US")
    sym_pi = comp.verification.equations_symbolic["BEH_inflation"]
    fit = fit_structural_model(spec, US.loc[:"2019Q4"], "US")
    p = fit.params
    return {
        "symbolic_BEH_inflation_verified": sym_pi,
        "numerical_equation_estimated": "pi_t = c_pi + rho_pi*pi_{t-1} + psi*pi_e_{t-1} + kappa_lin*slack_{t-1} + beta_oil*pi_oil_t + beta_oil_lag*pi_oil_{t-1} + beta_imp*pi_imp_{t-1}",
        "fitted_pre2020": {k: round(p[k], 4) for k in ("c_pi", "rho_pi", "psi")},
        "symbolic_restriction_rho_plus_psi_eq_1_and_no_intercept": "psi*pi_e + (1 - psi)*pi_l, intercept c_pi",
        "fitted_rho_plus_psi": round(p["rho_pi"] + p["psi"], 4),
        "symbolic_unfunded_l_is_free_symbol": "unfunded_l (M7) and slack_pos_sq (M2) are free symbols, not functions of b, s_prim, slack",
        "finding": ("SymPy/Z3 verify a system with convex expectation weights, contemporaneous pi_e and a "
                    "fiscal-valuation regressor unconnected to debt; the estimator fits a different equation "
                    "(free intercept, independent rho_pi and psi, lagged pi_e) and the simulator uses yet "
                    "another expectations timing. Verification does not certify the estimated model."),
    }


# ---------------------------------------------------------------------------------------------
# C4. Accounting substrate cannot affect inflation forecasts of models without M6/M7
# ---------------------------------------------------------------------------------------------
def c4_accounting_irrelevance():
    hist = US.loc[:"2022Q4"].copy()
    out = {}
    for mid in ("S01_Core_Accounting_Inertial", "T01_Conventional_NK_Lite", "T02_Conventional_NK_Supply",
                "H02_Nonlinear_PC_Supply_Exp", "T08_Cost_Push_Conflict_Exp", "H09_US_Survey_Exp_NK_Supply",
                "H03_SFC_Fiscal_Supply_Exp", "T06_FTPL_Inspired_Sticky_Supply", "H08_Full_Composite_8Mech"):
        spec = MODEL_BY_ID[mid]
        f0 = fit_structural_model(spec, hist, "US")
        fc0 = forecast_structural_model(f0, hist, horizons=(1, 4, 8), n_sim=60, seed=7)
        # Corrupt every fiscal/debt input: debt x3, surplus sign flipped and scaled, 10y yield +5pp
        h2 = hist.copy()
        h2["gov_debt_gdp"] *= 3.0
        h2["d_debt_gdp"] = h2["gov_debt_gdp"].diff()
        h2["primary_surplus_gdp"] = -3.0 * h2["primary_surplus_gdp"]
        h2["yield_10y"] += 5.0
        f1 = fit_structural_model(spec, h2, "US")
        fc1 = forecast_structural_model(f1, h2, horizons=(1, 4, 8), n_sim=60, seed=7)
        d = {h: round(fc1["horizons"][h]["point_cum"] - fc0["horizons"][h]["point_cum"], 6) for h in (1, 4, 8)}
        debt_change = round(fc1["horizons"][8]["debt_gdp_point"] - fc0["horizons"][8]["debt_gdp_point"], 2)
        out[mid] = {"mechanisms": list(spec.mechanisms), "inflation_forecast_change_pp": d,
                    "debt_forecast_change_pp_gdp_h8": debt_change,
                    "inflation_invariant": all(abs(v) < 1e-9 for v in d.values())}
    n_inv = sum(v["inflation_invariant"] for v in out.values())
    out["finding"] = (f"{n_inv}/{len(out)} probed models produce bit-identical inflation forecasts when debt is tripled, "
                      "the primary balance is reversed and yields rise 5pp. Debt and the fiscal balance feed inflation "
                      "only through M6 (via slack) and M7. For the remaining models the 'shared accounting substrate' "
                      "is simulated alongside inflation but cannot constrain it.")
    n_no_fiscal = sum(1 for m in CANDIDATE_MODELS if not ({"M6_FISCAL_TRANSFER_DEMAND", "M7_FISCAL_VALUATION_FTPL"} & set(m.mechanisms)))
    out["models_without_M6_or_M7"] = f"{n_no_fiscal}/24"
    return out


# ---------------------------------------------------------------------------------------------
# C5. Pre-2020 bound-pinned parameters and unconstrained counterparts (T05, T01/T07, M2, M8 credit)
# ---------------------------------------------------------------------------------------------
def c5_bound_pinning():
    out = {}
    dev = US.loc[:"2019Q4"]
    for mid in ("T05_FTPL_Inspired_Core", "T01_Conventional_NK_Lite", "T07_Private_Credit_Monetary",
                "S06_Fiscal_Valuation_FTPL", "H02_Nonlinear_PC_Supply_Exp", "S01_Core_Accounting_Inertial"):
        f = fit_structural_model(MODEL_BY_ID[mid], dev, "US")
        out[mid] = {k: round(v, 4) for k, v in f.params.items()
                    if k in ("c_pi", "rho_pi", "psi", "kappa_lin", "kappa_nl", "phi_ftpl", "delta_cr", "delta_ds", "sigma_r")}
    out["identical_T05_S01_inflation_eq"] = all(abs(out["T05_FTPL_Inspired_Core"][k] - out["S01_Core_Accounting_Inertial"][k]) < 1e-9 for k in ("c_pi", "rho_pi"))
    # Unconstrained OLS counterpart of S06 inflation equation pre-2020 (same regressor construction)
    from m4.estimation.structural_model import _compute_unfunded_proxy
    for end in ("2019Q4", "2022Q4", "2025Q3"):
        df = US.loc[:end]
        fS06 = fit_structural_model(MODEL_BY_ID["S06_Fiscal_Valuation_FTPL"], df, "US")
        b0 = fS06.baselines
        pi = df["pi_cpi"].values
        sp_ = df["primary_surplus_gdp"].values
        b = df["gov_debt_gdp"].values
        db = df["d_debt_gdp"].fillna(0).values
        unf = _compute_unfunded_proxy(sp_[:-1], b[:-1], db[:-1], b0["d_bar"], b0["b_bar"], max(0.0, fS06.params["gamma_b"]))
        X = np.column_stack([np.ones(len(pi) - 1), pi[:-1], unf])
        y = pi[1:]
        ok = np.all(np.isfinite(X), axis=1) & np.isfinite(y)
        beta, *_ = np.linalg.lstsq(X[ok], y[ok], rcond=None)
        resid = y[ok] - X[ok] @ beta
        s2 = resid @ resid / (ok.sum() - 3)
        se = np.sqrt(np.diag(s2 * np.linalg.inv(X[ok].T @ X[ok])))
        out[f"S06_unconstrained_OLS_through_{end}"] = {
            "phi_ftpl_ols": round(float(beta[2]), 4), "se": round(float(se[2]), 4), "t": round(float(beta[2] / se[2]), 2),
            "bounded_ridge_phi_ftpl": round(fS06.params["phi_ftpl"], 4),
            "share_of_quarters_with_unfunded_gt_0": round(float(np.mean(unf > 0)), 3),
            "unfunded_max": round(float(np.max(unf)), 2),
        }
    out["finding"] = ("Pre-2020, every mechanism coefficient of T05 (psi, kappa_lin, phi_ftpl) sits at its lower bound 0, "
                      "so T05 is numerically identical to the null S01; likewise T07 = T01 because delta_cr = delta_ds = 0. "
                      "'Ties the null' is therefore an identity, not an empirical finding. The unconstrained pre-2020 "
                      "phi_ftpl is reported above: the zero is produced by the non-negativity bound.")
    return out


# ---------------------------------------------------------------------------------------------
# C6. M5 expectations-updating equation is mis-timed relative to how the expectations series is built
# ---------------------------------------------------------------------------------------------
def c6_expectations_timing():
    df = US.loc[:"2019Q4"]
    pe = df["pi_exp_adaptive"].values
    pi = df["pi_cpi"].values
    dpe = pe[1:] - pe[:-1]
    # Engine's regression (lagged pi):  dpe_t = lam*(pi_{t-1} - pe_{t-1}) + anc*(2 - pe_{t-1})
    Xl = np.column_stack([pi[:-1] - pe[:-1], 2.0 - pe[:-1]])
    bl, *_ = np.linalg.lstsq(Xl, dpe, rcond=None)
    # Construction rule (prepare.py): pe_t = 0.60 pe_{t-1} + 0.15 pi_t + 0.25*2
    Xc = np.column_stack([pi[1:] - pe[:-1], 2.0 - pe[:-1]])
    bc, *_ = np.linalg.lstsq(Xc, dpe, rcond=None)
    fit = fit_structural_model(MODEL_BY_ID["T02_Conventional_NK_Supply"], df, "US")
    return {
        "construction_rule_prepare_py": "pi_exp_adaptive_t = 0.60*pi_e_{t-1} + 0.15*pi_t + 0.25*2.0 (hard-coded)",
        "ols_with_contemporaneous_pi_(true_timing)": {"lam_e": round(float(bc[0]), 4), "anc_e": round(float(bc[1]), 4)},
        "ols_with_lagged_pi_(engine_timing)": {"lam_e": round(float(bl[0]), 4), "anc_e": round(float(bl[1]), 4)},
        "engine_bounded_ridge_estimate": {"lam_e": round(fit.params["lam_e"], 4), "anc_e": round(fit.params["anc_e"], 4)},
        "finding": ("For the adaptive variant, M5 'estimates' a rule the data pipeline already imposed (0.15/0.25 toward 2%), "
                    "and does so with the wrong timing, roughly doubling the anchoring weight. The simulator then updates "
                    "with contemporaneous pi_t using the mis-estimated weights. 'Expectations anchoring' in the adaptive models "
                    "is a hard-coded shrinkage toward 2%, not a measured expectations mechanism."),
    }


def main():
    for name, fn in [("C1_z3_denominator_blind_spot", c1_z3_denominator_blind_spot),
                     ("C2_dimensional_check_vacuous", c2_dimensional_check_is_vacuous),
                     ("C3_verified_vs_estimated_mismatch", c3_verified_vs_estimated_mismatch),
                     ("C4_accounting_irrelevance", c4_accounting_irrelevance),
                     ("C5_bound_pinning", c5_bound_pinning),
                     ("C6_expectations_timing", c6_expectations_timing)]:
        print(f"== {name}")
        res[name] = fn()
        print(json.dumps(res[name], indent=1, default=str)[:2500])
    (OUT / "structural_compiler_audit.json").write_text(json.dumps(res, indent=2, default=str))


if __name__ == "__main__":
    main()
