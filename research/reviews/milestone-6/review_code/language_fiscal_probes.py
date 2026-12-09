"""Reviewer probes of the language-disambiguation comparator and the fiscal design exercise (in-memory patches only;
the engine files are not modified).

Usage (repo root): PYTHONHASHSEED=0 research/milestone-5/.venv/bin/python research/reviews/milestone-6/review_code/language_fiscal_probes.py <out_json>
"""
from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO / "research" / "milestone-6" / "src"))

from m6.hypotheses.representation import CausalEstimand, compare_causal_estimands  # noqa: E402
import m6.empirical.fiscal_design_exercise as FDE  # noqa: E402

E = CausalEstimand.from_flexible


def language():
    out = {}
    a = E("A", "oil raised CPI", "total_causal_effect", "oil_price", "cpi", "+10%", (0, 4))
    b = E("B", "oil raised CPI", "total_causal_effect", "p_oil", "cpi", "+10%", (0, 4))
    out["synonym_node_names_interchangeable"] = compare_causal_estimands(a, b)["interchangeable"]
    c = E("C", "x", "total_causal_effect", "oil_price", "cpi", "+10%", (0, 4), mechanism_tag="cost_push")
    d = E("D", "x", "total_causal_effect", "oil_price", "cpi", "+10%", (0, 4), mechanism_tag="supply shock pass-through")
    out["same_estimand_different_mechanism_label_interchangeable"] = compare_causal_estimands(c, d)["interchangeable"]
    f = E("F", "x", "total_causal_effect", "oil_price", "cpi", "+10%", (0, 4))
    g = E("G", "x", "total_causal_effect", "oil_price", "cpi", "+10 percent", (0, 4))
    out["unit_text_variant_interchangeable"] = compare_causal_estimands(f, g)
    h1 = E("H1", "x", "total_causal_effect", "oil_price", "cpi", "+10%", (0, 4))
    h2 = E("H2", "x", "total_causal_effect", "oil_price", "cpi", "+10%", "0-4")
    out["horizon_format_variant_interchangeable"] = compare_causal_estimands(h1, h2)["interchangeable"]
    # New statements: the engine provides no generator of readings; the reviewer authors the readings and the
    # engine only checks pairwise field differences.
    out["new_statement_reading_generation_available"] = False
    out["note"] = ("disambiguate_economic_statement(statement, claims) takes caller-authored claims; it neither parses the "
                   "statement nor proposes readings. Equivalence is exact equality of 13 normalised fields.")
    return out


def fiscal():
    base = FDE.run_fiscal_experiment_design_exercise()
    def summary(rep):
        d = rep.get("design_report", rep)
        ev = d.get("evaluated_experiments", [])
        return {"status": d.get("recommendation_status"), "recommended": d.get("recommended_experiment_id"),
                "eig": {e["experiment"]["experiment_id"]: (e["expected_information_gain_bits"], e["discrimination_power_post80"], e["sufficiently_informative"]) for e in ev}}
    out = {"baseline": summary(base)}
    Orig = FDE.CandidateExperiment

    def patched(rel, contam, n):
        def factory(*args, **kw):
            if args and args[0] == "FISC_EXP_2_M5_PROPOSED_CBO_QUARTERLY_EVENT_STUDY":
                kw["measurement_reliability"] = {"z_cbo_news": rel, "tips_breakeven_1d": rel}
                kw["contamination_sd"] = {"cpi_q": contam, "tips_breakeven_1d": contam}
                kw["sample_size_n"] = n
            return Orig(*args, **kw)
        return factory
    for rel, contam, n in ((0.6, 0.6, 30), (0.9, 0.2, 30), (0.9, 0.2, 120), (0.25, 1.4, 120)):
        FDE.CandidateExperiment = patched(rel, contam, n)
        try:
            out[f"CBO_design_reliability_{rel}_contam_{contam}_N{n}"] = summary(FDE.run_fiscal_experiment_design_exercise())
        finally:
            FDE.CandidateExperiment = Orig
    out["note"] = ("All SCM coefficients and the CBO design's reliability (0.25), contamination (1.4/0.85) and N (30) are author-assigned; "
                   "the exercise uses no data (observational_data=None). Gates were raised to EIG>=0.30, power>=0.65 for this exercise.")
    return out


if __name__ == "__main__":
    res = {"language": language(), "fiscal": fiscal()}
    Path(sys.argv[1]).write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(res, indent=1, default=str)[:4000])
