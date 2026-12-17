import json
import math
from pathlib import Path
import time
from typing import Any, Dict, List

from backend.ai.embeddings import get_embedding_backend_name
from backend.evidence.verifier import evaluate_skill_evidence
from backend.fairness.evaluator import evaluate_fairness
from backend.matching.matcher import evaluate_candidate_job_match
from backend.nlp.jd_parser import parse_job_description
from backend.nlp.resume_parser import parse_resume_text
from backend.scoring.ctfs_engine import compute_ctfs_score

DEFAULT_DATASET_PATH = Path(__file__).resolve().parent.parent.parent / "datasets" / "benchmark_dataset.json"

# In-memory cache of last genuine evaluation run; None means "Not Evaluated"
_LAST_EVALUATION_RESULT: Dict[str, Any] | None = None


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
    fairness_records: List[Dict[str, Any]] = []

    for job in jobs:
        jd_parsed = parse_job_description(job["raw_text"])
        jid = job["job_id"]
        all_rels = [int(r["relevance_labels"].get(jid, 0)) for r in resumes]
        total_rel = sum(1 for v in all_rels if v >= 1)

        per_method_scores: Dict[str, List[tuple[float, int]]] = {m: [] for m in methods}

        for r in parsed_resumes:
            t_start = time.perf_counter()
            match_res = evaluate_candidate_job_match(r["parsed"], r["text"], jd_parsed)
            t_match_ms = (time.perf_counter() - t_start) * 1000.0

            t_ev_start = time.perf_counter()
            skills_eval = list(
                dict.fromkeys(
                    jd_parsed["mandatory_skills"]
                    + jd_parsed["preferred_skills"]
                    + [s["canonical_name"] for s in r["parsed"]["skills"]]
                )
            )
            ev_res = evaluate_skill_evidence(r["parsed"], skills_eval)
            ctfs_res = compute_ctfs_score(r["parsed"], r["text"], match_res, ev_res)
            t_full_ms = (time.perf_counter() - t_ev_start) * 1000.0 + t_match_ms

            rel = int(r["relevance_labels"].get(jid, 0))
            per_method_scores["keyword"].append((match_res["keyword_score"], rel))
            per_method_scores["tfidf"].append((match_res["tfidf_similarity"], rel))
            per_method_scores["semantic"].append((match_res["semantic_similarity"], rel))
            per_method_scores["proposed_ctfs"].append((ctfs_res["total_ctfs"], rel))

            method_metrics["keyword"]["time_ms"].append(t_match_ms)
            method_metrics["tfidf"]["time_ms"].append(t_match_ms)
            method_metrics["semantic"]["time_ms"].append(t_match_ms)
            method_metrics["proposed_ctfs"]["time_ms"].append(t_full_ms)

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

    # Evaluate evidence classification accuracy once per resume against ground-truth evidence annotations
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
            # Exact or adjacent positive evidence match
            if pred_cls == expected_cls or (
                expected_cls in ("Strong Evidence", "Moderate Evidence")
                and pred_cls in ("Strong Evidence", "Moderate Evidence")
            ):
                evidence_correct += 1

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
        "embedding_backend": get_embedding_backend_name(),
        "total_runtime_ms": total_elapsed_ms,
        "method_comparison": comparison_table,
        "evidence_evaluation": {
            "annotated_claims": evidence_total,
            "evidence_coverage_ratio": round(evidence_supported_claims / max(1, evidence_total), 4),
            "classification_accuracy": round(evidence_correct / max(1, evidence_total), 4),
        },
        "fairness_evaluation": fairness_summary,
    }
    _LAST_EVALUATION_RESULT = result
    return result
