from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from backend.evidence.verifier import (
    classify_job_relevance_tier,
    compute_weighted_se_score,
    evaluate_skill_evidence,
)
from backend.explainability.explainer import generate_candidate_explanation
from backend.matching.matcher import evaluate_candidate_job_match
from backend.models.tables import (
    Candidate,
    CandidateEvidence,
    CTFSResult,
    JobDescription,
    MatchingResult,
    Resume,
    Skill,
    SkillGapResult,
)
from backend.nlp.skill_taxonomy import normalize_skill_name
from backend.scoring.ctfs_engine import compute_ctfs_score
from backend.services.auth_service import mask_email
from backend.services.skill_gap_service import analyze_skill_gaps


def _candidate_to_profile(candidate: Candidate, latest_resume: Resume) -> Dict[str, Any]:
    structured = dict(latest_resume.structured_payload or {})
    skills_list = [
        {
            "canonical_name": cs.skill.canonical_name,
            "category": cs.skill.category,
            "source_section": cs.source_section,
        }
        for cs in candidate.skills
    ]
    return {
        "personal_info": {
            "full_name": candidate.full_name,
            "email": candidate.email,
            "phone": candidate.phone,
        },
        "education": candidate.education_json or [],
        "experience": candidate.experience_json or [],
        "internships": candidate.internships_json or [],
        "projects": candidate.projects_json or [],
        "certifications": candidate.certifications_json or [],
        "achievements": candidate.achievements_json or [],
        "skills": skills_list,
        "total_experience_years": candidate.total_experience_years,
        "missing_fields": structured.get("missing_fields", []),
    }


def _job_to_dict(job: JobDescription) -> Dict[str, Any]:
    return {
        "id": job.id,
        "title": job.title,
        "department": job.department,
        "raw_text": job.raw_text,
        "mandatory_skills": job.mandatory_skills or [],
        "preferred_skills": job.preferred_skills or [],
        "optional_skills": job.optional_skills or [],
        "min_experience_years": job.min_experience_years,
        "education_requirements": job.education_requirements or [],
        "responsibilities": job.responsibilities or [],
        "technical_qualifications": job.technical_qualifications or [],
    }


def _get_or_create_skill(db: Session, skill_name: str) -> Skill:
    canon, cat = normalize_skill_name(skill_name)
    skill = db.query(Skill).filter(Skill.canonical_name == canon).first()
    if not skill:
        skill = Skill(canonical_name=canon, category=cat, aliases_json=[])
        db.add(skill)
        db.flush()
    return skill


