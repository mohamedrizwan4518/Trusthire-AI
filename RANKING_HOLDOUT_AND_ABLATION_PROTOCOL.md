# TRUSTHIRE AI — STAGE 2 PROTOCOL: UNSEEN MULTI-DOMAIN RANKING HOLDOUT & CONTROLLED CTFS ABLATION EXPERIMENTS

**Protocol Version:** `1.1` *(Updated With Safeguards 1–5 Prior to Dataset Creation & Execution)*  
**Date:** 2026-12-19  
**Branch:** `critical-audit-remediation`  
**Status:** Safeguards Documented — Ready for Dataset Creation & Script Execution  
**Primary Grounding References:** [IEEE_RESEARCH_PAPER_ALIGNMENT.md](file:///c:/Users/smile/Desktop/trusthire/documentation/IEEE_RESEARCH_PAPER_ALIGNMENT.md), [IEEE_RESEARCH_QUALITY_AUDIT.md](file:///c:/Users/smile/Desktop/trusthire/IEEE_RESEARCH_QUALITY_AUDIT.md), [CTFS_COMPONENT_IMPROVEMENT_REPORT.md](file:///c:/Users/smile/Desktop/trusthire/CTFS_COMPONENT_IMPROVEMENT_REPORT.md), [FINAL_CTFS_REVIEW_REPORT.md](file:///c:/Users/smile/Desktop/trusthire/FINAL_CTFS_REVIEW_REPORT.md), [FINAL_PARSER_CORRECTION_REPORT.md](file:///c:/Users/smile/Desktop/trusthire/FINAL_PARSER_CORRECTION_REPORT.md)

---

## 1. Objective & Dataset Integrity Safeguards

Stage 1 validation demonstrated four-class evidence classification on an unseen 73-claim synthetic holdout (`TrustHire-Evidence-Holdout-v1`, `95.89%` accuracy), whereas candidate ranking (`TrustHire-Bench-v1.1`, `n=10` resumes, `2` jobs) has not yet been tested on an unseen multi-domain holdout or analyzed through controlled CTFS component ablations.

### Dataset & Experimental Integrity Rules *(Safeguard 5)*
1. **Strict Isolation of Existing Cohorts:** `datasets/benchmark_dataset.json` (`TrustHire-Bench-v1.1`), `datasets/evidence_holdout_dataset.json` (`TrustHire-Evidence-Holdout-v1`), `datasets/latest_evaluation_results.json`, and all historical reports (`EXPERIMENTAL_BENCHMARK_REPORT.md`, etc.) remain **completely untouched**.
2. **Pre-Execution Label Freezing & SHA-256 Locking:** All `300` relevance labels inside `datasets/ranking_holdout_dataset.json` are authored and frozen **before** executing any matching, evidence, or CTFS model code. The evaluation script logs and verifies the frozen `dataset_sha256` checksum of `datasets/ranking_holdout_dataset.json`.
3. **Zero Holdout Weight Tuning:** Production scoring constants (`CTFS = 0.35 JF + 0.25 SE + 0.20 ER + 0.10 CO + 0.10 AU`; `JF = 0.55 M_req + 0.29 S + 0.10 T + 0.06 ED`; `M_req` weights `0.78 / 0.17 / 0.05`; `SE` tier weights `0.75 / 0.20 / 0.05`; evidence thresholds; `resume_parser.py` and `jd_parser.py` rules) remain **100% unchanged** and must **never** be tuned against this holdout.
4. **Synthetic Provenance Disclosure:** `TrustHire-Rank-Holdout-v1` is **explicitly synthetic and author-constructed**; results validate architectural consistency and defect resolution only and must **never** be claimed as real-world recruitment generalization.

---

## 2. Part A — Unseen Multi-Domain Synthetic Ranking Holdout (`TrustHire-Rank-Holdout-v1`)

### 2.1 Scale & Target Artifact
- **Dataset Name:** `TrustHire-Rank-Holdout-v1`
- **Target Path:** `datasets/ranking_holdout_dataset.json`
- **Size:** **`50` synthetic resumes (`RH01–RH50`) × `6` job descriptions (`JH1–JH6`) = `300` candidate–job pairs** across **`6` technical domains** covered by [skill_taxonomy.py](file:///c:/Users/smile/Desktop/trusthire/backend/nlp/skill_taxonomy.py).
- **Disjointness:** Zero resume text or job text is copied from `TrustHire-Bench-v1.1` (`R1–R10`, `J1–J2`) or `TrustHire-Evidence-Holdout-v1` (`H1–H10`).

### 2.2 Job Description Specification (`6` Technical Domains & Varied Experience Thresholds)

| Job ID | Domain | Role Title | Min Exp ($Y_{\min}$) | Mandatory Skills | Preferred Skills | Optional Skills |
|---|---|---|---:|---|---|---|
| **`JH1`** | Applied ML & NLP | Applied NLP & ML Engineer | `2.0` yr | `Python`, `PyTorch`, `Scikit-learn`, `Natural Language Processing` | `Hugging Face`, `FastAPI`, `Docker` | `MLflow` |
| **`JH2`** | Full-Stack TypeScript | Full-Stack TypeScript Developer | `2.0` yr | `TypeScript`, `React`, `Node.js`, `PostgreSQL` | `Next.js`, `Tailwind CSS`, `Docker` | `Agile` |
| **`JH3`** | Cloud & DevOps | Cloud Infrastructure & DevOps Engineer | `3.0` yr | `AWS`, `Kubernetes`, `Docker`, `Terraform`, `CI/CD` | `Linux`, `Jenkins`, `Bash` | `DevOps` |
| **`JH4`** | Data Engineering | Junior Data Pipeline Engineer *(Entry-Level)* | `0.0` yr | `Python`, `SQL`, `Apache Spark`, `PostgreSQL` | `Apache Kafka`, `AWS`, `Docker` | `Data Engineering` |
| **`JH5`** | Backend Microservices | Java & Microservices Backend Engineer | `2.0` yr | `Java`, `Spring Boot`, `Microservices`, `REST API`, `PostgreSQL` | `Redis`, `Docker`, `Go` | `CI/CD` |
| **`JH6`** | Data Science & BI | Applied Data Analyst & BI Scientist | `1.0` yr | `SQL`, `Pandas`, `NumPy`, `Scikit-learn`, `Power BI` | `Python`, `MySQL`, `Tableau` | `Communication` |

### 2.3 Resume Stratification (`50` Resumes Total)

#### Per-Domain Resumes (`8` Archetypes × `6` Domains = `48` Domain-Anchored Profiles)
| Archetype Code *(per domain $d$)* | Count | Work Exp (`yrs`) | Profile Structure & Intended Research Test Role |
|---|---:|---:|---|
| **`S1_ExperiencedRich`** | 6 (`1`/dom) | `3–6` yr FT | Full-time domain experience + applied projects + certifications + degree (`2017–2020`). |
| **`S2_ExperiencedConcise`** | 6 (`1`/dom) | `2–4` yr FT | Full-time domain experience (`2` concise bullets/role), zero extra projects/certs. Tests robustness against verbosity bias in `AU` / `SE`. |
| **`G1_StrongGrad_InternProj`** | 6 (`1`/dom) | `0.0` yr FT | Fresh graduate (`B.Tech 2021–2025`), dated `Internships` + `1–2` domain projects + `1` cert. Tests education-date isolation & practical equivalency. |
| **`G2_Grad_ProjectsOnly`** | 6 (`1`/dom) | `0.0` yr FT | Fresh graduate (`2021–2025` degree), `2` applied domain projects, zero internships/employment. |
| **`M1_MidPartial`** | 6 (`1`/dom) | `2–3` yr FT | Employment substantiating `50–75%` of mandatory skills (missing 1–2 mandatory skills, plus related cluster skills). |
| **`C1_CareerChanger`** | 6 (`1`/dom) | `3–4` yr FT | Full-time work in another domain + `1–2` transition projects + `1` cert substantiating `>= 75%` mandatory target skills. |
| **`K1_KeywordStuffed`** | 6 (`1`/dom) | `0.0` yr FT | Lists `100%` of target mandatory/preferred skills strictly in `Skills` + `Education` (zero projects/internships/work). Must **not** reach Top-5. |
| **`W1_CourseworkOnly`** | 6 (`1`/dom) | `0.0` yr FT | `Skills` list + university `Coursework:` (`2022–2026`), zero hands-on projects/internships/work. |

#### Cross-Domain Non-Technical Controls (`2` Profiles $\rightarrow$ `48 + 2 = 50` Resumes)
- **`X1_OpsDirector`:** `6` yrs Senior Operations & Supply-Chain Director (zero software engineering skills).
- **`X2_FinanceLead`:** `5` yrs Corporate Audit & Financial Controller (zero software engineering skills).
- Plus, for each target job `JH_d`, the ~`40` profiles authored for the other `5` domains (`24` of which have `2–6` yrs full-time experience in unrelated engineering domains) act as natural cross-domain negative controls.

---

## 3. Ground-Truth Annotation Rubric & Blinding Safeguard *(Safeguard 1)*

### 3.1 Blind Assignment Procedure
- All `300` relevance grades $y_{r, j} \in \{0, 1, 2\}$ are assigned strictly from observable resume sections (`Experience`, `Internships`, `Projects`, `Certifications`) and each job description's listed `Mandatory` / `Preferred` skills and $Y_{\min}$.
- **No model output (`CTFS`, `JF`, `SE`, `ER`, `CO`, `AU`, or baseline scores) is ever queried, inspected, or used during label assignment.**
- Ground truth and dataset metadata (including the explicit annotation rubric and dataset SHA-256) are stored inside `datasets/ranking_holdout_dataset.json` and frozen prior to model execution.
- **Authorship Disclosure:** Relevance judgments are **author-constructed synthetic judgments** following the deterministic rubric below—they are **not** independent real-world recruiter annotations.

### 3.2 Explicit Grade Definitions (`0`, `1`, `2`)

| Grade | Binary Relevant | Exact Observable Qualification Definition |
|---|---|---|
| **`2`** *(Highly Relevant)* | `1` | Substantiates **$\ge 75\%$ of the job's `Mandatory` skills** inside practical sections (`Experience`, `Internships`, `Projects`, or `Certifications`—never bare `Skills` lists or `Coursework`), **AND** meets work-depth criteria: either non-internship domain work experience $\ge \max(0.5,\; 0.75\,Y_{\min})$ yrs for $Y_{\min} > 0$, OR (for the entry-level `0.0`-yr role `JH4`) verified practical execution via `Experience` or `Internships` + `Projects`. |
| **`1`** *(Moderately / Viably Relevant)* | `1` | Does not qualify for grade `2`, **AND** satisfies either: **(i)** career-entry/transition readiness (`0`–`1` yr formal domain work with **$\ge 75\%$ of `Mandatory` skills** substantiated in `Internships`, `Projects`, and/or `Certifications`), **OR (ii)** partial domain alignment (substantiates **$\ge 50\%$ of `Mandatory` skills** directly or via documented domain cluster equivalents inside practical sections plus $\ge 1$ `Preferred` skill). |
| **`0`** *(Irrelevant / Unsubstantiated)* | `0` | Substantiates **$< 50\%$ of `Mandatory` skills** in practical sections (includes bare `Skills`-list keyword stuffing `K1`, `Coursework`-only profiles `W1`, out-of-domain resumes from other technical roles lacking target mandatory overlap, and non-technical controls `X1`/`X2`). |

---

## 4. Part B — Controlled Baseline & Component Ablation Experiments *(Safeguard 2)*

All `9` scoring configurations operate on the exact same `300` pairs using **unmodified production scoring code** (`matcher.py`, `verifier.py`, `ctfs_engine.py`).

### 4.1 Baseline Configurations (`B1`–`B5`)
- **`B1` (Unweighted Keyword):** Exact canonical JD skill overlap (`Mandatory + Preferred + Optional`).
- **`B2` (Requirement-Weighted Keyword):** Exact canonical skill overlap weighted by `w_m = 0.78, w_p = 0.17, w_o = 0.05` (no embeddings, no evidence filter).
- **`B3` (Requirement-Weighted TF-IDF):** `_compute_tfidf_weighted_score()` (`3x` mandatory, `2x` preferred, bigram cosine).
- **`B4` (Dense Semantic):** `_score_semantic_baseline()` (`all-MiniLM-L6-v2` resume-to-JD cosine $\times 100$).
- **`B5` (Requirement-Weighted Semantic):** `0.55 * req_skill_score + 0.45 * semantic_score` (isolates tier+embedding matching without `SE`, `ER`, `CO`, or `AU`).

### 4.2 Controlled CTFS Ablation Sequence (`A`–`D`, All Strictly Bounded `[0, 100]`)
To make every ablation score directly comparable on a `0–100` scale without altering the underlying production CTFS weights ($w_{JF}=0.35, w_{SE}=0.25, w_{ER}=0.20, w_{CO}=0.10, w_{AU}=0.10$), active subsets are normalized by the sum of their active CTFS weights:

| Ablation | Active Pillars | Exact Formula (`[0, 100]` Scale) | Sum of Active Weights | Isolates |
|---|---|---|---:|---|
| **`Ablation A`** | `JF` only | $S_A = \frac{0.35\,JF}{0.35} = JF$ | `0.35` | Structured requirement + semantic + TF-IDF + education matching alone |
| **`Ablation B`** | `JF + SE` | $S_B = \frac{0.35\,JF + 0.25\,SE}{0.60}$ | `0.60` | Incremental anti-keyword-stuffing & domain-evidence impact of `SE` |
| **`Ablation C`** | `JF + SE + ER` | $S_C = \frac{0.35\,JF + 0.25\,SE + 0.20\,ER}{0.80}$ | `0.80` | Incremental effect of domain-gated `ER` (`Experience + Internships + Projects`) |
| **`Ablation D`** | Full `CTFS` | $S_D = 0.35\,JF + 0.25\,SE + 0.20\,ER + 0.10\,CO + 0.10\,AU$ | `1.00` | Unchanged production CTFS; tests marginal impact of `CO` and `AU` |

*(Because dividing by a positive constant is strictly monotonic, $S_A, S_B, S_C$ preserve identical within-job rank order to unnormalized partial sums while keeping all score magnitudes in `[0.0, 100.0]`.)*

---

## 5. Part C — Mathematical Ranking Metrics & Repeated Timing Protocol *(Safeguards 3 & 4)*

### 5.1 Deterministic Ranking & Effectiveness Metrics (`k = 5`)
For a job $j$ with ground-truth grades $y_{r,j} \in \{0, 1, 2\}$, relevant candidate set $\mathcal{R}_j = \{r : y_{r,j} \ge 1\}$, and top-$5$ candidates $(r_1, \dots, r_5)$ sorted deterministically by key **`(-score, resume_id)`** (ties broken strictly ascending by `resume_id`):

- **`Precision@5`:**
  $$\text{Precision@5}(j) = \frac{1}{5} \sum_{i=1}^{5} \mathbb{I}(y_{r_i, j} \ge 1)$$
- **`Recall@5`:**
  $$\text{Recall@5}(j) = \frac{1}{|\mathcal{R}_j|} \sum_{i=1}^{5} \mathbb{I}(y_{r_i, j} \ge 1)$$
  **Theoretical Ceiling Note (`|R_j| = 6`):** When a job has $6$ relevant candidates in the pool (`S1, S2, G1, G2, M1, C1`), even a perfect Top-5 ranking retrieves at most $5$ of $6$, capping maximum attainable recall at:
  $$\max\big(\text{Recall@5}\big) = \frac{\min(5, |\mathcal{R}_j|)}{|\mathcal{R}_j|} = \frac{5}{6} \approx \mathbf{0.8333}$$
  Both raw `Recall@5` and exact $|\mathcal{R}_j|$ per job (plus auxiliary `Recall@10` if helpful) are reported so `0.8333` is never misinterpreted as retrieval failure.
- **`F1@5`:**
  $$\text{F1@5}(j) = \frac{2 \cdot \text{Precision@5}(j) \cdot \text{Recall@5}(j)}{\text{Precision@5}(j) + \text{Recall@5}(j)} \quad (\text{or } 0 \text{ if denominator is } 0)$$
- **`NDCG@5`:**
  $$\text{DCG@5}(j) = \sum_{i=1}^{5} \frac{2^{y_{r_i,j}} - 1}{\log_2(i + 1)}, \qquad \text{IDCG@5}(j) = \sum_{i=1}^{5} \frac{2^{y^*_i} - 1}{\log_2(i + 1)}, \qquad \text{NDCG@5}(j) = \frac{\text{DCG@5}(j)}{\text{IDCG@5}(j)}$$
  where $(y^*_1, \dots, y^*_5)$ are the top-5 grades of job $j$ sorted descending.

All primary metrics are reported **per job (`JH1–JH6`)** and **macro-averaged across all `6` jobs**, plus auxiliary diagnostics (*Top-5 Keyword-Stuffed Intrusion Rate* and *Qualified Graduate vs. Unrelated-Senior Separation Rate*).

### 5.2 Latency & Environment Capture Protocol *(Safeguard 4)*
1. **Model Loading Separation:** Measure and log **one-time embedding model loading time (`model_load_ms`)** *before* timing begins (calling `get_embedding_model()` + `1` untimed 5-pair warmup pass so disk load and PyTorch initialization never contaminate per-pair inference latency).
2. **Repeated Runs ($N = 5$ Trials):** Execute **`N = 5` complete passes** over all `300` pairs under consistent single-process conditions, recording per-pair inference latency (`ms/pair`) cleanly for each method (`B1–B5`, `Ablation A–D`).
3. **Latency Statistics Reported:**
   - Across all `N × 300 = 1,500` pair measurements per method: **Mean (`ms/pair`)**, **Sample Standard Deviation (`std ms`)**, **Minimum (`min ms`)**, and **Maximum (`max ms`)**.
   - Also report per-trial (`300`-pair) total runtime mean ± std (`ms`).
4. **Hardware & Runtime Metadata Logged Dynamically:** Automatically capture and store exact **CPU model/arch, logical core count, total system RAM (GB), OS version, GPU/CUDA availability (`torch.cuda.is_available()` + device name if any), Python version, PyTorch/Sentence-Transformers versions, and active embedding model name** inside `datasets/ranking_holdout_results.json`.

---

## 6. Threats to Validity

1. **Author-Constructed Synthetic Bias:** Resumes and relevance judgments share synthetic authoring conventions (`Skills`, `Experience`, `Internships`, `Projects`, `Education`) rather than noisy multi-column human PDFs or multi-annotator recruiter labels.
2. **Cross-Domain Skill Sharing:** Infrastructure tools (`Python`, `Docker`, `PostgreSQL`, `AWS`, `CI/CD`) legitimately span multiple technical domains (`JH1–JH5`), which may yield non-zero partial skill scores across adjacent engineering roles.
3. **Top-5 Recall Ceiling Under `|R_j| > 5`:** When `|\mathcal{R}_j| = 6`, `Recall@5 <= 5/6 = 0.8333` mathematically; reporting `|\mathcal{R}_j|` alongside `Recall@5` and `NDCG@5` avoids misleading metric comparisons.
4. **OS / Thermal Variance Across `1,500` Inference Loops:** Background OS scheduling or CPU thermal throttling can affect `max ms` outliers; reporting both `std` and `min/max` preserves transparency.
5. **Non-Generalizability:** Synthetic `TrustHire-Rank-Holdout-v1` results test internal system behavior and ablation hypotheses only—never real-world hiring validity or real-world fairness.
