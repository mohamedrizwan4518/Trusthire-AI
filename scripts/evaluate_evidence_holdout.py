"""Independent read-only holdout evaluation for TrustHire AI's Skill Evidence Engine.

Runs the unmodified resume parser and evidence verifier against datasets/evidence_holdout_dataset.json
(TrustHire-Evidence-Holdout-v1) without touching thresholds, CTFS, fairness, DB, auth, or frontend.
"""
import json
from pathlib import Path
import sys
import time
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.ai.embeddings import get_embedding_backend_name
from backend.evidence.verifier import evaluate_skill_evidence
from backend.nlp.resume_parser import parse_resume_text

EVIDENCE_CLASSES = (
    "Strong Evidence",
    "Moderate Evidence",
    "Limited Evidence",
    "No Supporting Evidence Found",
)


def run_holdout_evidence_validation(
    dataset_path: Path | None = None,
) -> Dict[str, Any]:
    path = dataset_path or (ROOT / "datasets" / "evidence_holdout_dataset.json")
    raw = json.loads(path.read_text(encoding="utf-8"))

    emb_backend = get_embedding_backend_name()
    t0 = time.perf_counter()

    confusion_matrix: Dict[str, Dict[str, int]] = {
        exp: {pred: 0 for pred in EVIDENCE_CLASSES} for exp in EVIDENCE_CLASSES
    }
    total_claims = 0
    exact_matches = 0
    misclassifications: List[Dict[str, Any]] = []

    for res in raw["resumes"]:
        parsed = parse_resume_text(res["text"])
        ann = res["evidence_annotations"]
        ev_out = evaluate_skill_evidence(parsed, list(ann.keys()))
        by_skill = {item["skill_name"]: item for item in ev_out["skills_evidence"]}

        for skill, expected_cls in ann.items():
            total_claims += 1
            pred_item = by_skill.get(skill, {})
            pred_cls = pred_item.get("classification", "No Supporting Evidence Found")

            confusion_matrix[expected_cls][pred_cls] += 1
            if pred_cls == expected_cls:
                exact_matches += 1
            else:
                misclassifications.append(
                    {
                        "resume_id": res["resume_id"],
                        "profile_type": res["profile_type"],
                        "skill": skill,
                        "expected": expected_cls,
                        "predicted": pred_cls,
                        "evidence_score": pred_item.get("evidence_score"),
                        "evidence_source": pred_item.get("evidence_source"),
                        "explanation": pred_item.get("explanation"),
                    }
                )

    per_class_metrics: Dict[str, Dict[str, Any]] = {}
    f1_values: List[float] = []
    for cls in EVIDENCE_CLASSES:
        support = sum(confusion_matrix[cls].values())
        tp = confusion_matrix[cls][cls]
        fp = sum(confusion_matrix[other][cls] for other in EVIDENCE_CLASSES if other != cls)
        fn = support - tp
        precision = (tp / (tp + fp)) if (tp + fp) > 0 else 0.0
        recall = (tp / (tp + fn)) if (tp + fn) > 0 else 0.0
        f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
        if support > 0:
            f1_values.append(f1)
        per_class_metrics[cls] = {
            "support": support,
            "correct": tp,
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1_score": round(f1, 4),
        }

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return {
        "dataset": raw["dataset_metadata"],
        "embedding_backend": emb_backend,
        "runtime_ms": elapsed_ms,
        "total_annotated_claims": total_claims,
        "exact_matches": exact_matches,
        "accuracy": round(exact_matches / max(1, total_claims), 4),
        "macro_f1": round(sum(f1_values) / len(f1_values), 4) if f1_values else 0.0,
        "per_class_metrics": per_class_metrics,
        "confusion_matrix": confusion_matrix,
        "misclassifications": misclassifications,
    }


if __name__ == "__main__":
    result = run_holdout_evidence_validation()
    out_file = ROOT / "datasets" / "evidence_holdout_results.json"
    out_file.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
