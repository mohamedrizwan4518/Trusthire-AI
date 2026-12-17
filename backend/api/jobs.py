from pathlib import Path
from typing import List

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile, status
from sqlalchemy.orm import Session

from backend.api.deps import get_current_user
from backend.config import get_settings
from backend.database.session import get_db
from backend.models.tables import JobDescription, User
from backend.nlp.document_loader import DocumentValidationError, extract_document_text
from backend.nlp.jd_parser import normalize_skill_list, parse_job_description
from backend.schemas.jobs import JobCreateRequest, JobResponse, JobUpdateRequest
from backend.services.audit_service import record_audit_log

router = APIRouter(prefix="/jobs", tags=["Job Descriptions"])


@router.post("", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
def create_job(
    payload: JobCreateRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    parsed = parse_job_description(
        payload.raw_text,
        title_override=payload.title,
        department_override=payload.department,
    )

    job = JobDescription(
        created_by=current_user.id,
        title=payload.title or parsed["title"],
        department=payload.department if payload.department is not None else parsed["department"],
        raw_text=payload.raw_text,
        mandatory_skills=normalize_skill_list(
            payload.mandatory_skills if payload.mandatory_skills is not None else parsed["mandatory_skills"]
        ),
        preferred_skills=normalize_skill_list(
            payload.preferred_skills if payload.preferred_skills is not None else parsed["preferred_skills"]
        ),
        optional_skills=normalize_skill_list(
            payload.optional_skills if payload.optional_skills is not None else parsed["optional_skills"]
        ),
        min_experience_years=(
            payload.min_experience_years
            if payload.min_experience_years is not None
            else parsed["min_experience_years"]
        ),
        education_requirements=(
            payload.education_requirements
            if payload.education_requirements is not None
            else parsed["education_requirements"]
        ),
        responsibilities=(
            payload.responsibilities if payload.responsibilities is not None else parsed["responsibilities"]
        ),
        technical_qualifications=(
            payload.technical_qualifications
            if payload.technical_qualifications is not None
            else parsed["technical_qualifications"]
        ),
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    record_audit_log(
        db,
        user_id=current_user.id,
        action="job.create",
        resource_type="JobDescription",
        resource_id=job.id,
        ip_address=request.client.host if request.client else None,
        metadata={"title": job.title},
    )
    return job


@router.post("/upload", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
async def upload_job_description(
    request: Request,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    filename = file.filename or "job.txt"
    content = await file.read()
    ext = Path(filename).suffix.lower()

    if ext == ".txt":
        raw_text = content.decode("utf-8", errors="ignore").strip()
        if len(raw_text) < 20:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Job description text is too short.")
    else:
        settings = get_settings()
        try:
            doc = extract_document_text(filename, content, max_size_bytes=settings.max_upload_bytes)
            raw_text = doc.text
        except DocumentValidationError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    parsed = parse_job_description(raw_text)
    job = JobDescription(
        created_by=current_user.id,
        title=parsed["title"],
        department=parsed["department"],
        raw_text=raw_text,
        mandatory_skills=parsed["mandatory_skills"],
        preferred_skills=parsed["preferred_skills"],
        optional_skills=parsed["optional_skills"],
        min_experience_years=parsed["min_experience_years"],
        education_requirements=parsed["education_requirements"],
        responsibilities=parsed["responsibilities"],
        technical_qualifications=parsed["technical_qualifications"],
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    record_audit_log(
        db,
        user_id=current_user.id,
        action="job.upload",
        resource_type="JobDescription",
        resource_id=job.id,
        ip_address=request.client.host if request.client else None,
        metadata={"filename": filename, "title": job.title},
    )
    return job


@router.get("", response_model=List[JobResponse])
def list_jobs(
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return db.query(JobDescription).order_by(JobDescription.created_at.desc()).all()


@router.get("/{job_id}", response_model=JobResponse)
def get_job(
    job_id: int,
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = db.query(JobDescription).filter(JobDescription.id == job_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job description not found.")
    return job


@router.patch("/{job_id}", response_model=JobResponse)
def update_job(
    job_id: int,
    payload: JobUpdateRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = db.query(JobDescription).filter(JobDescription.id == job_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job description not found.")

    if payload.title is not None:
        job.title = payload.title
    if payload.department is not None:
        job.department = payload.department
    if payload.raw_text is not None:
        job.raw_text = payload.raw_text
    if payload.mandatory_skills is not None:
        job.mandatory_skills = normalize_skill_list(payload.mandatory_skills)
    if payload.preferred_skills is not None:
        job.preferred_skills = normalize_skill_list(payload.preferred_skills)
    if payload.optional_skills is not None:
        job.optional_skills = normalize_skill_list(payload.optional_skills)
    if payload.min_experience_years is not None:
        job.min_experience_years = payload.min_experience_years
    if payload.education_requirements is not None:
        job.education_requirements = payload.education_requirements
    if payload.responsibilities is not None:
        job.responsibilities = payload.responsibilities
    if payload.technical_qualifications is not None:
        job.technical_qualifications = payload.technical_qualifications

    db.commit()
    db.refresh(job)

    record_audit_log(
        db,
        user_id=current_user.id,
        action="job.update",
        resource_type="JobDescription",
        resource_id=job.id,
        ip_address=request.client.host if request.client else None,
    )
    return job


@router.delete("/{job_id}")
def delete_job(
    job_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = db.query(JobDescription).filter(JobDescription.id == job_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job description not found.")

    db.delete(job)
    db.commit()

    record_audit_log(
        db,
        user_id=current_user.id,
        action="job.delete",
        resource_type="JobDescription",
        resource_id=job_id,
        ip_address=request.client.host if request.client else None,
    )
    return {"status": "deleted", "job_id": job_id}
