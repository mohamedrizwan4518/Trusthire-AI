from pathlib import Path
from typing import List
import uuid

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile, status
from sqlalchemy.orm import Session

from backend.api.deps import get_accessible_resume_or_404, get_current_user, is_admin
from backend.config import get_settings
from backend.database.session import get_db
from backend.models.tables import Candidate, CandidateSkill, Resume, Skill, User
from backend.nlp.document_loader import DocumentValidationError, extract_document_text
from backend.nlp.resume_parser import parse_resume_text
from backend.nlp.skill_taxonomy import normalize_skill_name
from backend.schemas.resumes import (
    ResumeCandidateUpdate,
    ResumeDetailResponse,
    ResumeSummaryResponse,
    ResumeUploadItemResult,
)
from backend.services.audit_service import record_audit_log
from backend.services.auth_service import mask_email

router = APIRouter(prefix="/resumes", tags=["Resumes"])


def _upsert_skill(db: Session, canonical_name: str, category: str) -> Skill:
    skill = db.query(Skill).filter(Skill.canonical_name == canonical_name).first()
    if not skill:
        skill = Skill(canonical_name=canonical_name, category=category, aliases_json=[])
        db.add(skill)
        db.flush()
    return skill


def _serialize_summary(resume: Resume, *, redact_pii: bool = True) -> ResumeSummaryResponse:
    cand = resume.candidate
    return ResumeSummaryResponse(
        id=resume.id,
        candidate_id=cand.id,
        original_filename=resume.original_filename,
        file_type=resume.file_type,
        file_size_bytes=resume.file_size_bytes,
        sha256_hash=resume.sha256_hash,
        used_ocr=resume.used_ocr,
        extraction_confidence=resume.extraction_confidence,
        candidate_name=cand.full_name,
        candidate_email=mask_email(cand.email) if redact_pii else cand.email,
        total_experience_years=cand.total_experience_years,
        skills_count=len(cand.skills),
        uploaded_at=resume.uploaded_at,
    )


