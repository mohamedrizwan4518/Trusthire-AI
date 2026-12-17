<div align="center">

<!-- Animated Header -->
<img src="https://capsule-render.vercel.app/api?type=waving&color=0:070B14,45:0F172A,75:2563EB,100:7C3AED&height=220&section=header&text=TRUSTHIRE%20AI&fontSize=64&fontColor=FAF8F5&animation=fadeIn&fontAlignY=38&desc=Evidence-Driven.%20Explainable.%20Fair%20Recruitment%20Intelligence.&descAlignY=62&descSize=17" width="100%"/>

<br>

<img src="frontend/public/logo.svg" alt="TrustHire AI Logo" width="96" />

<br><br>

<!-- Typing Animation -->
<a href="https://github.com/mohamedrizwan4518/Trusthire-AI">
<img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=20&duration=3000&pause=1000&color=38BDF8&center=true&vCenter=true&width=820&lines=Semantic+Resume-Job+Matching+with+Sentence-Transformers;Resume-Based+Skill+Evidence+Verification+Engine;Transparent+CTFS+Scoring+%26+Weight+Sensitivity+Explorer;Explainable+AI%2C+Fairness+Audits+%26+PDF%2FExcel+Reports" alt="Animated typing introduction"/>
</a>

<br><br>

<!-- Project Badges -->
<img src="https://img.shields.io/badge/Domain-Explainable%20%26%20Fair%20AI-3B82F6?style=for-the-badge&logo=probot&logoColor=white"/>
<img src="https://img.shields.io/badge/Frontend-React%2018%20%2B%20TypeScript-06B6D4?style=for-the-badge&logo=react&logoColor=0B1120"/>
<img src="https://img.shields.io/badge/Backend-FastAPI%20%2B%20SQLAlchemy-009688?style=for-the-badge&logo=fastapi&logoColor=white"/>
<img src="https://img.shields.io/badge/NLP-MiniLM%20%7C%20spaCy%20%7C%20RapidOCR-7C3AED?style=for-the-badge&logo=python&logoColor=white"/>

<br>

<img src="https://img.shields.io/badge/Project-TrustHire%20AI-0B132B?style=flat-square"/>
<img src="https://img.shields.io/badge/Database-MySQL%208.0%20%7C%20SQLite%20%7C%20Alembic-10B981?style=flat-square"/>
<img src="https://img.shields.io/badge/Tests-16%20Pytest%20%2B%202%20Vitest%20Passing-00C853?style=flat-square"/>
<img src="https://img.shields.io/badge/Access-Open--Source%20Local%20AI-38BDF8?style=flat-square"/>

<br><br>

### 🛡️ Evidence-Driven, Explainable and Fair Framework for Resume–Job Matching & Candidate Trust Assessment

*A full-stack human-in-the-loop recruitment decision-support platform combining dense semantic matching, skill evidence provenance, transparent CTFS scoring, grounded explainability, fairness auditing, and multi-format reporting.*

<br>

<a href="#-about-the-project">
<img src="https://img.shields.io/badge/Explore%20the%20Project-2563EB?style=for-the-badge&logo=github&logoColor=white"/>
</a>
<a href="#-getting-started">
<img src="https://img.shields.io/badge/Run%20Locally-7C3AED?style=for-the-badge&logo=python&logoColor=white"/>
</a>

</div>

---

<div align="center">

## ⚡ THE MISSION

### Transparent evidence over blind keywords. Human judgment over black-box scores.

</div>

Traditional applicant tracking systems rely on brittle keyword matching and opaque scores—missing semantically related experience, rewarding keyword-stuffed resumes without supporting evidence, offering zero explanation to recruiters, and ignoring fairness disparities.

**TrustHire AI** unifies **PDF/DOCX/OCR resume parsing (`PyMuPDF`, `python-docx`, `RapidOCR`)**, **requirement-weighted job description intelligence**, **multi-method semantic matching (`all-MiniLM-L6-v2` + TF-IDF + Keyword)**, **section-grounded Skill Evidence Verification**, **Candidate Trust & Fit Score (`CTFS = 0.35JF + 0.25SE + 0.20ER + 0.10CO + 0.10AU`)**, **deterministic Explainable AI**, **Fairness Evaluation (`Selection Rate`, `DPD`, `EOD`)**, and **PDF/CSV/Excel report generation** inside a modern dual-theme SaaS workspace.

