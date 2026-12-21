from typing import Any, Dict, List

from backend.evidence.verifier import ASSESSMENT_LABEL, EVIDENCE_LIMITATION_NOTE


CTFS_WEIGHTS = {
    "JF": 0.35,
    "SE": 0.25,
    "ER": 0.20,
    "CO": 0.10,
    "AU": 0.10,
}


def _compute_consistency_score(
    candidate_profile: Dict[str, Any],
    evidence_summary: Dict[str, Any],
) -> tuple[float, Dict[str, Any]]:
    """Compute CO in [0, 100]: alignment between claimed skills and documented evidence + timeline integrity."""
    claimed_skills = [
        s["canonical_name"] if isinstance(s, dict) else str(s)
        for s in candidate_profile.get("skills", [])
    ]
    ev_map = {
        item["skill_name"]: item["evidence_score"]
        for item in evidence_summary.get("skills_evidence", [])
    }

    if claimed_skills:
        supported = sum(1 for sk in claimed_skills if ev_map.get(sk, 0.0) >= 20.0)
        skill_evidence_ratio = supported / len(claimed_skills)
    else:
        skill_evidence_ratio = 0.5  # Neutral when no explicit skill section was listed

    experience = candidate_profile.get("experience", [])
    internships = candidate_profile.get("internships", [])
    projects = candidate_profile.get("projects", [])
    education = candidate_profile.get("education", [])

    if experience:
        dated = sum(1 for e in experience if e.get("duration") or e.get("job_title"))
        timeline_integrity = dated / len(experience)
    elif internships or projects or education:
        # Remove artificial work-history penalty for fresh graduates with structured internships/projects/education
        structured_practical = internships + projects
        if structured_practical:
            documented = sum(
                1
                for item in structured_practical
                if item.get("title") or item.get("description") or item.get("company")
            )
            timeline_integrity = documented / len(structured_practical)
        else:
            timeline_integrity = 1.0
    else:
        timeline_integrity = 0.5

    co_score = round(100.0 * (0.60 * skill_evidence_ratio + 0.40 * timeline_integrity), 2)
    details = {
        "input_data": ["claimed_skills", "skills_evidence", "experience_entries", "internships", "projects", "education"],
        "calculation_method": "0.60 * supported_claim_ratio + 0.40 * available_section_integrity",
        "normalization": "Scaled linearly to [0, 100]",
        "weight": CTFS_WEIGHTS["CO"],
        "supported_claim_ratio": round(skill_evidence_ratio, 3),
        "timeline_integrity": round(timeline_integrity, 3),
        "limitations": (
            "Measures internal alignment across actually available resume sections only; "
            "lack of prior employment is never penalized as inconsistency."
        ),
    }
    return co_score, details


def _compute_authenticity_signals(
    candidate_profile: Dict[str, Any],
    resume_text: str,
) -> tuple[float, Dict[str, Any]]:
    """Compute AU in [0, 100] using strictly non-biometric, non-demographic document completeness & artifact signals."""
    personal = candidate_profile.get("personal_info", {})
    anchors = [
        bool(personal.get("full_name")),
        bool(personal.get("email")),
        bool(candidate_profile.get("education")),
        bool(
            candidate_profile.get("experience")
            or candidate_profile.get("internships")
            or candidate_profile.get("projects")
            or candidate_profile.get("certifications")
        ),
    ]
    completeness = sum(1 for a in anchors if a) / len(anchors)

    # Documented artifact specificity across work experience, internships, projects, and certifications
    detailed_artifacts = 0
    for exp in candidate_profile.get("experience", []):
        for resp in exp.get("responsibilities") or []:
            if len(str(resp).split()) >= 5:
                detailed_artifacts += 1
    for intern in candidate_profile.get("internships", []):
        intern_text = " ".join(
            str(v)
            for v in [intern.get("title", ""), intern.get("company", ""), intern.get("description", "")]
            if v
        ).strip()
        if len(intern_text.split()) >= 4:
            detailed_artifacts += 1
    for proj in candidate_profile.get("projects", []):
        proj_text = f"{proj.get('title', '')} {proj.get('description', '')}".strip()
        if len(proj_text.split()) >= 5:
            detailed_artifacts += 1
    for cert in candidate_profile.get("certifications", []):
        cert_name = (cert.get("name", "") if isinstance(cert, dict) else str(cert)).strip()
        if len(cert_name.split()) >= 2:
            detailed_artifacts += 1

    has_any_artifacts = bool(
        candidate_profile.get("experience")
        or candidate_profile.get("internships")
        or candidate_profile.get("projects")
        or candidate_profile.get("certifications")
    )
    specificity = min(1.0, detailed_artifacts / 3.0) if has_any_artifacts else 0.25

    word_count = len(resume_text.split())
    structure_sanity = 1.0 if word_count >= 35 else max(0.3, word_count / 35.0)

    au_score = round(100.0 * (0.40 * completeness + 0.40 * specificity + 0.20 * structure_sanity), 2)
    details = {
        "input_data": [
            "structural_anchors",
            "experience_internship_project_cert_artifacts",
            "parseable_word_count",
        ],
        "calculation_method": "0.40 * structural_completeness + 0.40 * artifact_specificity + 0.20 * document_sanity",
        "normalization": "Scaled linearly to [0, 100]",
        "weight": CTFS_WEIGHTS["AU"],
        "structural_completeness": round(completeness, 3),
        "artifact_specificity": round(specificity, 3),
        "document_sanity": round(structure_sanity, 3),
        "limitations": (
            "Reflects documented resume completeness across work, internships, projects, and certifications only; "
            "it does NOT verify credentials externally or prove document authenticity, and never infers dishonesty "
            "or demographic traits."
        ),
    }
    return au_score, details


