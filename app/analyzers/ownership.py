"""
Ownership Verification Analyzer (P4.4)

Verifies developer authenticity and code ownership:
- Commit author consistency
- Account age analysis
- Contribution patterns
- Fork vs original detection
- Author identity validation
"""

import logging
from datetime import datetime, timezone, timedelta
from collections import Counter
from app.utils.helpers import clamp_score

logger = logging.getLogger("veriskill.analyzer.ownership")


class OwnershipAnalyzer:
    """Verifies code ownership authenticity."""

    def analyze(
        self,
        commits: list[dict],
        repo_meta: dict,
        contributors: list[dict],
        owner_info: dict = None,
    ) -> dict:
        """
        Verify ownership and authenticity of the repository.
        
        Args:
            commits: List of commit dicts
            repo_meta: Repository metadata
            contributors: List of contributor dicts
            owner_info: GitHub user profile info
            
        Returns:
            Dict with authenticity metrics and overall score (0-100)
        """
        if not commits:
            return {"overall_score": 0, "error": "No commits to verify"}

        author_score = self._verify_author_consistency(commits, repo_meta)
        account_score = self._analyze_account(repo_meta, owner_info)
        contribution_score = self._analyze_contribution_pattern(commits, contributors, repo_meta)
        fork_score = self._check_fork_status(repo_meta)
        identity_score = self._verify_identity(commits, repo_meta, owner_info)

        # Weighted overall
        overall = round(
            author_score * 0.30 +
            account_score * 0.15 +
            contribution_score * 0.25 +
            fork_score * 0.15 +
            identity_score * 0.15,
            2
        )

        # Risk flags
        risks = self._identify_risks(commits, repo_meta, owner_info)

        return {
            "overall_score": clamp_score(overall),
            "author_consistency_score": round(author_score, 2),
            "account_score": round(account_score, 2),
            "contribution_score": round(contribution_score, 2),
            "fork_score": round(fork_score, 2),
            "identity_score": round(identity_score, 2),
            "risk_flags": risks,
            "details": {
                "primary_author": self._get_primary_author(commits),
                "author_count": len(set(c.get("author_name", "") for c in commits if c.get("author_name"))),
                "is_fork": repo_meta.get("is_fork", False),
                "owner_contribution_pct": self._owner_contribution_pct(commits, repo_meta),
            },
        }

    def _verify_author_consistency(self, commits: list[dict], repo_meta: dict) -> float:
        """Check if commits are primarily from the repo owner."""
        if not commits:
            return 50.0

        owner = repo_meta.get("owner_login", "").lower()
        
        # Count commits by author
        author_counts = Counter()
        for c in commits:
            author_login = (c.get("github_author_login") or "").lower()
            author_name = (c.get("author_name") or "").lower()
            # Match by login or name
            if author_login == owner or owner in author_name:
                author_counts["owner"] += 1
            else:
                author_counts["other"] += 1

        total = sum(author_counts.values())
        owner_pct = author_counts["owner"] / total if total > 0 else 0

        # Higher owner contribution = higher score
        if owner_pct >= 0.8:
            score = 95
        elif owner_pct >= 0.6:
            score = 80
        elif owner_pct >= 0.4:
            score = 65
        elif owner_pct >= 0.2:
            score = 50
        else:
            score = 30  # Very few owner commits — suspicious

        return clamp_score(score)

    def _analyze_account(self, repo_meta: dict, owner_info: dict = None) -> float:
        """Analyze the GitHub account age and activity."""
        score = 50.0

        if owner_info:
            # Account age
            created_str = owner_info.get("created_at")
            if created_str:
                try:
                    created = datetime.fromisoformat(created_str.replace("Z", "+00:00"))
                    age_days = (datetime.now(timezone.utc) - created).days
                    
                    if age_days > 365 * 3:
                        score += 25  # 3+ years
                    elif age_days > 365:
                        score += 15  # 1+ year
                    elif age_days > 180:
                        score += 5
                    elif age_days < 30:
                        score -= 15  # Very new account
                except (ValueError, TypeError):
                    pass

            # Public repos count
            pub_repos = owner_info.get("public_repos", 0)
            if pub_repos >= 20:
                score += 15
            elif pub_repos >= 5:
                score += 10
            elif pub_repos >= 1:
                score += 5

            # Followers
            followers = owner_info.get("followers", 0)
            if followers >= 50:
                score += 10
            elif followers >= 10:
                score += 5

        return clamp_score(score)

    def _analyze_contribution_pattern(
        self, commits: list[dict], contributors: list[dict], repo_meta: dict
    ) -> float:
        """Analyze contribution patterns for authenticity."""
        score = 50.0
        owner = repo_meta.get("owner_login", "").lower()

        # Check if owner is top contributor
        if contributors:
            top_contributor = contributors[0].get("login", "").lower() if contributors else ""
            if top_contributor == owner:
                score += 20
            elif any(c.get("login", "").lower() == owner for c in contributors[:3]):
                score += 10

        # Check commit timeline spread (not all in one day)
        dates = set()
        for c in commits:
            date_str = c.get("date")
            if date_str:
                try:
                    dt = datetime.fromisoformat(str(date_str).replace("Z", "+00:00"))
                    dates.add(dt.date())
                except (ValueError, TypeError):
                    pass

        active_days = len(dates)
        if active_days >= 30:
            score += 20
        elif active_days >= 10:
            score += 15
        elif active_days >= 5:
            score += 10
        elif active_days <= 1:
            score -= 15  # All commits on one day — suspicious

        return clamp_score(score)

    def _check_fork_status(self, repo_meta: dict) -> float:
        """Score based on fork status — original repos score higher."""
        if repo_meta.get("is_fork", False):
            return 40  # Forked repo — lower but not zero
        return 90  # Original repo

    def _verify_identity(self, commits: list[dict], repo_meta: dict, owner_info: dict = None) -> float:
        """Verify identity consistency across commits."""
        score = 60.0

        # Check email consistency
        emails = Counter()
        for c in commits:
            email = c.get("author_email", "")
            if email and "noreply" not in email.lower():
                # Normalize: take domain
                emails[email.lower()] += 1

        if len(emails) <= 2:
            score += 15  # Consistent email usage
        elif len(emails) <= 4:
            score += 5
        else:
            score -= 10  # Many different emails

        # Check name consistency
        names = Counter()
        for c in commits:
            name = c.get("author_name", "")
            if name:
                names[name.lower()] += 1

        if len(names) <= 2:
            score += 15
        elif len(names) <= 3:
            score += 5

        return clamp_score(score)

    def _identify_risks(self, commits: list[dict], repo_meta: dict, owner_info: dict = None) -> list[str]:
        """Identify potential risk flags."""
        risks = []

        # Very few commits
        if len(commits) < 5:
            risks.append("Very few commits — limited data for verification")

        # Fork
        if repo_meta.get("is_fork"):
            risks.append("Repository is a fork — may contain others' code")

        # New account
        if owner_info:
            created_str = owner_info.get("created_at")
            if created_str:
                try:
                    created = datetime.fromisoformat(created_str.replace("Z", "+00:00"))
                    age_days = (datetime.now(timezone.utc) - created).days
                    if age_days < 30:
                        risks.append("GitHub account is less than 30 days old")
                except (ValueError, TypeError):
                    pass

        # Too many authors for a "personal" project
        authors = set(c.get("author_name", "") for c in commits if c.get("author_name"))
        if len(authors) > 10:
            risks.append("Many different commit authors detected")

        # All commits on same day
        dates = set()
        for c in commits:
            date_str = c.get("date")
            if date_str:
                try:
                    dt = datetime.fromisoformat(str(date_str).replace("Z", "+00:00"))
                    dates.add(dt.date())
                except (ValueError, TypeError):
                    pass
        if len(dates) <= 1 and len(commits) > 5:
            risks.append("All commits appear to be from the same day")

        return risks

    def _get_primary_author(self, commits: list[dict]) -> str:
        """Get the most frequent commit author."""
        names = Counter(c.get("author_name", "Unknown") for c in commits)
        return names.most_common(1)[0][0] if names else "Unknown"

    def _owner_contribution_pct(self, commits: list[dict], repo_meta: dict) -> float:
        """Calculate what percentage of commits belong to the repo owner."""
        owner = repo_meta.get("owner_login", "").lower()
        owner_commits = sum(
            1 for c in commits
            if (c.get("github_author_login") or "").lower() == owner
        )
        return round(owner_commits / max(len(commits), 1) * 100, 1)
