"""Policy template persistence (Postgres, dedicated schema)."""
from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Any, Optional

import asyncpg

from .config import settings
from .models import PolicyCreateRequest, PolicyPatchRequest, PolicyTemplateSummary, Stage
from .action_map import sync_enforcement

logger = logging.getLogger(__name__)

_pool: asyncpg.Pool | None = None
_TABLE: str = '"policy".policy_templates'

_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS {schema}.policy_templates (
    policy_id        TEXT NOT NULL,
    tenant_id        TEXT NOT NULL DEFAULT '*',
    stage            TEXT NOT NULL,
    name             TEXT NOT NULL,
    description      TEXT NOT NULL DEFAULT '',
    version          TEXT NOT NULL DEFAULT '1.0.0',
    severity_default TEXT NOT NULL DEFAULT 'medium',
    enforcement      JSONB NOT NULL DEFAULT '{{"on_violation": "alert"}}'::jsonb,
    rule_type        TEXT NOT NULL,
    parameters       JSONB NOT NULL DEFAULT '{{}}'::jsonb,
    enabled          BOOLEAN NOT NULL DEFAULT true,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (policy_id, tenant_id)
);
CREATE INDEX IF NOT EXISTS policy_templates_tenant_stage_idx
    ON {schema}.policy_templates (tenant_id, stage) WHERE enabled = true;

ALTER TABLE {schema}.policy_templates ADD COLUMN IF NOT EXISTS signal_class TEXT NOT NULL DEFAULT 'raw';
ALTER TABLE {schema}.policy_templates ADD COLUMN IF NOT EXISTS policy_type TEXT NOT NULL DEFAULT 'Security';
ALTER TABLE {schema}.policy_templates ADD COLUMN IF NOT EXISTS action TEXT NOT NULL DEFAULT 'alert';
ALTER TABLE {schema}.policy_templates ADD COLUMN IF NOT EXISTS lifecycle TEXT NOT NULL DEFAULT 'active';

-- Unified definitions: policy vs alert category + approval lifecycle (alerts start pending).
ALTER TABLE {schema}.policy_templates ADD COLUMN IF NOT EXISTS category TEXT NOT NULL DEFAULT 'policy';
ALTER TABLE {schema}.policy_templates ADD COLUMN IF NOT EXISTS approval_status TEXT NOT NULL DEFAULT 'approved';
ALTER TABLE {schema}.policy_templates ADD COLUMN IF NOT EXISTS approved_by TEXT;
ALTER TABLE {schema}.policy_templates ADD COLUMN IF NOT EXISTS approved_at TIMESTAMPTZ;
CREATE INDEX IF NOT EXISTS policy_templates_category_idx
    ON {schema}.policy_templates (tenant_id, category) WHERE enabled = true;