def compute_ctfs_score(
    candidate_profile: Dict[str, Any],
    resume_text: str,
    matching_result: Dict[str, Any],
    evidence_summary: Dict[str, Any],
) -> Dict[str, Any]:
    """Compute CTFS = 0.35*JF + 0.25*SE + 0.20*ER + 0.10*CO + 0.10*AU with full transparency."""
    jf = float(matching_result["overall_job_fit"])
    se = float(evidence_summary["overall_se_score"])
    er = float(matching_result["experience_relevance"])
    co, co_meta = _compute_consistency_score(candidate_profile, evidence_summary)
    au, au_meta = _compute_authenticity_signals(candidate_profile, resume_text)

    total_ctfs = round(
        CTFS_WEIGHTS["JF"] * jf
        + CTFS_WEIGHTS["SE"] * se
        + CTFS_WEIGHTS["ER"] * er
        + CTFS_WEIGHTS["CO"] * co
        + CTFS_WEIGHTS["AU"] * au,
        2,
    )

    missing_info: List[str] = list(candidate_profile.get("missing_fields", []))
    if not candidate_profile.get("certifications"):
        missing_info.append("certifications_not_listed")
    if not candidate_profile.get("projects"):
        missing_info.append("projects_not_listed")

    breakdown = {
        "formula": "CTFS = 0.35*JF + 0.25*SE + 0.20*ER + 0.10*CO + 0.10*AU",
        "research_parameter_notice": (
            "Weights (0.35, 0.25, 0.20, 0.10, 0.10) are proposed research parameters "
            "pending empirical validation; they are not claimed to be universally optimal."
        ),
        "evidence_label": ASSESSMENT_LABEL,
        "components": {
            "JF": {
                "name": "Job Fit",
                "score": jf,
                "weight": CTFS_WEIGHTS["JF"],
                "weighted_contribution": round(CTFS_WEIGHTS["JF"] * jf, 2),
                "input_data": ["mandatory_skills", "preferred_skills", "semantic_similarity", "tfidf_similarity", "education"],
                "calculation_method": "0.55*ReqMatch + 0.29*Semantic + 0.10*TFIDF + 0.06*Education (ER excluded to avoid double-counting)",
                "normalization": "Bounded to [0, 100]",
                "limitations": "Textual matching cannot capture unstated competencies.",
            },
            "SE": {
                "name": "Skill Evidence",
                "score": se,
                "weight": CTFS_WEIGHTS["SE"],
                "weighted_contribution": round(CTFS_WEIGHTS["SE"] * se, 2),
                "input_data": ["job_required_skills", "work_experience", "projects", "internships", "certifications", "education"],
                "calculation_method": "Job-requirement-weighted resume-evidence score (unrelated candidate skills excluded from SE average)",
                "normalization": "Bounded to [0, 100]",
                "limitations": EVIDENCE_LIMITATION_NOTE,
            },
            "ER": {
                "name": "Experience Relevance",
                "score": er,
                "weight": CTFS_WEIGHTS["ER"],
                "weighted_contribution": round(CTFS_WEIGHTS["ER"] * er, 2),
                "input_data": ["total_experience_years", "experience_responsibilities", "internships", "project_descriptions", "jd_min_years"],
                "calculation_method": "DomainAlignment * (0.45 + 0.55*DurationRatio)",
                "normalization": "Bounded to [0, 100]",
                "limitations": "Unrelated work duration is gated by domain alignment; internships/projects carry bounded practical equivalence.",
            },
            "CO": {"name": "Consistency", "score": co, "weighted_contribution": round(CTFS_WEIGHTS["CO"] * co, 2), **co_meta},
            "AU": {"name": "Authenticity-Related Document Signals", "score": au, "weighted_contribution": round(CTFS_WEIGHTS["AU"] * au, 2), **au_meta},
        },
    }

    return {
        "jf_score": jf,
        "se_score": se,
        "er_score": er,
        "co_score": co,
        "au_score": au,
        "total_ctfs": total_ctfs,
        "component_breakdown": breakdown,
        "missing_information": missing_info,
    }
