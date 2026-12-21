# TRUSTHIRE AI — FINAL TECHNICAL AUDIT REPORT

**Audited Project:** TrustHire AI (`c:\Users\smile\Desktop\trusthire` | `https://github.com/mohamedrizwan4518/Trusthire-AI`)  
**Research Title Evaluated:** *"An Evidence-Driven, Explainable and Fair Framework for Resume–Job Matching and Candidate Trust Assessment"*  
**Audit Scope:** Full static code inspection (frontend, backend, AI/NLP/matching/evidence/CTFS/XAI/fairness modules, database schema & migrations, deployment configs, datasets, documentation) and non-destructive test suite execution (`pytest`, `vitest`, `tsc -b && vite build`). Zero existing files were modified during this audit.

---

## Findings Classification Overview (Categories A–E)

### A. Verified Working
1. **Authentication Core Mechanics (`backend/services/auth_service.py`, `backend/api/auth.py`):** Bcrypt hashing (`bcrypt`), HS256 JWT generation/decoding with `jti` claim, active-user check (`deps.py:get_current_user`), admin role enforcement on `/auth/users`, `/auth/users/{user_id}`, and `/auth/audit-logs`, and immutable `AuditLogs` creation (`backend/services/audit_service.py`) work as implemented and pass `test_auth_and_db.py` + `test_security_and_integration.py`.
2. **Multi-Format Resume Ingestion & Deduplication (`backend/nlp/document_loader.py`, `backend/nlp/ocr_engine.py`, `backend/api/resumes.py`):** Native PDF (`PyMuPDF`), DOCX paragraph + table extraction (`python-docx`), automatic scanned-PDF OCR fallback (`RapidOCR` primary, `pytesseract` fallback), SHA-256 duplicate rejection, empty/corrupt/oversized file rejection, and disk + cascade DB cleanup on `DELETE /api/v1/resumes/{id}` work and pass `test_resumes_and_jobs.py` & `test_security_and_integration.py`.
3. **Rule-Based Resume & JD Extraction Core (`backend/nlp/resume_parser.py`, `backend/nlp/jd_parser.py`, `backend/nlp/skill_taxonomy.py`):** Non-invention of missing fields (`missing_fields` array preserved when phone/email/name/education/experience absent), canonical skill normalization (`70`+ `SKILL_DEFINITIONS`), Mandatory/Preferred/Optional JD skill categorization, and manual JD editing (`PATCH /api/v1/jobs/{id}`) are verified working in `test_resumes_and_jobs.py`.
4. **CTFS Calculation & Bounds (`backend/scoring/ctfs_engine.py`):** `total_ctfs` faithfully implements `0.35 * jf + 0.25 * se + 0.20 * er + 0.10 * co + 0.10 * au`, weights sum to `1.00`, all 5 component scores and `total_ctfs` are clamped to `[0.0, 100.0]`, and runs are deterministically reproducible given identical inputs (`test_matching_evidence_ctfs.py`).
5. **Explainable AI Determinism (`backend/explainability/explainer.py`):** `generate_candidate_explanation` uses no generative LLM and reads computed matching/evidence/CTFS fields directly, preventing narrative-to-score hallucination (`test_xai_fairness_gaps.py`).
6. **Fairness Metric Formulas & Unlabeled Safeguard (`backend/fairness/evaluator.py`):** `Selection Rate`, `Demographic Parity Difference` (`max - min`), `Equal Opportunity Difference` (`max TPR - min TPR`), bias alert thresholds (`0.10`, disparate impact `0.80`), and `"Fairness evaluation not available for this dataset"` fallback when demographic labels are absent are mathematically accurate and verified in `test_xai_fairness_gaps.py`.
7. **Report Generation Engine (`backend/api/reports.py`, `backend/reports/exporter.py`):** Exports all 7 report types in `PDF` (with Matplotlib bar chart), `CSV`, and `XLSX` solely from persisted DB rows (`404` when empty), passing `test_reports_and_evaluation.py`.
8. **Frontend Core Routing & Build (`frontend/src/App.tsx`, `frontend/package.json`):** All 12 workspace routes, Dark/Light theme toggle, CTFS Weight Sensitivity Explorer, Live AI Quick-Match Playground, 360° Candidate Dossier drawer, and all API bindings compile cleanly (`tsc -b && vite build`, `0` errors) and pass 2 Vitest smoke tests.
9. **Automated Test Execution Verified in This Audit:**
   - Backend (`pytest tests/ -v`): **16 passed, 0 failed, 0 skipped** (`69.79s`).
   - Frontend (`npm test` / `vitest run`): **2 passed** (`7.94s`), `npm run build` exited `0`.

### B. Implemented but Insufficiently Tested
1. **Frontend Interactive Pages & Error Paths (`frontend/src/App.test.tsx`):** Only 2 smoke tests exist (login/register tab toggle + overview sidebar labels). Resumes upload, Jobs creation/editing, Candidate matching/evaluation, CTFS sliders, Fairness JSON form, Comparison radar, Reports export triggers, and 401/error handling have zero automated frontend tests.
2. **MySQL 8.0 Persistence & Alembic Migration Execution (`backend/database/migrations/`):** Every Pytest test uses SQLite (`sqlite:///{tmp_path}/...`) and `Base.metadata.create_all(bind=engine)`. Actual MySQL 8.0 DDL constraints, foreign key cascades, JSON column behavior, and `alembic upgrade head` migrations are untested in CI.
3. **Dense Sentence-Transformer Fallback Mode in Isolation (`backend/ai/embeddings.py`):** When `sentence-transformers` is absent (as in `requirements-cloud.txt`), the TF-IDF/char-ngram fallback path (`local-tfidf-ngram-fallback`) executes, but no test isolates and asserts ranking/matching quality under fallback vs dense embeddings.
4. **OCR Edge Cases (`backend/nlp/ocr_engine.py`, `backend/nlp/document_loader.py`):** One clean generated PNG-in-PDF test passes with `RapidOCR`, while multi-column layouts, skewed/low-DPI scans, multi-page scanned PDFs, and `pytesseract` fallback are untested.

### C. Partially Implemented
1. **Resume Extraction UI & Full Manual Correction (`frontend/src/pages/ResumesPage.tsx`, `backend/api/resumes.py`):** Backend `ResumeCandidateUpdate` (`PATCH /api/v1/resumes/{id}/correction`) accepts `education`, `experience`, `internships`, `projects`, `certifications`, and `achievements`, but the frontend UI only renders and edits `full_name`, `email`, `phone`, `total_experience_years`, and `skills` + raw extracted text.
2. **Global Header Search (`frontend/src/components/layout/AppShell.tsx`):** Search dropdown filters resumes and jobs accurately, but clicking a result navigates generically to `/resumes` or `/jobs` without selecting or opening the matched item.
3. **Bias Mitigation (`backend/fairness/evaluator.py`):** Bias measurement and identification (`DPD`, `EOD`, disparate impact alerts) are implemented, whereas mitigation consists solely of static recommendation strings—no threshold calibration, reweighting, or post-processing mitigation algorithm exists.
4. **Resume Parser Heuristic Robustness (`backend/nlp/resume_parser.py`):** Hardcodes `2026` for `"present"`/`"current"` end dates, assumes single-column top-down section headers, and duplicates `"intern"` jobs into both `experience` and `internships`.

### D. Not Implemented
1. **Object-Level Authorization / Multi-Tenant Ownership Scoping (`resumes.py`, `jobs.py`, `analysis.py`, `reports.py`):** Any authenticated recruiter can view, edit, evaluate, export, and delete resumes and jobs created by any other user.
2. **Job-Scoped Persistence for `CandidateEvidence` (`backend/models/tables.py`, `backend/services/analysis_service.py`):** `CandidateEvidence` lacks a `job_id` FK and overwrites prior evidence per candidate across jobs.
3. **Persistent / Distributed JWT Revocation Store (`backend/services/auth_service.py`):** `_REVOKED_JTIS` is an in-memory `set()` lost on process restart or across multi-worker uvicorn/gunicorn deployments.
4. **Empirical CTFS Weight Validation & Large Real-World Dataset (`datasets/benchmark_dataset.json`, `scripts/evaluate_experiments.py`):** `TrustHire-Bench-v1` has only 2 jobs and 8 synthetic resumes with no train/validation/test split; CTFS weights `(0.35, 0.25, 0.20, 0.10, 0.10)` have zero empirical optimization or statistical significance testing.
5. **Plotly Visualizations:** Mentioned as optional in requirements ("Plotly where useful"); only Recharts (frontend) and Matplotlib (PDF reports) are used.

### E. Critical Problems
1. **CRIT-01 (`backend/api/auth.py` — `start_demo_session`):** Unauthenticated `POST /api/v1/auth/demo-session` endpoint active even in `APP_ENV=production` mints a live `recruiter` JWT, bypassing login entirely.
2. **CRIT-02 (`backend/api/resumes.py`, `jobs.py`, `analysis.py`, `reports.py`):** Missing ownership checks allow any user (or any caller exploiting `CRIT-01`) to read, modify, or delete all candidate PII and jobs across the platform.
3. **CRIT-03 (`backend/matching/matcher.py` + `backend/scoring/ctfs_engine.py`):** Mathematical double-counting of Experience Relevance (`ER`)—included once in `JF` (`0.15` weight) and again directly in `CTFS` (`0.20` weight), raising true `ER` weight to `25.25%`.
4. **CRIT-04 (`backend/models/tables.py` + `backend/services/analysis_service.py`):** Destructive cross-job overwrite of `CandidateEvidence` (`job_id` absent from `CandidateEvidence`), causing `GET /analysis/jobs/{jobA}/rankings` to serve Job B's skill evidence alongside Job A's frozen `CTFSResult.se_score`.
5. **CRIT-05 (`backend/services/evaluation_service.py` + `documentation/IEEE_RESEARCH_PAPER_ALIGNMENT.md`):** Invalid benchmark latency measurement (single combined function timing copied identically into Keyword, TF-IDF, and Semantic `avg_processing_ms`), binary evidence ground truth lacking `Moderate`/`Limited` samples, and conflation of `Strong` and `Moderate` evidence in accuracy calculation.

---

## 1. Executive Summary

TrustHire AI is a well-structured, functional full-stack research prototype that implements the end-to-end recruitment decision-support workflow specified in its requirements: document ingestion (PDF/DOCX/OCR), structured resume and JD parsing, hybrid semantic + lexical matching, resume-grounded skill evidence verification, CTFS scoring (`0.35JF + 0.25SE + 0.20ER + 0.10CO + 0.10AU`), deterministic XAI explanations, standalone fairness metrics, skill gap recommendations, multi-candidate comparison, and PDF/CSV/Excel exports.

