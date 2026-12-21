# Stage 2 Ranking Holdout & Ablation Methodology Audit

**Audit Type:** Strictly Read-Only Methodological Audit (no application code, CTFS weights, datasets, or IEEE paper files modified)  
**Primary Audited Files:**
- [RANKING_HOLDOUT_AND_ABLATION_PROTOCOL.md](file:///c:/Users/smile/Desktop/trusthire/RANKING_HOLDOUT_AND_ABLATION_PROTOCOL.md)
- [RANKING_HOLDOUT_ABLATION_RESULTS.md](file:///c:/Users/smile/Desktop/trusthire/RANKING_HOLDOUT_ABLATION_RESULTS.md)
- [datasets/ranking_holdout_dataset.json](file:///c:/Users/smile/Desktop/trusthire/datasets/ranking_holdout_dataset.json) (SHA-256 verified: `76a260b18bbbf25523d0bebf5ad34da2b126d39e9ebff967a782ca1a4bec1841`)
- [datasets/ranking_holdout_results.json](file:///c:/Users/smile/Desktop/trusthire/datasets/ranking_holdout_results.json)
- [scripts/evaluate_ranking_holdout_ablation.py](file:///c:/Users/smile/Desktop/trusthire/scripts/evaluate_ranking_holdout_ablation.py)
- Generator reference in scratch: `build_ranking_holdout_dataset.py`
- Production scoring/baseline modules: [backend/matching/matcher.py](file:///c:/Users/smile/Desktop/trusthire/backend/matching/matcher.py), [backend/evidence/verifier.py](file:///c:/Users/smile/Desktop/trusthire/backend/evidence/verifier.py), [backend/scoring/ctfs_engine.py](file:///c:/Users/smile/Desktop/trusthire/backend/scoring/ctfs_engine.py), [backend/services/evaluation_service.py](file:///c:/Users/smile/Desktop/trusthire/backend/services/evaluation_service.py)

---

## Executive Summary & Verdict

- **Overall Recommendation:** **CONDITIONAL — SUITABLE FOR IEEE REPORTING ONLY WITH EXPLICIT METHODOLOGY DISCLOSURES AND TIE-BREAKER SUPPLEMENT.**
- The Stage 2 evaluation arithmetic (`Precision@5`, `Recall@5`, `NDCG@5`, `F1@5`, macro-averaging, theoretical max `Recall@5 = 0.8333`), five independent timed runs (`N = 5`, `n = 1,500` pair observations), cryptographic pre-run dataset freeze (`SHA-256` asserted before inference), and sub-ensemble score formulas (`A, B, C, D`) are **mathematically verified**.
- However, the audit uncovered **two Critical** and **three Major** methodological issues that materially affect how Stage 2 results must be interpreted and reported in an IEEE paper:
  1. **Critical — Tie-Breaking Bias:** `resume_id` assignment (`RH01..RH50`) correlates deterministically with candidate archetype ordering (`S1 < S2 < G1 < G2 < M1 < C1 < K1 < W1`). Under `(-score, resume_id)`, exact keyword score ties on `JH1, JH2, JH3, JH5` artificially push `K1_KeywordStuffed` out of the Top-5, inflating `B1_keyword` and `B2_weighted_keyword` from a neutral hash-based tie-break `P@5 = 0.9333` (`NDCG@5 = 0.8739`, `KW_Int = 2`) up to `1.0000` (`KW_Int = 0`).
  2. **Critical — Ground-Truth Incorporation / Construct Bias:** While `compute_blind_rubric_label()` is execution-blinded (zero `backend.*` imports and dataset frozen before evaluation), its synthetic rubric explicitly uses `RELATED_CLUSTERS`, practical-vs-bare-skill distinction, and experience/mandatory thresholds that mirror TrustHire AI's internal `JF`, `SE`, and `ER` heuristics.
  3. **Major — Ablation B vs. C Timing Reuse Bug & ER Inside `dt_match`:** In [scripts/evaluate_ranking_holdout_ablation.py](file:///c:/Users/smile/Desktop/trusthire/scripts/evaluate_ranking_holdout_ablation.py#L290-L312), `evaluate_candidate_job_match()` internally executes `_compute_experience_relevance()` (`ER`), so `A_jf_only` and `B_jf_se` both include `ER` compute time, and `B_jf_se` and `C_jf_se_er` append the exact same `dt_ab = dt_match + dt_se` variable, producing byte-for-byte identical timing statistics (`815.180 ± 620.057 ms`).
  4. **Major — Weight-Shrinkage Attribution in Normalized Ablations:** Re-normalizing weights (`0.35 → 0.60 → 0.80 → 1.00`) simultaneously adds new pillars (`SE`, `ER`, `CO+AU`) and shrinks the relative influence of earlier pillars (`JF` drops from `100%` in `A` to `58.33%` in `B`, `43.75%` in `C`, and `35.0%` in `D`).
  5. **Major — Cold-Transient Latency Outlier (`Trial 1` vs. Steady State) & Top-5 Metric Saturation:** A minimal `5`-pair warm-up (`RH01..RH05` on `JH1`) left `Trial 1` (`416.25 s`) over `2.1×` slower than `Trials 3–5` (`196.37–197.12 s`), inflating aggregate `std = 620.072 ms` and `max = 5699.325 ms`. Meanwhile, Top-5 effectiveness metrics saturate at `Ablation B` (`1.0000`), masking large rank shifts in `C` and `D` below Top-5.

---

## 1. Critical Findings

### C1. Systematic `resume_id` Tie-Breaking Bias Favoring Keyword Baselines (`B1`, `B2`)

- **Evidence:** In `build_ranking_holdout_dataset.py` (lines `356–390+`), domain resumes `RH01..RH48` are generated in strict archetype order within each 8-resume block (`D1..D6`):
  1. `+0`: `S1_ExperiencedRich` (`rel = 2`)
  2. `+1`: `S2_ExperiencedConcise` (`rel = 2`)
  3. `+2`: `G1_StrongGrad_InternProj` (`rel = 1` or `2`)
  4. `+3`: `G2_Grad_ProjectsOnly` (`rel = 1`)
  5. `+4`: `M1_MidPartial` (`rel = 1`)
  6. `+5`: `C1_CareerChanger` (`rel = 1`)
  7. `+6`: `K1_KeywordStuffed` (`rel = 0`)
  8. `+7`: `W1_CourseworkOnly` (`rel = 0`)
- Because [scripts/evaluate_ranking_holdout_ablation.py](file:///c:/Users/smile/Desktop/trusthire/scripts/evaluate_ranking_holdout_ablation.py#L394) sorts via `key=lambda x: (-x["score"], x["resume_id"])`, any exact score tie systematically assigns higher ranks to `S1, S2, G1, G2, C1` and pushes `K1` (`RH07, RH15, RH23, RH31, RH39, RH47`) below them.
- **Exact Tied Top-8 Scores (Re-verified across all 300 pairs):**
  - **4 of 6 jobs (`JH1, JH2, JH3, JH5`)** produce exact score ties spanning the Rank 5 / Rank 6 cutoff, and **3 of 6 jobs (`JH1, JH2, JH5`)** tie `K1` directly with `#1 S1`:
    - `JH1` (`B1 = 77.78`, `B2 = 95.0`): 6-way tie (`RH01 S1, RH02 S2, RH03 G1, RH04 G2, RH06 C1, RH07 K1`) for Top-5 slots.
    - `JH2` (`B1 = 88.89`, `B2 = 95.0`): 6-way tie (`RH09 S1, RH10 S2, RH11 G1, RH12 G2, RH14 C1, RH15 K1`) for Top-5 slots.
    - `JH3` (`B1 = 88.89`, `B2 = 95.0` after `S1, S2 = 100.0`): 4-way tie (`RH19 G1, RH20 G2, RH22 C1, RH23 K1`) for Ranks #3–#5.
    - `JH5` (`B1 = 88.89`, `B2 = 95.0`): 6-way tie (`RH33 S1, RH34 S2, RH35 G1, RH36 G2, RH38 C1, RH39 K1`) for Top-5 slots.

#### Verified Tie-Breaking Sensitivity Table (Original Preserved vs. Hash & Adversarial)

| Method | Tie-Break Rule | P@5 | R@5 | NDCG@5 | F1@5 | Top-5 KW/CW Intrusions |
|---|---|---:|---:|---:|---:|---:|
| `B1_keyword` | Original `(-score, resume_id)` | `1.0000` | `0.8333` | `1.0000` | `0.9091` | `0` |
| `B1_keyword` | **Neutral SHA-256 `(-score, sha256(resume_id))`** | **`0.9333`** | **`0.7778`** | **`0.8739`** | **`0.8485`** | **`2`** |
| `B1_keyword` | Adversarial Desc `(-score, -int_id)` | `0.8667` | `0.7222` | `0.6245` | `0.7879` | `4` |
| `B2_weighted_keyword` | Original `(-score, resume_id)` | `1.0000` | `0.8333` | `1.0000` | `0.9091` | `0` |
| `B2_weighted_keyword` | **Neutral SHA-256 `(-score, sha256(resume_id))`** | **`0.9333`** | **`0.7778`** | **`0.8739`** | **`0.8485`** | **`2`** |
| `B2_weighted_keyword` | Adversarial Desc `(-score, -int_id)` | `0.8667` | `0.7222` | `0.6245` | `0.7879` | `4` |
| `B3_tfidf` | All 3 rules (invariant) | `0.9667` | `0.8056` | `0.9826` | `0.8788` | `1` |
| `B4_semantic` | All 3 rules (invariant) | `0.9000` | `0.7500` | `0.8586` | `0.8182` | `3` |
| `B5_weighted_semantic` | All 3 rules (invariant) | `1.0000` | `0.8333` | `0.9117` | `0.9091` | `0` |
| `A_jf_only` | All 3 rules (invariant) | `1.0000` | `0.8333` | `0.9371` | `0.9091` | `0` |
| `B_jf_se` | All 3 rules (invariant) | `1.0000` | `0.8333` | `1.0000` | `0.9091` | `0` |
| `C_jf_se_er` | All 3 rules (invariant) | `1.0000` | `0.8333` | `1.0000` | `0.9091` | `0` |
| `D_full_ctfs` | All 3 rules (invariant) | `1.0000` | `0.8333` | `1.0000` | `0.9091` | `0` |

- **Interpretation:** `B3..B5` and `A..D` are `100%` tie-breaker invariant due to continuous TF-IDF/semantic/evidence scoring. In contrast, `B1` and `B2` owed their apparent `1.0000` score in [RANKING_HOLDOUT_ABLATION_RESULTS.md](file:///c:/Users/smile/Desktop/trusthire/RANKING_HOLDOUT_ABLATION_RESULTS.md#L33-L45) to lucky `resume_id` ordering; under a neutral pre-registered SHA-256 tie-breaker, both drop to `P@5 = 0.9333` / `NDCG@5 = 0.8739` with `2` keyword-stuffed intrusions, cleanly demonstrating TrustHire AI's practical advantage over exact-keyword baselines.

### C2. Ground-Truth Construct / Incorporation Bias in Synthetic Rubric

- **Verified Blinding & Freeze:**
  - `build_ranking_holdout_dataset.py` contains zero `backend.*` imports, derives relevance labels purely from structural metadata (`_meta`) and job specs via `compute_blind_rubric_label()` (lines `307–336`), and `ranking_holdout_dataset.json` passed `EXPECTED_DATASET_SHA256` (`76a260b18bbbf25523d0bebf5ad34da2b126d39e9ebff967a782ca1a4bec1841`) inside [scripts/evaluate_ranking_holdout_ablation.py](file:///c:/Users/smile/Desktop/trusthire/scripts/evaluate_ranking_holdout_ablation.py#L177-L180) before inference began.
- **Identified Feature Overlap (Construct/Incorporation Bias):**
  - Comparing `compute_blind_rubric_label()` against [backend/matching/matcher.py](file:///c:/Users/smile/Desktop/trusthire/backend/matching/matcher.py#L90-L240) and [backend/evidence/verifier.py](file:///c:/Users/smile/Desktop/trusthire/backend/evidence/verifier.py#L14-L195) reveals shared structural assumptions:
    1. **Related-Skill Clusters:** The rubric uses `RELATED_CLUSTERS` (`_has_related`) for partial credit on Grade 1, mirroring `matcher._find_related_skill()`.
    2. **Provenance Filtering:** The rubric accepts only `meta["practical_skills"]` (skills corroborated by experience, internships, projects, or certifications) and excludes bare `Skills:`/`Coursework:`, directly mirroring `verifier.PRACTICAL_SOURCES` and `K1`/`W1` penalties in `SE`/`CO`/`AU`.
    3. **Threshold Alignment:** Grade 2 (`exact_ratio >= 0.75` and `ft_years >= max(0.5, 0.75 * y_min)`, or practical execution when `y_min == 0`) parallels `JF` mandatory weighting (`0.78`), `ER` duration ratio + `practical_equiv_years`, and `AU` execution artifacts.
- **IEEE Threat to Validity:** Stage 2 proves **internal construct fidelity and architectural consistency** across 6 synthetic domains, NOT external generalization against independent human recruiter judgments.

---

## 2. Major Findings

### M1. Ablation B vs. C Timing Reuse Bug & Unseparated `ER` Execution Inside `JF`

- **Exact Bug Location:** [scripts/evaluate_ranking_holdout_ablation.py](file:///c:/Users/smile/Desktop/trusthire/scripts/evaluate_ranking_holdout_ablation.py#L288-L312):
  1. Calling `evaluate_candidate_job_match()` executes **both** `JF` and `_compute_experience_relevance()` (`ER`) inside [backend/matching/matcher.py](file:///c:/Users/smile/Desktop/trusthire/backend/matching/matcher.py#L250-L308). Yet `dt_match` is logged solely as `A_jf_only` latency (`241.319 ± 148.246 ms`).
  2. Immediately below, `dt_ab = dt_match + dt_se` is appended **identically** to both `pair_latencies["B_jf_se"]` and `pair_latencies["C_jf_se_er"]`, and `trial_sum["B_jf_se"]` / `trial_sum["C_jf_se_er"]` accumulate the same `dt_ab`.
- **Consequence:** In [datasets/ranking_holdout_results.json](file:///c:/Users/smile/Desktop/trusthire/datasets/ranking_holdout_results.json), `B_jf_se` and `C_jf_se_er` report byte-for-byte identical timing (`mean = 815.18 ms`, `std = 620.057 ms`, `min = 137.617 ms`, `max = 5699.227 ms`, `trial_total mean = 244553.89 ms`), even though `A/B` conceptually omit `ER` and `C` includes `ER`.

### M2. Ablation B vs. C Score Invariance vs. Actual Sub-Cutoff & Within-Tier Rank Shifts

- **Is ER actually computed and included in `C_jf_se_er`?** **Yes.** Line `296–306` computes:
  - `s_b = round((0.35 * jf + 0.25 * se) / 0.60, 2)`
  - `s_c = round((0.35 * jf + 0.25 * se + 0.20 * er) / 0.80, 2)`
- **Why do aggregate Top-5 metrics stay identical between `B` and `C` (`1.0000, 0.8333, 1.0000, 0.9091`)?**
  - **Every job shows real rank changes (36–41 out of 50 candidates shift rank per job):**
    - `JH1`: `38/50` shifted (`RH03 G1: 3→4`, `RH06 C1: 4→3`)
    - `JH2`: `40/50` shifted (`RH11 G1: 3→4`, `RH14 C1: 4→3`, `RH15 K1: 6→7`, `RH13 M1: 8→6`)
    - `JH3`: `36/50` shifted (`RH19 G1: 3→4`, `RH22 C1: 4→3`)
    - `JH4`: `41/50` shifted (`0` top-6 rank shifts; `S1, S2, G1` remain Top-3)
    - `JH5`: `40/50` shifted (`RH35 G1: 3→4`, `RH38 C1: 4→3`)
    - `JH6`: `38/50` shifted (`RH43 G1: 3→4`, `RH46 C1: 4→3`)
  - Across `JH1, JH2, JH3, JH5, JH6`, `ER` elevates `C1_CareerChanger` (`3 yr` engineering work + domain projects) over `G1_StrongGrad_InternProj` (`0 yr` FT work + internship) within Ranks 3–4, while both share `Grade 1`, leaving `P@5`, `R@5`, `NDCG@5`, and `F1@5` invariant! Meanwhile outside Top-5, `ER` widens separation between genuine mid-career partial matches (`M1` rises `6.33 → 6.00`, reaching Rank 6 on `JH2`) and non-experienced distractors (`K1`/`W1` mean rank worsens from `8.17 / 8.67` in `B` to `12.67 / 12.67` in `C`).

### M3. Weight-Shrinkage Attribution Effect Across Normalized Ablations

- Exact normalized weights applied in [scripts/evaluate_ranking_holdout_ablation.py](file:///c:/Users/smile/Desktop/trusthire/scripts/evaluate_ranking_holdout_ablation.py#L295-L315) (and [backend/scoring/ctfs_engine.py](file:///c:/Users/smile/Desktop/trusthire/backend/scoring/ctfs_engine.py#L6-L12)):

| Ablation | Effective `JF` | Effective `SE` | Effective `ER` | Effective `CO` | Effective `AU` | Denominator |
|---|---:|---:|---:|---:|---:|---:|
| `A_jf_only` | `100.00%` | `0.00%` | `0.00%` | `0.00%` | `0.00%` | `0.35` |
| `B_jf_se` | `58.33%` | `41.67%` | `0.00%` | `0.00%` | `0.00%` | `0.60` |
| `C_jf_se_er` | `43.75%` | `31.25%` | `25.00%` | `0.00%` | `0.00%` | `0.80` |
| `D_full_ctfs` | `35.00%` | `25.00%` | `20.00%` | `10.00%` | `10.00%` | `1.00` |

- Because normalized weights rescale dynamically, performance shifts from `A → B → C → D` reflect **both** newly added signal information and the proportional dilution of `JF`'s weight (`100% → 35%`). For example, `D_full_ctfs`'s dramatic rejection of `K1`/`W1` (mean rank `12.67/12.67 → 23.67/24.00`) arises from adding `CO` and `AU` (`20%` combined) *plus* reducing `JF` weight from `43.75%` to `35.00%`.

### M4. High Latency Variance, Cold-Run Skew (`Trial 1`), and Unpaired `SE` Loop Overhead

- **Verified 5 Independent Trials:** All 5 loops ran independently (`n_observations = 1,500`), with monotonically distinct `D_full_ctfs` trial totals:
  - `Trial 1`: `416,254.1 ms` (`416.25 s`)
  - `Trial 2`: `216,539.2 ms` (`216.54 s`)
  - `Trial 3`: `196,573.1 ms` (`196.57 s`)
  - `Trial 4`: `196,373.1 ms` (`196.37 s`)
  - `Trial 5`: `197,120.7 ms` (`197.12 s`)
- **Two Verified Root Causes for `std = 620.072 ms` and `max = 5699.325 ms` on CPU (`torch 2.15.0+cpu`, `GPU: False`):**
  1. **Warm-up Scope Too Narrow:** The untimed warm-up ran only `5` pairs (`parsed_resumes[:5]` on `parsed_jobs[0]`, lines `196–205`), leaving `Trial 1` (`2.12×` slower than `Trials 3–5` steady state of `~196.7 s`) exposed to cold cache/CPU scheduling transients and spiking the `5.699 s` max tail.
  2. **Algorithmic Cost of `SE` Evidence Embeddings:** Inside `evaluate_skill_evidence()` ([backend/evidence/verifier.py](file:///c:/Users/smile/Desktop/trusthire/backend/evidence/verifier.py#L204-L234)), `compute_pairwise_semantic_similarity()` encodes `(skill, snippet)` pairs repeatedly for every evaluated skill × every candidate snippet without cross-pair batching/caching (`B_jf_se` adds `~573.9 ms` on average over `A_jf_only`, with heavy skew between rich `S1` resumes and minimal `W1/X1/X2` resumes).

---

## 3. Verified Calculations & Baseline Integrity

- **Metric Implementation Audit ([backend/services/evaluation_service.py](file:///c:/Users/smile/Desktop/trusthire/backend/services/evaluation_service.py#L64-L88)):**
  - `Precision@5`: `sum(1 for r in top_k if r >= 1) / k` — verified exact binary threshold (`rel >= 1`).
  - `Recall@5`: `sum(1 for r in top_k if r >= 1) / total_relevant` — verified; since every job has `total_relevant = 6`, theoretical ceiling is `5 / 6 = 0.8333`.
  - `F1@5`: Harmonic mean `2 * P * R / (P + R)` — ceiling `2 * 1 * (5/6) / (11/6) = 10 / 11 = 0.9091`.
  - `NDCG@5`: `sum((2^r - 1) / log2(idx + 2))` normalized against ideal Top-5 graded gain (`r ∈ {0, 1, 2}`).
  - **Macro-averaging:** Unweighted mean over all `6` jobs (`n = 6`), matching `ranking_holdout_results.json` across all 9 methods (`verified_exact_match = True` for every metric and intrusion count in `audit_stage2.py`).
- **Baseline Isolation Verified:** `B1..B5` execute cleanly without leaking `SE`, `ER`, `CO`, or `AU` features; `B5_weighted_semantic` cleanly blends `0.55 * req_skill_score + 0.45 * sem_score` without `ER` or `Education`.

---

## 4. Recommended Corrections (For Future Reporting / Protocol Updates)

1. **Report Neutral Hash Tie-Breaking Results Alongside Original in IEEE Manuscript:** Keep `datasets/ranking_holdout_results.json` archived as the historical Trial-1–5 record, and report the SHA-256 tie-breaker numbers for `B1`/`B2` (`P@5 = 0.9333, NDCG@5 = 0.8739, KW_Int = 2`) alongside original tie-break sensitivity (`KW_Int = 0..4`), noting why continuous TrustHire AI scores are invariant (`0` ties at cutoffs).
2. **Disclose Synthetic Construct / Incorporation Bias Explicitly:** State clearly in the IEEE *Threats to Validity* and *Experimental Setup* sections that Stage 2 relevance labels follow a blinded author-written rubric sharing structural domain definitions (`RELATED_CLUSTERS`, practical-vs-bare-skill distinction, and duration heuristics) with TrustHire AI, so Stage 2 evaluates controlled architectural behavior rather than independent human-recruiter validity.
3. **Annotate `B` vs. `C` Timing Sharing & Report Sub-Cutoff Evidence for Ablation C/D:** Do not present `815.180 ms` as independent timing for `B` excluding `ER`; note that `ER` is evaluated inside `evaluate_candidate_job_match()` (`241.319 ms`) and that `C` shares `B`'s measured pipeline wall time in the Stage 2 log, while emphasizing **distractor rank separation (`K1`/`W1` mean rank `8.17/8.67 → 12.67/12.67 → 23.67/24.00`)** and **`C1`/`G1`/`M1` rank shifts** rather than saturated Top-5 metrics alone.
4. **Report Both Full 5-Trial Latency (`815.24 ± 620.07 ms`) and Steady-State Trials 3–5 (`~196.7 s / 300 pairs ≈ 655.7 ms/pair`):** Clarify that `Trial 1` (`416.25 s`) reflects cold warm-up/CPU contention on unbatched `all-MiniLM-L6-v2` inference (`torch 2.15.0+cpu`, no GPU), and note batching/caching of snippet embeddings as a concrete engineering optimization.

---

## 5. Final IEEE Reporting Readiness Verdict

- **Status:** **CONDITIONALLY READY FOR IEEE REPORTING**
- **Scientifically Valid Claims Supported by Stage 2 Data:**
  - Full CTFS (`D`) achieves deterministic, tie-invariant `P@5 = 1.0000`, `NDCG@5 = 1.0000`, and `0` keyword/coursework Top-5 intrusions across 6 synthetic technical domains, while outperforming `B3_tfidf` (`0.9826` `NDCG@5`, `1` intrusion), `B4_semantic` (`0.8586` `NDCG@5`, `3` intrusions), `B5_weighted_semantic` (`0.9117` `NDCG@5`), and `A_jf_only` (`0.9371` `NDCG@5`).
  - Under neutral SHA-256 tie-breaking, exact-keyword baselines (`B1`, `B2`) suffer `2` keyword-stuffed Top-5 intrusions (`NDCG@5 = 0.8739`) due to discrete tie collisions, whereas adding `SE` (`B`) resolves within-tier ranking ordering (`NDCG@5: 0.9371 → 1.0000`), `ER` (`C`) separates domain work/career-changers (`C1: 4.00 → 3.17`, `K1/W1: 8.17/8.67 → 12.67`), and `CO + AU` (`D`) pushes bare-keyword/coursework profiles far below qualified candidates (`K1/W1: 12.67 → 23.67/24.00`).
- **Claims That Must NOT Be Made:**
  - Do not claim `B1`/`B2` achieved `1.0000` Top-5 precision without noting tie-breaking luck (`0.9333` under SHA-256 hash).
  - Do not claim `B` and `C` have independently benchmarked runtime latencies.
  - Do not claim Stage 2 proves real-world predictive validity, weight optimality, or freedom from incorporation bias.
