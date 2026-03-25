"""Unified async PostgreSQL connection pool and schema initialization.

Combines DDL previously spread across asset-marketplace (``providers``,
``workflow_stages``) and enterprise-memory (``memories``, ``project_states``)
into a single idempotent bootstrap.
"""

from __future__ import annotations

import logging

import asyncpg

_log = logging.getLogger(__name__)

_SCHEMA_SQL = """\
CREATE TABLE IF NOT EXISTS providers (
    name          TEXT PRIMARY KEY,
    mcp_url       TEXT,
    skills        JSONB NOT NULL DEFAULT '[]'::jsonb,
    notifications JSONB NOT NULL DEFAULT '{}'::jsonb,
    registered_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS workflow_stages (
    id     INTEGER PRIMARY KEY DEFAULT 1 CHECK (id = 1),
    stages JSONB NOT NULL DEFAULT '[]'::jsonb
);

CREATE TABLE IF NOT EXISTS memories (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    kind TEXT NOT NULL,
    tags TEXT[] DEFAULT '{}',
    project_id TEXT,
    created_at TIMESTAMPTZ DEFAULT now(),
    updated_at TIMESTAMPTZ DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_memories_kind ON memories (kind);
CREATE INDEX IF NOT EXISTS idx_memories_project ON memories (project_id);
CREATE INDEX IF NOT EXISTS idx_memories_tags ON memories USING GIN (tags);
CREATE INDEX IF NOT EXISTS idx_memories_search
    ON memories USING GIN (to_tsvector('english', title || ' ' || content));

CREATE TABLE IF NOT EXISTS project_states (
    project_hash TEXT PRIMARY KEY,
    workflow_stage TEXT NOT NULL DEFAULT 'THINKING',
    project_name TEXT,
    created_at TIMESTAMPTZ DEFAULT now(),
    updated_at TIMESTAMPTZ DEFAULT now()
);
"""


class DatabasePool:
    """Injectable async connection pool wrapper.

    Create an instance early (before lifespan), call ``init`` during startup,
    and ``close`` during shutdown.
    """

    def __init__(self) -> None:
        self._pool: asyncpg.Pool | None = None

    async def init(self, database_url: str) -> None:
        """Create the connection pool and run idempotent DDL."""
        self._pool = await asyncpg.create_pool(database_url, min_size=1, max_size=5)
        async with self._pool.acquire() as conn:
            await conn.execute(_SCHEMA_SQL)
        _log.info("Database pool initialized and schema ensured")

    async def close(self) -> None:
        """Close the connection pool."""
        if self._pool is not None:
            await self._pool.close()
            self._pool = None
            _log.info("Database pool closed")

    @property
    def pool(self) -> asyncpg.Pool:
        """Return the active connection pool.

        Raises:
            RuntimeError: If ``init`` has not been called yet.
        """
        if self._pool is None:
            msg = "Database pool not initialized -- call init() first"
            raise RuntimeError(msg)
        return self._pool
