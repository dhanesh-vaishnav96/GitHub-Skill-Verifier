"""
Analysis Service - Orchestrates all 5 analysis modules.

Runs code quality, architecture, behavior, ownership, and pattern
analyzers, then combines their scores into a composite result.
"""

import time
import logging
from app.analyzers.code_quality import CodeQualityAnalyzer
from app.analyzers.architecture import ArchitectureAnalyzer
from app.analyzers.behavior import BehaviorAnalyzer
from app.analyzers.ownership import OwnershipAnalyzer
from app.analyzers.patterns import PatternDetector
from app.utils.helpers import weighted_average, clamp_score

logger = logging.getLogger("veriskill.analysis")


# Score weights for overall composite score
SCORE_WEIGHTS = {
    "code_quality": 0.30,
    "architecture": 0.20,
    "behavior": 0.20,
    "authenticity": 0.15,
    "patterns": 0.15,
}


class AnalysisService:
    """Orchestrates all analysis modules and produces composite results."""

    def __init__(self):
        self.code_quality_analyzer = CodeQualityAnalyzer()
        self.architecture_analyzer = ArchitectureAnalyzer()
        self.behavior_analyzer = BehaviorAnalyzer()
        self.ownership_analyzer = OwnershipAnalyzer()
        self.pattern_detector = PatternDetector()

    def run_full_analysis(self, preprocessed_data: dict) -> dict:
        """
        Run all 5 analysis modules on preprocessed data.
        
        Args:
            preprocessed_data: Output from PreprocessingService.preprocess()
            
        Returns:
            Complete analysis result with all scores and metrics
        """
        start_time = time.time()
        logger.info("Starting full analysis pipeline...")

        repo_meta = preprocessed_data["repo_meta"]
        code_files = preprocessed_data["code_files"]
        file_tree = preprocessed_data["file_tree"]
        commits = preprocessed_data["commits"]
        languages = preprocessed_data["languages"]
        contributors = preprocessed_data["contributors"]
        owner_info = preprocessed_data.get("owner_info")

        # --- Module 1: Code Quality ---
        logger.info("Running Code Quality Analysis (P4.1)...")
        code_quality = self.code_quality_analyzer.analyze(code_files)
        logger.info(f"Code Quality Score: {code_quality.get('overall_score', 0)}")

        # --- Module 2: Architecture ---
        logger.info("Running Architecture Analysis (P4.2)...")
        architecture = self.architecture_analyzer.analyze(file_tree, code_files, repo_meta)
        logger.info(f"Architecture Score: {architecture.get('overall_score', 0)}")

        # --- Module 3: Behavior ---
        logger.info("Running Behavior Analysis (P4.3)...")
        behavior = self.behavior_analyzer.analyze(commits, repo_meta)
        logger.info(f"Behavior Score: {behavior.get('overall_score', 0)}")

        # --- Module 4: Ownership ---
        logger.info("Running Ownership Verification (P4.4)...")
        ownership = self.ownership_analyzer.analyze(
            commits, repo_meta, contributors, owner_info
        )
        logger.info(f"Authenticity Score: {ownership.get('overall_score', 0)}")

        # --- Module 5: Patterns ---
        logger.info("Running Pattern Detection (P4.5)...")
        patterns = self.pattern_detector.analyze(code_files, file_tree, languages, repo_meta)
        logger.info(f"Pattern Score: {patterns.get('overall_score', 0)}")

        # --- Combine Scores ---
        scores = {
            "code_quality": code_quality.get("overall_score", 0),
            "architecture": architecture.get("overall_score", 0),
            "behavior": behavior.get("overall_score", 0),
            "authenticity": ownership.get("overall_score", 0),
            "patterns": patterns.get("overall_score", 0),
        }

        overall_score = weighted_average(scores, SCORE_WEIGHTS)

        duration = round(time.time() - start_time, 2)
        logger.info(f"Analysis complete in {duration}s — Overall Score: {overall_score}")

        return {
            "overall_score": clamp_score(overall_score),
            "scores": {
                "code_quality_score": round(scores["code_quality"], 2),
                "architecture_score": round(scores["architecture"], 2),
                "behavior_score": round(scores["behavior"], 2),
                "authenticity_score": round(scores["authenticity"], 2),
                "pattern_score": round(scores["patterns"], 2),
            },
            "metrics": {
                "code_quality": code_quality,
                "architecture": architecture,
                "behavior": behavior,
                "ownership": ownership,
                "patterns": patterns,
            },
            "repo_meta": repo_meta,
            "duration_seconds": duration,
        }
