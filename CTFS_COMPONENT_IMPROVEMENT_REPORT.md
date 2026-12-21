# TRUSTHIRE AI — TARGETED CTFS COMPONENT IMPROVEMENT REPORT

**Date:** 2026-12-19  
**Branch:** `critical-audit-remediation`  
**Status:** Implemented & Verified (Awaiting Approval Before Any Research Paper / Documentation Alignment Edits)  
**Historical Baseline Preserved:** [EXPERIMENTAL_BENCHMARK_REPORT.md](file:///c:/Users/smile/Desktop/trusthire/EXPERIMENTAL_BENCHMARK_REPORT.md) *(unmodified historical record)* · [INDEPENDENT_EVIDENCE_VALIDATION_REPORT.md](file:///c:/Users/smile/Desktop/trusthire/INDEPENDENT_EVIDENCE_VALIDATION_REPORT.md) *(unchanged)*

---

## 1. Scope & Preserved Constraints

- **Top-Level CTFS Formula Unchanged:** $\text{CTFS} = 0.35\,\text{JF} + 0.25\,\text{SE} + 0.20\,\text{ER} + 0.10\,\text{CO} + 0.10\,\text{AU}$ ([ctfs_engine.py](file:///c:/Users/smile/Desktop/trusthire/backend/scoring/ctfs_engine.py#L6-L12)).
- **Evidence Classifier Unchanged:** Classification thresholds (`20.0`, `50.0`, `75.0`), source weights (`1.00`, `0.84`, `0.74`, `0.66`, `0.45`), and coursework/corroboration logic in `_classify_evidence()` remain unmodified.
- **Unchanged Modules:** Authentication/security, database schema & migrations, fairness module, benchmark/holdout ground-truth labels, and [IEEE_RESEARCH_PAPER_ALIGNMENT.md](file:///c:/Users/smile/Desktop/trusthire/documentation/IEEE_RESEARCH_PAPER_ALIGNMENT.md) were not modified.

---

## 2. Implemented Component Improvements

| # | Component | Specific Change | Files Modified |
|---|---|---|---|
| **1** | **Job Fit (`JF`)** | Increased `requirement_skill_match` weight inside `JF` from `0.47 → 0.55` (`semantic: 0.35 → 0.29`, `tfidf: 0.12 → 0.10`, `education: 0.06`, weights sum = `1.00`), and strengthened `mandatory` share inside `req_skill_score` (`w_m=0.78`, `w_p=0.17`, `w_o=0.05`) while keeping `mandatory_skill_match`, `preferred_skill_match`, and zero `ER` double-counting intact. | [matcher.py](file:///c:/Users/smile/Desktop/trusthire/backend/matching/matcher.py), [CandidateDossierDrawer.tsx](file:///c:/Users/smile/Desktop/trusthire/frontend/src/components/CandidateDossierDrawer.tsx), [CTFSPage.tsx](file:///c:/Users/smile/Desktop/trusthire/frontend/src/pages/CTFSPage.tsx), [ExplainabilityPage.tsx](file:///c:/Users/smile/Desktop/trusthire/frontend/src/pages/ExplainabilityPage.tsx) |
| **2** | **Experience Relevance (`ER`)** | Added `internships` and `projects` into `cand_exp_text`, extracted `exp_domain_skill_ratio` strictly inside documented experience/internships/projects, added bounded practical equivalency (`min(0.50, 0.35 * internships + 0.20 * projects)` when `candidate_years < max(1.0, min_years)`), and reformulated `_compute_experience_relevance()` as $\text{ER} = 100 \times \text{DomainAlignment} \times (0.45 + 0.55 \times \text{DurationRatio})$ so unrelated tenure can never grant unearned baseline points. | [matcher.py](file:///c:/Users/smile/Desktop/trusthire/backend/matching/matcher.py), [ctfs_engine.py](file:///c:/Users/smile/Desktop/trusthire/backend/scoring/ctfs_engine.py) |
| **3** | **Skill Evidence (`SE`)** | Added shared helper `compute_weighted_se_score()` (`mandatory=0.75`, `preferred=0.20`, `optional=0.05` normalized over present tiers) so `overall_se_score` is evaluated strictly against current job requirements while excluding unrelated candidate extra skills from inflating `SE`. Synchronized persisted summaries in `load_persisted_evidence_summary()`. | [verifier.py](file:///c:/Users/smile/Desktop/trusthire/backend/evidence/verifier.py), [analysis_service.py](file:///c:/Users/smile/Desktop/trusthire/backend/services/analysis_service.py), [evaluation_service.py](file:///c:/Users/smile/Desktop/trusthire/backend/services/evaluation_service.py), [analysis.py](file:///c:/Users/smile/Desktop/trusthire/backend/api/analysis.py) |
| **4** | **Consistency (`CO`)** | Removed the artificial `0.8` `timeline_integrity` penalty when `experience` is empty; fresh graduates with structured `internships`, `projects`, or `education` are evaluated strictly on available sections (`timeline_integrity = 1.0` when properly documented). | [ctfs_engine.py](file:///c:/Users/smile/Desktop/trusthire/backend/scoring/ctfs_engine.py) |
| **5** | **Document Signals (`AU`)** | Added `internships` and `certifications` to `AU` completeness anchor #4 and multi-word documented artifact counts, adjusted concise resume word sanity floor (`35` words), and tightened disclaimer wording so `AU` explicitly states it never verifies credentials externally or proves authenticity. | [ctfs_engine.py](file:///c:/Users/smile/Desktop/trusthire/backend/scoring/ctfs_engine.py) |
| **6** | **JD Parser (`jd_parser.py`)** | Preserved `"raw_text": raw_text` in `parse_job_description()` output and added fallback responsibility extraction from `general`, `mandatory`, and `preferred` requirement statements whenever explicit `Responsibilities:` headers are absent. | [jd_parser.py](file:///c:/Users/smile/Desktop/trusthire/backend/nlp/jd_parser.py) |

---

## 3. Before-and-After Benchmark Comparison (`TrustHire-Bench-v1.1`, `all-MiniLM-L6-v2`)

### 3.1 Aggregate Retrieval Metrics (`k = 5`, Executed via [evaluate_experiments.py](file:///c:/Users/smile/Desktop/trusthire/scripts/evaluate_experiments.py))

| Method | Metric | Before (Historical Baseline) | After Improvement | Change |
|---|---|---:|---:|---:|
| **Keyword-Based Matching** | `P@5 / R@5 / NDCG@5` | `0.8000 / 1.0000 / 0.9903` | `0.8000 / 1.0000 / 0.9903` | Unchanged |
| **TF-IDF Matching** | `P@5 / R@5 / NDCG@5` | `0.8000 / 1.0000 / 0.9104` | `0.8000 / 1.0000 / 0.9962` | `+0.0858 NDCG@5` *(via JD parser responsibilities/raw_text)* |
| **Semantic Matching** | `P@5 / R@5 / NDCG@5` | `0.8000 / 1.0000 / 0.9559` | `0.8000 / 1.0000 / 0.9962` | `+0.0403 NDCG@5` |
| **Proposed TrustHire AI (CTFS)** | **`Precision@5`** | `0.6000` | **`0.8000`** | **`+0.2000`** |
| **Proposed TrustHire AI (CTFS)** | **`Recall@5`** | `0.7500` | **`1.0000`** | **`+0.2500`** |
| **Proposed TrustHire AI (CTFS)** | **`NDCG@5`** | `0.9260` | **`1.0000`** | **`+0.0740`** |
| **Proposed TrustHire AI (CTFS)** | **`F1 Score`** | `0.6667` | **`0.8889`** | **`+0.2222`** |
| **Evidence 4-Class (`Bench-v1.1`, n=32)** | `Accuracy / Macro-F1` | `1.0000 / 1.0000` | `1.0000 / 1.0000` | `0` regression |
| **Holdout (`Evidence-Holdout-v1`, n=73)** | `Accuracy / Macro-F1` | `0.9589 / 0.9307` | **`0.9589 / 0.9307`** | `0` regression (`70/73` identical) |

*Fairness note on `TrustHire-Bench-v1.1` (`threshold = 60.0`): `DPD = 0.0000`, `EOD = 0.2667` (flag remains high-severity as expected because the two GroupA/GroupB senior candidates score above 60 while mid/entry candidates R3/R7/R9/R10 score below 60).*

---

### 3.2 Component-Level Before-and-After Comparison on `TrustHire-Bench-v1.1` (`J1` & `J2`)

*(Before values recorded using `evaluation_service.py` path from [ENTRY_LEVEL_RANKING_ANALYSIS.md](file:///c:/Users/smile/Desktop/trusthire/ENTRY_LEVEL_RANKING_ANALYSIS.md); both paths are now identical because `jd_parser.py` preserves `raw_text` and fallback responsibilities.)*

#### Job `J1` — Machine Learning Engineer (`min_exp = 2.0`)

| Resume (Role / `yrs` / Rel) | Period | Rank | CTFS | JF (0.35) | SE (0.25) | ER (0.20) | CO (0.10) | AU (0.10) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **`R1`** *(ML Eng, 3.0 yr, rel=2)* | Before → **After** | 1 → **1** | 74.33 → **83.71** | 72.02 → **78.84** | 80.49 → **86.64** | 50.00 → **77.27** | 100.00 → **100.00** | 90.00 → **90.00** |
| **`R2`** *(ML Sci, 4.0 yr, rel=2)* | Before → **After** | 2 → **2** | 65.86 → **81.43** | 69.92 → **76.80** | 58.33 → **78.44** | 50.00 → **84.00** | 91.43 → **91.43** | 76.67 → **90.00** |
| **`R3`** *(Data Analyst, 2.0 yr, rel=1)* | Before → **After** | 3 → **3** | 53.30 → **58.42** | 56.17 → **61.38** | 37.36 → **37.77** | 50.00 → **57.70** | 82.86 → **82.86** | 60.13 → **76.67** |
| **`R9`** *(ML Grad, 0.0 yr, rel=1)* | Before → **After** | **6 → 4** | 41.77 → **52.69** | 66.52 → **74.64** | 26.60 → **24.09** | 0.00 → **17.71** | 72.00 → **80.00** | 46.40 → **90.00** |
| **`R5`** *(Web Dev, 3.0 yr, rel=0, Mand=0%)* | Before → **After** | **4 → 5** | 51.64 → **36.48** | 30.84 → **26.50** | 53.37 → **12.70** | 50.00 → **31.79** | 100.00 → **100.00** | 75.07 → **76.67** |
| **`R6`** *(Web Dev, 4.0 yr, rel=0, Mand=0%)* | Before → **After** | 5 → **7** | 45.54 → **31.64** | 28.48 → **24.40** | 41.49 → **6.24** | 50.00 → **30.32** | 91.43 → **91.43** | 60.53 → **63.33** |
| **`R4`** *(Skills only, 0.0 yr, rel=0)* | Before → **After** | 9 → **6** | 29.92 → **33.06** | 65.59 → **71.36** | 0.00 → **0.00** | 0.00 → **0.00** | 32.00 → **40.00** | 37.60 → **40.86** |

*Result on `J1`:* `R9` (`100%` mandatory ML skills) moved from **#6 (`41.77`) to #4 (`52.69`)**, opening a **`+16.21`-CTFS lead** over irrelevant Web Developer `R5` (`36.48`), while keyword-stuffed `R4` stays excluded from Top-5 (`SE=0.00, ER=0.00`).

#### Job `J2` — Full-Stack TypeScript Engineer (`min_exp = 2.0`)

| Resume (Role / `yrs` / Rel) | Period | Rank | CTFS | JF (0.35) | SE (0.25) | ER (0.20) | CO (0.10) | AU (0.10) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **`R5`** *(Full-Stack, 3.0 yr, rel=2)* | Before → **After** | 1 → **1** | 73.22 → **85.94** | 73.44 → **81.33** | 80.05 → **84.93** | 50.00 → **92.89** | 100.00 → **100.00** | 75.07 → **76.67** |
| **`R6`** *(Full-Stack, 4.0 yr, rel=2)* | Before → **After** | 2 → **2** | 65.44 → **77.48** | 72.18 → **78.35** | 59.93 → **73.69** | 50.00 → **80.79** | 91.43 → **91.43** | 60.53 → **63.33** |
| **`R10`** *(TS Grad, 0.0 yr, rel=1)* | Before → **After** | **7 → 3** | 37.79 → **50.20** | 63.77 → **72.29** | 19.48 → **24.61** | 0.00 → **20.41** | 62.00 → **70.00** | 44.00 → **76.67** |
| **`R7`** *(Frontend, 2.0 yr, rel=1)* | Before → **After** | 3 → **4** | 49.90 → **49.26** | 42.78 → **47.04** | 36.76 → **28.74** | 50.00 → **46.37** | 100.00 → **100.00** | 57.33 → **63.33** |
| **`R2`** *(ML Sci, 4.0 yr, rel=0, Mand=20%)* | Before → **After** | 5 → **5** | 44.01 → **36.74** | 22.36 → **25.41** | 37.50 → **13.91** | 50.00 → **31.15** | 91.43 → **91.43** | 76.67 → **90.00** |
| **`R1`** *(ML Eng, 3.0 yr, rel=0, Mand=0%)* | Before → **After** | 4 → **6** | 47.78 → **31.16** | 20.81 → **20.53** | 46.00 → **6.37** | 50.00 → **16.92** | 100.00 → **100.00** | 90.00 → **90.00** |

*Result on `J2`:* `R10` (`100%` mandatory TypeScript skills) moved from **#7 (`37.79`) to #3 (`50.20`)**, outranking all irrelevant candidates (`R2`, `R1`, `R3`, `R8`) and matching Top-4 qualified recall (`NDCG@5 = 1.0000`).

---

## 4. Synthetic Sensitivity Scenarios (`min_experience_years ∈ {0.0, 1.0, 2.0, 5.0}`)

Tested across 6 synthetic profiles against an `Applied ML Engineer` JD (with explicit `Responsibilities`, `Required: Python, PyTorch, Scikit-learn, NLP`, `Preferred: FastAPI, Docker, PostgreSQL`):

| Candidate Profile (`parsed yrs`) | `min_exp = 0.0` (Before → **After**) | `min_exp = 1.0` (Before → **After**) | `min_exp = 2.0` (Before → **After**) | `min_exp = 5.0` (Before → **After**) |
|---|---:|---:|---:|---:|
| **`E_DomainExpert`** (`3.0` yr ML Eng, `100%` Mand) | 86.13 → **84.55** (#2) | 86.17 → **84.58** (#2) | 86.14 → **84.55** (#1) | 82.14 → **80.50** (#1) |
| **`G_StrongGrad_DatedIntern`** (`0.5` yr intern + proj + 2 certs) | 80.75 → **88.64** (#1) | 75.79 → **88.67** (#1) | 73.26 → **83.14** (#2) | 71.77 → **79.85** (#2) |
| **`G_ProjectsOnlyGrad`** (`0.0` yr, 2 ML projs + 1 cert) | 76.05 → **81.52** (#3) | 66.06 → **75.60** (#3) | 66.05 → **73.61** (#3) | 66.04 → **72.42** (#3) |
| **`E_AdjacentDev`** (`4.0` yr Java Backend, `25%` Mand) | 60.31 → **45.98** (#4) | 60.24 → **45.93** (#4) | 60.24 → **45.92** (#4) | 58.26 → **45.23** (#4) |
| **`E_SeniorUnrelated`** (`5.0` yr Ops, `25%` Mand) | 55.26 → **45.01** (#5) | 55.20 → **44.96** (#5) | 55.19 → **44.96** (#5) | 55.20 → **44.97** (#5) |
| **`G_CourseworkOnlyGrad`** (`0.0` yr coursework only) | 39.13 → **35.69** (#6) | 32.10 → **35.66** (#6) | 32.10 → **35.66** (#6) | 32.09 → **35.65** (#6) |

**All component & total scores across every candidate and threshold stayed strictly within `[0.0, 100.0]`.**
- Unrelated `4`- and `5`-year candidates (`E_AdjacentDev`, `E_SeniorUnrelated`) dropped ~`10–15` CTFS points (`ER`: `72 → 37–41`; `SE`: `37–54 → 23.6`), keeping strong `27–43`-point separation beneath verified ML graduates.
- Coursework-only resumes (`G_CourseworkOnlyGrad`) still score low (`SE = 0.00`, `ER = 0.00`, `CTFS = 35.66`), preserving discrimination against unverified resumes.

---

## 5. Verification & Test Suite Results

| Suite | Command | Outcome | Notes |
|---|---|---|---|
| **Backend Pytest Suite** | `.\backend\.venv\Scripts\python.exe -m pytest tests/ -v` | **28 passed, 0 failed, 0 skipped** (`57.53s`) | Includes 3 new regression tests in [test_matching_evidence_ctfs.py](file:///c:/Users/smile/Desktop/trusthire/tests/test_matching_evidence_ctfs.py) covering JD parser fallback, job-weighted `SE`, graduate `CO`/`AU`/`ER`, and `0/1/2/5` yr thresholds |
| **Benchmark (`Bench-v1.1`)** | `.\backend\.venv\Scripts\python.exe scripts\evaluate_experiments.py` | **Exited 0** (`10413.15 ms`) | Updated [latest_evaluation_results.json](file:///c:/Users/smile/Desktop/trusthire/datasets/latest_evaluation_results.json); `P@5=0.8000`, `R@5=1.0000`, `NDCG@5=1.0000` |
| **Holdout (`Holdout-v1`)** | `.\backend\.venv\Scripts\python.exe scripts\evaluate_evidence_holdout.py` | **Exited 0** (`6301.46 ms`) | Identical **`70/73` (`95.89%`)** accuracy, **`0.9307` Macro-F1** (0 evidence classifier regression) |
| **Frontend Vitest** | `cd frontend; npm test` | **3 passed / 3 tests (`src/App.test.tsx`)** (`13.32s`) | *Sandbox caveat:* Vitest exited with code 1 on a pre-test parent-directory probe `EPERM: open 'C:\Users\smile\package.json'` outside the workspace boundary, though all 3 assertions ran and passed |
| **Frontend Production Build** | `cd frontend; npm run build` | **Exited 0** (`8.44s`) | `tsc -b && vite build`; `2387` modules transformed, `0` errors |

---

## 6. Observed Regressions & Remaining Limitations

1. **No Evidence/Security/DB/Fairness Regressions:** Existing security (`test_security_and_integration.py`), cross-job DB evidence isolation (`test_cross_job_evidence_persistence_preserves_distinct_job_evaluations`), Alembic migration, fairness, and `73`-claim holdout checks all passed after syncing `load_persisted_evidence_summary()`.
2. **Dated 6-Month Internship at `min_exp = 1.0`:** At `min_exp = 1.0`, `G_StrongGrad_DatedIntern` (`88.67`, `0.5` yrs + `0.5` practical equiv = `1.0` effective yr) edged above `E_DomainExpert` (`84.58`, `3.0` yrs) because `E_DomainExpert` had only 2 concise work bullets without separate `Projects`/`Certifications` (`SE=73.26, CO=93.33, AU=86.67` vs Grad's corroborated `SE=77.54, CO=100, AU=100`). At `min_exp = 2.0` and `5.0`, `E_DomainExpert` cleanly ranks `#1`.
3. **Small Dataset Limitation:** `TrustHire-Bench-v1.1` remains a small `10`-resume (`2`-job) synthetic benchmark, and the `6` sensitivity profiles are author-crafted diagnostic cases. External multi-hundred-resume field validation remains future work.
4. **Coursework-Only Candidate Discrimination (`R4`, `G_CourseworkOnlyGrad`):** While ranked well below all project/internship-backed candidates, `JF` still grants high credit (~`71–74`) for matching bare skill tokens, meaning `JF` alone does not filter unverified skills (filtering relies on `SE` and `ER`).

---

*Report complete. IEEE paper ([IEEE_RESEARCH_PAPER_ALIGNMENT.md](file:///c:/Users/smile/Desktop/trusthire/documentation/IEEE_RESEARCH_PAPER_ALIGNMENT.md)) intentionally left unmodified pending user review and approval.*
