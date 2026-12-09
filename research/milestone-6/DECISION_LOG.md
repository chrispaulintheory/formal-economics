# Milestone 6 — Decision Log

**Scope:** Autonomous research engineering decisions for Milestone 6 (*The Economic Hypothesis and Experiment Engine*).  
**Policy:** Record all architectural, methodological, data-provenance, and scope decisions concisely as they are made. Never rewrite prior entries; append dated updates.

---

| ID | Phase | Decision | Rationale |
|---|---|---|---|
| **D1** | Review Resolution | Preserve `research/milestone-5/src/m5/` (except operational fixes to `prospective/scorer.py` & `score_prospective_cli.py`) and all `research/milestone-5/results/*.json` untouched; build the new Milestone 6 engine cleanly in `research/milestone-6/src/m6/`. | Guarantees exact reproducibility of Milestone 5 historical artifacts and Claude's review scripts while fixing the operational 2027-02-14 prospective scorer bugs immediately and isolating Milestone 6's new assumption-epistemology and experiment-design architecture. |
| **D2** | Review Resolution | Commit all Milestone 5 documentation corrections, the review-resolution register (`MILESTONE_5_REVIEW_RESOLUTION.md`), and the prospective-scorer operational fixes in a standalone commit BEFORE writing any new Milestone 6 engine code or experiments. | Strictly honors Directive §2 and §26 ("Commit documentation corrections separately before beginning the new experiments"). |
| **D3** | Review Resolution | Defer the proposed FTPL-vs-capacity empirical fiscal event study; execute oil supply vs global demand using published research (Känzig 2021 / Kilian / Baumeister–Hamilton), and evaluate the fiscal question strictly as an experiment-design exercise at the end of Milestone 6. | Follows Directive §15, §21 and Claude's `MILESTONE_6_RECOMMENDATION.md` §2. |
| **D4** | Environment | Create a project-local Python virtual environment `research/milestone-6/.venv` (reusing the pinned scientific stack from M5: `numpy`, `scipy`, `pandas`, `statsmodels`, `linearmodels`, `networkx`, `z3-solver`, `sympy`, `dowhy`, `scikit-learn`, `pytest`, `PyYAML`, `openpyxl`). | Keeps M6 cleanly reproducible, pinned, and lightweight without introducing bloated custom causal libraries (Directive §23). |
