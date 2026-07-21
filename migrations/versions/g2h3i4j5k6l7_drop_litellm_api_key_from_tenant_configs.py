"""drop litellm_api_key from ih_tenant_configs

API key is now sourced exclusively from the LITELLM_API_KEY environment
variable (injected via SSM at deploy time) rather than being stored
per-tenant in the database.

Revision ID: g2h3i4j5k6l7
Revises: c1d2e3f4a5b6
Create Date: 2026-07-15
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "g2h3i4j5k6l7"
down_revision: Union[str, None] = "c1d2e3f4a5b6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_column("ih_tenant_configs", "litellm_api_key")


def downgrade() -> None:
    op.add_column(
        "ih_tenant_configs",
        sa.Column("litellm_api_key", sa.String(255), nullable=True),
    )
