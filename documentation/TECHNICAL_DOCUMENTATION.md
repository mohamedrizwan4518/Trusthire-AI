# TrustHire AI — Complete Technical Documentation

**Research Title:** *An Evidence-Driven, Explainable and Fair Framework for Resume–Job Matching and Candidate Trust Assessment*

---

## 1. Project Overview
TrustHire AI is an open-source, human-in-the-loop recruitment decision-support platform. It assists recruiters by extracting structured resume and job description profiles, computing multi-signal semantic and requirement matching, auditing resume-based evidence for claimed skills, calculating an explainable Candidate Trust & Fit Score (CTFS), evaluating algorithmic fairness on labeled cohorts, identifying prioritized skill gaps, and exporting reports.

**Core Ethical Rule:** TrustHire AI never automatically rejects candidates, never infers protected demographic traits from resumes, and labels all skill checks strictly as **"Resume-Based Evidence Assessment"**.

---

## 2. System Architecture
- **Frontend SPA (`frontend/`):** React 18, TypeScript, Vite, Tailwind CSS, Lucide Icons, Recharts, Framer Motion.
- **Backend REST API (`backend/`):** Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic.
- **NLP & AI Engines (`backend/ai`, `backend/nlp`, `backend/matching`, `backend/evidence`, `backend/scoring`, `backend/explainability`, `backend/fairness`):**
  - `SentenceTransformer("all-MiniLM-L6-v2")` (384-d embeddings) with automatic offline TF-IDF + character n-gram fallback.
  - `PyMuPDF` (`fitz`), `python-docx`, `rapidocr-onnxruntime` (with optional `pytesseract`), and `spaCy` + curated canonical `skill_taxonomy.py`.
- **Database (`backend/models/tables.py`):** 12 normalized tables targeting MySQL 8.0 (`pymysql`) in production and SQLite for isolated automated testing.
- **Reporting (`backend/reports/exporter.py`):** ReportLab PDF (with Matplotlib charts), CSV, and OpenPyXL Excel.

---

## 3. Module Description
- `backend/api/auth.py` & `backend/services/auth_service.py`: Registration, login, logout (JTI revocation), bcrypt password hashing, JWT tokens, RBAC (`recruiter` / `admin`), and admin audit log endpoints.
- `backend/nlp/document_loader.py` & `backend/nlp/ocr_engine.py`: File validation (PDF/DOCX, max upload size, magic header checks), SHA-256 deduplication, native text extraction, and automatic OCR on scanned PDF pages (< 40 selectable characters).
- `backend/nlp/resume_parser.py`: Section segmentation (`summary`, `education`, `experience`, `internships`, `projects`, `skills`, `certifications`, `achievements`), contact/duration extraction, confidence calculation, and missing-field tracking without inventing data.
- `backend/nlp/jd_parser.py`: Extracts job title, department, minimum experience, education requirements, responsibilities, and categorizes skills into `Mandatory`, `Preferred`, and `Optional`.
- `backend/matching/matcher.py`: Computes Keyword, weighted TF-IDF, Sentence-Transformer Semantic similarity, Mandatory/Preferred coverage, Related-skill transferability, Experience Relevance, Education Relevance, and composite Job Fit (`JF`).
- `backend/evidence/verifier.py`: Audits claimed/required skills against non-list sections (`work_experience`, `project`, `internship`, `certification`, `education`) and classifies each into `Strong Evidence`, `Moderate Evidence`, `Limited Evidence`, or `No Supporting Evidence Found`.
- `backend/scoring/ctfs_engine.py`: Computes `CTFS = 0.35JF + 0.25SE + 0.20ER + 0.10CO + 0.10AU` with per-component mathematical metadata and missing-data handling.
- `backend/explainability/explainer.py`: Produces deterministic prose and factor breakdowns consistent with computed scores.
- `backend/fairness/evaluator.py`: Computes Selection Rate, Demographic Parity Difference (DPD), Equal Opportunity Difference (EOD), and bias alerts when demographic cohorts exist; otherwise returns `"Fairness evaluation not available for this dataset"`.
- `backend/services/skill_gap_service.py`: Identifies missing mandatory/preferred/optional skills, related transferable skills, and prioritized learning topics.

