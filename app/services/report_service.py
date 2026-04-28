"""
Report Service

Compiles analysis results, AI insights, scores, and metadata
into a structured report. Stores in database.
"""

import logging
import json
from datetime import datetime, timezone
from typing import Optional
from sqlalchemy.orm import Session

from app.models.analysis import AnalysisResult
from app.models.report import Report
from app.models.repository import Repository
from app.utils.security import generate_share_token
from app.utils.helpers import now_utc

logger = logging.getLogger("veriskill.report")


class ReportService:
    """Compiles and stores analysis reports."""

    def create_report(
        self,
        db: Session,
        analysis_id: int,
        analysis_result: dict,
        ai_insights: str,
        skill_data: dict,
        experience_data: dict,
        confidence_data: dict,
    ) -> Report:
        """
        Create and store a complete report.
        
        Args:
            db: Database session
            analysis_id: ID of the analysis result record
            analysis_result: Full analysis output
            ai_insights: LLM-generated insight text
            skill_data: Skill classification
            experience_data: Experience estimation
            confidence_data: Confidence scoring
            
        Returns:
            Created Report model instance
        """
        repo_meta = analysis_result.get("repo_meta", {})
        scores = analysis_result.get("scores", {})

        report_title = f"VeriSkill Report — {repo_meta.get('full_name', 'Unknown Repository')}"

        report_content = {
            "repo": {
                "name": repo_meta.get("repo_name"),
                "full_name": repo_meta.get("full_name"),
                "url": repo_meta.get("repo_url"),
                "description": repo_meta.get("description"),
                "primary_language": repo_meta.get("primary_language"),
                "stars": repo_meta.get("stars", 0),
                "forks": repo_meta.get("forks", 0),
                "owner": repo_meta.get("owner_login"),
                "owner_avatar": repo_meta.get("owner_avatar_url"),
                "topics": repo_meta.get("topics", []),
                "license": repo_meta.get("license"),
            },
            "scores": {
                "overall": analysis_result.get("overall_score", 0),
                "code_quality": scores.get("code_quality_score", 0),
                "architecture": scores.get("architecture_score", 0),
                "behavior": scores.get("behavior_score", 0),
                "authenticity": scores.get("authenticity_score", 0),
                "patterns": scores.get("pattern_score", 0),
            },
            "classification": {
                "skill_level": skill_data.get("skill_level", "Unknown"),
                "skill_confidence": skill_data.get("confidence", 0),
                "experience_years": experience_data.get("estimated_years", 0),
                "experience_confidence": experience_data.get("confidence", 0),
                "reasoning": skill_data.get("reasoning", []),
                "experience_factors": experience_data.get("factors", []),
            },
            "confidence": confidence_data,
            "detailed_metrics": {
                "code_quality": self._summarize_code_quality(analysis_result),
                "architecture": self._summarize_architecture(analysis_result),
                "behavior": self._summarize_behavior(analysis_result),
                "ownership": self._summarize_ownership(analysis_result),
                "patterns": self._summarize_patterns(analysis_result),
            },
            "generated_at": now_utc().isoformat(),
        }

        # Create report record
        share_token = generate_share_token()

        report = Report(
            analysis_id=analysis_id,
            report_title=report_title,
            report_content=report_content,
            ai_insights=ai_insights,
            generated_at=now_utc(),
            is_public=False,
            share_token=share_token,
        )

        db.add(report)
        db.commit()
        db.refresh(report)

        logger.info(f"Report created: ID={report.report_id}, title='{report_title}'")
        return report

    def get_report_by_analysis_id(self, db: Session, analysis_id: int) -> Optional[Report]:
        """Get a report by its associated analysis ID."""
        return db.query(Report).filter(Report.analysis_id == analysis_id).first()

    def get_report_by_share_token(self, db: Session, token: str) -> Optional[Report]:
        """Get a report by its share token."""
        return db.query(Report).filter(Report.share_token == token).first()

    def _summarize_code_quality(self, result: dict) -> dict:
        """Extract code quality summary for the report."""
        cq = result.get("metrics", {}).get("code_quality", {})
        return {
            "files_analyzed": cq.get("total_files_analyzed", 0),
            "total_lines": cq.get("total_lines", 0),
            "avg_complexity": cq.get("avg_cyclomatic_complexity", 0),
            "maintainability_index": cq.get("avg_maintainability_index", 0),
            "comment_ratio": cq.get("avg_comment_ratio", 0),
            "sub_scores": cq.get("sub_scores", {}),
        }

    def _summarize_architecture(self, result: dict) -> dict:
        """Extract architecture summary."""
        arch = result.get("metrics", {}).get("architecture", {})
        return {
            "structure_score": arch.get("structure_score", 0),
            "pattern_score": arch.get("pattern_score", 0),
            "modularity_score": arch.get("modularity_score", 0),
            "details": arch.get("details", {}),
        }

    def _summarize_behavior(self, result: dict) -> dict:
        """Extract behavior summary."""
        beh = result.get("metrics", {}).get("behavior", {})
        return {
            "frequency_score": beh.get("frequency_score", 0),
            "consistency_score": beh.get("consistency_score", 0),
            "message_quality": beh.get("message_quality_score", 0),
            "stats": beh.get("stats", {}),
        }

    def _summarize_ownership(self, result: dict) -> dict:
        """Extract ownership summary."""
        own = result.get("metrics", {}).get("ownership", {})
        return {
            "author_consistency": own.get("author_consistency_score", 0),
            "risk_flags": own.get("risk_flags", []),
            "details": own.get("details", {}),
        }

    def _summarize_patterns(self, result: dict) -> dict:
        """Extract pattern summary."""
        pat = result.get("metrics", {}).get("patterns", {})
        return {
            "technologies": pat.get("technologies", {}),
            "practices": pat.get("practices", {}),
            "maturity": pat.get("maturity_indicators", {}),
        }