> **Decision-Support & Ethics Rule:** TrustHire AI assists human recruiters. It never automatically rejects candidates, never infers protected demographic attributes from resumes, and strictly labels all skill checks as **"Resume-Based Evidence Assessment"**.

---

## 📑 Navigation

| Section | Description |
|:---|:---|
| 🎯 [Project Overview](#-about-the-project) | Core recruitment problems solved & framework pillars |
| ✨ [Key Features](#-key-features) | Matching, evidence, CTFS simulator, XAI, fairness & exports |
| 🏗️ [Architecture](#️-system-architecture) | End-to-end system workflow and 12-table persistence |
| 🖥️ [Screenshots](#️-application-preview) | Live screenshots of the running TrustHire AI application |
| 🧰 [Technology Stack](#-technology-stack) | Frontend, backend, NLP, OCR, and database stack |
| 📂 [Project Structure](#-project-structure) | Clean modular project layout |
| 🚀 [Installation](#-getting-started) | Windows PowerShell, MySQL, and Docker setup |
| 🧪 [Testing & Benchmark](#-testing--benchmark) | Automated tests & reproducible evaluation metrics |
| 🔐 [Security & Ethics](#-security--ethical-ai) | RBAC, PII minimization, and fairness safeguards |
| 📚 [Documentation](#-documentation--research-alignment) | Full technical docs & IEEE alignment |

---

## 🎯 About the Project

### Problems Addressed

1. **Keyword-Only Blindness** — Replaced pure lexical matching with dense semantic embeddings (`all-MiniLM-L6-v2`) and cluster-based related-skill transferability.
2. **Unsubstantiated Skill Claims** — Audited every skill claim against verifiable projects, work experience, internships, certifications, and education rather than bare skills lists.
3. **Opaque Rankings** — Decomposed candidate scores into 5 auditable CTFS pillars with interactive sensitivity simulation and grounded natural-language explanations.
4. **Algorithmic Bias Risks** — Decoupled protected demographic attributes from scoring and added dedicated Selection Rate, Demographic Parity, and Equal Opportunity auditing.
5. **Non-Reproducible Evaluation** — Built `TrustHire-Bench-v1` and a reproducible evaluation runner comparing Keyword, TF-IDF, Semantic, and Proposed CTFS pipelines.

<div align="center">

| 🔎 Semantic & Hybrid Matching | 🛡️ Resume-Based Evidence | 📊 Explainable CTFS & Fairness |
|:---:|:---:|:---:|
| MiniLM embeddings + TF-IDF + Keyword | Cross-checks projects, jobs & certs | `0.35JF + 0.25SE + 0.20ER + 0.10CO + 0.10AU` |
| Mandatory / Preferred / Optional tiers | Strong / Moderate / Limited / None | Live Weight Simulator & DPD / EOD audits |

</div>

---

## ✨ Key Features

<table>
<tr>
<td width="50%" valign="top">

### 📄 Resume & OCR Intelligence

Multi-file **PDF (`PyMuPDF`)** and **DOCX (`python-docx`)** ingestion with automatic **RapidOCR** (`pytesseract` secondary fallback) for scanned PDFs, **SHA-256 deduplication**, confidence scoring, missing-field flags, and inline manual correction.

### 🎯 Weighted JD Intelligence

Extracts role title, department, minimum experience, education requirements, and categorizes skills into **Mandatory**, **Preferred**, and **Optional** tiers with quick templates and manual overrides.

### 🧠 Hybrid Semantic Matching

Compares **Keyword**, **Requirement-Weighted TF-IDF**, **Sentence-Transformer Semantic**, and **Composite Job Fit (`JF`)** scores—explicitly surfacing related transferable skills without disguising them as exact matches.

### 🛡️ Skill Evidence Verification

Audits claimed and required skills across **work experience, projects, internships, certifications, and education**, classifying each into `Strong`, `Moderate`, `Limited`, or `No Supporting Evidence Found` under **"Resume-Based Evidence Assessment"**.

</td>
<td width="50%" valign="top">

### 📊 CTFS & Weight Sensitivity Lab

Computes **CTFS = 0.35JF + 0.25SE + 0.20ER + 0.10CO + 0.10AU** with 5-pillar Radar visualizations and an interactive **What-If Weight Sensitivity Explorer** (research simulation mode).

### ✨ 360° Dossier & Live Quick-Match

Open any candidate's **360° Slide-Over Dossier** for Radar charts, Evidence snippets, XAI factor bars, and Skill Gaps—or test any pasted resume + JD instantaneously inside the **Live AI Quick-Match Playground**.

### ⚖️ Fairness & Skill Gap Analysis

Evaluates **Selection Rate, Demographic Parity Difference (DPD), and Equal Opportunity Difference (EOD)** on consented/synthetic cohorts (displaying `"Fairness evaluation not available for this dataset"` when demographics are absent), alongside non-disqualifying skill-gap roadmaps.

### 📑 PDF, CSV & Excel Reporting

Exports all **7 analytical report types** (Candidate Analysis, Resume Extraction, Job Matching, CTFS, Evidence Assessment, Fairness, Skill Gap) in **PDF (with embedded Matplotlib charts)**, **CSV**, and **XLSX**.

</td>
</tr>
</table>

---

## 🏗️ System Architecture

```mermaid
flowchart TB
    A["👤 Recruiter Browser (React 18 + TypeScript + Tailwind + Recharts)"] --> B["⚡ FastAPI REST Gateway & JWT/RBAC (:8000)"]

    B --> C["📄 Document & OCR Engine (PyMuPDF + python-docx + RapidOCR)"]
    C --> D["🧩 NLP Parsers & Skill Taxonomy (spaCy + PhraseMatcher)"]

    D --> E["🔎 Semantic Matching (all-MiniLM-L6-v2 + TF-IDF + Keyword)"]
    D --> F["🛡️ Skill Evidence Verifier (Projects / Work / Certs / Edu)"]

    E --> G["📊 CTFS Engine (0.35JF + 0.25SE + 0.20ER + 0.10CO + 0.10AU)"]
    F --> G

    G --> H["✨ Deterministic XAI & Skill Gap Advisor"]
    G --> I["⚖️ Fairness Evaluator (SR, DPD, EOD)"]
    B --> J["📑 Report Exporter (PDF Charts, CSV, XLSX)"]
    B --> K["🗄️ MySQL 8.0 / SQLite + Alembic (12 Core Tables)"]

    style A fill:#0B1120,stroke:#38BDF8,color:#FFFFFF
    style B fill:#1E3A8A,stroke:#60A5FA,color:#FFFFFF
    style C fill:#164E63,stroke:#22D3EE,color:#FFFFFF
    style D fill:#312E81,stroke:#A78BFA,color:#FFFFFF
    style E fill:#064E3B,stroke:#34D399,color:#FFFFFF
    style F fill:#065F46,stroke:#6EE7B7,color:#FFFFFF
    style G fill:#4C1D95,stroke:#C4B5FD,color:#FFFFFF
    style H fill:#1D4ED8,stroke:#93C5FD,color:#FFFFFF
    style I fill:#831843,stroke:#F472B6,color:#FFFFFF
    style J fill:#78350F,stroke:#FBBF24,color:#FFFFFF
    style K fill:#1E293B,stroke:#94A3B8,color:#FFFFFF
```

---

## 🖥️ Application Preview

<div align="center">

### 🔐 Clean Authentication & 1-Click Demo Workspace

<img src="docs/screenshots/01-login-screen.png" alt="TrustHire AI Login Screen" width="95%"/>

*Minimalist dark-navy & light-theme authentication portal with Sign In / Create Account tabs, password visibility toggle, and 1-click Demo Workspace launcher.*

<br>

### 🏠 Recruitment Intelligence Overview Command Center

<img src="docs/screenshots/02-overview-dashboard.png" alt="TrustHire AI Overview Dashboard" width="95%"/>

*Guided 4-step workflow bar, gradient KPI scorecards, CTFS vs Job Fit vs Evidence comparison chart, CTFS Tier Spread donut chart, and Candidate Spotlight.*

<br>

### 🎯 Candidate Matching & Ranking Console

<img src="docs/screenshots/03-candidate-matching.png" alt="TrustHire AI Candidate Matching" width="95%"/>

*Multi-signal ranking cards with circular CTFS gauges, category-colored skill badges, sort/status filters, human review controls, and 360° quick inspection.*

<br>

### 🔍 360° Candidate Quick-Inspect Slide-Over Drawer

<img src="docs/screenshots/04-candidate-360-drawer.png" alt="TrustHire AI 360 Candidate Dossier Drawer" width="95%"/>

*Unified slide-over dossier showing CTFS 5-Pillar Radar, Evidence provenance snippets, grounded XAI narratives, Skill Gaps, and direct PDF export.*

<br>

### 📊 CTFS Analysis & Interactive Weight Sensitivity Explorer

<img src="docs/screenshots/05-ctfs-simulator.png" alt="TrustHire AI CTFS Analysis and Weight Simulator" width="95%"/>

*Interactive 5-pillar Radar & Component Bar charts paired with live research-mode sliders for JF, SE, ER, CO, and AU weights.*

<br>

### 🛡️ Skill Evidence Verification (`Resume-Based Evidence Assessment`)

<img src="docs/screenshots/06-evidence-verification.png" alt="TrustHire AI Evidence Verification" width="95%"/>

*Verifies skill claims against documented work experience, projects, internships, certifications, and education with supporting resume snippets.*

<br>

### ⚖️ Fairness & Bias Evaluation

<img src="docs/screenshots/07-fairness-evaluation.png" alt="TrustHire AI Fairness Evaluation" width="95%"/>

*Computes Selection Rate, Demographic Parity Difference, and Equal Opportunity Difference with transparent bias alerts and mitigation recommendations.*

<br>

### 📑 Reports & Reproducible IEEE Benchmark

<img src="docs/screenshots/08-reports-and-benchmark.png" alt="TrustHire AI Reports and Benchmark" width="95%"/>

*One-click PDF, CSV, and Excel exports across 7 report types plus live execution of the reproducible `TrustHire-Bench-v1` benchmark.*

</div>

---

## 🧰 Technology Stack

<div align="center">

| Layer | Technologies |
|:---|:---|
| **Frontend** | ![React](https://img.shields.io/badge/React%2018-20232A?style=flat-square&logo=react&logoColor=61DAFB) ![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?style=flat-square&logo=typescript&logoColor=white) ![Vite](https://img.shields.io/badge/Vite-646CFF?style=flat-square&logo=vite&logoColor=white) ![Tailwind CSS](https://img.shields.io/badge/Tailwind%20CSS-06B6D4?style=flat-square&logo=tailwindcss&logoColor=white) Recharts, Framer Motion, Lucide Icons |
| **Backend** | ![Python](https://img.shields.io/badge/Python%203.12-3776AB?style=flat-square&logo=python&logoColor=white) ![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white) Pydantic v2, SQLAlchemy 2.0, Alembic, PyJWT, bcrypt |
| **AI / NLP / OCR** | `sentence-transformers` (`all-MiniLM-L6-v2` + local TF-IDF/n-gram fallback), `scikit-learn`, `spaCy`, `PyMuPDF`, `python-docx`, `rapidocr-onnxruntime`, `pytesseract` |
| **Database & Reports** | MySQL 8.0 (`pymysql`), SQLite (dev/test), ReportLab PDF, OpenPyXL Excel, Matplotlib |
| **Testing & DevOps** | Pytest, HTTPX, Vitest, React Testing Library, Docker & Docker Compose |

</div>

---

## 📂 Project Structure

```text
Trusthire-AI/
├── backend/
│   ├── ai/                  # Sentence-Transformers + deterministic offline fallback
│   ├── api/                 # Auth, Resumes, Jobs, Analysis, Fairness, Reports, Evaluation
│   ├── database/            # SQLAlchemy engine, session & Alembic migrations
│   ├── evidence/            # Skill Evidence Verification Engine
│   ├── explainability/      # Grounded XAI narrative & factor attribution
│   ├── fairness/            # Selection Rate, DPD, EOD & bias alert evaluator
│   ├── matching/            # Keyword, TF-IDF, Semantic & Hybrid Job Fit matcher
│   ├── models/              # 12 normalized ORM tables
│   ├── nlp/                 # PyMuPDF, DOCX, RapidOCR, Resume & JD parsers, Skill taxonomy
│   ├── reports/             # PDF (with Matplotlib charts), CSV & Excel exporters
│   ├── schemas/             # Pydantic validation contracts
│   ├── scoring/             # CTFS scoring engine (JF, SE, ER, CO, AU)
│   ├── services/            # Orchestration, Auth, AuditLogs, Skill Gap & Benchmark services
│   └── main.py              # FastAPI application entry point
├── frontend/
│   ├── public/logo.svg      # TrustHire AI SVG emblem
│   └── src/
│       ├── components/      # BrandLogo, CandidateDossierDrawer, QuickMatchPlayground, AppShell
│       ├── context/         # AuthContext & ThemeContext (Dark Navy / Light)
│       ├── hooks/           # Shared dossier selector hook
│       ├── pages/           # 12 dashboard routes + Auth pages
│       └── types/           # TypeScript API contracts
├── datasets/                # TrustHire-Bench-v1 annotated dataset & real benchmark output
├── documentation/           # 17-section Technical Documentation & IEEE Alignment
├── docs/screenshots/        # Live application screenshots
├── scripts/                 # init_db.py & evaluate_experiments.py
├── tests/                   # 16 automated Pytest unit & integration tests
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── README.md
```

---

## 🚀 Getting Started

### Prerequisites

- **Python 3.12+**
- **Node.js 20+** and **npm**
- **Git**
- *(Optional)* **MySQL 8.0** or **Docker Desktop**

### Step 1 — Clone the Repository

```bash
git clone https://github.com/mohamedrizwan4518/Trusthire-AI.git
cd Trusthire-AI
```

### Step 2 — Backend Setup (Windows PowerShell)

```powershell
python -m venv backend\.venv
.\backend\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
# By default you can set DATABASE_URL="sqlite:///./storage/trusthire_dev.db" for instant start,
# or point to MySQL 8.0: mysql+pymysql://root:YOUR_PASSWORD@localhost:3306/trusthire_ai
python scripts/init_db.py
uvicorn backend.main:app --reload --port 8000
```

### Step 3 — Frontend Setup (New Terminal)

```powershell
cd frontend
npm install
npm run dev
```

Open **`http://localhost:5173`** in your browser and click **Launch Interactive Demo Workspace** to try everything immediately.

*(Or start the full containerized stack with `docker compose up --build`.)*

---

## 🧪 Testing & Benchmark

```powershell
# Backend Pytest suite (16/16 passing)
.\backend\.venv\Scripts\python.exe -m pytest tests/ -v

# Frontend TypeScript build + Vitest suite (2/2 passing)
cd frontend
npm run build
npm test

# Reproducible IEEE Benchmark on TrustHire-Bench-v1
.\backend\.venv\Scripts\python.exe scripts/evaluate_experiments.py
```

Observed results on `TrustHire-Bench-v1` (`sentence-transformers/all-MiniLM-L6-v2`):
- **Proposed TrustHire AI (CTFS):** `NDCG@5 = 1.0000` (vs `0.9936` for Keyword / TF-IDF / Semantic alone), `Precision@5 = 0.6000`, `Recall@5 = 1.0000`, `F1 = 0.7500`.
- **Evidence Classification (23 annotated claims):** `100.0%` classification accuracy, `78.26%` evidence coverage ratio.

---

## 🔐 Security & Ethical AI

- **Decision-Support Only:** Candidates are never automatically rejected; human reviewers control `Shortlist for Interview`, `Hold for Review`, and `Pending Review` states.
- **No Unfounded Inference:** Never infers protected demographics from names, addresses, or photos, and never infers fraud/dishonesty from writing style.
- **Fairness Safeguard:** Displays `"Fairness evaluation not available for this dataset"` whenever verified cohort demographic labels are absent.
- **Secure Storage & Auth:** `bcrypt` password hashing, JWT Bearer auth with logout JTI revocation, role-based access control (`recruiter` / `admin`), upload MIME/size limits, and audit logging.

---

## 📚 Documentation & Research Alignment

- [Technical Documentation (17 Sections)](./documentation/TECHNICAL_DOCUMENTATION.md)
- [IEEE Research Paper Alignment](./documentation/IEEE_RESEARCH_PAPER_ALIGNMENT.md)
- [Development Status Tracker](./DEVELOPMENT_STATUS.md)
- [Benchmark Dataset Documentation](./datasets/README.md)

<div align="center">

### 🛡️ TRUSTHIRE AI

**Evidence-Driven. Explainable. Fair Recruitment Intelligence.**

<br>

<a href="https://github.com/mohamedrizwan4518/Trusthire-AI">
<img src="https://img.shields.io/badge/Explore%20Source%20Code-GitHub-181717?style=for-the-badge&logo=github&logoColor=white"/>
</a>

<br><br>

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:7C3AED,35:2563EB,70:0F172A,100:070B14&height=120&section=footer" width="100%"/>

</div>
