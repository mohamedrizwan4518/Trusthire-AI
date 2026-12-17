from typing import Any, Dict, List


def generate_candidate_explanation(
    candidate_name: str | None,
    job_title: str,
    matching_result: Dict[str, Any],
    evidence_summary: Dict[str, Any],
    ctfs_result: Dict[str, Any],
    job_data: Dict[str, Any],
) -> Dict[str, Any]:
    """Generate a deterministic, score-consistent explanation grounded strictly in computed outputs."""
    label = candidate_name or "This candidate"

    matched = matching_result.get("matched_skills", [])
    missing = matching_result.get("missing_skills", [])
    related = matching_result.get("related_skills", [])

    ev_items = evidence_summary.get("skills_evidence", [])
    supported = [
        e for e in ev_items if e["classification"] in ("Strong Evidence", "Moderate Evidence", "Limited Evidence")
    ]
    strong_or_mod = [
        e for e in ev_items if e["classification"] in ("Strong Evidence", "Moderate Evidence")
    ]

    # Count distinct evidence sources observed
    source_counts: Dict[str, int] = {}
    for e in supported:
        src = e["evidence_source"].replace("_", " ")
        source_counts[src] = source_counts.get(src, 0) + 1

    jf = ctfs_result["jf_score"]
    se = ctfs_result["se_score"]
    er = ctfs_result["er_score"]
    total_ctfs = ctfs_result["total_ctfs"]

    if jf >= 75:
        fit_phrase = "a strong job-fit score"
    elif jf >= 50:
        fit_phrase = "a moderate job-fit score"
    else:
        fit_phrase = "a limited job-fit score"

    matched_str = ", ".join(matched[:6]) if matched else "none of the listed skills directly"
    source_parts = [f"{cnt} {src}" for src, cnt in source_counts.items()]
    evidence_phrase = (
        f"Supporting resume-based evidence was identified across {', '.join(source_parts)}."
        if source_parts
        else "No supporting project, internship, or work-experience snippets were identified for the evaluated skills."
    )

    mand_missing = [s for s in missing if s in job_data.get("mandatory_skills", [])]
    pref_missing = [s for s in missing if s in job_data.get("preferred_skills", [])]

    missing_parts: List[str] = []
    if mand_missing:
        missing_parts.append(f"Mandatory skills not identified: {', '.join(mand_missing)}.")
    if pref_missing:
        missing_parts.append(f"Preferred skills not identified: {', '.join(pref_missing)}.")
    if not missing_parts:
        missing_parts.append("All mandatory and preferred skills were matched directly or via related skills.")

    narrative = (
        f"{label} achieved {fit_phrase} ({jf:.1f}/100) and a Candidate Trust & Fit Score (CTFS) of "
        f"{total_ctfs:.1f}/100 for {job_title} because the resume matches {matched_str}. "
        f"{evidence_phrase} {' '.join(missing_parts)}"
    ).strip()

    satisfied_requirements: List[str] = []
    for sk in matched:
        tier = "Mandatory" if sk in job_data.get("mandatory_skills", []) else "Preferred/Optional"
        satisfied_requirements.append(f"{sk} ({tier} requirement matched)")
    for rel in related:
        satisfied_requirements.append(
            f"{rel['required_skill']} (partially bridged via related skill {rel['candidate_skill']})"
        )
    if matching_result.get("experience_relevance", 0) >= 60:
        satisfied_requirements.append(f"Experience relevance ({er:.1f}/100)")
    if matching_result.get("education_relevance", 0) >= 60:
        satisfied_requirements.append(
            f"Education relevance ({matching_result['education_relevance']:.1f}/100)"
        )

    score_factors = [
        {
            "factor": "Job Fit (JF)",
            "raw_score": jf,
            "weight": 0.35,
            "contribution": round(0.35 * jf, 2),
            "impact": "positive" if jf >= 60 else "limiting",
        },
        {
            "factor": "Skill Evidence (SE)",
            "raw_score": se,
            "weight": 0.25,
            "contribution": round(0.25 * se, 2),
            "impact": "positive" if se >= 60 else "limiting",
        },
        {
            "factor": "Experience Relevance (ER)",
            "raw_score": er,
            "weight": 0.20,
            "contribution": round(0.20 * er, 2),
            "impact": "positive" if er >= 60 else "limiting",
        },
        {
            "factor": "Consistency (CO)",
            "raw_score": ctfs_result["co_score"],
            "weight": 0.10,
            "contribution": round(0.10 * ctfs_result["co_score"], 2),
            "impact": "positive" if ctfs_result["co_score"] >= 60 else "limiting",
        },
        {
            "factor": "Document Signals (AU)",
            "raw_score": ctfs_result["au_score"],
            "weight": 0.10,
            "contribution": round(0.10 * ctfs_result["au_score"], 2),
            "impact": "positive" if ctfs_result["au_score"] >= 60 else "limiting",
        },
    ]

    return {
        "narrative_explanation": narrative,
        "satisfied_requirements": satisfied_requirements,
        "evidence_supported_skills": [
            {
                "skill_name": e["skill_name"],
                "classification": e["classification"],
                "evidence_source": e["evidence_source"],
                "evidence_score": e["evidence_score"],
            }
            for e in strong_or_mod
        ],
        "missing_requirements": {
            "mandatory": mand_missing,
            "preferred": pref_missing,
            "optional": [s for s in missing if s in job_data.get("optional_skills", [])],
        },
        "score_factors": score_factors,
        "unavailable_information": ctfs_result.get("missing_information", []),
        "decision_support_disclaimer": (
            "Decision-support explanation only: human review is required; "
            "this system does not automatically reject candidates."
        ),
    }
