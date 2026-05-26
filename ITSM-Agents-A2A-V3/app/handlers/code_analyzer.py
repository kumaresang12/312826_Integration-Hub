"""Code Analyzer handler - analyzes repository code structure via GitHub API."""

import logging
import re
from typing import Any

from github import Github, GithubException

from app.config import settings

logger = logging.getLogger(__name__)


def _is_github_https_url(url: str) -> bool:
    """True only for HTTPS GitHub URLs that PyGithub can read."""
    if not url:
        return False
    return bool(re.match(r"^https?://(?:www\.)?github\.com/", url, re.IGNORECASE))


def _provider_from_url(url: str) -> str:
    if not url:
        return "unknown"
    if "github.com" in url:
        return "github"
    if "gitlab.com" in url or "@gitlab" in url:
        return "gitlab"
    if "bitbucket.org" in url or "@bitbucket" in url:
        return "bitbucket"
    if "dev.azure.com" in url or "visualstudio.com" in url:
        return "azure_devops"
    if url.startswith("git@") or url.startswith("ssh://"):
        return "ssh"
    return "other"


def _non_github_error_result(
    repo_url: str, branch: str, *, action: str = "analysis"
) -> dict[str, Any]:
    """Build a hard-error response for non-GitHub repositories.

    The built-in code analyzer/fixer only supports GitHub HTTPS URLs.
    Any other provider (GitLab, Bitbucket, Azure DevOps, SSH form, …)
    must fail the step so the journey halts and the user can supply a
    supported repository instead of receiving a misleading partial result.
    """
    provider = _provider_from_url(repo_url)
    return {
        "error": (
            f"Repository {action} failed — only GitHub HTTPS URLs are "
            f"supported. The provided URL ({repo_url}) is hosted on "
            f"'{provider}'. Please provide a GitHub HTTPS URL such as "
            f"https://github.com/org/repo and a GITHUB_TOKEN with "
            f"repository read access, then re-run the journey."
        ),
        "reason": "non-github-provider",
        "provider": provider,
        "repository": repo_url,
        "branch": branch,
    }


class CodeAnalyzer:
    """Analyzes repository code structure and identifies files relevant to the incident."""

    def __init__(self, github_token: str | None = None):
        self.token = github_token or settings.github_token
        self._github: Github | None = None

    @property
    def github(self) -> Github:
        if self._github is None:
            self._github = Github(self.token)
        return self._github

    def set_token(self, token: str):
        """Update the GitHub token (e.g., from user-provided HITL input)."""
        self.token = token
        self._github = Github(token)

    def analyze_repository(
        self,
        repo_url: str,
        branch: str = "main",
        keywords: list[str] | None = None,
        file_patterns: list[str] | None = None,
    ) -> dict[str, Any]:
        """Analyze repository structure and find relevant files.

        Args:
            repo_url: GitHub repository URL (e.g., https://github.com/org/repo)
            branch: Branch to analyze
            keywords: Keywords to search for in file contents
            file_patterns: File path patterns to focus on (e.g., ["src/", "*.py"])

        Returns:
            Repository analysis with relevant files and structure
        """
        logger.info(f"Analyzing repository: {repo_url} (branch: {branch})")

        # Hard fail for non-GitHub URLs — the built-in analyzer uses the
        # GitHub REST API and cannot inspect GitLab/Bitbucket/Azure/SSH
        # repositories. Returning an error stops the journey so the user
        # can provide a supported repo instead of receiving a misleading
        # partial "analysis".
        if not _is_github_https_url(repo_url):
            logger.error(
                "[CodeAnalyzer] Non-GitHub repo URL '%s' — cannot analyse",
                repo_url,
            )
            return _non_github_error_result(repo_url, branch, action="analysis")

        repo_name = self._extract_repo_name(repo_url)
        if not repo_name:
            return {"error": f"Invalid repository URL: {repo_url}"}

        try:
            repo = self.github.get_repo(repo_name)
        except GithubException as e:
            return {"error": f"Cannot access repository: {e.data.get('message', str(e))}"}

        # Get repository structure
        tree = self._get_file_tree(repo, branch, file_patterns)

        # Search for relevant files using keywords
        relevant_files = []
        if keywords:
            relevant_files = self._search_files(repo, branch, keywords)

        return {
            "repository": repo_name,
            "branch": branch,
            "default_branch": repo.default_branch,
            "file_tree": tree[:100],  # Limit tree depth
            "relevant_files": relevant_files[:20],
            "languages": dict(repo.get_languages()),
            "total_files": len(tree),
        }

    def get_file_content(
        self,
        repo_url: str,
        file_path: str,
        branch: str = "main",
    ) -> dict[str, Any]:
        """Get the content of a specific file from the repository.

        Args:
            repo_url: GitHub repository URL
            file_path: Path to the file within the repository
            branch: Branch to read from

        Returns:
            File content and metadata
        """
        repo_name = self._extract_repo_name(repo_url)
        if not repo_name:
            if not _is_github_https_url(repo_url):
                return _non_github_error_result(repo_url, branch, action="file read")
            return {"error": f"Invalid repository URL: {repo_url}"}

        try:
            repo = self.github.get_repo(repo_name)
            content = repo.get_contents(file_path, ref=branch)

            if isinstance(content, list):
                return {"error": f"{file_path} is a directory, not a file"}

            decoded = content.decoded_content.decode("utf-8")
            return {
                "file_path": file_path,
                "content": decoded[:50000],  # Limit to 50k chars
                "size": content.size,
                "sha": content.sha,
                "encoding": content.encoding,
            }
        except GithubException as e:
            return {"error": f"Cannot read file: {e.data.get('message', str(e))}"}

    def _extract_repo_name(self, repo_url: str) -> str | None:
        """Extract 'owner/repo' from a GitHub URL."""
        url = repo_url.rstrip("/")
        # Handle both https://github.com/org/repo and org/repo formats
        if "github.com" in url:
            parts = url.split("github.com/")[-1].split("/")
            if len(parts) >= 2:
                return f"{parts[0]}/{parts[1].replace('.git', '')}"
        elif "/" in url and not url.startswith("http"):
            return url
        return None

    def _get_file_tree(
        self, repo, branch: str, patterns: list[str] | None = None
    ) -> list[dict[str, str]]:
        """Get the file tree of a repository."""
        try:
            tree = repo.get_git_tree(branch, recursive=True)
            files = []
            for item in tree.tree:
                if item.type == "blob":
                    if patterns:
                        if any(p in item.path for p in patterns):
                            files.append({"path": item.path, "size": item.size or 0})
                    else:
                        files.append({"path": item.path, "size": item.size or 0})
            return files
        except GithubException:
            return []

    def _search_files(
        self, repo, branch: str, keywords: list[str]
    ) -> list[dict[str, Any]]:
        """Search repository files for keywords."""
        relevant = []
        for keyword in keywords[:5]:  # Limit to 5 keywords
            try:
                results = self.github.search_code(
                    f"{keyword} repo:{repo.full_name}",
                )
                # NOTE: PaginatedList[:N] raises IndexError when fewer than N
                # items exist because it eagerly indexes positions 0..N-1.
                # Iterate with a counter and stop early instead of slicing.
                count = 0
                try:
                    for item in results:
                        if count >= 5:
                            break
                        relevant.append({
                            "file_path": item.path,
                            "keyword": keyword,
                            "name": item.name,
                        })
                        count += 1
                except (GithubException, IndexError, StopIteration):
                    # No more results — move on to the next keyword.
                    continue
            except GithubException:
                continue
        return relevant
