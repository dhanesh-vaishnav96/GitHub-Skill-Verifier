"""Report model - stores generated analysis reports."""

from sqlalchemy import (
    Column, Integer, String, Boolean, DateTime, Text, ForeignKey, JSON
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class Report(Base):
    __tablename__ = "reports"

    report_id = Column(Integer, primary_key=True, autoincrement=True)
    analysis_id = Column(
        Integer,
        ForeignKey("analysis_results.analysis_id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    report_title = Column(String(500), nullable=True)
    report_content = Column(JSON, nullable=True)  # Structured report data
    ai_insights = Column(Text, nullable=True)  # LLM-generated natural language
    pdf_path = Column(String(500), nullable=True)
    generated_at = Column(DateTime(timezone=True), server_default=func.now())
    expires_at = Column(DateTime(timezone=True), nullable=True)
    is_public = Column(Boolean, default=False)
    share_token = Column(String(255), unique=True, nullable=True, index=True)
    download_count = Column(Integer, default=0)
    last_downloaded = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    analysis = relationship("AnalysisResult", back_populates="report")

    def __repr__(self):
        return f"<Report(id={self.report_id}, title='{self.report_title}')>"
