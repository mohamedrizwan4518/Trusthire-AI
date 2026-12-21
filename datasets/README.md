# TrustHire AI Evaluation Dataset (`TrustHire-Bench-v1.1`)

This directory contains the synthetic, human-annotated benchmark dataset ([benchmark_dataset.json](file:///c:/Users/smile/Desktop/trusthire/datasets/benchmark_dataset.json)) and latest real run output ([latest_evaluation_results.json](file:///c:/Users/smile/Desktop/trusthire/datasets/latest_evaluation_results.json)) for reproducible experimental evaluation of TrustHire AI.

## Dataset Composition
- **2 Job Descriptions:** Machine Learning Engineer (`J1`) and Full-Stack TypeScript Engineer (`J2`).
- **10 Annotated Resumes (`R1`–`R10`):** Including intentional edge cases such as keyword-stuffed resumes without supporting project/work evidence (`R4`), cross-domain experienced profiles (`R3`, `R7`, `R8`), and early-career certification/coursework-heavy graduates (`R9`, `R10`).
- **Graded Relevance Labels (`20` pairs total):** `2` (Highly Relevant), `1` (Partially Relevant), `0` (Not Relevant / Unsubstantiated Claims).
- **Human-Reviewed 4-Class Evidence Labels (`32` annotated claims):**
  - `Strong Evidence`: `18` claims
  - `Moderate Evidence`: `5` claims (standalone certification or single academic project without work experience)
  - `Limited Evidence`: `2` claims (education coursework-only mention without project/work/certification)
  - `No Supporting Evidence Found`: `7` claims (bare skills-list claim only)
- **Synthetic Fairness Cohort Labels:** `GroupA` (`5` resumes / `10` pairs) and `GroupB` (`5` resumes / `10` pairs) for controlled Demographic Parity and Equal Opportunity evaluation only.

## Evaluation Protocol & Limitations
- All baselines (`Keyword-Based Matching`, `TF-IDF Matching`, `Semantic Matching`, and `Proposed TrustHire AI (CTFS)`) are timed independently per `(resume, job)` pair after one-time model initialization.
- Evidence classification is scored strictly using exact 4-class match accuracy, per-class Precision/Recall/F1, Macro-F1, and a full 4×4 confusion matrix (without collapsing `Strong` and `Moderate` classes).
- **Key Limitation:** `n = 10` synthetic resumes across `2` job openings is a small functional benchmark cohort and cannot establish population-level generalization or empirical optimality of CTFS weights without larger external datasets.
- **Ethics & Reproducibility Rule:** All metrics reported in [latest_evaluation_results.json](file:///c:/Users/smile/Desktop/trusthire/datasets/latest_evaluation_results.json) are generated strictly by running `python scripts/evaluate_experiments.py` — never hardcoded or fabricated.
