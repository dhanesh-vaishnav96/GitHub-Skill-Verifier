"""Analysis schemas for request/response validation."""

from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, Any


class AnalysisRequest(BaseModel):
    """Request to analyze a GitHub repository."""
    github_url: str = Field(..., description="GitHub repository URL (e.g., https://github.com/owner/repo)")


class AnalysisStatus(BaseModel):
    """Status of an ongoing or completed analysis."""
    analysis_id: int
    status: str  # pending, running, completed, failed
    progress: Optional[str] = None
    error_message: Optional[str] = None


class AnalysisScores(BaseModel):
    """All dimension scores from analysis."""
    code_quality_score: Optional[float] = None
    architecture_score: Optional[float] = None
    behavior_score: Optional[float] = None
    authenticity_score: Optional[float] = None
    overall_score: Optional[float] = None
    confidence_score: Optional[float] = None


class AnalysisResponse(BaseModel):
    """Full analysis result returned to the client."""
    analysis_id: int
    repo_name: str
    repo_url: str
    owner: str
    status: str
    scores: Optional[AnalysisScores] = None
    skill_level: Optional[str] = None
    experience_years: Optional[float] = None
    metrics: Optional[dict] = None
    patterns: Optional[dict] = None
    ai_insights: Optional[str] = None
    created_at: datetime
    duration_seconds: Optional[int] = None

    class Config:
        from_attributes = True
