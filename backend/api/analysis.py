from pathlib import Path
from typing import List, Literal, Optional
import uuid

import fitz
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.ai.embeddings import get_embedding_backend_name
from backend.api.deps import (
    accessible_candidate_ids_query,
    get_accessible_candidate_or_404,
    get_accessible_job_or_404,
    get_current_user,
    is_admin,
)
from backend.config import get_settings
from backend.database.session import get_db
from backend.evidence.verifier import evaluate_skill_evidence
from backend.explainability.explainer import generate_candidate_explanation
from backend.fairness.evaluator import evaluate_fairness
from backend.matching.matcher import evaluate_candidate_job_match
from backend.models.tables import (
    Candidate,
    CandidateSkill,
    CTFSResult,
    FairnessResult,
    JobDescription,
    MatchingResult,
    Resume,
    Skill,
    SkillGapResult,
    User,
)
from backend.nlp.document_loader import extract_document_text
from backend.nlp.jd_parser import parse_job_description
from backend.nlp.resume_parser import parse_resume_text
from backend.scoring.ctfs_engine import compute_ctfs_score
from backend.services.analysis_service import (
    build_dossier_payload,
    load_persisted_evidence_summary,
    run_full_candidate_evaluation,
)
from backend.services.audit_service import record_audit_log
from backend.services.skill_gap_service import analyze_skill_gaps

router = APIRouter(prefix="/analysis", tags=["Analysis & Matching"])


class EvaluateJobRequest(BaseModel):
    candidate_ids: Optional[List[int]] = None


class CompareCandidatesRequest(BaseModel):
    job_id: int
    candidate_ids: List[int] = Field(..., min_length=2)


class ReviewStatusRequest(BaseModel):
    review_status: Literal["pending_review", "shortlisted_for_interview", "hold_for_review"]


class QuickPreviewRequest(BaseModel):
    resume_text: str = Field(..., min_length=20)
    job_text: str = Field(..., min_length=20)


@router.post("/quick-preview")
def run_quick_preview(
    payload: QuickPreviewRequest,
    _current_user: User = Depends(get_current_user),
):
    """Stateless live AI playground evaluating pasted resume text against job text."""
    cand_profile = parse_resume_text(payload.resume_text)
    jd_parsed = parse_job_description(payload.job_text)
    match_res = evaluate_candidate_job_match(cand_profile, payload.resume_text, jd_parsed)
    cand_skills = [s["canonical_name"] for s in cand_profile.get("skills", [])]
    skills_eval = list(
        dict.fromkeys(
            jd_parsed["mandatory_skills"] + jd_parsed["preferred_skills"] + cand_skills
        )
    )
    ev_res = evaluate_skill_evidence(
        cand_profile,
        skills_eval,
        mandatory_skills=jd_parsed["mandatory_skills"],
        preferred_skills=jd_parsed["preferred_skills"],
        optional_skills=jd_parsed["optional_skills"],
    )
    ctfs_res = compute_ctfs_score(cand_profile, payload.resume_text, match_res, ev_res)
    xai_res = generate_candidate_explanation(
        candidate_name=cand_profile["personal_info"].get("full_name"),
        job_title=jd_parsed["title"],
        matching_result=match_res,
        evidence_summary=ev_res,
        ctfs_result=ctfs_res,
        job_data=jd_parsed,
    )
    gap_res = analyze_skill_gaps(cand_skills, jd_parsed, match_res["related_skills"])
    return {
        "candidate_name": cand_profile["personal_info"].get("full_name") or "Preview Candidate",
        "job_title": jd_parsed["title"],
        "matching": match_res,
        "evidence": ev_res,
        "ctfs": ctfs_res,
        "explainability": xai_res,
        "skill_gaps": gap_res,
    }