However, a rigorous code-level audit reveals **five Critical issues** that prevent immediate multi-user production deployment or submission as an empirical IEEE research paper without remediation:
1. **Security Exposure:** An unauthenticated `POST /api/v1/auth/demo-session` endpoint combined with absent object-level authorization (`uploaded_by` / `created_by` scoping) allows any external caller to obtain a live JWT and read or delete all candidate PII in `production`.
2. **Data Integrity Bug:** `CandidateEvidence` is keyed by `(candidate_id, resume_id, skill_id)` without `job_id`, so evaluating the same candidate against a second job overwrites the first job's persisted evidence rows while leaving stale `se_score` values in `CTFSResults`.
3. **CTFS Mathematical Double-Counting:** Experience Relevance (`ER`) contributes `0.15` inside `JF` (`overall_job_fit`) and `0.20` directly in `CTFS`, resulting in a true `ER` weight of `0.2525` (`25.25%`) rather than the documented `20%`.
4. **Benchmark & IEEE Evaluation Flaws:** `evaluation_service.py` copies a single combined timing measurement across Keyword, TF-IDF, and Semantic baselines (`810.97 ms` identical in `datasets/latest_evaluation_results.json`), evaluates 4-class evidence on a dataset (`TrustHire-Bench-v1`, 8 resumes, 2 jobs) containing 0 `Moderate` or `Limited` annotations, and merges `Strong` and `Moderate` during evaluation.
5. **Cloud Deployment Mismatch:** `render.yaml` configures ephemeral SQLite storage (`sqlite:///./storage/trusthire_dev.db`) and `requirements-cloud.txt` strips `sentence-transformers`, `spacy`, and `rapidocr-onnxruntime`, silently degrading cloud deployments to TF-IDF/regex and breaking scanned-PDF OCR unless `tesseract-ocr` binary is present.

---

## 2. Project Architecture

### Complete Directory & Module Inventory

| Layer | Inspected Files | Role / Purpose |
|---|---|---|
| **Root & Config** | `.env.example`, `requirements.txt`, `requirements-cloud.txt`, `Dockerfile`, `docker-compose.yml`, `render.yaml`, `pytest.ini`, `README.md`, `DEVELOPMENT_STATUS.md` | Dependency profiles, containerization, Render cloud blueprint, docs |
| **Backend Core** | `backend/main.py`, `backend/config.py`, `backend/database/{base.py,session.py}`, `backend/alembic.ini`, `backend/database/migrations/{env.py,versions/194c14401466_initial_12_table_schema.py}` | FastAPI app factory (`lifespan` creates upload dir & tables), Pydantic Settings, SQLAlchemy 2.0, Alembic |
| **ORM & Schemas** | `backend/models/tables.py`, `backend/schemas/{auth.py,jobs.py,resumes.py}` | 12 ORM tables (`Users`..`AuditLogs`), Pydantic v2 validation schemas |
| **API Routers** | `backend/api/{deps.py,auth.py,resumes.py,jobs.py,analysis.py,fairness.py,reports.py,evaluation.py}` | 29 API endpoints (+ `/health`) under `/api/v1` |
| **AI / NLP / Scoring** | `backend/ai/embeddings.py`, `backend/nlp/{document_loader.py,ocr_engine.py,resume_parser.py,jd_parser.py,skill_taxonomy.py}`, `backend/matching/matcher.py`, `backend/evidence/verifier.py`, `backend/scoring/ctfs_engine.py`, `backend/explainability/explainer.py`, `backend/fairness/evaluator.py` | Embeddings (`all-MiniLM-L6-v2` + fallback), PyMuPDF/DOCX/RapidOCR, parsers, matching, evidence provenance, CTFS, XAI, fairness |
| **Services & Reports** | `backend/services/{auth_service.py,audit_service.py,analysis_service.py,skill_gap_service.py,evaluation_service.py}`, `backend/reports/exporter.py` | Orchestration pipeline, auth/JWT/bcrypt, benchmark runner, PDF/CSV/XLSX generation |
| **Frontend SPA** | `frontend/src/{App.tsx,main.tsx,lib/api.ts,types/api.ts}`, `context/{AuthContext.tsx,ThemeContext.tsx}`, `hooks/useEvaluatedDossiers.ts`, `components/{BrandLogo.tsx,CandidateDossierDrawer.tsx,DossierSelectorBar.tsx,QuickMatchPlayground.tsx,layout/AppShell.tsx,ui/*}`, `pages/*` (12 pages) | React 18 + TypeScript + Vite + Tailwind CSS + Recharts + Framer Motion + Lucide dashboard |
| **Tests, Data & Docs** | `tests/` (7 test files), `frontend/src/App.test.tsx`, `datasets/{benchmark_dataset.json,latest_evaluation_results.json,README.md}`, `scripts/{init_db.py,evaluate_experiments.py}`, `documentation/{TECHNICAL_DOCUMENTATION.md,IEEE_RESEARCH_PAPER_ALIGNMENT.md}` | Automated tests, `TrustHire-Bench-v1`, reproducible script, documentation |

### Architectural Issues Found

- **Issue ARCH-01**
  - **Severity:** Medium
  - **File name:** `backend/main.py` & `backend/alembic.ini`
  - **Relevant function or component:** `lifespan` (`backend/main.py:18-24`), `backend/alembic.ini`
  - **Actual problem:** `alembic.ini` resides inside `backend/` rather than the repo root (while `TECHNICAL_DOCUMENTATION.md` and `Dockerfile` omit copying/referencing `backend/alembic.ini` cleanly), and `main.py:23` runs `Base.metadata.create_all(bind=engine)` at startup rather than relying on Alembic migrations. Note also `Dockerfile` runs `uvicorn backend.main:app` with `requirements.txt`, whereas `render.yaml` uses `requirements-cloud.txt` + `sqlite:///./storage/trusthire_dev.db`.
  - **Why it matters:** On `create_all`, future schema changes (e.g., adding `job_id` to `CandidateEvidence`) will NOT migrate existing databases; on Render Free, SQLite inside the container filesystem is wiped on every redeploy/restart.
  - **Recommended correction:** Provision managed PostgreSQL/MySQL in `render.yaml`, run `alembic -c backend/alembic.ini upgrade head` in release/start scripts, and restrict `Base.metadata.create_all` to dev/test fixtures.

- **Issue ARCH-02**
  - **Severity:** Medium
  - **File name:** `requirements-cloud.txt` & `render.yaml`
  - **Relevant function or component:** Cloud runtime dependency profile
  - **Actual problem:** `requirements-cloud.txt` removes `sentence-transformers`, `spacy`, and `rapidocr-onnxruntime`, and Render's Python runtime lacks system `tesseract-ocr`. Meanwhile `backend/ai/embeddings.py` falls back to character/word TF-IDF and `backend/nlp/ocr_engine.py` returns `("", "unavailable")` if neither `RapidOCR` nor `pytesseract` binary works.
  - **Why it matters:** Public cloud testers receive lexical fallback behavior instead of neural `all-MiniLM-L6-v2` embeddings and silent failure on scanned PDFs (`ocr_engine.py:52`).
  - **Recommended correction:** Either use quantized/ONNX `all-MiniLM-L6-v2` (`onnxruntime` + `tokenizers`, ~100 MB RAM) and keep `rapidocr-onnxruntime` in cloud builds, or surface an explicit HTTP 422 error / banner when scanned OCR is unavailable.

---

## 3. Frontend Audit

### Verified Functionality
- **Sidebar & Navigation (`frontend/src/components/layout/AppShell.tsx`):** All 12 required routes (`/`, `/resumes`, `/jobs`, `/matching`, `/candidates`, `/evidence`, `/ctfs`, `/explainability`, `/fairness`, `/skill-gaps`, `/reports`, `/settings`) are wired via `react-router-dom` and match Section 4 of the specification.
- **Top Navigation (`AppShell.tsx`):** Includes search bar + `Ctrl+K` Command Palette, notifications popover (`AuthContext`), user profile menu + sign out, and dark/light theme switcher (`ThemeContext`).
- **Interactive Modules Verified:** `OverviewPage` KPI cards & charts (sourced from `/analysis/overview`, no fake static numbers), `MatchingPage` sorting/filtering + human review status (`pending_review` / `shortlisted_for_interview` / `hold_for_review`), `CTFSPage` real-time normalized weight simulator, `CandidateDossierDrawer` 4-tab 360° breakdown + PDF export, `QuickMatchPlayground` stateless `/analysis/quick-preview`, `FairnessPage` interactive JSON evaluation, `SkillGapsPage`, and `ReportsPage` export buttons + `/evaluation/run`.

### Issues Found

- **Issue FE-01**
  - **Severity:** Medium
  - **File name:** `frontend/src/pages/ResumesPage.tsx`
  - **Relevant function or component:** `ResumesPage` (`lines 260-342`), manual correction form (`lines 291-316`)
  - **Actual problem:** The resume detail panel displays only `email`, `phone`, `total_experience_years`, `skills`, and `extracted_text`—omitting extracted `education`, `experience`, `internships`, `projects`, `certifications`, and `achievements`. Likewise, the "Correct Extraction" form (`lines 292-316`) only edits `full_name`, `email`, `phone`, `total_experience_years`, and comma-separated `skills`, even though backend `PATCH /api/v1/resumes/{id}/correction` supports correcting all structured arrays.
  - **Why it matters:** Recruiters cannot inspect or fix extraction errors in Education, Experience, Projects, Internships, Certifications, or Achievements from the UI.
  - **Recommended correction:** Render structured cards/lists for `structured_payload.education`, `experience`, `internships`, `projects`, `certifications`, and `achievements` and expose structured editors for those arrays in the correction form.

- **Issue FE-02**
  - **Severity:** Medium
  - **File name:** `frontend/src/components/layout/AppShell.tsx`
  - **Relevant function or component:** Header search dropdown (`lines 99-118`, `234-269`)
  - **Actual problem:** Clicking a resume or job result calls `navigate("/resumes")` or `navigate("/jobs")` without passing `?id=<id>` or router state, so the user lands on the page without opening the clicked record. Furthermore, every keystroke triggers two API requests (`GET /resumes` and `GET /jobs` at `lines 101-104`) without debouncing.
  - **Why it matters:** Search results do not open the targeted entity, and typing fast generates redundant network traffic.
  - **Recommended correction:** Debounce or cache `resumes`/`jobs` queries and navigate with `/resumes?selected=<id>` / `/jobs?selected=<id>` read via `useSearchParams`.

