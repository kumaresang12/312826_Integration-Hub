"""Workflow definition persistence via MemoryRepository (PostgreSQL)."""

from __future__ import annotations

import json
import logging
from typing import TYPE_CHECKING

from integration_hub.v2.memory.tools import handle_save_memory

from .types import WorkflowDefinition, deserialize, serialize

if TYPE_CHECKING:
    from integration_hub.v2.memory.repository import MemoryRepository

_log = logging.getLogger(__name__)

_ARTIFACT_KIND = "agent"


async def store_artifact(
    definition: WorkflowDefinition,
    repo: MemoryRepository,
) -> str | None:
    """Persist a workflow definition in enterprise memory.

    Upserts by title + kind + project scope (same as ``handle_save_memory``).

    Returns:
        The memory record ID on success, or ``None`` on failure.
    """
    content = json.dumps(serialize(definition))
    tags = ["journey_agent", "a2a"]
    project_id = definition.source_project

    try:
        await handle_save_memory(
            repo,
            title=definition.name,
            content=content,
            kind=_ARTIFACT_KIND,
            tags=tags,
            project_id=project_id,
        )
    except Exception as exc:
        _log.warning("Failed to store definition '%s': %s", definition.name, exc)
        return None

    record = await repo.find_by_title_kind_project(
        definition.name,
        _ARTIFACT_KIND,
        project_id,
    )
    if record is None:
        _log.warning("Saved definition '%s' but could not re-fetch row", definition.name)
        return None
    return str(record.id)


async def get_artifact(
    name: str,
    repo: MemoryRepository,
    project_id: str | None = None,
) -> WorkflowDefinition | None:
    """Retrieve a workflow definition from memory.

    Returns:
        The deserialized definition, or ``None`` if not found.
    """
    record = None
    if project_id:
        record = await repo.find_by_title_kind_project(name, _ARTIFACT_KIND, project_id)
    if record is None:
        record = await repo.find_by_title_and_kind(name, _ARTIFACT_KIND)
    if record is None:
        return None

    try:
        return deserialize(json.loads(record.content))
    except (json.JSONDecodeError, KeyError, TypeError) as exc:
        _log.warning("Failed to deserialize definition '%s': %s", name, exc)
        return None
