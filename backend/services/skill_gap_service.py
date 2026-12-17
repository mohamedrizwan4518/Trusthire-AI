from typing import Any, Dict, List


LEARNING_TOPICS_MAP: Dict[str, str] = {
    "Python": "Data structures, async APIs, and production Python packaging",
    "FastAPI": "RESTful API design, Pydantic validation, and dependency injection",
    "PyTorch": "Tensor operations, custom Dataset/DataLoader, and neural model fine-tuning",
    "TensorFlow": "Keras functional API, tf.data pipelines, and SavedModel deployment",
    "Scikit-learn": "Feature pipelines, cross-validation, and model calibration",
    "Docker": "Multi-stage Dockerfiles, container networking, and Docker Compose",
    "Kubernetes": "Pods, Deployments, Services, and autoscaling manifests",
    "PostgreSQL": "Relational indexing, query plans (EXPLAIN ANALYZE), and migrations",
    "MySQL": "Schema normalization, InnoDB indexing, and transactional queries",
    "React": "Component composition, hooks, TypeScript state management, and testing",
    "TypeScript": "Strict type modeling, generics, and API contract safety",
    "Natural Language Processing": "Tokenization, transformer embeddings, and text classification",
    "Machine Learning": "Supervised learning, evaluation metrics, and bias-variance tradeoffs",
    "Explainable AI": "Feature attribution, local explanations, and transparent scoring",
    "Cloud Computing": "Cloud IAM, managed container hosting, and object storage",
    "AWS": "EC2/ECS, S3, RDS, and IAM least-privilege policies",
    "CI/CD": "Automated test pipelines, linting, and container build workflows",
}


def analyze_skill_gaps(
    candidate_skills: List[str],
    job_data: Dict[str, Any],
    related_skills: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Compare candidate skills against job tiers and produce prioritized learning guidance."""
    cand_lower = {s.lower() for s in candidate_skills}
    related_target_map = {r["required_skill"].lower(): r for r in related_skills}

    mandatory = job_data.get("mandatory_skills", [])
    preferred = job_data.get("preferred_skills", [])
    optional = job_data.get("optional_skills", [])

    existing = [
        s for s in dict.fromkeys(mandatory + preferred + optional)
        if s.lower() in cand_lower
    ]
    missing_mandatory = [s for s in mandatory if s.lower() not in cand_lower]
    missing_preferred = [s for s in preferred if s.lower() not in cand_lower]
    missing_optional = [s for s in optional if s.lower() not in cand_lower]

    recommendations: List[Dict[str, Any]] = []
    priority_order: List[str] = []

    def _add_rec(skill: str, tier: str, priority: str, disqualifying_note: str) -> None:
        rel = related_target_map.get(skill.lower())
        topic = LEARNING_TOPICS_MAP.get(
            skill,
            f"Core fundamentals, hands-on project implementation, and applied verification in {skill}",
        )
        recommendations.append(
            {
                "skill": skill,
                "requirement_tier": tier,
                "priority": priority,
                "has_related_skill": rel["candidate_skill"] if rel else None,
                "recommended_topic": topic,
                "note": disqualifying_note,
            }
        )
        priority_order.append(f"[{priority}] {skill} ({tier})")

    for sk in missing_mandatory:
        _add_rec(sk, "mandatory", "High", "Core job requirement — prioritize before technical interview.")
    for sk in missing_preferred:
        _add_rec(sk, "preferred", "Medium", "Strengthens role readiness; transferable skills may compensate.")
    for sk in missing_optional:
        _add_rec(
            sk,
            "optional",
            "Low",
            "Nice-to-have skill; missing optional skills do NOT make a candidate unsuitable.",
        )

    return {
        "existing_skills": existing,
        "missing_mandatory": missing_mandatory,
        "missing_preferred": missing_preferred,
        "missing_optional": missing_optional,
        "related_skills": related_skills,
        "learning_recommendations": recommendations,
        "priority_order": priority_order,
        "policy_note": "Candidates are never automatically rejected for missing optional or preferred skills.",
    }
