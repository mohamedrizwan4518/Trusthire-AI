# TrustHire AI — Stage 2 IEEE Reporting Package

**Document Status:** Documentation-Only IEEE Reporting Package (no source code, scoring formulas, frozen datasets, or historical result files modified; `IEEE_RESEARCH_PAPER_ALIGNMENT.md` left untouched)  
**Source Documents & Records:**
- [STAGE2_METHODOLOGY_AUDIT.md](file:///c:/Users/smile/Desktop/trusthire/STAGE2_METHODOLOGY_AUDIT.md)
- [RANKING_HOLDOUT_AND_ABLATION_PROTOCOL.md](file:///c:/Users/smile/Desktop/trusthire/RANKING_HOLDOUT_AND_ABLATION_PROTOCOL.md)
- [RANKING_HOLDOUT_ABLATION_RESULTS.md](file:///c:/Users/smile/Desktop/trusthire/RANKING_HOLDOUT_ABLATION_RESULTS.md)
- [datasets/ranking_holdout_results.json](file:///c:/Users/smile/Desktop/trusthire/datasets/ranking_holdout_results.json) (frozen input `SHA-256`: `76a260b18bbbf25523d0bebf5ad34da2b126d39e9ebff967a782ca1a4bec1841`)

---

## 1. Epistemic Separation: Measured Results vs. Methodological Limitations vs. Interpretations

| Evidence Layer | What Is Strictly Supported | What Must NOT Be Claimed |
|---|---|---|
| **Measured Empirical Quantities** | Exact `50 × 6 = 300`-pair ranking scores, tie-breaker sensitivity (`orig_asc_id`, deterministic `sha256(resume_id)`, `adversarial_desc`), within-cohort rank shifts (`36–41/50` candidates between `B` and `C`), `5`-trial runtime totals (`416.25 s` to `196.37 s` for `D`), and verified confusion-free metric arithmetic across all `9` methods. | Real-world hiring accuracy, external statistical significance across human cohorts, or independent runtime separation between Ablation `B` and Ablation `C`. |
| **Methodological Limitations** | Synthetic author-constructed cohort and rubric; construct/integration bias shared with internal CTFS rules; `resume_id` ordering correlation requiring hash tie-breaking for `B1`/`B2`; shared timing buffer between `B` and `C` (and `ER` running inside `A`/`B`); Top-5 saturation (`Recall@5` capped at `5/6 = 0.8333`); cold-start `Trial 1` CPU skew (`2.12×` slower than `Trials 3–5`). | Claiming that synthetic blinding implies external independence, or claiming that heuristic CTFS weights (`0.35 / 0.25 / 0.20 / 0.10 / 0.10`) are empirically optimal. |
| **Bounded Interpretations** | Within `TrustHire-Rank-Holdout-v1`, continuous multi-pillar CTFS scoring avoids exact-score tie collisions observed in discrete keyword matching (`B1`/`B2`), adding `SE` resolves within-tier Top-5 ordering (`A → B`), adding `ER` reorders experience depth across career-changers and graduates (`B → C`), and adding `CO + AU` pushes unverified distractors sharply down-rank (`C → D`). | General superiority over keyword matching on real resumes, real-world fairness proof, or proof of true candidate skill/authenticity. |

---

## 2. Corrected Primary Comparison Tables (SHA-256 Tie-Breaking Primary)

### 2.1 Primary Macro-Averaged Ranking Effectiveness & Timing (`TrustHire-Rank-Holdout-v1`, `50 × 6 = 300` Pairs, `N = 5` Trials)

> **Primary Ranking Rule:** `(-score, sha256(resume_id))` (removes deterministic correlation between `RH01–RH50` IDs and candidate archetypes in `B1`/`B2`; all continuous methods `B3–B5` and `A–D` yield identical metrics across tie-breakers).  
> **Timing Caveat:** `A_jf_only` times `evaluate_candidate_job_match()` (which internally computes both `JF` and `ER`). `B_jf_se` and `C_jf_se_er` report **shared, non-independent** pipeline timing (`dt_match + dt_se`) logged identically in [datasets/ranking_holdout_results.json](file:///c:/Users/smile/Desktop/trusthire/datasets/ranking_holdout_results.json).

| Method / Ablation | Normalized Weights (`[0, 100]`) | Macro `P@5` | Macro `R@5` *(Ceiling `0.8333`)* | Macro `NDCG@5` | Macro `F1@5` | Top-5 KW/CW Intrusions | Pair Latency Mean ± Std (`ms`) | Min / Max (`ms`) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **`B1` (Unweighted Keyword)** | Equal exact overlap | **`0.9333`** | **`0.7778`** | **`0.8739`** | **`0.8485`** | **`2`** (`6.67%`) | `0.012 ± 0.005` | `0.007 / 0.082` |
| **`B2` (Weighted Keyword)** | `0.78 / 0.17 / 0.05` exact | **`0.9333`** | **`0.7778`** | **`0.8739`** | **`0.8485`** | **`2`** (`6.67%`) | `0.016 ± 0.007` | `0.010 / 0.108` |
| **`B3` (Weighted TF-IDF)** | Bigram TF-IDF (`3x/2x/1x`) | `0.9667` | `0.8056` | `0.9826` | `0.8788` | `1` (`3.33%`) | `2.978 ± 1.054` | `1.876 / 9.109` |
| **`B4` (Dense Semantic)** | `all-MiniLM-L6-v2` cosine | `0.9000` | `0.7500` | `0.8586` | `0.8182` | `3` (`10.00%`) | `43.584 ± 26.651` | `18.712 / 362.049` |
| **`B5` (Weighted Semantic)** | `0.55 Req + 0.45 Sem` | `1.0000` | `0.8333` | `0.9117` | `0.9091` | `0` (`0.00%`) | `180.757 ± 120.677` | `25.423 / 900.339` |
| **`Ablation A` (`JF` only)** | `1.00 JF` *(norm. from `0.35`)* | `1.0000` | `0.8333` | `0.9371` | `0.9091` | `0` (`0.00%`) | `241.319 ± 148.246`* | `66.789 / 1185.877` |
| **`Ablation B` (`JF + SE`)** | `0.5833 JF + 0.4167 SE` *(from `0.60`)* | `1.0000` | `0.8333` | `1.0000` | `0.9091` | `0` (`0.00%`) | `815.180 ± 620.057`† | `137.617 / 5699.227` |
| **`Ablation C` (`JF + SE + ER`)** | `0.4375 JF + 0.3125 SE + 0.2500 ER` *(from `0.80`)* | `1.0000` | `0.8333` | `1.0000` | `0.9091` | `0` (`0.00%`) | `815.180 ± 620.057`† | `137.617 / 5699.227` |
| **`Ablation D` (`Full CTFS`)** | `0.35 JF + 0.25 SE + 0.20 ER + 0.10 CO + 0.10 AU` | `1.0000` | `0.8333` | `1.0000` | `0.9091` | `0` (`0.00%`) | `815.240 ± 620.072` | `137.650 / 5699.325` |

*\*Includes internal `ER` computation executed inside `evaluate_candidate_job_match()`. †Shared timing measurement (`dt_ab = dt_match + dt_se`) logged identically for `B` and `C`; not independent runtime measurements.*

---

## 3. Tie-Breaking Sensitivity Analysis (`B1` & `B2` vs. Continuous Methods)

In the synthetic generator, domain resumes `RH01–RH48` were assigned sequentially by archetype (`+0: S1`, `+1: S2`, `+2: G1`, `+3: G2`, `+4: M1`, `+5: C1`, `+6: K1`, `+7: W1`). On **4 of 6 jobs (`JH1`, `JH2`, `JH3`, `JH5`)**, `K1_KeywordStuffed` achieved an exact score tie spanning the Rank 5 / Rank 6 cutoff (`JH1`: `B1 = 77.78`, `B2 = 95.0`; `JH2`, `JH5`: `B1 = 88.89`, `B2 = 95.0` — 6-way `#1` ties; `JH3`: `B1 = 88.89`, `B2 = 95.0` — 4-way Rank 3–6 tie).

| Method | Tie-Breaker | Macro `P@5` | Macro `R@5` | Macro `NDCG@5` | Macro `F1@5` | Top-5 KW/CW Intrusions |
|---|---|---:|---:|---:|---:|---:|
| `B1_keyword` | Original `(-score, resume_id)` *(Archetype-Favored)* | `1.0000` | `0.8333` | `1.0000` | `0.9091` | `0` |
| **`B1_keyword`** | **Primary Neutral Hash `(-score, sha256(resume_id))`** | **`0.9333`** | **`0.7778`** | **`0.8739`** | **`0.8485`** | **`2`** |
| `B1_keyword` | Adversarial Desc `(-score, -int(resume_id[2:]))` | `0.8667` | `0.7222` | `0.6245` | `0.7879` | `4` |
| `B2_weighted_keyword` | Original `(-score, resume_id)` *(Archetype-Favored)* | `1.0000` | `0.8333` | `1.0000` | `0.9091` | `0` |
| **`B2_weighted_keyword`** | **Primary Neutral Hash `(-score, sha256(resume_id))`** | **`0.9333`** | **`0.7778`** | **`0.8739`** | **`0.8485`** | **`2`** |
| `B2_weighted_keyword` | Adversarial Desc `(-score, -int(resume_id[2:]))` | `0.8667` | `0.7222` | `0.6245` | `0.7879` | `4` |
| `B3_tfidf` .. `D_full_ctfs` | All `3` Tie-Breakers *(Zero Tie Collisions)* | Invariant | Invariant | Invariant | Invariant | Invariant |

*(Historical JSON files retain `(-score, resume_id)` unaltered; SHA-256 sensitivity establishes why original `B1`/`B2 = 1.0000` metrics were an ID-ordering artifact.)*

---

## 4. Synthetic Ground-Truth Construct & Integration Bias Explanation

Although `TrustHire-Rank-Holdout-v1` labels were generated strictly prior to evaluation (`SHA-256` verified) using a generator module with zero `backend.*` imports, two structural biases remain:
1. **Construct / Integration Overlap:** The synthetic labeling rubric uses `RELATED_CLUSTERS` equivalence (`_has_related`), strictly separates skills present in `Experience`/`Internships`/`Projects`/`Certifications` (`practical_skills`) from bare `Skills`/`Coursework` sections, and enforces mandatory/experience thresholds (`exact_ratio >= 0.75`, `ft_years >= max(0.5, 0.75 * y_min)`, or applied execution for `y_min = 0`). These rules mirror the design assumptions of `JF` (`_find_related_skill`, `w_m = 0.78`), `SE` (`PRACTICAL_SOURCES`), and `ER` (`effective_years` and `domain_relevance`) inside TrustHire AI.
2. **Authorship Coupling:** All `50` resumes, `6` job descriptions, and `300` relevance grades were authored synthetically using uniform section templates rather than noisy real-world candidate pools judged independently by multiple human recruiters. Consequently, Stage 2 validates **architectural rule alignment across domains**, not external predictive validity.

---

## 5. Ablation `B` vs. `C`: Shared Timing Bug & Genuine Individual Rank Effects (`ER`)

### 5.1 Why `Ablation B` and `Ablation C` Report Identical Timing
- Inside `evaluate_candidate_job_match()` ([backend/matching/matcher.py](file:///c:/Users/smile/Desktop/trusthire/backend/matching/matcher.py#L250-L308)), `_compute_experience_relevance()` (`ER`) runs unconditionally alongside `JF`.
- In [scripts/evaluate_ranking_holdout_ablation.py](file:///c:/Users/smile/Desktop/trusthire/scripts/evaluate_ranking_holdout_ablation.py#L288-L312), the benchmark timed one `evaluate_candidate_job_match()` call (`dt_match`), one `evaluate_skill_evidence()` call (`dt_se`), and assigned the **same variable** `dt_ab = dt_match + dt_se` to both `B_jf_se` and `C_jf_se_er`. Thus, `B` and `C` share one pipeline timing measurement (`815.180 ± 620.057 ms`) rather than representing independent isolated timings.

### 5.2 Genuine Rank Effects of `ER` Despite Top-5 Metric Invariance
- Mathematically, `Ablation C` incorporates `ER` via `s_c = (0.35*JF + 0.25*SE + 0.20*ER) / 0.80` (vs. `s_b = (0.35*JF + 0.25*SE) / 0.60`).
- Top-5 macro metrics (`P@5 = 1.0000`, `R@5 = 0.8333`, `NDCG@5 = 1.0000`, `F1@5 = 0.9091`) stayed identical between `B` and `C` solely because Top-2 (`S1`, `S2`, both `Rel=2`) and Top-5 membership (`Rel >= 1`) remained saturated while within-Top-5 swaps occurred strictly between equal-grade `Grade 1` profiles (`C1` and `G1`).
- Across the full 50-candidate lists, `ER` shifted **36 to 41 candidates per job** (`JH1: 38/50`, `JH2: 40/50`, `JH3: 36/50`, `JH4: 41/50`, `JH5: 40/50`, `JH6: 38/50`):

| Archetype (`Target Domain`) | Ground-Truth `Rel` | `B (JF+SE)` Mean Rank (`Score`) | `C (JF+SE+ER)` Mean Rank (`Score`) | `D (Full CTFS)` Mean Rank (`Score`) | Observed Behavioral Shift (`B → C → D`) |
|---|---:|---:|---:|---:|---|
| `S1_ExperiencedRich` | `2` | `1.00` (`89.20`) | `1.00` (`91.39`) | `1.00` (`93.11`) | Remains Rank `#1` across all 6 jobs |
| `S2_ExperiencedConcise` | `2` | `2.00` (`86.79`) | `2.00` (`89.49`) | `2.00` (`90.26`) | Remains Rank `#2` across all 6 jobs |
| `C1_CareerChanger` | `1` | `4.00` (`77.96`) | **`3.17`** (`82.19`) | **`3.17`** (`85.11`) | `ER` elevates `C1` (`4 → 3`) over `G1` on `JH1, JH2, JH3, JH5, JH6` |
| `G1_StrongGrad_InternProj` | `1` (`2` on `JH4`) | **`3.00`** (`81.15`) | `3.83` (`77.11`) | `3.83` (`81.69`) | Moves `3 → 4` on `JH1,2,3,5,6` (stays Top-3 on `JH4`) |
| `G2_Grad_ProjectsOnly` | `1` | `5.00` (`76.18`) | `5.00` (`72.82`) | `5.00` (`76.92`) | Holds Rank `#5` boundary |
| `M1_MidPartial` | `1` | `6.33` (`50.14`) | **`6.00`** (`54.27`) | **`6.00`** (`62.08`) | `ER` promotes `M1` to Rank `#6` on `6/6` jobs (`8 → 6` on `JH2`) |
| `K1_KeywordStuffed` | `0` | `8.17` (`43.81`) | **`12.67`** (`32.86`) | **`23.67`** (`35.43`) | `ER` penalizes zero work (`6 → 7` on `JH2`); `CO+AU` drops below cross-domain peers |
| `W1_CourseworkOnly` | `0` | `8.67` (`42.47`) | **`12.67`** (`31.85`) | **`24.00`** (`35.68`) | `ER` + `CO+AU` suppress unsubstantiated coursework profiles |

*(Note: Sub-ensemble normalization reduces effective `JF` weight from `58.33%` in `B` to `43.75%` in `C` and `35.00%` in `D`; therefore `B → C → D` shifts reflect both added pillars and weight rescaling.)*

---

## 6. Latency Analysis: All Five Trials vs. Steady-State Trials 3–5

### 6.1 Execution Hardware & One-Time Overhead (Excluded from Pair Timings)
- **System:** `Windows-11-10.0.26300-SP0`, `Intel64 Family 6 Model 154 Stepping 3, GenuineIntel` (`16` logical cores), `15.71 GB` RAM, CPU-only (`gpu_available: false`), Python `3.12.6`, `torch 2.15.0+cpu`, `sentence-transformers 3.3.1`, `scikit-learn 1.6.0`.
- **Model:** `sentence-transformers/all-MiniLM-L6-v2` (Model load: **`768.50 ms`**; Dataset parse: **`198.37 ms`**; Untimed warmup: `5` pairs).

### 6.2 Per-Trial Runtime (`Full CTFS`, `D_full_ctfs`, `300` Pairs per Trial)

| Run Partition | `D_full_ctfs` Total Runtime (`ms`) | Equivalent Seconds (`s`) | Mean Latency (`ms/pair`) | Notes |
|---|---:|---:|---:|---|
| **Trial 1** | `416,254.1` | `416.25 s` | `1,387.51 ms` | Cold/contended outlier (`2.12×` steady-state) after narrow 5-pair warmup |
| **Trial 2** | `216,539.2` | `216.54 s` | `721.80 ms` | Intermediate settling |
| **Trial 3** | `196,573.1` | `196.57 s` | `655.24 ms` | Steady-state CPU loop |
| **Trial 4** | `196,373.1` | `196.37 s` | `654.58 ms` | Steady-state minimum (`Trial 4`) |
| **Trial 5** | `197,120.7` | `197.12 s` | `657.07 ms` | Steady-state CPU loop |
| **All `5` Trials (`N = 5`, `n = 1,500`)** | `244,572.07 ± 96,357.70` | `244.57 ± 96.36 s` | **`815.240 ± 620.072 ms`** | Reported aggregate (`min = 137.650`, `max = 5699.325 ms`) |
| **Steady-State (`Trials 3–5`, `n = 900`)** | **`196,688.97` avg** | **`196.69 s` avg** | **`655.63 ms` avg** | Arithmetic mean across `Trials 3–5` only |

*(Note: Individual per-trial sums were logged in stdout for `D_full_ctfs`; `ranking_holdout_results.json` archives `5`-trial summary statistics (`mean, std, min, max`) for all `9` methods, where minimum trial totals similarly capture fastest steady-state runs—e.g., `B/C` min `196,357.52 ms` [`654.53 ms/pair`], `A` min `57,940.58 ms` [`193.14 ms/pair`], `B5` min `42,947.89 ms` [`143.16 ms/pair`], `B4` min `10,477.02 ms` [`34.92 ms/pair`], `B3` min `740.60 ms` [`2.47 ms/pair`].)*

---

## 7. IEEE-Ready Draft Subsections

### Subsection A — Results *(Stage 2 Multi-Domain Synthetic Holdout & Ablation)*

On the frozen synthetic holdout dataset (`TrustHire-Rank-Holdout-v1`, `50` resumes across `6` technical domains, `300` candidate–job pairs, `SHA-256: 76a260b18bbbf25523d0bebf5ad34da2b126d39e9ebff967a782ca1a4bec1841`), exact relevance metrics were bounded by six relevant resumes per job (`|R_j| = 6`), imposing a theoretical maximum `Recall@5` of `5/6 = 0.8333` and `F1@5` of `0.9091`. Under a deterministic pre-registered SHA-256 tie-breaker `(-score, sha256(resume_id))`, unweighted (`B1`) and requirement-weighted (`B2`) exact-keyword baselines achieved macro `Precision@5 = 0.9333`, `Recall@5 = 0.7778`, `NDCG@5 = 0.8739`, and `F1@5 = 0.8485`, admitting `2` unsubstantiated keyword-stuffed profiles into the Top-5 (`6.67%` intrusion rate). Sensitivity analysis confirmed that exact keyword baselines were highly sensitive to tie-breaking order because keyword-stuffed profiles tied Top-5 candidates on `4` of `6` jobs (and `#1` experienced specialists on `3` of `6` jobs): under the original ascending `resume_id` key (which happened to correlate monotonically with generated archetype ordering), `B1` and `B2` appeared at `1.0000` `NDCG@5` (`0` intrusions), whereas descending tie-breaking lowered both to `Precision@5 = 0.8667` and `NDCG@5 = 0.6245` (`4` intrusions).

By contrast, continuous-scoring baselines (`B3–B5`) and all CTFS ablations (`A–D`) produced zero Top-5 cutoff ties and remained invariant across tie-breakers. Weighted TF-IDF (`B3`) reached `NDCG@5 = 0.9826` (`1` coursework intrusion), dense semantic cosine (`B4`) dropped to `NDCG@5 = 0.8586` (`3` intrusions), and requirement-weighted semantic matching (`B5`) eliminated Top-5 intrusions (`Precision@5 = 1.0000`) but yielded `NDCG@5 = 0.9117`. In controlled ablations, `JF` alone (`Ablation A`) achieved `NDCG@5 = 0.9371` but still scored keyword-stuffed (`mean = 75.11`, rank `6.17`) and coursework-only (`mean = 71.62`, rank `6.83`) profiles ahead of partial work-experience candidates (`M1: mean = 57.23`, rank `8.00`). Incorporating `SE` (`Ablation B`, normalized over `0.60`) raised macro `NDCG@5` from `0.9371` to `1.0000` and placed `M1` above `K1`/`W1`. Adding `ER` (`Ablation C`, normalized over `0.80`) preserved saturated Top-5 metrics (`1.0000`) while altering `36–41` of `50` individual ranks per job—promoting career-changers (`C1`: mean rank `4.00 → 3.17`) ahead of internships-plus-projects graduates (`G1`: `3.00 → 3.83`) within `Grade 1`, raising `M1` to Rank `#6` across all `6` jobs (`6.33 → 6.00`), and dropping `K1`/`W1` mean ranks from `8.17/8.67` to `12.67`. Completing the five-pillar ensemble with `CO + AU` (`Ablation D`, Full CTFS) further pushed `K1`/`W1` down to mean ranks `23.67 / 24.00`. Across `5` timed CPU trials (`n = 1,500` observations, `all-MiniLM-L6-v2` without GPU), `Full CTFS` averaged `815.240 ± 620.072 ms/pair` (`244.57 s/trial`), reflecting a cold-contended `Trial 1` (`416.25 s`) before stabilizing at `196.69 s/trial` (`655.63 ms/pair`) across `Trials 3–5`. Because `evaluate_candidate_job_match()` internally executes `ER` and `evaluate_ranking_holdout_ablation.py` assigns the same `dt_ab` timer to `B` and `C`, `Ablation B` and `C` share an identical measured latency (`815.180 ± 620.057 ms/pair`).

### Subsection B — Discussion

Three architectural behaviors emerge from the controlled ablation sequence (`A → B → C → D`). First, lexical and dense semantic similarity signals alone conflate *term presence* with *practical substantiation*: `B4`, `B5`, and `Ablation A` rank resumes containing dense skill lists or coursework headings close to domain practitioners, causing Top-5 ordering errors (`NDCG@5 < 1.0`) even when domain overlap is high. Second, weighting matching against resume-based skill evidence (`SE`) stabilizes graded Top-5 alignment (`NDCG@5: 0.9371 → 1.0000`) within this synthetic testbench without altering Top-5 eligibility boundaries already met by `JF`. Third, Top-5 binary retrieval metrics fail to capture score separation *below* Rank 5: although `Ablation B`, `C`, and `D` score identically on `Precision@5`, `Recall@5`, and `NDCG@5`, individual rank trajectories show that `ER`, `CO`, and `AU` progressively widen the separation between documented practitioners/graduates and bare-keyword or coursework-only profiles (`K1`/`W1` shifted from Ranks `6.17–6.83` under `JF` to Ranks `23.67–24.00` under `Full CTFS`). At the same time, because sub-ensemble weights were normalized cleanly (`0.35`, `0.60`, `0.80`, `1.00`), rank improvements from `A → D` arise jointly from newly introduced pillars and proportional shrinkage of `JF`'s effective weight (`100% → 35%`). Operationally, CPU latency scales approximately `18.7×` over single-pair dense semantic scoring (`815.24 ms` vs. `43.58 ms`) primarily due to unbatched pairwise `(skill, snippet)` embedding evaluations inside `evaluate_skill_evidence()`, identifying embedding caching/batching as the clear runtime bottleneck.

### Subsection C — Limitations *(Threats to Stage 2 Validity)*

1. **Synthetic Cohort & Construct/Integration Bias:** All `50` resumes, `6` job descriptions, and `300` relevance grades in `TrustHire-Rank-Holdout-v1` are synthetic and author-constructed. Even though ground-truth labels were frozen pre-execution without querying model outputs, the rubric shares conceptual features (`RELATED_CLUSTERS`, practical-section skill filtering, and experience-duration thresholds) with TrustHire AI's internal `JF`, `SE`, and `ER` rules. Thus, Stage 2 demonstrates internal consistency rather than external predictive validity or general superiority over keyword matching in real recruitment.
2. **Symmetric Top-5 Ceiling & Saturation:** Each domain contains `6` positive resumes (`5–6` strong/viable candidates), causing `Precision@5 = 1.0000` and `NDCG@5 = 1.0000` to saturate once distractors remain below Rank 5 and masking finer tradeoffs unless deeper cutoff ranks (`Rank 6–25`) are inspected.
3. **Timing Instrumentation Coupling & CPU Variance:** `Ablation A` includes internal `ER` execution time, `Ablation B` and `Ablation C` share identical logged runtime buffers (`815.180 ms/pair`) rather than independent timing, and a short 5-pair warm-up left `Trial 1` (`416.25 s`) `2.12×` slower than steady-state `Trials 3–5` (`196.69 s`).
4. **Scope of Fairness & Trust Claims:** Stage 2 contains no protected demographic annotations and evaluates neither fairness metrics (`DPD`, `EOD`) nor real-world credential authenticity. Heuristic CTFS weights (`0.35 / 0.25 / 0.20 / 0.10 / 0.10`) remain expert-defined parameters rather than empirically calibrated optima.
