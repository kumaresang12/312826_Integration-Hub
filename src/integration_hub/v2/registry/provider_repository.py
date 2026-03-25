"""CRUD operations for the ``providers`` table."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    import asyncpg


async def upsert_provider(
    pool: asyncpg.Pool,
    *,
    name: str,
    mcp_url: str | None = None,
    skills: list[dict[str, Any]] | None = None,
    notifications: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Insert or update a provider registration."""
    skills_json = json.dumps(skills or [])
    notifications_json = json.dumps(notifications or {})

    row = await pool.fetchrow(
        """
        INSERT INTO providers (name, mcp_url, skills, notifications)
        VALUES ($1, $2, $3::jsonb, $4::jsonb)
        ON CONFLICT (name) DO UPDATE SET
            mcp_url       = EXCLUDED.mcp_url,
            skills        = EXCLUDED.skills,
            notifications = EXCLUDED.notifications,
            updated_at    = now()
        RETURNING name, mcp_url, skills, notifications, registered_at, updated_at
        """,
        name,
        mcp_url,
        skills_json,
        notifications_json,
    )
    return dict(row)  # type: ignore[arg-type]


async def get_provider(pool: asyncpg.Pool, name: str) -> dict[str, Any] | None:
    """Fetch a single provider by name."""
    row = await pool.fetchrow("SELECT * FROM providers WHERE name = $1", name)
    return dict(row) if row else None


async def list_providers(pool: asyncpg.Pool) -> list[dict[str, Any]]:
    """Return all registered providers, ordered by name."""
    rows = await pool.fetch("SELECT * FROM providers ORDER BY name")
    return [dict(r) for r in rows]


async def delete_provider(pool: asyncpg.Pool, name: str) -> bool:
    """Delete a provider by name."""
    result = await pool.execute("DELETE FROM providers WHERE name = $1", name)
    return result == "DELETE 1"
