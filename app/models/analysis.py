"""Analysis models - stores analysis results and processing logs."""

from sqlalchemy import (
    Column, Integer, String, DateTime, Text, ForeignKey, Numeric, JSON
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class AnalysisResult(Base):
    __tablename__ = "analysis_results"

    analysis_id = Column(Integer, primary_key=True, autoincrement=True)
    repo_id = Column(Integer, ForeignKey("repositories.repo_id", ondelete="CASCADE"), nullable=True, index=True)

    # Scores (0-100)
    code_quality_score = Column(Numeric(5, 2), nullable=True)
    architecture_score = Column(Numeric(5, 2), nullable=True)
    behavior_score = Column(Numeric(5, 2), nullable=True)
    authenticity_score = Column(Numeric(5, 2), nullable=True)
    overall_score = Column(Numeric(5, 2), nullable=True)

    # Classification
    skill_level = Column(String(50), nullable=True)  # Beginner, Intermediate, Advanced, Expert
    experience_years = Column(Numeric(5, 2), nullable=True)
    confidence_score = Column(Numeric(5, 2), nullable=True)

    # Detailed data
    metrics_json = Column(JSON, nullable=True)
    patterns_detected = Column(JSON, nullable=True)

    # Metadata
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    analysis_duration_seconds = Column(Integer, nullable=True)
    status = Column(String(50), default="pending", index=True)  # pending, running, completed, failed
    error_message = Column(Text, nullable=True)

    # Relationships
    repository = relationship("Repository", back_populates="analyses")
    report = relationship("Report", back_populates="analysis", uselist=False, cascade="all, delete-orphan")
    logs = relationship("AnalysisLog", back_populates="analysis", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<AnalysisResult(id={self.analysis_id}, score={self.overall_score}, status='{self.status}')>"


class AnalysisLog(Base):
    __tablename__ = "analysis_logs"

    log_id = Column(Integer, primary_key=True, autoincrement=True)
    analysis_id = Column(Integer, ForeignKey("analysis_results.analysis_id", ondelete="CASCADE"), nullable=False)
    event_type = Column(String(100), nullable=False)
    event_description = Column(Text, nullable=True)
    timestamp = Column(DateTime(timezone=True), server_default=func.now())
    status = Column(String(50), default="info")  # info, success, warning, error
    error_message = Column(Text, nullable=True)

    # Relationships
    analysis = relationship("AnalysisResult", back_populates="logs")

    def __repr__(self):
        return f"<AnalysisLog(id={self.log_id}, event='{self.event_type}', status='{self.status}')>"
