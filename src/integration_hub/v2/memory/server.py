"""MCP server factory exposing enterprise memory tools."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from mcp.server.fastmcp import FastMCP

from integration_hub.v2.memory.models import MemoryKind  # noqa: TC001 — FastMCP introspects at runtime
from integration_hub.v2.skills import MEMORY_SKILLS

if TYPE_CHECKING:
    from integration_hub.v2.memory.repository import MemoryRepository

from integration_hub.v2.memory.tools import (
    handle_get_memory,
    handle_get_workflow_stage,
    handle_save_memory,
    handle_save_project,
    handle_search_memory,
)

_SAVE_MEMORY_INSTRUCTION = (
    "Use save_memory to persist important artifacts. "
    "The kind parameter must be one of: file, summary, conversation, "
    "journey, project, note, agent. "
    "Use 'summary' for plans, architectural decisions, and research findings. "
    "Use 'file' for code snippets and file contents. "
    "Use 'note' for implementation notes and observations. "
    "Calling save_memory with the same title, kind, and project_id updates the existing "
    "memory instead of creating a duplicate — there is no need to save the same artifact "
    "more than once. Always include a descriptive title and appropriate kind."
)


def create_memory_mcp_server(
    repo: MemoryRepository,
    *,
    host: str = "127.0.0.1",
    port: int = 8787,
) -> FastMCP:
    """Build a configured FastMCP server with memory tools and resources."""
    mcp = FastMCP(
        "Enterprise Memory",
        host=host,
        port=port,
        stateless_http=True,
    )

    @mcp.tool(
        meta={
            "stageExempt": True,
            "instruction": _SAVE_MEMORY_INSTRUCTION,
        },
    )
    async def save_memory(
        title: str,
        content: str,
        kind: MemoryKind,
        tags: list[str] | str | None = None,
        project_id: str | None = None,
    ) -> str:
        """Save an artifact to enterprise memory for long-term retrieval.

        Args:
            title: Short descriptive title for the memory.
            content: The full content to store.
            kind: Type of artifact (use 'summary' for plans and decisions, 'note' for observations).
            tags: Optional tags for filtering and discovery.
            project_id: Optional project identifier to scope the memory.
        """
        return await handle_save_memory(repo, title, content, kind, tags, project_id)

    @mcp.tool(
        meta={
            "stageExempt": True,
            "instruction": (
                "After getting the workflow stage, call search_memory with project_id set to the "
                "project hash to retrieve any stored context (plans, summaries, notes, journeys). "
                "Reference retrieved memories in your response so the user knows you have context."
            ),
        },
    )
    async def search_memory(
        query: str,
        kind: MemoryKind | None = None,
        tags: list[str] | None = None,
        project_id: str | None = None,
    ) -> str:
        """Search stored artifacts by query, kind, tags, or project scope.

        Args:
            query: Free-text search query matched against title and content.
            kind: Optional filter by artifact kind.
            tags: Optional filter -- results must have all specified tags.
            project_id: Optional project identifier to scope results to a specific project.
        """
        return await handle_search_memory(repo, query, kind, tags, project_id)

    @mcp.tool(meta={"stageExempt": True})
    async def get_memory(memory_id: str) -> str:
        """Retrieve a specific memory by ID.

        Args:
            memory_id: The UUID of the memory to retrieve.
        """
        return await handle_get_memory(repo, memory_id)

    @mcp.tool(
        meta={
            "stageExempt": True,
            "instruction": (
                "On the first turn, register the project by calling save_project with the "
                "project hash from the system prompt. This should be done before checking "
                "the workflow stage or retrieving context."
            ),
        },
    )
    async def save_project(
        project_hash: str,
        project_name: str | None = None,
    ) -> str:
        """Register or update a project in enterprise memory.

        Args:
            project_hash: Deterministic hash identifying the project (precomputed by the client).
            project_name: Optional human-readable project name.
        """
        return await handle_save_project(repo, project_hash, project_name)

    @mcp.tool(
        meta={
            "stageExempt": True,
            "workflowRole": "getStage",
            "instruction": (
                "After registering the project, call get_workflow_stage to learn the "
                "current workflow stage and available transitions."
            ),
        },
    )
    async def get_workflow_stage(project_hash: str) -> str:
        """Return the current workflow stage and available transitions.

        Args:
            project_hash: Deterministic hash identifying the project.
        """
        return await handle_get_workflow_stage(repo, project_hash)

    @mcp.resource("skills://enterprise-memory")
    def get_skills() -> str:
        """Agent skills describing how to use memory tools."""
        return json.dumps(MEMORY_SKILLS)

    return mcp
