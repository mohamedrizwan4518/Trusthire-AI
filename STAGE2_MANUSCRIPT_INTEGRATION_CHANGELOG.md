# Stage 2 Manuscript Integration Changelog

**Updated Manuscript Document:** [IEEE_RESEARCH_PAPER_ALIGNMENT.md](file:///c:/Users/smile/Desktop/trusthire/documentation/IEEE_RESEARCH_PAPER_ALIGNMENT.md)  
**Integration Sources:**
- [STAGE2_IEEE_REPORTING_PACKAGE_FINAL.md](file:///c:/Users/smile/Desktop/trusthire/STAGE2_IEEE_REPORTING_PACKAGE_FINAL.md)
- [STAGE2_METHODOLOGY_AUDIT.md](file:///c:/Users/smile/Desktop/trusthire/STAGE2_METHODOLOGY_AUDIT.md)
- [RANKING_HOLDOUT_AND_ABLATION_PROTOCOL.md](file:///c:/Users/smile/Desktop/trusthire/RANKING_HOLDOUT_AND_ABLATION_PROTOCOL.md)
- [RANKING_HOLDOUT_ABLATION_RESULTS.md](file:///c:/Users/smile/Desktop/trusthire/RANKING_HOLDOUT_ABLATION_RESULTS.md)
- [datasets/ranking_holdout_results.json](file:///c:/Users/smile/Desktop/trusthire/datasets/ranking_holdout_results.json) (`SHA-256`: `76a260b18bbbf25523d0bebf5ad34da2b126d39e9ebff967a782ca1a4bec1841`)

---

## 1. Sections Added

1. **Section `4.6 Experiment F — Multi-Domain Ranking Holdout and Ablation Evaluation`:**
   - Documents the disjoint `50` resumes × `6` technical job descriptions (`300` pairs) cohort (`TrustHire-Rank-Holdout-v1`), per-job `min_experience_years` settings, `6` positive candidates per job (`max Recall@5 = 5/6 = 0.8333`), pre-execution cryptographic freeze (`SHA-256: 76a260b18bbbf25523d0bebf5ad34da2b126d39e9ebff967a782ca1a4bec1841`), synthetic construct/integration coupling disclosures, all `9` baseline and normalized sub-ensemble configurations, protocol vs. post-hoc tie-breaking rules, and CPU-only execution hardware/software metadata over `N = 5` trials (`768.50 ms` model load, `198.37 ms` parsing, `5`-pair warm-up excluded).
2. **Section `5.6 Experiment F — Multi-Domain Ranking Holdout and Ablation Results`:**
   - Presents the corrected baseline and sub-ensemble comparison results, three-key tie-breaking sensitivity (`orig_asc_id`, post-hoc `sha256(resume_id)`, `adversarial_desc`), coupled archetype mean ranks and `ER` full-list rank shifts (`36–41/50` per job despite Top-5 metric saturation), pairwise vs. trial-average computational latencies, five-trial vs. steady-state (`Trials 3–5`) arithmetic reconciliation, and the shared `B`/`C` timing disclosure (`dt_ab`).

---

## 2. Sections Modified

1. **Header Scope Notice:** Added Stage 2 protocol, results, methodology audit, final reporting package, and `datasets/ranking_holdout_results.json` references without modifying prior Stage 1 provenance links.
2. **Section `3.3` (`JF` Formula Provenance Note):** Retained the verified `JF` formulation and added an explicit provenance note mapping current code (`matcher.py`) vs. historical Phase 2 (`EXPERIMENTAL_BENCHMARK_REPORT.md`).
3. **Section `3.6` (`Computational Complexity`):** Preserved `TrustHire-Bench-v1.1` latency (`492.87 ms/pair`) and incorporated Stage 2 multi-trial CPU-only observed latency (`815.240 ± 620.072 ms/pair`; `655.63 ms/pair` steady-state in `Trials 3–5`) plus explicit GPU/FLOP profiling placeholder.
4. **Section `6` (`Threats to Validity`):** Added six Stage 2 threats: synthetic construct/integration coupling, post-hoc `sha256` tie-breaking sensitivity (with explicit non-neutrality disclaimer), normalized ablation weight confounding (`JF`: `100% → 35%`), shared `B`/`C` timing instrumentation (`dt_ab` and `ER` inside `A`/`B`), Top-5 metric saturation (`|R_j| = 6`), and CPU timing variance (`Trial 1` `416.25 s` vs. `Trials 3–5` `196.69 s`). Preserved all existing Bench-v1.1, Holdout-v1, parser/verifier, and construct/external threats.
5. **Section `7` (`Future Work`):** Expanded to cover independent human-annotated multi-domain datasets, diverse real-world resume layouts/OCR/languages, strictly controlled fixed-weight ablations, decoupled independent runtime profiling with snippet embedding caching/GPU sweeps, and larger-scale demographic fairness + mitigation evaluations.
6. **Section `8` (`Cross-Report Consistency Verification`):** Added two Stage 2 verification rows covering protocol, results JSON, methodology audit, and final reporting package alignment, while keeping `Bench-v1.1` and `Holdout-v1` rows separate.
7. **Section `9` (`Author Confirmation & Outstanding Research Gaps`):** Updated to reflect completed Stage 2 CPU profiling while retaining unresolved gaps (author list/venue/citations, historical `JF` baseline confirmation, GPU/FLOP profiling, real-world IRB cohorts, and ethics approval statement).

---

## 3. Tables Added

All new tables reside in **Section 5.6** (numbering continues cleanly after Tables I–V in the manuscript):
- **Table VI:** *Baseline & Sub-Ensemble Ranking Comparison (`TrustHire-Rank-Holdout-v1`, `k = 5`)* — reports `B1` and `B2` under both protocol `(-score, resume_id)` and post-hoc `(-score, sha256(resume_id))`, alongside invariant `B3–B5` and `Ablations A–D`.
- **Table VII:** *Three-Key Deterministic Tie-Breaking Sensitivity Analysis* — preserves `orig_asc_id`, post-hoc `sha256(resume_id)`, and `adversarial_desc` outcomes (`[0.8667, 1.0000]` `P@5`, `0..4` keyword intrusions on `4/6` tied jobs).
- **Table VIII:** *Coupled Sub-Ensemble Archetype Mean Ranks (`Scores`) & `ER` Full-List Rank Shifts (`A → B → C → D`)* — documents `C1 ↔ G1`, `M1` Rank `#6`, and `K1`/`W1` separation (`6.17/6.83 → 12.67 → 23.67/24.00`) with non-causal weight-redistribution framing.
- **Table IX:** *Stage 2 Computational Latency — Pairwise (`n = 1,500`) vs. Trial-Average (`N = 5`)* — pairs individual pair min/max against trial-total and trial-average (`total/300`) min/max across all `9` methods, annotated with `A`'s internal `ER` execution and `B`/`C`'s shared `dt_ab` timer, plus explicit `5`-trial (`244,572.07 ms` vs. `244,572.04 ms`) and `Trials 3–5` steady-state (`196,688.97 ± 387.03 ms`, `655.63 ms/pair`) reconciliation.

---

## 4. Formula Decisions

- **Preserved Formulas Unchanged:**
  - `CTFS = 0.35 JF + 0.25 SE + 0.20 ER + 0.10 CO + 0.10 AU` (untouched).
  - `JF = 0.55 M_req + 0.29 S + 0.10 T + 0.06 ED` with `M_req` tier weights `(w_m=0.78, w_p=0.17, w_o=0.05)` (untouched).
- **Reconciliation Investigation Result:**
  - Direct verification of [backend/matching/matcher.py](file:///c:/Users/smile/Desktop/trusthire/backend/matching/matcher.py#L203-L312), [backend/scoring/ctfs_engine.py](file:///c:/Users/smile/Desktop/trusthire/backend/scoring/ctfs_engine.py#L183), and [datasets/latest_evaluation_results.json](file:///c:/Users/smile/Desktop/trusthire/datasets/latest_evaluation_results.json) confirms that `0.55 M_req + 0.29 S + 0.10 T + 0.06 ED` (`w_m=0.78, w_p=0.17, w_o=0.05`) is **already** the active implementation used in both post-improvement `TrustHire-Bench-v1.1` (`NDCG@5 = 1.0000`, `492.87 ms/pair`) and all **Stage 2** (`TrustHire-Rank-Holdout-v1`) runs.
  - The prior parameterization (`0.47 M_req + 0.35 S + 0.12 T + 0.06 ED`; `0.65/0.25/0.10`) belongs strictly to the Phase 2 pre-component-fix snapshot recorded in [EXPERIMENTAL_BENCHMARK_REPORT.md](file:///c:/Users/smile/Desktop/trusthire/EXPERIMENTAL_BENCHMARK_REPORT.md) (preserved as the `CTFS Historical Pre-Component-Fix Baseline` row in Table II).
  - Retained Section 3.3's current `JF` formula and added an explicit provenance & author-confirmation note documenting this exact version mapping.

---

## 5. Historical Results Preserved

- **`TrustHire-Bench-v1.1` (`Table II` & Sections `4.1`, `5.1`, `5.4`):** Preserved cleanly and separately from Stage 2 (`P@5 = 0.8000`, `R@5 = 1.0000`, `NDCG@5 = 1.0000`, `F1 = 0.8889`, `492.87 ms/pair`, plus historical pre-fix `NDCG@5 = 0.9260`, `876.48 ms/pair`, and fairness `DPD = 0.0000`, `EOD = 0.2667` with denoms `5` and `3`, `FPR = 0.0`).
- **`TrustHire-Evidence-Holdout-v1` (`Table III` & Sections `4.2`, `5.2`):** Preserved unmodified (`70/73 = 0.9589`, `Macro-F1 = 0.9307`, plus `Bench-v1.1` before/after `32`-claim `0.8125 → 1.0000`).
- **Parser & Software Checks (`Sections 5.3`, `5.5`):** Preserved unmodified (`C1–C7`, `29/29` pytest, `3/3` Vitest, `2387` Vite modules).
- **Stage 2 Frozen Raw Record (`datasets/ranking_holdout_results.json`):** Original `(-score, resume_id)` metrics (`1.0000`, `0` intrusions) and 2-decimal trial totals (`244,572.07 ms`) remain untouched on disk and are explicitly reported alongside post-hoc sensitivity (`sha256`, descending IDs) and `.1f` stdout reconciliation (`244,572.04 ms`).

---

## 6. Outstanding Author-Confirmation Items

1. **Author Metadata, Venue & Verified Citations:** Author list, institutional affiliations, target IEEE conference/journal, and verified DOIs/BibTeX entries for Table I (`Related Work`) and prose citations.
2. **Historical vs. Current `JF` Presentation (`Section 3.3` & Table II):** Confirm retaining the explicit note mapping `0.55/0.29/0.10/0.06` (current + Stage 2) vs. `0.47/0.35/0.12/0.06` (`EXPERIMENTAL_BENCHMARK_REPORT.md` historical Table II baseline).
3. **Formal GPU / Transformer Complexity Profiling:** Formal encoder FLOPs, memory footprint, GPU runtime benchmarks, and decoupled `JF` vs. `ER` / `B` vs. `C` timing runs if targeted for camera-ready follow-up.
4. **IRB / Governance Statement:** Confirm synthetic-only non-PII exemption wording (or IRB protocol for future real human-annotated evaluations).
