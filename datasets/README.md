# TrustHire AI Evaluation Dataset (`TrustHire-Bench-v1`)

This directory contains the synthetic, human-annotated benchmark dataset (`benchmark_dataset.json`) designed for reproducible experimental evaluation of TrustHire AI.

## Dataset Composition
- **2 Job Descriptions:** Machine Learning Engineer (`J1`) and Full-Stack TypeScript Engineer (`J2`).
- **8 Annotated Resumes (`R1`–`R8`):** Including intentional edge cases such as keyword-stuffed resumes without supporting project/work evidence (`R4`) and cross-domain profiles (`R3`, `R7`, `R8`).
- **Graded Relevance Labels:** `2` (Highly Relevant), `1` (Partially Relevant), `0` (Not Relevant / Unsubstantiated Claims).
- **Human-Reviewed Evidence Labels:** Per-skill ground-truth labels (`Strong Evidence`, `Moderate Evidence`, `Limited Evidence`, `No Supporting Evidence Found`).
- **Synthetic Fairness Cohort Labels:** `GroupA` and `GroupB` for controlled Demographic Parity and Equal Opportunity evaluation only.

## Important Ethics & Research Rule
All metrics reported in the UI, API, and IEEE documentation are computed directly by executing `scripts/evaluate_experiments.py` against this dataset—never hardcoded or fabricated.
