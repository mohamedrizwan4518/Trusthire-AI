from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class JobCreateRequest(BaseModel):
    title: Optional[str] = Field(None, max_length=255)
    department: Optional[str] = Field(None, max_length=128)
    raw_text: str = Field(..., min_length=20)
    mandatory_skills: Optional[List[str]] = None
    preferred_skills: Optional[List[str]] = None
    optional_skills: Optional[List[str]] = None
    min_experience_years: Optional[float] = Field(None, ge=0.0, le=50.0)
    education_requirements: Optional[List[str]] = None
    responsibilities: Optional[List[str]] = None
    technical_qualifications: Optional[List[str]] = None


class JobUpdateRequest(BaseModel):
    title: Optional[str] = Field(None, max_length=255)
    department: Optional[str] = Field(None, max_length=128)
    raw_text: Optional[str] = Field(None, min_length=20)
    mandatory_skills: Optional[List[str]] = None
    preferred_skills: Optional[List[str]] = None
    optional_skills: Optional[List[str]] = None
    min_experience_years: Optional[float] = Field(None, ge=0.0, le=50.0)
    education_requirements: Optional[List[str]] = None
    responsibilities: Optional[List[str]] = None
    technical_qualifications: Optional[List[str]] = None


class JobResponse(BaseModel):
    id: int
    created_by: int
    title: str
    department: Optional[str]
    raw_text: str
    mandatory_skills: List[str]
    preferred_skills: List[str]
    optional_skills: List[str]
    min_experience_years: float
    education_requirements: List[str]
    responsibilities: List[str]
    technical_qualifications: List[str]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
