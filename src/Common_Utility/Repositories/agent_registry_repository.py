"""
Repository for Agent Registry
Handles database operations for agent registry using PostgreSQL
Compatible with LiteLLM A2A Gateway protocol

When MOCK_CONFIG=true, reads agents from config/sample_agents.json instead of PostgreSQL.
"""

import json
import os
from pathlib import Path
from typing import Optional, List
import logging

from reinvention_ai_integration_hub.models.agent_registry import (
    AgentRegistry,
    AgentRegistryCreate,
    AgentRegistryUpdate,
)

logger = logging.getLogger(__name__)

_MOCK_MODE = os.getenv("MOCK_CONFIG", "false").lower().strip() == "true"

_PROJECT_ROOT = Path(__file__).resolve().parents[3]
_DEFAULT_CONFIG_DIR = _PROJECT_ROOT / "config"


def _record_to_agent(record) -> AgentRegistry:
    """
    Convert database record to AgentRegistry model

    Args:
        record: AgentRegistryTable database record

    Returns:
        AgentRegistry pydantic model
    """
    return AgentRegistry(
        # Core Identity
        agent_id=record.agent_id,
        tenant_id=record.tenant_id,
        agent_name=record.agent_name,
        display_name=record.display_name,
        agent_type=record.agent_type,
        provider=record.provider,
        url=record.url,
        protocol_version=record.protocol_version,
        # Agent Card (A2A Protocol)
        agent_card=record.agent_card,
        # Runtime Configuration
        runtime=record.runtime,
        # Capabilities & Skills
        skills=record.skills,
        supported_input_modes=record.supported_input_modes,
        supported_output_modes=record.supported_output_modes,
        # Metadata
        description=record.description,
        version=record.version or "1.0.0",
        tags=record.tags,
        dependencies=getattr(record, "dependencies", None) or [],
        agent_metadata=record.agent_metadata or {},
        marketplace_info=record.marketplace_info or {},
        # Status & Lifecycle
        status=record.status or "active",
        is_active=record.is_active,
        enabled=getattr(record, "enabled", True),
        registered_at=record.registered_at,
        last_executed_at=record.last_executed_at,
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


def _dict_to_agent(data: dict) -> AgentRegistry:
    """Convert a JSON dict to AgentRegistry model.

    Handles legacy mock files that use 'metadata' instead of 'agent_metadata'.
    """
    payload = dict(data)
    if payload.get("metadata") and not payload.get("agent_metadata"):
        payload["agent_metadata"] = payload["metadata"]
    return AgentRegistry(**payload)


class AgentRegistryRepository:
    """Repository for agent registry operations"""

    def __init__(self):
        """Initialize repository — uses local JSON files when MOCK_CONFIG=true, otherwise PostgreSQL"""
        self._mock_mode = _MOCK_MODE

        if self._mock_mode:
            config_dir = Path(os.getenv("MOCK_CONFIG_DIR", str(_DEFAULT_CONFIG_DIR)))
            self._agents_file = config_dir / "sample_agents.json"
            self._session_factory = None
            logger.info(
                f"AgentRegistryRepository initialized in MOCK mode (file: {self._agents_file})"
            )
        else:
            from reinvention_ai_integration_hub.tenantconfig.database import SessionLocal

            self._session_factory = SessionLocal
            self._agents_file = None
            logger.info(
                "AgentRegistryRepository initialized with database session factory"
            )

    def _get_session(self):
        """Create a new database session"""
        return self._session_factory()

    def _load_agents_from_file(self) -> List[dict]:
        """Load agent data from local JSON file"""
        if not self._agents_file or not self._agents_file.exists():
            logger.error(f"Mock agents file not found: {self._agents_file}")
            return []
        try:
            # utf-8-sig automatically strips a UTF-8 BOM (\xef\xbb\xbf) if present,
            # which some editors (Notepad, VS Code) add when saving JSON files.
            with open(self._agents_file, "r", encoding="utf-8-sig") as f:
                data = json.load(f)
            return data if isinstance(data, list) else [data]
        except (json.JSONDecodeError, IOError) as e:
            logger.error(f"Error reading mock agents file: {e}")
            return []

    def get_agent_by_id(self, agent_id: str) -> Optional[AgentRegistry]:
        """
        Get agent configuration by agent ID

        Args:
            agent_id: Agent identifier

        Returns:
            AgentRegistry if found, None otherwise
        """
        if self._mock_mode:
            return self._mock_get_agent_by_id(agent_id)
        db = self._get_session()
        try:
            from reinvention_ai_integration_hub.tenantconfig.database import AgentRegistryTable

            agent_record = (
                db.query(AgentRegistryTable)
                .filter(AgentRegistryTable.agent_id == agent_id)
                .first()
            )

            if not agent_record:
                logger.warning(f"Agent not found in registry: {agent_id}")
                return None

            agent = _record_to_agent(agent_record)
            logger.info(f"Retrieved agent from registry: {agent_id}")
            return agent

        except Exception as e:
            logger.error(f"Error reading agent from database: {str(e)}", exc_info=True)
            return None
        finally:
            db.close()

    def _mock_get_agent_by_id(self, agent_id: str) -> Optional[AgentRegistry]:
        agents_data = self._load_agents_from_file()
        for data in agents_data:
            if data.get("agent_id") == agent_id:
                try:
                    return _dict_to_agent(data)
                except Exception as e:
                    logger.error(f"Error parsing mock agent {agent_id}: {e}")
                    return None
        logger.warning(f"Agent not found in mock data: {agent_id}")
        return None

    def get_agents_by_tenant(
        self, tenant_id: str, active_only: bool = True
    ) -> List[AgentRegistry]:
        """
        Get all agents for a specific tenant

        Args:
            tenant_id: Tenant identifier
            active_only: If True, return only active agents

        Returns:
            List of AgentRegistry objects for the tenant
        """
        if self._mock_mode:
            return self._mock_get_agents_by_tenant(tenant_id, active_only)
        db = self._get_session()
        try:
            from reinvention_ai_integration_hub.tenantconfig.database import AgentRegistryTable

            query = db.query(AgentRegistryTable).filter(
                AgentRegistryTable.tenant_id == tenant_id
            )

            if active_only:
                query = query.filter(AgentRegistryTable.is_active == True)

            query = query.filter(AgentRegistryTable.enabled == True)

            agent_records = query.all()
            agents = [_record_to_agent(record) for record in agent_records]

            logger.info(
                f"Retrieved {len(agents)} agents for tenant {tenant_id}"
            )
            return agents

        except Exception as e:
            logger.error(
                f"Error reading agents by tenant: {str(e)}", exc_info=True
            )
            return []
        finally:
            db.close()

    def _mock_get_agents_by_tenant(
        self, tenant_id: str, active_only: bool = True
    ) -> List[AgentRegistry]:
        agents_data = self._load_agents_from_file()
        agents = []
        for data in agents_data:
            if data.get("tenant_id") != tenant_id:
                continue
            if active_only and not data.get("is_active", True):
                continue
            if not data.get("enabled", True):
                continue
            try:
                agents.append(_dict_to_agent(data))
            except Exception as e:
                logger.error(f"Error parsing mock agent: {e}")
        logger.info(
            f"Retrieved {len(agents)} agents for tenant {tenant_id} from mock file"
        )
        return agents

    def get_all_agents(self, active_only: bool = True) -> List[AgentRegistry]:
        """
        Get all agents from the registry

        Args:
            active_only: If True, return only active agents

        Returns:
            List of AgentRegistry objects
        """
        if self._mock_mode:
            return self._mock_get_all_agents(active_only)
        db = self._get_session()
        try:
            from reinvention_ai_integration_hub.tenantconfig.database import AgentRegistryTable

            query = db.query(AgentRegistryTable)

            if active_only:
                query = query.filter(AgentRegistryTable.is_active == True)

            query = query.filter(AgentRegistryTable.enabled == True)

            agent_records = query.all()
            agents = [_record_to_agent(record) for record in agent_records]

            logger.info(f"Retrieved {len(agents)} agents from registry")
            return agents

        except Exception as e:
            logger.error(f"Error reading agents from database: {str(e)}", exc_info=True)
            return []
        finally:
            db.close()

    def _mock_get_all_agents(self, active_only: bool = True) -> List[AgentRegistry]:
        agents_data = self._load_agents_from_file()
        agents = []
        for data in agents_data:
            if active_only and not data.get("is_active", True):
                continue
            if not data.get("enabled", True):
                continue
            try:
                agents.append(_dict_to_agent(data))
            except Exception as e:
                logger.error(f"Error parsing mock agent: {e}")
        logger.info(f"Retrieved {len(agents)} agents from mock file")
        return agents

    def get_agents_by_type(
        self, agent_type: str, active_only: bool = True
    ) -> List[AgentRegistry]:
        """
        Get agents filtered by type

        Args:
            agent_type: Agent type (hyperscalar, framework, or a2a)
            active_only: If True, return only active agents

        Returns:
            List of AgentRegistry objects
        """
        if self._mock_mode:
            all_agents = self._mock_get_all_agents(active_only)
            return [a for a in all_agents if a.agent_type == agent_type]
        db = self._get_session()
        try:
            from reinvention_ai_integration_hub.tenantconfig.database import AgentRegistryTable

            query = db.query(AgentRegistryTable).filter(
                AgentRegistryTable.agent_type == agent_type
            )

            if active_only:
                query = query.filter(AgentRegistryTable.is_active == True)

            query = query.filter(AgentRegistryTable.enabled == True)

            agent_records = query.all()
            agents = [_record_to_agent(record) for record in agent_records]

            logger.info(f"Retrieved {len(agents)} agents of type {agent_type}")
            return agents

        except Exception as e:
            logger.error(f"Error reading agents by type: {str(e)}", exc_info=True)
            return []
        finally:
            db.close()

    def get_agents_by_provider(
        self, provider: str, active_only: bool = True
    ) -> List[AgentRegistry]:
        """
        Get agents filtered by provider

        Args:
            provider: Provider name
            active_only: If True, return only active agents

        Returns:
            List of AgentRegistry objects
        """
        if self._mock_mode:
            all_agents = self._mock_get_all_agents(active_only)
            return [a for a in all_agents if a.provider == provider]
        db = self._get_session()
        try:
            from reinvention_ai_integration_hub.tenantconfig.database import AgentRegistryTable

            query = db.query(AgentRegistryTable).filter(
                AgentRegistryTable.provider == provider
            )

            if active_only:
                query = query.filter(AgentRegistryTable.is_active == True)

            query = query.filter(AgentRegistryTable.enabled == True)

            agent_records = query.all()
            agents = [_record_to_agent(record) for record in agent_records]

            logger.info(f"Retrieved {len(agents)} agents for provider {provider}")
            return agents

        except Exception as e:
            logger.error(f"Error reading agents by provider: {str(e)}", exc_info=True)
            return []
        finally:
            db.close()

    def get_agents_by_tags(
        self, tags: List[str], active_only: bool = True
    ) -> List[AgentRegistry]:
        """
        Get agents that have any of the specified tags

        Args:
            tags: List of tags to filter by
            active_only: If True, return only active agents

        Returns:
            List of AgentRegistry objects
        """
        if self._mock_mode:
            all_agents = self._mock_get_all_agents(active_only)
            return [
                a for a in all_agents if a.tags and any(tag in a.tags for tag in tags)
            ]
        db = self._get_session()
        try:
            from reinvention_ai_integration_hub.tenantconfig.database import AgentRegistryTable

            query = db.query(AgentRegistryTable).filter(
                AgentRegistryTable.tags.overlap(tags)
            )

            if active_only:
                query = query.filter(AgentRegistryTable.is_active == True)

            query = query.filter(AgentRegistryTable.enabled == True)

            agent_records = query.all()
            agents = [_record_to_agent(record) for record in agent_records]

            logger.info(f"Retrieved {len(agents)} agents with tags {tags}")
            return agents

        except Exception as e:
            logger.error(f"Error reading agents by tags: {str(e)}", exc_info=True)
            return []
        finally:
            db.close()

    def create_agent(self, agent: AgentRegistryCreate) -> bool:
        """
        Create a new agent in the registry

        Args:
            agent: AgentRegistryCreate object

        Returns:
            True if successful, False otherwise
        """
        if self._mock_mode:
            return self._mock_create_agent(agent)
        db = self._get_session()
        try:
            from datetime import datetime
            from reinvention_ai_integration_hub.tenantconfig.database import AgentRegistryTable

            agent_record = AgentRegistryTable(
                agent_id=agent.agent_id,
                tenant_id=agent.tenant_id,
                agent_name=agent.agent_name,
                display_name=agent.display_name,
                agent_type=agent.agent_type,
                provider=agent.provider,
                url=agent.url,
                protocol_version=agent.protocol_version,
                agent_card=agent.agent_card,
                runtime=agent.runtime,
                skills=agent.skills,
                supported_input_modes=agent.supported_input_modes,
                supported_output_modes=agent.supported_output_modes,
                description=agent.description,
                version=agent.version,
                tags=agent.tags,
                dependencies=agent.dependencies or [],
                agent_metadata=agent.metadata or {},
                marketplace_info=agent.marketplace_info or {},
                status=agent.status or "active",
                is_active=agent.is_active,
                registered_at=agent.registered_at or datetime.now(),
            )

            db.add(agent_record)
            db.commit()

            logger.info(f"Created agent in registry: {agent.agent_id}")
            return True

        except Exception as e:
            logger.error(f"Error creating agent: {str(e)}", exc_info=True)
            db.rollback()
            return False
        finally:
            db.close()

    def _mock_create_agent(self, agent: AgentRegistryCreate) -> bool:
        try:
            agents_data = self._load_agents_from_file()
            agents_data.append(agent.model_dump())
            with open(self._agents_file, "w") as f:
                json.dump(agents_data, f, indent=2, default=str)
            logger.info(f"Created agent in mock file: {agent.agent_id}")
            return True
        except Exception as e:
            logger.error(f"Error writing mock agent: {e}")
            return False

    def update_agent(self, agent_id: str, agent_update: AgentRegistryUpdate) -> bool:
        """
        Update an existing agent in the registry

        Args:
            agent_id: Agent identifier
            agent_update: AgentRegistryUpdate object with fields to update

        Returns:
            True if successful, False otherwise
        """
        if self._mock_mode:
            return self._mock_update_agent(agent_id, agent_update)
        db = self._get_session()
        try:
            from reinvention_ai_integration_hub.tenantconfig.database import AgentRegistryTable

            agent_record = (
                db.query(AgentRegistryTable)
                .filter(AgentRegistryTable.agent_id == agent_id)
                .first()
            )

            if not agent_record:
                logger.warning(f"Agent not found for update: {agent_id}")
                return False

            update_data = agent_update.model_dump(exclude_unset=True)
            for field, value in update_data.items():
                setattr(agent_record, field, value)

            db.commit()

            logger.info(f"Updated agent in registry: {agent_id}")
            return True

        except Exception as e:
            logger.error(f"Error updating agent: {str(e)}", exc_info=True)
            db.rollback()
            return False
        finally:
            db.close()

    def _mock_update_agent(
        self, agent_id: str, agent_update: AgentRegistryUpdate
    ) -> bool:
        try:
            agents_data = self._load_agents_from_file()
            update_data = agent_update.model_dump(exclude_unset=True)
            updated = False
            for agent_data in agents_data:
                if agent_data.get("agent_id") == agent_id:
                    agent_data.update(update_data)
                    updated = True
                    break
            if not updated:
                logger.warning(f"Agent not found for update in mock: {agent_id}")
                return False
            with open(self._agents_file, "w") as f:
                json.dump(agents_data, f, indent=2, default=str)
            logger.info(f"Updated agent in mock file: {agent_id}")
            return True
        except Exception as e:
            logger.error(f"Error updating mock agent: {e}")
            return False

    def delete_agent(self, agent_id: str) -> bool:
        """
        Delete an agent from the registry

        Args:
            agent_id: Agent identifier

        Returns:
            True if successful, False otherwise
        """
        if self._mock_mode:
            return self._mock_delete_agent(agent_id)
        db = self._get_session()
        try:
            from reinvention_ai_integration_hub.tenantconfig.database import AgentRegistryTable

            agent_record = (
                db.query(AgentRegistryTable)
                .filter(AgentRegistryTable.agent_id == agent_id)
                .first()
            )

            if not agent_record:
                logger.warning(f"Agent not found for deletion: {agent_id}")
                return False

            db.delete(agent_record)
            db.commit()

            logger.info(f"Deleted agent from registry: {agent_id}")
            return True

        except Exception as e:
            logger.error(f"Error deleting agent: {str(e)}", exc_info=True)
            db.rollback()
            return False
        finally:
            db.close()

    def _mock_delete_agent(self, agent_id: str) -> bool:
        try:
            agents_data = self._load_agents_from_file()
            original_len = len(agents_data)
            agents_data = [a for a in agents_data if a.get("agent_id") != agent_id]
            if len(agents_data) == original_len:
                logger.warning(f"Agent not found for deletion in mock: {agent_id}")
                return False
            with open(self._agents_file, "w") as f:
                json.dump(agents_data, f, indent=2, default=str)
            logger.info(f"Deleted agent from mock file: {agent_id}")
            return True
        except Exception as e:
            logger.error(f"Error deleting mock agent: {e}")
            return False

    def deactivate_agent(self, agent_id: str) -> bool:
        """
        Deactivate an agent (soft delete)

        Args:
            agent_id: Agent identifier

        Returns:
            True if successful, False otherwise
        """
        return self.update_agent(agent_id, AgentRegistryUpdate(is_active=False))

    def activate_agent(self, agent_id: str) -> bool:
        """
        Activate an agent

        Args:
            agent_id: Agent identifier

        Returns:
            True if successful, False otherwise
        """
        return self.update_agent(agent_id, AgentRegistryUpdate(is_active=True))

    def close(self):
        """Close database connection (no-op — sessions are now per-operation)"""
        logger.info("AgentRegistryRepository closed")