- **Issue FE-03**
  - **Severity:** Medium
  - **File name:** `frontend/src/pages/CandidateProfilesPage.tsx`
  - **Relevant function or component:** `radarOverlayData` (`lines 68-92`, `159-165`)
  - **Actual problem:** Radar overlay keys objects by `c.candidate_name || "C#${c.candidate_id}"`, which collides if two candidates share the same name, and silently slices to `compared.slice(0, 4)` in the chart without informing the user when >4 candidates are selected.
  - **Why it matters:** Same-named candidates merge/overwrite in Recharts `RadarChart`, and users comparing 5+ candidates see partial plots silently.
  - **Recommended correction:** Key radar series uniquely by `${c.candidate_name || 'Candidate'} (#${c.candidate_id})` and display a badge noting a 4-candidate radar cap (or allow toggling plotted candidates).

- **Issue FE-04**
  - **Severity:** Low
  - **File name:** `frontend/src/pages/ReportsPage.tsx`, `frontend/src/components/CandidateDossierDrawer.tsx`, `frontend/src/components/layout/AppShell.tsx`
  - **Relevant function or component:** `ReportsPage.handleDownload` (`line 40`), modals/drawers accessibility, bundle size
  - **Actual problem:** (1) `ReportsPage` allows filtering exports by `jobId` only (never `candidateId`), so `"candidate_analysis"` exports all candidates for the job rather than letting recruiters pick one candidate (only `CandidateDossierDrawer` passes `candidateId`). (2) Modals/drawers (`CandidateDossierDrawer`, `QuickMatchPlayground`, `cmdOpen` palette) lack `role="dialog"`, `aria-modal="true"`, and focus trapping, and interactive divs in `ResumesPage:214` and `JobsPage:259` use clickable `<div>` elements without `role="button"` or keyboard handlers. (3) Production build outputs a single `887.93 kB` JS bundle (`vite build` warns `> 500 kB`).
  - **Why it matters:** Reduces keyboard/screen-reader accessibility and slows initial page load on slower networks.
  - **Recommended correction:** Add optional candidate selector on `ReportsPage`, add ARIA dialog roles & focus management + `<button>` semantics for clickable cards, and use `React.lazy`/`Suspense` per route.

- **Issue FE-05**
  - **Severity:** Low
  - **File name:** `frontend/src/pages/AuthPages.tsx` & `frontend/src/context/AuthContext.tsx`
  - **Relevant function or component:** `AuthShell` (`lines 44-57`), `AuthContext.register` (`lines 61-72`)
  - **Actual problem:** In `AuthPages.tsx:192`, any visitor on `/register` is shown `<option value="admin">Administrator (initial setup only)</option>` even when an admin already exists (triggering a 403 warning after submission), and `handleQuickDemo` chains `startDemoSession()` + `POST /analysis/load-sample-pack` unguarded on every click.
  - **Why it matters:** Minor UX confusion during registration and exposes demo/seed workflow on the public sign-in screen.
  - **Recommended correction:** Hide/disable the admin role option unless bootstrap mode is enabled via a `/auth/bootstrap-status` endpoint, and restrict demo mode behind an explicit configuration flag.

---

## 4. Backend Audit

### Endpoint Inventory & Frontend Connectivity
All 29 routes under `/api/v1` + `/health` align cleanly with `frontend/src/lib/api.ts` (`VITE_API_URL` + `/api/v1`):
- **Auth (`backend/api/auth.py`):** `/register`, `/login`, `/demo-session`, `/logout`, `/me`, `/users`, `/users/{user_id}`, `/audit-logs`
- **Resumes (`backend/api/resumes.py`):** `/upload`, `GET ""`, `GET /{resume_id}`, `PATCH /{resume_id}/correction`, `DELETE /{resume_id}`
- **Jobs (`backend/api/jobs.py`):** `POST ""`, `POST /upload`, `GET ""`, `GET /{job_id}`, `PATCH /{job_id}`, `DELETE /{job_id}`
- **Analysis (`backend/api/analysis.py`):** `POST /quick-preview`, `GET /overview`, `POST /jobs/{job_id}/evaluate`, `GET /jobs/{job_id}/rankings`, `GET /candidates/{candidate_id}/jobs/{job_id}`, `PATCH /ctfs/{ctfs_id}/review`, `POST /compare`, `POST /load-sample-pack`
- **Fairness (`backend/api/fairness.py`):** `POST /evaluate`, `GET /history`
- **Reports (`backend/api/reports.py`):** `GET /export`
- **Evaluation (`backend/api/evaluation.py`):** `GET /status`, `POST /run`

### Issues Found

- **Issue BE-01**
  - **Severity:** Critical
  - **File name:** `backend/api/resumes.py`, `backend/api/jobs.py`, `backend/api/analysis.py`, `backend/api/reports.py`, `backend/api/fairness.py`
  - **Relevant function or component:** `list_resumes`, `get_resume`, `correct_resume_extraction`, `delete_resume`, `list_jobs`, `get_job`, `update_job`, `delete_job`, `evaluate_candidates_for_job`, `get_job_rankings`, `get_candidate_job_dossier`, `update_review_status`, `compare_candidates`, `export_report`, `list_fairness_history`
  - **Actual problem:** While all private routes require `Depends(get_current_user)`, none filter queries or enforce ownership checks (`Resume.uploaded_by == current_user.id`, `JobDescription.created_by == current_user.id`, or `current_user.role == "admin"`).
  - **Why it matters:** Enables IDOR (Insecure Direct Object Reference): any authenticated account—including anyone clicking `Launch Interactive Demo Workspace` (`CRIT-01`)—can enumerate, modify, export, and delete every candidate's PII and every recruiter's job openings.
  - **Recommended correction:** Enforce tenant/owner filtering (`uploaded_by == current_user.id` / `created_by == current_user.id`, unless `current_user.role == "admin"`) across all GET/PATCH/DELETE/POST analysis and export endpoints.

- **Issue BE-02**
  - **Severity:** High
  - **File name:** `backend/api/evaluation.py` & `backend/services/evaluation_service.py`
  - **Relevant function or component:** `trigger_evaluation`, `_LAST_EVALUATION_RESULT`
  - **Actual problem:** `POST /api/v1/evaluation/run` requires only `get_current_user` (any recruiter can trigger CPU-heavy embedding inference across the benchmark, risking DoS on a single-worker free-tier server) and writes to global `_LAST_EVALUATION_RESULT` + `datasets/latest_evaluation_results.json` without locking or admin authorization.
  - **Why it matters:** Allows concurrent file corruption on `datasets/latest_evaluation_results.json` and unthrottled CPU exhaustion by non-admin users.
  - **Recommended correction:** Require `require_admin` on `POST /evaluation/run` and guard execution with a lock / background task or atomic file write.

- **Issue BE-03**
  - **Severity:** Medium
  - **File name:** `backend/api/resumes.py`
  - **Relevant function or component:** `correct_resume_extraction` (`lines 271-303`)
  - **Actual problem:** When `payload.skills` is manually corrected, `CandidateSkill` rows are replaced cleanly, but `resumes.py` does NOT re-evaluate or mark stale any existing `MatchingResult`, `CTFSResult`, `CandidateEvidence`, or `SkillGapResult` rows for that candidate.
  - **Why it matters:** Dashboards, rankings, and exported reports continue displaying pre-correction scores until a recruiter remembers to manually re-run evaluation.
  - **Recommended correction:** Either automatically re-run or invalidate/flag existing `CTFSResult` evaluations for that candidate upon `PATCH /resumes/{id}/correction` and `PATCH /jobs/{id}`.

---

## 5. Resume Parsing Audit

### Verified Behavior
- **PDF & DOCX Extraction (`backend/nlp/document_loader.py`):** `PyMuPDF` (`fitz`) reads text page-by-page; pages with `< 40` stripped chars are rasterized at `180 DPI` (`Matrix(180/72, 180/72)`) and passed to `ocr_image_bytes`. `python-docx` extracts both paragraphs and table cell text. Corrupt, empty (`len == 0` or `< 20` chars total), unsupported extensions, and oversized files raise `DocumentValidationError`. SHA-256 hash enforces exact duplicate detection (`Resumes.sha256_hash`).
- **Tests Verified:** `test_pdf_docx_duplicate_corrupt_empty_and_correction` passes (PDF, table-containing DOCX, duplicate SHA-256 detection, empty PDF, corrupt `%PDF` garbage, `.exe`, missing phone non-invention). `test_scanned_pdf_ocr_processing` passes using `RapidOCR`.

### Issues Found

- **Issue RP-01**
  - **Severity:** High
  - **File name:** `backend/nlp/resume_parser.py`
  - **Relevant function or component:** `_estimate_duration_years` (`line 143`) and `_parse_internships` / `_parse_experience_entries` (`line 204`, `265`)
  - **Actual problem:** (1) `end_y = 2026 if end_str.lower() in ("present", "current", "now") else int(end_str)` hardcodes calendar year `2026` instead of `datetime.now(timezone.utc).year`. (2) `YEAR_RANGE_RE` captures year-only granularity (e.g., `2024 - 2025` yields `1.0` yr regardless of months `Dec 2024 - Jan 2025` vs `Jan 2024 - Dec 2025`), and sums intervals without merging overlapping jobs. (3) In `_parse_internships`, any item in `experience` containing `"intern"` is appended to `internships_json` (`lines 203-204`) WITHOUT removing it from `experience_json`.
  - **Why it matters:** Hardcoded year becomes inaccurate after 2026; overlapping roles inflate `total_experience_years`; duplicating an internship entry into both `experience` and `internships` causes `evidence/verifier.py` to count the exact same bullet twice as two distinct evidence sources (unlocking multi-source `+0.10` bonus and `Strong Evidence` upgrade!).
  - **Recommended correction:** Use `datetime.now(timezone.utc).year`, support `Mon YYYY` month parsing + interval union merging, and keep each entry in only one canonical provenance section.

- **Issue RP-02**
  - **Severity:** Medium
  - **File name:** `backend/nlp/resume_parser.py`
  - **Relevant function or component:** `segment_resume_sections` (`lines 51-77`), `_extract_name` (`lines 80-95`)
  - **Actual problem:** Section segmentation is line-by-line sequential and detects headers only when an entire line matches `SECTION_ALIASES`. Multi-column resumes (where `fitz` `get_text("text")` interleaves left/right columns, or inline headers like `Skills: Python, SQL` vs `Skills\nPython`) fail to segment cleanly: e.g., in `test_resumes_and_jobs.py:180`, `"Skills: Python, SQL, PyTorch"` puts skills into `header` rather than `skills` because `"Skills: ..."` has length > 4 words or trailing content (`_detect_section_header` checks `line.strip().lower().rstrip(":-")` == alias, so inline `Skills: Python, SQL` is NOT detected as a `skills` header!). Also `_extract_name` picks any 2–4 alphabetic words with no digits at the top, which fails on `CURRICULUM VITAE` headers if capitalized differently or multi-word credentials.
  - **Why it matters:** Multi-column PDFs and single-line `Skills: ...` resumes misclassify section provenance, affecting Evidence (`SE`) and Consistency (`CO`).
  - **Recommended correction:** Extract PDF blocks sorted by column coordinates via `page.get_text("blocks")`, parse `Header: value` inline splits (`^([A-Za-z ]+):\s*(.+)$`), and use spaCy `PERSON` NER (when loaded) as a secondary name cue.

