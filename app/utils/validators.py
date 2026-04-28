"""
Input validation utilities for VeriSkill AI.
Validates GitHub URLs, usernames, and other inputs.
"""

import re
from typing import Tuple, Optional


# GitHub URL pattern: https://github.com/owner/repo
GITHUB_URL_PATTERN = re.compile(
    r"^https?://github\.com/([a-zA-Z0-9_.-]+)/([a-zA-Z0-9_.-]+?)(?:\.git)?/?$"
)

# GitHub username pattern
GITHUB_USERNAME_PATTERN = re.compile(
    r"^[a-zA-Z0-9]([a-zA-Z0-9-]{0,37}[a-zA-Z0-9])?$"
)


def validate_github_url(url: str) -> Tuple[bool, Optional[str], Optional[str]]:
    """
    Validate a GitHub repository URL and extract owner/repo.
    
    Returns:
        (is_valid, owner, repo_name) tuple
    """
    url = url.strip()
    match = GITHUB_URL_PATTERN.match(url)
    if match:
        owner = match.group(1)
        repo = match.group(2)
        return True, owner, repo
    return False, None, None


def validate_github_username(username: str) -> bool:
    """Validate a GitHub username format."""
    if not username or len(username) > 39:
        return False
    return bool(GITHUB_USERNAME_PATTERN.match(username))


def parse_github_input(user_input: str) -> Tuple[str, str]:
    """
    Parse user input - can be a full URL or owner/repo shorthand.
    
    Returns:
        (owner, repo) tuple
        
    Raises:
        ValueError if input cannot be parsed
    """
    user_input = user_input.strip()

    # Try full URL first
    is_valid, owner, repo = validate_github_url(user_input)
    if is_valid:
        return owner, repo

    # Try owner/repo shorthand
    if "/" in user_input:
        parts = user_input.split("/")
        if len(parts) == 2 and all(parts):
            return parts[0].strip(), parts[1].strip()

    raise ValueError(
        f"Invalid GitHub input: '{user_input}'. "
        "Please provide a URL like 'https://github.com/owner/repo' "
        "or shorthand like 'owner/repo'."
    )


def sanitize_string(value: str, max_length: int = 1000) -> str:
    """Sanitize a string input - strip whitespace and limit length."""
    if not value:
        return ""
    return value.strip()[:max_length]
