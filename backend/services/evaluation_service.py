import json
import math
from pathlib import Path
import time
from typing import Any, Dict, List

from backend.ai.embeddings import (
    compute_pairwise_semantic_similarity,
    get_embedding_backend_name,
)
from backend.evidence.verifier import evaluate_skill_evidence
from backend.fairness.evaluator import evaluate_fairness
from backend.matching.matcher import (
    _compute_tfidf_weighted_score,
    evaluate_candidate_job_match,
)
from backend.nlp.jd_parser import parse_job_description
from backend.nlp.resume_parser import parse_resume_text
from backend.scoring.ctfs_engine import CTFS_WEIGHTS, compute_ctfs_score

DEFAULT_DATASET_PATH = Path(__file__).resolve().parent.parent.parent / "datasets" / "benchmark_dataset.json"

EVIDENCE_CLASSES = (
    "Strong Evidence",
    "Moderate Evidence",
    "Limited Evidence",
    "No Supporting Evidence Found",
)

# In-memory cache of last genuine evaluation run; None means "Not Evaluated"
_LAST_EVALUATION_RESULT: Dict[str, Any] | None = None


def _score_keyword_baseline(parsed_cand: Dict[str, Any], jd_parsed: Dict[str, Any]) -> float:
    cand_skills = {s["canonical_name"].lower() for s in parsed_cand.get("skills", [])}
    all_req = list(
        dict.fromkeys(
            jd_parsed.get("mandatory_skills", [])
            + jd_parsed.get("preferred_skills", [])
            + jd_parsed.get("optional_skills", [])
        )
    )
    if not all_req:
        return 0.0
    matched = sum(1 for sk in all_req if sk.lower() in cand_skills)
    return round((matched / len(all_req)) * 100.0, 2)


def _score_tfidf_baseline(resume_text: str, jd_parsed: Dict[str, Any]) -> float:
    return _compute_tfidf_weighted_score(resume_text=resume_text, job_data=jd_parsed)


def _score_semantic_baseline(resume_text: str, jd_parsed: Dict[str, Any]) -> float:
    jd_semantic_text = (
        f"{jd_parsed.get('title', '')}. Required skills: {', '.join(jd_parsed.get('mandatory_skills', []))}. "
        f"Preferred skills: {', '.join(jd_parsed.get('preferred_skills', []))}. "
        f"Responsibilities: {' '.join(jd_parsed.get('responsibilities', [])) or jd_parsed.get('raw_text', '')}"
    )
    sim, _ = compute_pairwise_semantic_similarity(resume_text, jd_semantic_text)
    return round(sim * 100.0, 2)


def _precision_at_k(ranked_rels: List[int], k: int = 5) -> float:
    top_k = ranked_rels[:k]
    if not top_k:
        return 0.0
    return sum(1 for r in top_k if r >= 1) / k


def _recall_at_k(ranked_rels: List[int], total_relevant: int, k: int = 5) -> float:
    if total_relevant == 0:
        return 0.0
    top_k = ranked_rels[:k]
    return sum(1 for r in top_k if r >= 1) / total_relevant


def _ndcg_at_k(ranked_rels: List[int], all_rels: List[int], k: int = 5) -> float:
    def dcg(rels: List[int]) -> float:
        return sum(((2 ** r) - 1) / math.log2(idx + 2) for idx, r in enumerate(rels[:k]))

    actual = dcg(ranked_rels)
    ideal = dcg(sorted(all_rels, reverse=True))
    return (actual / ideal) if ideal > 0 else 0.0


def _f1_from_pr(p: float, r: float) -> float:
    return (2 * p * r / (p + r)) if (p + r) > 0 else 0.0


def get_latest_evaluation_status() -> Dict[str, Any]:
    if _LAST_EVALUATION_RESULT is None:
        return {
            "status": "Not Evaluated",
            "message": "Experimental evaluation has not been executed yet. Trigger an evaluation run to compute real metrics.",
            "results": None,
        }
    return {
        "status": "Evaluated",
        "results": _LAST_EVALUATION_RESULT,
    }