- **Issue RP-03**
  - **Severity:** Medium
  - **File name:** `backend/nlp/ocr_engine.py` & `backend/nlp/document_loader.py`
  - **Relevant function or component:** `ocr_image_bytes` & `_extract_pdf` (`document_loader.py:72-95`)
  - **Actual problem:** PDF OCR only runs per-page when `len(native_text) < 40`, and `render.yaml` (`requirements-cloud.txt`) omits `rapidocr-onnxruntime`. When `RapidOCR` is absent and `tesseract` binary is not installed, `ocr_image_bytes` silently returns `("", "unavailable")` and `extract_document_text` raises a generic `"No readable text could be extracted"` error masking missing OCR dependencies. Additionally, corrupted/malformed `.docx` bytes or ZIP bombs up to 10 MB are not guarded against decompression ratio expansion (`max_upload_bytes` only checks compressed upload size).
  - **Why it matters:** Silent OCR failure in cloud environments and unguarded DOCX XML/zip expansion.
  - **Recommended correction:** Log/report distinct `ocr_unavailable` status and bound extracted DOCX XML text size safely.

---

## 6. Semantic Matching Audit

### Verified Implementation (`backend/matching/matcher.py`, `backend/ai/embeddings.py`)
- **Dense Embeddings:** Uses `sentence-transformers/all-MiniLM-L6-v2` (384-d normalized vectors, `np.dot` cosine similarity) when cached locally (`test_matching_evidence_ctfs.py` and `datasets/latest_evaluation_results.json` ran with `sentence-transformers/all-MiniLM-L6-v2` locally). Falls back deterministically to `0.65 * tfidf_word(1,2) + 0.35 * tfidf_char_wb(3,5)` when unavailable.
- **Signals Computed:**
  - `keyword_score`: `(len(matched_req) / len(all_req_skills)) * 100`
  - `tfidf_similarity`: Requirement-weighted (`mandatory x 3`, `preferred x 2`) `TfidfVectorizer(ngram_range=(1,2))` cosine similarity against resume text (`* 100`).
  - `semantic_similarity`: Cosine similarity between concatenated resume text and concatenated JD (`title + mandatory + preferred + responsibilities`) (`* 100`).
  - `req_skill_score`: Weighted skill coverage (`0.65 * mand + 0.25 * pref + 0.10 * opt`), awarding `0.5x` partial credit for related skills (`RELATED_SKILL_CLUSTERS` OR `compute_similarity_matrix >= 0.45`).
  - `overall_job_fit`: `0.40 * req_skill_score + 0.30 * semantic_similarity + 0.15 * exp_relevance + 0.10 * tfidf_similarity + 0.05 * edu_relevance`.
- Explicit disclaimer: `score_explanation["note"]` states cosine similarity is representational proximity, NOT a probability of employment success.

### Issues Found

- **Issue SM-01**
  - **Severity:** High
  - **File name:** `backend/matching/matcher.py`
  - **Relevant function or component:** `evaluate_candidate_job_match` (`lines 150-183`), `_find_related_skill` (`lines 64-85`)
  - **Actual problem:**
    1. **Related-Skill Fallback Illusion:** In `_find_related_skill` (`line 82`), `threshold = 0.45` is applied identically to BOTH `all-MiniLM-L6-v2` cosine similarity AND `TfidfVectorizer(char_wb 3-5)` fallback similarity in `compute_similarity_matrix` (`embeddings.py:91-109`). In `char_wb` n-gram space, unrelated short technology strings rarely reach `0.45`, while strings sharing prefixes/suffixes (e.g., `"Java"` vs `"JavaScript"`) can hit high character n-gram overlap unless listed in `RELATED_SKILL_CLUSTERS`. Conversely, in dense space, unrelated skills can cross `0.45` depending on short-token embeddings.
    2. **Double/Missing-Tier Inflation:** In `matcher.py:167-180`, if a JD lists `mandatory_skills` and NO `preferred_skills` or `optional_skills`, `w_sum = 0.65` renormalizes mandatory to `100%` (good); however, `preferred_skill_match` still returns `100.0` (`line 169`) and `keyword_score` treats missing `all_req_skills` as `0.0` (`line 189`) vs `req_skill_score` returning `100.0` (`line 168`) when zero skills exist in the JD!
    3. **Semantic Document Truncation Risk:** `all-MiniLM-L6-v2` has a max sequence length of 256 wordpieces; `evaluate_candidate_job_match` passes the entire raw `resume_text` as a single string (`line 195`), silently truncating multi-page resumes after ~200 words (so later projects/experience contribute ZERO to `semantic_similarity`!).
  - **Why it matters:** Multi-page candidates have later experience ignored by dense embeddings, and UI `preferred_skill_match = 100%` when no preferred skills exist can mislead recruiters.
  - **Recommended correction:** Chunk long resumes (by section or sliding 200-token windows) and average/max-pool embeddings; return `None` or explicit `"N/A (none specified)"` when a JD tier is empty rather than `100.0`.

- **Issue SM-02**
  - **Severity:** Medium
  - **File name:** `backend/matching/matcher.py`
  - **Relevant function or component:** `_compute_education_relevance` (`lines 108-137`) & `_compute_experience_relevance` (`lines 88-105`)
  - **Actual problem:** When `jd_education_reqs` is empty, candidates with any education row get `100.0` and candidates without education get `75.0`. When `jd_min_years <= 0`, candidates with zero parsed years get `1.0` duration score as long as `candidate_exp_text.strip()` is non-empty (`line 96`) and `0.7` even with NO experience (`lines 96, 100`) -> `0.50 * 0.7 = 35.0` minimum floor! And semantic similarity in `exp_relevance` is artificially inflated by `* 1.25` (`min(1.0, sem * 1.25)` at `line 103`).
  - **Why it matters:** Arbitrary baselines (`75.0` missing education, `35.0` zero-experience floor, `1.25x` scaling) reduce dynamic range and distort score comparability across jobs.
  - **Recommended correction:** Replace ad-hoc floor constants (`75.0`, `0.7`, `1.25x`) with explicit neutral handling and calibrated scaling documented in unit tests.

---

## 7. Evidence Assessment Audit

### Verified Implementation (`backend/evidence/verifier.py`)
- Strictly ignores bare `"skills"` list claims (`_collect_evidence_candidates` reads only `experience`, `projects`, `internships`, `certifications`, `education`).
- Assigns source weights (`work_experience: 1.00`, `project: 0.90`, `internship: 0.85`, `certification: 0.80`, `education: 0.65`), evaluates regex alias hit + semantic similarity (`all-MiniLM-L6-v2` / fallback), adds `+0.10` multi-source bonus, and labels every entry `"Resume-Based Evidence Assessment"` with explicit limitations.

### Issues Found

- **Issue EV-01**
  - **Severity:** Critical (Relational / Data Consistency)
  - **File name:** `backend/models/tables.py` & `backend/services/analysis_service.py`
  - **Relevant function or component:** `CandidateEvidence` (`tables.py:143-162`), `run_full_candidate_evaluation` (`analysis_service.py:107-130`), `load_persisted_evidence_summary` (`analysis_service.py:281-320`)
  - **Actual problem:** `CandidateEvidence` stores `(candidate_id, resume_id, skill_id)` without `job_id`, while `run_full_candidate_evaluation` evaluates `job.mandatory_skills + job.preferred_skills + cand_skills` and deletes ALL prior `CandidateEvidence` rows for `(candidate_id, resume_id)`. When candidate `C1` is evaluated for `Job A`, then later evaluated for `Job B`, `Job B`'s evaluation deletes `Job A`'s `CandidateEvidence` rows. Subsequent calls to `GET /analysis/jobs/{JobA}/rankings` or `GET /reports/export?report_type=evidence_assessment` return `Job B`'s skill evidence set alongside `Job A`'s cached `CTFSResult.se_score`.
  - **Why it matters:** Produces contradictory scores and skill evidence tables whenever a candidate is screened for more than one job opening (which happens automatically in `/analysis/load-sample-pack`!).
  - **Recommended correction:** Add `job_id` FK (nullable or required per evaluation) to `CandidateEvidence` (plus Alembic migration) and filter `load_persisted_evidence_summary(db, candidate_id, job_id)` by `job_id`.

- **Issue EV-02**
  - **Severity:** Medium
  - **File name:** `backend/evidence/verifier.py`
  - **Relevant function or component:** `_aliases_for_skill` (`lines 21-29`) & regex match (`lines 105-107`)
  - **Actual problem:** `_aliases_for_skill` inherits unguarded short aliases from `SKILL_DEFINITIONS` (`"go"`, `"py"`, `"dl"`, `"ml"`, `"r"`). Unlike `extract_skills_from_text` (`skill_taxonomy.py:123-126`), `verifier.py` does NOT apply case/context guards for `"Go"` vs English verb `"go"` or `"R"` vs single letter `"R"` (`B.Tech`, `R&D`, etc.). Thus `"go to market"` in a project description verifies `"Go"` with `direct_hit = True`!
  - **Why it matters:** False positive skill evidence verification on common English/abbreviation tokens.
  - **Recommended correction:** Reuse `extract_skills_from_text` guards or centralize skill alias matching in `skill_taxonomy.py`.

- **Issue EV-03**
  - **Severity:** Medium
  - **File name:** `backend/evidence/verifier.py`
  - **Relevant function or component:** `_classify_evidence` (`lines 72-79`) & `evaluate_skill_evidence` (`lines 156-160`)
  - **Actual problem:**
    1. `_classify_evidence` upgrades any skill to `"Strong Evidence"` whenever `num_sources >= 2 and score >= 60.0`—which means mentioning a skill in `education` (`0.65`) and having an `"intern"` job duplicated into both `experience` and `internships` (`RP-01`) easily exceeds `60.0` and triggers `"Strong Evidence"` from weak sources.
    2. `overall_se_score` is an unweighted arithmetic mean across `skills_to_verify` (`job.mandatory + job.preferred + candidate_skills`), so a candidate who lists 10 verified extra soft/domain skills dilutes missing evidence on 2 mandatory technical skills, and conversely a candidate listing unsupported extra skills lowers `overall_se_score` uniformly rather than weighting mandatory JD skills higher.
  - **Why it matters:** Evidence score (`SE`) conflates JD-required skills with arbitrary extra resume skills.
  - **Recommended correction:** Separate `jd_required_se` vs `claimed_skills_se`, deduplicate identical text snippets across `experience` and `internships`, and review the `>= 60` multi-source promotion threshold.

