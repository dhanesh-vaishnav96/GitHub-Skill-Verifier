"""Cache and commit history models."""

from sqlalchemy import (
    Column, Integer, String, DateTime, Text, ForeignKey, JSON, BigInteger
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class AnalysisCache(Base):
    __tablename__ = "analysis_cache"

    cache_id = Column(Integer, primary_key=True, autoincrement=True)
    repo_id = Column(Integer, ForeignKey("repositories.repo_id", ondelete="CASCADE"), nullable=False)
    raw_metrics = Column(JSON, nullable=True)
    preprocessed_data = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    expires_at = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    repository = relationship("Repository", back_populates="cache")

    def __repr__(self):
        return f"<AnalysisCache(id={self.cache_id}, repo_id={self.repo_id})>"


class CommitHistory(Base):
    __tablename__ = "commit_history"

    id = Column(Integer, primary_key=True, autoincrement=True)
    repo_id = Column(Integer, ForeignKey("repositories.repo_id", ondelete="CASCADE"), nullable=False)
    commit_sha = Column(String(40), nullable=False)
    author_name = Column(String(255), nullable=True)
    author_email = Column(String(255), nullable=True)
    committed_date = Column(DateTime(timezone=True), nullable=True)
    message = Column(Text, nullable=True)
    additions = Column(Integer, default=0)
    deletions = Column(Integer, default=0)
    files_changed = Column(Integer, default=0)

    # Relationships
    repository = relationship("Repository", back_populates="commits")

    def __repr__(self):
        return f"<CommitHistory(sha='{self.commit_sha[:7]}', author='{self.author_name}')>"