@router.get("/overview")
def get_overview(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if is_admin(current_user):
        candidates_count = db.query(Candidate).count()
        resumes_count = db.query(Resume).count()
        jobs_count = db.query(JobDescription).count()
        evaluations_count = db.query(CTFSResult).count()
        fairness_count = db.query(FairnessResult).count()
        recent_ctfs = (
            db.query(CTFSResult)
            .order_by(CTFSResult.computed_at.desc())
            .limit(8)
            .all()
        )
    else:
        cand_ids = accessible_candidate_ids_query(db, current_user)
        job_ids = db.query(JobDescription.id).filter(JobDescription.created_by == current_user.id)
        candidates_count = db.query(Candidate).filter(Candidate.id.in_(cand_ids)).count()
        resumes_count = db.query(Resume).filter(Resume.uploaded_by == current_user.id).count()
        jobs_count = db.query(JobDescription).filter(JobDescription.created_by == current_user.id).count()
        evaluations_count = (
            db.query(CTFSResult)
            .filter(CTFSResult.candidate_id.in_(cand_ids), CTFSResult.job_id.in_(job_ids))
            .count()
        )
        fairness_count = db.query(FairnessResult).filter(FairnessResult.created_by == current_user.id).count()
        recent_ctfs = (
            db.query(CTFSResult)
            .filter(CTFSResult.candidate_id.in_(cand_ids), CTFSResult.job_id.in_(job_ids))
            .order_by(CTFSResult.computed_at.desc())
            .limit(8)
            .all()
        )
    recent_list = [
        {
            "ctfs_id": r.id,
            "candidate_id": r.candidate_id,
            "candidate_name": r.candidate.full_name if r.candidate else None,
            "job_id": r.job_id,
            "job_title": r.job.title if r.job else None,
            "total_ctfs": r.total_ctfs,
            "jf_score": r.jf_score,
            "se_score": r.se_score,
            "review_status": r.review_status,
            "computed_at": r.computed_at.isoformat(),
        }
        for r in recent_ctfs
    ]

    return {
        "counts": {
            "candidates": candidates_count,
            "resumes": resumes_count,
            "jobs": jobs_count,
            "evaluations": evaluations_count,
            "fairness_runs": fairness_count,
        },
        "embedding_backend": get_embedding_backend_name(),
        "recent_evaluations": recent_list,
        "decision_support_only": True,
    }


@router.post("/jobs/{job_id}/evaluate")
def evaluate_candidates_for_job(
    job_id: int,
    payload: EvaluateJobRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = get_accessible_job_or_404(db, job_id, current_user)

    if payload.candidate_ids:
        candidates = [
            get_accessible_candidate_or_404(db, cid, current_user)
            for cid in payload.candidate_ids
        ]
    else:
        cand_ids = accessible_candidate_ids_query(db, current_user)
        candidates = db.query(Candidate).filter(Candidate.id.in_(cand_ids)).all()

    if not candidates:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No candidates available to evaluate.")

    dossiers = []
    for cand in candidates:
        if not cand.resumes:
            continue
        dossier = run_full_candidate_evaluation(db, cand, job)
        dossiers.append(dossier)

    # Reproducible deterministic ranking
    dossiers.sort(
        key=lambda d: (
            -d["ctfs"]["total_ctfs"],
            -d["ctfs"]["jf_score"],
            -d["ctfs"]["se_score"],
            d["candidate_id"],
        )
    )
    for rank, item in enumerate(dossiers, start=1):
        item["rank"] = rank

    record_audit_log(
        db,
        user_id=current_user.id,
        action="analysis.evaluate_job",
        resource_type="JobDescription",
        resource_id=job.id,
        ip_address=request.client.host if request.client else None,
        metadata={"evaluated_candidates": len(dossiers)},
    )

    return {
        "job_id": job.id,
        "job_title": job.title,
        "ranking_criteria": "Deterministic sort: total_ctfs DESC, jf_score DESC, se_score DESC, candidate_id ASC",
        "results": dossiers,
    }


@router.get("/jobs/{job_id}/rankings")
def get_job_rankings(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = get_accessible_job_or_404(db, job_id, current_user)

    ctfs_q = db.query(CTFSResult).filter(CTFSResult.job_id == job_id)
    if not is_admin(current_user):
        ctfs_q = ctfs_q.filter(CTFSResult.candidate_id.in_(accessible_candidate_ids_query(db, current_user)))
    ctfs_rows = (
        ctfs_q.order_by(
            CTFSResult.total_ctfs.desc(),
            CTFSResult.jf_score.desc(),
            CTFSResult.se_score.desc(),
            CTFSResult.candidate_id.asc(),
        )
        .all()
    )

    dossiers = []
    for idx, ctfs_row in enumerate(ctfs_rows, start=1):
        match_row = ctfs_row.matching_result or (
            db.query(MatchingResult)
            .filter(MatchingResult.candidate_id == ctfs_row.candidate_id, MatchingResult.job_id == job_id)
            .first()
        )
        gap_row = (
            db.query(SkillGapResult)
            .filter(SkillGapResult.candidate_id == ctfs_row.candidate_id, SkillGapResult.job_id == job_id)
            .first()
        )
        if not match_row or not gap_row:
            continue
        ev_summary = load_persisted_evidence_summary(db, ctfs_row.candidate_id, job_id=job_id)
        dossier = build_dossier_payload(ctfs_row.candidate, job, match_row, ctfs_row, gap_row, ev_summary)
        dossier["rank"] = idx
        dossiers.append(dossier)

    return {"job_id": job.id, "job_title": job.title, "results": dossiers}


@router.get("/candidates/{candidate_id}/jobs/{job_id}")
def get_candidate_job_dossier(
    candidate_id: int,
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cand = get_accessible_candidate_or_404(db, candidate_id, current_user)
    job = get_accessible_job_or_404(db, job_id, current_user)

    ctfs_row = (
        db.query(CTFSResult)
        .filter(CTFSResult.candidate_id == candidate_id, CTFSResult.job_id == job_id)
        .first()
    )
    match_row = (
        db.query(MatchingResult)
        .filter(MatchingResult.candidate_id == candidate_id, MatchingResult.job_id == job_id)
        .first()
    )
    gap_row = (
        db.query(SkillGapResult)
        .filter(SkillGapResult.candidate_id == candidate_id, SkillGapResult.job_id == job_id)
        .first()
    )
    if not ctfs_row or not match_row or not gap_row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Evaluation not yet computed for this candidate and job.",
        )
    ev_summary = load_persisted_evidence_summary(db, candidate_id, job_id=job_id)
    return build_dossier_payload(cand, job, match_row, ctfs_row, gap_row, ev_summary)


@router.patch("/ctfs/{ctfs_id}/review")
def update_review_status(
    ctfs_id: int,
    payload: ReviewStatusRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ctfs_row = db.query(CTFSResult).filter(CTFSResult.id == ctfs_id).first()
    if not ctfs_row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="CTFS evaluation not found.")
    get_accessible_job_or_404(db, ctfs_row.job_id, current_user)
    get_accessible_candidate_or_404(db, ctfs_row.candidate_id, current_user)

    ctfs_row.review_status = payload.review_status
    db.commit()
    db.refresh(ctfs_row)

    record_audit_log(
        db,
        user_id=current_user.id,
        action="analysis.review_status_updated",
        resource_type="CTFSResult",
        resource_id=ctfs_row.id,
        ip_address=request.client.host if request.client else None,
        metadata={"review_status": ctfs_row.review_status},
    )
    return {"ctfs_id": ctfs_row.id, "review_status": ctfs_row.review_status}


@router.post("/compare")
def compare_candidates(
    payload: CompareCandidatesRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = get_accessible_job_or_404(db, payload.job_id, current_user)

    compared = []
    for cid in payload.candidate_ids:
        cand = get_accessible_candidate_or_404(db, cid, current_user)
        ctfs_row = (
            db.query(CTFSResult)
            .filter(CTFSResult.candidate_id == cid, CTFSResult.job_id == payload.job_id)
            .first()
        )
        if not ctfs_row:
            dossier = run_full_candidate_evaluation(db, cand, job)
        else:
            match_row = ctfs_row.matching_result
            gap_row = (
                db.query(SkillGapResult)
                .filter(SkillGapResult.candidate_id == cid, SkillGapResult.job_id == payload.job_id)
                .first()
            )
            ev_summary = load_persisted_evidence_summary(db, cid, job_id=payload.job_id)
            dossier = build_dossier_payload(cand, job, match_row, ctfs_row, gap_row, ev_summary)
        compared.append(dossier)

    compared.sort(
        key=lambda d: (
            -d["ctfs"]["total_ctfs"],
            -d["ctfs"]["jf_score"],
            -d["ctfs"]["se_score"],
            d["candidate_id"],
        )
    )
    return {"job_id": job.id, "job_title": job.title, "candidates": compared}


def _render_sample_pdf_bytes(text: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((48, 52), text, fontsize=10.5)
    raw = doc.tobytes()
    doc.close()
    return raw


@router.post("/load-sample-pack")
def load_sample_workspace_pack(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Generate real sample PDF resumes & JDs and evaluate them through the full AI pipeline."""
    settings = get_settings()

    sample_resumes = [
        (
            "ananya_sharma_ml.pdf",
            "Ananya Sharma\nananya.sharma@sample.edu\n+1 415-555-0192\n"
            "Summary\nApplied Machine Learning Engineer with 3+ years building NLP and FastAPI systems.\n"
            "Skills\nPython, PyTorch, FastAPI, Scikit-learn, Docker, PostgreSQL, Natural Language Processing, Explainable AI\n"
            "Experience\nSenior ML Engineer - Meridian AI | 2022 - 2025\n"
            "- Built FastAPI inference microservices in Python serving PyTorch transformer models.\n"
            "- Containerized training and evaluation pipelines using Docker and PostgreSQL.\n"
            "Projects\nEvidence-Aware Resume Ranker\n"
            "- Developed NLP classification and Explainable AI pipelines using Scikit-learn and Python.\n"
            "Certifications\nDeep Learning Specialization\n"
            "Education\nM.Tech Computer Science, National Institute of Technology, 2022\n",
        ),
        (
            "marcus_chen_fullstack.pdf",
            "Marcus Chen\nmarcus.chen@sample.edu\n+1 415-555-0147\n"
            "Summary\nFull-Stack Software Engineer specializing in TypeScript, React, and Python APIs.\n"
            "Skills\nTypeScript, React, Python, FastAPI, PostgreSQL, Docker, Tailwind CSS, CI/CD\n"
            "Experience\nFull-Stack Engineer - Nimbus Cloud | 2021 - 2025\n"
            "- Architected React and TypeScript SaaS dashboards backed by Python FastAPI services and PostgreSQL.\n"
            "- Automated CI/CD deployment workflows with Docker containers.\n"
            "Projects\nAnalytics Workbench\n"
            "- Built interactive Recharts visualizations with React, TypeScript, and Tailwind CSS.\n"
            "Education\nB.S. Software Engineering, Pacific State University, 2021\n",
        ),
        (
            "sofia_patel_data.pdf",
            "Sofia Patel\nsofia.patel@sample.edu\n"
            "Summary\nData Scientist focused on statistical modeling, Python, and SQL analytics.\n"
            "Skills\nPython, SQL, Pandas, Scikit-learn, MySQL, Power BI, Machine Learning\n"
            "Experience\nData Analyst - InsightWorks | 2023 - 2025\n"
            "- Built customer churn models in Python using Scikit-learn and Pandas.\n"
            "- Designed MySQL reporting pipelines and Power BI executive dashboards.\n"
            "Internships\nData Science Intern - FinMetrics\n"
            "- Evaluated classification models in Python and SQL.\n"
            "Education\nB.Sc Data Science, Metro University, 2023\n",
        ),
        (
            "david_miller_keyword_only.pdf",
            "David Miller\ndavid.miller@sample.edu\n"
            "Skills\nPython, PyTorch, FastAPI, Docker, Kubernetes, PostgreSQL, Natural Language Processing, AWS\n"
            "Education\nB.Tech Mechanical Engineering, Valley Institute, 2024\n",
        ),
    ]

    created_resumes = 0
    for filename, text in sample_resumes:
        pdf_bytes = _render_sample_pdf_bytes(text)
        extracted = extract_document_text(filename, pdf_bytes, max_size_bytes=settings.max_upload_bytes)
        if (
            db.query(Resume)
            .filter(
                Resume.uploaded_by == current_user.id,
                Resume.sha256_hash == extracted.sha256_hash,
            )
            .first()
        ):
            continue

        parsed = parse_resume_text(extracted.text, used_ocr=extracted.used_ocr)
        personal = parsed["personal_info"]
        dest_path = settings.upload_path / f"{uuid.uuid4().hex}_{filename}"
        dest_path.write_bytes(pdf_bytes)

        cand = Candidate(
            full_name=personal["full_name"],
            email=personal["email"],
            phone=personal["phone"],
            education_json=parsed["education"],
            experience_json=parsed["experience"],
            internships_json=parsed["internships"],
            projects_json=parsed["projects"],
            certifications_json=parsed["certifications"],
            achievements_json=parsed["achievements"],
            total_experience_years=parsed["total_experience_years"],
        )
        db.add(cand)
        db.flush()

        res_row = Resume(
            candidate_id=cand.id,
            uploaded_by=current_user.id,
            original_filename=filename,
            file_type="pdf",
            file_size_bytes=extracted.file_size_bytes,
            sha256_hash=extracted.sha256_hash,
            storage_path=str(dest_path),
            extracted_text=extracted.text,
            used_ocr=False,
            extraction_confidence=parsed["extraction_confidence"],
            structured_payload=parsed,
        )
        db.add(res_row)
        db.flush()

        for sk in parsed["skills"]:
            skill_obj = db.query(Skill).filter(Skill.canonical_name == sk["canonical_name"]).first()
            if not skill_obj:
                skill_obj = Skill(canonical_name=sk["canonical_name"], category=sk["category"], aliases_json=[])
                db.add(skill_obj)
                db.flush()
            db.add(
                CandidateSkill(
                    candidate_id=cand.id,
                    skill_id=skill_obj.id,
                    raw_mention=sk["raw_mention"],
                    source_section=sk["source_section"],
                    extraction_confidence=sk["confidence"],
                    is_manually_edited=False,
                )
            )
        created_resumes += 1

    sample_jds = [
        (
            "Senior Applied ML Engineer",
            "Applied AI",
            "Senior Applied ML Engineer\nDepartment: Applied AI\n"
            "Required:\n- 2+ years of experience in Python, PyTorch, FastAPI, and Natural Language Processing.\n"
            "- Bachelor's or Master's degree in Computer Science.\n"
            "Preferred:\n- Docker, PostgreSQL, Scikit-learn, Explainable AI\n"
            "Optional:\n- Mentoring\n",
        ),
        (
            "Full-Stack TypeScript Engineer",
            "Product Engineering",
            "Full-Stack TypeScript Engineer\nDepartment: Product Engineering\n"
            "Required:\n- 2+ years of experience in TypeScript, React, FastAPI, and PostgreSQL.\n"
            "- Bachelor's degree in Computer Science or Software Engineering.\n"
            "Preferred:\n- Docker, Tailwind CSS, CI/CD\n"
            "Optional:\n- Agile\n",
        ),
    ]

    created_jobs: List[JobDescription] = []
    for title, dept, raw_text in sample_jds:
        existing_job = (
            db.query(JobDescription)
            .filter(
                JobDescription.created_by == current_user.id,
                JobDescription.title == title,
            )
            .first()
        )
        if existing_job:
            created_jobs.append(existing_job)
            continue
        parsed_jd = parse_job_description(raw_text, title_override=title, department_override=dept)
        job_row = JobDescription(
            created_by=current_user.id,
            title=parsed_jd["title"],
            department=parsed_jd["department"],
            raw_text=raw_text,
            mandatory_skills=parsed_jd["mandatory_skills"],
            preferred_skills=parsed_jd["preferred_skills"],
            optional_skills=parsed_jd["optional_skills"],
            min_experience_years=parsed_jd["min_experience_years"],
            education_requirements=parsed_jd["education_requirements"],
            responsibilities=parsed_jd["responsibilities"],
            technical_qualifications=parsed_jd["technical_qualifications"],
        )
        db.add(job_row)
        db.flush()
        created_jobs.append(job_row)

    db.commit()

    # Evaluate only current user's candidates against their sample jobs
    cand_ids = accessible_candidate_ids_query(db, current_user)
    all_candidates = db.query(Candidate).filter(Candidate.id.in_(cand_ids)).all()
    evaluated_pairs = 0
    for job_row in created_jobs:
        for cand in all_candidates:
            if not cand.resumes:
                continue
            run_full_candidate_evaluation(db, cand, job_row)
            evaluated_pairs += 1

    # Seed one transparent synthetic fairness audit for this user if none exists yet
    has_user_fairness = (
        db.query(FairnessResult)
        .filter(FairnessResult.created_by == current_user.id)
        .count()
        > 0
    )
    if not has_user_fairness:
        fair_res = evaluate_fairness(
            records=[
                {"protected_group": "Cohort A", "score": 82.0, "qualified": 1},
                {"protected_group": "Cohort A", "score": 71.0, "qualified": 1},
                {"protected_group": "Cohort A", "score": 55.0, "qualified": 0},
                {"protected_group": "Cohort B", "score": 79.0, "qualified": 1},
                {"protected_group": "Cohort B", "score": 68.0, "qualified": 1},
                {"protected_group": "Cohort B", "score": 51.0, "qualified": 0},
            ],
            dataset_name="sample_synthetic_cohort",
            protected_attribute="protected_group",
            score_threshold=60.0,
        )
        db.add(
            FairnessResult(
                created_by=current_user.id,
                job_id=created_jobs[0].id if created_jobs else None,
                dataset_name=fair_res["dataset_name"],
                protected_attribute=fair_res["protected_attribute"],
                data_available=fair_res["data_available"],
                status_message=fair_res["status_message"],
                selection_rate_overall=fair_res["selection_rate_overall"],
                demographic_parity_diff=fair_res["demographic_parity_diff"],
                equal_opportunity_diff=fair_res["equal_opportunity_diff"],
                group_metrics_json=fair_res["group_metrics"],
                bias_alerts=fair_res["bias_alerts"],
                mitigation_recommendations=fair_res["mitigation_recommendations"],
            )
        )
        db.commit()

    record_audit_log(
        db,
        user_id=current_user.id,
        action="analysis.load_sample_pack",
        resource_type="Workspace",
        ip_address=request.client.host if request.client else None,
        metadata={"created_resumes": created_resumes, "evaluated_pairs": evaluated_pairs},
    )

    return {
        "status": "loaded",
        "created_resumes": created_resumes,
        "jobs_ready": len(created_jobs),
        "evaluated_pairs": evaluated_pairs,
    }