---

## 8. CTFS Mathematical Audit

### Formula Inspected (`backend/scoring/ctfs_engine.py`)
Code implements:
$$\text{CTFS} = 0.35\,JF + 0.25\,SE + 0.20\,ER + 0.10\,CO + 0.10\,AU$$

| Component | Bounds Checked | Normalized Weights | Calculation Source | Missing-Value Behavior |
|---|---|---|---|---|
| **JF** (`jf_score`) | `[0.0, 100.0]` (`clamp0_100`) | `0.35` | `matching_result["overall_job_fit"]` | `req_skill_score=100` if no JD skills; `edu=75` if no JD edu & no cand edu |
| **SE** (`se_score`) | `[0.0, 100.0]` | `0.25` | `evidence_summary["overall_se_score"]` | `0.0` if no skills to verify |
| **ER** (`er_score`) | `[0.0, 100.0]` | `0.20` | `matching_result["experience_relevance"]` | `35.0` floor if no experience text & `min_years=0` (`0.50 * 0.7 * 100`) |
| **CO** (`co_score`) | `[0.0, 100.0]` | `0.10` | `100 * (0.60 * supported_ratio + 0.40 * timeline_integrity)` | `supported_ratio=0.5` if no claimed skills; `timeline_integrity=0.6` if no experience list |
| **AU** (`au_score`) | `[0.0, 100.0]` | `0.10` | `100 * (0.40 * structural_completeness + 0.40 * specificity + 0.20 * sanity)` | `specificity=0.25` if no artifacts; `sanity=max(0.3, wc/50)` if `<50` words |
| **Total CTFS** | `[0.0, 100.0]` | Sum = `1.00` | Rounded to 2 decimals | Transparent `missing_information` list persisted |

### Mathematical Issues Found

- **Issue CTFS-01**
  - **Severity:** Critical (Mathematical Specification Defect)
  - **File name:** `backend/matching/matcher.py` & `backend/scoring/ctfs_engine.py`
  - **Relevant function or component:** `evaluate_candidate_job_match` (`matcher.py:253-260`) & `compute_ctfs_score` (`ctfs_engine.py:111-124`)
  - **Actual problem:** `ER` (`experience_relevance`) is explicitly double-counted in CTFS. In `matcher.py:253-260`, `JF` is computed as:
    $$JF = 0.40\,M_{req} + 0.30\,S + 0.15\,ER + 0.10\,T + 0.05\,ED$$
    Then `ctfs_engine.py:120` computes:
    $$\text{CTFS} = 0.35\,JF + 0.25\,SE + 0.20\,ER + 0.10\,CO + 0.10\,AU$$
    Algebraic expansion yields:
    $$\text{CTFS} = 0.14\,M_{req} + 0.105\,S + (0.0525 + 0.20)\,ER + 0.035\,T + 0.0175\,ED + 0.25\,SE + 0.10\,CO + 0.10\,AU$$
    Thus the true effective weight of `ER` inside CTFS is **`0.2525` (`25.25%`)**, NOT `0.20` (`20.0%`), exceeding even `SE` (`25%`)!
  - **Why it matters:** Contradicts the stated linear model interpretation and paper claim (`0.35JF + 0.25SE + 0.20ER`), silently overweighting experience relevance relative to skill matching (`M_req + S + T = 28%` vs `ER = 25.25%`) and skill evidence (`25%`).
  - **Recommended correction:** Either remove `ER` from `JF` (computing `JF` solely from skill/semantic/TF-IDF/education signals and adjusting `JF` weights to sum to `1.00`) OR document and decouple `JF_skills` vs `ER` cleanly.

- **Issue CTFS-02**
  - **Severity:** High
  - **File name:** `backend/scoring/ctfs_engine.py`
  - **Relevant function or component:** `_compute_consistency_score` (`lines 25-54`)
  - **Actual problem:** Line 37 calculates `dated = sum(1 for e in experience if e.get("duration") or e.get("job_title"))`. Checking `or e.get("job_title")` means an experience entry with **no dates/duration at all** still scores `dated = 1`, giving `timeline_integrity = 1.0` (`100%`) solely because a job title string exists! Additionally, `supported_ratio` measures only `Strong`/`Moderate` evidence across *claimed skills*, ignoring unverified JD skills.
  - **Why it matters:** Fails to penalize missing employment timelines in `CO` despite `timeline_integrity` being explicitly named for date consistency.
  - **Recommended correction:** Compute `dated` strictly from `bool(e.get("duration"))` (or `duration` + plausible non-empty `job_title`), and distinguish missing dates from timeline contradictions cleanly.

- **Issue CTFS-03**
  - **Severity:** Medium
  - **File name:** `backend/scoring/ctfs_engine.py`
  - **Relevant function or component:** `_compute_authenticity_signals` (`lines 57-91`)
  - **Actual problem:** `AU` correctly avoids demographic/style/fraud inference, using only structural presence (`name`, `email`, `education`, `experience/projects`, `skills`), `>= 5`-word artifact specificity, and word count `>= 50`. However, `"Authentic"` / `"AU"` naming combined with heuristic defaults (`specificity = 0.25` for empty artifacts, `sanity` floor `0.30` for empty/20-word resumes) gives empty-ish resumes baseline points instead of signaling `"Insufficient Document Structure"`.
  - **Why it matters:** Even minimal keyword resumes receive `AU ≈ 30–50`, compressing score differentiation.
  - **Recommended correction:** Rename UI/paper labels consistently to "Document Completeness & Artifact Specificity Signals (AU)" and eliminate non-zero baseline floors for zero-artifact resumes.

---

## 9. Explainable AI Audit

### Verified Functionality (`backend/explainability/explainer.py`)
- Deterministically formats `narrative_explanation`, `satisfied_requirements`, `evidence_supported_skills`, `missing_requirements`, `score_factors`, `unavailable_information`, and `decision_support_disclaimer`.
- Numbers in `narrative_explanation` and `score_factors` come directly from `ctfs_result`, `matching_result`, and `evidence_summary`, so narrative scores always match persisted numbers.

### Issues Found

- **Issue XAI-01**
  - **Severity:** Medium
  - **File name:** `backend/explainability/explainer.py`
  - **Relevant function or component:** `generate_candidate_explanation` (`lines 28-32, 46-51, 85-121`)
  - **Actual problem:**
    1. **Misleading Source Counting:** `source_counts` (`lines 28-31`) counts *how many skills* had best evidence in each source type (e.g., `"3 work experience"` means 3 skills were matched inside `work_experience`, NOT 3 distinct jobs or 2 distinct projects as the example in Section 11 describes).
    2. **Contribution Rounding & Double-Counting Omission:** `score_factors` displays `0.35 * jf`, `0.25 * se`, `0.20 * er`, `0.10 * co`, `0.10 * au`, so recruiters are not shown that `er` was also multiplied by `0.35 * 0.15` inside `jf`. Moreover, `ExplainabilityPage.tsx:59` sets `<XAxis type="number" domain={[0, 35]} />`, so any UI bar chart assumption stops at `35` without dynamically adjusting if max contribution is near `35.0` or lower scales.
    3. **Silent `Optional` Skills Omission in Narrative:** Narrative mentions `mand_missing` and `pref_missing` (`lines 53-62`), omitting `optional_skills` from the prose summary while including them in `missing_requirements["optional"]` (note `ExplainabilityPage.tsx` also only renders `mandatory` and `preferred` badges at `lines 80-85`, hiding `optional`).
  - **Why it matters:** Recruiters may interpret `"3 work experience"` as 3 distinct work roles when it actually means 3 skills found in 1 job entry, and XAI bar chart hides `JF`'s internal sub-contributions (`M_req`, `S`, `T`, `ER`, `ED`).
  - **Recommended correction:** Count distinct snippets/entries per source type, expose sub-factor breakdown of `JF` in XAI factors, and display non-disqualifying `optional` missing skills clearly on `ExplainabilityPage.tsx`.

---

## 10. Fairness Audit

### Verified Functionality (`backend/fairness/evaluator.py`, `backend/api/fairness.py`)
- Computes per-group `count`, `selected_count`, `selection_rate` (`SR_g`), `true_positive_rate` (`TPR_g`), `false_positive_rate` (`FPR_g`), `average_score`, overall selection rate, `Demographic Parity Difference` (`max SR_g - min SR_g`), `Equal Opportunity Difference` (`max TPR_g - min TPR_g`), and triggers bias alerts when `DPD > 0.10`, `EOD > 0.10`, or disparate impact ratio `min SR / max SR < 0.80`.
- Protected attributes are strictly excluded from scoring modules (`matching`, `evidence`, `ctfs_engine`) and never inferred from names, addresses, or photos.
- When `records` lack valid `protected_attribute` values across `>= 2` groups, returns `"Fairness evaluation not available for this dataset"` with `data_available = False`.

### Issues Found

- **Issue FAIR-01**
  - **Severity:** Medium
  - **File name:** `backend/fairness/evaluator.py`
  - **Relevant function or component:** `evaluate_fairness` (`lines 54-140`)
  - **Actual problem:**
    1. **Boolean Selection Ambiguity:** Selection is determined via `"selected" in r` (`bool(r["selected"])`) else `score >= score_threshold`. If mixed records omit `"score"`, `float(r.get("score", 0.0))` silently scores `0.0` (false negative selection rate).
    2. **Edge Case in Disparate Impact:** When `max(srs) > 0` and one group has `min(srs) == 0.0` (`ratio = 0.0 < 0.80`), an alert fires correctly; when ALL groups have `max(srs) == 0.0` (nobody selected), no selection occurs yet `DPD = 0.0` reports `"no alerts"` unless minimum sample size warnings exist (`count < 5`).
    3. **Small-Sample Synthetic Use & Lack of Automated Mitigation:** Neither `FairnessPage.tsx` nor `evaluator.py` integrates live evaluated candidate cohorts directly from `CTFSResults` (users must manually paste JSON cohorts with `protected_group` tags, or inspect the seeded 6-record `sample_synthetic_cohort`). And no computational bias-mitigation strategy (e.g., threshold equalization / re-ranking under parity constraints) is implemented—only static bullet recommendations.
  - **Why it matters:** Small-sample noise is unflagged, and IEEE sections distinguishing fairness measurement, identification, and *mitigation* currently only implement measurement and identification plus static advisory text.
  - **Recommended correction:** Validate record schemas strictly (fail on missing `"score"` when `"selected"` is absent), add small-cohort statistical confidence caveats (`n < 30` per group warning), and document clearly that automated algorithmic mitigation is future work (currently human-in-the-loop guidance only).