def run_benchmark_evaluation(dataset_path: Path | None = None) -> Dict[str, Any]:
    """Execute reproducible evaluation across Keyword, TF-IDF, Semantic, and Proposed CTFS methods."""
    global _LAST_EVALUATION_RESULT
    path = dataset_path or DEFAULT_DATASET_PATH
    raw = json.loads(path.read_text(encoding="utf-8"))

    jobs = raw["jobs"]
    resumes = raw["resumes"]

    # Warm embedding model once before per-pair timings so disk model load is excluded
    embedding_backend = get_embedding_backend_name()

    t0 = time.perf_counter()
    parsed_resumes = []
    for r in resumes:
        parsed = parse_resume_text(r["text"])
        parsed_resumes.append({**r, "parsed": parsed})

    methods = ("keyword", "tfidf", "semantic", "proposed_ctfs")
    method_metrics: Dict[str, Dict[str, List[float]]] = {
        m: {"p5": [], "r5": [], "ndcg5": [], "f1": [], "time_ms": []} for m in methods
    }

    evidence_total = 0
    evidence_correct = 0
    evidence_supported_claims = 0
    confusion_matrix: Dict[str, Dict[str, int]] = {
        exp_cls: {pred_cls: 0 for pred_cls in EVIDENCE_CLASSES}
        for exp_cls in EVIDENCE_CLASSES
    }
    fairness_records: List[Dict[str, Any]] = []
    observed_jf_weights: Dict[str, float] = {}

    for job in jobs:
        jd_parsed = parse_job_description(job["raw_text"])
        jid = job["job_id"]
        all_rels = [int(r["relevance_labels"].get(jid, 0)) for r in resumes]
        total_rel = sum(1 for v in all_rels if v >= 1)

        per_method_scores: Dict[str, List[tuple[float, int]]] = {m: [] for m in methods}

        for r in parsed_resumes:
            rel = int(r["relevance_labels"].get(jid, 0))

            # 1. Independent Keyword Baseline Timing
            t_kw0 = time.perf_counter()
            kw_score = _score_keyword_baseline(r["parsed"], jd_parsed)
            t_kw_ms = (time.perf_counter() - t_kw0) * 1000.0
            per_method_scores["keyword"].append((kw_score, rel))
            method_metrics["keyword"]["time_ms"].append(t_kw_ms)

            # 2. Independent TF-IDF Baseline Timing
            t_tf0 = time.perf_counter()
            tfidf_score = _score_tfidf_baseline(r["text"], jd_parsed)
            t_tf_ms = (time.perf_counter() - t_tf0) * 1000.0
            per_method_scores["tfidf"].append((tfidf_score, rel))
            method_metrics["tfidf"]["time_ms"].append(t_tf_ms)

            # 3. Independent Dense Semantic Baseline Timing
            t_sem0 = time.perf_counter()
            sem_score = _score_semantic_baseline(r["text"], jd_parsed)
            t_sem_ms = (time.perf_counter() - t_sem0) * 1000.0
            per_method_scores["semantic"].append((sem_score, rel))
            method_metrics["semantic"]["time_ms"].append(t_sem_ms)

            # 4. Proposed TrustHire AI (Corrected Non-Double-Counted CTFS Pipeline) Timing
            t_prop0 = time.perf_counter()
            match_res = evaluate_candidate_job_match(r["parsed"], r["text"], jd_parsed)
            skills_eval = list(
                dict.fromkeys(
                    jd_parsed["mandatory_skills"]
                    + jd_parsed["preferred_skills"]
                    + [s["canonical_name"] for s in r["parsed"]["skills"]]
                )
            )
            ev_res = evaluate_skill_evidence(
                r["parsed"],
                skills_eval,
                mandatory_skills=jd_parsed["mandatory_skills"],
                preferred_skills=jd_parsed["preferred_skills"],
                optional_skills=jd_parsed["optional_skills"],
            )
            ctfs_res = compute_ctfs_score(r["parsed"], r["text"], match_res, ev_res)
            t_prop_ms = (time.perf_counter() - t_prop0) * 1000.0

            if not observed_jf_weights:
                observed_jf_weights = dict(match_res["score_explanation"]["weights"])

            per_method_scores["proposed_ctfs"].append((ctfs_res["total_ctfs"], rel))
            method_metrics["proposed_ctfs"]["time_ms"].append(t_prop_ms)

            fairness_records.append(
                {
                    "protected_group": r["protected_group"],
                    "score": ctfs_res["total_ctfs"],
                    "qualified": 1 if rel >= 1 else 0,
                }
            )

        for m in methods:
            ranked = sorted(per_method_scores[m], key=lambda x: -x[0])
            ranked_rels = [x[1] for x in ranked]
            k = min(5, len(ranked_rels))
            p5 = _precision_at_k(ranked_rels, k=k)
            r5 = _recall_at_k(ranked_rels, total_rel, k=k)
            ndcg5 = _ndcg_at_k(ranked_rels, all_rels, k=k)
            f1 = _f1_from_pr(p5, r5)
            method_metrics[m]["p5"].append(p5)
            method_metrics[m]["r5"].append(r5)
            method_metrics[m]["ndcg5"].append(ndcg5)
            method_metrics[m]["f1"].append(f1)

    # Evaluate evidence classification strictly across all 4 classes independently
    for r in parsed_resumes:
        ann = r.get("evidence_annotations", {})
        if not ann:
            continue
        ev_out = evaluate_skill_evidence(r["parsed"], list(ann.keys()))
        by_sk = {e["skill_name"]: e["classification"] for e in ev_out["skills_evidence"]}
        for sk, expected_cls in ann.items():
            evidence_total += 1
            pred_cls = by_sk.get(sk, "No Supporting Evidence Found")
            if pred_cls != "No Supporting Evidence Found":
                evidence_supported_claims += 1
            if expected_cls in confusion_matrix and pred_cls in confusion_matrix[expected_cls]:
                confusion_matrix[expected_cls][pred_cls] += 1
            if pred_cls == expected_cls:
                evidence_correct += 1

    per_class_metrics: Dict[str, Dict[str, Any]] = {}
    evaluated_f1s: List[float] = []
    for cls in EVIDENCE_CLASSES:
        support = sum(confusion_matrix[cls].values())
        tp = confusion_matrix[cls][cls]
        fp = sum(confusion_matrix[other][cls] for other in EVIDENCE_CLASSES if other != cls)
        fn = support - tp
        prec = (tp / (tp + fp)) if (tp + fp) > 0 else 0.0
        rec = (tp / (tp + fn)) if (tp + fn) > 0 else 0.0
        f1_c = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
        if support > 0:
            evaluated_f1s.append(f1_c)
        per_class_metrics[cls] = {
            "support": support,
            "correct": tp,
            "precision": round(prec, 4),
            "recall": round(rec, 4),
            "f1_score": round(f1_c, 4),
        }

    macro_f1 = round(sum(evaluated_f1s) / len(evaluated_f1s), 4) if evaluated_f1s else 0.0

    fairness_summary = evaluate_fairness(
        fairness_records,
        dataset_name=raw["dataset_metadata"]["name"],
        protected_attribute="protected_group",
        score_threshold=60.0,
    )

    total_elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    comparison_table = []
    label_map = {
        "keyword": "Keyword-Based Matching",
        "tfidf": "TF-IDF Matching",
        "semantic": "Semantic Matching",
        "proposed_ctfs": "Proposed TrustHire AI (CTFS)",
    }
    for m in methods:
        vals = method_metrics[m]
        comparison_table.append(
            {
                "method_key": m,
                "method_name": label_map[m],
                "precision_at_5": round(sum(vals["p5"]) / len(vals["p5"]), 4),
                "recall_at_5": round(sum(vals["r5"]) / len(vals["r5"]), 4),
                "ndcg_at_5": round(sum(vals["ndcg5"]) / len(vals["ndcg5"]), 4),
                "f1_score": round(sum(vals["f1"]) / len(vals["f1"]), 4),
                "avg_processing_ms": round(sum(vals["time_ms"]) / len(vals["time_ms"]), 2),
            }
        )

    result = {
        "dataset": raw["dataset_metadata"],
        "embedding_backend": embedding_backend,
        "scoring_formula": {
            "ctfs_weights": dict(CTFS_WEIGHTS),
            "jf_weights": observed_jf_weights,
            "experience_double_counting_removed": True,
        },
        "total_runtime_ms": total_elapsed_ms,
        "method_comparison": comparison_table,
        "evidence_evaluation": {
            "annotated_claims": evidence_total,
            "evidence_coverage_ratio": round(evidence_supported_claims / max(1, evidence_total), 4),
            "classification_accuracy": round(evidence_correct / max(1, evidence_total), 4),
            "macro_f1": macro_f1,
            "per_class_metrics": per_class_metrics,
            "confusion_matrix": confusion_matrix,
        },
        "fairness_evaluation": fairness_summary,
    }
    _LAST_EVALUATION_RESULT = result
    return result