---

## 4. Database Schema (12 Tables)
Defined in `backend/models/tables.py` and migrated via `backend/database/migrations/versions/194c14401466_initial_12_table_schema.py`:
1. `Users` (`id`, `email` unique, `full_name`, `password_hash`, `role`, `is_active`, `created_at`)
2. `Candidates` (`id`, `full_name`, `email`, `phone`, JSON structured sections, `total_experience_years`)
3. `Resumes` (`id`, `candidate_id` FK, `uploaded_by` FK, `original_filename`, `file_type`, `file_size_bytes`, `sha256_hash` unique, `storage_path`, `extracted_text`, `used_ocr`, `extraction_confidence`, `structured_payload`)
4. `JobDescriptions` (`id`, `created_by` FK, `title`, `department`, `raw_text`, `mandatory_skills`, `preferred_skills`, `optional_skills`, `min_experience_years`, `education_requirements`, `responsibilities`, `technical_qualifications`)
5. `Skills` (`id`, `canonical_name` unique, `category`, `aliases_json`)
6. `CandidateSkills` (`id`, `candidate_id` FK, `skill_id` FK, `raw_mention`, `source_section`, `extraction_confidence`, `is_manually_edited`)
7. `CandidateEvidence` (`id`, `candidate_id` FK, `resume_id` FK, `job_id` FK, `skill_id` FK, `evidence_source`, `snippet`, `relevance_score`, `evidence_score`, `classification`, `explanation`, `assessment_label`)
8. `MatchingResults` (`id`, `candidate_id` FK, `job_id` FK, all matching scores, matched/missing/related skills, `score_explanation`)
9. `CTFSResults` (`id`, `candidate_id` FK, `job_id` FK, `matching_result_id` FK, `jf_score`, `se_score`, `er_score`, `co_score`, `au_score`, `total_ctfs`, `component_breakdown`, `missing_information`, `narrative_explanation`, `review_status`)
10. `FairnessResults` (`id`, `job_id` FK, `dataset_name`, `protected_attribute`, `data_available`, `status_message`, `selection_rate_overall`, `demographic_parity_diff`, `equal_opportunity_diff`, `group_metrics_json`, `bias_alerts`, `mitigation_recommendations`)
11. `SkillGapResults` (`id`, `candidate_id` FK, `job_id` FK, `existing_skills`, `missing_mandatory`, `missing_preferred`, `missing_optional`, `related_skills`, `learning_recommendations`, `priority_order`)
12. `AuditLogs` (`id`, `user_id` FK, `action`, `resource_type`, `resource_id`, `ip_address`, `metadata_json`, `created_at`)

---