def run_full_candidate_evaluation(
    db: Session,
    candidate: Candidate,
    job: JobDescription,
) -> Dict[str, Any]:
    """Run Matching -> Evidence -> CTFS -> XAI -> Skill Gap for (candidate, job) and persist results."""
    latest_resume = (
        db.query(Resume)
        .filter(Resume.candidate_id == candidate.id)
        .order_by(Resume.uploaded_at.desc())
        .first()
    )
    if not latest_resume:
        raise ValueError(f"Candidate {candidate.id} has no uploaded resume.")

    cand_profile = _candidate_to_profile(candidate, latest_resume)
    job_dict = _job_to_dict(job)

    # 1. Matching Engine
    match_res = evaluate_candidate_job_match(cand_profile, latest_resume.extracted_text, job_dict)

    # 2. Skill Evidence Verification Engine (all JD mandatory/preferred skills + candidate claimed skills)
    cand_skill_names = [s["canonical_name"] for s in cand_profile["skills"]]
    skills_to_verify = list(
        dict.fromkeys(
            (job.mandatory_skills or [])
            + (job.preferred_skills or [])
            + cand_skill_names
        )
    )
    evidence_summary = evaluate_skill_evidence(
        cand_profile,
        skills_to_verify,
        mandatory_skills=job.mandatory_skills or [],
        preferred_skills=job.preferred_skills or [],
        optional_skills=job.optional_skills or [],
    )

    # Clear prior evidence strictly for this (candidate, resume, job) tuple before storing fresh run
    db.query(CandidateEvidence).filter(
        CandidateEvidence.candidate_id == candidate.id,
        CandidateEvidence.resume_id == latest_resume.id,
        CandidateEvidence.job_id == job.id,
    ).delete()

    for ev in evidence_summary["skills_evidence"]:
        skill_obj = _get_or_create_skill(db, ev["skill_name"])
        db.add(
            CandidateEvidence(
                candidate_id=candidate.id,
                resume_id=latest_resume.id,
                job_id=job.id,
                skill_id=skill_obj.id,
                evidence_source=ev["evidence_source"],
                snippet=ev["snippet"],
                relevance_score=ev["relevance_score"],
                evidence_score=ev["evidence_score"],
                classification=ev["classification"],
                explanation=ev["explanation"],
                assessment_label=ev["assessment_label"],
            )
        )

    # 3. CTFS Engine
    ctfs_res = compute_ctfs_score(cand_profile, latest_resume.extracted_text, match_res, evidence_summary)

    # 4. Explainable AI Engine
    xai_res = generate_candidate_explanation(
        candidate_name=candidate.full_name,
        job_title=job.title,
        matching_result=match_res,
        evidence_summary=evidence_summary,
        ctfs_result=ctfs_res,
        job_data=job_dict,
    )

    # 5. Skill Gap Engine
    gap_res = analyze_skill_gaps(cand_skill_names, job_dict, match_res["related_skills"])

    # Upsert / replace prior MatchingResult, CTFSResult, SkillGapResult for (candidate, job)
    db.query(CTFSResult).filter(
        CTFSResult.candidate_id == candidate.id,
        CTFSResult.job_id == job.id,
    ).delete()
    db.query(MatchingResult).filter(
        MatchingResult.candidate_id == candidate.id,
        MatchingResult.job_id == job.id,
    ).delete()
    db.query(SkillGapResult).filter(
        SkillGapResult.candidate_id == candidate.id,
        SkillGapResult.job_id == job.id,
    ).delete()

    matching_row = MatchingResult(
        candidate_id=candidate.id,
        job_id=job.id,
        overall_job_fit=match_res["overall_job_fit"],
        semantic_similarity=match_res["semantic_similarity"],
        tfidf_similarity=match_res["tfidf_similarity"],
        keyword_score=match_res["keyword_score"],
        mandatory_skill_match=match_res["mandatory_skill_match"],
        preferred_skill_match=match_res["preferred_skill_match"],
        experience_relevance=match_res["experience_relevance"],
        education_relevance=match_res["education_relevance"],
        matched_skills=match_res["matched_skills"],
        missing_skills=match_res["missing_skills"],
        related_skills=match_res["related_skills"],
        score_explanation={**match_res["score_explanation"], "xai": xai_res},
    )
    db.add(matching_row)
    db.flush()

    ctfs_row = CTFSResult(
        candidate_id=candidate.id,
        job_id=job.id,
        matching_result_id=matching_row.id,
        jf_score=ctfs_res["jf_score"],
        se_score=ctfs_res["se_score"],
        er_score=ctfs_res["er_score"],
        co_score=ctfs_res["co_score"],
        au_score=ctfs_res["au_score"],
        total_ctfs=ctfs_res["total_ctfs"],
        component_breakdown={**ctfs_res["component_breakdown"], "xai": xai_res},
        missing_information=ctfs_res["missing_information"],
        narrative_explanation=xai_res["narrative_explanation"],
        review_status="pending_review",
    )
    db.add(ctfs_row)

    gap_row = SkillGapResult(
        candidate_id=candidate.id,
        job_id=job.id,
        existing_skills=gap_res["existing_skills"],
        missing_mandatory=gap_res["missing_mandatory"],
        missing_preferred=gap_res["missing_preferred"],
        missing_optional=gap_res["missing_optional"],
        related_skills=gap_res["related_skills"],
        learning_recommendations=gap_res["learning_recommendations"],
        priority_order=gap_res["priority_order"],
    )
    db.add(gap_row)
    db.commit()
    db.refresh(ctfs_row)
    db.refresh(matching_row)
    db.refresh(gap_row)

    return build_dossier_payload(candidate, job, matching_row, ctfs_row, gap_row, evidence_summary)


