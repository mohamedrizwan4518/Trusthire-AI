# TRUSTHIRE AI — INDEPENDENT EVIDENCE VALIDATION REPORT

**Dataset Evaluated:** `TrustHire-Evidence-Holdout-v1` ([evidence_holdout_dataset.json](file:///c:/Users/smile/Desktop/trusthire/datasets/evidence_holdout_dataset.json))  
**Results Artifact:** [evidence_holdout_results.json](file:///c:/Users/smile/Desktop/trusthire/datasets/evidence_holdout_results.json)  
**Evaluation Script:** [evaluate_evidence_holdout.py](file:///c:/Users/smile/Desktop/trusthire/scripts/evaluate_evidence_holdout.py)  
**Verifier Inspected (Unmodified):** [verifier.py](file:///c:/Users/smile/Desktop/trusthire/backend/evidence/verifier.py)  
**Embedding Backend:** `sentence-transformers/all-MiniLM-L6-v2` · **Runtime:** `3679.11 ms`  
**Important Policy Note:** Zero classification thresholds, CTFS weights, fairness code, database schemas, auth rules, frontend code, `TrustHire-Bench-v1.1`, or [IEEE_RESEARCH_PAPER_ALIGNMENT.md](file:///c:/Users/smile/Desktop/trusthire/documentation/IEEE_RESEARCH_PAPER_ALIGNMENT.md) were modified during this experiment.

---

## 1. Dataset Source, Size & Annotation Procedure

### Dataset Source & Honest Disclosure
- **Source:** **`TrustHire-Evidence-Holdout-v1` is a synthetic, author-constructed holdout dataset** (`is_synthetic: true`), newly created from scratch and completely disjoint from `TrustHire-Bench-v1.1`.
- **Real-World Validation Disclaimer:** Because external human-annotated real-world resumes were unavailable locally, this cohort does **not** constitute independent third-party or real-world empirical validation. It provides an unseen-example generalization check within synthetic multi-domain profiles.

### Size & Diversity (`10` Resumes, `73` Annotated Claims)
- **Resumes (`H1`–`H10`) across diverse roles & seniority levels:**
  - `H1`: Senior Cloud & DevOps Architect (AWS, Kubernetes, Terraform, CI/CD, Jenkins, Bash, Python, bare Docker/GCP)
  - `H2`: Entry-Level Data Engineering Graduate (Internship SQL/Python/PostgreSQL, Spark project, AWS cert, Kafka/Scala coursework, bare Docker)
  - `H3`: Mid-Level Cybersecurity Analyst (Experience Cybersecurity/Linux/Python, Terraform cert, bare Bash/AWS)
  - `H4`: Frontend & Design Systems Engineer (React/TS/Tailwind/REST API work, brief `"Agile sprints."` bullet, Next.js project, JS coursework, bare Vue.js)
  - `H5`: Early-Career Applied ML Researcher (NLP Research Intern PyTorch/Hugging Face, Scikit-learn/Python project, Deep Learning cert+coursework, NLP coursework, bare MLflow/Kubernetes)
  - `H6`: Operations & Analytics Career Switcher (Project Management/Communication/Power BI work, SQL project, Tableau MBA elective, bare Python/Pandas)
  - `H7`: Keyword-Only Unsubstantiated Applicant (Bare skills list with General Studies degree)
  - `H8`: FinTech Java & Microservices Engineer (Java/Spring Boot/Microservices/PostgreSQL/Redis/Kafka work, Docker project, lexical traps `"go through"` and `"R&D"`)
  - `H9`: Junior Full-Stack & Analytics Intern (Express/Node.js/MongoDB internship, TypeScript cert, C#/Explainable AI coursework, bare React)
  - `H10`: Mid-Level Search & API Engineer (FastAPI/Python/Elasticsearch/MongoDB work + cert, C++ coursework, bare Docker/CI/CD)
- **Class Distribution (`73` Claims Total):**
  - `Strong Evidence`: **34**
  - `Moderate Evidence`: **12**
  - `Limited Evidence`: **8**
  - `No Supporting Evidence Found`: **19**

### Annotation Procedure
Labels were assigned prior to executing [evaluate_evidence_holdout.py](file:///c:/Users/smile/Desktop/trusthire/scripts/evaluate_evidence_holdout.py) using a fixed blind domain rubric, without consulting `verifier.py` scores and without editing any labels or thresholds after seeing results:
- **Strong Evidence:** Applied professional work/internship execution or corroborated practical evidence.
- **Moderate Evidence:** Standalone practical project, standalone certification, or brief non-detailed work mention.
- **Limited Evidence:** University coursework, elective, seminar, or weak indirect academic context only.
- **No Supporting Evidence Found:** Bare skills-list mention only or ambiguous lexical false-friends (`"go through"`, `"R&D"`).

---

## 2. Actual Holdout Evaluation Metrics (`TrustHire-Evidence-Holdout-v1`)

- **Total Annotated Claims:** `73`
- **Exact 4-Class Matches:** **`70 / 73`**
- **Four-Class Accuracy:** **`0.9589` (`95.89%`)**
- **Macro-F1 Score:** **`0.9307` (`93.07%`)**

### Per-Class Precision, Recall & F1

| Evidence Class | Support | Correct | Precision | Recall | F1 Score |
|---|---:|---:|---:|---:|---:|
| **Strong Evidence** | 34 | 34 | 0.9714 | 1.0000 | **0.9855** |
| **Moderate Evidence** | 12 | 11 | 0.8462 | 0.9167 | **0.8800** |
| **Limited Evidence** | 8 | 6 | 1.0000 | 0.7500 | **0.8571** |
| **No Supporting Evidence Found** | 19 | 19 | 1.0000 | 1.0000 | **1.0000** |

### Four-Class Confusion Matrix (`Expected` rows × `Predicted` columns)

| Expected \ Predicted | Strong Evidence | Moderate Evidence | Limited Evidence | No Supporting Evidence Found |
|---|---:|---:|---:|---:|
| **Strong Evidence** (`34`) | **34** | 0 | 0 | 0 |
| **Moderate Evidence** (`12`) | 1 | **11** | 0 | 0 |
| **Limited Evidence** (`8`) | 0 | 2 | **6** | 0 |
| **No Supporting Evidence Found** (`19`) | 0 | 0 | 0 | **19** |

---

## 3. Observed Misclassifications & Diagnostic Findings (Unmodified Verifier Behavior)

Three real misclassifications (`3 / 73`) were preserved verbatim without rule tuning or relabeling:

1. **`H4 — Agile` (`Expected: Moderate Evidence`, `Predicted: Strong Evidence`, `Score: 90.03`, `work_experience`):**
   - **Cause:** Because `resume_parser` groups all bullets under one employer into a single concatenated `work_experience` block, the brief 2-word bullet `"Agile sprints."` inherited the word count (`>= 12` words) and action verb (`"Architected"`) from neighboring React/TypeScript bullets in the same role.
2. **`H4 — JavaScript` (`Expected: Limited Evidence`, `Predicted: Moderate Evidence`, `Score: 65.52`, `project`):**
   - **Cause:** While `"JavaScript"` appeared explicitly only in `Education`, the `project` snippet mentioning `"Next.js"` achieved `sem_sim >= 0.48` with `"JavaScript"`. In `verifier.py`, `has_direct_hit` is tracked at the whole-resume level rather than per winning snippet—allowing an indirect semantic match inside `project` (`0.74` weight) to avoid the `not has_direct_hit` Limited cap.
3. **`H5 — Natural Language Processing` (`Expected: Limited Evidence`, `Predicted: Moderate Evidence`, `Score: 73.41`, `internship`):**
   - **Cause:** `H5`'s internship title `"NLP Research Intern - LexAI"` uses the canonical alias `"NLP"`, which matched `Natural Language Processing` directly inside `internship` (whereas the blind label assumed `"Natural Language Processing"` was coursework-only).

---

## 4. Existing Test Suite Verification (After Creating Holdout Experiment)

| Check | Command | Result | Details |
|---|---|---|---|
| **Backend (`pytest`)** | `.\backend\.venv\Scripts\python.exe -m pytest tests/ -v` | **25 passed, 0 failed, 0 skipped** (`80.73s`) | All existing & prior regression tests pass with zero modifications to code/DB/auth/CTFS/fairness |
| **Frontend (`vitest`)** | `cd frontend; npm test` (`vitest run`) | **3 passed, 0 failed** (`6.19s`) | [App.test.tsx](file:///c:/Users/smile/Desktop/trusthire/frontend/src/App.test.tsx) |
| **Frontend (`tsc + vite`)** | `cd frontend; npm run build` | **0 errors** (`10.60s`) | `2387` modules transformed |

---

## 5. Limitations

1. **Synthetic Author-Created Cohort:** All `10` resumes (`73` claims) are synthetic rather than real third-party human resumes with independent human recruiter annotations.
2. **Clean Section Structure:** Synthetic holdout profiles use clean line-separated headers (`Experience`, `Projects`, `Certifications`, `Education`, `Skills`) rather than noisy multi-column PDF layouts or OCR artifacts.
3. **Identified Verifier Edge Defects (Left Unmodified Per Scope):**
   - Whole-job text pooling lets a minimal 2-word bullet (`"Agile sprints."`) inherit strength from unrelated bullets under the same job (`H4`).
   - Whole-resume `has_direct_hit` flag can misclassify an indirect semantic project hit as a direct hit when another section (`Education`) contained the keyword (`H4 — JavaScript`).
4. **Statistical Scale:** `n = 73` claims (`12` Moderate, `8` Limited) remains small compared to industrial NLP benchmarks (`n >= 500–1,000+` real resumes).