"""


def _utc_iso(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).isoformat(timespec="seconds")


def _parse_iso(value: str | None) -> datetime | None:
    if not value:
        return None
    if isinstance(value, datetime):
        return value
    try:
        return datetime.fromisoformat(value)
    except (TypeError, ValueError):
        return None


def _row_to_summary(row: asyncpg.Record) -> PolicyTemplateSummary:
    enforcement = row["enforcement"]
    if isinstance(enforcement, str):
        enforcement = json.loads(enforcement)
    parameters = row["parameters"]
    if isinstance(parameters, str):
        parameters = json.loads(parameters)
    return PolicyTemplateSummary(
        policy_id=row["policy_id"],
        tenant_id=row["tenant_id"],
        stage=row["stage"],
        name=row["name"],
        description=row["description"] or "",
        version=row["version"] or "1.0.0",
        severity_default=row["severity_default"] or "medium",
        enforcement=enforcement,
        rule_type=row["rule_type"],
        parameters=parameters or {},
        enabled=bool(row["enabled"]),
        signal_class=row.get("signal_class") or "raw",
        policy_type=row.get("policy_type") or "Security",
        action=row.get("action") or "alert",
        lifecycle=row.get("lifecycle") or "active",
        category=row.get("category") or "policy",
        approval_status=row.get("approval_status") or "approved",
        approved_by=row.get("approved_by"),
        approved_at=_utc_iso(row.get("approved_at")),
    )


async def init_store() -> None:
    global _pool, _TABLE
    schema = settings.db_schema
    _TABLE = f'"{schema}".policy_templates'
    logger.info("connecting policy store schema=%s", schema)
    _pool = await asyncpg.create_pool(
        dsn=settings.db_dsn,
        min_size=1,
        max_size=settings.db_pool_max,
        command_timeout=settings.db_command_timeout,
    )
    async with _pool.acquire() as conn:
        await conn.execute(f'CREATE SCHEMA IF NOT EXISTS "{schema}"')
        await conn.execute(_SCHEMA_SQL.format(schema=f'"{schema}"'))
    logger.info("policy store ready (%s)", _TABLE)


async def shutdown_store() -> None:
    global _pool
    if _pool is not None:
        await _pool.close()
        _pool = None


def _pool_required() -> asyncpg.Pool:
    if _pool is None:
        raise RuntimeError("policy store not initialised")
    return _pool


async def list_policies(
    *,
    tenant_id: str,
    stage: Optional[Stage] = None,
    admin: bool = False,
    category: Optional[str] = None,
) -> list[PolicyTemplateSummary]:
    """Return templates for tenant plus platform defaults (*).

    Default (EM attach picker): all enabled templates (any lifecycle).
    Admin UI: ``admin=true`` returns disabled templates too.
    ``category`` filters to 'policy' or 'alert' definitions when provided.
    Tenant-specific rows win over platform defaults when policy_id collides.
    """
    pool = _pool_required()
    sql = f"""
        SELECT * FROM {_TABLE}
        WHERE tenant_id IN ($1, '*')
    """
    params: list[Any] = [tenant_id]
    if not admin:
        sql += " AND enabled = true"
    if stage:
        sql += f" AND stage = ${len(params) + 1}"
        params.append(stage)
    if category:
        sql += f" AND category = ${len(params) + 1}"
        params.append(category)
    sql += " ORDER BY tenant_id DESC, stage, policy_id"
    async with pool.acquire() as conn:
        rows = await conn.fetch(sql, *params)
    by_id: dict[str, PolicyTemplateSummary] = {}
    for row in rows:
        summary = _row_to_summary(row)
        if summary.policy_id not in by_id or summary.tenant_id != "*":
            by_id[summary.policy_id] = summary
    return sorted(by_id.values(), key=lambda p: (p.stage, p.policy_id))


async def get_policy_any(
    policy_id: str,
    *,
    tenant_id: str = "em_tenant_1",
) -> PolicyTemplateSummary | None:
    """Fetch a template regardless of enabled/lifecycle (admin)."""
    pool = _pool_required()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            f"""
            SELECT * FROM {_TABLE}
            WHERE policy_id = $1 AND tenant_id IN ($2, '*')
            ORDER BY CASE WHEN tenant_id = $2 THEN 0 ELSE 1 END
            LIMIT 1
            """,
            policy_id,
            tenant_id,
        )
    return _row_to_summary(row) if row else None


async def get_policy(policy_id: str, *, tenant_id: str = "*") -> PolicyTemplateSummary | None:
    pool = _pool_required()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            f"""
            SELECT * FROM {_TABLE}
            WHERE policy_id = $1 AND tenant_id IN ($2, '*') AND enabled = true
            ORDER BY CASE WHEN tenant_id = $2 THEN 0 ELSE 1 END
            LIMIT 1
            """,
            policy_id,
            tenant_id,
        )
    return _row_to_summary(row) if row else None


async def get_policies_by_ids(
    policy_ids: list[str],
    *,
    tenant_id: str,
) -> list[PolicyTemplateSummary]:
    if not policy_ids:
        return []
    out: list[PolicyTemplateSummary] = []
    for pid in policy_ids:
        tpl = await get_policy_any(pid, tenant_id=tenant_id)
        if tpl and tpl.enabled:
            out.append(tpl)
    return out


async def upsert_policy(payload: PolicyCreateRequest) -> PolicyTemplateSummary:
    payload.enforcement = sync_enforcement(payload.action, payload.enforcement)
    pool = _pool_required()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            f"""
            INSERT INTO {_TABLE} (
                policy_id, tenant_id, stage, name, description, version,
                severity_default, enforcement, rule_type, parameters, enabled,
                signal_class, policy_type, action, lifecycle,
                category, approval_status, approved_by, approved_at
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8::jsonb, $9, $10::jsonb, $11, $12, $13, $14, $15,
                      $16, $17, $18, $19)
            ON CONFLICT (policy_id, tenant_id) DO UPDATE SET
                stage = EXCLUDED.stage,
                name = EXCLUDED.name,
                description = EXCLUDED.description,
                version = EXCLUDED.version,
                severity_default = EXCLUDED.severity_default,
                enforcement = EXCLUDED.enforcement,
                rule_type = EXCLUDED.rule_type,
                parameters = EXCLUDED.parameters,
                enabled = EXCLUDED.enabled,
                signal_class = EXCLUDED.signal_class,
                policy_type = EXCLUDED.policy_type,
                action = EXCLUDED.action,
                lifecycle = EXCLUDED.lifecycle,
                category = EXCLUDED.category,
                approval_status = EXCLUDED.approval_status,
                approved_by = EXCLUDED.approved_by,
                approved_at = EXCLUDED.approved_at,
                updated_at = now()
            RETURNING *
            """,
            payload.policy_id,
            payload.tenant_id,
            payload.stage,
            payload.name,
            payload.description,
            payload.version,
            payload.severity_default,
            json.dumps(payload.enforcement.model_dump()),
            payload.rule_type,
            json.dumps(payload.parameters),
            payload.enabled,
            payload.signal_class,
            payload.policy_type,
            payload.action,
            payload.lifecycle,
            payload.category,
            payload.approval_status,
            payload.approved_by,
            _parse_iso(payload.approved_at),
        )
    return _row_to_summary(row)


async def patch_policy(
    policy_id: str,
    *,
    tenant_id: str,
    patch: PolicyPatchRequest,
) -> PolicyTemplateSummary | None:
    existing = await get_policy_any(policy_id, tenant_id=tenant_id)
    if not existing:
        return None
    data = existing.model_dump()
    if patch.action is not None:
        data["action"] = patch.action
    if patch.severity_default is not None:
        data["severity_default"] = patch.severity_default
    if patch.lifecycle is not None:
        data["lifecycle"] = patch.lifecycle
    if patch.enabled is not None:
        data["enabled"] = patch.enabled
    if patch.parameters is not None:
        data["parameters"] = patch.parameters
    if patch.category is not None:
        data["category"] = patch.category
    # Tenant override row — never patch platform '*' in place
    data["tenant_id"] = tenant_id
    req = PolicyCreateRequest.model_validate(data)
    return await upsert_policy(req)


async def set_approval(
    policy_id: str,
    *,
    tenant_id: str,
    approval_status: str,
    approved_by: str | None,
) -> PolicyTemplateSummary | None:
    """Approve/reject a definition (tenant override row, like patch)."""
    existing = await get_policy_any(policy_id, tenant_id=tenant_id)
    if not existing:
        return None
    data = existing.model_dump()
    data["approval_status"] = approval_status
    if approval_status in ("approved", "rejected"):
        data["approved_by"] = approved_by
        data["approved_at"] = _utc_iso(datetime.now(timezone.utc))
    else:
        data["approved_by"] = None
        data["approved_at"] = None
    data["tenant_id"] = tenant_id
    req = PolicyCreateRequest.model_validate(data)
    return await upsert_policy(req)