def build_dossier_payload(
    candidate: Candidate,
    job: JobDescription,
    matching_row: MatchingResult,
    ctfs_row: CTFSResult,
    gap_row: SkillGapResult,
    evidence_summary: Dict[str, Any],
) -> Dict[str, Any]:
    xai_data = ctfs_row.component_breakdown.get("xai") or matching_row.score_explanation.get("xai") or {}
    return {
        "candidate_id": candidate.id,
        "candidate_name": candidate.full_name,
        "candidate_email": mask_email(candidate.email),
        "total_experience_years": candidate.total_experience_years,
        "job_id": job.id,
        "job_title": job.title,
        "ctfs_id": ctfs_row.id,
        "review_status": ctfs_row.review_status,
        "matching": {
            "overall_job_fit": matching_row.overall_job_fit,
            "semantic_similarity": matching_row.semantic_similarity,
            "tfidf_similarity": matching_row.tfidf_similarity,
            "keyword_score": matching_row.keyword_score,
            "mandatory_skill_match": matching_row.mandatory_skill_match,
            "preferred_skill_match": matching_row.preferred_skill_match,
            "experience_relevance": matching_row.experience_relevance,
            "education_relevance": matching_row.education_relevance,
            "matched_skills": matching_row.matched_skills,
            "missing_skills": matching_row.missing_skills,
            "related_skills": matching_row.related_skills,
            "score_explanation": {
                k: v for k, v in (matching_row.score_explanation or {}).items() if k != "xai"
            },
        },
        "evidence": evidence_summary,
        "ctfs": {
            "jf_score": ctfs_row.jf_score,
            "se_score": ctfs_row.se_score,
            "er_score": ctfs_row.er_score,
            "co_score": ctfs_row.co_score,
            "au_score": ctfs_row.au_score,
            "total_ctfs": ctfs_row.total_ctfs,
            "component_breakdown": {
                k: v for k, v in (ctfs_row.component_breakdown or {}).items() if k != "xai"
            },
            "missing_information": ctfs_row.missing_information,
            "narrative_explanation": ctfs_row.narrative_explanation,
        },
        "explainability": xai_data,
        "skill_gaps": {
            "existing_skills": gap_row.existing_skills,
            "missing_mandatory": gap_row.missing_mandatory,
            "missing_preferred": gap_row.missing_preferred,
            "missing_optional": gap_row.missing_optional,
            "related_skills": gap_row.related_skills,
            "learning_recommendations": gap_row.learning_recommendations,
            "priority_order": gap_row.priority_order,
            "policy_note": "Candidates are never automatically rejected for missing optional or preferred skills.",
        },
        "computed_at": ctfs_row.computed_at.isoformat(),
    }


def load_persisted_evidence_summary(
    db: Session,
    candidate_id: int,
    job_id: Optional[int] = None,
) -> Dict[str, Any]:
    q = db.query(CandidateEvidence).filter(CandidateEvidence.candidate_id == candidate_id)
    if job_id is not None:
        q = q.filter(CandidateEvidence.job_id == job_id)
    rows = q.order_by(CandidateEvidence.evidence_score.desc()).all()
    job = db.query(JobDescription).filter(JobDescription.id == job_id).first() if job_id is not None else None
    mand_skills = job.mandatory_skills if job else None
    pref_skills = job.preferred_skills if job else None
    opt_skills = job.optional_skills if job else None
    items = [
        {
            "skill_name": r.skill.canonical_name,
            "job_relevance_tier": classify_job_relevance_tier(
                r.skill.canonical_name,
                mandatory_skills=mand_skills,
                preferred_skills=pref_skills,
                optional_skills=opt_skills,
            ),
            "evidence_source": r.evidence_source,
            "snippet": r.snippet,
            "relevance_score": r.relevance_score,
            "evidence_score": r.evidence_score,
            "classification": r.classification,
            "explanation": r.explanation,
            "assessment_label": r.assessment_label,
        }
        for r in rows
    ]
    overall = compute_weighted_se_score(
        items,
        mandatory_skills=mand_skills,
        preferred_skills=pref_skills,
        optional_skills=opt_skills,
    )
    counts = {
        "Strong Evidence": sum(1 for i in items if i["classification"] == "Strong Evidence"),
        "Moderate Evidence": sum(1 for i in items if i["classification"] == "Moderate Evidence"),
        "Limited Evidence": sum(1 for i in items if i["classification"] == "Limited Evidence"),
        "No Supporting Evidence Found": sum(
            1 for i in items if i["classification"] == "No Supporting Evidence Found"
        ),
    }
    return {
        "overall_se_score": overall,
        "assessment_label": "Resume-Based Evidence Assessment",
        "limitations": (
            "Resume-Based Evidence Assessment checks internal supporting context within the "
            "uploaded resume only. It does NOT independently verify external employment, "
            "certificates, or true human competence."
        ),
        "summary_counts": counts,
        "skills_evidence": items,
    }
