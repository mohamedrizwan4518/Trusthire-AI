# TRUSTHIRE AI — FINAL PRE-PAPER READ-ONLY REVIEW REPORT

**Date:** 2026-12-19  
**Branch:** `critical-audit-remediation`  
**Audit Type:** Strictly Read-Only Verification (Zero modifications to scoring formulas, evidence classifier, datasets, security, database, fairness, or IEEE paper)  
**Reviewed Target:** [CTFS_COMPONENT_IMPROVEMENT_REPORT.md](file:///c:/Users/smile/Desktop/trusthire/CTFS_COMPONENT_IMPROVEMENT_REPORT.md) and active codebase

---

## Recommendation: **APPROVE** *(for IEEE Paper Update, with One Medium Pre-Existing Parser Caveat Logged)*

All six CTFS component and JD parser improvements match [CTFS_COMPONENT_IMPROVEMENT_REPORT.md](file:///c:/Users/smile/Desktop/trusthire/CTFS_COMPONENT_IMPROVEMENT_REPORT.md), preserve $\text{CTFS} = 0.35\,\text{JF} + 0.25\,\text{SE} + 0.20\,\text{ER} + 0.10\,\text{CO} + 0.10\,\text{AU}$ and the unmodified 4-class evidence classifier, maintain numerical parity between live and persisted API responses, pass all automated backend (`28/28`) and frontend (`3/3`, exit `0`) tests, and do not disturb security, authentication, database schema, fairness evaluation, or benchmark/holdout labels.  
One **Medium** pre-existing defect in `resume_parser.py` (`total_experience_years` full-text duration fallback counting `Education` year ranges such as `2021 - 2025`) is documented below as an independent parser fix recommendation rather than a defect in the CTFS formulas themselves.

---

## 1. Nine-Point Verification Matrix

| # | Review Requirement | Verified Status | Evidence & Code Grounding |
|---:|---|---|---|
| **1** | **Accurate Documentation of All 6 Changes** | **Verified** | Every formula, weight, file reference, benchmark score (`P@5=0.8000`, `R@5=1.0000`, `NDCG@5=1.0000`), and limitation in [CTFS_COMPONENT_IMPROVEMENT_REPORT.md](file:///c:/Users/smile/Desktop/trusthire/CTFS_COMPONENT_IMPROVEMENT_REPORT.md) matches [matcher.py](file:///c:/Users/smile/Desktop/trusthire/backend/matching/matcher.py), [ctfs_engine.py](file:///c:/Users/smile/Desktop/trusthire/backend/scoring/ctfs_engine.py), [verifier.py](file:///c:/Users/smile/Desktop/trusthire/backend/evidence/verifier.py), [jd_parser.py](file:///c:/Users/smile/Desktop/trusthire/backend/nlp/jd_parser.py), and the 3 frontend files. |
| **2** | **Formula Audit & Live-vs-Persisted Parity (`JF, ER, SE, CO, AU`)** | **Verified** | `JF = 0.55 Req + 0.29 Sem + 0.10 TFIDF + 0.06 Edu` sums to `1.00` (`ER` excluded, zero double-counting). `ER` (`0.20`), `CO` (`0.10`), and `AU` (`0.10`) compute identically across `evaluate_candidate_job_match` / `compute_ctfs_score`. `SE` uses the single shared helper `compute_weighted_se_score()` (`0.75 / 0.20 / 0.05`) in both live evaluation ([verifier.py](file:///c:/Users/smile/Desktop/trusthire/backend/evidence/verifier.py)) and persisted retrieval ([analysis_service.py](file:///c:/Users/smile/Desktop/trusthire/backend/services/analysis_service.py)), verified by `test_cross_job_evidence_persistence_preserves_distinct_job_evaluations`. |
| **3** | **Internships & Projects vs. Full-Time Employment** | **Verified** | Practical equivalency is capped at `min(0.50, 0.35 * n_intern + 0.20 * n_proj)` only when `candidate_years < max(1.0, min_years)`. In edge testing on a `2+` yr ML JD: `C5` (`2` internships + `2` projects, `0` FT yrs) scored `ER = 51.93` (`CTFS 80.22`) vs. `C6` (`3` yr FT ML Eng) at `ER = 89.99` (`CTFS 88.89`); on a `5+` yr JD, `ER = 44.64` vs. `70.20`. |
| **4** | **ER Edge Cases (No Relevant Exp / No Duration)** | **Verified with 1 Parser Caveat** | Zero-evidence keyword-only (`C1`): `ER = 0.00`. Undocumented irrelevant HR work (`C2`): `ER = 5.06` (`min_exp=2.0`). `5`-yr irrelevant Sales (`C3`): `ER = 16.44` (`CTFS = 24.48`). **Caveat (Finding 1):** If a resume has `0` work experience and `"2021 - 2025"` in `Education` (`C7`), `resume_parser.py:260-262` assigns `total_experience_years = 4.0`, yielding `ER = 65.82`. |
| **5** | **Frontend Display & Explanation Sync** | **Verified** | `0.55 ReqMatch + 0.29 Semantic + 0.10 TF-IDF + 0.06 Edu` is consistent across [CandidateDossierDrawer.tsx](file:///c:/Users/smile/Desktop/trusthire/frontend/src/components/CandidateDossierDrawer.tsx#L226), [CTFSPage.tsx](file:///c:/Users/smile/Desktop/trusthire/frontend/src/pages/CTFSPage.tsx#L72), [ExplainabilityPage.tsx](file:///c:/Users/smile/Desktop/trusthire/frontend/src/pages/ExplainabilityPage.tsx#L57), [App.test.tsx](file:///c:/Users/smile/Desktop/trusthire/frontend/src/App.test.tsx#L99), [reports.py](file:///c:/Users/smile/Desktop/trusthire/backend/api/reports.py#L287), and [explainer.py](file:///c:/Users/smile/Desktop/trusthire/backend/explainability/explainer.py). Interactive CTFS weight defaults `(0.35, 0.25, 0.20, 0.10, 0.10)` match `CTFS_WEIGHTS`. |
| **6** | **Vitest `EPERM` Root Cause & Clean Execution** | **Resolved** | `vitest` pre-flight check `ensureInstalled("jsdom")` (`cli-api.DqsSTaIi.js:5095`) walks parent directories above `trusthire\frontend` to `C:\Users\smile\package.json`, hitting sandbox `EPERM` even though `frontend/node_modules/jsdom` exists (`25.0.1`). Running with `$env:VITEST_SKIP_INSTALL_CHECKS="1"` skips only the pre-flight probe (preserving full `jsdom` execution) and passes `3/3` tests cleanly with **exit code `0`**. |
| **7** | **Historical Report & Labels Untouched** | **Verified** | [EXPERIMENTAL_BENCHMARK_REPORT.md](file:///c:/Users/smile/Desktop/trusthire/EXPERIMENTAL_BENCHMARK_REPORT.md), [benchmark_dataset.json](file:///c:/Users/smile/Desktop/trusthire/datasets/benchmark_dataset.json), [evidence_holdout_dataset.json](file:///c:/Users/smile/Desktop/trusthire/datasets/evidence_holdout_dataset.json), and [IEEE_RESEARCH_PAPER_ALIGNMENT.md](file:///c:/Users/smile/Desktop/trusthire/documentation/IEEE_RESEARCH_PAPER_ALIGNMENT.md) have zero CTFS-task edits. |
| **8** | **Evidence Classifier Unmodified / Not Tuned on Holdout** | **Verified** | `_classify_evidence()`, `_compute_snippet_relevance()`, and `EVIDENCE_SOURCE_WEIGHTS` in [verifier.py](file:///c:/Users/smile/Desktop/trusthire/backend/evidence/verifier.py) were untouched. Re-running `evaluate_evidence_holdout.py` produced identical metrics: **`70/73` (`95.89%`)**, **`0.9307` Macro-F1**, and the exact same 3 misclassifications (`H4 Agile`, `H4 JavaScript`, `H5 NLP`). |
| **9** | **Security, Auth, DB Schema, & Fairness Untouched** | **Verified** | No changes to `auth.py`, `deps.py`, `models/`, Alembic migrations, `fairness/evaluator.py`, or `api/fairness.py` beyond prior Phase 1–3 remediation; all security, DB migration, cross-job persistence, and fairness tests pass (`28/28`). |

---

## 2. Issues Found & Severity Classification

| Severity | Location | Finding | Recommendation |
|---|---|---|---|
| **Medium** | [resume_parser.py](file:///c:/Users/smile/Desktop/trusthire/backend/nlp/resume_parser.py#L260-L262) (`parse_resume_text`) | **Pre-existing Education Date-Range Fallback Defect:** When `Experience` is empty (`exp_years == 0.0`), `_estimate_duration_years(text)` scans the entire raw resume string. A student listing `"B.Tech Computer Science, State Univ, 2021 - 2025"` (`C7`) is assigned `total_experience_years = 4.0`, yielding `ER = 65.82` on a `2+` yr JD (`CTFS = 68.61`). | Fix in a follow-up parser patch by restricting `_estimate_duration_years()` fallback to `experience` + `internships` (never `education`) while keeping `CTFS` formulas unchanged. |
| **Low** | [analysis_service.py](file:///c:/Users/smile/Desktop/trusthire/backend/services/analysis_service.py#L287-L320) (`load_persisted_evidence_summary`) | **Minor Schema Field Omission on Persisted Read:** Live `evaluate_skill_evidence()` includes `"job_relevance_tier"` on each item in `skills_evidence`, whereas DB reconstruction omits `"job_relevance_tier"` from persisted item dicts (`overall_se_score` still matches via `compute_weighted_se_score`). | Populate `"job_relevance_tier"` inside `load_persisted_evidence_summary()` if future UI components display per-skill job tiers from persisted payloads. |
| **Low** | [matcher.py](file:///c:/Users/smile/Desktop/trusthire/backend/matching/matcher.py#L91-L108) (`_compute_experience_relevance`) | **Small Residual `ER` for Unrelated Tenure & `min_exp = 1.0` Dated-Intern Stacking:** (a) Unrelated `5`-yr Sales (`C3`) retains `ER = 16.44` via low generic embedding similarity (`sem * 1.40`); (b) at `min_exp = 1.0`, a dated 6-mo intern (`0.5` yrs + `0.5` equiv = `1.0` eff yr) reaches `duration_score = 1.0` and outscores a concise `3`-yr expert lacking separate project/cert sections (`CTFS 88.67` vs `84.58`). | Acceptable within `[0, 100]` (`C3` stays at `CTFS = 24.48`; expert leads at `min_exp >= 2.0`); document transparently in the IEEE paper's Limitations section. |
| **Info** | `frontend/` Vitest Sandbox Probe (`cli-api.DqsSTaIi.js:5095`) | `npm test` exits `1` inside Windows workspace sandbox due to `ensureInstalled("jsdom")` walking up to `C:\Users\smile\package.json` (`EPERM`). | Execute Vitest safely in sandboxed CI/agents via `$env:VITEST_SKIP_INSTALL_CHECKS="1"; cd frontend; npm test` (exits `0`, `3/3` pass in real `jsdom`). |

---

## 3. Edge-Case Verification Outputs (`review_edge_cases.py`, Read-Only)

| Synthetic Edge Profile (`parsed yrs`) | `min_exp = 0.0` CTFS (`ER`) | `min_exp = 2.0` CTFS (`ER`) | `min_exp = 5.0` CTFS (`ER`) |
|---|---:|---:|---:|
| `C1_ZeroExp_ZeroIntern_ZeroProj_OnlySkills` (`0.0`) | **35.09** (`0.00`) | **35.09** (`0.00`) | **35.09** (`0.00`) |
| `C2_ZeroExp_UndocumentedDuration_IrrelevantWork` (`0.0`) | **21.95** (`11.26`) | **20.71** (`5.06`) | **20.71** (`5.06`) |
| `C3_FiveYr_IrrelevantWork` (`5.0` Sales Director, 0 skill match) | **24.48** (`16.44`) | **24.48** (`16.44`) | **24.48** (`16.44`) |
| `C4_Grad_UndatedIntern_2Proj` (`0.0` formal, 1 intern + 2 projs) | **80.48** (`74.13`) | **74.37** (`43.55`) | **73.14** (`37.44`) |
| `C5_Grad_2Intern_2Proj` (`0.0` formal, 2 interns + 2 projs) | **87.52** (`88.39`) | **80.22** (`51.93`) | **78.77** (`44.64`) |
| `C6_FullTime_3Yr_DomainExpert` (`3.0` yr FT ML Eng) | **88.89** (`89.99`) | **88.89** (`89.99`) | **84.93** (`70.20`) |
| `C7_EducDatesTrap_NoExp_EduRange` (`4.0` misparsed from `2021 - 2025` edu) | **68.61** (`65.82`) | **68.61** (`65.82`) | **67.45** (`60.02`) |

---

## 4. Exact Test Results & Command Exit Codes

| Check | Exact Command Executed | Exit Code | Result Observed |
|---|---|---|---|
| **Backend Pytest** | `.\backend\.venv\Scripts\python.exe -m pytest tests/ -v` | **`0`** | **28 passed, 0 failed, 0 skipped** (`57.53s`) |
| **Benchmark Eval** | `.\backend\.venv\Scripts\python.exe scripts\evaluate_experiments.py` | **`0`** | `TrustHire-Bench-v1.1`: `P@5=0.8000`, `R@5=1.0000`, `NDCG@5=1.0000` (`10413.15 ms`) |
| **Holdout Evidence** | `.\backend\.venv\Scripts\python.exe scripts\evaluate_evidence_holdout.py` | **`0`** | `TrustHire-Evidence-Holdout-v1`: `70/73` (`95.89%`), `Macro-F1 = 0.9307` (`6301.46 ms`) |
| **Frontend Vitest (Raw)** | `cd frontend; npm test` | **`1`** | `3/3` tests passed in `App.test.tsx`, but pre-flight `ensureInstalled` logged `EPERM: open 'C:\Users\smile\package.json'` |
| **Frontend Vitest (Safe)** | `$env:VITEST_SKIP_INSTALL_CHECKS="1"; cd frontend; npm test` | **`0`** | **1 test file passed (`App.test.tsx`), 3/3 tests passed** (`7.00s`), `0` warnings/errors |
| **Frontend Build** | `cd frontend; npm run build` | **`0`** | `tsc -b && vite build`; `2387` modules transformed, `0` errors (`8.44s`) |

---

## 5. Remaining Limitations & Honesty Disclosures

1. **No Independent Real-World Validation Claimed:** Both `TrustHire-Bench-v1.1` (`10` resumes, `2` jobs, `32` claims) and `TrustHire-Evidence-Holdout-v1` (`10` resumes, `73` claims), plus the synthetic sensitivity profiles, are **synthetic author-constructed cohorts**. They demonstrate internal consistency and behavioral correctness, **not** generalizable real-world hiring accuracy or real-world fairness.
2. **Real-World Fairness Not Established:** Fairness evaluation (`DPD = 0.0000`, `EOD = 0.2667` on synthetic `GroupA`/`GroupB` tags) exercises fairness metric calculations only and must not be cited as evidence of bias-free real-world recruitment.
3. **IEEE Paper Status:** [IEEE_RESEARCH_PAPER_ALIGNMENT.md](file:///c:/Users/smile/Desktop/trusthire/documentation/IEEE_RESEARCH_PAPER_ALIGNMENT.md) still reflects earlier pre-improvement formulas (`0.47 M_req + ...` and old evidence weights) and requires explicit update now that the CTFS component review is complete.

---

**Final Verdict: APPROVE** — Ready to update [IEEE_RESEARCH_PAPER_ALIGNMENT.md](file:///c:/Users/smile/Desktop/trusthire/documentation/IEEE_RESEARCH_PAPER_ALIGNMENT.md) upon your go-ahead (and optionally address the `resume_parser.py` `Education` date-range fallback in a small standalone parser fix).
