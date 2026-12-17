import re
from typing import Any, Dict, List, Tuple

from backend.ai.embeddings import compute_pairwise_semantic_similarity
from backend.nlp.skill_taxonomy import ALIAS_TO_CANONICAL

EVIDENCE_SOURCE_WEIGHTS = {
    "work_experience": 1.00,
    "project": 0.90,
    "internship": 0.85,
    "certification": 0.80,
    "education": 0.65,
}

ASSESSMENT_LABEL = "Resume-Based Evidence Assessment"
EVIDENCE_LIMITATION_NOTE = (
    "Resume-Based Evidence Assessment checks internal supporting context within the "
    "uploaded resume only. It does NOT independently verify external employment, "
    "certificates, or true human competence, and missing evidence does not prove lack of ability."
)


def _aliases_for_skill(canonical_skill: str) -> List[str]:
    aliases = [canonical_skill.lower()]
    for alias, sdef in ALIAS_TO_CANONICAL.items():
        if sdef.canonical.lower() == canonical_skill.lower() and alias not in aliases:
            aliases.append(alias)
    return aliases


def _collect_evidence_candidates(candidate_profile: Dict[str, Any]) -> List[Tuple[str, str]]:
    """Collect (evidence_source, snippet) pairs strictly from verifiable sections (excluding bare skills list)."""
    sources: List[Tuple[str, str]] = []

    for exp in candidate_profile.get("experience", []):
        text = " ".join(
            [
                str(exp.get("job_title") or ""),
                str(exp.get("company") or ""),
                " ".join(exp.get("responsibilities") or []),
                str(exp.get("raw") or ""),
            ]
        ).strip()
        if text:
            sources.append(("work_experience", text))

    for proj in candidate_profile.get("projects", []):
        text = f"{proj.get('title', '')}: {proj.get('description', '')}".strip(": ").strip()
        if text:
            sources.append(("project", text))

    for intern in candidate_profile.get("internships", []):
        text = f"{intern.get('title', '')} {intern.get('description', '')}".strip()
        if text:
            sources.append(("internship", text))

    for cert in candidate_profile.get("certifications", []):
        text = cert.get("name", "") if isinstance(cert, dict) else str(cert)
        if text.strip():
            sources.append(("certification", text.strip()))

    for edu in candidate_profile.get("education", []):
        text = edu.get("raw", "") or " ".join(
            str(v) for v in [edu.get("degree"), edu.get("institution")] if v
        )
        if text.strip():
            sources.append(("education", text.strip()))

    return sources


def _classify_evidence(score: float, matching_sources_count: int) -> str:
    if score >= 75.0 or (matching_sources_count >= 2 and score >= 60.0):
        return "Strong Evidence"
    if score >= 50.0:
        return "Moderate Evidence"
    if score >= 20.0:
        return "Limited Evidence"
    return "No Supporting Evidence Found"


def evaluate_skill_evidence(
    candidate_profile: Dict[str, Any],
    skills_to_evaluate: List[str],
) -> Dict[str, Any]:
    """Identify, score, and classify resume-based supporting evidence for each claimed/required skill."""
    evidence_pool = _collect_evidence_candidates(candidate_profile)
    per_skill_results: List[Dict[str, Any]] = []

    for skill_name in dict.fromkeys(skills_to_evaluate):
        aliases = _aliases_for_skill(skill_name)
        pattern = re.compile(
            r"(?<![a-zA-Z0-9_])(" + "|".join(re.escape(a) for a in aliases) + r")(?![a-zA-Z0-9_])",
            re.IGNORECASE,
        )

        best_source = "none"
        best_snippet = ""
        best_relevance = 0.0
        best_weighted = 0.0
        distinct_matching_sources = set()

        for src_type, snippet in evidence_pool:
            direct_hit = bool(pattern.search(snippet))
            sem_sim, _ = compute_pairwise_semantic_similarity(skill_name, snippet)

            if direct_hit:
                # Direct mention inside an experience/project/cert snippet + semantic context richness
                relevance = min(1.0, 0.72 + 0.28 * min(1.0, sem_sim * 1.5))
                distinct_matching_sources.add(src_type)
            elif sem_sim >= 0.48:
                # Implicit semantic context without explicit skill token
                relevance = min(0.65, sem_sim)
                distinct_matching_sources.add(src_type)
            else:
                continue

            src_weight = EVIDENCE_SOURCE_WEIGHTS.get(src_type, 0.6)
            weighted = src_weight * relevance

            if weighted > best_weighted:
                best_weighted = weighted
                best_source = src_type
                best_snippet = snippet[:300]
                best_relevance = relevance

        multi_source_bonus = 0.10 if len(distinct_matching_sources) >= 2 else 0.0
        evidence_score = round(min(100.0, (best_weighted + multi_source_bonus) * 100.0), 2)
        classification = _classify_evidence(evidence_score, len(distinct_matching_sources))

        if classification == "No Supporting Evidence Found":
            explanation = (
                f"No supporting context for '{skill_name}' was located in work experience, "
                "projects, internships, certifications, or education sections."
            )
            best_snippet = "No supporting snippet found in documented evidence sections."
        else:
            explanation = (
                f"{classification}: '{skill_name}' is supported in {best_source.replace('_', ' ')} "
                f"(relevance {best_relevance:.2f}, {len(distinct_matching_sources)} source type(s))."
            )

        per_skill_results.append(
            {
                "skill_name": skill_name,
                "evidence_source": best_source,
                "snippet": best_snippet,
                "relevance_score": round(best_relevance, 3),
                "evidence_score": evidence_score,
                "classification": classification,
                "explanation": explanation,
                "assessment_label": ASSESSMENT_LABEL,
            }
        )

    overall_se = (
        round(sum(r["evidence_score"] for r in per_skill_results) / len(per_skill_results), 2)
        if per_skill_results
        else 0.0
    )

    counts = {
        "Strong Evidence": sum(1 for r in per_skill_results if r["classification"] == "Strong Evidence"),
        "Moderate Evidence": sum(1 for r in per_skill_results if r["classification"] == "Moderate Evidence"),
        "Limited Evidence": sum(1 for r in per_skill_results if r["classification"] == "Limited Evidence"),
        "No Supporting Evidence Found": sum(
            1 for r in per_skill_results if r["classification"] == "No Supporting Evidence Found"
        ),
    }

    return {
        "overall_se_score": overall_se,
        "assessment_label": ASSESSMENT_LABEL,
        "limitations": EVIDENCE_LIMITATION_NOTE,
        "summary_counts": counts,
        "skills_evidence": per_skill_results,
    }
