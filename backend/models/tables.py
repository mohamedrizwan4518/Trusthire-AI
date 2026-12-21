from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "Users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False, default="recruiter")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    resumes: Mapped[List["Resume"]] = relationship(back_populates="uploader")
    jobs: Mapped[List["JobDescription"]] = relationship(back_populates="creator")
    audit_logs: Mapped[List["AuditLog"]] = relationship(back_populates="user")


class Candidate(Base):
    __tablename__ = "Candidates"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    full_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    phone: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    education_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    experience_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    internships_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    projects_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    certifications_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    achievements_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    total_experience_years: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    resumes: Mapped[List["Resume"]] = relationship(back_populates="candidate", cascade="all, delete-orphan")
    skills: Mapped[List["CandidateSkill"]] = relationship(back_populates="candidate", cascade="all, delete-orphan")
    evidences: Mapped[List["CandidateEvidence"]] = relationship(back_populates="candidate", cascade="all, delete-orphan")
    matching_results: Mapped[List["MatchingResult"]] = relationship(back_populates="candidate", cascade="all, delete-orphan")
    ctfs_results: Mapped[List["CTFSResult"]] = relationship(back_populates="candidate", cascade="all, delete-orphan")
    skill_gap_results: Mapped[List["SkillGapResult"]] = relationship(back_populates="candidate", cascade="all, delete-orphan")