---

## 11. Database Audit

### Schema & Relationships (`backend/models/tables.py`, `194c14401466_initial_12_table_schema.py`)
All 12 required tables exist and match the Alembic initial revision (`194c14401466`):
1. `Users` (email unique index)
2. `Candidates` (full_name, email indexed; structured JSON columns)
3. `Resumes` (FKs `candidate_id` CASCADE, `uploaded_by` RESTRICT; `sha256_hash` unique index)
4. `JobDescriptions` (FK `created_by` RESTRICT)
5. `Skills` (`canonical_name` unique index)
6. `CandidateSkills` (FKs CASCADE, `uq_candidate_skill` unique constraint)
7. `CandidateEvidence` (FKs CASCADE to `Candidates`, `Resumes`, `Skills`)
8. `MatchingResults` (FKs CASCADE, composite index `ix_matching_candidate_job`)
9. `CTFSResults` (FKs CASCADE to `Candidates`/`JobDescriptions`, `SET NULL` to `MatchingResults`)
10. `FairnessResults` (FK `SET NULL` to `JobDescriptions`)
11. `SkillGapResults` (FKs CASCADE, composite index)
12. `AuditLogs` (FK `SET NULL` to `Users`, indexes on `user_id`, `action`, `created_at`)

### Issues Found

- **Issue DB-01**
  - **Severity:** Critical
  - **File name:** `backend/models/tables.py` (`lines 143-162`) & `backend/database/migrations/versions/194c14401466_initial_12_table_schema.py` (`lines 129-148`)
  - **Relevant function or component:** `CandidateEvidence` model
  - **Actual problem:** Lacks `job_id` foreign key and composite `(candidate_id, job_id)` indexing, causing multi-job evaluations of the same candidate to clobber prior evidence records (detailed in `EV-01`).
  - **Why it matters:** Referential mismatch between `CTFSResults.se_score` (job-specific) and `CandidateEvidence` rows (overwritten per candidate).
  - **Recommended correction:** Add `job_id` (FK to `JobDescriptions.id`, `ondelete="CASCADE"`) + index via new Alembic revision.

- **Issue DB-02**
  - **Severity:** Medium
  - **File name:** `backend/models/tables.py` (`lines 66-86`) & `backend/api/resumes.py` (`lines 335-340`)
  - **Relevant function or component:** `User.resumes` / `User.jobs` (`ondelete="RESTRICT"`), `Resume` duplicate handling
  - **Actual problem:** `Resumes.sha256_hash` is globally `UNIQUE` across ALL users (`line 75`). If Recruiter A uploads `alice_resume.pdf` and Recruiter B tries to upload the exact same `alice_resume.pdf`, Recruiter B gets `status: "duplicate"` pointing to Recruiter A's `resume_id`/`candidate_id` (and once `BE-01` ownership isolation is fixed, Recruiter B would fail to access or would be blocked from uploading a public/shared candidate!). Also `Users` cannot be deleted once they upload a resume/job (`RESTRICT`) with no deactivate-only UI button on `SettingsPage`.
  - **Why it matters:** Cross-tenant information leakage ("this file hash already exists in another recruiter's account") and broken multi-user uploads of common resumes.
  - **Recommended correction:** Make `UniqueConstraint("uploaded_by", "sha256_hash")` composite per recruiter/tenant rather than globally unique, and expose `is_active` toggle in `SettingsPage` for admins.

---

## 12. Security Audit

### Security Mechanisms Verified
- Passwords hashed with `bcrypt` (`bcrypt.hashpw` + `bcrypt.gensalt()`, never plain text, excluded from `UserResponse`).
- JWT HS256 signed with `SECRET_KEY`, `exp` and `jti` claims (`auth_service.py`).
- Parameterized SQLAlchemy ORM queries prevent SQL injection (`test_security_and_integration.py` verified).
- Upload paths generated via `uuid.uuid4().hex + "_" + safe_name` where `safe_name = Path(filename).name` (`resumes.py:130`), preventing path traversal writes.
- File size limit (`MAX_UPLOAD_SIZE_MB`) and extension whitelist (`.pdf`, `.docx`) enforced (`test_security_and_integration.py` verified).

### Security Vulnerabilities Identified

- **Issue SEC-01**
  - **Severity:** Critical
  - **File name:** `backend/api/auth.py`
  - **Relevant function or component:** `start_demo_session` (`lines 111-144`)
  - **Actual problem:** `POST /api/v1/auth/demo-session` has NO authentication, NO environment gate (`APP_ENV != "production"`), and NO read-only sandbox isolation. Any unauthenticated client can request a valid `recruiter` JWT (`demo.recruiter@trusthire.ai`) and immediately gain full API read/write/delete access—including loading sample packs or deleting real uploaded candidate resumes.
  - **Why it matters:** Complete authentication bypass whenever the API is hosted publicly (including the configured Render production deployment in `render.yaml`).
  - **Recommended correction:** Disable `/auth/demo-session` in `production` (`settings.APP_ENV == "production"` -> 403/disabled) or gate behind `ENABLE_DEMO_MODE=true` using an isolated demo tenant scope.

- **Issue SEC-02**
  - **Severity:** Critical
  - **File name:** `backend/api/resumes.py`, `backend/api/jobs.py`, `backend/api/analysis.py`, `backend/api/reports.py`, `backend/api/fairness.py`
  - **Relevant function or component:** All resource-accessing endpoints
  - **Actual problem:** Zero object-level ownership/tenant authorization checks (`IDOR`, detailed in `BE-01`), exposing all candidate PII (`email`, `phone`, `full_name`, resume text) across accounts.
  - **Why it matters:** Violates GDPR/privacy minimization and access-control boundaries for sensitive HR/PII data.
  - **Recommended correction:** Scope all queries to `current_user.id` (unless `admin`) and verify resource ownership before read/patch/delete/export.

- **Issue SEC-03**
  - **Severity:** High
  - **File name:** `backend/config.py` & `backend/services/auth_service.py`
  - **Relevant function or component:** `Settings.SECRET_KEY` (`config.py:23`), `_REVOKED_JTIS` (`auth_service.py:13`)
  - **Actual problem:**
    1. `Settings.SECRET_KEY` defaults to hardcoded `"trusthire-dev-secret-key-change-in-production-min-32-chars"` with no validation error if `APP_ENV == "production"` starts with the default key.
    2. `_REVOKED_JTIS: set[str]` is stored strictly in Python process memory (`auth_service.py:13`), meaning any server restart or multi-worker deployment invalidates all logouts (previously logged-out tokens become valid again until `exp`).
  - **Why it matters:** Static default key allows forged JWTs if unconfigured; non-persistent revocation breaks logout guarantees in multi-worker production.
  - **Recommended correction:** Raise `RuntimeError` on startup if `APP_ENV == "production"` and `SECRET_KEY` matches default/placeholder values; persist revoked `jti` tokens (with TTL `exp`) in a `RevokedTokens` DB table or Redis.

- **Issue SEC-04**
  - **Severity:** High
  - **File name:** `backend/api/auth.py`
  - **Relevant function or component:** `register_user` (`lines 28-81`), `login_user` (`lines 84-108`), `backend/main.py` (`line 43`)
  - **Actual problem:**
    1. First-admin registration (`existing_admin is None`) has a race window and exposes admin provisioning on a public route before initial setup.
    2. Zero rate-limiting on `/login` and `/register` (enables credential brute-force and user enumeration/spam).
    3. `backend/main.py:43` configures `allow_origin_regex=r"https://.*\.(trycloudflare\.com|vercel\.app|onrender\.com)"` alongside `allow_credentials=True` and `allow_methods=["*"]`—allowing *any* third-party app hosted on `*.vercel.app`, `*.onrender.com`, or `*.trycloudflare.com` to make CORS-permitted cross-origin requests to the API!
  - **Why it matters:** Overly permissive wildcard CORS across public hosting platforms plus brute-force exposure on login.
  - **Recommended correction:** Restrict `allow_origin_regex` in production strictly to the deployed frontend domain (`CORS_ORIGINS`), add login rate-limiting (`slowapi` or custom limiter), and provision the initial admin via CLI (`scripts/init_db.py`) rather than public HTTP `/register`.

- **Issue SEC-05**
  - **Severity:** Medium
  - **File name:** `backend/api/resumes.py` & `backend/nlp/document_loader.py` & `frontend/src/lib/api.ts`
  - **Relevant function or component:** File upload MIME/bytes checks; `localStorage` JWT storage (`api.ts:5`)
  - **Actual problem:** (1) `resumes.py` accepts multipart `UploadFile` and buffers `await file.read()` completely into RAM before checking `max_size_bytes` (`resumes.py:113` / `document_loader.py:55`), allowing multi-file uploads (e.g., `20 x 500 MB` files) to exhaust server memory on a 512 MB Render instance before validation rejects them! Also `document_loader.py` validates extension + parser open rather than explicit `%PDF-` / ZIP (`PK`) magic bytes prior to parsing. (2) Frontend stores bearer JWT in `localStorage` (`api.ts:5`), making it readable by any injected XSS script compared to `HttpOnly` cookies.
  - **Why it matters:** Denial-of-Service memory exhaustion via oversized multipart streams and XSS token exposure risk.
  - **Recommended correction:** Stream uploads with incremental byte-counter abort once `> max_upload_bytes`, validate magic headers before loading full buffers, and consider `HttpOnly` SameSite cookies for production auth.

---

## 13. Testing Report

### Executed Tests (Verified Live in This Audit)

| Suite | Command Executed | Executed | Passed | Failed | Skipped | Duration | Actual Warnings / Notes |
|---|---|---|---|---|---|---|---|
| **Backend (`pytest`)** | `.\backend\.venv\Scripts\python.exe -m pytest tests/ -v` | 16 | **16** | 0 | 0 | 69.79s | 22 warnings (`passlib`/`crypt`/deprecation warnings; all tests use SQLite `tmp_path` fixtures) |
| **Frontend (`vitest`)** | `cd frontend; npm test` (`vitest run`) | 2 | **2** | 0 | 0 | 7.94s | `src/App.test.tsx` only; mocked `fetch` responses |
| **Frontend (`tsc + vite`)** | `cd frontend; npm run build` | Build | **0 errors** | 0 | 0 | 7.26s | `2387` modules transformed; Vite warning: `dist/assets/index-BYtUSEvg.js 887.93 kB` exceeds `500 kB` |

