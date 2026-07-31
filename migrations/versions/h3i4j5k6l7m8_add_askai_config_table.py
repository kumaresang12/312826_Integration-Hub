"""add ask_ai column to ih_context_builder_configs and seed data

Revision ID: h3i4j5k6l7m8
Revises: 0004
Create Date: 2026-07-22

  * Adds ``ask_ai`` JSONB column to the existing
    ``ih_context_builder_configs`` table.
  * Seeds the column from the ``ask_ai`` section of
    ``config/context_builder_config.json`` (single common config for all envs).

No new tables are created.

Env vars used at migration time (optional overrides):
  CONTEXT_BUILDER_TENANT_ID  -- tenant row to seed (default: ihtenant1)
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "h3i4j5k6l7m8"
down_revision: Union[str, tuple, None] = "0004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _load_ask_ai_config() -> dict[str, Any]:
    """Read the ask_ai section from config/context_builder_config.json.

    Env var placeholders are stored as-is; expanded at read time by the app.
    """
    config_path = (
        Path(__file__).resolve().parents[2] / "config" / "context_builder_config.json"
    )
    if not config_path.exists():
        return {}
    data: dict[str, Any] = json.loads(config_path.read_text(encoding="utf-8"))
    return data.get("ask_ai", {})


def upgrade() -> None:
    op.add_column(
        "ih_context_builder_configs",
        sa.Column("ask_ai", postgresql.JSONB(), nullable=True),
    )

    ask_ai = _load_ask_ai_config()
    if not ask_ai:
        return

    tenant_id = os.environ.get("CONTEXT_BUILDER_TENANT_ID", "ihtenant1")
    bind = op.get_bind()
    bind.execute(
        sa.text(
            """
            UPDATE ih_context_builder_configs
            SET    ask_ai = CAST(:ask_ai AS jsonb)
            WHERE  tenant_id = :tenant_id
            """
        ),
        {"tenant_id": tenant_id, "ask_ai": json.dumps(ask_ai)},
    )


def downgrade() -> None:
    op.drop_column("ih_context_builder_configs", "ask_ai")