class Resume(Base):
    __tablename__ = "Resumes"
    __table_args__ = (
        UniqueConstraint("uploaded_by", "sha256_hash", name="uq_resume_uploader_hash"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    candidate_id: Mapped[int] = mapped_column(ForeignKey("Candidates.id", ondelete="CASCADE"), nullable=False, index=True)
    uploaded_by: Mapped[int] = mapped_column(ForeignKey("Users.id", ondelete="RESTRICT"), nullable=False, index=True)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_type: Mapped[str] = mapped_column(String(16), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    sha256_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    storage_path: Mapped[str] = mapped_column(String(512), nullable=False)
    extracted_text: Mapped[str] = mapped_column(Text, nullable=False)
    used_ocr: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    extraction_confidence: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    structured_payload: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    candidate: Mapped["Candidate"] = relationship(back_populates="resumes")
    uploader: Mapped["User"] = relationship(back_populates="resumes")
    evidences: Mapped[List["CandidateEvidence"]] = relationship(back_populates="resume", cascade="all, delete-orphan")


class JobDescription(Base):
    __tablename__ = "JobDescriptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    created_by: Mapped[int] = mapped_column(ForeignKey("Users.id", ondelete="RESTRICT"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    department: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    mandatory_skills: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    preferred_skills: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    optional_skills: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    min_experience_years: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    education_requirements: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    responsibilities: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    technical_qualifications: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    creator: Mapped["User"] = relationship(back_populates="jobs")
    evidences: Mapped[List["CandidateEvidence"]] = relationship(back_populates="job", cascade="all, delete-orphan")
    matching_results: Mapped[List["MatchingResult"]] = relationship(back_populates="job", cascade="all, delete-orphan")
    ctfs_results: Mapped[List["CTFSResult"]] = relationship(back_populates="job", cascade="all, delete-orphan")
    fairness_results: Mapped[List["FairnessResult"]] = relationship(back_populates="job", cascade="all, delete-orphan")
    skill_gap_results: Mapped[List["SkillGapResult"]] = relationship(back_populates="job", cascade="all, delete-orphan")


class Skill(Base):
    __tablename__ = "Skills"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    canonical_name: Mapped[str] = mapped_column(String(128), unique=True, nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(64), nullable=False, default="technical")
    aliases_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)

    candidate_skills: Mapped[List["CandidateSkill"]] = relationship(back_populates="skill")
    evidences: Mapped[List["CandidateEvidence"]] = relationship(back_populates="skill")


class CandidateSkill(Base):
    __tablename__ = "CandidateSkills"
    __table_args__ = (
        UniqueConstraint("candidate_id", "skill_id", name="uq_candidate_skill"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    candidate_id: Mapped[int] = mapped_column(ForeignKey("Candidates.id", ondelete="CASCADE"), nullable=False, index=True)
    skill_id: Mapped[int] = mapped_column(ForeignKey("Skills.id", ondelete="CASCADE"), nullable=False, index=True)
    raw_mention: Mapped[str] = mapped_column(String(128), nullable=False)
    source_section: Mapped[str] = mapped_column(String(64), nullable=False, default="skills")
    extraction_confidence: Mapped[float] = mapped_column(Float, default=0.8, nullable=False)
    is_manually_edited: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    candidate: Mapped["Candidate"] = relationship(back_populates="skills")
    skill: Mapped["Skill"] = relationship(back_populates="candidate_skills")


class CandidateEvidence(Base):
    __tablename__ = "CandidateEvidence"
    __table_args__ = (
        Index("ix_evidence_candidate_job", "candidate_id", "job_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    candidate_id: Mapped[int] = mapped_column(ForeignKey("Candidates.id", ondelete="CASCADE"), nullable=False, index=True)
    resume_id: Mapped[int] = mapped_column(ForeignKey("Resumes.id", ondelete="CASCADE"), nullable=False, index=True)
    job_id: Mapped[Optional[int]] = mapped_column(ForeignKey("JobDescriptions.id", ondelete="CASCADE"), nullable=True, index=True)
    skill_id: Mapped[int] = mapped_column(ForeignKey("Skills.id", ondelete="CASCADE"), nullable=False, index=True)
    evidence_source: Mapped[str] = mapped_column(String(64), nullable=False)
    snippet: Mapped[str] = mapped_column(Text, nullable=False)
    relevance_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    evidence_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    classification: Mapped[str] = mapped_column(String(64), nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    assessment_label: Mapped[str] = mapped_column(
        String(128), nullable=False, default="Resume-Based Evidence Assessment"
    )

    candidate: Mapped["Candidate"] = relationship(back_populates="evidences")
    resume: Mapped["Resume"] = relationship(back_populates="evidences")
    job: Mapped[Optional["JobDescription"]] = relationship(back_populates="evidences")
    skill: Mapped["Skill"] = relationship(back_populates="evidences")


class MatchingResult(Base):
    __tablename__ = "MatchingResults"
    __table_args__ = (
        Index("ix_matching_candidate_job", "candidate_id", "job_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    candidate_id: Mapped[int] = mapped_column(ForeignKey("Candidates.id", ondelete="CASCADE"), nullable=False)
    job_id: Mapped[int] = mapped_column(ForeignKey("JobDescriptions.id", ondelete="CASCADE"), nullable=False)
    overall_job_fit: Mapped[float] = mapped_column(Float, nullable=False)
    semantic_similarity: Mapped[float] = mapped_column(Float, nullable=False)
    tfidf_similarity: Mapped[float] = mapped_column(Float, nullable=False)
    keyword_score: Mapped[float] = mapped_column(Float, nullable=False)
    mandatory_skill_match: Mapped[float] = mapped_column(Float, nullable=False)
    preferred_skill_match: Mapped[float] = mapped_column(Float, nullable=False)
    experience_relevance: Mapped[float] = mapped_column(Float, nullable=False)
    education_relevance: Mapped[float] = mapped_column(Float, nullable=False)
    matched_skills: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    missing_skills: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    related_skills: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    score_explanation: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    computed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    candidate: Mapped["Candidate"] = relationship(back_populates="matching_results")
    job: Mapped["JobDescription"] = relationship(back_populates="matching_results")
    ctfs_result: Mapped[Optional["CTFSResult"]] = relationship(back_populates="matching_result", uselist=False)


class CTFSResult(Base):
    __tablename__ = "CTFSResults"
    __table_args__ = (
        Index("ix_ctfs_candidate_job", "candidate_id", "job_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    candidate_id: Mapped[int] = mapped_column(ForeignKey("Candidates.id", ondelete="CASCADE"), nullable=False)
    job_id: Mapped[int] = mapped_column(ForeignKey("JobDescriptions.id", ondelete="CASCADE"), nullable=False)
    matching_result_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("MatchingResults.id", ondelete="SET NULL"), nullable=True
    )
    jf_score: Mapped[float] = mapped_column(Float, nullable=False)
    se_score: Mapped[float] = mapped_column(Float, nullable=False)
    er_score: Mapped[float] = mapped_column(Float, nullable=False)
    co_score: Mapped[float] = mapped_column(Float, nullable=False)
    au_score: Mapped[float] = mapped_column(Float, nullable=False)
    total_ctfs: Mapped[float] = mapped_column(Float, nullable=False)
    component_breakdown: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    missing_information: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    narrative_explanation: Mapped[str] = mapped_column(Text, nullable=False)
    review_status: Mapped[str] = mapped_column(String(32), default="pending_review", nullable=False)
    computed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    candidate: Mapped["Candidate"] = relationship(back_populates="ctfs_results")
    job: Mapped["JobDescription"] = relationship(back_populates="ctfs_results")
    matching_result: Mapped[Optional["MatchingResult"]] = relationship(back_populates="ctfs_result")


class FairnessResult(Base):
    __tablename__ = "FairnessResults"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    created_by: Mapped[Optional[int]] = mapped_column(ForeignKey("Users.id", ondelete="SET NULL"), nullable=True, index=True)
    job_id: Mapped[Optional[int]] = mapped_column(ForeignKey("JobDescriptions.id", ondelete="SET NULL"), nullable=True, index=True)
    dataset_name: Mapped[str] = mapped_column(String(255), nullable=False)
    protected_attribute: Mapped[str] = mapped_column(String(128), nullable=False)
    data_available: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    status_message: Mapped[str] = mapped_column(String(255), nullable=False)
    selection_rate_overall: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    demographic_parity_diff: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    equal_opportunity_diff: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    group_metrics_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    bias_alerts: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    mitigation_recommendations: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    evaluated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    job: Mapped[Optional["JobDescription"]] = relationship(back_populates="fairness_results")


class SkillGapResult(Base):
    __tablename__ = "SkillGapResults"
    __table_args__ = (
        Index("ix_skillgap_candidate_job", "candidate_id", "job_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    candidate_id: Mapped[int] = mapped_column(ForeignKey("Candidates.id", ondelete="CASCADE"), nullable=False)
    job_id: Mapped[int] = mapped_column(ForeignKey("JobDescriptions.id", ondelete="CASCADE"), nullable=False)
    existing_skills: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    missing_mandatory: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    missing_preferred: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    missing_optional: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    related_skills: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    learning_recommendations: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    priority_order: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    computed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    candidate: Mapped["Candidate"] = relationship(back_populates="skill_gap_results")
    job: Mapped["JobDescription"] = relationship(back_populates="skill_gap_results")


class AuditLog(Base):
    __tablename__ = "AuditLogs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("Users.id", ondelete="SET NULL"), nullable=True, index=True)
    action: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    resource_type: Mapped[str] = mapped_column(String(64), nullable=False)
    resource_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    ip_address: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    metadata_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)

    user: Mapped[Optional["User"]] = relationship(back_populates="audit_logs")


class RevokedToken(Base):
    __tablename__ = "RevokedTokens"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    jti: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
