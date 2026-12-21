# IEEE Research Paper Alignment — TrustHire AI

**Proposed Paper Title:** *TrustHire AI: An Evidence-Driven, Explainable and Fair Framework for Resume–Job Matching and Internal Evidence Assessment*  
*(Note to authors: "Candidate Trust Assessment" in the working title refers strictly to recruiter-facing score transparency and resume-internal claim corroboration—not candidate trustworthiness or external authentication.)*

> **Research Integrity & Decision-Support Scope Notice:** Every equation, heuristic weight, algorithmic pipeline, and metric in this document maps directly to the implemented TrustHire AI codebase and actual outputs recorded in [latest_evaluation_results.json](file:///c:/Users/smile/Desktop/trusthire/datasets/latest_evaluation_results.json), [evidence_holdout_results.json](file:///c:/Users/smile/Desktop/trusthire/datasets/evidence_holdout_results.json), [ranking_holdout_results.json](file:///c:/Users/smile/Desktop/trusthire/datasets/ranking_holdout_results.json), [EXPERIMENTAL_BENCHMARK_REPORT.md](file:///c:/Users/smile/Desktop/trusthire/EXPERIMENTAL_BENCHMARK_REPORT.md), [INDEPENDENT_EVIDENCE_VALIDATION_REPORT.md](file:///c:/Users/smile/Desktop/trusthire/INDEPENDENT_EVIDENCE_VALIDATION_REPORT.md), [CTFS_COMPONENT_IMPROVEMENT_REPORT.md](file:///c:/Users/smile/Desktop/trusthire/CTFS_COMPONENT_IMPROVEMENT_REPORT.md), [FINAL_CTFS_REVIEW_REPORT.md](file:///c:/Users/smile/Desktop/trusthire/FINAL_CTFS_REVIEW_REPORT.md), [FINAL_PARSER_CORRECTION_REPORT.md](file:///c:/Users/smile/Desktop/trusthire/FINAL_PARSER_CORRECTION_REPORT.md), [RANKING_HOLDOUT_AND_ABLATION_PROTOCOL.md](file:///c:/Users/smile/Desktop/trusthire/RANKING_HOLDOUT_AND_ABLATION_PROTOCOL.md), [RANKING_HOLDOUT_ABLATION_RESULTS.md](file:///c:/Users/smile/Desktop/trusthire/RANKING_HOLDOUT_ABLATION_RESULTS.md), [STAGE2_METHODOLOGY_AUDIT.md](file:///c:/Users/smile/Desktop/trusthire/STAGE2_METHODOLOGY_AUDIT.md), and [STAGE2_IEEE_REPORTING_PACKAGE_FINAL.md](file:///c:/Users/smile/Desktop/trusthire/STAGE2_IEEE_REPORTING_PACKAGE_FINAL.md). TrustHire AI is a **human-in-the-loop decision-support prototype**:
> - **`SE` assesses resume-based skill evidence only; `AU` measures document completeness and internal evidence corroboration only.** Neither component proves true human competence, credential validity, or external document authenticity.
> - **All experiments use small synthetic author-constructed datasets** and demonstrate functional behavior rather than real-world generalization, proven fairness, or employment-success prediction.

---

## 1. Introduction & Motivation

Automated resume screening systems commonly rely on unverified keyword overlap or opaque black-box scoring, exposing hiring workflows to unsubstantiated keyword stuffing, opaque candidate rankings, double-counted experience features, unfair penalization of entry-level graduates who showcase projects/internships rather than formal employment, and unmonitored demographic disparities.

TrustHire AI addresses these challenges as a transparent **decision-support framework** combining: (1) section-isolated resume and requirement-tiered job parsing (preventing education date ranges from leaking into employment years), (2) non-double-counted semantic matching (**Job Fit, $JF$**), (3) four-class provenance-based **Resume-Based Evidence Assessment** (**Skill Evidence, $SE$**), (4) a decomposable **Candidate Trust and Fit Score (`CTFS`)**, (5) score-grounded deterministic explanations (**XAI**), and (6) decoupled subgroup fairness diagnostics (**$DPD$**, **$EOD$**, **$FPR$**).

---

## 2. Related Work Positioning & Structural Comparison Placeholder

Prior recruitment-AI and fair-ranking literature addresses lexical matching (BM25/TF-IDF), bi-encoder semantic similarity, post-hoc feature attribution, and group fairness measurement. TrustHire AI integrates open-source parsing, bi-encoder embeddings (`all-MiniLM-L6-v2`), structured section provenance rules, and standalone fairness alerting into one modular prototype.

### Table I: Related Work Comparison Placeholder *(Author Confirmation Required — Zero Fabricated Citations)*

| Approach / Study | Matching Paradigm | Provenance Evidence Scoring | Non-Double-Counted Experience | Deterministic XAI | Decoupled Fairness Audit | Verified Citation / DOI |
|---|---|---|---|---|---|---|
| `[Prior Lexical ATS Baseline — Author TBD]` | Keyword / TF-IDF | Not supported | N/A | Limited / None | None | `[Author Citation TBD]` |
| `[Prior Dense Semantic Matcher — Author TBD]` | Bi-encoder cosine similarity | Not supported | Often pooled globally | Attention / Post-hoc | None | `[Author Citation TBD]` |
| `[Prior Explainable / Fair Ranker — Author TBD]` | Hybrid / Learning-to-Rank | Partial / Unspecified | Task-dependent | Feature attribution | Group parity metrics | `[Author Citation TBD]` |
| **TrustHire AI *(Implemented Prototype)*** | Weighted $M_{\text{req}} + S + T + ED$ | **4-Class `SE` + `AU` completeness** | **Strict $ER \perp JF$ separation** | **Factor & missing-info trace** | **`DPD`, `EOD`, `FPR` diagnostics** | Present codebase *(synthetic validation only)* |

---

## 3. Proposed System Architecture & Methodology

### 3.1 Multi-Format Document Intelligence & Employment Duration Parsing
- **Ingestion:** Processes PDF (`PyMuPDF`), DOCX (`python-docx`), and scanned PDFs (`rapidocr-onnxruntime` / `pytesseract` OCR fallback) with SHA-256 deduplication and explicit `null` preservation for unobserved fields.
- **Work-Experience Duration Isolation ([resume_parser.py](file:///c:/Users/smile/Desktop/trusthire/backend/nlp/resume_parser.py)):** Employment duration (`total_experience_years`) is extracted **strictly** from recognized work-experience sections (`Experience`, `Work Experience`, `Professional Experience`, `Employment`, `Career History`) while excluding entries matching `\bintern(?:ship)?s?\b`. Previously, an empty `Experience` section triggered a whole-text fallback scan that misread education ranges (e.g., `B.Tech 2021–2025`), internships, and projects as `4.0` full-time years; removing that fallback prevents education, project, or internship dates from inflating employment duration (`0.0` yrs parsed when no non-internship work exists).

### 3.2 Requirement-Weighted Job Description Intelligence
- [jd_parser.py](file:///c:/Users/smile/Desktop/trusthire/backend/nlp/jd_parser.py) extracts `Mandatory`, `Preferred`, and `Optional` skill tiers, minimum experience ($Y_{\min}$), and degree requirements, preserving `raw_text` and extracting fallback responsibility statements from substantive `general`, `mandatory`, and `preferred` lines when explicit `Responsibilities:` headings are omitted.

### 3.3 Hybrid Semantic Matching & Job Fit ($JF$)
Given candidate profile $C$, resume text $R$, and job $J$, [matcher.py](file:///c:/Users/smile/Desktop/trusthire/backend/matching/matcher.py) computes `mandatory_skill_match` ($M_{\text{mand}}$), `preferred_skill_match` ($M_{\text{pref}}$), and `optional_skill_match` ($M_{\text{opt}}$) independently (`1.0` credit per exact skill, `0.5` expert-defined heuristic credit per cluster/embedding-related skill $\ge 0.60$):

$$M_{\text{req}} = \frac{w_m M_{\text{mand}} + w_p M_{\text{pref}} + w_o M_{\text{opt}}}{w_m + w_p + w_o}, \quad (w_m=0.78,\; w_p=0.17,\; w_o=0.05 \text{ when present})$$

Experience Relevance ($ER$) is excluded from $JF \in [0, 100]$ to prevent double-counting. Using expert-defined heuristic parameters summing to $1.00$:

$$JF = 0.55\,M_{\text{req}} + 0.29\,S + 0.10\,T + 0.06\,ED$$

where $S$ is `all-MiniLM-L6-v2` cosine similarity ($\times 100$), $T$ is requirement-weighted TF-IDF similarity ($3\times$ mandatory, $2\times$ preferred), and $ED$ combines degree-level ratio ($0.65$) with education-text cosine similarity ($0.35$). Cosine similarity represents textual proximity in vector space, **not** probability of employment success.

> **Formula Provenance & Author-Confirmation Note:** Code inspection of [matcher.py](file:///c:/Users/smile/Desktop/trusthire/backend/matching/matcher.py#L203-L312) and [ctfs_engine.py](file:///c:/Users/smile/Desktop/trusthire/backend/scoring/ctfs_engine.py#L183) confirms that $JF = 0.55\,M_{\text{req}} + 0.29\,S + 0.10\,T + 0.06\,ED$ with $w_m=0.78, w_p=0.17, w_o=0.05$ is the exact implementation used in both post-improvement `TrustHire-Bench-v1.1` (`latest_evaluation_results.json`) and all Stage 2 (`TrustHire-Rank-Holdout-v1`) runs. Earlier Phase 2 documentation ([EXPERIMENTAL_BENCHMARK_REPORT.md](file:///c:/Users/smile/Desktop/trusthire/EXPERIMENTAL_BENCHMARK_REPORT.md)) recorded a historical pre-component-fix parameterization ($0.47\,M_{\text{req}} + 0.35\,S + 0.12\,T + 0.06\,ED$; $0.65/0.25/0.10$), which corresponds strictly to the historical pre-fix row preserved in Table II. Authors should confirm this historical baseline distinction before final typesetting.

### 3.4 Four-Class Resume-Based Skill Evidence Assessment ($SE$)
[verifier.py](file:///c:/Users/smile/Desktop/trusthire/backend/evidence/verifier.py) inspects non-skill-list sections using **expert-defined heuristic provenance weights** $w_{\text{src}}$:
- `work_experience`: $1.00$, `internship`: $0.84$, `project`: $0.74$, `certification`: $0.66$, `education`: $0.45$.

For each skill $k$ and deduplicated snippet $(s, t)$, regex alias matches (with word-boundary safeguards against `"go through"` / `"R&D"`) and embedding similarity $\sigma(k, t)$ combine with snippet length specificity and action-verb cues into $e_k \in [0, 100]$ (adding a $+10$ heuristic corroboration bonus for $\ge 2$ distinct practical sources, or $+3$ for $\ge 2$ total sources). Claims map deterministically into:
1. **`Strong Evidence`:** $e_k \ge 75$, direct match, and `work_experience` / `internship` primary source OR $\ge 2$ distinct practical sources.
2. **`Moderate Evidence`:** $e_k \ge 50$ with direct match (excluding coursework-only education mentions).
3. **`Limited Evidence`:** $20 \le e_k < 50$, OR `education`-only mentions without practical sources, OR indirect semantic matches outside applied work/internships.
4. **`No Supporting Evidence Found`:** $e_k < 20$ (including bare skills-list mentions).

**Job-Aligned `SE` & Live–Persisted Parity:** `compute_weighted_se_score()` aggregates evidence strictly across target job skills using expert-defined heuristic tier weights ($0.75$ Mandatory, $0.20$ Preferred, $0.05$ Optional, dynamically renormalized over present tiers), excluding extraneous candidate skills from inflating $SE$. Both live evaluation and persisted DB loading (`load_persisted_evidence_summary()`) share `classify_job_relevance_tier()` and `compute_weighted_se_score()`. All outputs carry **"Resume-Based Evidence Assessment"** and **do not verify external skill competence or credentials**.

### 3.5 Experience Relevance ($ER$), Consistency ($CO$), and Document Completeness / Artifact Signals ($AU$)
- **Experience Relevance ($ER \in [0, 100]$):** Evaluates combined text from `experience`, `internships`, and `projects` ($T_{\text{exp}}$; $ER = 0$ if empty):
  $$\text{sem\_align} = \min(1.0,\; 1.40 \cdot \text{sim}(T_{\text{exp}}, T_{\text{JD\_resp}})), \qquad \text{DomainAlignment} = 0.60\,\text{sem\_align} + 0.40\,R_{\text{skill\_in\_exp}}$$
  where $R_{\text{skill\_in\_exp}}$ weights job mandatory ($0.78$) and preferred ($0.22$) skills evidenced in $T_{\text{exp}}$. Bounded practical equivalency $Y_{\text{equiv}} = \min(0.50,\; 0.35 N_{\text{intern}} + 0.20 N_{\text{proj}})$ applies only when $Y_{\text{emp}} < \max(1.0, Y_{\min})$ so $\text{DurationRatio} \in [0, 1]$ (`min(1.0, (Y_emp + Y_equiv)/Y_min)` if $Y_{\min} > 0$, else $1.0$ when text/years exist):
  $$ER = 100 \times \text{DomainAlignment} \times (0.45 + 0.55 \times \text{DurationRatio})$$
  Unrelated tenure cannot earn unearned baseline $ER$ points, and internships/projects stay bounded below multi-year domain work experience.
- **Consistency ($CO \in [0, 100]$):** Combines claimed-skill support ratio ($e_k \ge 20$, weight $0.60$) with available-section structural integrity ($0.40$), assigning `timeline_integrity = 1.0` when fresh graduates provide structured `internships`, `projects`, or `education`.
- **Document Completeness & Artifact Specificity (`AU` in $[0, 100]$, stored in code as `AU` / "Authenticity-Related Document Signals"):**
  $$AU = 100 \times (0.40\,\text{Completeness} + 0.40\,\text{ArtifactSpecificity} + 0.20\,\text{DocumentSanity})$$
  measures four structural presence anchors (name, email, education, and work/internships/projects/certifications), documented multi-word artifact count (`/ 3.0`), and parseable word count (`>= 35`). **`AU` measures resume structure and internal evidence corroboration only—it never verifies external authenticity, detects fraud, or infers demographic/personal traits.**

### 3.6 Composite `CTFS` Research Parameters, XAI, Fairness Diagnostics & Complexity
$$\text{CTFS} = 0.35\,JF + 0.25\,SE + 0.20\,ER + 0.10\,CO + 0.10\,AU$$

All top-level and sub-component weights are **proposed expert-defined heuristic parameters**, not statistically calibrated or empirically validated optima. Deterministic XAI reports exact pillar contributions ($w_i \cdot S_i$) and unavailable fields. Fairness diagnostics ([evaluator.py](file:///c:/Users/smile/Desktop/trusthire/backend/fairness/evaluator.py)) run externally to scoring.

**Computational Complexity (Supported by Actual Implementation):** Let $|K_{\text{req}}|$ be job skills, $|K_{\text{eval}}|$ evaluated skills ($K_{\text{req}} \cup K_{\text{cand}}$), $|S_{\text{snippets}}|$ deduplicated resume evidence snippets, and $|V|$ unique TF-IDF terms across `(resume, weighted_jd)`:
- **Keyword baseline:** $O(|K_{\text{req}}|)$ hash-set lookups per pair (`0.01 ms` avg observed).
- **TF-IDF baseline:** $O(|V|)$ sparse unigram/bigram `TfidfVectorizer` transform and 2-vector cosine (`2.34 ms` avg observed).
- **Semantic baseline:** $1$ bi-encoder cosine call per pair (`31.32 ms` avg observed).
- **Proposed TrustHire AI (`CTFS`):** Executes $3$ core `JF`/`ER` semantic calls (plus up to $|K_{\text{miss}}| \times |K_{\text{cand}}|$ skill-matrix lookup if skills are missing) and **$O(|K_{\text{eval}}| \cdot |S_{\text{snippets}}|)$ pairwise embedding calls** inside `evaluate_skill_evidence()`, yielding `492.87 ms/pair` avg on `TrustHire-Bench-v1.1` and `815.240 ± 620.072 ms/pair` (`655.63 ms/pair` steady-state in `Trials 3–5`) on CPU-only Stage 2 (`Windows 11`, `Intel64 Family 6 Model 154 Stepping 3`, `16` logical cores, `15.71 GB` RAM, `GPU: False`, `all-MiniLM-L6-v2`) because snippet embeddings are not cached across skills within a resume. Exact transformer encoder FLOPs, peak memory footprint, and GPU-accelerated scaling remain outside the current measurements (`[GPU & Formal Complexity Profiling Verification TODO]`).

---

## 4. Separated Experimental Setup *(Synthetic Author-Constructed Datasets Only)*

All benchmark, holdout, sensitivity, and fairness runs used **`sentence-transformers/all-MiniLM-L6-v2`** on **synthetic, author-constructed datasets** (no real-world resumes or PII):

1. **Experiment A — Ranking Evaluation (`TrustHire-Bench-v1.1`, `datasets/benchmark_dataset.json`):** Synthetic cohort of `2` jobs (`J1` ML Engineer, `J2` Full-Stack TS Engineer; `min_exp = 2.0`) and `10` resumes (`R1–R10` = `20` candidate-job pairs, including keyword-stuffed `R4` and `0`-year graduates `R9`, `R10`). Executed via `python scripts/evaluate_experiments.py` ([latest_evaluation_results.json](file:///c:/Users/smile/Desktop/trusthire/datasets/latest_evaluation_results.json)).
2. **Experiment B — Evidence-Classification Evaluation (Separate from Ranking):**
   - *Rule-Refinement Cohort (`TrustHire-Bench-v1.1`):* `32` annotated claims (`Strong=18`, `Moderate=5`, `Limited=2`, `None=7`).
   - *Unseen Synthetic Holdout (`TrustHire-Evidence-Holdout-v1`, `datasets/evidence_holdout_dataset.json`):* `10` disjoint synthetic multi-domain resumes (`H1–H10`), **`73` blindly labeled claims** (`Strong=34`, `Moderate=12`, `Limited=8`, `None=19`), evaluated with the **frozen** classifier (`python scripts/evaluate_evidence_holdout.py`, [evidence_holdout_results.json](file:///c:/Users/smile/Desktop/trusthire/datasets/evidence_holdout_results.json)).
3. **Experiment C — Parser & Threshold Diagnostics (`review_edge_cases.py`, Post-Parser-Fix Snapshot):** `7` edge profiles (`C1–C7`) across $Y_{\min} \in \{0.0, 2.0, 5.0\}$ verifying `Education` date-range isolation and bounded internship/project equivalency.
4. **Experiment D — Fairness Diagnostics (`TrustHire-Bench-v1.1`):** Synthetic `protected_group` tags (`GroupA`, `GroupB`, `n=10` pairs/group) at cutoff `CTFS >= 60.0`.
5. **Experiment E — Software Verification:** Automated unit, integration, API, persistence, and UI tests (`pytest`, `Vitest`, `tsc`/`Vite`).

### 4.6 Experiment F — Multi-Domain Ranking Holdout and Ablation Evaluation (`TrustHire-Rank-Holdout-v1`, `datasets/ranking_holdout_dataset.json`)

1. **Disjoint Multi-Domain Cohort (`50 × 6 = 300` Pairs):** `TrustHire-Rank-Holdout-v1` (kept strictly separate from `TrustHire-Bench-v1.1` and `TrustHire-Evidence-Holdout-v1`) comprises `50` synthetic resumes (`RH01–RH50`: `8` archetypes × `6` domains plus `2` non-technical controls `X1`, `X2`) paired against `6` technical job descriptions (`JH1`: Applied ML & NLP $Y_{\min}=2.0$; `JH2`: Full-Stack TypeScript $Y_{\min}=2.0$; `JH3`: Cloud & DevOps $Y_{\min}=3.0$; `JH4`: Data Engineering entry-level $Y_{\min}=0.0$; `JH5`: Backend Microservices $Y_{\min}=2.0$; `JH6`: Data Science & BI $Y_{\min}=1.0$). Each job has `6` positive resumes (`|R_j| = 6`), imposing a mathematical ceiling of $\max(\text{Recall@5}) = 5/6 = 0.8333$ and $\max(\text{F1@5}) = 0.9091$.
2. **Pre-Execution Freeze & Construct Limitation:** Graded relevance labels ($y \in \{0, 1, 2\}$) were generated deterministically via `compute_blind_rubric_label()` (zero `backend.*` imports) before any model inference and cryptographically locked (`SHA-256: 76a260b18bbbf25523d0bebf5ad34da2b126d39e9ebff967a782ca1a4bec1841`, verified at runtime inside [evaluate_ranking_holdout_ablation.py](file:///c:/Users/smile/Desktop/trusthire/scripts/evaluate_ranking_holdout_ablation.py#L177-L180)). Despite execution blinding, the synthetic rubric shares structural constructs (`RELATED_CLUSTERS`, `practical_skills` vs. `Skills`/`Coursework` provenance separation, and mandatory/duration thresholds) with TrustHire AI's internal `JF`, `SE`, and `ER` heuristics, creating **synthetic construct/integration coupling** rather than independent external ground truth.
3. **Nine Evaluated Configurations (`[0, 100]` Normalized Sub-Ensembles):** Five baselines—`B1` Unweighted Keyword, `B2` Weighted Keyword (`0.78/0.17/0.05`), `B3` Weighted TF-IDF, `B4` Dense Semantic (`all-MiniLM-L6-v2`), `B5` Weighted Semantic (`0.55 Req + 0.45 Sem`)—and four normalized CTFS sub-ensembles: `Ablation A` (`JF` only, $1.0000\,JF$), `Ablation B` (`0.5833 JF + 0.4167 SE`, sum $0.60$), `Ablation C` (`0.4375 JF + 0.3125 SE + 0.2500 ER`, sum $0.80$), and `Ablation D` (`Full CTFS`, sum $1.00$).
4. **Protocol Tie-Breaking vs. Post-Hoc Sensitivity:** The original protocol ([RANKING_HOLDOUT_AND_ABLATION_PROTOCOL.md](file:///c:/Users/smile/Desktop/trusthire/RANKING_HOLDOUT_AND_ABLATION_PROTOCOL.md#L97)) specified `(-score, resume_id)`. Because generated IDs (`RH01–RH48`) map monotonically to archetypes (`S1..W1`), post-hoc deterministic sensitivity checks were conducted using `(-score, sha256(resume_id))` and `(-score, -int(resume_id[2:]))` without modifying historical JSON results; neither `(-score, resume_id)` nor `sha256(resume_id)` was claimed to be statistically neutral or pre-registered.
5. **Timed Execution Environment (`N = 5` Trials):** Executed over `5` full passes (`n = 1,500` pair timings/method) on `Windows-11-10.0.26300-SP0`, `Intel64 Family 6 Model 154 Stepping 3`, `16` logical cores, `15.71 GB` RAM, `GPU: False`, Python `3.12.6`, `torch 2.15.0+cpu`, `sentence-transformers 3.3.1`, `scikit-learn 1.6.0` (`all-MiniLM-L6-v2`), excluding one-time model load (`768.50 ms`), corpus parse (`198.37 ms`), and a `5`-pair warm-up.

---

## 5. Observed Experimental Results *(Clearly Distinguished by Task)*

### 5.1 Experiment A — Candidate Ranking (`TrustHire-Bench-v1.1`, `k = 5`, `n = 20` Synthetic Pairs)

| Method | Precision@5 | Recall@5 | NDCG@5 | F1 Score | Avg Latency / Pair (ms) |
|---|---:|---:|---:|---:|---:|
| Keyword-Based Matching | 0.8000 | 1.0000 | 0.9903 | 0.8889 | **0.01** |
| TF-IDF Matching | 0.8000 | 1.0000 | 0.9962 | 0.8889 | 2.34 |
| Dense Semantic (`all-MiniLM-L6-v2`) | 0.8000 | 1.0000 | 0.9962 | 0.8889 | 31.32 |
| CTFS *(Historical Pre-Component-Fix Baseline, Bench-v1.1)* | 0.6000 | 0.7500 | 0.9260 | 0.6667 | 876.48 |
| **Proposed TrustHire AI (`CTFS` Final Implementation)** | **0.8000** | **1.0000** | **1.0000** | **0.8889** | 492.87 |

*Interpretation & Limitations of Table II:* On `TrustHire-Bench-v1.1`, baselines (`NDCG@5 = 0.9903–0.9962`) ranked keyword-stuffed `R4` ahead of qualified candidates with partial overlap (`R3`/`R7`), whereas CTFS penalized `R4` (`SE=0.00, ER=0.00`, `CTFS=33.06` on `J1`; `15.54` on `J2`) and achieved `NDCG@5 = 1.0000`. Earlier CTFS underperformance (`Recall@5 = 0.7500`, `R9` at rank #6 `41.77`, `R10` at rank #7 `37.79`) was resolved (`R9` rank #4 `52.69`; `R10` rank #3 `50.20`), at an observed cost of **`492.87 ms/pair`** (`~15.8x` Semantic latency). However, because `CTFS` fixes were engineered after inspecting `Bench-v1.1` failures and baselines do not use tier weighting, this confirms **targeted synthetic defect resolution, not general ranking superiority**.

### 5.2 Experiment B — Four-Class Skill Evidence Classification (`n=32` Refinement / `n=73` Synthetic Holdout)

| Synthetic Evaluation Cohort | Claims | Exact 4-Class Accuracy | Macro-F1 | Strong F1 | Moderate F1 | Limited F1 | None F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| `TrustHire-Bench-v1.1` *(Before Rule Refinement)* | 32 | 0.8125 | 0.5375 | 0.9000 | 0.2500 | 0.0000 | 1.0000 |
| `TrustHire-Bench-v1.1` *(After Rule Refinement — In-Sample)* | 32 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| **`TrustHire-Evidence-Holdout-v1` *(Unseen Synthetic Holdout, Frozen Rules)*** | **73** | **0.9589** (`70/73`) | **0.9307** | **0.9855** | **0.8800** | **0.8571** | **1.0000** |

**Holdout Confusion Matrix (`73` Claims; Rows = Expected, Columns = Predicted):** `Strong (34)` $\rightarrow$ `[34, 0, 0, 0]`; `Moderate (12)` $\rightarrow$ `[1, 11, 0, 0]`; `Limited (8)` $\rightarrow$ `[0, 2, 6, 0]`; `None (19)` $\rightarrow$ `[0, 0, 0, 19]`. Three misclassifications remain preserved: `H4 — Agile` (`Moderate` predicted `Strong`, `90.03`, bullet pooling across job entry), `H4 — JavaScript` (`Limited` predicted `Moderate`, `65.52`, global `has_direct_hit` + `Next.js` project similarity), and `H5 — Natural Language Processing` (`Limited` predicted `Moderate`, `73.41`, `"NLP"` alias inside internship title).

### 5.3 Experiment C — Post-Fix Parser & Experience Edge-Case Diagnostics (`review_edge_cases.py`, `min_exp ∈ {0.0, 2.0, 5.0}`)
*(All superseded pre-parser-fix sensitivity runs where internships populated `total_experience_years = 0.5` are omitted as current behavior.)*
- **`C7` (`B.Tech 2021 - 2025` education dates, `1` ML project, `0` work experience):** Post-fix parsed `total_experience_years` is **`0.0`** (previously `4.0`). On a `2+` yr ML job, `ER` fell from `65.82 → 33.24` (`CTFS: 68.61 → 62.09`), staying below multi-internship/project graduates (`C4 = 74.37` / `ER = 43.55`, `C5 = 80.22` / `ER = 51.93`) and `3`-yr full-time domain expert (`C6 = 88.89` / `ER = 89.99`).
- **Irrelevant / Bare Resumes (`min_exp = 2.0`):** `C1` (`0` exp/intern/proj) yielded `ER = 0.00`, `SE = 0.00`, `CTFS = 35.09`; `C2` (undocumented HR work) `ER = 5.06`, `CTFS = 20.71`; `C3` (`5`-yr Sales Director, `0` skill overlap) `ER = 16.44`, `CTFS = 24.48`.

### 5.4 Experiment D — Fairness Diagnostics (`TrustHire-Bench-v1.1`, Synthetic Groups, `threshold = 60.0`)

| Group | Pairs ($n$) | Qualified ($\text{rel} \ge 1$) | Selected ($\ge 60.0$) | Selection Rate ($SR$) | True Positive Rate ($TPR$) | False Positive Rate ($FPR$) | Mean CTFS |
|---|---:|---:|---:|---:|---:|---:|---:|
| **`GroupA`** | 10 | **5** | 2 | 0.2000 | `2 / 5` = **0.4000** | **0.0** | 47.90 |
| **`GroupB`** | 10 | **3** | 2 | 0.2000 | `2 / 3` = **0.6667** | **0.0** | 40.08 |
| **Overall / Parity** | 20 | 8 | 4 | **0.2000** | **`DPD = 0.0000`** | **`EOD = 0.2667` *(High Alert > 0.10)*** | — |

**Measurement Only (No Automated Mitigation):** TrustHire AI implements subgroup metric computation (`SR`, `DPD`, `EOD`, `FPR`) and rule-based bias alerts + human review recommendations; **it does not implement automated bias mitigation**. Moreover, because subgroup qualified denominators are tiny (**$5$ in `GroupA` and $3$ in `GroupB`**), a **single** candidate crossing cutoff `60.0` alters `EOD` by $0.20$–$0.33$, making `EOD` highly unstable on small synthetic cohorts.

### 5.5 Experiment E — Software Engineering Verification (Separate from AI Research Benchmarks)
- **Backend (`pytest`):** `29 passed, 0 failed, 0 skipped` (`58.29s`, exit `0`), covering auth/RBAC, Alembic migrations, parser duration isolation, cross-job live-vs-persisted `job_relevance_tier` and `SE` parity, XAI, reports, and fairness APIs.
- **Frontend (`Vitest` & `Vite`):** `3/3` tests passed in `App.test.tsx` (`exit 0` with `VITEST_SKIP_INSTALL_CHECKS=1` inside sandbox); `tsc -b && vite build` transformed `2387` modules with `0` errors (`exit 0`).

### 5.6 Experiment F — Multi-Domain Ranking Holdout and Ablation Results (`TrustHire-Rank-Holdout-v1`, `300` Pairs, `N = 5` Trials)

> **Reporting Basis:** Kept strictly separate from `TrustHire-Bench-v1.1` (Table II). Because `6` positive resumes exist per job, `Recall@5` is mathematically capped at `0.8333` (`F1@5` at `0.9091`). Normalized ablations `A → B → C → D` reflect **coupled effects of signal addition and simultaneous weight redistribution**, not isolated causal attribution. `Ablation B` and `Ablation C` share a single logged pipeline timer (`dt_ab`).

#### Table VI: Baseline & Sub-Ensemble Ranking Comparison (`TrustHire-Rank-Holdout-v1`, `k = 5`)

| Configuration | Effective Weights (`[0, 100]`) | Tie-Break Key | Macro `P@5` | Macro `R@5` *(Max `0.8333`)* | Macro `NDCG@5` | Macro `F1@5` | Top-5 KW/CW Intrusions |
|---|---|---|---:|---:|---:|---:|---:|
| `B1` (Unweighted Keyword) | Equal canonical overlap | `(-score, resume_id)` *(Protocol)* | `1.0000` | `0.8333` | `1.0000` | `0.9091` | `0` (`0.00%`) |
| `B1` (Unweighted Keyword) | Equal canonical overlap | `(-score, sha256(resume_id))` *(Alt.)* | `0.9333` | `0.7778` | `0.8739` | `0.8485` | `2` (`6.67%`) |
| `B2` (Weighted Keyword) | `0.78 / 0.17 / 0.05` exact | `(-score, resume_id)` *(Protocol)* | `1.0000` | `0.8333` | `1.0000` | `0.9091` | `0` (`0.00%`) |
| `B2` (Weighted Keyword) | `0.78 / 0.17 / 0.05` exact | `(-score, sha256(resume_id))` *(Alt.)* | `0.9333` | `0.7778` | `0.8739` | `0.8485` | `2` (`6.67%`) |
| `B3` (Weighted TF-IDF) | Bigram TF-IDF (`3x/2x/1x`) | All tested keys *(Invariant)* | `0.9667` | `0.8056` | `0.9826` | `0.8788` | `1` (`3.33%`) |
| `B4` (Dense Semantic) | `all-MiniLM-L6-v2` cosine | All tested keys *(Invariant)* | `0.9000` | `0.7500` | `0.8586` | `0.8182` | `3` (`10.00%`) |
| `B5` (Weighted Semantic) | `0.55 Req + 0.45 Sem` | All tested keys *(Invariant)* | `1.0000` | `0.8333` | `0.9117` | `0.9091` | `0` (`0.00%`) |
| `Ablation A` (`JF` only) | `1.0000 JF` *(from `0.35`)* | All tested keys *(Invariant)* | `1.0000` | `0.8333` | `0.9371` | `0.9091` | `0` (`0.00%`) |
| `Ablation B` (`JF + SE`) | `0.5833 JF + 0.4167 SE` *(from `0.60`)* | All tested keys *(Invariant)* | `1.0000` | `0.8333` | `1.0000` | `0.9091` | `0` (`0.00%`) |
| `Ablation C` (`JF + SE + ER`) | `0.4375 JF + 0.3125 SE + 0.2500 ER` *(from `0.80`)* | All tested keys *(Invariant)* | `1.0000` | `0.8333` | `1.0000` | `0.9091` | `0` (`0.00%`) |
| `Ablation D` (`Full CTFS`) | `0.35 JF + 0.25 SE + 0.20 ER + 0.10 CO + 0.10 AU` | All tested keys *(Invariant)* | `1.0000` | `0.8333` | `1.0000` | `0.9091` | `0` (`0.00%`) |

#### Table VII: Three-Key Deterministic Tie-Breaking Sensitivity Analysis (`K1` Tied Across Cutoff on `4/6` Jobs)

| Method | Tie-Breaker Key | Macro `P@5` | Macro `R@5` | Macro `NDCG@5` | Macro `F1@5` | Top-5 KW/CW Intrusions |
|---|---|---:|---:|---:|---:|---:|
| `B1_keyword` | Original Executed `(-score, resume_id)` *(Ascending)* | `1.0000` | `0.8333` | `1.0000` | `0.9091` | `0` |
| `B1_keyword` | Alt. Hash Sensitivity `(-score, sha256(resume_id))` *(Post-Hoc)* | `0.9333` | `0.7778` | `0.8739` | `0.8485` | `2` |
| `B1_keyword` | Adversarial Desc `(-score, -int(resume_id[2:]))` *(Reversed)* | `0.8667` | `0.7222` | `0.6245` | `0.7879` | `4` |
| `B2_weighted_keyword` | Original Executed `(-score, resume_id)` *(Ascending)* | `1.0000` | `0.8333` | `1.0000` | `0.9091` | `0` |
| `B2_weighted_keyword` | Alt. Hash Sensitivity `(-score, sha256(resume_id))` *(Post-Hoc)* | `0.9333` | `0.7778` | `0.8739` | `0.8485` | `2` |
| `B2_weighted_keyword` | Adversarial Desc `(-score, -int(resume_id[2:]))` *(Reversed)* | `0.8667` | `0.7222` | `0.6245` | `0.7879` | `4` |
| `B3_tfidf` .. `D_full_ctfs` | All `3` Keys *(Zero Top-5 Score Collisions)* | Invariant | Invariant | Invariant | Invariant | Invariant |

*(Because `K1` tied `S1` at Rank `#1` on `JH1, JH2, JH5` and tied `G1/G2/C1` across Ranks `3–6` on `JH3`, discrete exact-keyword scores ranged across `[0.8667, 1.0000]` `P@5` and `[0, 4]` keyword intrusions strictly from tie ordering.)*

#### Table VIII: Coupled Sub-Ensemble Archetype Mean Ranks (`Scores`) & `ER` Full-List Rank Shifts (`A → B → C → D`)

| Target-Domain Archetype (`Rel`) | `A: JF Only` Rank (`Score`) | `B: JF+SE` Rank (`Score`) | `C: JF+SE+ER` Rank (`Score`) | `D: Full CTFS` Rank (`Score`) | Observed Shift (`B → C → D`) |
|---|---:|---:|---:|---:|---|
| `S1_ExperiencedRich` (`2`) | `2.50` (`85.87`) | `1.00` (`89.20`) | `1.00` (`91.39`) | `1.00` (`93.11`) | Rank `#1` on `6/6` jobs (`B, C, D`) |
| `S2_ExperiencedConcise` (`2`) | `2.00` (`85.90`) | `2.00` (`86.79`) | `2.00` (`89.49`) | `2.00` (`90.26`) | Rank `#2` on `6/6` jobs (`B, C, D`) |
| `C1_CareerChanger` (`1`) | `3.67` (`84.68`) | `4.00` (`77.96`) | `3.17` (`82.19`) | `3.17` (`85.11`) | Shifts `4 → 3` over `G1` on `JH1,2,3,5,6` |
| `G1_StrongGrad_InternProj` (`1`; `2` on `JH4`) | `2.17` (`85.55`) | `3.00` (`81.15`) | `3.83` (`77.11`) | `3.83` (`81.69`) | Shifts `3 → 4` on `5` jobs; holds Top-3 on `JH4` |
| `G2_Grad_ProjectsOnly` (`1`) | `4.67` (`83.91`) | `5.00` (`76.18`) | `5.00` (`72.82`) | `5.00` (`76.92`) | Holds Rank `#5` across `B, C, D` |
| `M1_MidPartial` (`1`) | `8.00` (`57.23`) | `6.33` (`50.14`) | `6.00` (`54.27`) | `6.00` (`62.08`) | Shifts to Rank `#6` on `6/6` jobs (`8 → 6` on `JH2`) |
| `K1_KeywordStuffed` (`0`) | `6.17` (`75.11`) | `8.17` (`43.81`) | `12.67` (`32.86`) | `23.67` (`35.43`) | Drops `8.17 → 12.67 → 23.67` |
| `W1_CourseworkOnly` (`0`) | `6.83` (`71.62`) | `8.67` (`42.47`) | `12.67` (`31.85`) | `24.00` (`35.68`) | Drops `8.67 → 12.67 → 24.00` |

*Individual Rank-Shift Verification (`B → C`):* Although Top-5 aggregate metrics stayed invariant at `1.0000` (`B` vs. `C`) because `S1`/`S2` held Top-2 and Rank 3–4 swaps (`C1 ↔ G1`) occurred within `Grade 1`, including `ER` altered **`36–41` out of `50` candidate ranks per job** (`JH1: 38/50`, `JH2: 40/50`, `JH3: 36/50`, `JH4: 41/50`, `JH5: 40/50`, `JH6: 38/50`), moving `M1` to Rank `#6` across all `6` jobs and dropping `K1`/`W1` to `12.67`. All shifts remain **coupled outcomes** of pillar addition and weight redistribution (`JF`: `100% → 58.33% → 43.75% → 35.00%`).

#### Table IX: Stage 2 Computational Latency — Pairwise (`n = 1,500`) vs. Trial-Average (`N = 5`)

| Method | Pair Mean ± Std (`ms/pair`, `n=1,500`) | Individual Pair Min / Max (`ms/pair`) | Trial Total Mean ± Std (`ms`, `N=5`) | Trial Total Min / Max (`ms`) | Trial-Avg Min / Max (`ms/pair`, `total/300`) |
|---|---:|---:|---:|---:|---:|
| `B1_keyword` | `0.012 ± 0.005` | `0.007 / 0.082` | `3.66 ± 1.08` | `3.02 / 5.56` | `0.010 / 0.019` |
| `B2_weighted_keyword` | `0.016 ± 0.007` | `0.010 / 0.108` | `4.77 ± 1.39` | `3.99 / 7.23` | `0.013 / 0.024` |
| `B3_tfidf` | `2.978 ± 1.054` | `1.876 / 9.109` | `893.41 ± 283.17` | `740.60 / 1,395.63` | `2.469 / 4.652` |
| `B4_semantic` | `43.584 ± 26.651` | `18.712 / 362.049` | `13,075.20 ± 5,023.72` | `10,477.02 / 22,029.01` | `34.923 / 73.430` |
| `B5_weighted_semantic` | `180.757 ± 120.677` | `25.423 / 900.339` | `54,227.14 ± 22,390.31` | `42,947.89 / 94,119.36` | `143.160 / 313.731` |
| `A_jf_only` *(incl. internal `ER`)* | `241.319 ± 148.246` | `66.789 / 1,185.877` | `72,395.61 ± 28,648.05` | `57,940.58 / 123,454.67` | `193.135 / 411.516` |
| `B_jf_se` *(shared `dt_ab`)* | `815.180 ± 620.057` | `137.617 / 5,699.227` | `244,553.89 ± 96,352.65` | `196,357.52 / 416,226.97` | `654.525 / 1,387.423` |
| `C_jf_se_er` *(shared `dt_ab`)* | `815.180 ± 620.057` | `137.617 / 5,699.227` | `244,553.89 ± 96,352.65` | `196,357.52 / 416,226.97` | `654.525 / 1,387.423` |
| `D_full_ctfs` | `815.240 ± 620.072` | `137.650 / 5,699.325` | `244,572.07 ± 96,357.70` | `196,373.14 / 416,254.10` | `654.577 / 1,387.514` |

*Five-Trial & Steady-State Reconciliation (`D_full_ctfs`):* Five 1-decimal stdout totals (`416,254.1`, `216,539.2`, `196,573.1`, `196,373.1`, `197,120.7` ms) average `244,572.04 ± 96,357.71 ms` (`815.240 ms/pair`), reconciling to `0.03 ms` with JSON's 2-decimal-rounded trial mean (`244,572.07 ms`, `Trial 4 = 196,373.14 ms`). Steady-state **`Trials 3–5`** (`n = 900` pairs) averaged **`196,688.97 ± 387.03 ms`** (`655.63 ms/pair`) vs. cold/contended `Trial 1` (`1,387.514 ms/pair`). Across all `9` methods, `B` and `C` share an identical non-independent `dt_ab` measurement.

---

## 6. Threats to Validity

1. **Construct Validity:**
   - *"Trust"* and *`AU`* measure structural resume completeness and internal cross-section corroboration, **not** true candidate competence or external document authenticity (well-formatted fabricated resumes still score high on `AU`).
   - Hard-threshold fairness metrics (`DPD`, `EOD` at `60.0`) assume binary selection cutoffs, whereas CTFS operates primarily as a continuous ranking decision-support aid.
2. **Internal Validity:**
   - `TrustHire-Bench-v1.1` was inspected to diagnose entry-level ranking failures before refining `JF`, `ER`, `SE`, `CO`, `AU`, and `jd_parser.py`, creating circular optimization risk on those 20 synthetic pairs; meanwhile Stage 2 (`TrustHire-Rank-Holdout-v1`) uses an author-constructed rubric sharing `RELATED_CLUSTERS`, `practical_skills` filtering, and duration thresholds with `JF`/`SE`/`ER` (**synthetic ground-truth construct coupling**).
   - Heuristic parameters (`1.00..0.45`, `0.55/0.29/0.10/0.06`, `0.75/0.20/0.05`, `0.45/0.55`, `0.50` equiv cap) were chosen analytically rather than fitted on held-out training data; furthermore, normalized Stage 2 sub-ensembles (`0.35`, `0.60`, `0.80`, `1.00`) alter both active components and relative pillar weights (`JF`: `100% → 58.33% → 43.75% → 35.00%`), preventing causal attribution to single components.
   - **Post-Hoc Tie-Breaking Sensitivity:** Stage 2 protocol sorted by `(-score, resume_id)`, whose numeric sequence correlated with archetypes (`S1..W1`); `sha256(resume_id)` was added post-hoc as a deterministic sensitivity check—neither key was pre-registered as or is claimed to be statistically neutral.
   - **Top-5 Metric Saturation:** Having `6` positive resumes per Stage 2 job caps `Recall@5` at `0.8333` (`F1@5` at `0.9091`) and saturates `Precision@5` / `NDCG@5` at `1.0000` once `Ablation B` places distractors below Rank 5, masking deep rank shifts in `C` and `D`.
   - **Shared Timing Instrumentation & CPU Variance:** In Stage 2 logging, `Ablation A` includes internal `ER` computation, `Ablation B` and `Ablation C` share identical non-independent `dt_ab` runtime measurements (`815.180 ms/pair`), and a narrow 5-pair warm-up left `Trial 1` (`416.25 s`) `2.12×` slower than steady-state `Trials 3–5` (`196.69 s`), inflating full 5-trial `std` (`± 620.072 ms`) and `max` (`5,699.325 ms`).
   - Small qualified subgroup sizes ($n=5$, $n=3$) induce coarse discrete variance in `EOD`.
   - Role-level text pooling (`H4 — Agile`), global `has_direct_hit` (`H4 — JavaScript`), and English section-header reliance (`Experience` required for work duration) create parser/verifier boundary errors.
3. **External Validity:**
   - All empirical datasets/sweeps (`Bench-v1.1`, `Evidence-Holdout-v1`, `Rank-Holdout-v1`, `C1–C7`) are **synthetic author-constructed technical/software cohorts**; findings **do not generalize** to real-world multi-page resumes, non-CS professions, noisy OCR layouts, real hiring populations, unproven fairness parity, or general superiority over keyword matching.

---

## 7. Future Work

1. Collect IRB-approved, anonymized **independent human-annotated ranking and evidence datasets** ($n \ge 500$, multi-annotator $\kappa$) across non-CS and heterogeneous professions, eliminating author-rubric construct coupling.
2. Evaluate **more diverse real-world resume formats**, including multi-column PDF layouts, degraded OCR scans, non-English/multilingual CVs, and implicit employment section headers.
3. Conduct **strictly controlled component ablations** holding non-target pillar weights fixed (or systematically optimizing weights on a dedicated validation split) alongside tuned BM25/semantic baselines to separate component additions from weight redistribution.
4. Perform **independent runtime profiling** that isolates `JF` and `ER` timers, warms all cohorts before timed trials, caches/batches snippet embeddings in `verifier.py`, and compares CPU vs. GPU inference scaling.
5. Execute **larger-scale fairness evaluations** with consented demographic annotations across hundreds of resumes per subgroup, paired with algorithmic bias-mitigation experiments beyond rule-based alerts.

---

## 8. Cross-Report Consistency Verification

| Parameter / Result Checked | Source Artifact | Alignment Document |
|---|---|---|
| `CTFS` Weights (`0.35, 0.25, 0.20, 0.10, 0.10`) | [CTFS_COMPONENT_IMPROVEMENT_REPORT.md](file:///c:/Users/smile/Desktop/trusthire/CTFS_COMPONENT_IMPROVEMENT_REPORT.md) | Exact match |
| `JF` Weights (`0.55, 0.29, 0.10, 0.06`), `M_req` (`0.78, 0.17, 0.05`) | [latest_evaluation_results.json](file:///c:/Users/smile/Desktop/trusthire/datasets/latest_evaluation_results.json), [matcher.py](file:///c:/Users/smile/Desktop/trusthire/backend/matching/matcher.py#L203-L312) | Exact match |
| `Bench-v1.1` Ranking & Latency (`0.01 / 2.34 / 31.32 / 492.87 ms`) | [latest_evaluation_results.json](file:///c:/Users/smile/Desktop/trusthire/datasets/latest_evaluation_results.json), [FINAL_PARSER_CORRECTION_REPORT.md](file:///c:/Users/smile/Desktop/trusthire/FINAL_PARSER_CORRECTION_REPORT.md) | Exact match |
| Evidence Holdout (`n=73`: `70/73 = 0.9589`, `Macro-F1=0.9307`) | [INDEPENDENT_EVIDENCE_VALIDATION_REPORT.md](file:///c:/Users/smile/Desktop/trusthire/INDEPENDENT_EVIDENCE_VALIDATION_REPORT.md), [evidence_holdout_results.json](file:///c:/Users/smile/Desktop/trusthire/datasets/evidence_holdout_results.json) | Exact match |
| Stage 2 Holdout (`300` pairs, `SHA-256: 76a260b...4bec1841`, `N=5` trials) | [RANKING_HOLDOUT_AND_ABLATION_PROTOCOL.md](file:///c:/Users/smile/Desktop/trusthire/RANKING_HOLDOUT_AND_ABLATION_PROTOCOL.md), [RANKING_HOLDOUT_ABLATION_RESULTS.md](file:///c:/Users/smile/Desktop/trusthire/RANKING_HOLDOUT_ABLATION_RESULTS.md), [ranking_holdout_results.json](file:///c:/Users/smile/Desktop/trusthire/datasets/ranking_holdout_results.json) | Exact match |
| Stage 2 Audit, Tie Sensitivity (`B1/B2`), `B/C` Shared Timer & Steady-State (`196.69 s`) | [STAGE2_METHODOLOGY_AUDIT.md](file:///c:/Users/smile/Desktop/trusthire/STAGE2_METHODOLOGY_AUDIT.md), [STAGE2_IEEE_REPORTING_PACKAGE_FINAL.md](file:///c:/Users/smile/Desktop/trusthire/STAGE2_IEEE_REPORTING_PACKAGE_FINAL.md) | Exact match |
| Fairness (`DPD=0.0000, EOD=0.2667, FPR=0.0`, denoms `5` & `3`) | [latest_evaluation_results.json](file:///c:/Users/smile/Desktop/trusthire/datasets/latest_evaluation_results.json), [benchmark_dataset.json](file:///c:/Users/smile/Desktop/trusthire/datasets/benchmark_dataset.json) | Exact match |
| Post-Fix Edge Diagnostics (`C1–C7`, pre-fix `min_exp=1.0` omitted) | [FINAL_PARSER_CORRECTION_REPORT.md](file:///c:/Users/smile/Desktop/trusthire/FINAL_PARSER_CORRECTION_REPORT.md) | Exact match |
| Software Verification (`29/29` pytest, `3/3` Vitest exit `0`, `2387` build) | [FINAL_PARSER_CORRECTION_REPORT.md](file:///c:/Users/smile/Desktop/trusthire/FINAL_PARSER_CORRECTION_REPORT.md) | Exact match |

---

## 9. Author Confirmation & Outstanding Research Gaps

Before drafting the final two-column IEEEtran PDF, the following gaps require author input or new experiments:
1. **Authors, Affiliations, Venue & Verified References:** Author list, institutional emails, target IEEE conference/journal, and exact BibTeX/DOIs for Table I and inline citations.
2. **Historical vs. Current `JF` Formula Note (`Section 3.3` & Table II):** Explicit confirmation that retaining `JF = 0.55 M_req + 0.29 S + 0.10 T + 0.06 ED` matches post-improvement code while labeling the Phase 2 `0.47 / 0.35 / 0.12 / 0.06` formula (`EXPERIMENTAL_BENCHMARK_REPORT.md`) strictly as the historical pre-fix Table II baseline meets manuscript conventions.
3. **Hardware-Normalized GPU / Complexity Profiling:** Formal transformer FLOPs, peak memory usage, and GPU latency sweeps (Stage 2 logged CPU-only hardware metadata and 5-trial `all-MiniLM-L6-v2` variance, plus independent `B`/`C` timer decoupling for future runs).
4. **External Real-World Cohorts & Fairness:** IRB-approved human-annotated datasets with real demographic labels (replacing synthetic author-constructed datasets).
5. **Governance / Ethics Statement:** Confirmation of institutional exemption / synthetic-only non-PII protocol (or IRB approval if future real data is added).
