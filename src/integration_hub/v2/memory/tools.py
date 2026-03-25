"""Tool handler functions for enterprise memory.

Pure async functions that implement tool logic. Registered on the FastMCP
server in ``server.py`` but independently testable.
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from integration_hub.v2.memory.models import ALL_MEMORY_KINDS

if TYPE_CHECKING:
    from integration_hub.v2.memory.repository import MemoryRepository

SEARCH_PREVIEW_MAX_CHARS = 200

DEFAULT_WORKFLOW_STAGE = "THINKING"


def _invalid_kind_message(kind: str) -> str:
    return f"Error: kind must be one of {ALL_MEMORY_KINDS}, got '{kind}'"


async def handle_save_memory(
    repo: MemoryRepository,
    title: str,
    content: str,
    kind: str,
    tags: list[str] | str | None = None,
    project_id: str | None = None,
) -> str:
    """Save or update an artifact in enterprise memory (upsert by title+kind+project)."""
    if kind not in ALL_MEMORY_KINDS:
        return _invalid_kind_message(kind)

    if isinstance(tags, str):
        tags = [t.strip() for t in tags.split(",") if t.strip()]
    effective_tags = tags or []

    existing = await repo.find_by_title_kind_project(title, kind, project_id)
    if existing:
        record = await repo.update(existing.id, content=content, tags=effective_tags)
        return f"Memory updated (ID {record.id}). Title: {title}, Kind: {kind}"

    record = await repo.save(
        title=title,
        content=content,
        kind=kind,
        tags=effective_tags,
        project_id=project_id,
    )
    return f"Memory saved with ID {record.id}. Title: {title}, Kind: {kind}"


async def handle_search_memory(
    repo: MemoryRepository,
    query: str,
    kind: str | None = None,
    tags: list[str] | None = None,
    project_id: str | None = None,
) -> str:
    """Search stored artifacts by query, kind, tags, or project."""
    if kind and kind not in ALL_MEMORY_KINDS:
        return _invalid_kind_message(kind)

    results = await repo.search(query=query, kind=kind, tags=tags, project_id=project_id)

    if not results:
        return "No memories found matching the search criteria."

    lines: list[str] = [f"Found {len(results)} memory(ies):\n"]
    for r in results:
        tag_str = f" [{', '.join(r.tags)}]" if r.tags else ""
        lines.append(f"- [{r.id}] ({r.kind}) {r.title}{tag_str}")
        preview = r.content[:SEARCH_PREVIEW_MAX_CHARS].replace("\n", " ")
        if len(r.content) > SEARCH_PREVIEW_MAX_CHARS:
            preview += "..."
        lines.append(f"  {preview}\n")

    return "\n".join(lines)


async def handle_get_memory(
    repo: MemoryRepository,
    memory_id: str,
) -> str:
    """Retrieve a specific memory by ID."""
    record = await repo.get_by_id(memory_id)

    if record is None:
        return f"Error: no memory found with ID '{memory_id}'"

    tag_str = f"Tags: {', '.join(record.tags)}" if record.tags else "Tags: none"
    project_str = f"Project: {record.project_id}" if record.project_id else "Project: none"

    return (
        f"ID: {record.id}\n"
        f"Title: {record.title}\n"
        f"Kind: {record.kind}\n"
        f"{tag_str}\n"
        f"{project_str}\n"
        f"Created: {record.created_at.isoformat()}\n"
        f"Updated: {record.updated_at.isoformat()}\n\n"
        f"{record.content}"
    )


_PROJECT_NOT_FOUND = "Error: no project found with hash '{}'. Call save_project first."


async def handle_save_project(
    repo: MemoryRepository,
    project_hash: str,
    project_name: str | None = None,
) -> str:
    """Register or update a project in memory."""
    existing = await repo.get_project_state(project_hash)
    stage = existing.workflow_stage if existing else DEFAULT_WORKFLOW_STAGE
    state = await repo.upsert_project_state(
        project_hash=project_hash,
        workflow_stage=stage,
        project_name=project_name,
    )
    verb = "updated" if existing else "registered"
    name_str = f" ({state.project_name})" if state.project_name else ""
    return f"Project {verb}{name_str}. Hash: {state.project_hash}, Stage: {state.workflow_stage}"


async def handle_get_workflow_stage(
    repo: MemoryRepository,
    project_hash: str,
) -> str:
    """Return the current workflow stage for a project."""
    state = await repo.get_project_state(project_hash)
    if state is None:
        return _PROJECT_NOT_FOUND.format(project_hash)

    return json.dumps({"workflow_stage": state.workflow_stage})
