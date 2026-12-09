# Prospective Forecast Scorer Audit — Milestone 5 Independent Review

**Reviewer:** Claude · **Date:** 2026-12-08 · **Reviewed head:** `54f137f`

## 1. Summary

The register is preserved, and the integrity check works: a one-digit edit in a throwaway clone is detected. The scoring arithmetic is correct (Gaussian CRPS, PIT, log score, interval coverage, quarterly construction from complete months).

Four defects should be fixed before the first real scoring run, which falls on 2027-02-14:

1. **Every unconditional forecast is labelled as an unscoreable conditional scenario** (48/48 scored US unconditional records). The register writes `"UNCONDITIONAL"` and the scorer tests `!= "unconditional"`.
2. **Not idempotent.** Scoring the same vintage twice appends two ledger entries, with no duplicate detection. "Append-only" is not the same as "idempotent".
3. **ALFRED multi-vintage files crash the loader** (`ValueError: Length mismatch`). The loader assumes exactly two columns, yet ALFRED is the stated first-release source.
4. **No consistency check between a vintage's release date and its contents.** A file holding data through 2028 can be labelled "released 2027-01-15" and is scored without complaint.

## 2. What was checked

Script: `review_code/prospective_scorer_audit.py` → `outputs/prospective_scorer_audit.json`.

- All CLI calls write to a scratch ledger.
- The developer's `results/prospective_evaluation_ledger.jsonl` was not touched.
- The tamper test ran in a `git clone --shared` copy.

| Item (directive §17) | Finding |
|---|---|
| Register `0210958` unchanged | **Yes**: git blob and SHA-256 `f5913c51…` match; tamper test detects a one-digit edit |
| Target definition | "Cumulative h-quarter annualised inflation". The scorer averages quarterly annualised log rates over the window, which is consistent |
| Horizons | h = 1–4 from origin 2026Q3. Windows run from 2026Q4, a quarter **in progress at registration** (2026-12-09 UTC). The register labels it `NOWCAST_IN_PROGRESS_QUARTER`, and the scorer separately reports the ≥ 2027Q1 sub-window. Handled correctly |
| Publication dates | `scheduled_evaluation_date` is carried through. The release date is a free-text argument and is not checked (defect 4) |
| First-release vs revised | `--vintage-type` is a label only. Revised and first-release entries sit in the same ledger with no link between them. Acceptable if the analysis later groups by label, but nothing enforces it |
| Benchmarks | random walk (Atkeson–Ohanian), AR(4) and SPF errors are carried per record. SPF is a single 2026Q4 value reused across horizons, so SPF comparisons beyond h = 1 are not like-for-like |
| Missing outcomes | Synthetic release sequence: Dec-2026 release → 6 scored; a Feb-2027 partial-quarter release → still 6 (partial Q1 correctly withheld); Mar-2027 → 12; Dec-2027 → 33. **A single missing month** (dropped Feb 2027) leaves every window that includes 2027Q1 pending **permanently** (6 scored instead of 33), with no explicit status for this case. That matters: BLS skipped the October 2025 CPI release |
| Historical logging | append-only JSONL with input-file SHA-256s, which is good |
| Idempotence | **Fails** (defect 2) |
| Original predictions preserved | **Yes** |
| Conditional scenarios | grouped separately by `forecast_type` in the summaries, which is correct. But the caveat flag is wrong for all records (defect 1), so a reader cannot tell them apart from the flag |
| Non-US economies | need a pre-built quarterly CSV; there is no loader for official sources, and their target definitions are not documented in the scorer |

## 3. Are the original forecasts specified well enough to score?

**Mostly yes** for the 48 US unconditional records: the target series, window, point, SD and intervals are explicit.

Two weaknesses are inherited from M4:

- **Low discrimination between models.** Several models have nearly identical points, so the realised outcome will barely separate them. The developer acknowledges this.
- **Gaussian scoring of intervals that are not exactly Gaussian.** The register's PI80 and SD are not consistent. For the first record, μ ± 1.2816·SD = [−0.57, 4.50], but the registered PI80 is [−0.40, 4.37]. CRPS and log score use the SD, while coverage uses the stated intervals.

The six conditional scenarios cannot be scored ex ante, as the developer says.

## 4. Reproduce

```bash
cd /Volumes/projects/formal_economics
research/milestone-5/.venv/bin/python research/reviews/milestone-5/review_code/prospective_scorer_audit.py
```
