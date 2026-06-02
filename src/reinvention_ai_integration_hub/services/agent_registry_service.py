"""
Agent Registry Service with in-memory caching
Provides a slim registry of agents with fast lookups
"""

from typing import Optional, List, Dict
import logging
from datetime import datetime, timedelta
from threading import Lock

from repositories.agent_registry_repository import AgentRegistryRepository
from models.agent_registry import (
    AgentRegistry,
    AgentRegistryCreate,
    AgentRegistryUpdate,
)

logger = logging.getLogger(__name__)


class AgentRegistryService:
    """
    Service for agent registry with in-memory caching
    Provides fast lookups and automatic cache invalidation
    """

    def __init__(self, cache_ttl_seconds: int = 300):
        """
        Initialize agent registry service with in-memory cache

        Args:
            cache_ttl_seconds: Time-to-live for cache entries in seconds (default: 5 minutes)
        """
        self.repository = AgentRegistryRepository()
        self.cache_ttl = timedelta(seconds=cache_ttl_seconds)

        # In-memory cache stores
        self._agents_cache: Dict[str, AgentRegistry] = {}
        self._all_agents_cache: Optional[List[AgentRegistry]] = None
        self._cache_timestamp: Optional[datetime] = None

        # Thread lock for cache operations
        self._cache_lock = Lock()

        logger.info(
            f"AgentRegistryService initialized with cache TTL: {cache_ttl_seconds}s"
        )

        # Pre-load cache on initialization
        self._load_cache()

    def _is_cache_valid(self) -> bool:
        """Check if cache is still valid based on TTL"""
        if self._cache_timestamp is None:
            return False

        age = datetime.utcnow() - self._cache_timestamp
        return age < self.cache_ttl

    def _load_cache(self) -> None:
        """Load all agents into in-memory cache"""
        with self._cache_lock:
            try:
                logger.info("Loading agent registry into memory cache...")

                # Fetch all agents from database
                agents = self.repository.get_all_agents(active_only=False)

                # Clear existing cache
                self._agents_cache.clear()

                # Populate cache
                for agent in agents:
                    self._agents_cache[agent.agent_id] = agent

                self._all_agents_cache = agents
                self._cache_timestamp = datetime.utcnow()

                logger.info(f"Cache loaded with {len(agents)} agents")

            except Exception as e:
                logger.error(f"Error loading cache: {str(e)}", exc_info=True)

    def _refresh_cache_if_needed(self) -> None:
        """Refresh cache if TTL has expired"""
        if not self._is_cache_valid():
            logger.info("Cache expired, refreshing...")
            self._load_cache()

    def invalidate_cache(self) -> None:
        """Manually invalidate the cache"""
        with self._cache_lock:
            self._cache_timestamp = None
            logger.info("Cache manually invalidated")

    def get_agent_by_id(
        self, agent_id: str, use_cache: bool = True
    ) -> Optional[AgentRegistry]:
        """
        Get agent by ID with optional caching

        Args:
            agent_id: Agent identifier
            use_cache: Whether to use in-memory cache (default: True)

        Returns:
            AgentRegistry if found, None otherwise
        """
        if use_cache:
            self._refresh_cache_if_needed()

            agent = self._agents_cache.get(agent_id)
            if agent:
                logger.debug(f"Cache hit for agent: {agent_id}")
                return agent
            else:
                logger.debug(f"Cache miss for agent: {agent_id}")
                return None
        else:
            return self.repository.get_agent_by_id(agent_id)

    def get_all_agents(
        self, active_only: bool = True, use_cache: bool = True
    ) -> List[AgentRegistry]:
        """
        Get all agents with optional caching and filtering

        Args:
            active_only: If True, return only active agents
            use_cache: Whether to use in-memory cache (default: True)

        Returns:
            List of AgentRegistry objects
        """
        if use_cache:
            self._refresh_cache_if_needed()

            if self._all_agents_cache is not None:
                if active_only:
                    return [
                        agent
                        for agent in self._all_agents_cache
                        if agent.is_active and agent.enabled
                    ]
                return [agent for agent in self._all_agents_cache if agent.enabled]

        return self.repository.get_all_agents(active_only=active_only)

    def get_agents_by_tenant(
        self, tenant_id: str, active_only: bool = True, use_cache: bool = True
    ) -> List[AgentRegistry]:
        """
        Get all agents for a specific tenant with optional caching

        Args:
            tenant_id: Tenant identifier
            active_only: If True, return only active agents
            use_cache: Whether to use in-memory cache (default: True)

        Returns:
            List of AgentRegistry objects for the tenant
        """
        if use_cache:
            self._refresh_cache_if_needed()

            if self._all_agents_cache is not None:
                filtered = [
                    agent
                    for agent in self._all_agents_cache
                    if agent.tenant_id == tenant_id
                    and agent.enabled
                    and (not active_only or agent.is_active)
                ]
                return filtered

        return self.repository.get_agents_by_tenant(tenant_id, active_only=active_only)

    def get_agents_by_type(
        self, agent_type: str, active_only: bool = True, use_cache: bool = True
    ) -> List[AgentRegistry]:
        """
        Get agents filtered by type with optional caching

        Args:
            agent_type: Agent type (hyperscalar or framework)
            active_only: If True, return only active agents
            use_cache: Whether to use in-memory cache (default: True)

        Returns:
            List of AgentRegistry objects
        """
        if use_cache:
            self._refresh_cache_if_needed()

            if self._all_agents_cache is not None:
                filtered = [
                    agent
                    for agent in self._all_agents_cache
                    if agent.agent_type == agent_type
                    and agent.enabled
                    and (not active_only or agent.is_active)
                ]
                return filtered

        return self.repository.get_agents_by_type(agent_type, active_only=active_only)

    def get_agents_by_provider(
        self, provider: str, active_only: bool = True, use_cache: bool = True
    ) -> List[AgentRegistry]:
        """
        Get agents filtered by provider with optional caching

        Args:
            provider: Provider name
            active_only: If True, return only active agents
            use_cache: Whether to use in-memory cache (default: True)

        Returns:
            List of AgentRegistry objects
        """
        if use_cache:
            self._refresh_cache_if_needed()

            if self._all_agents_cache is not None:
                filtered = [
                    agent
                    for agent in self._all_agents_cache
                    if agent.provider == provider
                    and agent.enabled
                    and (not active_only or agent.is_active)
                ]
                return filtered

        return self.repository.get_agents_by_provider(provider, active_only=active_only)

    def get_hyperscalar_agents(
        self, active_only: bool = True, use_cache: bool = True
    ) -> List[AgentRegistry]:
        """
        Get all hyperscalar agents (AWS Bedrock, Azure AI Foundry, Vertex AI)

        Args:
            active_only: If True, return only active agents
            use_cache: Whether to use in-memory cache (default: True)

        Returns:
            List of hyperscalar AgentRegistry objects
        """
        return self.get_agents_by_type(
            "hyperscalar", active_only=active_only, use_cache=use_cache
        )

    def get_a2a_agents(
        self, active_only: bool = True, use_cache: bool = True
    ) -> List[AgentRegistry]:
        """
        Get all A2A protocol agents

        Args:
            active_only: If True, return only active agents
            use_cache: Whether to use in-memory cache (default: True)

        Returns:
            List of A2A AgentRegistry objects
        """
        return self.get_agents_by_type(
            "a2a", active_only=active_only, use_cache=use_cache
        )

    def get_agents_by_tags(
        self, tags: List[str], active_only: bool = True, use_cache: bool = True
    ) -> List[AgentRegistry]:
        """
        Get agents that have any of the specified tags

        Args:
            tags: List of tags to filter by
            active_only: If True, return only active agents
            use_cache: Whether to use in-memory cache (default: True)

        Returns:
            List of AgentRegistry objects
        """
        if use_cache:
            self._refresh_cache_if_needed()

            if self._all_agents_cache is not None:
                filtered = [
                    agent
                    for agent in self._all_agents_cache
                    if agent.tags
                    and any(tag in agent.tags for tag in tags)
                    and agent.enabled
                    and (not active_only or agent.is_active)
                ]
                return filtered

        return self.repository.get_agents_by_tags(tags, active_only=active_only)

    def get_agents_with_skill(
        self, skill_name: str, active_only: bool = True, use_cache: bool = True
    ) -> List[AgentRegistry]:
        """
        Get agents that have a specific skill

        Args:
            skill_name: Name of the skill to filter by
            active_only: If True, return only active agents
            use_cache: Whether to use in-memory cache (default: True)

        Returns:
            List of AgentRegistry objects
        """
        if use_cache:
            self._refresh_cache_if_needed()

            if self._all_agents_cache is not None:
                filtered = [
                    agent
                    for agent in self._all_agents_cache
                    if agent.skills
                    and any(skill.get("name") == skill_name for skill in agent.skills)
                    and agent.enabled
                    and (not active_only or agent.is_active)
                ]
                return filtered

        # Fall back to repository (would need to be implemented there too)
        return [
            agent
            for agent in self.repository.get_all_agents(active_only=active_only)
            if agent.skills
            and any(skill.get("name") == skill_name for skill in agent.skills)
            and agent.enabled
        ]

    def get_framework_agents(
        self, active_only: bool = True, use_cache: bool = True
    ) -> List[AgentRegistry]:
        """
        Get all framework agents (LangGraph, CrewAI)

        Args:
            active_only: If True, return only active agents
            use_cache: Whether to use in-memory cache (default: True)

        Returns:
            List of framework AgentRegistry objects
        """
        return self.get_agents_by_type(
            "framework", active_only=active_only, use_cache=use_cache
        )

    def create_agent(self, agent: AgentRegistryCreate) -> bool:
        """
        Create a new agent and invalidate cache

        Args:
            agent: AgentRegistryCreate object

        Returns:
            True if successful, False otherwise
        """
        success = self.repository.create_agent(agent)
        if success:
            self.invalidate_cache()
        return success

    def update_agent(self, agent_id: str, agent_update: AgentRegistryUpdate) -> bool:
        """
        Update an existing agent and invalidate cache

        Args:
            agent_id: Agent identifier
            agent_update: AgentRegistryUpdate object with fields to update

        Returns:
            True if successful, False otherwise
        """
        success = self.repository.update_agent(agent_id, agent_update)
        if success:
            self.invalidate_cache()
        return success

    def delete_agent(self, agent_id: str) -> bool:
        """
        Delete an agent and invalidate cache

        Args:
            agent_id: Agent identifier

        Returns:
            True if successful, False otherwise
        """
        success = self.repository.delete_agent(agent_id)
        if success:
            self.invalidate_cache()
        return success

    def deactivate_agent(self, agent_id: str) -> bool:
        """
        Deactivate an agent (soft delete) and invalidate cache

        Args:
            agent_id: Agent identifier

        Returns:
            True if successful, False otherwise
        """
        success = self.repository.deactivate_agent(agent_id)
        if success:
            self.invalidate_cache()
        return success

    def activate_agent(self, agent_id: str) -> bool:
        """
        Activate an agent and invalidate cache

        Args:
            agent_id: Agent identifier

        Returns:
            True if successful, False otherwise
        """
        success = self.repository.activate_agent(agent_id)
        if success:
            self.invalidate_cache()
        return success

    def get_cache_stats(self) -> Dict[str, any]:
        """
        Get cache statistics

        Returns:
            Dictionary with cache statistics
        """
        return {
            "cache_size": len(self._agents_cache),
            "cache_valid": self._is_cache_valid(),
            "cache_timestamp": (
                self._cache_timestamp.isoformat() if self._cache_timestamp else None
            ),
            "cache_ttl_seconds": self.cache_ttl.total_seconds(),
        }

    def close(self):
        """Close repository connection"""
        self.repository.close()
        logger.info("AgentRegistryService closed")

    def agent_exists(self, agent_id: str) -> bool:
        """Check if an agent with the given ID already exists."""
        agent = self.repository.get_agent_by_id(agent_id)
        return agent is not None

    def create_agent(self, agent: AgentRegistryCreate) -> bool:
        """
        Create a new agent in the registry and invalidate cache.

        Args:
            agent: AgentRegistryCreate object

        Returns:
            True if successful, False otherwise
        """
        result = self.repository.create_agent(agent)
        if result:
            self.invalidate_cache()
        return result


# Singleton instance for application-wide use
_agent_registry_service_instance: Optional[AgentRegistryService] = None


def get_agent_registry_service(cache_ttl_seconds: int = 300) -> AgentRegistryService:
    """
    Get or create singleton instance of AgentRegistryService

    Args:
        cache_ttl_seconds: Time-to-live for cache entries in seconds

    Returns:
        AgentRegistryService instance
    """
    global _agent_registry_service_instance

    if _agent_registry_service_instance is None:
        _agent_registry_service_instance = AgentRegistryService(
            cache_ttl_seconds=cache_ttl_seconds
        )

    return _agent_registry_service_instance
