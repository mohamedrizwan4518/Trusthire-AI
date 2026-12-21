# TRUSTHIRE AI — FINAL PARSER & PERSISTED EVIDENCE CORRECTION REPORT

**Date:** 2026-12-19  
**Branch:** `critical-audit-remediation`  
**Scope:** Resolution of the two remaining implementation issues identified in [FINAL_CTFS_REVIEW_REPORT.md](file:///c:/Users/smile/Desktop/trusthire/FINAL_CTFS_REVIEW_REPORT.md) prior to updating [IEEE_RESEARCH_PAPER_ALIGNMENT.md](file:///c:/Users/smile/Desktop/trusthire/documentation/IEEE_RESEARCH_PAPER_ALIGNMENT.md)  
**Unmodified Constraints Verified:** CTFS formula (`0.35 JF + 0.25 SE + 0.20 ER + 0.10 CO + 0.10 AU`) & component weights, 4-class evidence classifier thresholds, security/auth, database schema & migrations, fairness module, benchmark/holdout ground-truth labels, historical [EXPERIMENTAL_BENCHMARK_REPORT.md](file:///c:/Users/smile/Desktop/trusthire/EXPERIMENTAL_BENCHMARK_REPORT.md), and [IEEE_RESEARCH_PAPER_ALIGNMENT.md](file:///c:/Users/smile/Desktop/trusthire/documentation/IEEE_RESEARCH_PAPER_ALIGNMENT.md) remain unchanged.

---

## 1. Changes Implemented

### 1.1 Medium — Education / Non-Employment Date Fallback ([resume_parser.py](file:///c:/Users/smile/Desktop/trusthire/backend/nlp/resume_parser.py))
- **Root Problem:** When `_parse_experience_entries(sections.get("experience", ""))` returned `0.0` years, `parse_resume_text()` fell back to `_estimate_duration_years(text)` across the **entire raw resume text**, misclassifying education ranges (e.g., `B.Tech 2021 - 2025`), dated internships, and dated projects as full-time work years (`4.0` yrs).
- **Fix Applied:**
  1. Removed the whole-text fallback `if exp_years == 0.0: exp_years = _estimate_duration_years(text)` from `parse_resume_text()` ([resume_parser.py](file:///c:/Users/smile/Desktop/trusthire/backend/nlp/resume_parser.py#L259-L261)) so employment duration is derived strictly from clearly identified work-experience sections (`SECTION_ALIASES["experience"]`).
  2. Updated `_parse_experience_entries()` ([resume_parser.py](file:///c:/Users/smile/Desktop/trusthire/backend/nlp/resume_parser.py#L186-L195)) to filter out internship roles (word-boundary regex `\bintern(?:ship)?s?\b`) before summing years, so even an internship placed under an `Experience` heading is not counted as full-time employment, while legitimate non-internship roles (`2021 - 2025`) retain full extraction accuracy.

### 1.2 Low — Persisted Evidence Field Consistency ([verifier.py](file:///c:/Users/smile/Desktop/trusthire/backend/evidence/verifier.py), [analysis_service.py](file:///c:/Users/smile/Desktop/trusthire/backend/services/analysis_service.py))
- **Root Problem:** Live `evaluate_skill_evidence()` tagged each `skills_evidence` entry with `"job_relevance_tier"` (`mandatory`, `preferred`, `optional`, `candidate_extra`, or `evaluated`), whereas `load_persisted_evidence_summary()` omitted `"job_relevance_tier"` when reading `CandidateEvidence` rows from the database.
- **Fix Applied:** Extracted a shared helper `classify_job_relevance_tier()` inside [verifier.py](file:///c:/Users/smile/Desktop/trusthire/backend/evidence/verifier.py#L141-L162) and reused it identically in both `evaluate_skill_evidence()` and `load_persisted_evidence_summary()` ([analysis_service.py](file:///c:/Users/smile/Desktop/trusthire/backend/services/analysis_service.py#L290-L320)), while preserving `compute_weighted_se_score()` numerical parity.

### 1.3 Regression Tests Added
- **[test_resumes_and_jobs.py](file:///c:/Users/smile/Desktop/trusthire/tests/test_resumes_and_jobs.py#L230-L271) (`test_employment_duration_excludes_education_internships_and_projects`):** Covers (1) graduate with `B.Tech 2021 - 2025` and no employment (`0.0` yrs), (2) legitimate `2021 - 2025` work experience (`4.0` yrs), (3) combined `2017 - 2021` education + `2021 - 2025` employment (`4.0` yrs from work only), and (4) dated internships (`Jan 2024 - Jun 2024`, plus an `Intern` under `Experience`) and dated project (`2023 - 2024`) with no full-time employment (`0.0` yrs).
- **[test_xai_fairness_gaps.py](file:///c:/Users/smile/Desktop/trusthire/tests/test_xai_fairness_gaps.py#L251-L263) (`test_cross_job_evidence_persistence_preserves_distinct_job_evaluations`):** Asserts full dict-key parity, exact `job_relevance_tier` equality, and `overall_se_score` equality between live `POST /evaluate` responses and persisted `GET /rankings` / `GET /candidates/{cid}/jobs/{jid}` responses.

---

## 2. Before-and-After Results

### 2.1 Parser & ER Impact (`C7` Education Date-Range Edge Case + Edge Profiles)

| Profile | Metric | Before Fix | After Fix |
|---|---|---:|---:|
| **`C7` (`B.Tech 2021 - 2025`, 1 project, 0 work exp)** | Parsed `total_experience_years` | `4.0` *(erroneous)* | **`0.0`** |
| **`C7` on `min_exp = 2.0` ML JD** | `ER` / `CTFS` | `65.82` / `68.61` | **`33.24` / `62.09`** *(now cleanly below `C4=74.37` & `C5=80.22`)* |
| **`C7` on `min_exp = 5.0` ML JD** | `ER` / `CTFS` | `60.02` / `67.45` | **`31.06` / `61.66`** |
| **`C5` (`2` interns + `2` projs, `min_exp = 2.0`)** | Parsed yrs / `ER` / `CTFS` | `0.0` / `51.93` / `80.22` | **`0.0` / `51.93` / `80.22`** *(unchanged)* |
| **`C6` (`3` yr FT ML Eng, `min_exp = 2.0`)** | Parsed yrs / `ER` / `CTFS` | `3.0` / `89.99` / `88.89` | **`3.0` / `89.99` / `88.89`** *(unchanged)* |

### 2.2 Benchmark & Holdout Preservation (`all-MiniLM-L6-v2`)

| Suite | Metric | Before Fix | After Fix |
|---|---|---:|---:|
| **`TrustHire-Bench-v1.1`** (`evaluate_experiments.py`) | `P@5 / R@5 / NDCG@5 / F1` | `0.8000 / 1.0000 / 1.0000 / 0.8889` | **`0.8000 / 1.0000 / 1.0000 / 0.8889`** |
| **`TrustHire-Bench-v1.1` Evidence (n=32)** | `Accuracy / Macro-F1` | `1.0000 / 1.0000` | **`1.0000 / 1.0000`** |
| **`TrustHire-Evidence-Holdout-v1` (n=73)** | `Accuracy / Macro-F1` | `0.9589 / 0.9307` (`70/73`) | **`0.9589 / 0.9307` (`70/73`)** *(identical)* |

---

## 3. Exact Test Results & Command Exit Codes (Post-Edit Run)

| Check | Exact Command Executed | Exit Code | Result Observed |
|---|---|---|---|
| **Backend Pytest Suite** | `.\backend\.venv\Scripts\python.exe -m pytest tests/ -v` | **`0`** | **29 passed, 0 failed, 0 skipped** (`58.29s`) |
| **Benchmark Runner** | `.\backend\.venv\Scripts\python.exe scripts\evaluate_experiments.py` | **`0`** | **Exited 0** (`11673.2 ms`); [latest_evaluation_results.json](file:///c:/Users/smile/Desktop/trusthire/datasets/latest_evaluation_results.json) updated |
| **Holdout Validation** | `.\backend\.venv\Scripts\python.exe scripts\evaluate_evidence_holdout.py` | **`0`** | **Exited 0** (`3049.95 ms`); `70/73` (`95.89%`), `Macro-F1 = 0.9307` |
| **Edge-Case Diagnostics** | `.\backend\.venv\Scripts\python.exe ...\scratch\review_edge_cases.py` | **`0`** | **Exited 0** (`21s`); verified `C1–C7` across `min_exp ∈ {0.0, 2.0, 5.0}` |
| **Frontend Vitest (Safe)** | `$env:VITEST_SKIP_INSTALL_CHECKS="1"; cd frontend; npm test` | **`0`** | **1 test file passed (`App.test.tsx`), 3/3 passed** (`8.09s`) |
| **Frontend Production Build** | `cd frontend; npm run build` | **`0`** | `tsc -b && vite build`; `2387` modules transformed, `0` errors (`10.23s`) |

---

## 4. Remaining Limitations

1. **Headerless Work Experience Sections:** Because employment duration is now computed strictly from clearly recognized work-experience sections (`Experience`, `Work Experience`, `Professional Experience`, `Employment`, `Career History`), resumes that omit any work-experience header or use non-standard headings rely on recruiter manual correction (`PATCH /api/v1/resumes/{id}`) or project/internship alignment rather than guessing full-time tenure from unstructured text.
2. **Dated 6-Month Internship Under `Internships` Section:** If an `Internships` header contains a date range (e.g., `Jan 2025 - Jun 2025`), `_parse_experience_entries` is no longer affected (`0.0` yrs parsed), avoiding inflation of full-time `total_experience_years`. *(Note: previously noted synthetic case `G_StrongGrad_DatedIntern` benefited from full-text fallback, so internship duration no longer adds directly to `total_experience_years` and relies strictly on bounded `practical_equiv_years` in `matcher.py`.)*
3. **Synthetic Evaluation Scope:** Benchmark (`Bench-v1.1`, `n=10`) and holdout (`Holdout-v1`, `n=10`) datasets remain synthetic test cohorts and do not claim real-world hiring generalization or bias-free real-world operation.

---

**Ready for Next Phase:** All CTFS component, parser, and persisted-evidence issues identified in review are resolved and verified. Awaiting user go-ahead to update [IEEE_RESEARCH_PAPER_ALIGNMENT.md](file:///c:/Users/smile/Desktop/trusthire/documentation/IEEE_RESEARCH_PAPER_ALIGNMENT.md).
