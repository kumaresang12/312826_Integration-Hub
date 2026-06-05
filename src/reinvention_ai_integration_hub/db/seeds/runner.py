"""Runtime-safe, idempotent DB seed runner for Integration Hub."""

from __future__ import annotations

import argparse
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

from sqlalchemy import text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from ...tenantconfig.database import (
    AgentRegistryTable,
    SessionLocal,
    TenantConfigTable,
)

logger = logging.getLogger(__name__)

SeedFn = Callable[[Session], int]


def _find_project_root() -> Path:
    current = Path(__file__).resolve()
    for candidate in current.parents:
        if (candidate / "config").exists() and (candidate / "alembic.ini").exists():
            return candidate
    raise RuntimeError("Could not locate project root for seed files")


PROJECT_ROOT = _find_project_root()
CONFIG_DIR = PROJECT_ROOT / "config"
TENANT_CONFIG_FILE = CONFIG_DIR / "sample_tenant_configs.json"
AGENTS_CONFIG_FILE = CONFIG_DIR / "sample_agents.json"


def _ensure_seed_history_table(session: Session) -> None:
    session.execute(
        text(
            """
            CREATE TABLE IF NOT EXISTS ih_seed_history (
                seed_name VARCHAR(255) PRIMARY KEY,
                applied_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
            """
        )
    )


def _is_seed_applied(session: Session, seed_name: str) -> bool:
    result = session.execute(
        text("SELECT 1 FROM ih_seed_history WHERE seed_name = :seed_name"),
        {"seed_name": seed_name},
    ).scalar_one_or_none()
    return result is not None


def _mark_seed_applied(session: Session, seed_name: str) -> None:
    session.execute(
        text(
            """
            INSERT INTO ih_seed_history (seed_name, applied_at)
            VALUES (:seed_name, NOW())
            ON CONFLICT (seed_name) DO UPDATE SET applied_at = NOW()
            """
        ),
        {"seed_name": seed_name},
    )


def _load_json_array(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        logger.warning("Seed source not found, skipping: %s", path)
        return []

    with path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)

    if not isinstance(data, list):
        raise ValueError(f"Expected JSON array in {path}")
    return data


def _json_str(value: Any) -> str | None:
    if value is None:
        return None
    return json.dumps(value)


def _parse_iso_datetime(value: Any) -> datetime | None:
    if not value:
        return None
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        normalized = value.replace("Z", "+00:00")
        try:
            return datetime.fromisoformat(normalized)
        except ValueError:
            logger.warning("Invalid datetime format in seed data: %s", value)
            return None
    return None


def seed_tenant_configs(session: Session) -> int:
    tenants = _load_json_array(TENANT_CONFIG_FILE)
    if not tenants:
        return 0

    count = 0
    for tenant in tenants:
        payload = {
            "tenant_id": tenant["tenant_id"],
            "tenant_name": tenant["tenant_name"],
            "litellm_proxy_url": tenant["litellm_proxy_url"],
            "litellm_api_key": tenant.get("litellm_api_key"),
            "mcp_server_urls": _json_str(tenant.get("mcp_server_urls", [])) or "[]",
            "mcp_allowed_tools": _json_str(tenant.get("mcp_allowed_tools")),
            "enable_fallback_agent": tenant.get("enable_fallback_agent", True),
            "fallback_agent_id": tenant.get("fallback_agent_id"),
            "enable_secondary_agents": tenant.get("enable_secondary_agents", True),
            "max_secondary_agents": tenant.get("max_secondary_agents", 3),
            "agentic_mode_enabled": tenant.get("agentic_mode_enabled", True),
            "max_agentic_iterations": tenant.get("max_agentic_iterations", 10),
            "tools_requiring_approval": _json_str(tenant.get("tools_requiring_approval")),
            "allowed_models": _json_str(tenant.get("allowed_models")),
        }

        stmt = insert(TenantConfigTable).values(**payload)
        update_columns = {k: v for k, v in payload.items() if k != "tenant_id"}
        stmt = stmt.on_conflict_do_update(
            index_elements=[TenantConfigTable.tenant_id],
            set_=update_columns,
        )
        session.execute(stmt)
        count += 1

    logger.info("Tenant seed upserted %s record(s)", count)
    return count


def seed_agent_registry(session: Session) -> int:
    agents = _load_json_array(AGENTS_CONFIG_FILE)
    if not agents:
        return 0

    count = 0
    for agent in agents:
        payload = {
            "agent_id": agent["agent_id"],
            "tenant_id": agent.get("tenant_id", "default"),
            "agent_name": agent["agent_name"],
            "display_name": agent.get("display_name"),
            "agent_type": agent["agent_type"],
            "provider": agent["provider"],
            "url": agent.get("url"),
            "protocol_version": agent.get("protocol_version"),
            "agent_card": agent.get("agent_card"),
            "runtime": agent.get("runtime"),
            "skills": agent.get("skills"),
            "supported_input_modes": agent.get("supported_input_modes"),
            "supported_output_modes": agent.get("supported_output_modes"),
            "description": agent.get("description"),
            "version": agent.get("version", "1.0.0"),
            "tags": agent.get("tags"),
            "dependencies": agent.get("dependencies", []),
            "agent_metadata": agent.get("metadata", {}),
            "marketplace_info": agent.get("marketplace_info", {}),
            "status": agent.get("status", "active"),
            "is_active": agent.get("is_active", True),
            "enabled": agent.get("enabled", True),
            "registered_at": _parse_iso_datetime(agent.get("registered_at")),
            "last_executed_at": _parse_iso_datetime(agent.get("last_executed_at")),
        }

        stmt = insert(AgentRegistryTable).values(**payload)
        update_columns = {k: v for k, v in payload.items() if k != "agent_id"}
        stmt = stmt.on_conflict_do_update(
            index_elements=[AgentRegistryTable.agent_id],
            set_=update_columns,
        )
        session.execute(stmt)
        count += 1

    logger.info("Agent seed upserted %s record(s)", count)
    return count


REGISTERED_SEEDS: list[tuple[str, SeedFn]] = [
    ("001_tenant_configs", seed_tenant_configs),
    ("002_agent_registry", seed_agent_registry),
]


def run_registered_seeds(force: bool = False) -> None:
    session = SessionLocal()
    try:
        _ensure_seed_history_table(session)
        session.commit()

        for seed_name, seed_func in REGISTERED_SEEDS:
            if not force and _is_seed_applied(session, seed_name):
                logger.info("Seed already applied, skipping: %s", seed_name)
                continue

            logger.info("Running seed: %s", seed_name)
            seed_func(session)
            _mark_seed_applied(session, seed_name)
            session.commit()
            logger.info("Seed completed: %s", seed_name)
    except Exception:
        session.rollback()
        logger.exception("Seed execution failed")
        raise
    finally:
        session.close()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run database seed scripts")
    parser.add_argument(
        "--force",
        action="store_true",
        help="Re-run all registered seeds even if they were applied before",
    )
    return parser.parse_args()


def main() -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )
    args = _parse_args()
    run_registered_seeds(force=args.force)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