@router.post("/upload", response_model=List[ResumeUploadItemResult])
async def upload_resumes(
    request: Request,
    files: List[UploadFile] = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not files:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="At least one file is required.")

    settings = get_settings()
    results: List[ResumeUploadItemResult] = []

    for upload in files:
        filename = upload.filename or "unnamed"
        content = await upload.read()

        try:
            extracted = extract_document_text(
                filename=filename,
                content=content,
                max_size_bytes=settings.max_upload_bytes,
            )
        except DocumentValidationError as exc:
            results.append(
                ResumeUploadItemResult(
                    filename=filename,
                    status="error",
                    error_detail=exc.message,
                )
            )
            continue

        existing = (
            db.query(Resume)
            .filter(
                Resume.uploaded_by == current_user.id,
                Resume.sha256_hash == extracted.sha256_hash,
            )
            .first()
        )
        if existing:
            results.append(
                ResumeUploadItemResult(
                    filename=filename,
                    status="duplicate",
                    resume_id=existing.id,
                    candidate_id=existing.candidate_id,
                    used_ocr=existing.used_ocr,
                    extraction_confidence=existing.extraction_confidence,
                    error_detail=f"Duplicate document matching existing resume #{existing.id} ({existing.original_filename}).",
                )
            )
            continue

        parsed = parse_resume_text(extracted.text, used_ocr=extracted.used_ocr)
        personal = parsed["personal_info"]

        safe_name = f"{uuid.uuid4().hex}_{Path(extracted.filename).name}"
        dest_path = settings.upload_path / safe_name
        dest_path.write_bytes(content)

        candidate = Candidate(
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
        db.add(candidate)
        db.flush()

        resume = Resume(
            candidate_id=candidate.id,
            uploaded_by=current_user.id,
            original_filename=extracted.filename,
            file_type=extracted.file_type,
            file_size_bytes=extracted.file_size_bytes,
            sha256_hash=extracted.sha256_hash,
            storage_path=str(dest_path),
            extracted_text=extracted.text,
            used_ocr=extracted.used_ocr,
            extraction_confidence=parsed["extraction_confidence"],
            structured_payload=parsed,
        )
        db.add(resume)
        db.flush()

        for sk in parsed["skills"]:
            skill_obj = _upsert_skill(db, sk["canonical_name"], sk["category"])
            db.add(
                CandidateSkill(
                    candidate_id=candidate.id,
                    skill_id=skill_obj.id,
                    raw_mention=sk["raw_mention"],
                    source_section=sk["source_section"],
                    extraction_confidence=sk["confidence"],
                    is_manually_edited=False,
                )
            )

        db.commit()
        db.refresh(resume)

        record_audit_log(
            db,
            user_id=current_user.id,
            action="resume.upload",
            resource_type="Resume",
            resource_id=resume.id,
            ip_address=request.client.host if request.client else None,
            metadata={"filename": resume.original_filename, "used_ocr": resume.used_ocr},
        )

        results.append(
            ResumeUploadItemResult(
                filename=filename,
                status="created",
                resume_id=resume.id,
                candidate_id=candidate.id,
                used_ocr=resume.used_ocr,
                extraction_confidence=resume.extraction_confidence,
            )
        )

    return results


@router.get("", response_model=List[ResumeSummaryResponse])
def list_resumes(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Resume)
    if not is_admin(current_user):
        q = q.filter(Resume.uploaded_by == current_user.id)
    resumes = q.order_by(Resume.uploaded_at.desc()).all()
    return [_serialize_summary(r, redact_pii=True) for r in resumes]


@router.get("/{resume_id}", response_model=ResumeDetailResponse)
def get_resume(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = get_accessible_resume_or_404(db, resume_id, current_user)

    cand = resume.candidate
    summary = _serialize_summary(resume, redact_pii=False)
    skills_list = [
        {
            "canonical_name": cs.skill.canonical_name,
            "category": cs.skill.category,
            "raw_mention": cs.raw_mention,
            "source_section": cs.source_section,
            "confidence": cs.extraction_confidence,
            "is_manually_edited": cs.is_manually_edited,
        }
        for cs in cand.skills
    ]
    missing = resume.structured_payload.get("missing_fields", [])

    return ResumeDetailResponse(
        **summary.model_dump(),
        extracted_text=resume.extracted_text,
        structured_payload=resume.structured_payload,
        candidate_phone=cand.phone,
        skills=skills_list,
        missing_fields=missing,
    )


@router.patch("/{resume_id}/correction", response_model=ResumeDetailResponse)
def correct_resume_extraction(
    resume_id: int,
    payload: ResumeCandidateUpdate,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = get_accessible_resume_or_404(db, resume_id, current_user)

    cand = resume.candidate
    structured = dict(resume.structured_payload or {})
    personal = dict(structured.get("personal_info", {}))

    if payload.full_name is not None:
        cand.full_name = payload.full_name.strip() or None
        personal["full_name"] = cand.full_name
    if payload.email is not None:
        cand.email = payload.email.strip() or None
        personal["email"] = cand.email
    if payload.phone is not None:
        cand.phone = payload.phone.strip() or None
        personal["phone"] = cand.phone
    if payload.total_experience_years is not None:
        cand.total_experience_years = payload.total_experience_years
        structured["total_experience_years"] = payload.total_experience_years
    if payload.education is not None:
        cand.education_json = payload.education
        structured["education"] = payload.education
    if payload.experience is not None:
        cand.experience_json = payload.experience
        structured["experience"] = payload.experience
    if payload.internships is not None:
        cand.internships_json = payload.internships
        structured["internships"] = payload.internships
    if payload.projects is not None:
        cand.projects_json = payload.projects
        structured["projects"] = payload.projects
    if payload.certifications is not None:
        cand.certifications_json = payload.certifications
        structured["certifications"] = payload.certifications
    if payload.achievements is not None:
        cand.achievements_json = payload.achievements
        structured["achievements"] = payload.achievements

    if payload.skills is not None:
        db.query(CandidateSkill).filter(CandidateSkill.candidate_id == cand.id).delete()
        new_skills_meta = []
        seen = set()
        for raw_skill in payload.skills:
            if not raw_skill or not raw_skill.strip():
                continue
            canon, cat = normalize_skill_name(raw_skill)
            if canon in seen:
                continue
            seen.add(canon)
            sk_obj = _upsert_skill(db, canon, cat)
            db.add(
                CandidateSkill(
                    candidate_id=cand.id,
                    skill_id=sk_obj.id,
                    raw_mention=raw_skill.strip(),
                    source_section="manual_correction",
                    extraction_confidence=1.0,
                    is_manually_edited=True,
                )
            )
            new_skills_meta.append(
                {
                    "canonical_name": canon,
                    "category": cat,
                    "raw_mention": raw_skill.strip(),
                    "source_section": "manual_correction",
                    "confidence": 1.0,
                }
            )
        structured["skills"] = new_skills_meta

    structured["personal_info"] = personal
    resume.structured_payload = structured
    db.commit()
    db.refresh(resume)

    record_audit_log(
        db,
        user_id=current_user.id,
        action="resume.manual_correction",
        resource_type="Resume",
        resource_id=resume.id,
        ip_address=request.client.host if request.client else None,
    )

    return get_resume(resume_id=resume.id, current_user=current_user, db=db)


@router.delete("/{resume_id}", status_code=status.HTTP_200_OK)
def delete_resume(
    resume_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = get_accessible_resume_or_404(db, resume_id, current_user)

    cand = resume.candidate
    file_path = Path(resume.storage_path)
    filename = resume.original_filename
    other_resumes_count = db.query(Resume).filter(Resume.candidate_id == cand.id, Resume.id != resume.id).count()

    db.delete(resume)
    if other_resumes_count == 0:
        db.delete(cand)
    db.commit()

    if file_path.exists():
        try:
            file_path.unlink()
        except OSError:
            pass

    record_audit_log(
        db,
        user_id=current_user.id,
        action="resume.delete",
        resource_type="Resume",
        resource_id=resume_id,
        ip_address=request.client.host if request.client else None,
        metadata={"filename": filename},
    )
    return {"status": "deleted", "resume_id": resume_id}
