from typing import Any, List, Literal, Optional, Tuple

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from backend.api.deps import (
    accessible_candidate_ids_query,
    get_accessible_candidate_or_404,
    get_accessible_job_or_404,
    get_current_user,
    is_admin,
)
from backend.database.session import get_db
from backend.models.tables import (
    Candidate,
    CandidateEvidence,
    CTFSResult,
    FairnessResult,
    JobDescription,
    MatchingResult,
    Resume,
    SkillGapResult,
    User,
)
from backend.reports.exporter import (
    export_csv_bytes,
    export_pdf_bytes,
    export_xlsx_bytes,
)
from backend.services.auth_service import mask_email

router = APIRouter(prefix="/reports", tags=["Reports & Exports"])

ReportType = Literal[
    "candidate_analysis",
    "resume_extraction",
    "job_matching",
    "ctfs",
    "evidence_assessment",
    "fairness_evaluation",
    "skill_gap",
]
ExportFormat = Literal["pdf", "csv", "xlsx"]


def _build_report_payload(
    db: Session,
    report_type: ReportType,
    job_id: Optional[int],
    candidate_id: Optional[int],
    current_user: User,
) -> Tuple[str, str, List[Tuple[str, str]], List[str], List[List[Any]], Optional[Tuple[str, List[str], List[float]]]]:
    if job_id is not None:
        get_accessible_job_or_404(db, job_id, current_user)
    if candidate_id is not None:
        get_accessible_candidate_or_404(db, candidate_id, current_user)

    admin_user = is_admin(current_user)
    allowed_cand_ids = accessible_candidate_ids_query(db, current_user)
    allowed_job_ids = (
        db.query(JobDescription.id)
        if admin_user
        else db.query(JobDescription.id).filter(JobDescription.created_by == current_user.id)
    )

    if report_type == "resume_extraction":
        q = db.query(Resume)
        if not admin_user:
            q = q.filter(Resume.uploaded_by == current_user.id)
        if candidate_id is not None:
            q = q.filter(Resume.candidate_id == candidate_id)
        resumes = q.order_by(Resume.uploaded_at.desc()).all()
        if not resumes:
            raise HTTPException(status_code=404, detail="No resume extraction records available to export.")
        headers = ["Resume ID", "Candidate", "Email (Masked)", "File Type", "Used OCR", "Confidence", "Exp (Yrs)", "Skills"]
        rows = [
            [
                r.id,
                r.candidate.full_name or "Unknown",
                mask_email(r.candidate.email) or "Not provided",
                r.file_type.upper(),
                "Yes" if r.used_ocr else "No",
                f"{r.extraction_confidence:.2f}",
                r.candidate.total_experience_years,
                len(r.candidate.skills),
            ]
            for r in resumes
        ]
        chart = (
            "Extraction Confidence by Resume",
            [f"R#{r.id}" for r in resumes[:8]],
            [round(r.extraction_confidence * 100.0, 1) for r in resumes[:8]],
        )
        return (
            "Resume Extraction Report",
            f"Exported {len(rows)} actual parsed resume record(s).",
            [("Extraction Policy", "Missing fields are preserved as null/empty and never fabricated.")],
            headers,
            rows,
            chart,
        )

    if report_type == "fairness_evaluation":
        q = db.query(FairnessResult)
        if not admin_user:
            q = q.filter(FairnessResult.created_by == current_user.id)
        if job_id is not None:
            q = q.filter(FairnessResult.job_id == job_id)
        rows_db = q.order_by(FairnessResult.evaluated_at.desc()).all()
        if not rows_db:
            raise HTTPException(status_code=404, detail="No fairness evaluation results available to export.")
        latest = rows_db[0]
        headers = ["Run ID", "Dataset", "Attribute", "Data Available", "Selection Rate", "DPD", "EOD", "Alerts"]
        rows = [
            [
                r.id,
                r.dataset_name,
                r.protected_attribute,
                "Yes" if r.data_available else "No",
                r.selection_rate_overall if r.selection_rate_overall is not None else "N/A",
                r.demographic_parity_diff if r.demographic_parity_diff is not None else "N/A",
                r.equal_opportunity_diff if r.equal_opportunity_diff is not None else "N/A",
                len(r.bias_alerts or []),
            ]
            for r in rows_db
        ]
        chart = None
        if latest.data_available and latest.group_metrics_json:
            chart = (
                f"Selection Rate by Group ({latest.dataset_name})",
                list(latest.group_metrics_json.keys()),
                [round(v["selection_rate"] * 100.0, 1) for v in latest.group_metrics_json.values()],
            )
        return (
            "Fairness Evaluation Report",
            f"Latest status: {latest.status_message}",
            [
                ("Fairness Limitations", "TrustHire AI does not infer demographics from resumes and does not claim to be completely unbiased."),
            ],
            headers,
            rows,
            chart,
        )

    if report_type == "evidence_assessment":
        q = db.query(CandidateEvidence)
        if not admin_user:
            q = q.filter(CandidateEvidence.candidate_id.in_(allowed_cand_ids))
        if job_id is not None:
            q = q.filter(CandidateEvidence.job_id == job_id)
        if candidate_id is not None:
            q = q.filter(CandidateEvidence.candidate_id == candidate_id)
        ev_rows = q.order_by(CandidateEvidence.evidence_score.desc()).all()
        if not ev_rows:
            raise HTTPException(status_code=404, detail="No evidence assessment records available to export.")
        headers = ["Candidate", "Skill", "Source", "Score", "Classification", "Assessment Label"]
        rows = [
            [
                e.candidate.full_name or f"Candidate #{e.candidate_id}",
                e.skill.canonical_name,
                e.evidence_source,
                e.evidence_score,
                e.classification,
                e.assessment_label,
            ]
            for e in ev_rows
        ]
        chart = (
            "Top Skill Evidence Scores",
            [f"{e.skill.canonical_name[:10]}" for e in ev_rows[:8]],
            [e.evidence_score for e in ev_rows[:8]],
        )
        return (
            "Resume-Based Evidence Assessment Report",
            f"Exported {len(rows)} skill evidence record(s).",
            [("Assessment Notice", "All items represent Resume-Based Evidence Assessment only, not external verification.")],
            headers,
            rows,
            chart,
        )

    if report_type == "skill_gap":
        q = db.query(SkillGapResult)
        if not admin_user:
            q = q.filter(
                SkillGapResult.candidate_id.in_(allowed_cand_ids),
                SkillGapResult.job_id.in_(allowed_job_ids),
            )
        if job_id is not None:
            q = q.filter(SkillGapResult.job_id == job_id)
        if candidate_id is not None:
            q = q.filter(SkillGapResult.candidate_id == candidate_id)
        gap_rows = q.order_by(SkillGapResult.computed_at.desc()).all()
        if not gap_rows:
            raise HTTPException(status_code=404, detail="No skill gap results available to export.")
        headers = ["Candidate", "Job", "Existing", "Missing Mandatory", "Missing Preferred", "Missing Optional"]
        rows = [
            [
                g.candidate.full_name or f"Candidate #{g.candidate_id}",
                g.job.title,
                ", ".join(g.existing_skills),
                ", ".join(g.missing_mandatory),
                ", ".join(g.missing_preferred),
                ", ".join(g.missing_optional),
            ]
            for g in gap_rows
        ]
        return (
            "Skill Gap Analysis Report",
            f"Exported {len(rows)} candidate skill-gap record(s).",
            [("Policy Note", "Missing optional skills never disqualify a candidate.")],
            headers,
            rows,
            None,
        )

    # candidate_analysis | job_matching | ctfs
    q = db.query(CTFSResult)
    if not admin_user:
        q = q.filter(
            CTFSResult.candidate_id.in_(allowed_cand_ids),
            CTFSResult.job_id.in_(allowed_job_ids),
        )
    if job_id is not None:
        q = q.filter(CTFSResult.job_id == job_id)
    if candidate_id is not None:
        q = q.filter(CTFSResult.candidate_id == candidate_id)
    ctfs_rows = q.order_by(CTFSResult.total_ctfs.desc()).all()
    if not ctfs_rows:
        raise HTTPException(status_code=404, detail="No evaluated CTFS/matching results available to export.")

    if report_type == "job_matching":
        headers = ["Candidate", "Job", "Overall JF", "Semantic", "TF-IDF", "Keyword", "Mandatory %", "Matched Skills"]
        rows = []
        for c in ctfs_rows:
            m = c.matching_result
            if not m:
                continue
            rows.append([
                c.candidate.full_name or f"Candidate #{c.candidate_id}",
                c.job.title,
                m.overall_job_fit,
                m.semantic_similarity,
                m.tfidf_similarity,
                m.keyword_score,
                m.mandatory_skill_match,
                ", ".join(m.matched_skills),
            ])
        chart = (
            "Job Fit Comparison",
            [r[0][:12] for r in rows[:6]],
            [r[2] for r in rows[:6]],
        )
        return (
            "Job Matching Comparison Report",
            "Multi-method comparison (Overall JF, Semantic, TF-IDF, Keyword).",
            [("Methodology", "Cosine similarity reflects semantic proximity, not probability of employment success.")],
            headers,
            rows,
            chart,
        )

    # ctfs or candidate_analysis
    headers = ["Candidate", "Job", "CTFS", "JF (0.35)", "SE (0.25)", "ER (0.20)", "CO (0.10)", "AU (0.10)", "Status"]
    rows = [
        [
            c.candidate.full_name or f"Candidate #{c.candidate_id}",
            c.job.title,
            c.total_ctfs,
            c.jf_score,
            c.se_score,
            c.er_score,
            c.co_score,
            c.au_score,
            c.review_status,
        ]
        for c in ctfs_rows
    ]
    top = ctfs_rows[0]
    chart = (
        f"CTFS Components — {top.candidate.full_name or f'Candidate #{top.candidate_id}'}",
        ["JF", "SE", "ER", "CO", "AU", "CTFS"],
        [top.jf_score, top.se_score, top.er_score, top.co_score, top.au_score, top.total_ctfs],
    )
    sections = [
        ("Formula & Parameter Notice", "CTFS = 0.35JF + 0.25SE + 0.20ER + 0.10CO + 0.10AU (proposed research parameters pending experimental validation)."),
        ("Top Candidate Explanation", top.narrative_explanation),
    ]
    title = "Candidate Analysis Report" if report_type == "candidate_analysis" else "CTFS Scoring Report"
    return title, f"Generated from {len(rows)} actual evaluated record(s).", sections, headers, rows, chart


@router.get("/export")
def export_report(
    report_type: ReportType = Query(...),
    export_format: ExportFormat = Query("pdf"),
    job_id: Optional[int] = Query(None),
    candidate_id: Optional[int] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    title, subtitle, sections, headers, rows, chart = _build_report_payload(
        db,
        report_type=report_type,
        job_id=job_id,
        candidate_id=candidate_id,
        current_user=current_user,
    )

    filename_base = f"trusthire_{report_type}"
    if export_format == "csv":
        content = export_csv_bytes(headers, rows)
        return Response(
            content=content,
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{filename_base}.csv"'},
        )
    if export_format == "xlsx":
        content = export_xlsx_bytes(title, headers, rows, metadata={"Title": title, "Notes": subtitle})
        return Response(
            content=content,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f'attachment; filename="{filename_base}.xlsx"'},
        )

    content = export_pdf_bytes(title, subtitle, sections, headers, rows, chart_spec=chart)
    return Response(
        content=content,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename_base}.pdf"'},
    )
