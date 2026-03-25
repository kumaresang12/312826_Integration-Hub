"""CRUD operations for memory records and project state against PostgreSQL."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any
from uuid import UUID

from integration_hub.v2.memory.models import MemoryRecord, ProjectState

if TYPE_CHECKING:
    from collections.abc import Mapping

    from integration_hub.v2.db import DatabasePool

DEFAULT_SEARCH_LIMIT = 20


class MemoryRepository:
    """Data-access layer backed by a ``DatabasePool``."""

    def __init__(self, db: DatabasePool) -> None:
        self._db = db

    async def save(
        self,
        *,
        title: str,
        content: str,
        kind: str,
        tags: list[str],
        project_id: str | None = None,
    ) -> MemoryRecord:
        """Insert a new memory record and return it."""
        row = await self._db.pool.fetchrow(
            """
            INSERT INTO memories (title, content, kind, tags, project_id)
            VALUES ($1, $2, $3, $4, $5)
            RETURNING id, title, content, kind, tags, project_id, created_at, updated_at
            """,
            title,
            content,
            kind,
            tags,
            project_id,
        )
        if row is None:
            msg = "INSERT INTO memories did not return a row"
            raise RuntimeError(msg)
        return _row_to_record(row)

    async def get_by_id(self, memory_id: str) -> MemoryRecord | None:
        """Fetch a single memory by ID."""
        try:
            uid = UUID(memory_id)
        except ValueError:
            return None
        row = await self._db.pool.fetchrow(
            """
            SELECT id, title, content, kind, tags, project_id, created_at, updated_at
            FROM memories WHERE id = $1
            """,
            uid,
        )
        return _row_to_record(row) if row else None

    async def search(
        self,
        *,
        query: str,
        kind: str | None = None,
        tags: list[str] | None = None,
        project_id: str | None = None,
        limit: int = DEFAULT_SEARCH_LIMIT,
    ) -> list[MemoryRecord]:
        """Search memories using full-text search with optional filters."""
        effective_limit = max(1, limit)
        conditions: list[str] = []
        params: list[object] = []
        idx = 1

        if query.strip():
            conditions.append(
                f"to_tsvector('english', title || ' ' || content) @@ plainto_tsquery('english', ${idx})"
            )
            params.append(query.strip())
            idx += 1

        if kind:
            conditions.append(f"kind = ${idx}")
            params.append(kind)
            idx += 1

        if tags:
            conditions.append(f"tags @> ${idx}")
            params.append(tags)
            idx += 1

        if project_id:
            conditions.append(f"project_id = ${idx}")
            params.append(project_id)
            idx += 1

        where = f"WHERE {' AND '.join(conditions)}" if conditions else ""

        params.append(effective_limit)
        sql = f"""
            SELECT id, title, content, kind, tags, project_id, created_at, updated_at
            FROM memories
            {where}
            ORDER BY created_at DESC
            LIMIT ${idx}
        """  # noqa: S608

        rows = await self._db.pool.fetch(sql, *params)
        return [_row_to_record(row) for row in rows]

    async def find_by_title_and_kind(
        self,
        title: str,
        kind: str,
    ) -> MemoryRecord | None:
        """Look up a memory by title and kind only, ignoring project scope."""
        row = await self._db.pool.fetchrow(
            """
            SELECT id, title, content, kind, tags, project_id, created_at, updated_at
            FROM memories
            WHERE title = $1 AND kind = $2
            ORDER BY updated_at DESC
            LIMIT 1
            """,
            title,
            kind,
        )
        return _row_to_record(row) if row else None

    async def find_by_title_kind_project(
        self,
        title: str,
        kind: str,
        project_id: str | None = None,
    ) -> MemoryRecord | None:
        """Look up an existing memory by title, kind, and project scope."""
        if project_id:
            row = await self._db.pool.fetchrow(
                """
                SELECT id, title, content, kind, tags, project_id, created_at, updated_at
                FROM memories
                WHERE title = $1 AND kind = $2 AND project_id = $3
                """,
                title,
                kind,
                project_id,
            )
        else:
            row = await self._db.pool.fetchrow(
                """
                SELECT id, title, content, kind, tags, project_id, created_at, updated_at
                FROM memories
                WHERE title = $1 AND kind = $2 AND project_id IS NULL
                """,
                title,
                kind,
            )
        return _row_to_record(row) if row else None

    async def update(
        self,
        memory_id: UUID,
        *,
        content: str,
        tags: list[str],
    ) -> MemoryRecord:
        """Update an existing memory's content and tags."""
        row = await self._db.pool.fetchrow(
            """
            UPDATE memories
            SET content = $1, tags = $2, updated_at = now()
            WHERE id = $3
            RETURNING id, title, content, kind, tags, project_id, created_at, updated_at
            """,
            content,
            tags,
            memory_id,
        )
        if row is None:
            msg = f"UPDATE memories did not return a row for id {memory_id}"
            raise RuntimeError(msg)
        return _row_to_record(row)

    async def upsert_project_state(
        self,
        *,
        project_hash: str,
        workflow_stage: str = "THINKING",
        project_name: str | None = None,
    ) -> ProjectState:
        """Insert or update a project state record."""
        row = await self._db.pool.fetchrow(
            """
            INSERT INTO project_states (project_hash, workflow_stage, project_name)
            VALUES ($1, $2, $3)
            ON CONFLICT (project_hash) DO UPDATE
                SET workflow_stage = EXCLUDED.workflow_stage,
                    project_name = COALESCE(EXCLUDED.project_name, project_states.project_name),
                    updated_at = now()
            RETURNING project_hash, workflow_stage, project_name, created_at, updated_at
            """,
            project_hash,
            workflow_stage,
            project_name,
        )
        if row is None:
            msg = "UPSERT INTO project_states did not return a row"
            raise RuntimeError(msg)
        return _row_to_project_state(row)

    async def get_project_state(self, project_hash: str) -> ProjectState | None:
        """Fetch a project state by hash."""
        row = await self._db.pool.fetchrow(
            """
            SELECT project_hash, workflow_stage, project_name, created_at, updated_at
            FROM project_states WHERE project_hash = $1
            """,
            project_hash,
        )
        return _row_to_project_state(row) if row else None


def _row_to_record(row: Mapping[str, Any]) -> MemoryRecord:
    raw_tags = row["tags"]
    return MemoryRecord(
        id=row["id"],
        title=row["title"],
        content=row["content"],
        kind=row["kind"],
        tags=list(raw_tags) if raw_tags else [],
        project_id=row["project_id"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


def _row_to_project_state(row: Mapping[str, Any]) -> ProjectState:
    return ProjectState(
        project_hash=row["project_hash"],
        workflow_stage=row["workflow_stage"],
        project_name=row["project_name"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )
