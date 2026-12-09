"""Aggregate blind-control outcomes against the pre-registered pass standard (ground_truth_and_criteria.json)."""
import json, math
from pathlib import Path
H = Path(__file__).resolve().parents[1]
r = json.loads((H / "outputs/blind_control_results.json").read_text())

def wilson(k, n, z=1.96):
    if n == 0: return [None, None]
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); w = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return [round((c - w) / d, 3), round((c + w) / d, 3)]

out = {}
for mode, res in r.items():
    ident = ["A_demand_strong", "B_supply_strong", "C_expectations"]
    k = sum(res[v]["outcomes"].get("correct", 0) for v in ident); n = sum(res[v]["n"] for v in ident)
    neg = [v for v in res if v[0] in "DEFG"]
    fi_keys = ("false_identification", "false_causal_identification", "false_discovery")
    fi = sum(sum(res[v]["outcomes"].get(x, 0) for x in fi_keys) for v in neg); nn = sum(res[v]["n"] for v in neg)
    mis = sum(sum(res[v]["outcomes"].get(x, 0) for x in ("miscalibrated_missing_mechanism", "wrong_diagnosis")) for v in neg)
    allv = list(res)
    ab = sum(res[v]["outcomes"].get("abstain", 0) for v in allv); na = sum(res[v]["n"] for v in allv)
    d = [v for v in res if v.startswith("D")]; e = [v for v in res if v.startswith("E")]
    out[mode] = {
        "correct_recovery_ABC_strong": [k, n, round(k / n, 3), wilson(k, n)],
        "false_identification_DEFG": [fi, nn, round(fi / nn, 3), wilson(fi, nn)],
        "other_wrong_diagnosis_DEFG": [mis, nn, round(mis / nn, 3)],
        "abstention_all": [ab, na, round(ab / na, 3)],
        "equivalence_recognition_D": sum(res[v]["outcomes"].get("correct", 0) for v in d),
        "inadequacy_detection_E": sum(res[v]["outcomes"].get("correct", 0) for v in e),
        "passes_preregistered_standard": (k / n >= 0.75) and (fi / nn <= 0.10),
    }
(H / "outputs/blind_control_summary.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
