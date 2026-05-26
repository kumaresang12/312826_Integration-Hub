"""Code Fixer handler - applies code fixes and creates PRs on GitHub."""

import logging
from typing import Any

import httpx
from github import Github, GithubException, InputGitTreeElement

from app.config import settings
from app.handlers.code_analyzer import _is_github_https_url, _non_github_error_result

logger = logging.getLogger(__name__)


class CodeFixer:
    """Applies code fixes to GitHub repositories by creating branches and PRs."""

    def __init__(self, github_token: str | None = None):
        self.token = github_token or settings.github_token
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

    def apply_fix(
        self,
        repo_url: str,
        branch: str,
        ticket_number: str,
        fix_plan: dict[str, Any],
        file_changes: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Apply a code fix by creating a branch, committing changes, and opening a PR.

        Args:
            repo_url: GitHub repository URL
            branch: Base branch to create fix branch from
            ticket_number: ITSM ticket number for reference
            fix_plan: The approved fix plan
            file_changes: List of file changes to apply
                Each item: {path, content, change_type: "modify"|"create"|"delete"}

        Returns:
            Result with PR URL and branch details
        """
        logger.info(f"Applying fix for {ticket_number} to {repo_url}")

        # Hard fail for non-GitHub URLs — the built-in fixer uses the
        # GitHub REST API to create branches and PRs and cannot operate
        # on GitLab/Bitbucket/Azure/SSH repositories. Stop the journey
        # so the user can supply a supported repo.
        if not _is_github_https_url(repo_url):
            logger.error(
                "[CodeFixer] Non-GitHub repo URL '%s' — cannot apply fix",
                repo_url,
            )
            err = _non_github_error_result(repo_url, branch, action="fix application")
            err.update({"ticket_number": ticket_number})
            return err

        repo_name = self._extract_repo_name(repo_url)
        if not repo_name:
            return {"error": f"Invalid repository URL: {repo_url}"}

        try:
            repo = self.github.get_repo(repo_name)
        except GithubException as e:
            return {"error": f"Cannot access repository: {e.data.get('message', str(e))}"}

        # Create fix branch with timestamp to ensure uniqueness
        from datetime import datetime, timezone
        ts = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
        fix_branch_name = f"fix/{ticket_number.lower()}-{ts}"
        try:
            base_ref = repo.get_branch(branch)
            base_sha = base_ref.commit.sha

            # Create the branch
            repo.create_git_ref(
                ref=f"refs/heads/{fix_branch_name}",
                sha=base_sha,
            )
            logger.info(f"Created branch: {fix_branch_name}")
        except GithubException as e:
            if "Reference already exists" in str(e):
                logger.info(f"Branch {fix_branch_name} already exists, reusing")
            else:
                return {"error": f"Failed to create branch: {e.data.get('message', str(e))}"}

        # Apply file changes
        commit_results = []
        for change in file_changes:
            result = self._apply_file_change(
                repo, fix_branch_name, change, ticket_number
            )
            commit_results.append(result)

        # Check if any changes failed
        failures = [r for r in commit_results if r.get("error")]
        if failures and len(failures) == len(commit_results):
            return {
                "error": "All file changes failed",
                "details": failures,
            }

        # Create Pull Request
        pr_title = fix_plan.get("pr_title", f"Fix: {ticket_number} - Incident Resolution")
        pr_body = self._build_pr_description(ticket_number, fix_plan, commit_results)

        try:
            pr = repo.create_pull(
                title=pr_title,
                body=pr_body,
                head=fix_branch_name,
                base=branch,
            )
            logger.info(f"Created PR: {pr.html_url}")

            return {
                "success": True,
                "pull_request": {
                    "url": pr.html_url,
                    "number": pr.number,
                    "title": pr.title,
                    "branch": fix_branch_name,
                    "base_branch": branch,
                },
                "commits": commit_results,
                "ticket_number": ticket_number,
            }
        except GithubException as e:
            error_msg = e.data.get("message", str(e)) if hasattr(e, "data") else str(e)
            # "Validation Failed" usually means a PR already exists for this branch
            if "Validation Failed" in error_msg or "A pull request already exists" in error_msg:
                # Try to find the existing PR
                try:
                    existing_prs = repo.get_pulls(
                        state="open", head=f"{repo.owner.login}:{fix_branch_name}"
                    )
                    for existing_pr in existing_prs:
                        logger.info(f"Found existing PR: {existing_pr.html_url}")
                        # Update PR body with latest info
                        existing_pr.edit(body=pr_body)
                        return {
                            "success": True,
                            "pull_request": {
                                "url": existing_pr.html_url,
                                "number": existing_pr.number,
                                "title": existing_pr.title,
                                "branch": fix_branch_name,
                                "base_branch": branch,
                                "reused": True,
                            },
                            "commits": commit_results,
                            "ticket_number": ticket_number,
                        }
                except Exception as inner_e:
                    logger.warning(f"Could not find existing PR: {inner_e}")

                # Even if we couldn't find the existing PR, the commits were pushed
                return {
                    "success": True,
                    "pull_request": {
                        "url": f"{repo.html_url}/compare/{branch}...{fix_branch_name}",
                        "branch": fix_branch_name,
                        "base_branch": branch,
                        "note": "PR already exists; commits pushed to existing branch",
                    },
                    "commits": commit_results,
                    "ticket_number": ticket_number,
                }

            return {
                "error": f"Failed to create PR: {error_msg}",
                "branch": fix_branch_name,
                "commits": commit_results,
            }

    def _apply_file_change(
        self,
        repo,
        branch: str,
        change: dict[str, Any],
        ticket_number: str,
    ) -> dict[str, Any]:
        """Apply a single file change to the repository.

        For modify operations, supports snippet-based replacement:
        if ``before_content`` is provided, fetches the existing file and
        replaces the matching section with ``content`` (after_snippet).
        Falls back to full-file replacement if no before_content or
        if the snippet isn't found in the file.

        Args:
            repo: PyGithub Repository object
            branch: Branch to commit to
            change: File change specification
            ticket_number: For commit message

        Returns:
            Commit result
        """
        file_path = change.get("path", "")
        content = change.get("content", "")
        before_content = change.get("before_content", "")
        change_type = change.get("change_type", "modify")
        description = change.get("description", "Update file")

        commit_message = f"fix({ticket_number}): {description}\n\nRelated to: {ticket_number}"

        try:
            if change_type == "create":
                result = repo.create_file(
                    path=file_path,
                    message=commit_message,
                    content=content,
                    branch=branch,
                )
                return {
                    "path": file_path,
                    "action": "created",
                    "sha": result["commit"].sha,
                }

            elif change_type == "delete":
                existing = repo.get_contents(file_path, ref=branch)
                result = repo.delete_file(
                    path=file_path,
                    message=commit_message,
                    sha=existing.sha,
                    branch=branch,
                )
                return {
                    "path": file_path,
                    "action": "deleted",
                    "sha": result["commit"].sha,
                }

            else:  # modify
                existing = repo.get_contents(file_path, ref=branch)
                existing_content = existing.decoded_content.decode("utf-8")

                # Snippet-based replacement: find before_content in file and
                # replace with content (after_snippet)
                if before_content and content:
                    # Normalise line endings for comparison
                    norm_existing = existing_content.replace("\r\n", "\n")
                    norm_before = before_content.strip().replace("\r\n", "\n")

                    if norm_before in norm_existing:
                        new_content = norm_existing.replace(norm_before, content.strip(), 1)
                        logger.info(
                            f"Snippet replacement in {file_path}: "
                            f"replaced {len(norm_before)} chars with {len(content.strip())} chars"
                        )
                    else:
                        # Try fuzzy match: strip leading whitespace from each line
                        import re
                        norm_before_stripped = re.sub(r"^[ \t]+", "", norm_before, flags=re.MULTILINE)
                        norm_existing_stripped = re.sub(r"^[ \t]+", "", norm_existing, flags=re.MULTILINE)
                        if norm_before_stripped in norm_existing_stripped:
                            # Find the position in the stripped version and map back
                            # Safer: just replace using the stripped comparison
                            new_content = norm_existing.replace("\r\n", "\n")
                            # Use line-by-line approach
                            before_lines = norm_before.strip().splitlines()
                            existing_lines = norm_existing.splitlines()
                            match_start = self._find_snippet_in_lines(before_lines, existing_lines)
                            if match_start >= 0:
                                after_lines = content.strip().splitlines()
                                new_lines = (
                                    existing_lines[:match_start]
                                    + after_lines
                                    + existing_lines[match_start + len(before_lines):]
                                )
                                new_content = "\n".join(new_lines)
                                if norm_existing.endswith("\n"):
                                    new_content += "\n"
                                logger.info(
                                    f"Fuzzy snippet replacement in {file_path} at line {match_start+1}"
                                )
                            else:
                                # Fuzzy line match failed — use LLM to apply the change
                                new_content = self._llm_apply_change(
                                    file_path, norm_existing, description, content
                                )
                        else:
                            # before_content completely mismatches — use LLM to apply
                            new_content = self._llm_apply_change(
                                file_path, norm_existing, description, content
                            )
                elif content:
                    # No before_content — full file replacement
                    new_content = content
                else:
                    return {
                        "path": file_path,
                        "action": "modify",
                        "error": "No content provided for modification",
                    }

                result = repo.update_file(
                    path=file_path,
                    message=commit_message,
                    content=new_content,
                    sha=existing.sha,
                    branch=branch,
                )
                return {
                    "path": file_path,
                    "action": "modified",
                    "sha": result["commit"].sha,
                }

        except GithubException as e:
            error_status = getattr(e, "status", 0)
            error_msg = e.data.get("message", str(e)) if hasattr(e, "data") else str(e)

            # If modify fails with 404 (file doesn't exist), fall back to create
            if change_type == "modify" and error_status == 404 and content:
                logger.warning(
                    f"File {file_path} not found for modify — falling back to create"
                )
                try:
                    result = repo.create_file(
                        path=file_path,
                        message=commit_message,
                        content=content,
                        branch=branch,
                    )
                    return {
                        "path": file_path,
                        "action": "created (fallback from modify)",
                        "sha": result["commit"].sha,
                    }
                except GithubException as e2:
                    logger.error(f"Fallback create also failed for {file_path}: {e2}")
                    return {
                        "path": file_path,
                        "action": change_type,
                        "error": f"Modify 404 + create failed: {e2.data.get('message', str(e2))}",
                    }

            logger.error(f"Failed to {change_type} {file_path}: {error_status} {error_msg}")
            return {
                "path": file_path,
                "action": change_type,
                "error": error_msg,
            }

    @staticmethod
    def _find_snippet_in_lines(
        snippet_lines: list[str], file_lines: list[str]
    ) -> int:
        """Find the starting line index where snippet_lines appear in file_lines.

        Comparison is done after stripping leading/trailing whitespace from each line.
        Returns -1 if not found.
        """
        if not snippet_lines:
            return -1
        stripped_snippet = [line.strip() for line in snippet_lines]
        stripped_file = [line.strip() for line in file_lines]
        first = stripped_snippet[0]
        slen = len(stripped_snippet)

        for i in range(len(stripped_file) - slen + 1):
            if stripped_file[i] == first:
                if stripped_file[i:i + slen] == stripped_snippet:
                    return i
        return -1

    def _llm_apply_change(
        self,
        file_path: str,
        existing_content: str,
        description: str,
        suggested_content: str,
    ) -> str:
        """Use LLM to apply a described change to the actual file content.

        When the before_content from the fix plan doesn't match the real file
        (because the LLM hallucinated it), this method sends the real file
        content + the change description to the LLM and gets back the
        properly modified file.
        """
        # Truncate large files to avoid exceeding context
        max_file_chars = 8000
        truncated = existing_content[:max_file_chars]
        if len(existing_content) > max_file_chars:
            truncated += "\n... (file truncated)"

        prompt = f"""You are a precise code editor. Below is the ACTUAL content of the file `{file_path}`.
Apply the following change to this file and return the COMPLETE modified file content.

CHANGE DESCRIPTION: {description}

SUGGESTED NEW CODE (use as guidance for what to add/modify):
```
{suggested_content[:3000]}
```

ACTUAL FILE CONTENT:
```
{truncated}
```

RULES:
- Return ONLY the complete modified file content. No explanation, no markdown fences.
- Preserve the existing code style, indentation, and structure.
- Apply the change described above in the most appropriate location.
- Do NOT remove existing functionality unless the description explicitly says to.
- If the change adds new functionality, insert it in the most logical location.
"""
        try:
            with httpx.Client(timeout=60) as client:
                response = client.post(
                    f"{settings.llm_api_url}/chat/completions",
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {settings.llm_api_key}",
                    },
                    json={
                        "model": settings.llm_model,
                        "messages": [
                            {
                                "role": "system",
                                "content": (
                                    "You are a code editor. Return ONLY the modified file content. "
                                    "No explanations, no fences, no commentary."
                                ),
                            },
                            {"role": "user", "content": prompt},
                        ],
                        "temperature": 0.1,
                        "max_tokens": 16384,
                    },
                )
                response.raise_for_status()
                data = response.json()
                llm_output = data["choices"][0]["message"]["content"].strip()

                # Strip markdown fences if LLM added them
                if llm_output.startswith("```"):
                    import re
                    llm_output = re.sub(r"^```\w*\s*\n?", "", llm_output)
                    llm_output = re.sub(r"\n?\s*```$", "", llm_output)

                logger.info(
                    f"LLM-applied change to {file_path}: "
                    f"{len(existing_content)} -> {len(llm_output)} chars"
                )
                return llm_output

        except Exception as e:
            logger.error(f"LLM apply change failed for {file_path}: {e}")
            # Last resort: append the suggested content
            logger.warning(f"Falling back to append for {file_path}")
            return existing_content + "\n\n" + suggested_content

    def _build_pr_description(
        self,
        ticket_number: str,
        fix_plan: dict[str, Any],
        commit_results: list[dict],
    ) -> str:
        """Build a PR description from fix plan and commit results."""
        summary = fix_plan.get("summary", fix_plan.get("pr_description", "Automated fix"))
        rollback = fix_plan.get("rollback_strategy", "Revert this PR")

        files_changed = []
        for r in commit_results:
            if not r.get("error"):
                files_changed.append(f"- `{r['path']}` ({r['action']})")

        return f"""## ITSM Incident Fix: {ticket_number}

### Summary
{summary}

### Changes
{chr(10).join(files_changed) if files_changed else "No successful changes"}

### Rollback Strategy
{rollback}

### Related
- ITSM Ticket: {ticket_number}
- Generated by: ITSM A2A Orchestrator Agent

---
*This PR was automatically generated by the ITSM Orchestrator Agent.*
"""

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
