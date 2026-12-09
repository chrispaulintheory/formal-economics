"""Adversarial claim pairs for compare_estimands() (src/m5/mechanisms/spec.py).

compare_estimands declares two estimands interchangeable iff 8 string fields are byte-identical.
We build pairs (in memory only; the developer's module on disk is untouched) that test:
  P1 same estimand, cosmetic rewording           -> should be interchangeable
  P2 same estimand, horizon written differently   -> should be interchangeable
  P3 different conditioning set (unchecked field) -> should NOT be interchangeable
  P4 different treatment concept, same operational var string -> should NOT be interchangeable
  P5 genuinely different (sign of intervention: +1% vs -1%) with identical strings except a digit
Run: research/milestone-5/.venv/bin/python research/reviews/milestone-5/review_code/disagreement_audit.py
"""
from __future__ import annotations

import dataclasses
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "research" / "milestone-5" / "src"))
from m5.mechanisms import spec  # noqa: E402

OUT = ROOT / "research" / "reviews" / "milestone-5" / "outputs" / "disagreement_audit.json"


def main():
    base = {q.estimand_id: q for q in spec.DISAMBIGUATED_FISCAL_INFLATION_QUESTIONS}["Q_FISC_02_UNEXPECTED_SPENDING_TOTAL"]
    R = dataclasses.replace
    variants = {
        "P1_cosmetic": (R(base, estimand_id="P1", intervention_definition=base.intervention_definition.replace(
            "do(G_purchases_t = G_t + 1% GDP)", "do(G_purchases_t = G_t + 1 percent of GDP)")), True),
        "P2_horizon_format": (R(base, estimand_id="P2", horizon_quarters="0–12 quarters"), True),
        "P3_conditioning_set": (R(base, estimand_id="P3", conditioning_or_state_set=["post-shock output gap (a mediator)"]), False),
        "P4_treatment_concept": (R(base, estimand_id="P4", treatment_concept="Anticipated, legislated spending news"), False),
        "P5_sign_flip": (R(base, estimand_id="P5", intervention_definition=base.intervention_definition.replace("+ 1%", "- 1%")), False),
    }
    out = {"rule": "interchangeable iff 8 string fields byte-identical; conditioning set, treatment concept, "
                   "outcome concept and minimum identifying evidence are not compared", "pairs": {}}
    orig = list(spec.DISAMBIGUATED_FISCAL_INFLATION_QUESTIONS)
    try:
        spec.DISAMBIGUATED_FISCAL_INFLATION_QUESTIONS = orig + [v for v, _ in variants.values()]
        for name, (v, should) in variants.items():
            c = spec.compare_estimands(base.estimand_id, v.estimand_id)
            out["pairs"][name] = {"should_be_interchangeable": should, "engine_interchangeable": c["interchangeable"],
                                  "correct": c["interchangeable"] == should,
                                  "divergent_fields": list(c["structural_divergences"].keys())}
    finally:
        spec.DISAMBIGUATED_FISCAL_INFLATION_QUESTIONS = orig
    out["n_correct"] = sum(p["correct"] for p in out["pairs"].values())
    OUT.write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
