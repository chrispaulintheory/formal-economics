"""Run Milestone 6 Economic Language Disambiguation (§20) & Deferred Fiscal Design Exercise (§21)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

M6_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(M6_DIR / "src"))

from m6.empirical.fiscal_design_exercise import run_fiscal_experiment_design_exercise
from m6.language import build_oil_inflation_disambiguation


def main() -> None:
    lang = build_oil_inflation_disambiguation()
    fisc = run_fiscal_experiment_design_exercise()
    out = {
        "oil_inflation_language_disambiguation": lang,
        "deferred_fiscal_experiment_design_exercise": fisc,
    }
    out_path = M6_DIR / "results" / "m6_language_and_fiscal_design.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, indent=2), encoding="utf-8")

    print(f"[M6 Language] '{lang['informal_statement']}' -> {lang['n_distinct_formal_claims']} formal claims, {lang['n_interchangeable_pairs']}/{lang['n_pairs_checked']} interchangeable.")
    print(f"[M6 Fiscal Design Exercise] recommendation_status={fisc['recommendation_status']}, recommended_feasible={fisc['recommended_experiment_id']}, most_informative_hypothetical={fisc['most_informative_hypothetical_id']}")
    for e in fisc["evaluated_experiments"]:
        print(f"  #{e['informativeness_rank']} {e['experiment']['experiment_id']:55s} EIG={e['expected_information_gain_bits']:.4f} bits, power80={e['discrimination_power_post80']:.2f}, feas={e['experiment']['feasibility']}, suff={e['sufficiently_informative']}")
    print(f"Saved -> {out_path}")


if __name__ == "__main__":
    main()