### Backend Test File Breakdown (`tests/`)
- `tests/test_health.py`: 1 test (`test_health_endpoint`)
- `tests/test_auth_and_db.py`: 2 tests (`test_all_12_tables_registered`, `test_register_login_rbac_and_logout` including `/demo-session`)
- `tests/test_resumes_and_jobs.py`: 3 tests (`test_pdf_docx_duplicate_corrupt_empty_and_correction`, `test_scanned_pdf_ocr_processing`, `test_job_description_intelligence_and_editing`)
- `tests/test_matching_evidence_ctfs.py`: 3 tests (`test_matching_engine_methods_and_related_skills`, `test_evidence_verification_provenance_and_unsupported_claim`, `test_ctfs_formula_bounds_and_breakdown`)
- `tests/test_xai_fairness_gaps.py`: 3 tests (`test_fairness_metrics_and_missing_demographics_safeguard`, `test_end_to_end_pipeline_xai_gaps_compare_and_fairness_api`, `test_load_sample_workspace_pack_endpoint`)
- `tests/test_reports_and_evaluation.py`: 2 tests (`test_all_7_report_types_and_3_formats`, `test_experimental_evaluation_lifecycle`)
- `tests/test_security_and_integration.py`: 2 tests (`test_private_endpoints_require_authentication`, `test_oversized_file_and_sqli_and_deletion_cleanup`)

### Critical Testing Gaps (Untested Modules / Cases)
- **Zero Multi-Tenant / Ownership Tests:** No test creates two recruiters to check if Recruiter B can read/delete Recruiter A's resumes or jobs (`BE-01` / `SEC-02` undetected).
- **Zero Cross-Job Re-Evaluation Regression Test:** No test evaluates the same candidate on Job A then Job B and verifies Job A's `CandidateEvidence` (`EV-01` undetected).
- **Zero Frontend Functional UI Tests:** 11 of 12 pages (`ResumesPage`, `JobsPage`, `MatchingPage`, `CandidateProfilesPage`, `EvidencePage`, `CTFSPage`, `ExplainabilityPage`, `FairnessPage`, `SkillGapsPage`, `ReportsPage`, `SettingsPage`) and `CandidateDossierDrawer` / `QuickMatchPlayground` have zero automated Vitest tests.
- **Zero MySQL 8.0 & Alembic Upgrade Tests:** `194c14401466_initial_12_table_schema.py` is never tested against live MySQL 8.0 (`pymysql`) in the test suite.
- **Zero Negative Auth Edge Cases:** Expired JWTs, tampered signatures, inactive user rejection (`is_active=False`), and admin role promotion/demotion persistence have no dedicated tests.
- **Zero Multi-Column / Real-World Resume Layout Tests:** All test PDFs are simple synthetic single-column `fitz.insert_text(...)` or `ImageDraw` fixtures.

---

## 14. Experimental Evaluation Audit

### Dataset Inspection (`datasets/benchmark_dataset.json`, `datasets/latest_evaluation_results.json`)
- **Dataset Name:** `TrustHire-Bench-v1` (synthetic, self-authored benchmark).
- **Size:** **`2` Job Descriptions** (`J1`: ML Engineer, `J2`: Full-Stack TypeScript Engineer), **`8` Synthetic Resumes** (`R1`–`R8`), yielding `16` candidate-job pairs.
- **Graded Relevance Labels:** `{0, 1, 2}` per `(resume, job)`. Notice `J1` has 2×`2` (`R1`, `R2`), 1×`1` (`R3`), and 5×`0` (`R4` keyword-stuffed, `R5`–`R8`); `J2` has 2×`2` (`R5`, `R6`), 1×`1` (`R7`), and 5×`0` (`R1`–`R4`, `R8`).
- **Evidence Annotations:** **`23` claims** total across `R1`–`R8`. Crucially, **18 are `"Strong Evidence"` and 5 are `"No Supporting Evidence Found"`—there are ZERO `"Moderate Evidence"` and ZERO `"Limited Evidence"` ground-truth labels in the entire dataset!**
- **Synthetic Fairness Groups:** Alternating `GroupA` (4 resumes) and `GroupB` (4 resumes).
- **Persisted Results (`datasets/latest_evaluation_results.json`):**
  - Embedding backend recorded: `sentence-transformers/all-MiniLM-L6-v2`, total runtime `22692.55 ms`.
  - Keyword / TF-IDF / Semantic all achieved identical `Precision@5 = 0.6000`, `Recall@5 = 1.0000`, `NDCG@5 = 0.9936`, `F1 = 0.7500`, `avg_processing_ms = 810.97 ms`.
  - Proposed TrustHire AI (CTFS) achieved `Precision@5 = 0.6000`, `Recall@5 = 1.0000`, `NDCG@5 = 1.0000`, `F1 = 0.7500`, `avg_processing_ms = 1366.05 ms`.
  - Evidence classification accuracy reported: `1.0` (`23/23`), coverage ratio `0.7826` (`18/23`).
  - Fairness on `TrustHire-Bench-v1` (`threshold = 60.0`): `Selection Rate = 0.25`, `DPD = 0.0`, `EOD = 0.5` (bias alert triggered; `GroupA TPR = 0.5`, `GroupB TPR = 1.0`).

### Methodological & Scientific Audit Issues

- **Issue EXP-01**
  - **Severity:** Critical (Methodological Timing & Metric Flaw)
  - **File name:** `backend/services/evaluation_service.py`
  - **Relevant function or component:** `run_benchmark_evaluation` (`lines 95-120`)
  - **Actual problem:** The loop executes `evaluate_candidate_job_match` ONCE and records `t_match_ms = (time.perf_counter() - t0) * 1000.0`, then appends that exact `t_match_ms` to ALL THREE baseline timing lists:
    ```python
    method_runs["keyword"]["time_ms"].append(t_match_ms)
    method_runs["tfidf"]["time_ms"].append(t_match_ms)
    method_runs["semantic"]["time_ms"].append(t_match_ms)
    ```
    Consequently, `Keyword-Based Matching`, `TF-IDF Matching`, and `Semantic Matching` all report identical `810.97 ms` average processing time in `datasets/latest_evaluation_results.json` and Table I of `IEEE_RESEARCH_PAPER_ALIGNMENT.md`!
  - **Why it matters:** Keyword matching (`< 1 ms`) and TF-IDF (`~1-5 ms`) do NOT take `810.97 ms`—they are inheriting the `SentenceTransformer` inference cost from the combined call. Reporting identical latency across three different algorithms invalidates Table I's performance comparison for peer review.
  - **Recommended correction:** Implement standalone isolated timing loops for each baseline (`keyword`, `tfidf`, `semantic`, and `proposed_ctfs`) and re-run `scripts/evaluate_experiments.py`.

- **Issue EXP-02**
  - **Severity:** Critical (Flawed Multi-Class Evidence Evaluation)
  - **File name:** `backend/services/evaluation_service.py` & `datasets/benchmark_dataset.json`
  - **Relevant function or component:** `run_benchmark_evaluation` (`lines 156-160`), `evidence_annotations`
  - **Actual problem:** (1) `benchmark_dataset.json` includes zero `"Moderate Evidence"` and zero `"Limited Evidence"` examples (`18 Strong`, `5 None`). (2) `evaluation_service.py:156-159` evaluates predicted accuracy via:
    ```python
    elif expected in ("Strong Evidence", "Moderate Evidence") and predicted in ("Strong Evidence", "Moderate Evidence"):
        evidence_correct += 1
    ```
    This collapses `Strong Evidence` and `Moderate Evidence` into one bucket and ignores confusion matrices across all 4 documented classes.
  - **Why it matters:** Reporting `classification_accuracy = 1.0000 (100%)` implies the 4-class evidence verifier works with 100% accuracy, when in fact only 2 extreme classes exist in the dataset and Strong/Moderate errors cannot even be penalized by the script.
  - **Recommended correction:** Add balanced ground-truth annotations for `Moderate Evidence` and `Limited Evidence` (e.g., certification-only, education-only), evaluate exact class-label matches, and report a 4-class confusion matrix + macro-F1.

- **Issue EXP-03**
  - **Severity:** High
  - **File name:** `backend/services/evaluation_service.py` & `datasets/benchmark_dataset.json`
  - **Relevant function or component:** Sample size, tie-breaking/ranking gain, and uncalibrated weights
  - **Actual problem:** With only 2 jobs (`P@5` denominator = `5`, while each job only has `3` non-zero relevant items out of 8 total resumes!), `Precision@5` is mathematically capped at `3/5 = 0.6000` for any method retrieving all 3 relevant resumes, making `Precision@5`, `Recall@5` (`1.0`), and `F1` (`0.75`) completely indistinguishable across all 4 methods! Only `NDCG@5` changes by `0.0064` (`0.9936` vs `1.0000`) because single synthetic resume `R4` (`skills`-only list) beat `R3` on `J1`. Furthermore, `datasets/benchmark_dataset.json` defines `"split": "benchmark_test_split"` with no training/validation split to calibrate CTFS weights (`0.35, 0.25, 0.20, 0.10, 0.10`).
  - **Why it matters:** `n = 2` jobs and `8` self-constructed resumes cannot support statistical claims of superiority or weight validity in an IEEE venue.
  - **Recommended correction:** Expand evaluation to an external/real-world anonymized benchmark (e.g., >= 50–100 resumes across >= 10 diverse roles), compare against cross-encoder/BM25 baselines, run k-fold sensitivity/ablation studies on CTFS weights, and report paired significance tests (e.g., Wilcoxon / bootstrap CI).

---

## 15. IEEE Research Alignment

Paper title: *"An Evidence-Driven, Explainable and Fair Framework for Resume–Job Matching and Candidate Trust Assessment"*

### What Aligns Honestly in Current Docs (`documentation/IEEE_RESEARCH_PAPER_ALIGNMENT.md`)
- Appropriately avoids "first ever" / overclaimed originality statements (`line 13`) and explicitly states key limitations (`n = 8` synthetic dataset, unvalidated CTFS weights, resume-internal evidence cannot verify external truth).
- Correctly states metrics directly from `datasets/latest_evaluation_results.json` rather than inventing external numbers.
- Enforces `"Resume-Based Evidence Assessment"` and non-rejection ethical framing.

