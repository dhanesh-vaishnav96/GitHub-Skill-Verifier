"""
Behavior Analyzer (P4.3)

Analyzes developer behavior through commit patterns:
- Commit frequency and consistency
- Commit message quality
- Commit size discipline
- Activity timeline patterns
- Coding session analysis
"""

import re
import logging
from datetime import datetime, timezone, timedelta
from collections import Counter, defaultdict
from typing import Optional
from app.utils.helpers import clamp_score

logger = logging.getLogger("veriskill.analyzer.behavior")


class BehaviorAnalyzer:
    """Analyzes developer behavior from commit history."""

    def analyze(self, commits: list[dict], repo_meta: dict) -> dict:
        """
        Analyze commit history for behavioral patterns.
        
        Args:
            commits: List of commit dicts with sha, author_name, date, message, etc.
            repo_meta: Repository metadata
            
        Returns:
            Dict with behavior metrics and overall score (0-100)
        """
        if not commits:
            return {"overall_score": 0, "error": "No commits to analyze"}

        # Parse dates
        parsed_commits = self._parse_commit_dates(commits)
        if not parsed_commits:
            return {"overall_score": 0, "error": "Could not parse commit dates"}

        frequency_score = self._analyze_frequency(parsed_commits)
        consistency_score = self._analyze_consistency(parsed_commits)
        message_score = self._analyze_commit_messages(parsed_commits)
        size_score = self._analyze_commit_sizes(parsed_commits)
        timeline_score = self._analyze_timeline(parsed_commits)

        # Weighted overall
        overall = round(
            frequency_score * 0.20 +
            consistency_score * 0.25 +
            message_score * 0.25 +
            size_score * 0.15 +
            timeline_score * 0.15,
            2
        )

        # Compute additional stats
        stats = self._compute_stats(parsed_commits)

        return {
            "overall_score": clamp_score(overall),
            "frequency_score": round(frequency_score, 2),
            "consistency_score": round(consistency_score, 2),
            "message_quality_score": round(message_score, 2),
            "commit_size_score": round(size_score, 2),
            "timeline_score": round(timeline_score, 2),
            "stats": stats,
        }

    def _parse_commit_dates(self, commits: list[dict]) -> list[dict]:
        """Parse commit date strings into datetime objects."""
        parsed = []
        for c in commits:
            date_str = c.get("date")
            if not date_str:
                continue
            try:
                if isinstance(date_str, str):
                    dt = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
                else:
                    dt = date_str
                parsed.append({**c, "datetime": dt})
            except (ValueError, TypeError):
                continue
        return sorted(parsed, key=lambda x: x["datetime"])

    def _analyze_frequency(self, commits: list[dict]) -> float:
        """Score commit frequency — regular commits indicate active development."""
        if len(commits) < 2:
            return 30.0

        first = commits[0]["datetime"]
        last = commits[-1]["datetime"]
        span_days = max((last - first).days, 1)
        span_weeks = max(span_days / 7, 1)

        commits_per_week = len(commits) / span_weeks

        # Scoring: 1-3 commits/week = good, 3-10 = great, >10 might be auto/noise
        if commits_per_week < 0.5:
            score = 30
        elif commits_per_week < 1:
            score = 50
        elif commits_per_week < 3:
            score = 70
        elif commits_per_week < 7:
            score = 90
        elif commits_per_week < 15:
            score = 80  # Might be too granular
        else:
            score = 60  # Suspiciously frequent

        return clamp_score(score)

    def _analyze_consistency(self, commits: list[dict]) -> float:
        """Score commit consistency — regular patterns are better than sporadic bursts."""
        if len(commits) < 5:
            return 40.0

        # Group commits by week
        weekly_counts = Counter()
        for c in commits:
            week_key = c["datetime"].isocalendar()[:2]
            weekly_counts[week_key] += 1

        if len(weekly_counts) < 2:
            return 50.0

        counts = list(weekly_counts.values())
        avg = sum(counts) / len(counts)
        variance = sum((x - avg) ** 2 for x in counts) / len(counts)
        std_dev = variance ** 0.5
        cv = std_dev / avg if avg > 0 else 0  # Coefficient of variation

        # Lower CV = more consistent
        if cv < 0.3:
            score = 95
        elif cv < 0.5:
            score = 85
        elif cv < 0.8:
            score = 70
        elif cv < 1.2:
            score = 55
        else:
            score = 35  # Very sporadic

        # Bonus for having many active weeks
        total_weeks = len(weekly_counts)
        if total_weeks > 20:
            score += 5
        if total_weeks > 50:
            score += 5

        return clamp_score(score)

    def _analyze_commit_messages(self, commits: list[dict]) -> float:
        """Score commit message quality."""
        if not commits:
            return 0

        scores = []
        for c in commits:
            msg = c.get("message", "").strip()
            scores.append(self._score_single_message(msg))

        return clamp_score(sum(scores) / len(scores))

    def _score_single_message(self, message: str) -> float:
        """Score a single commit message (0-100)."""
        if not message:
            return 0

        score = 20.0  # Base score for having any message
        first_line = message.split("\n")[0]

        # Length check: good messages are 10-72 chars
        if 10 <= len(first_line) <= 72:
            score += 25
        elif len(first_line) > 5:
            score += 10

        # Starts with capital letter
        if first_line[0].isupper():
            score += 5

        # Doesn't start with lowercase merge/auto messages
        auto_patterns = [
            r"^merge\s", r"^wip$", r"^fix$", r"^update$", r"^\.+$",
            r"^initial commit$", r"^temp", r"^todo",
        ]
        is_auto = any(re.match(p, first_line.lower()) for p in auto_patterns)
        if is_auto:
            score -= 15

        # Conventional commit format bonus (feat:, fix:, docs:, etc.)
        conventional = re.match(
            r"^(feat|fix|docs|style|refactor|test|chore|build|ci|perf|revert)(\(.+\))?:\s",
            first_line.lower()
        )
        if conventional:
            score += 20

        # Has a body (multi-line message)
        if "\n" in message and len(message) > len(first_line) + 5:
            score += 10

        # Describes what was done (contains a verb)
        action_words = ["add", "fix", "update", "remove", "create", "implement",
                        "refactor", "improve", "change", "move", "delete", "resolve"]
        has_action = any(word in first_line.lower() for word in action_words)
        if has_action:
            score += 15

        # Penalize very short messages
        if len(first_line) < 5:
            score -= 20

        return clamp_score(score)

    def _analyze_commit_sizes(self, commits: list[dict]) -> float:
        """Score commit sizes — smaller, focused commits are preferred."""
        # We don't have additions/deletions from the basic commit data
        # Use message length as a proxy for commit scope
        if not commits:
            return 50

        # Score based on total commit count relative to timeline
        # Having many small commits is better than few large ones
        score = 60.0
        total = len(commits)

        if total >= 20:
            score += 15  # Many commits = likely smaller changes
        elif total >= 10:
            score += 10
        elif total >= 5:
            score += 5

        return clamp_score(score)

    def _analyze_timeline(self, commits: list[dict]) -> float:
        """Analyze the commit timeline for healthy patterns."""
        if len(commits) < 3:
            return 40.0

        score = 50.0

        # Check day-of-week distribution
        day_counts = Counter()
        for c in commits:
            day = c["datetime"].weekday()
            day_counts[day] += 1

        # Bonus for weekday activity (professional behavior)
        weekday_commits = sum(day_counts.get(d, 0) for d in range(5))
        total = len(commits)
        weekday_ratio = weekday_commits / total if total > 0 else 0

        if weekday_ratio > 0.7:
            score += 15
        elif weekday_ratio > 0.5:
            score += 5

        # Check hour distribution
        hour_counts = Counter()
        for c in commits:
            hour_counts[c["datetime"].hour] += 1

        # Work-hours ratio (9-18)
        work_hour_commits = sum(hour_counts.get(h, 0) for h in range(9, 18))
        work_ratio = work_hour_commits / total if total > 0 else 0
        if work_ratio > 0.5:
            score += 10

        # Check for long-term engagement
        first = commits[0]["datetime"]
        last = commits[-1]["datetime"]
        span_months = max((last - first).days / 30, 1)
        if span_months >= 6:
            score += 15
        elif span_months >= 3:
            score += 10
        elif span_months >= 1:
            score += 5

        return clamp_score(score)

    def _compute_stats(self, commits: list[dict]) -> dict:
        """Compute summary statistics about the commit history."""
        total = len(commits)
        first = commits[0]["datetime"]
        last = commits[-1]["datetime"]
        span_days = max((last - first).days, 1)

        # Unique authors
        authors = set()
        for c in commits:
            name = c.get("author_name", "")
            if name:
                authors.add(name)

        # Day distribution
        day_names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        day_counts = Counter()
        for c in commits:
            day_counts[c["datetime"].weekday()] += 1

        day_distribution = {
            day_names[i]: day_counts.get(i, 0)
            for i in range(7)
        }

        # Hour distribution (simplified to periods)
        hour_counts = Counter()
        for c in commits:
            hour_counts[c["datetime"].hour] += 1

        return {
            "total_commits": total,
            "unique_authors": len(authors),
            "authors": sorted(authors),
            "first_commit": first.isoformat(),
            "last_commit": last.isoformat(),
            "span_days": span_days,
            "commits_per_week": round(total / max(span_days / 7, 1), 2),
            "commits_per_day": round(total / span_days, 2),
            "day_distribution": day_distribution,
            "most_active_day": day_names[max(day_counts, key=day_counts.get)] if day_counts else "N/A",
            "most_active_hour": max(hour_counts, key=hour_counts.get) if hour_counts else 0,
        }
