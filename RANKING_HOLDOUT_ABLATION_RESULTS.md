# TRUSTHIRE AI — STAGE 2 RANKING HOLDOUT & CONTROLLED ABLATION RESULTS

**Date:** 2026-12-20  
**Branch:** `critical-audit-remediation`  
**Protocol Document:** [RANKING_HOLDOUT_AND_ABLATION_PROTOCOL.md](file:///c:/Users/smile/Desktop/trusthire/RANKING_HOLDOUT_AND_ABLATION_PROTOCOL.md)  
**Frozen Dataset (`50 × 6 = 300` Pairs):** [ranking_holdout_dataset.json](file:///c:/Users/smile/Desktop/trusthire/datasets/ranking_holdout_dataset.json) · **SHA-256:** `76a260b18bbbf25523d0bebf5ad34da2b126d39e9ebff967a782ca1a4bec1841`  
**Runner Script:** [evaluate_ranking_holdout_ablation.py](file:///c:/Users/smile/Desktop/trusthire/scripts/evaluate_ranking_holdout_ablation.py) · **Raw Output JSON:** [ranking_holdout_results.json](file:///c:/Users/smile/Desktop/trusthire/datasets/ranking_holdout_results.json)  
**Integrity Status:** Production code, CTFS weights (`0.35 / 0.25 / 0.20 / 0.10 / 0.10`), `JF` weights (`0.55 / 0.29 / 0.10 / 0.06`), `SE` tier weights, classifier thresholds, existing datasets (`TrustHire-Bench-v1.1`, `TrustHire-Evidence-Holdout-v1`), historical reports, and [IEEE_RESEARCH_PAPER_ALIGNMENT.md](file:///c:/Users/smile/Desktop/trusthire/documentation/IEEE_RESEARCH_PAPER_ALIGNMENT.md) were **not modified**.

---

## 1. Execution Environment & Timing Separation

- **Operating System:** `Windows-11-10.0.26300-SP0`
- **Python / Libraries:** Python `3.12.6`, `torch 2.15.0+cpu`, `sentence-transformers 3.3.1`, `scikit-learn 1.6.0`
- **Hardware:** `Intel64 Family 6 Model 154 Stepping 3, GenuineIntel` (`16` logical cores), `15.71 GB` total RAM, **GPU Available:** `False` (`None — CPU only`)
- **Embedding Model:** `sentence-transformers/all-MiniLM-L6-v2`
- **Timing Breakdown:**
  - One-time embedding model load time: **`768.50 ms`** *(excluded from pair inference timings)*
  - One-time dataset parsing (`50` resumes + `6` JDs): **`198.37 ms`** *(excluded from pair inference timings)*
  - Untimed warmup: `5` pairs executed prior to Trial 1
  - Timed passes: **`N = 5` full passes** across all **`300` pairs** (`1,500` pair observations per method; deterministic sort key `(-score, resume_id)`)

---

## 2. Dataset Integrity & Ground-Truth Summary (`TrustHire-Rank-Holdout-v1`)

All `300` graded relevance labels (`0`, `1`, `2`) are **author-constructed synthetic judgments** generated strictly from the Section 3.2 rubric **prior to any model execution** and locked via SHA-256 `76a260b18bbbf25523d0bebf5ad34da2b126d39e9ebff967a782ca1a4bec1841`:

| Job ID | Domain | Min Exp ($Y_{\min}$) | Grade 2 | Grade 1 | Grade 0 | Total Relevant ($\ge 1$) | Theoretical Max `Recall@5` |
|---|---|---:|---:|---:|---:|---:|---:|
| **`JH1`** | Applied ML & NLP | `2.0` | 2 | 4 | 44 | 6 | `0.8333` (`5/6`) |
| **`JH2`** | Full-Stack TypeScript | `2.0` | 2 | 4 | 44 | 6 | `0.8333` (`5/6`) |
| **`JH3`** | Cloud & DevOps | `3.0` | 2 | 4 | 44 | 6 | `0.8333` (`5/6`) |
| **`JH4`** | Data Engineering *(Entry-Level)* | `0.0` | 3 | 3 | 44 | 6 | `0.8333` (`5/6`) |
| **`JH5`** | Backend Microservices | `2.0` | 2 | 4 | 44 | 6 | `0.8333` (`5/6`) |
| **`JH6`** | Data Science & BI | `1.0` | 2 | 4 | 44 | 6 | `0.8333` (`5/6`) |

---

## 3. Macro-Averaged Ranking & Ablation Comparison (`5` Trials × `300` Pairs)

| Config | Macro `P@5` | Macro `R@5` *(Max 0.8333)* | Macro `NDCG@5` | Macro `F1@5` | Top-5 `KW`/`CW` Intrusions | Grads > Unrel. Seniors | Pair Latency Mean ± Std (`ms`) | Min / Max (`ms`) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **`B1` (Keyword)** | `1.0000`* | `0.8333`* | `1.0000`* | `0.9091`* | `0`* *(tied w/ S1 in 3/6)* | `12/12` | **`0.012 ± 0.005`** | `0.007 / 0.082` |
| **`B2` (Weighted KW)** | `1.0000`* | `0.8333`* | `1.0000`* | `0.9091`* | `0`* *(tied w/ S1 in 3/6)* | `12/12` | `0.016 ± 0.007` | `0.010 / 0.108` |
| **`B3` (Weighted TF-IDF)** | `0.9667` | `0.8056` | `0.9826` | `0.8788` | **`1`** | `12/12` | `2.978 ± 1.054` | `1.876 / 9.109` |
| **`B4` (Dense Semantic)** | `0.9000` | `0.7500` | `0.8586` | `0.8182` | **`3`** | `12/12` | `43.584 ± 26.651` | `18.712 / 362.049` |
| **`B5` (Weighted Semantic)** | `1.0000` | `0.8333` | `0.9117` | `0.9091` | `0` | `12/12` | `180.757 ± 120.677` | `25.423 / 900.339` |
| **`Ablation A` (`JF` only)** | `1.0000` | `0.8333` | `0.9371` | `0.9091` | `0` | `12/12` | `241.319 ± 148.246` | `66.789 / 1185.877` |
| **`Ablation B` (`JF + SE`)** | `1.0000` | `0.8333` | **`1.0000`** | `0.9091` | `0` | `12/12` | `815.180 ± 620.057` | `137.617 / 5699.227` |
| **`Ablation C` (`JF + SE + ER`)** | `1.0000` | `0.8333` | **`1.0000`** | `0.9091` | `0` | `12/12` | `815.180 ± 620.057` | `137.617 / 5699.227` |
| **`Ablation D` (`Full CTFS`)** | **`1.0000`** | **`0.8333`** | **`1.0000`** | **`0.9091`** | **`0`** | **`12/12`** | `815.240 ± 620.072` | `137.650 / 5699.325` |

> **\*Critical Tie-Breaking Caveat on `B1` & `B2`:** Keyword-stuffed `K1` profiles tied **identically** with Senior Specialist `S1` on `3 / 6` jobs (`B1: 77.78` and `B2: 95.00` on `JH1`, `JH2`, `JH5` / `mean = 83.70` and `90.23`). `B1` and `B2` excluded `K1` from Top-5 **solely** because deterministic lexicographic tie-breaking `(-score, resume_id)` placed `RH01..RH06` ahead of `RH07` (`K1`). Under arbitrary/reversed IDs, unverified keyword-stuffers tie for Rank #1 on exact-keyword methods!

*(Trial-level total runtime across `300` pairs for Full `CTFS`: Mean = `244,572.07 ± 96,357.70 ms`, Min = `196,373.14 ms` [Trial 4], Max = `416,254.10 ms` [Trial 1]; `Trials 3–5` stabilized consistently around `196.4–197.1 s`.)*

---

## 4. Per-Job `NDCG@5` Breakdown (`JH1`–`JH6`)

| Method | `JH1` (ML `2yr`) | `JH2` (Web `2yr`) | `JH3` (Cloud `3yr`) | `JH4` (Data `0yr`) | `JH5` (Java `2yr`) | `JH6` (BI `1yr`) | Macro Mean |
|---|---:|---:|---:|---:|---:|---:|---:|
| **`B3` (TF-IDF)** | `1.0000` | `1.0000` | `1.0000` | `1.0000` | `0.9578` | `0.9377` *(1 CW intr.)* | `0.9826` |
| **`B4` (Semantic)** | `1.0000` | `0.7767` *(1 CW intr.)* | `0.9377` *(1 KW intr.)* | `0.9131` | `0.9578` | `0.5664` *(1 CW intr.)* | `0.8586` |
| **`B5` (Weighted Sem.)** | `1.0000` | `0.8390` | `1.0000` | `0.9131` | `0.9578` | `0.7604` | `0.9117` |
| **`Ablation A` (`JF` only)** | `0.9578` | `0.9578` | `1.0000` | `0.9323` | `0.9578` | `0.8167` | `0.9371` |
| **`Ablation B` (`JF + SE`)** | **`1.0000`** | **`1.0000`** | **`1.0000`** | **`1.0000`** | **`1.0000`** | **`1.0000`** | **`1.0000`** |
| **`Ablation C` (`JF + SE + ER`)** | **`1.0000`** | **`1.0000`** | **`1.0000`** | **`1.0000`** | **`1.0000`** | **`1.0000`** | **`1.0000`** |
| **`Ablation D` (`Full CTFS`)** | **`1.0000`** | **`1.0000`** | **`1.0000`** | **`1.0000`** | **`1.0000`** | **`1.0000`** | **`1.0000`** |

---

## 5. Mean Archetype Scores & Ranks Across All `6` Target Jobs (CTFS Component Ablation Effect)

| Target-Domain Archetype (`Rel`) | `B4 Sem` Rank (`Score`) | `A: JF Only` Rank (`Score`) | `B: JF+SE` Rank (`Score`) | `C: JF+SE+ER` Rank (`Score`) | `D: Full CTFS` Rank (`Score`) | `D` Pillar Means (`JF / SE / ER / CO / AU`) |
|---|---:|---:|---:|---:|---:|---|
| **`S1_ExperiencedRich`** (`2`) | `3.17` (`78.53`) | `2.50` (`85.87`) | **`1.00`** (`89.20`) | **`1.00`** (`91.39`) | **`1.00`** (`93.11`) | `85.87 / 93.85 / 97.97 / 100.0 / 100.0` |
| **`S2_ExperiencedConcise`** (`2`) | `1.83` (`81.30`) | `2.00` (`85.90`) | **`2.00`** (`86.79`) | **`2.00`** (`89.49`) | **`2.00`** (`90.26`) | `85.90 / 88.04 / 97.58 / 100.0 / 86.67` |
| **`C1_CareerChanger`** (`1`) | `4.83` (`75.74`) | `3.67` (`84.68`) | `4.00` (`77.96`) | `3.17` (`82.19`) | `3.17` (`85.11`) | `84.68 / 68.56 / 94.86 / 93.55 / 100.0` |
| **`G1_StrongGrad_InternProj`** (`1`/`2` on `JH4`) | `2.33` (`79.58`) | `2.17` (`85.55`) | `3.00` (`81.15`) | `3.83` (`77.11`) | `3.83` (`81.69`) | `85.55 / 74.99 / 64.98 / 100.0 / 100.0` |
| **`G2_Grad_ProjectsOnly`** (`1`) | `3.50` (`77.69`) | `4.67` (`83.91`) | `5.00` (`76.18`) | `5.00` (`72.82`) | `5.00` (`76.92`) | `83.91 / 65.35 / 62.74 / 100.0 / 86.67` |
| **`M1_MidPartial`** (`1`) | `8.67` (`62.58`) | `8.00` (`57.23`) | `6.33` (`50.14`) | **`6.00`** (`54.27`) | **`6.00`** (`62.08`) | `57.23 / 40.22 / 66.65 / 100.0 / 86.67` |
| **`K1_KeywordStuffed`** (`0`) | `6.83` (`68.30`) | `6.17` (`75.11`) | `8.17` (`43.81`) | `12.67` (`32.86`) | **`23.67`** (`35.43`) | `75.11 / 0.00 / 0.00 / 40.00 / 51.43` |
| **`W1_CourseworkOnly`** (`0`) | **`5.83`** (`70.30`) | `6.83` (`71.62`) | `8.67` (`42.47`) | `12.67` (`31.85`) | **`24.00`** (`35.68`) | `71.62 / 1.65 / 0.00 / 45.33 / 56.66` |

### Key Scientific Insights from the Stage 2 Experiment
1. **Proof of `SE` Necessity (`Ablation A -> B`):** On `300` unseen pairs, `JF` alone (`0.9371` `NDCG@5`) and `Weighted Semantic B5` (`0.9117`) fail to rank full-time domain specialists consistently above `1`-grade grads and rank keyword-stuffed `K1` (`75.11`) + coursework-only `W1` (`71.62`) well ahead of genuine partial worker `M1` (`57.23`). Adding **`SE` (`Ablation B`)** immediately restores **`NDCG@5 = 1.0000`** (`+0.0629`) and moves `M1` (`50.14`) above `K1` (`43.81`) and `W1` (`42.47`).
2. **Proof of `ER` & `CO+AU` Separation (`Ablation B -> C -> D`):** While Top-5 order is already saturated (`NDCG@5 = 1.0000`) at `Ablation B`, **`ER` (`C`)** improves `M1` from rank `6.33 -> 6.00` (`6/6` perfect placement of the 6th relevant candidate directly behind Top-5!) and drops `K1/W1` from rank `8.17/8.67` to **`12.67`**. Adding **`CO + AU` (`D`)** pushes unsubstantiated resumes `K1/W1` down cleanly to ranks **`23.67 / 24.00`** (behind genuine cross-domain developers), widening the gap between `G2` (`76.92`) and `K1` (`35.43`) to **`+41.49` CTFS points**.
3. **Graduates vs. Concise Experts & Unrelated Seniors:** `12/12` qualified target graduates cleanly outranked all unrelated `3–6` yr senior controls, while concise full-time specialist `S2_ExperiencedConcise` (`AU=86.67`, `90.26`) still consistently beat richer-formatted graduates (`G1 = 81.69`, `G2 = 76.92`).
4. **Latency Trade-Off:** `Full CTFS` averages **`815.24 ± 620.07 ms/pair`** on CPU (`18.7×` slower than `B4 Dense Semantic`, `67,900×` slower than `B1 Keyword`), driven primarily by unbatched pairwise `all-MiniLM-L6-v2` calls inside `evaluate_skill_evidence()`.

---

## 6. Limitations

1. **Synthetic Author-Constructed Cohort:** All `50` resumes (`300` pairs) and `0/1/2` judgments remain synthetic and author-constructed; they validate internal mechanics across 6 domains, **not** real-world recruitment generalization.
2. **Symmetric Archetype Count Saturates Top-5 Metrics:** Having `5–6` clean relevant candidates per domain means `P@5 = 1.0000` saturates easily once unsubstantiated resumes stay out of Top-5 (and explains why `B1`/`B2` tie-break to `1.0000` despite scoring `K1 = 95.0`). Adding adversarial partially-noisy resumes (`~1` yr adjacent + `3` missing mandatory skills) or measuring `NDCG@10` / `MRR` on larger real cohorts is needed to stress Top-5 boundaries further.
3. **Repeated-Run CPU Variance:** `Trial 1` (`416.25 s`) ran roughly `~2.1×` slower than `Trials 3–5` (`196.4–197.1 s`), producing wide latency `std` (`± 620.07 ms`) despite an initial 5-pair warmup—reflecting OS scheduling/JIT/thermal variance across single-threaded PyTorch CPU loops.

---

*Stage 2 execution complete. Existing reports, formulas, code, and [IEEE_RESEARCH_PAPER_ALIGNMENT.md](file:///c:/Users/smile/Desktop/trusthire/documentation/IEEE_RESEARCH_PAPER_ALIGNMENT.md) remain unmodified awaiting your review.*
