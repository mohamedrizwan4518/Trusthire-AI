from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class ResumeCandidateUpdate(BaseModel):
    full_name: Optional[str] = Field(None, max_length=255)
    email: Optional[str] = Field(None, max_length=255)
    phone: Optional[str] = Field(None, max_length=64)
    total_experience_years: Optional[float] = Field(None, ge=0.0, le=60.0)
    education: Optional[List[Dict[str, Any]]] = None
    experience: Optional[List[Dict[str, Any]]] = None
    internships: Optional[List[Dict[str, Any]]] = None
    projects: Optional[List[Dict[str, Any]]] = None
    certifications: Optional[List[Dict[str, Any]]] = None
    achievements: Optional[List[str]] = None
    skills: Optional[List[str]] = None


class ResumeSummaryResponse(BaseModel):
    id: int
    candidate_id: int
    original_filename: str
    file_type: str
    file_size_bytes: int
    sha256_hash: str
    used_ocr: bool
    extraction_confidence: float
    candidate_name: Optional[str]
    candidate_email: Optional[str]
    total_experience_years: float
    skills_count: int
    uploaded_at: datetime


class ResumeDetailResponse(ResumeSummaryResponse):
    extracted_text: str
    structured_payload: Dict[str, Any]
    candidate_phone: Optional[str]
    skills: List[Dict[str, Any]]
    missing_fields: List[str]


class ResumeUploadItemResult(BaseModel):
    filename: str
    status: str  # created | duplicate | error
    resume_id: Optional[int] = None
    candidate_id: Optional[int] = None
    used_ocr: bool = False
    extraction_confidence: Optional[float] = None
    error_detail: Optional[str] = None
