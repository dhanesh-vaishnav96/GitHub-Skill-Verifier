"""
Pattern Detection Analyzer (P4.5)

Detects technology and coding patterns:
- Technology preferences (languages, frameworks, libraries)
- Coding style patterns
- Learning trajectory
- Development maturity indicators
"""

import re
import logging
from collections import Counter
from app.utils.helpers import clamp_score, get_file_extension, LANGUAGE_EXTENSIONS

logger = logging.getLogger("veriskill.analyzer.patterns")


class PatternDetector:
    """Detects technology patterns and coding style indicators."""

    # Framework detection patterns
    FRAMEWORK_PATTERNS = {
        "Django": ["django", "from django", "INSTALLED_APPS"],
        "Flask": ["from flask", "Flask(__name__)"],
        "FastAPI": ["from fastapi", "FastAPI()"],
        "React": ["import React", "from 'react'", "useState", "useEffect"],
        "Vue.js": ["from 'vue'", "createApp", "Vue.component"],
        "Angular": ["@angular", "@Component", "NgModule"],
        "Express": ["require('express')", "from 'express'", "app.listen"],
        "Next.js": ["from 'next'", "getServerSideProps", "getStaticProps"],
        "Spring": ["@SpringBootApplication", "import org.springframework"],
        "Rails": ["Rails.application", "ActiveRecord"],
        "TensorFlow": ["import tensorflow", "from tensorflow"],
        "PyTorch": ["import torch", "from torch"],
        "Pandas": ["import pandas", "pd.DataFrame"],
        "NumPy": ["import numpy", "np.array"],
        "SQLAlchemy": ["from sqlalchemy", "Column(", "relationship("],
        "Docker": ["FROM ", "COPY ", "EXPOSE "],
        "Kubernetes": ["apiVersion:", "kind: Deployment", "kind: Service"],
    }

    # Tool/practice indicators
    PRACTICE_INDICATORS = {
        "testing": ["import pytest", "import unittest", "describe(", "it(", "test_", "@Test"],
        "ci_cd": [".github/workflows", ".gitlab-ci", "Jenkinsfile", ".travis.yml"],
        "documentation": ["docstring", '"""', "README", "CHANGELOG"],
        "type_hints": ["-> ", ": str", ": int", ": List", ": Dict", ": Optional"],
        "linting": [".eslintrc", ".pylintrc", "flake8", ".prettierrc"],
        "containerization": ["Dockerfile", "docker-compose", "FROM python"],
        "environment_management": [".env", "dotenv", "os.environ"],
        "logging": ["import logging", "logger.", "console.log", "log."],
        "error_handling": ["try:", "except", "catch(", "finally:"],
        "async_programming": ["async def", "await ", "async function", "Promise"],
    }

    def analyze(self, files: dict[str, str], file_tree: list[dict], languages: dict, repo_meta: dict) -> dict:
        """
        Detect patterns in the codebase.
        
        Args:
            files: Dict of {path: content}
            file_tree: Full file tree
            languages: Language bytes breakdown from GitHub
            repo_meta: Repository metadata
            
        Returns:
            Dict with detected patterns and insights
        """
        tech_patterns = self._detect_technologies(files, file_tree, languages)
        style_patterns = self._analyze_coding_style(files)
        practice_patterns = self._detect_practices(files, file_tree)
        maturity = self._assess_maturity(tech_patterns, practice_patterns, files)

        # Overall pattern score based on diversity and maturity
        overall = self._calculate_pattern_score(tech_patterns, practice_patterns, maturity)

        return {
            "overall_score": clamp_score(overall),
            "technologies": tech_patterns,
            "coding_style": style_patterns,
            "practices": practice_patterns,
            "maturity_indicators": maturity,
        }

    def _detect_technologies(self, files: dict[str, str], file_tree: list[dict], languages: dict) -> dict:
        """Detect languages, frameworks, and libraries used."""
        # Language distribution
        all_content = "\n".join(files.values())

        # Detect frameworks
        frameworks_found = []
        for framework, patterns in self.FRAMEWORK_PATTERNS.items():
            for pattern in patterns:
                if pattern in all_content:
                    frameworks_found.append(framework)
                    break

        # Language distribution from GitHub API
        total_bytes = sum(languages.values()) if languages else 1
        language_percentages = {
            lang: round(bytes_val / total_bytes * 100, 1)
            for lang, bytes_val in sorted(languages.items(), key=lambda x: -x[1])
        } if languages else {}

        # Primary language
        primary_language = max(languages, key=languages.get) if languages else repo_meta.get("primary_language", "Unknown")

        # File extension distribution
        ext_counts = Counter()
        for item in file_tree:
            if item["type"] == "blob":
                ext = get_file_extension(item["path"])
                if ext:
                    ext_counts[ext] += 1

        return {
            "primary_language": primary_language,
            "language_distribution": language_percentages,
            "frameworks_detected": sorted(set(frameworks_found)),
            "file_type_distribution": dict(ext_counts.most_common(15)),
            "tech_diversity_score": min(len(set(frameworks_found)) * 15 + len(language_percentages) * 10, 100),
        }

    def _analyze_coding_style(self, files: dict[str, str]) -> dict:
        """Analyze coding style preferences."""
        if not files:
            return {}

        # Analyze across all files
        total_lines = 0
        long_lines = 0
        blank_line_ratio = 0
        uses_tabs = 0
        uses_spaces = 0
        avg_line_length = 0

        for content in files.values():
            lines = content.split("\n")
            total_lines += len(lines)
            long_lines += sum(1 for l in lines if len(l) > 120)
            blank_line_ratio += sum(1 for l in lines if not l.strip())
            for line in lines:
                if line and line[0] == "\t":
                    uses_tabs += 1
                elif line.startswith("    ") or line.startswith("  "):
                    uses_spaces += 1
            avg_line_length += sum(len(l) for l in lines)

        n_files = len(files)
        return {
            "indentation": "tabs" if uses_tabs > uses_spaces else "spaces",
            "avg_line_length": round(avg_line_length / max(total_lines, 1), 1),
            "long_line_percentage": round(long_lines / max(total_lines, 1) * 100, 1),
            "blank_line_ratio": round(blank_line_ratio / max(total_lines, 1) * 100, 1),
            "avg_file_size_lines": round(total_lines / max(n_files, 1), 1),
        }

    def _detect_practices(self, files: dict[str, str], file_tree: list[dict]) -> dict:
        """Detect development practices used in the project."""
        all_content = "\n".join(files.values())
        all_paths = " ".join(f["path"] for f in file_tree)
        combined = all_content + "\n" + all_paths

        practices_found = {}
        for practice, indicators in self.PRACTICE_INDICATORS.items():
            found = any(indicator in combined for indicator in indicators)
            practices_found[practice] = found

        # Count how many good practices are adopted
        adopted = sum(1 for v in practices_found.values() if v)
        total = len(practices_found)

        return {
            "practices_detected": practices_found,
            "adoption_count": adopted,
            "adoption_percentage": round(adopted / total * 100, 1),
        }

    def _assess_maturity(self, tech: dict, practices: dict, files: dict[str, str]) -> dict:
        """Assess overall development maturity."""
        maturity_score = 0
        indicators = []

        # Framework usage
        frameworks = tech.get("frameworks_detected", [])
        if len(frameworks) >= 2:
            maturity_score += 15
            indicators.append("Uses multiple frameworks")
        elif len(frameworks) >= 1:
            maturity_score += 8
            indicators.append(f"Uses {frameworks[0]}")

        # Testing
        if practices.get("practices_detected", {}).get("testing"):
            maturity_score += 15
            indicators.append("Has testing setup")

        # CI/CD
        if practices.get("practices_detected", {}).get("ci_cd"):
            maturity_score += 15
            indicators.append("Has CI/CD pipeline")

        # Containerization
        if practices.get("practices_detected", {}).get("containerization"):
            maturity_score += 10
            indicators.append("Uses containerization")

        # Type hints
        if practices.get("practices_detected", {}).get("type_hints"):
            maturity_score += 10
            indicators.append("Uses type annotations")

        # Logging
        if practices.get("practices_detected", {}).get("logging"):
            maturity_score += 8
            indicators.append("Implements logging")

        # Error handling
        if practices.get("practices_detected", {}).get("error_handling"):
            maturity_score += 8
            indicators.append("Handles errors properly")

        # Async programming
        if practices.get("practices_detected", {}).get("async_programming"):
            maturity_score += 10
            indicators.append("Uses async programming")

        # Code size
        total_files = len(files)
        if total_files >= 20:
            maturity_score += 10
            indicators.append(f"Substantial codebase ({total_files} files)")

        return {
            "maturity_score": clamp_score(maturity_score),
            "indicators": indicators,
        }

    def _calculate_pattern_score(self, tech: dict, practices: dict, maturity: dict) -> float:
        """Calculate overall pattern detection score."""
        tech_score = tech.get("tech_diversity_score", 0)
        practice_score = practices.get("adoption_percentage", 0)
        maturity_score = maturity.get("maturity_score", 0)

        return round(
            tech_score * 0.30 +
            practice_score * 0.30 +
            maturity_score * 0.40,
            2
        )
