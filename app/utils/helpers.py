"""
Common helper functions used across the application.
"""

import json
import logging
from datetime import datetime, timezone
from typing import Any, Optional

logger = logging.getLogger("veriskill")


def now_utc() -> datetime:
    """Get current UTC timestamp."""
    return datetime.now(timezone.utc)


def safe_json_loads(data: str, default: Any = None) -> Any:
    """Safely parse JSON string, returning default on failure."""
    try:
        return json.loads(data)
    except (json.JSONDecodeError, TypeError):
        return default


def clamp_score(score: float, min_val: float = 0.0, max_val: float = 100.0) -> float:
    """Clamp a score to the valid range."""
    return max(min_val, min(max_val, score))


def weighted_average(scores: dict[str, float], weights: dict[str, float]) -> float:
    """
    Calculate weighted average of scores.
    
    Args:
        scores: Dict of {dimension: score}
        weights: Dict of {dimension: weight}
    
    Returns:
        Weighted average score (0-100)
    """
    total_weight = 0.0
    weighted_sum = 0.0
    for key, weight in weights.items():
        if key in scores and scores[key] is not None:
            weighted_sum += scores[key] * weight
            total_weight += weight
    if total_weight == 0:
        return 0.0
    return round(weighted_sum / total_weight, 2)


def format_duration(seconds: int) -> str:
    """Format duration in seconds to human-readable string."""
    if seconds < 60:
        return f"{seconds}s"
    minutes = seconds // 60
    secs = seconds % 60
    return f"{minutes}m {secs}s"


def truncate_string(text: str, max_length: int = 500) -> str:
    """Truncate string with ellipsis."""
    if len(text) <= max_length:
        return text
    return text[:max_length - 3] + "..."


def get_file_extension(filename: str) -> str:
    """Get lowercase file extension without the dot."""
    if "." in filename:
        return filename.rsplit(".", 1)[-1].lower()
    return ""


# Language detection by file extension
LANGUAGE_EXTENSIONS = {
    "py": "Python", "js": "JavaScript", "ts": "TypeScript",
    "java": "Java", "cpp": "C++", "c": "C", "cs": "C#",
    "go": "Go", "rs": "Rust", "rb": "Ruby", "php": "PHP",
    "swift": "Swift", "kt": "Kotlin", "scala": "Scala",
    "r": "R", "m": "MATLAB", "jl": "Julia",
    "html": "HTML", "css": "CSS", "scss": "SCSS",
    "sql": "SQL", "sh": "Shell", "bash": "Shell",
    "yml": "YAML", "yaml": "YAML", "json": "JSON",
    "xml": "XML", "md": "Markdown", "txt": "Text",
    "dockerfile": "Docker", "tf": "Terraform",
}


def detect_language(filename: str) -> str:
    """Detect programming language from filename."""
    ext = get_file_extension(filename)
    return LANGUAGE_EXTENSIONS.get(ext, "Unknown")
