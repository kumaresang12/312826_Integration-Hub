"""Fix Planner handler - generates fix plans using LLM analysis."""

import logging
from typing import Any

import httpx

from app.config import settings

logger = logging.getLogger(__name__)


class FixPlanner:
    """Generates detailed fix plans by synthesizing ticket analysis and code context."""

    def __init__(self):
        self.llm_url = settings.llm_api_url.rstrip("/")
        self.llm_key = settings.llm_api_key
        self.model = settings.llm_model

    async def identify_fix_patterns(
        self,
        ticket_details: dict[str, Any],
        similar_tickets: dict[str, Any],
    ) -> dict[str, Any]:
        """Identify fix patterns from similar ticket resolutions.

        Args:
            ticket_details: Current ticket details (from ServiceNow)
            similar_tickets: Results from Enterprise Memory search

        Returns:
            Fix pattern analysis with recommended approaches
        """
        logger.info("Identifying fix patterns from similar tickets")

        # Build context from similar tickets
        resolution_context = self._build_resolution_context(similar_tickets)

        prompt = f"""Analyze the following ITSM incident and similar past resolutions to identify fix patterns.

## Current Incident
{self._format_ticket(ticket_details)}

## Similar Past Resolutions
{resolution_context}

## Task
1. Identify the most likely root cause based on similar tickets
2. List the fix patterns that were successful in similar cases
3. Recommend the best fix approach for this incident
4. Identify potential risks or side effects

Return a structured analysis with:
- root_cause: Most likely root cause
- fix_patterns: List of applicable fix patterns from similar tickets
- recommended_approach: The best fix strategy
- affected_areas: Code areas likely affected
- risks: Potential risks of the fix
"""

        llm_response = await self._call_llm(prompt)

        return {
            "analysis": llm_response,
            "source_ticket": ticket_details.get("number", ""),
            "similar_tickets_used": similar_tickets.get("total_results", 0),
            "confidence": self._calculate_confidence(similar_tickets),
        }

    async def generate_fix_plan(
        self,
        ticket_details: dict[str, Any],
        fix_patterns: dict[str, Any],
        code_analysis: dict[str, Any],
        repo_url: str,
        branch: str,
    ) -> dict[str, Any]:
        """Generate a detailed fix plan with specific file changes.

        Args:
            ticket_details: Current ticket details
            fix_patterns: Identified fix patterns
            code_analysis: Repository code analysis results
            repo_url: Target repository URL
            branch: Target branch

        Returns:
            Detailed fix plan with file-level changes
        """
        logger.info("Generating detailed fix plan")

        prompt = f"""Generate a detailed code fix plan for the following ITSM incident.

## Incident
{self._format_ticket(ticket_details)}

## Fix Analysis
{fix_patterns.get('analysis', 'No analysis available')}

## Repository Information
- Repository: {repo_url}
- Branch: {branch}
- Languages: {code_analysis.get('languages', {})}

## Relevant Files Found
{self._format_relevant_files(code_analysis.get('relevant_files', []))}

## Task
Generate a precise fix plan that includes:
1. List of files to modify (with full paths)
2. For each file: specific changes to make (describe what to add/remove/modify)
3. New files to create (if any)
4. Test changes needed
5. Rollback strategy (how to revert if fix fails)
6. Commit message format

Return the plan as structured JSON with:
- summary: Brief description of the fix
- files_to_modify: [{{path, change_type, description, before_snippet, after_snippet}}]
- files_to_create: [{{path, description, content_summary}}]
- test_changes: [{{path, description}}]
- rollback_strategy: How to revert
- commit_message: Suggested commit message
- pr_title: Suggested PR title
- pr_description: Suggested PR description
- estimated_risk: low/medium/high
"""

        llm_response = await self._call_llm(prompt)

        return {
            "plan": llm_response,
            "repository": repo_url,
            "branch": branch,
            "ticket_number": ticket_details.get("number", ""),
            "requires_approval": True,
        }

    async def _call_llm(self, prompt: str) -> str:
        """Call the LLM API for analysis.

        Args:
            prompt: The prompt to send to the LLM

        Returns:
            LLM response text
        """
        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                response = await client.post(
                    f"{self.llm_url}/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.llm_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": self.model,
                        "messages": [
                            {
                                "role": "system",
                                "content": "You are an expert software engineer specializing in incident resolution and code fixes. Provide precise, actionable analysis.",
                            },
                            {"role": "user", "content": prompt},
                        ],
                        "temperature": 0.3,
                        "max_tokens": 16384,
                    },
                )
                response.raise_for_status()
                data = response.json()
                return data["choices"][0]["message"]["content"]
        except Exception as e:
            logger.error(f"LLM call failed: {e}")
            return f"LLM analysis unavailable: {str(e)}"

    def _format_ticket(self, ticket: dict[str, Any]) -> str:
        """Format ticket details for LLM prompt."""
        return (
            f"- Number: {ticket.get('number', 'N/A')}\n"
            f"- Short Description: {ticket.get('short_description', 'N/A')}\n"
            f"- Description: {ticket.get('description', 'N/A')}\n"
            f"- Priority: {ticket.get('priority', 'N/A')}\n"
            f"- Category: {ticket.get('category', 'N/A')}\n"
            f"- State: {ticket.get('state', 'N/A')}\n"
            f"- Assignment Group: {ticket.get('assignment_group', 'N/A')}\n"
        )

    def _format_relevant_files(self, files: list[dict]) -> str:
        """Format relevant files list for prompt."""
        if not files:
            return "No specific files identified yet"
        lines = []
        for f in files[:15]:
            lines.append(f"- {f.get('file_path', f.get('path', 'unknown'))}")
        return "\n".join(lines)

    def _build_resolution_context(self, similar_tickets: dict[str, Any]) -> str:
        """Build resolution context from similar ticket results."""
        tickets = similar_tickets.get("similar_tickets", [])
        if not tickets:
            return "No similar tickets found."

        lines = []
        for t in tickets[:5]:
            lines.append(
                f"### Ticket: {t.get('ticket_id', 'N/A')} (Score: {t.get('similarity_score', 0):.2f})\n"
                f"Summary: {t.get('summary', 'N/A')[:300]}\n"
                f"Resolution: {t.get('resolution', 'N/A')[:300]}\n"
                f"Fix Type: {t.get('fix_type', 'N/A')}\n"
            )
        return "\n".join(lines)

    def _calculate_confidence(self, similar_tickets: dict[str, Any]) -> str:
        """Calculate confidence level based on similar ticket quality."""
        tickets = similar_tickets.get("similar_tickets", [])
        if not tickets:
            return "low"
        top_score = tickets[0].get("similarity_score", 0)
        if top_score > 0.85:
            return "high"
        elif top_score > 0.65:
            return "medium"
        return "low"
