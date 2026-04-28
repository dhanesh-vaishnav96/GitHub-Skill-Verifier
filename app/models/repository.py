"""Repository model - stores analyzed GitHub repositories."""

from sqlalchemy import (
    Column, Integer, String, Boolean, DateTime, BigInteger, Text, ForeignKey, ARRAY
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class Repository(Base):
    __tablename__ = "repositories"

    repo_id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=True)
    github_repo_id = Column(BigInteger, unique=True, nullable=False)
    repo_name = Column(String(255), nullable=False)
    repo_url = Column(Text, nullable=False)
    owner_login = Column(String(255), nullable=False, index=True)
    owner_id = Column(BigInteger, nullable=True)
    description = Column(Text, nullable=True)
    primary_language = Column(String(100), nullable=True)
    languages_used = Column(Text, nullable=True)  # JSON string of languages
    stars = Column(Integer, default=0)
    forks = Column(Integer, default=0)
    watchers = Column(Integer, default=0)
    is_fork = Column(Boolean, default=False)
    is_private = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), nullable=True)
    updated_at = Column(DateTime(timezone=True), nullable=True)
    last_fetched_at = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    user = relationship("User", back_populates="repositories")
    analyses = relationship("AnalysisResult", back_populates="repository", cascade="all, delete-orphan")
    cache = relationship("AnalysisCache", back_populates="repository", cascade="all, delete-orphan")
    commits = relationship("CommitHistory", back_populates="repository", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Repository(repo_id={self.repo_id}, name='{self.repo_name}')>"
