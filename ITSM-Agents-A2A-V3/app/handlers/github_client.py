"""GitHub Client wrapper for common GitHub operations."""

import logging
from typing import Any

from github import Github, GithubException

from app.config import settings

logger = logging.getLogger(__name__)


class GitHubClient:
    """Utility wrapper for common GitHub operations used across handlers."""

    def __init__(self, token: str | None = None):
        self.token = token or settings.github_token
        self._github: Github | None = None

    @property
    def github(self) -> Github:
        if self._github is None:
            self._github = Github(self.token)
        return self._github

    def set_token(self, token: str):
        """Update the GitHub token."""
        self.token = token
        self._github = Github(token)

    def validate_repo_access(self, repo_url: str) -> dict[str, Any]:
        """Validate that the configured token can access the repository.

        Args:
            repo_url: GitHub repository URL

        Returns:
            Validation result with repo metadata
        """
        repo_name = self._extract_repo_name(repo_url)
        if not repo_name:
            return {"valid": False, "error": "Invalid repository URL format"}

        try:
            repo = self.github.get_repo(repo_name)
            return {
                "valid": True,
                "repository": repo.full_name,
                "private": repo.private,
                "default_branch": repo.default_branch,
                "permissions": {
                    "push": repo.permissions.push if repo.permissions else False,
                    "pull": repo.permissions.pull if repo.permissions else False,
                },
            }
        except GithubException as e:
            return {"valid": False, "error": e.data.get("message", str(e))}

    def get_repo_languages(self, repo_url: str) -> dict[str, int]:
        """Get repository language breakdown."""
        repo_name = self._extract_repo_name(repo_url)
        if not repo_name:
            return {}
        try:
            repo = self.github.get_repo(repo_name)
            return dict(repo.get_languages())
        except GithubException:
            return {}

    def _extract_repo_name(self, repo_url: str) -> str | None:
        """Extract 'owner/repo' from a GitHub URL."""
        url = repo_url.rstrip("/")
        if "github.com" in url:
            parts = url.split("github.com/")[-1].split("/")
            if len(parts) >= 2:
                return f"{parts[0]}/{parts[1].replace('.git', '')}"
        elif "/" in url and not url.startswith("http"):
            return url
        return None
