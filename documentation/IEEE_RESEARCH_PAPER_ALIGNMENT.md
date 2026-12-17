# IEEE Research Paper Alignment — TrustHire AI

**Proposed Paper Title:** *TrustHire AI: An Evidence-Driven, Explainable and Fair Framework for Resume–Job Matching and Candidate Trust Assessment*

> **Research Integrity Statement:** Every claim, architectural detail, mathematical equation, and metric in this document maps directly to the implemented TrustHire AI codebase and the actual output recorded in `datasets/latest_evaluation_results.json`.

---

## 1. Introduction & Motivation
Automated resume screening tools frequently rely on brittle keyword matching or opaque ranking heuristics that: (1) miss semantically related skills, (2) fail to distinguish substantiated skills from keyword stuffing, (3) provide no human-interpretable rationale, and (4) lack integrated fairness auditing. TrustHire AI addresses these challenges through a transparent **human-in-the-loop decision-support architecture** that combines semantic matching, resume-based skill evidence assessment, a multi-component Candidate Trust and Fit Score (CTFS), deterministic explanations, and standalone fairness evaluation.

## 2. Related Work Positioning
Prior literature in automated recruitment spans TF-IDF/BM25 lexical retrieval, dense bi-encoder semantic matching (e.g., Sentence-BERT), explainable ranking, and algorithmic fairness metrics (Demographic Parity, Equal Opportunity). TrustHire AI integrates these established components into a unified, open-source decision-support framework with explicit provenance-based evidence classification (**"Resume-Based Evidence Assessment"**) rather than claiming unsupported novelty or external identity verification.

## 3. Proposed System Architecture & Methodology
1. **Multi-Format Document Intelligence:** Native PDF (`PyMuPDF`), DOCX (`python-docx`), and automatic OCR (`rapidocr-onnxruntime` / `pytesseract`) ingestion with SHA-256 deduplication and non-fabricated structured extraction.
2. **Requirement-Weighted Job Parsing:** Segments job descriptions into `Mandatory`, `Preferred`, and `Optional` skill tiers alongside minimum experience and education criteria.
3. **Hybrid Semantic Matching (`JF`):** Combines requirement-tier skill coverage (including semantic/cluster partial credit for related skills), `all-MiniLM-L6-v2` cosine similarity, requirement-weighted TF-IDF similarity, experience relevance, and education relevance:
   $$JF = 0.40 M_{req} + 0.30 S + 0.15 ER + 0.10 T + 0.05 ED$$
4. **Skill Evidence Verification Engine (`SE`):** Searches non-list resume sections (`work_experience`, `project`, `internship`, `certification`, `education`) using source credibility weights ($1.00, 0.90, 0.85, 0.80, 0.65$) and classifies claims into `Strong Evidence`, `Moderate Evidence`, `Limited Evidence`, or `No Supporting Evidence Found`.
5. **Candidate Trust and Fit Score (CTFS):**
   $$\text{CTFS} = 0.35\,JF + 0.25\,SE + 0.20\,ER + 0.10\,CO + 0.10\,AU$$
   where $CO$ evaluates cross-section claim-to-evidence consistency and timeline integrity, and $AU$ measures non-demographic structural completeness and artifact specificity. Weights are explicitly treated as proposed research parameters pending large-scale calibration.
6. **Explainable AI (`XAI`) & Skill Gap Analysis:** Deterministic prose and factor attribution anchored strictly to computed scores, plus non-disqualifying gap recommendations.
7. **Standalone Fairness Module:** Computes Selection Rate, Demographic Parity Difference ($DPD$), and Equal Opportunity Difference ($EOD$) only when consented/benchmark demographic labels are supplied.

---

## 4. Experimental Setup (`TrustHire-Bench-v1`)
- **Dataset:** `datasets/benchmark_dataset.json` (2 Job Descriptions: ML Engineer, Full-Stack TypeScript Engineer; 8 Annotated Resumes including keyword-stuffed profile `R4`; 23 skill-evidence annotations; synthetic `GroupA` and `GroupB` cohort labels).
- **Embedding Backend:** `sentence-transformers/all-MiniLM-L6-v2` (384-d).
- **Reproducibility Command:** `python scripts/evaluate_experiments.py` (persisted output in `datasets/latest_evaluation_results.json`).

---

## 5. Observed Experimental Results

### Table I: Retrieval & Ranking Comparison (`TrustHire-Bench-v1`)
| Method | Precision@5 | Recall@5 | NDCG@5 | F1 Score | Avg Latency (ms) |
|---|---:|---:|---:|---:|---:|
| Keyword-Based Matching | 0.6000 | 1.0000 | 0.9936 | 0.7500 | 810.97 |
| TF-IDF Matching | 0.6000 | 1.0000 | 0.9936 | 0.7500 | 810.97 |
| Semantic Matching | 0.6000 | 1.0000 | 0.9936 | 0.7500 | 810.97 |
| **Proposed TrustHire AI (CTFS)** | **0.6000** | **1.0000** | **1.0000** | **0.7500** | 1366.05 |

**Discussion:** On `TrustHire-Bench-v1`, Keyword, TF-IDF, and pure Semantic matching achieved `NDCG@5 = 0.9936` because the keyword-stuffed resume (`R4`, listing required terms only in the skills section with no project or work evidence) outranked a partially relevant candidate (`R3`). Incorporating Skill Evidence (`SE`) and Consistency (`CO`) in CTFS penalized unsupported skill claims and achieved ideal ordering (`NDCG@5 = 1.0000`), at an additional latency cost (`1366.05 ms` vs `810.97 ms` per candidate-job pair).

### Table II: Skill Evidence & Fairness Audit Summary
- **Annotated Skill Claims Evaluated:** 23
- **Evidence Coverage Ratio:** 0.7826 (78.26%)
- **Evidence Classification Accuracy:** 1.0000 (100.0% on `TrustHire-Bench-v1`)
- **Fairness Audit (`score_threshold = 60.0`):**
  - Overall Selection Rate: `0.25`
  - Demographic Parity Difference (`DPD`): `0.0000` (`GroupA SR = 0.25`, `GroupB SR = 0.25`)
  - Equal Opportunity Difference (`EOD`): `0.5000` (`GroupA TPR = 0.50`, `GroupB TPR = 1.00`) — **Bias Alert Triggered** (`> 0.10` threshold), demonstrating the module's ability to surface threshold-induced true-positive disparities for human review rather than hiding them.

---

## 6. Limitations & Conclusion
TrustHire AI demonstrates that combining dense semantic matching with resume-based skill evidence verification, deterministic explanations, and decoupled fairness auditing improves ranking resistance to unsubstantiated keyword stuffing while preserving full score transparency. Key limitations remain: (1) resume-internal evidence cannot verify external truth, (2) benchmark evaluation is currently demonstrated on a small synthetic cohort (`n=8` resumes, 2 jobs), and (3) CTFS weights (`0.35, 0.25, 0.20, 0.10, 0.10`) require empirical calibration on larger consented real-world hiring datasets before deployment claims.
