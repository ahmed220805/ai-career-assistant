"""Pydantic request/response schemas with strict validation."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, EmailStr, Field, field_validator


class ORMModel(BaseModel):
    model_config = {"from_attributes": True}


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=150)

    @field_validator("full_name")
    @classmethod
    def clean_name(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Full name is required")
        return v

    @field_validator("password")
    @classmethod
    def strong_password(cls, v: str) -> str:
        if not any(c.isalpha() for c in v) or not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one letter and one number")
        return v


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=20, max_length=1000)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=20, max_length=1000)
    new_password: str = Field(min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def strong_password(cls, v: str) -> str:
        if not any(c.isalpha() for c in v) or not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one letter and one number")
        return v


class UserOut(ORMModel):
    id: int
    email: EmailStr
    full_name: str
    role: str
    is_active: bool
    is_verified: bool
    created_at: datetime


class ProfileOut(ORMModel):
    id: int
    phone: str | None = None
    location: str | None = None
    headline: str | None = None
    summary: str | None = None
    linkedin_url: str | None = None
    github_url: str | None = None
    website_url: str | None = None
    avatar_path: str | None = None
    desired_role: str | None = None
    experience_years: float = 0


class ProfileUpdate(BaseModel):
    phone: str | None = Field(default=None, max_length=40)
    location: str | None = Field(default=None, max_length=150)
    headline: str | None = Field(default=None, max_length=200)
    summary: str | None = Field(default=None, max_length=6000)
    linkedin_url: str | None = Field(default=None, max_length=300)
    github_url: str | None = Field(default=None, max_length=300)
    website_url: str | None = Field(default=None, max_length=300)
    desired_role: str | None = Field(default=None, max_length=150)
    experience_years: float | None = Field(default=None, ge=0, le=60)


class UserUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    email: EmailStr | None = None


class PasswordChange(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8, max_length=128)


class ResumeOut(ORMModel):
    id: int
    original_filename: str
    mime_type: str
    file_size: int
    is_primary: bool
    status: str
    created_at: datetime
    parsed_data: dict | None = None
    sections: list[dict] = []
    skills: list[dict] = []


class ResumeList(BaseModel):
    items: list[ResumeOut]
    total: int


class ATSAnalyzeRequest(BaseModel):
    resume_id: int = Field(gt=0)
    job_description: str = Field(min_length=40, max_length=30000)
    job_title: str = Field(default="Target role", min_length=1, max_length=200)
    company: str | None = Field(default=None, max_length=150)
    save_job_description: bool = True


class ATSAnalysisOut(ORMModel):
    id: int
    resume_id: int
    job_title: str
    overall_score: float
    keyword_match_pct: float
    skills_match_pct: float
    semantic_similarity_pct: float
    experience_relevance: float
    education_relevance: float
    formatting_score: float
    scores: dict
    matched_keywords: list
    missing_keywords: list
    technical_gaps: list
    section_analysis: dict
    suggestions: list
    summary: str | None
    disclaimer: str
    created_at: datetime
    keywords: list[dict] = []
    resume_filename: str | None = None


class CareerRequest(BaseModel):
    resume_id: int | None = None
    target_role: str = Field(min_length=2, max_length=150)
    current_level: Literal["beginner", "intermediate", "advanced"] = "beginner"


class RoadmapRequest(BaseModel):
    recommendation_id: int | None = None
    target_role: str = Field(min_length=2, max_length=150)
    current_level: Literal["beginner", "intermediate", "advanced"] = "beginner"
    duration_weeks: int = Field(default=12, ge=4, le=52)


class MilestoneUpdate(BaseModel):
    completed: bool


class EnhanceRequest(BaseModel):
    resume_id: int = Field(gt=0)
    job_description: str | None = Field(default=None, max_length=30000)
    job_title: str | None = Field(default=None, max_length=200)


class EnhanceSaveRequest(BaseModel):
    enhancement_id: int = Field(gt=0)
    accepted_ids: list[str] = Field(default_factory=list)
    edited_content: dict[str, Any] = Field(default_factory=dict)
    generate_files: bool = True


class InterviewGenerateRequest(BaseModel):
    resume_id: int | None = None
    job_description: str | None = Field(default=None, max_length=30000)
    role_title: str = Field(min_length=2, max_length=150)
    question_types: list[Literal["technical", "hr", "behavioral", "job_specific"]] = Field(
        default_factory=lambda: ["technical", "hr", "behavioral"]
    )
    count_per_type: int = Field(default=4, ge=1, le=8)


class AnswerSubmit(BaseModel):
    question_id: int = Field(gt=0)
    answer: str = Field(min_length=10, max_length=10000)


class ActivityOut(ORMModel):
    id: int
    action: str
    entity_type: str | None
    entity_id: str | None
    details: dict | None
    created_at: datetime


class DashboardOut(BaseModel):
    total_resumes: int
    total_analyses: int
    latest_score: float | None
    average_score: float | None
    score_history: list[dict]
    identified_skills: list[str]
    skill_frequency: list[dict] = []
    missing_skills: list[str]
    recommendations: list[dict]
    recent_activity: list[dict]
    interview_progress: dict
    personalized_recommendations: list[str]


class MessageOut(BaseModel):
    message: str
