"""
GitHub Service - Fetches repository data from the GitHub REST API.

Handles:
- Repository metadata (stars, forks, languages, etc.)
- Commit history with author info
- File tree / directory structure
- Individual file contents for code analysis
- Rate limit management
"""

import httpx
import logging
import base64
from typing import Optional
from datetime import datetime, timezone
from app.config import settings

logger = logging.getLogger("veriskill.github")


class GitHubService:
    """Interacts with the GitHub REST API v3 to fetch repository data."""

    BASE_URL = "https://api.github.com"

    def __init__(self):
        self.headers = {
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "VeriSkill-AI/1.0",
        }
        if settings.GITHUB_TOKEN:
            token = str(settings.GITHUB_TOKEN).strip()
            self.headers["Authorization"] = f"token {token}"

    def _client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            base_url=self.BASE_URL,
            headers=self.headers,
            timeout=30.0,
        )

    async def fetch_repository(self, owner: str, repo: str) -> dict:
        """
        Fetch repository metadata.
        
        Returns dict with: name, full_name, description, language, stars,
        forks, watchers, is_fork, created_at, updated_at, owner info, etc.
        """
        async with self._client() as client:
            response = await client.get(f"/repos/{owner}/{repo}")
            response.raise_for_status()
            data = response.json()

            return {
                "github_repo_id": data["id"],
                "repo_name": data["name"],
                "full_name": data["full_name"],
                "repo_url": data["html_url"],
                "description": data.get("description", ""),
                "primary_language": data.get("language"),
                "stars": data.get("stargazers_count", 0),
                "forks": data.get("forks_count", 0),
                "watchers": data.get("watchers_count", 0),
                "is_fork": data.get("fork", False),
                "is_private": data.get("private", False),
                "created_at": data.get("created_at"),
                "updated_at": data.get("updated_at"),
                "default_branch": data.get("default_branch", "main"),
                "size_kb": data.get("size", 0),
                "open_issues_count": data.get("open_issues_count", 0),
                "topics": data.get("topics", []),
                "license": data.get("license", {}).get("spdx_id") if data.get("license") else None,
                "owner_login": data["owner"]["login"],
                "owner_id": data["owner"]["id"],
                "owner_avatar_url": data["owner"]["avatar_url"],
                "owner_type": data["owner"]["type"],
            }

    async def fetch_languages(self, owner: str, repo: str) -> dict:
        """
        Fetch language breakdown (bytes per language).
        
        Returns dict like: {"Python": 150000, "JavaScript": 50000}
        """
        async with self._client() as client:
            response = await client.get(f"/repos/{owner}/{repo}/languages")
            response.raise_for_status()
            return response.json()

    async def fetch_commits(
        self, owner: str, repo: str, per_page: int = 100, max_pages: int = 5
    ) -> list[dict]:
        """
        Fetch commit history (most recent first).
        
        Returns list of dicts with: sha, author, date, message, stats.
        Fetches up to max_pages * per_page commits.
        """
        all_commits = []
        async with self._client() as client:
            for page in range(1, max_pages + 1):
                response = await client.get(
                    f"/repos/{owner}/{repo}/commits",
                    params={"per_page": per_page, "page": page},
                )
                if response.status_code == 409:
                    # Empty repository
                    logger.warning(f"Repository {owner}/{repo} is empty (no commits)")
                    return []
                response.raise_for_status()
                commits = response.json()

                if not commits:
                    break

                for c in commits:
                    commit_data = {
                        "sha": c["sha"],
                        "author_name": c["commit"]["author"]["name"] if c["commit"]["author"] else "Unknown",
                        "author_email": c["commit"]["author"]["email"] if c["commit"]["author"] else "",
                        "date": c["commit"]["author"]["date"] if c["commit"]["author"] else None,
                        "message": c["commit"]["message"],
                        "github_author_login": c["author"]["login"] if c.get("author") else None,
                    }
                    all_commits.append(commit_data)

                if len(commits) < per_page:
                    break

        logger.info(f"Fetched {len(all_commits)} commits for {owner}/{repo}")
        return all_commits

    async def fetch_file_tree(self, owner: str, repo: str, branch: str = "main") -> list[dict]:
        """
        Fetch the full file tree recursively.
        
        Returns list of dicts with: path, type (blob/tree), size, sha
        """
        async with self._client() as client:
            # Try the specified branch, fallback to 'master'
            for ref in [branch, "master", "main"]:
                response = await client.get(
                    f"/repos/{owner}/{repo}/git/trees/{ref}",
                    params={"recursive": "1"},
                )
                if response.status_code == 200:
                    break
            else:
                logger.error(f"Could not fetch file tree for {owner}/{repo}")
                return []

            data = response.json()
            tree = data.get("tree", [])

            files = []
            for item in tree:
                files.append({
                    "path": item["path"],
                    "type": item["type"],  # "blob" for files, "tree" for directories
                    "size": item.get("size", 0),
                    "sha": item["sha"],
                })

            logger.info(f"Fetched file tree: {len(files)} items for {owner}/{repo}")
            return files

    async def fetch_file_content(self, owner: str, repo: str, path: str) -> Optional[str]:
        """
        Fetch a single file's content (decoded from base64).
        
        Returns the file content as a string, or None if too large / binary.
        """
        async with self._client() as client:
            response = await client.get(f"/repos/{owner}/{repo}/contents/{path}")
            if response.status_code != 200:
                return None

            data = response.json()

            # Skip files that are too large (> 500KB)
            size = data.get("size", 0)
            if size > settings.MAX_FILE_SIZE_KB * 1024:
                logger.debug(f"Skipping large file: {path} ({size} bytes)")
                return None

            # Decode base64 content
            content = data.get("content", "")
            encoding = data.get("encoding", "")
            if encoding == "base64" and content:
                try:
                    return base64.b64decode(content).decode("utf-8", errors="replace")
                except Exception:
                    return None
            return None

    async def fetch_code_files(
        self, owner: str, repo: str, file_tree: list[dict], max_files: int = None
    ) -> dict[str, str]:
        """
        Fetch contents of analyzable code files from the file tree.
        
        Returns dict of {file_path: file_content}
        """
        max_files = max_files or settings.MAX_FILES_TO_ANALYZE

        # Filter to code files only
        code_extensions = {
            "py", "js", "ts", "jsx", "tsx", "java", "cpp", "c", "h",
            "cs", "go", "rs", "rb", "php", "swift", "kt", "scala",
            "r", "jl", "sh", "bash", "sql",
        }

        code_files_to_fetch = []
        for item in file_tree:
            if item["type"] != "blob":
                continue
            ext = item["path"].rsplit(".", 1)[-1].lower() if "." in item["path"] else ""
            if ext in code_extensions:
                code_files_to_fetch.append(item["path"])

        # Limit number of files
        code_files_to_fetch = code_files_to_fetch[:max_files]

        logger.info(f"Fetching {len(code_files_to_fetch)} code files for {owner}/{repo}")

        # Fetch file contents
        files = {}
        for path in code_files_to_fetch:
            content = await self.fetch_file_content(owner, repo, path)
            if content:
                files[path] = content

        logger.info(f"Successfully fetched {len(files)} files")
        return files

    async def fetch_contributors(self, owner: str, repo: str) -> list[dict]:
        """Fetch top contributors for the repository."""
        async with self._client() as client:
            response = await client.get(
                f"/repos/{owner}/{repo}/contributors",
                params={"per_page": 30},
            )
            if response.status_code != 200:
                return []
            return [
                {
                    "login": c["login"],
                    "contributions": c["contributions"],
                    "avatar_url": c.get("avatar_url", ""),
                }
                for c in response.json()
            ]

    async def fetch_user_info(self, username: str) -> Optional[dict]:
        """Fetch GitHub user profile info."""
        async with self._client() as client:
            response = await client.get(f"/users/{username}")
            if response.status_code != 200:
                return None
            data = response.json()
            return {
                "login": data["login"],
                "id": data["id"],
                "name": data.get("name"),
                "bio": data.get("bio"),
                "public_repos": data.get("public_repos", 0),
                "followers": data.get("followers", 0),
                "following": data.get("following", 0),
                "created_at": data.get("created_at"),
                "avatar_url": data.get("avatar_url"),
            }

    async def check_rate_limit(self) -> dict:
        """Check current GitHub API rate limit status."""
        async with self._client() as client:
            response = await client.get("/rate_limit")
            if response.status_code == 200:
                data = response.json()
                core = data["resources"]["core"]
                return {
                    "limit": core["limit"],
                    "remaining": core["remaining"],
                    "reset_at": datetime.fromtimestamp(core["reset"], tz=timezone.utc).isoformat(),
                }
            return {"limit": 0, "remaining": 0, "reset_at": None}