## 5. API Documentation
All routes except `/health`, `/api/v1/auth/register`, and `/api/v1/auth/login` require `Authorization: Bearer <token>`.
- `GET /health`: Health and decision-support check.
- `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `POST /api/v1/auth/logout`, `GET /api/v1/auth/me`
- `GET /api/v1/auth/users`, `PATCH /api/v1/auth/users/{user_id}`, `GET /api/v1/auth/audit-logs` (Admin only)
- `POST /api/v1/resumes/upload`, `GET /api/v1/resumes`, `GET /api/v1/resumes/{id}`, `PATCH /api/v1/resumes/{id}/correction`, `DELETE /api/v1/resumes/{id}`
- `POST /api/v1/jobs`, `POST /api/v1/jobs/upload`, `GET /api/v1/jobs`, `GET /api/v1/jobs/{id}`, `PATCH /api/v1/jobs/{id}`, `DELETE /api/v1/jobs/{id}`
- `GET /api/v1/analysis/overview`, `POST /api/v1/analysis/jobs/{job_id}/evaluate`, `GET /api/v1/analysis/jobs/{job_id}/rankings`, `GET /api/v1/analysis/candidates/{cid}/jobs/{jid}`, `PATCH /api/v1/analysis/ctfs/{id}/review`, `POST /api/v1/analysis/compare`
- `POST /api/v1/fairness/evaluate`, `GET /api/v1/fairness/history`
- `GET /api/v1/reports/export?report_type=...&export_format=pdf|csv|xlsx`
- `GET /api/v1/evaluation/status`, `POST /api/v1/evaluation/run`

---

## 6. AI Model Description
- **Primary Dense Embedding Model:** `sentence-transformers/all-MiniLM-L6-v2` (384 dimensions, cosine similarity over L2-normalized embeddings).
- **Offline Fallback Embedding:** Deterministic blended word (1–2 gram) + subword (`char_wb` 3–5 gram) TF-IDF cosine similarity when external weights are inaccessible.
- **NLP Extraction:** `spaCy` (`en_core_web_sm` or `spacy.blank("en")`) combined with boundary-safe regex taxonomy (`SKILL_DEFINITIONS`) and rule-based section segmentation.
- **OCR:** `rapidocr-onnxruntime` (ONNX Runtime CPU inference) with `pytesseract` secondary fallback.

---

## 7. Semantic Matching Methodology
Evaluates each candidate against a job opening via:
1. **Keyword Match ($K$):** Exact skill overlap across JD tiers.
2. **Requirement-Weighted TF-IDF ($T$):** Emphasizes mandatory skills ($3\times$) and preferred skills ($2\times$) over general prose.
3. **Dense Semantic Similarity ($S$):** Cosine similarity between resume text and structured JD requirements/responsibilities.
4. **Requirement Coverage ($M_{req}$):** Weighted across Mandatory ($0.65$), Preferred ($0.25$), and Optional ($0.10$), granting $0.5\times$ partial credit for cluster/semantically related skills while listing them transparently in `related_skills`.
5. **Experience Relevance ($ER$) & Education Relevance ($ED$):** $ER$ combines duration ratio and responsibility semantic alignment (scored strictly in CTFS rather than inside $JF$ to avoid double-counting); $ED$ evaluates degree hierarchy and field relevance.
6. **Overall Job Fit ($JF$):** $0.47 M_{req} + 0.35 S + 0.12 T + 0.06 ED$ (weights sum to $1.00$). Cosine similarity is explicitly documented as representational proximity, not employment probability.

---

## 8. Evidence Verification Methodology
For each claimed or JD-required skill, the engine scans non-list sections (`work_experience`, `project`, `internship`, `certification`, `education`) using source weights (`1.00, 0.90, 0.85, 0.80, 0.65`), direct pattern + semantic context relevance, and a multi-source bonus ($+0.10$). Classifications:
- **Strong Evidence:** score $\ge 75$ (or $\ge 2$ sources with score $\ge 60$)
- **Moderate Evidence:** $50 \le \text{score} < 75$
- **Limited Evidence:** $20 \le \text{score} < 50$
- **No Supporting Evidence Found:** score $< 20$

Every item carries the label **"Resume-Based Evidence Assessment"**.

---

## 9. CTFS Mathematical Formulation
$$\text{CTFS} = 0.35\,JF + 0.25\,SE + 0.20\,ER + 0.10\,CO + 0.10\,AU$$
All five components lie in $[0, 100]$.
- **CO (Consistency):** $100 \times (0.60 \cdot \text{SupportedClaimRatio} + 0.40 \cdot \text{SectionTimelineIntegrity})$.
- **AU (Authenticity-Related Document Signals):** $100 \times (0.40 \cdot \text{StructuralCompleteness} + 0.40 \cdot \text{ArtifactSpecificity} + 0.20 \cdot \text{DocumentSanity})$.
- **Research Caveat:** Weights are proposed research parameters pending empirical validation on larger cohorts.

---

## 10. Explainability Methodology
Deterministic template + factor-attribution synthesis directly bound to computed scores (`JF, SE, ER, CO, AU`), matched/missing/related skills, verified evidence sources, and missing resume sections. No generative hallucination can occur.

---

## 11. Fairness Evaluation Methodology
Strictly separated into:
1. **Measurement:** Selection Rate ($SR_g$), Demographic Parity Difference ($DPD = \max SR_g - \min SR_g$), Equal Opportunity Difference ($EOD = \max TPR_g - \min TPR_g$).
2. **Bias Identification:** Alerts triggered when $|DPD| > 0.10$, $|EOD| > 0.10$, or disparate impact ratio $< 0.80$.
3. **Mitigation:** Actionable prompt/threshold/human-review recommendations.
4. **Limitations:** Never infers demographics from resumes; outputs `"Fairness evaluation not available for this dataset"` if cohort labels are absent.

---

## 12. Experimental Setup
Executed via `scripts/evaluate_experiments.py` on `datasets/benchmark_dataset.json` (`TrustHire-Bench-v1.1`: 2 job descriptions, 10 annotated resumes including keyword-stuffed profile `R4` and certification/coursework graduate profiles `R9`–`R10`, 32 4-class evidence annotations, and synthetic `GroupA`/`GroupB` cohorts) using `sentence-transformers/all-MiniLM-L6-v2` and independent per-method timings under corrected non-double-counted `JF`/`CTFS` weights.

---

## 13. Testing Results
- **Backend (`pytest tests/ -v`):** **15 passed** across `test_health.py`, `test_auth_and_db.py`, `test_resumes_and_jobs.py`, `test_matching_evidence_ctfs.py`, `test_xai_fairness_gaps.py`, `test_reports_and_evaluation.py`, and `test_security_and_integration.py`.
- **Frontend (`npm test`):** **2 passed** (`App.test.tsx`); TypeScript & Vite production build (`tsc -b && vite build`) succeeded with 0 errors.

---

## 14. Limitations
1. Resume-Based Evidence Assessment cannot verify external truth (employers, GitHub commits, or certificate authenticity).
2. CTFS weights are proposed research parameters rather than empirically learned constants.
3. Fairness evaluation depends on external consented or benchmark demographic labels.
4. `TrustHire-Bench-v1` is a controlled synthetic benchmark (8 resumes, 2 jobs); larger real-world validation is required for generalization claims.

---

## 15. Future Enhancements
- Learning-to-rank weight calibration over large consented recruitment benchmarks.
- Optional integration with verifiable credential standards (e.g., OpenBadges) with candidate consent.
- Multilingual resume parsing and cross-lingual Sentence-Transformers.

---

## 16. Windows Installation Guide
See [README.md](file:///c:/Users/smile/Desktop/trusthire/README.md) for step-by-step MySQL 8.0, Python `.venv`, Alembic migration, FastAPI (`uvicorn`), and Vite frontend commands.

---

## 17. User Manual
1. **Sign In / Register:** Create an initial Administrator or Recruiter account at `/register`.
2. **Upload Resumes:** Open **Resume Management**, upload `.pdf`/`.docx` files (scanned PDFs automatically trigger OCR), inspect confidence, and use **Correct Extraction** if needed.
3. **Create Job Opening:** Open **Job Management**, paste or upload a JD, and review/edit Mandatory, Preferred, and Optional skill tiers.
4. **Run Evaluation:** Open **Candidate Matching**, choose a job, and click **Run Evaluation**.
5. **Inspect Evidence, CTFS, XAI & Skill Gaps:** Navigate through **Evidence Verification**, **CTFS Analysis**, **Explainable AI**, and **Skill Gap Analysis**, or compare candidates side-by-side in **Candidate Profiles**.
6. **Audit Fairness & Export Reports:** Use **Fairness Evaluation** on labeled cohorts, and download PDF/CSV/Excel reports or run the IEEE benchmark in **Reports**.
