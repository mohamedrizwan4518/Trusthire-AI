# TRUSTHIRE AI — ENTRY-LEVEL CANDIDATE RANKING ANALYSIS

**Date:** 2026-12-19  
**Branch:** `critical-audit-remediation`  
**Status:** Diagnostic Analysis Only (No Scoring, Fairness, Dataset, or Paper Files Modified)  
**Primary Inspected Modules:** [matcher.py](file:///c:/Users/smile/Desktop/trusthire/backend/matching/matcher.py), [ctfs_engine.py](file:///c:/Users/smile/Desktop/trusthire/backend/scoring/ctfs_engine.py), [verifier.py](file:///c:/Users/smile/Desktop/trusthire/backend/evidence/verifier.py), [jd_parser.py](file:///c:/Users/smile/Desktop/trusthire/backend/nlp/jd_parser.py), [resume_parser.py](file:///c:/Users/smile/Desktop/trusthire/backend/nlp/resume_parser.py), [evaluation_service.py](file:///c:/Users/smile/Desktop/trusthire/backend/services/evaluation_service.py), [analysis_service.py](file:///c:/Users/smile/Desktop/trusthire/backend/services/analysis_service.py)

---

## 1. Executive Summary

On `TrustHire-Bench-v1.1` (`10` resumes × `2` jobs = `20` pairs), the Keyword, TF-IDF, and Semantic baselines each achieve **`Recall@5 = 1.0000`** (`Precision@5 = 0.8000`), whereas TrustHire AI's CTFS ranking achieves **`Recall@5 = 0.7500`** (`Precision@5 = 0.6000`, `NDCG@5 = 0.9260`).

Live execution against both the benchmark pipeline (`evaluation_service.py`, where `raw_text` is omitted from `parse_job_description` output) and the database evaluation path (`analysis_service.py`, where `raw_text` is passed) confirms that **the entry-level ranking inversion persists in both code paths**:

- On **`J1` (Machine Learning Engineer, `2+` years required)**, fresh graduate **`R9`** (`0.0` years work experience, **`100.0%`** mandatory ML skills, `JF = 66.52` / `68.26`) ranks **#6** (outside the Top-5 shortlist), behind two experienced Full-Stack Web Developers (**`R5`** and **`R6`**) who match **`0.0%`** of mandatory ML skills (`Mand = 0.0%`).
- On **`J2` (Full-Stack TypeScript Engineer, `2+` years required)**, fresh graduate **`R10`** (`0.0` years work experience, **`100.0%`** mandatory TypeScript/React/Node.js/PostgreSQL skills, `JF = 63.77` / `65.46`) ranks **#7** behind **three** unrelated candidates (**`R1`**, **`R2`**, **`R3`**) whose mandatory matches are `0.0%`, `20.0%`, and `0.0%`.

Six interacting root causes explain why domain-irrelevant experienced candidates consistently outrank qualified `0`-year graduates:
1. **Diluted Mandatory-Skill Leverage (`10.69%` max CTFS swing)** inside the `0.35 * JF` hierarchy.
2. **Domain-Blind Duration Floor (`50%` of `ER`)** plus missing `raw_text` / empty `responsibilities` in `parse_job_description`.
3. **Exclusion of `internships` and `certifications`** from Experience Relevance (`ER`) text and Authenticity Signals (`AU`).
4. **Domain-Blind Unweighted Skill Evidence Averaging (`SE`, `25%` CTFS)** inflating off-domain experienced candidates (`SE = 53.37` for `R5` vs `26.60` for `R9` on `J1`).
5. **Consistency (`CO`) & Structure Penalties on Fresh Graduates** despite an intended non-penalty policy.
6. **Absence of a Mandatory-Skill Sufficiency Floor / Domain Gate** in linear additive CTFS aggregation.

---

## 2. Root Causes (Code & Mathematical Diagnosis)

### 2.1 Diluted Mandatory-Skill Leverage (`10.69%` Max CTFS Swing)

CTFS combines five pillars linearly ([ctfs_engine.py](file:///c:/Users/smile/Desktop/trusthire/backend/scoring/ctfs_engine.py#L6-L12), [matcher.py](file:///c:/Users/smile/Desktop/trusthire/backend/matching/matcher.py#L187-L194), [matcher.py](file:///c:/Users/smile/Desktop/trusthire/backend/matching/matcher.py#L253-L259)):

$$\text{CTFS} = 0.35\,\text{JF} + 0.25\,\text{SE} + 0.20\,\text{ER} + 0.10\,\text{CO} + 0.10\,\text{AU}$$

$$\text{JF} = 0.47\,M_{\text{req}} + 0.35\,S_{\text{sem}} + 0.12\,S_{\text{tfidf}} + 0.06\,\text{ED}$$

$$M_{\text{req}} = \frac{0.65\,M_{\text{mand}} + 0.25\,M_{\text{pref}} + 0.10\,M_{\text{opt}}}{0.65 + 0.25 + 0.10}$$

When all three requirement tiers exist (as in `J1` and `J2`), the effective CTFS weight of meeting **100% vs. 0% of Mandatory Skills** is only:

$$W_{\text{mand}}^{\text{CTFS}} = 0.35 \times 0.47 \times 0.65 = 0.106925 \approx \mathbf{10.69\%}$$

*(Even without optional skills, $0.35 \times 0.47 \times (0.65/0.90) = 11.88\%$.)*  
Meanwhile, an out-of-domain candidate with `≥2` years of unrelated employment earns roughly **`35–42` CTFS points** from `ER + CO + AU + SE(unrelated work skills)`, completely overpowering a `10.69`-point mandatory-skill gap.

---

### 2.2 Domain-Blind Duration Weight & Missing `raw_text` in Experience Relevance (`ER`, `20%`)

In `_compute_experience_relevance` ([matcher.py](file:///c:/Users/smile/Desktop/trusthire/backend/matching/matcher.py#L75-L105)):

```python
if min_years <= 0:
    duration_score = 1.0 if candidate_years > 0 or candidate_exp_text.strip() else 0.7
else:
    duration_score = min(1.0, candidate_years / min_years)
...
rel = 0.50 * duration_score + 0.50 * min(1.0, sem * 1.25)
```

1. **Domain-blind `duration_score`:** `total_experience_years` counts total years in *any* role (e.g., Full-Stack Web Engineering or Operations). When `min_years = 2.0`, any `≥2`-year candidate starts with `0.50 × 1.00 = 50.0` ER points (**`+10.00` CTFS points**) even if they have `0%` overlap with the target domain. A `0`-year graduate receives `duration_score = 0.0`, losing all `50` duration-side ER points regardless of project or internship quality.
2. **Silent `jd_resp_text = ""` bug in `parse_job_description` ([jd_parser.py](file:///c:/Users/smile/Desktop/trusthire/backend/nlp/jd_parser.py#L107-L124) vs. [matcher.py](file:///c:/Users/smile/Desktop/trusthire/backend/matching/matcher.py#L238)):**
   - `matcher.py` computes `jd_resp_text = " ".join(job_data.get("responsibilities", [])) or job_data.get("raw_text", "")`.
   - However, `parse_job_description()` **does not include `"raw_text"`** in its returned dictionary, and JDs without explicit `Responsibilities:` headers (including both `J1` and `J2`) produce `responsibilities = []`.
   - Because [evaluation_service.py](file:///c:/Users/smile/Desktop/trusthire/backend/services/evaluation_service.py#L136) passes `parse_job_description(job["raw_text"])` directly into `evaluate_candidate_job_match`, `jd_resp_text` evaluates to `""`, forcing `sem = 0.0`. Thus on `TrustHire-Bench-v1.1` (`evaluation_service` path), `ER` reduces strictly to `50.0 * duration_score` (`50.00` for any `≥2`-year candidate, `0.00` for `R9`/`R10`).
   - Even when `"raw_text"` **is** attached (as done in [analysis_service.py](file:///c:/Users/smile/Desktop/trusthire/backend/services/analysis_service.py#L46-L61) via `_job_to_dict`), `R9` only reaches `ER = 15.18` vs. `R5 = 63.69` (`-9.70` CTFS gap), so `R9` still finishes #6 and `R10` #7 (`Recall@5 = 0.7500` in both modes).

---

### 2.3 Exclusion of `internships` and `certifications` from `ER` and `AU`

| Signal | Included Sections | Excluded Sections | Code Location |
|---|---|---|---|
| `cand_exp_text` (`ER` semantic side) | `experience`, `projects` | **`internships`**, **`certifications`** | [matcher.py](file:///c:/Users/smile/Desktop/trusthire/backend/matching/matcher.py#L223-L237) |
| `AU` Anchor #4 (`completeness`) | `experience` or `projects` | **`internships`**, **`certifications`** | [ctfs_engine.py](file:///c:/Users/smile/Desktop/trusthire/backend/scoring/ctfs_engine.py#L64-L70) |
| `AU` `artifacts` (`specificity`) | `experience.responsibilities`, `projects.description` | **`internships`**, **`certifications`** | [ctfs_engine.py](file:///c:/Users/smile/Desktop/trusthire/backend/scoring/ctfs_engine.py#L72-L79) |

Consequences observed in testing:
- In `TrustHire-Bench-v1.1`, `R9` (1 project + 2 certifications, 0 work experience) gets `AU = 46.40` and `R10` (1 project + 1 certification) gets `AU = 44.00`, whereas out-of-domain `R5` gets `75.07` and `R1` gets `90.00` (aided by `detailed_artifacts / 3.0`, where 1 project caps specificity at `0.333`, and `word_count < 50` lowers `structure_sanity` on concise single-project grad resumes).
- In synthetic testing, a graduate with **1 internship + 1 project + 2 certifications** (`G_StrongGrad_DatedIntern`) received a lower `AU` (**`73.33`**) than a graduate with **2 projects + 1 certification and no internship** (`G_ProjectsOnlyGrad`, `AU = 86.67`) solely because internship bullets are omitted from `artifacts`.
- Additionally, in [resume_parser.py](file:///c:/Users/smile/Desktop/trusthire/backend/nlp/resume_parser.py#L260-L262), when the `Experience` section is empty, `_estimate_duration_years(text)` falls back across the **entire resume text**—crediting `0.5` years if an internship includes month-year dates (`Jan 2025 - Jun 2025`), `0.0` if undated (as in `R2`), and potentially miscounting `Education` year ranges if formatted as `2021 - 2025`.

---

### 2.4 Domain-Blind Unweighted Averaging in Skill Evidence (`SE`, `25%`)

Both [evaluation_service.py](file:///c:/Users/smile/Desktop/trusthire/backend/services/evaluation_service.py#L162-L166) and [analysis_service.py](file:///c:/Users/smile/Desktop/trusthire/backend/services/analysis_service.py#L97-L103) pass:

$$\text{skills\_to\_evaluate} = \text{mandatory} \cup \text{preferred} \cup \text{candidate\_claimed\_skills}$$

`evaluate_skill_evidence` ([verifier.py](file:///c:/Users/smile/Desktop/trusthire/backend/evidence/verifier.py#L232-L236)) then computes `overall_se_score` as a flat unweighted arithmetic mean across **all** items in `skills_to_evaluate` — including off-domain skills the job never asked for!

Because `EVIDENCE_SOURCE_WEIGHTS` caps projects (`0.74`), certifications (`0.66`), and education (`0.45`) below `work_experience` (`1.00`):
- On `J1` (ML Engineer), **`R5`** (`0.0%` ML mandatory skills) brings **5 unrequested web skills** (`TypeScript=92.0`, `React=93.6`, `Node.js=94.0`, `JavaScript=88.1`, `Tailwind CSS=91.7`) plus 2 preferred overlaps (`PostgreSQL=88.2`, `Docker=92.8`) backed by `work_experience`. Averaged over 12 skills (5 at `0.0`, 7 at `88.1–94.0`), `R5` achieves **`SE = 53.37`** (`+13.34` CTFS points).
- **`R9`** (`100.0%` ML mandatory skills) is evaluated on 8 skills, capped by project/cert/education weights (`Scikit-learn=64.9`, `TensorFlow=55.4`, `Docker=54.9`, `NLP=37.6`) and 4 unverified claims (`Python`, `PyTorch`, `FastAPI`, `PostgreSQL` = `0.0`), yielding **`SE = 26.60`** (`+6.65` CTFS points).
- Thus, on `SE` (`25%` of CTFS), an irrelevant web developer beats a domain-aligned graduate by **`+26.77` SE points (`+6.69` CTFS points)**.

---

### 2.5 Consistency (`CO`, `10%`) Structural Penalty & Off-Domain Inflation

In `_compute_consistency_score` ([ctfs_engine.py](file:///c:/Users/smile/Desktop/trusthire/backend/scoring/ctfs_engine.py#L28-L43)):
1. Despite the inline comment *"Never penalize missing work history as inconsistency if projects/education exist"*, `timeline_integrity` is set to **`0.8`** when `experience` is empty vs **`1.0`** when `experience` has dated entries—an automatic **`-8.0` CO point (`-0.80` CTFS)** penalty for fresh graduates.
2. `skill_evidence_ratio` checks how many of the candidate's *own* claimed skills have `evidence_score >= 20.0`, completely independent of job relevance. Thus `R5` (`CO = 100.00` on `J1`) and `R1` (`CO = 100.00` on `J2`) receive perfect consistency scores on jobs they do not qualify for, while `R9` (`72.00`) and `R10` (`62.00`) lose `2.80–3.80` CTFS points.

---

### 2.6 Missing Mandatory-Skill Floor / Domain Gate

Because CTFS is purely an additive linear weighted sum, `Mand = 0.0%` imposes zero multiplicative damping on `ER`, `SE`, `CO`, or `AU`. Any candidate with `≥2` years of documented work in an arbitrary software stack enters every job's ranking with a baseline CTFS of **`~42–55`**.

---

## 3. Benchmark Candidate Score Comparisons (`TrustHire-Bench-v1.1`)

The tables below report **live executed outputs** (using `all-MiniLM-L6-v2`) under both the `evaluation_service.py` path (`raw_text` omitted) and the `analysis_service.py` DB path (`raw_text` included).

### 3.1 Job `J1`: Machine Learning Engineer (`min_exp = 2.0`)
*Mandatory (`4`): `Natural Language Processing`, `Scikit-learn`, `PyTorch`, `Python` | Preferred (`3`): `PostgreSQL`, `FastAPI`, `Docker`*

#### Without `raw_text` (`evaluation_service.py` path — `P@5=0.6000`, `R@5=0.7500`, `NDCG@5=0.9260`)
| Rank | Resume | Rel | Yrs | CTFS | JF (0.35) | SE (0.25) | ER (0.20) | CO (0.10) | AU (0.10) | Mand % | Pref % | Sem % |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | `R1` | 2 | 3.0 | **74.33** | 72.02 | 80.49 | 50.00 | 100.00 | 90.00 | 100.0% | 66.7% | 63.5% |
| 2 | `R2` | 2 | 4.0 | **65.86** | 69.92 | 58.33 | 50.00 | 91.43 | 76.67 | 100.0% | 33.3% | 68.6% |
| 3 | `R3` | 1 | 2.0 | **53.30** | 56.17 | 37.36 | 50.00 | 82.86 | 60.13 | 75.0% | 33.3% | 59.7% |
| 4 | **`R5`** *(Web Dev)* | **0** | 3.0 | **51.64** | 30.84 | **53.37** | **50.00** | **100.00** | **75.07** | **0.0%** | 66.7% | 49.3% |
| 5 | **`R6`** *(Web Dev)* | **0** | 4.0 | **45.54** | 28.48 | 41.49 | **50.00** | 91.43 | 60.53 | **0.0%** | 50.0% | 48.1% |
| **6** | **`R9`** *(ML Grad)* | **1** | **0.0** | **41.77** | **66.52** | **26.60** | **0.00** | 72.00 | 46.40 | **100.0%** | 33.3% | 61.2% |
| 7 | `R8` | 0 | 3.0 | **41.67** | 30.32 | 27.63 | 50.00 | 85.00 | 56.53 | 25.0% | 16.7% | 42.7% |
| 8 | `R7` | 0 | 2.0 | **41.04** | 19.86 | 33.42 | 50.00 | 100.00 | 57.33 | 0.0% | 0.0% | 41.2% |
| 9 | `R4` *(Skills only)* | 0 | 0.0 | **29.92** | 65.59 | 0.00 | 0.00 | 32.00 | 37.60 | 87.5% | 66.7% | 60.5% |
| 10 | `R10` | 0 | 0.0 | **22.48** | 24.66 | 12.99 | 0.00 | 62.00 | 44.00 | 0.0% | 33.3% | 43.0% |

#### With `raw_text` (`analysis_service.py` DB path — `P@5=0.6000`, `R@5=0.7500`, `NDCG@5=0.9260`)
| Rank | Resume | Rel | Yrs | CTFS | JF | SE | ER | CO | AU | Mand % |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 4 | **`R5`** *(Web Dev)* | **0** | 3.0 | **54.43** | 30.98 | 53.37 | **63.69** | 100.00 | 75.07 | **0.0%** |
| 5 | **`R6`** *(Web Dev)* | **0** | 4.0 | **48.91** | 28.44 | 41.49 | **66.95** | 91.43 | 60.53 | **0.0%** |
| **6** | **`R9`** *(ML Grad)* | **1** | **0.0** | **45.42** | **68.26** | 26.60 | **15.18** | 72.00 | 46.40 | **100.0%** |

---

### 3.2 Job `J2`: Full-Stack TypeScript Engineer (`min_exp = 2.0`)
*Mandatory (`5`): `TypeScript`, `PostgreSQL`, `Node.js`, `React`, `JavaScript` | Preferred (`3`): `Tailwind CSS`, `Docker`, `CI/CD`*

#### Without `raw_text` (`P@5=0.6000`, `R@5=0.7500`, `NDCG@5=0.9260`)
| Rank | Resume | Rel | Yrs | CTFS | JF (0.35) | SE (0.25) | ER (0.20) | CO (0.10) | AU (0.10) | Mand % | Pref % | Sem % |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | `R5` | 2 | 3.0 | **73.22** | 73.44 | 80.05 | 50.00 | 100.00 | 75.07 | 100.0% | 83.3% | 69.1% |
| 2 | `R6` | 2 | 4.0 | **65.44** | 72.18 | 59.93 | 50.00 | 91.43 | 60.53 | 100.0% | 50.0% | 64.1% |
| 3 | `R7` | 1 | 2.0 | **49.90** | 42.78 | 36.76 | 50.00 | 100.00 | 57.33 | 60.0% | 0.0% | 51.7% |
| 4 | **`R1`** *(ML Eng)* | **0** | 3.0 | **47.78** | 20.81 | **46.00** | **50.00** | **100.00** | **90.00** | **0.0%** | 50.0% | 25.9% |
| 5 | **`R2`** *(ML Sci)* | **0** | 4.0 | **44.01** | 22.36 | 37.50 | **50.00** | 91.43 | 76.67 | **20.0%** | 0.0% | 29.9% |
| 6 | **`R3`** *(Data)* | **0** | 2.0 | **39.80** | 23.31 | 29.36 | **50.00** | 82.86 | 60.13 | **0.0%** | 50.0% | 34.6% |
| **7** | **`R10`** *(TS Grad)* | **1** | **0.0** | **37.79** | **63.77** | **19.48** | **0.00** | 62.00 | 44.00 | **100.0%** | 33.3% | 60.6% |
| 8 | `R8` | 0 | 3.0 | **36.40** | 18.54 | 23.03 | 50.00 | 85.00 | 56.53 | 10.0% | 0.0% | 27.6% |

#### With `raw_text` (`P@5=0.6000`, `R@5=0.7500`, `NDCG@5=0.9260`)
| Rank | Resume | Rel | Yrs | CTFS | JF | SE | ER | CO | AU | Mand % |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 4 | **`R1`** *(ML Eng)* | **0** | 3.0 | **50.55** | 23.58 | 46.00 | **59.00** | 100.00 | 90.00 | **0.0%** |
| 5 | **`R2`** *(ML Sci)* | **0** | 4.0 | **47.80** | 25.33 | 37.50 | **63.74** | 91.43 | 76.67 | **20.0%** |
| 6 | **`R3`** *(Data)* | **0** | 2.0 | **44.29** | 26.83 | 29.36 | **66.32** | 82.86 | 60.13 | **0.0%** |
| **7** | **`R10`** *(TS Grad)* | **1** | **0.0** | **44.12** | **65.46** | 19.48 | **28.68** | 62.00 | 44.00 | **100.0%** |

---

## 4. Example Ranking Failures (Component Contribution Audit)

Comparing `R9` vs. `R5` on `J1` (with `raw_text`) shows the exact weighted CTFS contribution (`weight × component`):

| CTFS Pillar | Weight | `R5` (Web Dev, `0%` ML Mand) | `R9` (ML Grad, `100%` ML Mand) | `R5 − R9` Weighted Delta | Primary Distortion |
|---|---:|---:|---:|---:|---|
| **`JF`** | 0.35 | `30.98 × 0.35 = 10.84` | `68.26 × 0.35 = 23.89` | **`-13.05`** | `R9` strongly wins on fit |
| **`SE`** | 0.25 | `53.37 × 0.25 = 13.34` | `26.60 × 0.25 = 6.65` | **`+6.69`** | `R5` boosted by 5 unrelated web skills |
| **`ER`** | 0.20 | `63.69 × 0.20 = 12.74` | `15.18 × 0.20 = 3.04` | **`+9.70`** | `R5` gets `+50` duration bonus + unrelated bullets |
| **`CO`** | 0.10 | `100.00 × 0.10 = 10.00` | `72.00 × 0.10 = 7.20` | **`+2.80`** | `R9` penalized `-8.0` for `0` work timeline + bare Python/PyTorch |
| **`AU`** | 0.10 | `75.07 × 0.10 = 7.51` | `46.40 × 0.10 = 4.64` | **`+2.87`** | Certs excluded; `1` project caps `specificity=0.333` |
| **Total CTFS** | **1.00** | **`54.43` (Rank 4)** | **`45.42` (Rank 6)** | **`+9.01`** | **Unqualified `R5` beats `R9` by `9.01` pts** |

*(Without `raw_text`, the gap widens further to `51.64 − 41.77 = +9.87` CTFS points.)*

---

## 5. Additional Synthetic Entry-Level Scenarios & Experience Threshold Sensitivity

To isolate how **internships, projects, certifications, coursework, and job experience requirements** interact, 6 synthetic candidates were evaluated against an `Applied ML Engineer` JD (with explicit `Responsibilities`, `raw_text`, `Required: Python, PyTorch, Scikit-learn, NLP`, `Preferred: FastAPI, Docker, PostgreSQL`, `Optional: Mentoring`) across `min_experience_years ∈ {0.0, 1.0, 2.0, 5.0}`:

| Candidate | Experience / Evidence Profile | Mand % | Pref % |
|---|---|---:|---:|
| `E_DomainExpert` | 3.0 yr ML Engineer using full stack | 100.0% | 100.0% |
| `G_StrongGrad_DatedIntern` | 6-mo dated ML Internship + 1 RAG Project + 2 Certs (`yrs=0.5` parsed) | 100.0% | 100.0% |
| `G_ProjectsOnlyGrad` | `0.0` yr; 2 ML Projects + 1 Cert (no internship) | 100.0% | 66.7% |
| `G_CourseworkOnlyGrad` | `0.0` yr; B.Tech coursework only (`Mand=100%` claimed, no projects) | 100.0% | 16.7% |
| `E_AdjacentDev` | 4.0 yr Java/Spring Boot Backend Eng + Python scripting + 1 Java Project | **25.0%** | 50.0% |
| `E_SeniorUnrelated` | 5.0 yr Operations Analyst + Power BI + SQL + Python/Docker keywords | **25.0%** | 50.0% |

### Observed Scores Across JD Experience Thresholds

| Candidate (`yrs`) | `min_exp = 0.0` CTFS (`ER`) | `min_exp = 1.0` CTFS (`ER`) | `min_exp = 2.0` CTFS (`ER`) | `min_exp = 5.0` CTFS (`ER`) |
|---|---:|---:|---:|---:|
| `E_DomainExpert` (`3.0`) | **86.13** (`97.73`) | **86.17** (`97.73`) | **86.14** (`97.73`) | **82.14** (`77.73`) |
| `G_StrongGrad_DatedIntern` (`0.5`) | **80.75** (`92.13`) | **75.79** (`67.13`) | **73.26** (`54.63`) | **71.77** (`47.13`) |
| `G_ProjectsOnlyGrad` (`0.0`) | **76.05** (`89.36`) | **66.06** (`39.36`) | **66.05** (`39.36`) | **66.04** (`39.36`) |
| `E_AdjacentDev` (`4.0`, `Mand=25%`) | **60.31** (`72.16`) | **60.24** (`72.16`) | **60.24** (`72.16`) | **58.26** (`62.16`) |
| `E_SeniorUnrelated` (`5.0`, `Mand=25%`) | **55.26** (`72.64`) | **55.20** (`72.64`) | **55.19** (`72.64`) | **55.20** (`72.64`) |
| `G_CourseworkOnlyGrad` (`0.0`) | **39.13** (`35.00`) | **32.10** (`0.00`) | **32.10** (`0.00`) | **32.09** (`0.00`) |

**Key Empirical Observations from Sensitivity Sweep:**
1. **Steepest Penalty at `min_exp: 0.0 → 1.0`:** Switching a JD from `0` to `1+` year drops `G_ProjectsOnlyGrad` by **`−9.99` CTFS points** (`76.05 → 66.06`) even though their technical skills (`JF = 73.48`) and evidence (`SE = 58.43`) are unchanged; their lead over the `25%`-mandatory `E_AdjacentDev` shrinks from **`+15.74` pts** to **`+5.82` pts** (and if the graduate has only 1 project + 1 cert like `R9`/`R10`, `ER` & `SE` drop further so `E_AdjacentDev` overtakes them).
2. **Dated Internships vs. Projects:** `G_StrongGrad_DatedIntern` outperformed `G_ProjectsOnlyGrad` largely because `DURATION_RANGE_RE` parsed `Jan 2025 - Jun 2025` as `0.5` years (`ER = 67.13` at `min_exp=1.0`, `54.63` at `min_exp=2.0`) and internship text yielded `SE = 71.70`, even though `AU` still dropped (`73.33` vs `86.67`) due to `artifacts` ignoring internships. Without dates on the internship header, `G_StrongGrad` loses all `duration_score`!
3. **Coursework-Only Graduates (`R4`, `G_CourseworkOnlyGrad`) vs. Evidence Filtering:** Notice `G_CourseworkOnlyGrad` has `JF = 67.69`, `Mand = 100%`, yet `SE = 0.00` (if coursework isn't in `Education` or mentions aren't matched) -> `CTFS = 32.10`–`39.13`. Crucially, TrustHire AI **should** distinguish verified-by-project graduates (`R9`, `R10`, `G_ProjectsOnlyGrad`) from bare keyword lists (`R4`), rather than inflating unsubstantiated resumes.

---

## 6. Potential Improvements *(Proposed Only — Not Yet Implemented)*

All proposals below preserve the top-level research formula $\text{CTFS} = 0.35\,\text{JF} + 0.25\,\text{SE} + 0.20\,\text{ER} + 0.10\,\text{CO} + 0.10\,\text{AU}$ while fixing the sub-component distortions identified above:

1. **Include `"raw_text"` in `parse_job_description()` Output:**
   - Ensure `jd_parser.py` attaches `"raw_text": raw_text` so `evaluation_service.py` and `/analysis/quick-preview` never collapse `ER` semantic alignment to `0.0` when `Responsibilities:` is absent.
2. **Compute `SE` Primarily Over Job-Required Skills (Mandatory-Weighted `SE`):**
   - Instead of an unweighted average across `mandatory + preferred + all_candidate_skills`, compute `SE` over the job's required skills (e.g., weighted `0.70` Mandatory / `0.30` Preferred/Optional) so unrelated skills (`React`, `Node.js` on an ML role) do not inflate `SE` for out-of-domain candidates.
3. **Gate Duration Credit by Domain Alignment in `ER` & Include `internships`:**
   - Add `internships` (and internship duration credit) into `cand_exp_text`, and gate `duration_score` by domain/semantic relevance (e.g., `effective_duration = duration_score * min(1.0, max(sem_domain, mandatory_ratio))` or equivalent alignment factor) so `4` years of unrelated experience cannot grant `50.0` free ER points. Also consider an entry-level project/internship equivalency when `min_years <= 2.0`.
4. **Add `internships` & `certifications` to `AU` Completeness and Artifacts, and Remove the `CO` `0.8` Fresh-Graduate Penalty:**
   - Recognize `internships` and `certifications` inside `_compute_authenticity_signals` (`completeness` anchor #4 and `artifacts`), and set `CO` `timeline_integrity = 1.0` when `experience` is empty but structured `projects`/`internships`/`education` are present.
5. **Strengthen `Mand` Weighting or Introduce a Transparent Mandatory-Fit Warning/Adjustment Inside `JF`:**
   - Increasing `req_skill_score` / mandatory share inside `JF`—or adding a transparent **Domain-Eligibility / Mandatory-Gap Flag** in UI explanations when `Mand < 50%`—prevents `0%`-mandatory experienced candidates from displacing qualified graduates in Top-5 shortlists. *(Weights/rules would be validated cleanly on a separate held-out evaluation split, never tuned on benchmark test labels alone.)*

---

## 7. Limitations

- **Small Benchmark Sample:** `TrustHire-Bench-v1.1` contains only `2` jobs (`J1`, `J2`) and `10` synthetic resumes (`2` entry-level graduates: `R9`, `R10`). Observed `Recall@5 = 0.7500` reflects these 2 test queries and does not establish population-wide failure rates across real ATS datasets.
- **Synthetic Sensitivity Scenarios:** The `6` additional candidates in Section 5 are synthetic resumes crafted specifically to probe threshold behavior (`0/1/2/5` years); real-world multi-page resumes will exhibit wider variance in parser extraction and section headers.
- **Parser Date Heuristic Coupling:** Fixing `total_experience_years` fallback in `resume_parser.py` (so `Education` date ranges are never counted as work years when `Experience` is empty) is also necessary alongside any `ER` improvement, otherwise grad duration behavior remains sensitive to date formatting.

---

*End of diagnostic analysis. Awaiting user approval before modifying any scoring, parsing, or matching logic.*
