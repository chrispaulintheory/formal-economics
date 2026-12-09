# Milestone 5 — Automated Prospective Forecast Scoring Workflow

> [!NOTE]
> **Operational Repairs Applied (`2026-12-08`, resolving `PROSPECTIVE_FORECAST_SCORER_AUDIT.md` ahead of 2027-02-14):**  
> Following Claude's audit, five operational defects in `scorer.py` and `score_prospective_cli.py` were repaired without touching the immutable `0210958` register or existing ledger entry #1: (1) case-insensitive unconditional check (`forecast_type.lower() != "unconditional"`) fixing the 48/48 mislabeling bug; (2) idempotent duplicate-run detection in `append_to_ledger`; (3) ALFRED multi-vintage CSV loader support; (4) release-date vs. max-observation-date consistency guard; and (5) explicit `PENDING_MISSING_MONTH_IN_QUARTER` status when a single month is omitted from an otherwise elapsed quarter. Verified by `research/milestone-5/tests/test_prospective_scorer_fixes.py`.

**Immutable Register Preserved Byte-for-Byte:** `research/milestone-4/results/prospective_forecasts.json` (Git commit `0210958`, SHA-256 `f5913c51b958729f...`)  
**Executable Scorer & CLI:** [scorer.py](file:///Volumes/projects/formal_economics/research/milestone-5/src/m5/prospective/scorer.py), [score_prospective_cli.py](file:///Volumes/projects/formal_economics/research/milestone-5/scripts/score_prospective_cli.py)  
**Append-Only Historical Ledger:** [prospective_evaluation_ledger.jsonl](file:///Volumes/projects/formal_economics/research/milestone-5/results/prospective_evaluation_ledger.jsonl)

---

## 1. Integrity Guarantees & Preservation Policy (§18)

1. **Zero Modification of Registered Predictions:** Before every scoring run, `verify_immutable_register()` checks BOTH the exact Git blob hash (`git rev-parse 0210958:research/milestone-4/results/prospective_forecasts.json`) AND the SHA-256 digest (`f5913c51b958729f...`) of the working-copy register. If even a single byte differs, the scorer aborts with exit code `2`.
2. **No Retrospective Rule Changes:** Evaluates the exact originally registered targets (annualized cumulative quarterly log CPI inflation over horizons $h = 1, 2, 4, 8$), exact registered information sets, and exact original scoring rules (error, absolute error, squared error, 80% and 95% interval coverage, Gaussian PIT, closed-form Gaussian CRPS, and Gaussian log score), alongside registered benchmarks (`RW-AO`, `AR(4)`, `SPF`).
3. **Vintage & Release Provenance:** Every ledger entry records `--vintage-label`, `--vintage-type` (`first_release` vs `revised`), `--release-date`, exact SHA-256 hashes of every input data file, and UTC scoring timestamp.
4. **Two-Window Transparency (Fixing M4 Nowcast Labeling):** Following Claude's `PROSPECTIVE_FORECAST_AUDIT.md`, every scored record reports BOTH the full registered cumulative window AND the **genuinely future sub-window (`>= 2027Q1`)**, along with `n_nowcast_quarters_in_window` ($\le 2026Q4$). Hypothetical conditional stress scenarios are explicitly flagged `HYPOTHETICAL_CONDITIONAL_SCENARIO_NOT_EX_ANTE_SCOREABLE`.
5. **Explicit Missing/Pending Tracking:** Records whose target windows have not yet been released are never silently dropped—they are explicitly logged under `pending_records` with `status: "PENDING_FUTURE_RELEASE"` and `missing_quarters`.
6. **Honest Operational Scope:** **No background monitoring daemon is running or claimed.** This deliverable provides a deterministic, reproducible command-line workflow suitable for manual execution or future scheduled automation after each official statistical release.

---

## 2. Verification & Current Baseline Status (December 2026)

| Verification Run | Register `0210958` Integrity | Result |
|---|---|---|
| `--self-test` (synthetic complete path through `2028Q4`) | `OK` (`f5913c51b958729f...`) | **`84 / 84` records scored**, `0` pending (ledger untouched) |
| `--self-test` (synthetic partial path through `2027Q3`) | `OK` (`f5913c51b958729f...`) | **`27` US records scored**, `57` pending (ledger untouched) |
| Baseline snapshot run (`CPIAUCSL.csv`, release `2026-11-13`, `first_release`) | `OK` (`f5913c51b958729f...`) | **`0` scored, `84` pending** (`PENDING_FUTURE_RELEASE`), appended as entry #1 in `prospective_evaluation_ledger.jsonl` |

---

## 3. Reproducible CLI Usage for Future Releases

```bash
# 1. Verify self-test without modifying ledger:
research/milestone-5/.venv/bin/python research/milestone-5/scripts/score_prospective_cli.py --self-test

# 2. Score US 2027Q3 first release (scheduled ~mid-November 2027):
research/milestone-5/.venv/bin/python research/milestone-5/scripts/score_prospective_cli.py \
    --us-cpi /path/to/CPIAUCSL_vintage_2027_11.csv \
    --vintage-label US_CPI_2027Q3_first_release \
    --vintage-type first_release \
    --release-date 2027-11-14

# 3. Re-score later with revised vintage (appends new entry; NEVER overwrites first_release!):
research/milestone-5/.venv/bin/python research/milestone-5/scripts/score_prospective_cli.py \
    --us-cpi /path/to/CPIAUCSL_vintage_2028_03_revised.csv \
    --vintage-label US_CPI_2027Q3_revised_2028Q1 \
    --vintage-type revised \
    --release-date 2028-03-15
```

Any defect discovered in an original v1.0.0 prediction (e.g., identical cross-country point forecasts due to M4 bound collapse `C5`, or unscoreable hypothetical conditional scenarios) is preserved intact in `0210958` and documented here rather than overwritten; future higher-discrimination forecasts (`v1.1`, focusing on model pairs separated by $>1$ predictive SD) would be registered in a separate versioned file.