### Misalignments / Gaps Blocking IEEE Submission
1. **CTFS Formula Contradiction (`CTFS-01`):** Section 3 of `IEEE_RESEARCH_PAPER_ALIGNMENT.md` (`lines 19-22`) presents $JF = 0.40 M_{req} + 0.30 S + 0.15 ER + 0.10 T + 0.05 ED$ followed by $\text{CTFS} = 0.35 JF + 0.25 SE + 0.20 ER + 0.10 CO + 0.10 AU$ **without recognizing or disclosing that $ER$ is double-counted** (`effective weight = 0.2525`, not `0.20`). Reviewers checking equations will immediately flag this!
2. **Invalid Latency Comparison in Table I (`EXP-01`):** `IEEE_RESEARCH_PAPER_ALIGNMENT.md:41-44` publishes `810.97 ms` identically for Keyword, TF-IDF, and Semantic matching due to the single-timer bug in `evaluation_service.py`.
3. **Evidence Accuracy Overstatement (`EXP-02`):** Claiming `100.0%` classification accuracy over 23 annotated claims without disclosing that `Moderate Evidence` and `Limited Evidence` had **0 test instances** and that the evaluator treated `Strong` and `Moderate` as interchangeable is a major validity threat.
4. **Statistical Insufficiency (`EXP-03`):** A single 0.0064 NDCG@5 difference on 2 synthetic jobs crafted specifically with one keyword-stuffed profile (`R4`) is anecdotal proof-of-concept evidence rather than rigorous empirical evaluation.
5. **Documentation Outdated Count (`TECHNICAL_DOCUMENTATION.md:129`):** States `15 passed` in Pytest whereas the actual suite has **16 tests** (`16 passed`).
6. **Fairness Evaluation Discrepancy (`latest_evaluation_results.json`):** Note `TrustHire-Bench-v1` itself triggers `EOD = 0.50` bias alert on `GroupA TPR = 0.50` vs `GroupB TPR = 1.00` (correctly explained in `IEEE_RESEARCH_PAPER_ALIGNMENT.md:55`), yet no mitigation experiment is run to demonstrate how a human/algorithmic intervention closes that gap.

---

## 16. Critical Issues Summary Register

| ID | Severity | File(s) | Symbol / Component | Summary of Problem |
|---|---|---|---|---|
| **CRIT-01** | **Critical** | `backend/api/auth.py` | `start_demo_session` | Unauthenticated `POST /auth/demo-session` active in production issues live `recruiter` JWTs |
| **CRIT-02** | **Critical** | `backend/api/{resumes,jobs,analysis,reports,fairness}.py` | All data CRUD/eval/export handlers | Missing object-level ownership/tenant authorization (IDOR on all PII and jobs) |
| **CRIT-03** | **Critical** | `backend/matching/matcher.py`, `backend/scoring/ctfs_engine.py` | `evaluate_candidate_job_match`, `compute_ctfs_score` | Mathematical double-counting of `ER` (`0.35*0.15 + 0.20 = 25.25%` effective weight) |
| **CRIT-04** | **Critical** | `backend/models/tables.py`, `backend/services/analysis_service.py` | `CandidateEvidence`, `run_full_candidate_evaluation`, `load_persisted_evidence_summary` | Missing `job_id` on `CandidateEvidence`; multi-job evaluation overwrites earlier job evidence |
| **CRIT-05** | **Critical** | `backend/services/evaluation_service.py`, `datasets/benchmark_dataset.json`, `documentation/IEEE_RESEARCH_PAPER_ALIGNMENT.md` | `run_benchmark_evaluation` | Identical copied timing across Keyword/TF-IDF/Semantic (`810.97 ms`), 0 Moderate/Limited evidence samples, Strong/Moderate accuracy conflation |
| **HIGH-01** | **High** | `backend/config.py`, `backend/services/auth_service.py`, `backend/api/auth.py` | `SECRET_KEY`, `_REVOKED_JTIS`, `register_user` | Default weak `SECRET_KEY` allowed in prod, in-memory JTI revocation lost on restart, open first-admin registration race & no auth rate limiting |
| **HIGH-02** | **High** | `backend/main.py` | `allow_origin_regex` | Wildcard CORS regex `https://.*\.(trycloudflare\.com|vercel\.app|onrender\.com)` with `allow_credentials=True` |
| **HIGH-03** | **High** | `render.yaml`, `requirements-cloud.txt` | Cloud deploy config | Ephemeral SQLite DB on Render + omitted `sentence-transformers`/`spacy`/`rapidocr-onnxruntime` breaking neural embeddings & scanned OCR in cloud |
| **HIGH-04** | **High** | `backend/nlp/resume_parser.py` | `_estimate_duration_years`, `_parse_internships` | Hardcoded `end_y = 2026` and `"intern"` entries duplicated into both `experience_json` and `internships_json` |
| **HIGH-05** | **High** | `backend/scoring/ctfs_engine.py` | `_compute_consistency_score` | Counts `e.get("job_title")` as a `"dated"` timeline item (`duration` can be completely missing and score `100%`) |
| **MED-01** | **Medium** | `backend/evidence/verifier.py` | `_aliases_for_skill`, `_classify_evidence`, `evaluate_skill_evidence` | Short aliases (`"go"`, `"r"`) lack case/context guards; `overall_se_score` unweighted across JD + extra skills |
| **MED-02** | **Medium** | `backend/matching/matcher.py`, `backend/explainability/explainer.py` | `evaluate_candidate_job_match`, `generate_candidate_explanation` | Single-chunk 256-token truncation on long resumes; arbitrary `75`/`35` missing-data floors; misleading evidence source counts in XAI prose |
| **MED-03** | **Medium** | `frontend/src/pages/ResumesPage.tsx`, `AppShell.tsx`, `CandidateProfilesPage.tsx` | UI forms, search nav, radar overlay | Education/Experience/Projects/Certs hidden & uneditable in UI; global search ignores item IDs; same-name candidate collision in radar |
| **MED-04** | **Medium** | `backend/api/resumes.py`, `backend/models/tables.py`, `backend/api/evaluation.py` | Upload buffering, hash uniqueness, `/evaluation/run` RBAC | Full upload read into RAM before size limit check; global `sha256_hash` uniqueness across tenants; non-admin can run heavy `/evaluation/run` |
| **LOW-01** | **Low** | `frontend/src/pages/ReportsPage.tsx`, `AuthPages.tsx`, `TECHNICAL_DOCUMENTATION.md` | Exports, UI A11y, docs | No per-candidate selector on `ReportsPage`, missing ARIA dialog/button semantics, `887.93 kB` single JS chunk, `TECHNICAL_DOCUMENTATION.md` says `15` vs `16` pytest tests |

---

## 17. Recommended Improvements (Prioritized Action Plan)

### Priority 1 — Immediate Blockers (Security, Math & Data Integrity)
1. **Lock down Demo & Ownership Security:**
   - Gate `POST /api/v1/auth/demo-session` strictly behind `ENABLE_DEMO_MODE` (`false` in production) with a dedicated demo-only user scope.
   - Enforce `uploaded_by == current_user.id` / `created_by == current_user.id` (unless `role == "admin"`) across `resumes.py`, `jobs.py`, `analysis.py`, `reports.py`, and change `Resumes.sha256_hash` uniqueness to `(uploaded_by, sha256_hash)`.
   - Tighten CORS (`allow_origin_regex` only if explicitly configured for trusted preview domains), fail startup if production uses default `SECRET_KEY`, and store revoked JWT `jti`s in DB/Redis.
2. **Fix CTFS Double-Counting (`CTFS-01`):**
   - Remove `0.15 * ER` from `JF` (`matcher.py`) so `JF` strictly evaluates skills/text alignment + education (`e.g. 0.47 M_req + 0.35 S + 0.12 T + 0.06 ED`), leaving `ER` exclusively to its `0.20` pillar in `CTFS`. Update `CTFSResults` and `IEEE_RESEARCH_PAPER_ALIGNMENT.md`.
3. **Add `job_id` to `CandidateEvidence` (`EV-01`):**
   - Add `job_id` FK to `CandidateEvidence`, generate a new Alembic migration, and scope `load_persisted_evidence_summary` by `(candidate_id, job_id)`.

### Priority 2 — Algorithmic, Parser & Cloud Reliability
4. **Fix Parser & Evidence Edge Cases:**
   - Replace hardcoded `2026` with `datetime.now(timezone.utc).year`; deduplicate `"intern"` roles between `experience` and `internships`; apply `extract_skills_from_text` short-alias guards inside `verifier.py`; fix `dated = sum(1 for e in experience if e.get("duration"))` in `ctfs_engine.py`.
5. **Fix Multi-Page Embedding Truncation:** Chunk resumes by section or 200-token windows in `embeddings.py` / `matcher.py` before computing `semantic_similarity`.
6. **Upgrade Cloud Blueprint (`render.yaml`):** Connect a persistent PostgreSQL database instead of ephemeral SQLite and install lightweight ONNX inference for `all-MiniLM-L6-v2` + `rapidocr-onnxruntime` so cloud parity matches local capabilities.

### Priority 3 — Frontend Completeness, Testing & IEEE Rigor
7. **Complete UI Manual Correction & A11y:** Display and allow editing Education, Experience, Internships, Projects, Certifications, and Achievements in `ResumesPage.tsx`; support `?selected=<id>` navigation from `AppShell` search; add route-level code splitting and ARIA dialog attributes.
8. **Expand Automated Test Coverage:** Add multi-tenant isolation tests, cross-job evidence persistence tests, MySQL 8.0 + `alembic upgrade head` CI job, and Vitest interaction tests covering all 12 frontend pages.
9. **Fix Experimental Benchmark for IEEE Submission:** Time Keyword, TF-IDF, Semantic, and Proposed CTFS independently in `evaluation_service.py`; expand `TrustHire-Bench` with `>= 50–100` resumes across `>= 10` roles including balanced `Strong`, `Moderate`, `Limited`, and `No Supporting Evidence Found` labels; perform ablation + CTFS weight calibration with cross-validation and paired statistical tests.

---

## 18. Final Readiness Assessment

| Dimension | Current Readiness | Verdict |
|---|---|---|
| **Local Single-User Interactive Demo** | High | **Ready** — Runs cleanly locally, intuitive UI, transparent explanations, real PDF/DOCX/OCR extraction, working PDF/CSV/XLSX exports, and 16/16 backend + 2/2 frontend tests pass. |
| **Multi-User / Public Cloud Production** | Low | **Not Ready** — Blocked by unauthenticated `/auth/demo-session`, absent multi-tenant IDOR protection on PII, ephemeral SQLite in `render.yaml`, in-memory JTI revocation, and `CandidateEvidence` cross-job overwrites. |
| **IEEE Research Paper Submission** | Medium-Low | **Needs Revision Before Submission** — Ethical guardrails and transparent equations are strong foundations, but double-counted `ER` (`25.25%`), identical copied baseline latencies (`810.97 ms`), binary 23-claim evidence test set, and `n = 8` synthetic benchmark size will cause reviewer rejection unless corrected and expanded. |

---
*Audit report generated cleanly at `c:\Users\smile\Desktop\trusthire\TRUSTHIRE_AI_FINAL_TECHNICAL_AUDIT.md` with zero modifications to existing repository files.*
