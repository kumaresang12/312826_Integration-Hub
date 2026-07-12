"""add genwizard context source

Revision ID: c1d2e3f4a5b6
Revises: e5a1b3c7d9f2
Create Date: 2026-07-12 00:00:00.000000

Upserts the ``genwizard`` ask-mode context source into
``ih_context_builder_sources`` for all tenants that already have a
context-builder config.  No schema changes required — the
``enterprise_memory`` column is JSONB and absorbs the new genwiz_* fields.

Env vars required at migration time:
  GENWIZ_SEARCH_URL  — full Genwizard ACN OpenAI search endpoint URL
  GENWIZ_AUTH_URL    — Genwizard auth token endpoint URL
  GENWIZ_INDEX       — Genwizard index / collection name (e.g. doc_test)
  APP_ENV            — environment name (dev01 | demo01 | demo02 | uat01 | ...)
"""
from __future__ import annotations

import json
import os
import re
import uuid
from pathlib import Path
from typing import Any, Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "c1d2e3f4a5b6"
down_revision: Union[str, None] = "e5a1b3c7d9f2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_GENWIZARD_SOURCE_NAME = "genwizard"


def _expand_env_placeholders(text: str) -> str:
    """Resolve ${VAR_NAME} placeholders; raise RuntimeError for missing vars."""

    def _resolve(match: re.Match) -> str:
        var = match.group(1)
        value = os.environ.get(var)
        if value is None:
            raise RuntimeError(
                f"Migration references env var ${{{var}}} but it is not set."
            )
        return value

    return re.sub(r"\$\{([^}]+)\}", _resolve, text)


def _seed_path() -> Path:
    app_env = os.environ.get("APP_ENV")
    if not app_env:
        raise RuntimeError(
            "APP_ENV environment variable is required to run this migration."
        )
    seed_file = (
        Path(__file__).resolve().parents[2]
        / "migrations"
        / "seed_data"
        / app_env
        / "context_builder_config.json"
    )
    if not seed_file.exists():
        raise RuntimeError(
            f"No seed data found for APP_ENV={app_env!r}. Expected: {seed_file}"
        )
    return seed_file


def _load_genwizard_source(seed_path: Path) -> dict[str, Any]:
    """Extract the genwizard source entry from the seed file."""
    raw = _expand_env_placeholders(seed_path.read_text(encoding="utf-8"))
    tenants: list[dict] = json.loads(raw)
    for tenant in tenants:
        for source in tenant.get("context_sources", []):
            if source.get("name") == _GENWIZARD_SOURCE_NAME:
                return {"tenant_id": tenant["tenant_id"], "source": source}
    raise RuntimeError(
        f"No '{_GENWIZARD_SOURCE_NAME}' source found in {seed_path}"
    )


def upgrade() -> None:
    bind = op.get_bind()

    entry = _load_genwizard_source(_seed_path())
    tenant_id: str = entry["tenant_id"]
    source: dict = entry["source"]

    bind.execute(
        sa.text(
            """
            INSERT INTO ih_context_builder_sources (
                id,
                tenant_id,
                name,
                enabled,
                priority,
                ask_mode,
                event_source,
                requires_synthesis,
                applicable_phases,
                enterprise_memory
            ) VALUES (
                :id,
                :tenant_id,
                :name,
                :enabled,
                :priority,
                :ask_mode,
                :event_source,
                :requires_synthesis,
                :applicable_phases,
                CAST(:enterprise_memory AS jsonb)
            )
            ON CONFLICT (tenant_id, name) DO UPDATE SET
                enabled            = EXCLUDED.enabled,
                priority           = EXCLUDED.priority,
                ask_mode           = EXCLUDED.ask_mode,
                event_source       = EXCLUDED.event_source,
                requires_synthesis = EXCLUDED.requires_synthesis,
                applicable_phases  = EXCLUDED.applicable_phases,
                enterprise_memory  = EXCLUDED.enterprise_memory
            """
        ),
        {
            "id": str(uuid.uuid4()),
            "tenant_id": tenant_id,
            "name": source["name"],
            "enabled": source.get("enabled", True),
            "priority": source.get("priority", 1),
            "ask_mode": source.get("askMode", source.get("ask_mode", False)),
            "event_source": source.get("eventSource", source.get("event_source")),
            "requires_synthesis": source.get("requires_synthesis", False),
            "applicable_phases": source.get("applicable_phases"),
            "enterprise_memory": json.dumps(source.get("enterprise_memory", {})),
        },
    )


def downgrade() -> None:
    bind = op.get_bind()

    # Load without env-var resolution so no secrets are required for rollback.
    app_env = os.environ.get("APP_ENV", "")
    seed_file = (
        Path(__file__).resolve().parents[2]
        / "migrations"
        / "seed_data"
        / app_env
        / "context_builder_config.json"
    )
    if not seed_file.exists():
        return

    tenants: list[dict] = json.loads(seed_file.read_text(encoding="utf-8"))
    tenant_ids = [t["tenant_id"] for t in tenants if t.get("tenant_id")]

    if tenant_ids:
        bind.execute(
            sa.text(
                "DELETE FROM ih_context_builder_sources "
                "WHERE name = :name AND tenant_id = ANY(:ids)"
            ),
            {"name": _GENWIZARD_SOURCE_NAME, "ids": tenant_ids},
        )
