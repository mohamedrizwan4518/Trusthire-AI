# TrustHire AI — Stage 2 IEEE Reporting Package (Final Corrected Edition)

**Document Status:** Final Documentation-Only Reporting Package (no source code, CTFS formulas or weights, datasets, historical results, or [IEEE_RESEARCH_PAPER_ALIGNMENT.md](file:///c:/Users/smile/Desktop/trusthire/documentation/IEEE_RESEARCH_PAPER_ALIGNMENT.md) modified)  
**Primary Sources:**
- [STAGE2_METHODOLOGY_AUDIT.md](file:///c:/Users/smile/Desktop/trusthire/STAGE2_METHODOLOGY_AUDIT.md)
- [RANKING_HOLDOUT_AND_ABLATION_PROTOCOL.md](file:///c:/Users/smile/Desktop/trusthire/RANKING_HOLDOUT_AND_ABLATION_PROTOCOL.md)
- [RANKING_HOLDOUT_ABLATION_RESULTS.md](file:///c:/Users/smile/Desktop/trusthire/RANKING_HOLDOUT_ABLATION_RESULTS.md)
- [datasets/ranking_holdout_results.json](file:///c:/Users/smile/Desktop/trusthire/datasets/ranking_holdout_results.json) (frozen dataset `SHA-256`: `76a260b18bbbf25523d0bebf5ad34da2b126d39e9ebff967a782ca1a4bec1841`)

---

## 1. Summary of Corrections Applied Over `STAGE2_IEEE_REPORTING_PACKAGE.md`

1. **SHA-256 Tie-Breaker Characterization Corrected:** Verified against [RANKING_HOLDOUT_AND_ABLATION_PROTOCOL.md](file:///c:/Users/smile/Desktop/trusthire/RANKING_HOLDOUT_AND_ABLATION_PROTOCOL.md#L97) that the original protocol specified `(-score, resume_id)`—**not** `sha256(resume_id)`. Removed every claim describing `(-score, sha256(resume_id))` as "pre-registered", "neutral", or independent; reframed it strictly as a **post-hoc alternative deterministic tie-breaking sensitivity analysis**, while preserving all three tie-breaking outcomes (`orig_asc_id`, `sha256(resume_id)`, `adversarial_desc`) and clearly pairing the protocol-executed rule with sensitivity alternatives.
2. **Non-Causal Sub-Ensemble Ablation Interpretation:** Replaced causal phrasing (e.g., attributing rank shifts independently to `SE`, `ER`, or `CO+AU`) with explicit joint attribution recognizing that sub-ensemble normalization changes active pillar weights simultaneously (`JF` shrinks from `100.00%` in `A` to `58.33%` in `B`, `43.75%` in `C`, and `35.00%` in `D`).
3. **Pairwise vs. Trial-Average Latency Disambiguation:** Explicitly separated **individual candidate–job pair latencies** (`min`/`max` across `n = 1,500` observations) from **trial-average per-pair latencies** (`trial_total / 300`, across `N = 5` passes) and **trial-total runtimes** across all `9` methods, while retaining the shared `B`/`C` timer caveat (`dt_ab`).
4. **Exact 5-Trial & Steady-State Numerical Reconciliation:** Reconciled `datasets/ranking_holdout_results.json` (`244,572.07 ± 96,357.70 ms` over `N = 5` two-decimal-rounded trial totals) against the five 1-decimal stdout trial totals (`244,572.04 ± 96,357.71 ms`, differing by `0.03 ms` due solely to `.1f` stdout display rounding on `Trial 4`: `196,373.1 ms` vs. `196,373.14 ms`), verified `pair_latency_ms.mean == round(trial_total_latency_ms.mean / 300, 3)` for all `9` configurations, and added exact `Trials 3–5` sample std (`196,688.97 ± 387.03 ms`, `655.63 ms/pair`).
5. **Cross-Section Terminology Alignment:** Harmonized Results, Discussion, and Limitations to eliminate unsupported claims of neutral tie-breaking, independent causal component gains, real-world validity, fairness guarantees, or general keyword-matching inferiority.

---

## 2. Epistemic Boundaries: Measured Values vs. Limitations vs. Bounded Observations

| Evidence Layer | Supported Statements | Excluded / Unsupported Claims |
|---|---|---|
| **Measured Values** | `300`-pair scores (`50` resumes × `6` jobs), sensitivity across `3` deterministic tie-breaking keys, `36–41/50` candidate rank shifts between `B` and `C`, `5`-trial runtime statistics (`n = 1,500` pair observations, `N = 5` passes), and exact `pair_mean = trial_mean / 300` reconciliation across all `9` methods. | Real-world predictive performance, independent multi-annotator recruiter validity, external statistical significance, or separate runtime measurement of `Ablation B` vs. `Ablation C`. |
| **Methodological Limitations** | Author-constructed synthetic dataset and rubric; construct/integration overlap with internal `JF`/`SE`/`ER` logic; `resume_id` ordering correlation with archetypes (`S1..W1`); non-pre-registered post-hoc status of `sha256` sensitivity test; shared timing buffer (`dt_ab`) across `B` and `C` (`ER` inside `A`/`B`); Top-5 recall cap (`5/6 = 0.8333`) and metric saturation; `Trial 1` cold CPU spike. | Claiming `sha256` tie-breaking is statistically neutral or pre-registered, claiming synthetic blinding implies domain/rule independence, or claiming heuristic weights are optimal. |
| **Bounded Observations** | Within `TrustHire-Rank-Holdout-v1`, discrete keyword overlap (`B1`/`B2`) exhibits rank collisions across `4/6` jobs making Top-5 outcomes tie-breaker-dependent, whereas continuous `B3–B5` and `A–D` scores yield zero Top-5 ties; joint configuration shifts `A → B → C → D` combine new pillar signals with weight rescaling and progressively separate `K1`/`W1` (`6.17/6.83 → 23.67/24.00`). | Claiming isolated causal effect per added component (`SE`, `ER`, `CO`, `AU`), real-world fairness, or general superiority over keyword matching outside this synthetic cohort. |

---

## 3. Comparison Tables & Tie-Breaking Sensitivity

### 3.1 Ranking Effectiveness Across Methods & Sub-Ensembles (`TrustHire-Rank-Holdout-v1`, `300` Pairs)

> **Protocol Tie-Breaker Note:** [RANKING_HOLDOUT_AND_ABLATION_PROTOCOL.md](file:///c:/Users/smile/Desktop/trusthire/RANKING_HOLDOUT_AND_ABLATION_PROTOCOL.md#L97) executed `(-score, resume_id)`. Because generated `resume_id` order correlates with candidate archetypes (`RH01..RH48` in repeating `S1..W1` blocks), `B1` and `B2` are reported below under **both** the executed protocol key and a **post-hoc alternative deterministic tie-breaking sensitivity key** `(-score, sha256(resume_id))`. Continuous methods `B3–B5` and `A–D` have zero Top-5 tie collisions and are invariant across all tested keys.

| Configuration | Effective Normalized Weights (`[0, 100]` Scale) | Tie-Break Key | Macro `P@5` | Macro `R@5` *(Ceiling `0.8333`)* | Macro `NDCG@5` | Macro `F1@5` | Top-5 KW/CW Intrusions |
|---|---|---|---:|---:|---:|---:|---:|
| **`B1` (Unweighted Keyword)** | Equal exact canonical overlap | `(-score, resume_id)` *(Executed Protocol)* | `1.0000` | `0.8333` | `1.0000` | `0.9091` | `0` (`0.00%`) |
| **`B1` (Unweighted Keyword)** | Equal exact canonical overlap | `(-score, sha256(resume_id))` *(Post-Hoc Alt.)* | **`0.9333`** | **`0.7778`** | **`0.8739`** | **`0.8485`** | **`2`** (`6.67%`) |
| **`B2` (Weighted Keyword)** | `0.78 / 0.17 / 0.05` exact | `(-score, resume_id)` *(Executed Protocol)* | `1.0000` | `0.8333` | `1.0000` | `0.9091` | `0` (`0.00%`) |
| **`B2` (Weighted Keyword)** | `0.78 / 0.17 / 0.05` exact | `(-score, sha256(resume_id))` *(Post-Hoc Alt.)* | **`0.9333`** | **`0.7778`** | **`0.8739`** | **`0.8485`** | **`2`** (`6.67%`) |
| **`B3` (Weighted TF-IDF)** | Bigram TF-IDF (`3x / 2x / 1x`) | Both *(Invariant)* | `0.9667` | `0.8056` | `0.9826` | `0.8788` | `1` (`3.33%`) |
| **`B4` (Dense Semantic)** | `all-MiniLM-L6-v2` cosine | Both *(Invariant)* | `0.9000` | `0.7500` | `0.8586` | `0.8182` | `3` (`10.00%`) |
| **`B5` (Weighted Semantic)** | `0.55 Req + 0.45 Sem` | Both *(Invariant)* | `1.0000` | `0.8333` | `0.9117` | `0.9091` | `0` (`0.00%`) |
| **`Ablation A` (`JF` only)** | `1.0000 JF` *(norm. from `0.35`)* | Both *(Invariant)* | `1.0000` | `0.8333` | `0.9371` | `0.9091` | `0` (`0.00%`) |
| **`Ablation B` (`JF + SE`)** | `0.5833 JF + 0.4167 SE` *(from `0.60`)* | Both *(Invariant)* | `1.0000` | `0.8333` | `1.0000` | `0.9091` | `0` (`0.00%`) |
| **`Ablation C` (`JF + SE + ER`)** | `0.4375 JF + 0.3125 SE + 0.2500 ER` *(from `0.80`)* | Both *(Invariant)* | `1.0000` | `0.8333` | `1.0000` | `0.9091` | `0` (`0.00%`) |
| **`Ablation D` (`Full CTFS`)** | `0.35 JF + 0.25 SE + 0.20 ER + 0.10 CO + 0.10 AU` | Both *(Invariant)* | `1.0000` | `0.8333` | `1.0000` | `0.9091` | `0` (`0.00%`) |

### 3.2 Complete Three-Key Tie-Breaking Sensitivity Analysis

On `4` of `6` jobs (`JH1`, `JH2`, `JH3`, `JH5`), `K1_KeywordStuffed` produced exact score collisions spanning the Rank 5/6 cutoff (`JH1`: `B1 = 77.78`, `B2 = 95.0`; `JH2`, `JH5`: `B1 = 88.89`, `B2 = 95.0` — 6-way ties at Rank `#1`; `JH3`: `B1 = 88.89`, `B2 = 95.0` — 4-way ties across Ranks `#3–#6`). Historical [datasets/ranking_holdout_results.json](file:///c:/Users/smile/Desktop/trusthire/datasets/ranking_holdout_results.json) preserves the executed `(-score, resume_id)` record unaltered; all three deterministic tie-breaking evaluations are preserved side-by-side:

| Method | Tie-Breaker Key | Macro `P@5` | Macro `R@5` | Macro `NDCG@5` | Macro `F1@5` | Top-5 KW/CW Intrusions |
|---|---|---:|---:|---:|---:|---:|
| `B1_keyword` | Original Executed `(-score, resume_id)` *(Ascending ID)* | `1.0000` | `0.8333` | `1.0000` | `0.9091` | `0` |
| `B1_keyword` | Alt. Hash Sensitivity `(-score, sha256(resume_id))` *(Post-Hoc)* | `0.9333` | `0.7778` | `0.8739` | `0.8485` | `2` |
| `B1_keyword` | Adversarial Desc `(-score, -int(resume_id[2:]))` *(Reversed ID)* | `0.8667` | `0.7222` | `0.6245` | `0.7879` | `4` |
| `B2_weighted_keyword` | Original Executed `(-score, resume_id)` *(Ascending ID)* | `1.0000` | `0.8333` | `1.0000` | `0.9091` | `0` |
| `B2_weighted_keyword` | Alt. Hash Sensitivity `(-score, sha256(resume_id))` *(Post-Hoc)* | `0.9333` | `0.7778` | `0.8739` | `0.8485` | `2` |
| `B2_weighted_keyword` | Adversarial Desc `(-score, -int(resume_id[2:]))` *(Reversed ID)* | `0.8667` | `0.7222` | `0.6245` | `0.7879` | `4` |
| `B3_tfidf` .. `D_full_ctfs` | All `3` Keys (`orig_asc_id`, `sha256`, `adversarial_desc`) | Invariant | Invariant | Invariant | Invariant | Invariant |

*(Neither `(-score, resume_id)` nor `(-score, sha256(resume_id))` is claimed to be statistically neutral; together with reversed ordering they bound `B1`/`B2`'s tie-induced sensitivity range `[0.8667, 1.0000]` `P@5` and `[0, 4]` Top-5 keyword intrusions.)*

---

## 4. Synthetic Ground-Truth Construct / Integration Bias

Although ground-truth grades (`0`, `1`, `2`) were authored before code execution (`SHA-256` locked) in a standalone script importing no `backend.*` modules, Stage 2 exhibits structural construct/integration coupling:
1. **Shared Feature Taxonomy:** `compute_blind_rubric_label()` uses `RELATED_CLUSTERS` equivalence (`_has_related`), distinguishes `practical_skills` (`Experience`/`Internships`/`Projects`/`Certifications`) from bare `Skills`/`Coursework` sections, and checks mandatory/duration thresholds (`exact_ratio >= 0.75`, `ft_years >= max(0.5, 0.75 * y_min)`, or practical execution when `y_min = 0`). These rules reflect the same structural hypotheses encoded inside `JF` (`_find_related_skill`, `w_m = 0.78`), `SE` (`PRACTICAL_SOURCES`), and `ER`.
2. **Template Uniformity:** All `50` synthetic profiles follow clean, regular section formats rather than heterogeneous real-world resumes or multi-annotator recruiter labels. Stage 2 therefore measures controlled architectural consistency within a synthetic design rather than external recruitment generalization.

---

## 5. Sub-Ensemble Weight Rescaling & Individual Candidate Rank Shifts (`B` vs. `C` vs. `D`)

### 5.1 Joint Attribution Principle (No Independent Causal Isolation)
As pillars are sequentially included from `A` to `D`, re-normalizing weights to `[0, 100]` alters **both** the active feature set and the proportional weight assigned to every earlier pillar (`JF`: `100.00% → 58.33% → 43.75% → 35.00%`; `SE`: `41.67% → 31.25% → 25.00%`; `ER`: `25.00% → 20.00%`; `CO+AU`: `20.00%`). Observed differences between `A`, `B`, `C`, and `D` therefore reflect **coupled ensemble transitions** (new signals + weight redistribution), not independent causal treatment effects of `SE`, `ER`, or `CO+AU`.

### 5.2 Individual Candidate Rank Effects Between `Ablation B` and `Ablation C`
Even though Top-5 macro metrics (`P@5 = 1.0000`, `R@5 = 0.8333`, `NDCG@5 = 1.0000`, `F1@5 = 0.9091`) remained unchanged between `B` and `C` (because `Grade 2` anchors `S1`/`S2` held Top-2 and Rank 3–4 swaps stayed within equal-grade `Grade 1` candidates), switching from `S_B` to `S_C = (0.35*JF + 0.25*SE + 0.20*ER) / 0.80` shifted **36 to 41 out of 50 candidates per job** (`JH1: 38/50`, `JH2: 40/50`, `JH3: 36/50`, `JH4: 41/50`, `JH5: 40/50`, `JH6: 38/50`):

| Target-Domain Archetype (`Rel`) | `A: JF Only` Mean Rank (`Score`) | `B: JF+SE` Mean Rank (`Score`) | `C: JF+SE+ER` Mean Rank (`Score`) | `D: Full CTFS` Mean Rank (`Score`) | Observed Rank Trajectory (`B → C → D`) |
|---|---:|---:|---:|---:|---|
| `S1_ExperiencedRich` (`2`) | `2.50` (`85.87`) | `1.00` (`89.20`) | `1.00` (`91.39`) | `1.00` (`93.11`) | Rank `#1` on `6/6` jobs in `B, C, D` |
| `S2_ExperiencedConcise` (`2`) | `2.00` (`85.90`) | `2.00` (`86.79`) | `2.00` (`89.49`) | `2.00` (`90.26`) | Rank `#2` on `6/6` jobs in `B, C, D` |
| `C1_CareerChanger` (`1`) | `3.67` (`84.68`) | `4.00` (`77.96`) | **`3.17`** (`82.19`) | **`3.17`** (`85.11`) | Shifts `4 → 3` ahead of `G1` on `JH1, JH2, JH3, JH5, JH6` in `C, D` |
| `G1_StrongGrad_InternProj` (`1`; `2` on `JH4`) | `2.17` (`85.55`) | `3.00` (`81.15`) | **`3.83`** (`77.11`) | **`3.83`** (`81.69`) | Shifts `3 → 4` on `JH1,2,3,5,6`; retains Top-3 (`Rel=2`) on `JH4` |
| `G2_Grad_ProjectsOnly` (`1`) | `4.67` (`83.91`) | `5.00` (`76.18`) | `5.00` (`72.82`) | `5.00` (`76.92`) | Holds Rank `#5` across `B, C, D` |
| `M1_MidPartial` (`1`) | `8.00` (`57.23`) | `6.33` (`50.14`) | **`6.00`** (`54.27`) | **`6.00`** (`62.08`) | Shifts to Rank `#6` on `6/6` jobs (`8 → 6` on `JH2`) |
| `K1_KeywordStuffed` (`0`) | `6.17` (`75.11`) | `8.17` (`43.81`) | **`12.67`** (`32.86`) | **`23.67`** (`35.43`) | Drops `8.17 → 12.67` (`C`) and `→ 23.67` (`D`) |
| `W1_CourseworkOnly` (`0`) | `6.83` (`71.62`) | `8.67` (`42.47`) | **`12.67`** (`31.85`) | **`24.00`** (`35.68`) | Drops `8.67 → 12.67` (`C`) and `→ 24.00` (`D`) |

---

## 6. Latency Analysis, Pair-vs-Trial Separation & 5-Trial Reconciliation

### 6.1 Environment & Shared Instrumentation Caveats
- **System:** `Windows-11-10.0.26300-SP0`, `Intel64 Family 6 Model 154 Stepping 3, GenuineIntel` (`16` logical cores), `15.71 GB` RAM, CPU-only (`gpu_available: false`), Python `3.12.6`, `torch 2.15.0+cpu`, `sentence-transformers 3.3.1`, `scikit-learn 1.6.0`, `all-MiniLM-L6-v2` (one-time load `768.50 ms`, parse `198.37 ms`, `5`-pair warm-up excluded).
- **Shared `B` / `C` Timing Limitation:** `evaluate_candidate_job_match()` internally executes `ER`, so `Ablation A` timing (`dt_match`) includes `ER` computation, and `evaluate_ranking_holdout_ablation.py` assigns the **identical** variable `dt_ab = dt_match + dt_se` to both `Ablation B` and `Ablation C`. `B` and `C` timing measurements are **shared, not independent**.

### 6.2 Pairwise Observations (`n = 1,500`) vs. Trial-Level Averages (`N = 5`, `300` Pairs/Trial)

| Method | Pair Mean ± Std (`ms/pair`, `n=1,500`) | Individual Pair Min / Max (`ms/pair`, `n=1,500`) | Trial Total Mean ± Std (`ms`, `N=5`) | Trial Total Min / Max (`ms`, `N=5`) | Trial-Average Min / Max (`ms/pair`, `total/300`) |
|---|---:|---:|---:|---:|---:|
| **`B1_keyword`** | `0.012 ± 0.005` | `0.007 / 0.082` | `3.66 ± 1.08` | `3.02 / 5.56` | `0.010 / 0.019` |
| **`B2_weighted_keyword`** | `0.016 ± 0.007` | `0.010 / 0.108` | `4.77 ± 1.39` | `3.99 / 7.23` | `0.013 / 0.024` |
| **`B3_tfidf`** | `2.978 ± 1.054` | `1.876 / 9.109` | `893.41 ± 283.17` | `740.60 / 1,395.63` | `2.469 / 4.652` |
| **`B4_semantic`** | `43.584 ± 26.651` | `18.712 / 362.049` | `13,075.20 ± 5,023.72` | `10,477.02 / 22,029.01` | `34.923 / 73.430` |
| **`B5_weighted_semantic`** | `180.757 ± 120.677` | `25.423 / 900.339` | `54,227.14 ± 22,390.31` | `42,947.89 / 94,119.36` | `143.160 / 313.731` |
| **`A_jf_only`** *(incl. internal `ER`)* | `241.319 ± 148.246` | `66.789 / 1,185.877` | `72,395.61 ± 28,648.05` | `57,940.58 / 123,454.67` | `193.135 / 411.516` |
| **`B_jf_se`** *(shared `dt_ab`)* | `815.180 ± 620.057` | `137.617 / 5,699.227` | `244,553.89 ± 96,352.65` | `196,357.52 / 416,226.97` | `654.525 / 1,387.423` |
| **`C_jf_se_er`** *(shared `dt_ab`)* | `815.180 ± 620.057` | `137.617 / 5,699.227` | `244,553.89 ± 96,352.65` | `196,357.52 / 416,226.97` | `654.525 / 1,387.423` |
| **`D_full_ctfs`** | `815.240 ± 620.072` | `137.650 / 5,699.325` | `244,572.07 ± 96,357.70` | `196,373.14 / 416,254.10` | `654.577 / 1,387.514` |

*(Reconciliation check: across all `9` rows, `round(trial_total_mean / 300, 3)` matches `pair_mean` identically to `0.001 ms`.)*

### 6.3 Reconciliation of Individual Five Trials & Steady-State `Trials 3–5` (`D_full_ctfs`)

- **Five Recorded Stdout Trial Totals (`D_full_ctfs`, formatted `.1f` ms):**
  - `Trial 1`: `416,254.1 ms` (`1,387.514 ms/pair` avg)
  - `Trial 2`: `216,539.2 ms` (`721.797 ms/pair` avg)
  - `Trial 3`: `196,573.1 ms` (`655.244 ms/pair` avg)
  - `Trial 4`: `196,373.1 ms` (`654.577 ms/pair` avg; stored at `2`-decimal precision in JSON as `196,373.14 ms`)
  - `Trial 5`: `197,120.7 ms` (`657.069 ms/pair` avg)
- **Arithmetic Reconciliation:**
  - Exact mean of the five 1-decimal stdout totals: `(416254.1 + 216539.2 + 196573.1 + 196373.1 + 197120.7) / 5 = 244,572.04 ms` (`std = 96,357.71 ms`, `815.240 ms/pair`).
  - Stored `datasets/ranking_holdout_results.json` mean over 2-decimal rounded trial totals: `244,572.07 ms` (`std = 96,357.70 ms`, `815.240 ms/pair`). The `0.03 ms` trial-total difference reflects `.1f` stdout display truncation vs. `round(trial_sum, 2)` in JSON (historical files preserved unaltered).
- **Steady-State Partition (`Trials 3–5`, `n = 900` pairs):**
  - Trial-total mean ± sample std (`Trials 3–5`): **`196,688.97 ± 387.03 ms`** (`~196.69 s` per `300`-pair run), corresponding to **`655.63 ms/pair`** average vs. `1,387.51 ms/pair` in cold/contended `Trial 1`. *(Per-pair min/max for `Trials 3–5` alone was not logged separately from the `1,500`-observation pool.)*

---

## 7. IEEE-Ready Draft Subsections *(Harmonized Final Text)*

### Subsection A — Results *(Stage 2 Synthetic Holdout & Sub-Ensemble Evaluation)*

Across `300` candidate–job pairs in the frozen synthetic dataset `TrustHire-Rank-Holdout-v1` (`50` resumes × `6` domains, `SHA-256: 76a260b18bbbf25523d0bebf5ad34da2b126d39e9ebff967a782ca1a4bec1841`), each job contained six positive resumes (`|R_j| = 6`), imposing a mathematical upper bound of `Recall@5 <= 5/6 = 0.8333` and `F1@5 <= 0.9091`. Under the originally executed protocol sort key `(-score, resume_id)`, unweighted (`B1`) and requirement-weighted (`B2`) keyword matching returned macro `Precision@5 = 1.0000`, `Recall@5 = 0.8333`, `NDCG@5 = 1.0000`, and `F1@5 = 0.9091` (`0` Top-5 keyword intrusions). However, score inspection established exact ties spanning the Rank 5/6 boundary involving unsubstantiated keyword-stuffed resumes (`K1`) on `4` of `6` jobs (including 6-way ties at Rank `#1` on `JH1`, `JH2`, and `JH5`), and synthetic IDs correlated sequentially with generated archetypes (`S1..W1`). In a post-hoc deterministic tie-breaking sensitivity analysis using `(-score, sha256(resume_id))`, both `B1` and `B2` dropped to `Precision@5 = 0.9333`, `Recall@5 = 0.7778`, `NDCG@5 = 0.8739`, and `F1@5 = 0.8485` with `2` Top-5 keyword intrusions (`6.67%`); under reversed ID ordering `(-score, -int(resume_id[2:]))`, both dropped further to `Precision@5 = 0.8667`, `NDCG@5 = 0.6245`, and `4` intrusions.

Continuous-scoring configurations (`B3–B5` and `Ablations A–D`) produced zero Top-5 cutoff ties and identical aggregate metrics across all three tie-breaking keys: weighted TF-IDF (`B3`) achieved `NDCG@5 = 0.9826` (`1` coursework intrusion), dense semantic cosine (`B4`) yielded `NDCG@5 = 0.8586` (`3` intrusions), and requirement-weighted semantic matching (`B5`) reached `Precision@5 = 1.0000` with `NDCG@5 = 0.9117`. Across the normalized sub-ensemble sequence (`A–D`), `Ablation A` (`JF` alone) reached `NDCG@5 = 0.9371` while scoring keyword-stuffed (`mean = 75.11`, rank `6.17`) and coursework-only (`mean = 71.62`, rank `6.83`) profiles ahead of partial work-experience candidates (`M1: mean = 57.23`, rank `8.00`). Transitioning to `Ablation B` (`0.5833 JF + 0.4167 SE`) produced `NDCG@5 = 1.0000` and placed `M1` ahead of `K1`/`W1`. Transitioning to `Ablation C` (`0.4375 JF + 0.3125 SE + 0.2500 ER`) kept Top-5 metrics saturated (`1.0000`) while altering `36–41` of `50` individual candidate ranks per job: within `Grade 1`, `C1_CareerChanger` moved from mean rank `4.00` to `3.17` while `G1_StrongGrad_InternProj` moved from `3.00` to `3.83` (holding Top-3 on `JH4`), `M1` reached Rank `#6` across all `6` jobs (`6.33 → 6.00`), and `K1`/`W1` moved from `8.17/8.67` down to `12.67`. Under `Ablation D` (`Full CTFS`: `0.35 JF + 0.25 SE + 0.20 ER + 0.10 CO + 0.10 AU`), `K1` and `W1` dropped further to mean ranks `23.67` and `24.00`. On CPU without GPU acceleration (`all-MiniLM-L6-v2`, `N = 5` trials, `n = 1,500` pair observations), `Full CTFS` averaged `815.240 ± 620.072 ms/pair` (individual pair `min = 137.650 ms`, `max = 5,699.325 ms`; trial-total mean `244,572.07 ± 96,357.70 ms`, trial-average range `654.577–1,387.514 ms/pair`). Across the five passes (`416.25 s`, `216.54 s`, `196.57 s`, `196.37 s`, `197.12 s`), `Trials 3–5` averaged `196,688.97 ± 387.03 ms` (`655.63 ms/pair`). `Ablation B` and `Ablation C` reported identical shared latency (`815.180 ± 620.057 ms/pair`) because both consumed the same `dt_ab` measurement in the benchmark runner.

### Subsection B — Discussion

Three bounded observations emerge within this synthetic evaluation. First, discrete exact-keyword scoring (`B1`, `B2`) produces frequent exact score ties when unsubstantiated profiles repeat listed requirements, making Top-5 ranking outcomes highly sensitive to tie-breaking conventions (`NDCG@5` varied from `0.6245` to `1.0000` across tested ID orderings). Continuous scoring (`B3–B5`, `A–D`) avoided cutoff ties in this benchmark, though avoiding ties alone does not establish real-world effectiveness. Second, evaluating multi-pillar configurations `A → B → C → D` shows that Top-5 summary metrics saturate early (`NDCG@5 = 1.0000` from `B` onward), whereas full-list rankings continue shifting substantially below Rank 5 (`K1`/`W1` mean rank moving from `6.17/6.83` under `A` to `23.67/24.00` under `D`). Importantly, because each configuration re-normalizes component weights (`JF` decreases from `100%` in `A` to `35%` in `D`), differences across `A → B → C → D` reflect coupled changes from newly introduced pillars and proportional weight redistribution rather than independent causal effects of `SE`, `ER`, or `CO+AU`. Third, steady-state CPU inference (`655.63 ms/pair` in `Trials 3–5` vs. `43.584 ms/pair` for single-pair dense semantic scoring `B4`) highlights unbatched pairwise `(skill, snippet)` embedding computation inside `evaluate_skill_evidence()` as the dominant latency cost.

### Subsection C — Limitations

1. **Synthetic Dataset & Construct / Integration Coupling:** All `50` resumes, `6` job descriptions, and `300` relevance judgments are synthetic and author-constructed. Even though ground-truth labels were frozen pre-execution without inspecting model outputs, the rubric shares conceptual criteria (`RELATED_CLUSTERS`, practical-section skill filtering, and experience-duration thresholds) with internal `JF`, `SE`, and `ER` rules. Results demonstrate internal consistency on structured synthetic templates, not external validity, real-world generalization, or general superiority over keyword matching.
2. **Post-Hoc Tie-Breaking & Top-5 Ceiling:** SHA-256 tie-breaking was applied post-hoc as a deterministic sensitivity check rather than pre-registered in the original protocol, and neither hash ordering nor `resume_id` ordering is claimed to be statistically neutral. Moreover, `6` positive resumes per job cap `Recall@5` at `0.8333` and saturate Top-5 metrics once `K1`/`W1` fall below Rank 5.
3. **Confounded Ablation Attribution & Shared Timing:** Normalized sub-ensembles vary both feature sets and pillar weights simultaneously, preventing causal isolation of single pillars. In runtime logging, `Ablation A` includes internal `ER` execution time, `Ablation B` and `Ablation C` share identical `dt_ab` runtime measurements (`815.180 ms/pair`) rather than independent benchmarks, and a 5-pair warm-up left `Trial 1` (`416.25 s`) `2.12×` slower than steady-state `Trials 3–5` (`196.69 s`).
4. **Scope of Fairness & Trust Claims:** `TrustHire-Rank-Holdout-v1` contains no protected-attribute labels and assesses neither algorithmic fairness (`DPD`, `EOD`) nor real-world credential authenticity. Existing CTFS weights (`0.35 / 0.25 / 0.20 / 0.10 / 0.10`) remain expert-defined heuristic parameters pending external empirical validation.
