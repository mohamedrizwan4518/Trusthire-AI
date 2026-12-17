# TrustHire AI

**Research Title:** *An Evidence-Driven, Explainable and Fair Framework for Resume–Job Matching and Candidate Trust Assessment*

TrustHire AI is an open-source, human-in-the-loop recruitment decision-support platform built with **FastAPI**, **React + TypeScript**, **MySQL**, **Sentence-Transformers**, **spaCy**, and **Scikit-learn**.

> **Decision-Support & Ethics Notice:** TrustHire AI assists human recruiters with transparent, evidence-backed candidate analysis. It never automatically rejects candidates, never infers protected characteristics, and labels all skill checks strictly as **"Resume-Based Evidence Assessment"**.

---

## Project Structure

```text
trusthire/
├── backend/
│   ├── api/             # FastAPI routers & auth dependencies
│   ├── models/          # SQLAlchemy ORM models (12 core tables)
│   ├── schemas/         # Pydantic request/response contracts
│   ├── services/        # Business orchestration & skill gap services
│   ├── database/        # Engine, session, Alembic migrations
│   ├── ai/              # Embedding & local fallback providers
│   ├── nlp/             # PDF/DOCX/OCR extraction, resume & JD parsers
│   ├── matching/        # Keyword, TF-IDF, Semantic & Hybrid matcher
│   ├── evidence/        # Skill Evidence Verification Engine
│   ├── scoring/         # CTFS Scoring Engine (JF, SE, ER, CO, AU)
│   ├── explainability/  # Grounded XAI narrative & factor breakdowns
│   ├── fairness/        # Selection Rate, DPD, EOD & bias evaluation
│   └── reports/         # PDF, CSV, and Excel report generators
├── frontend/            # React + TypeScript + Vite + Tailwind + shadcn/ui
├── tests/               # Backend Pytest unit & integration tests
├── datasets/            # Documented benchmark & evaluation datasets
├── documentation/       # Technical & IEEE research paper documentation
└── scripts/             # DB init, seeding, and evaluation scripts
```

---

## Windows Installation & Setup

### 1. Backend Setup
```powershell
cd c:\Users\smile\Desktop\trusthire
python -m venv backend\.venv
.\backend\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
# Edit .env with your MySQL credentials (default: mysql+pymysql://root:password@localhost:3306/trusthire_ai)
```

### 2. Database Setup (MySQL 8.0)
```sql
CREATE DATABASE IF NOT EXISTS trusthire_ai CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```
```powershell
alembic -c backend\alembic.ini upgrade head
uvicorn backend.main:app --reload --port 8000
```

### 3. Frontend Setup
```powershell
cd c:\Users\smile\Desktop\trusthire\frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

---

## Running Tests

```powershell
# Backend tests
.\backend\.venv\Scripts\python.exe -m pytest tests/ -v

# Frontend tests
cd frontend
npm test
```
