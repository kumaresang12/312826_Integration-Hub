"""
Repository for Agent Registry
Handles database operations for agent registry using PostgreSQL
Compatible with LiteLLM A2A Gateway protocol
"""

from typing import Optional, List
import logging
from sqlalchemy.orm import Session

from tenantconfig.database import AgentRegistryTable, SessionLocal
from models.agent_registry import AgentRegistry, AgentRegistryCreate, AgentRegistryUpdate

logger = logging.getLogger(__name__)


def _record_to_agent(record: AgentRegistryTable) -> AgentRegistry:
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
        agent_name=record.agent_name,
        agent_type=record.agent_type,
        provider=record.provider,
        
        # Agent Card (A2A Protocol)
        agent_card=record.agent_card,
        
        # Connection Details
        api_base=record.api_base,
        api_endpoint=record.api_endpoint,
        api_version=record.api_version,
        
        # Authentication
        auth_type=record.auth_type or "api_key",
        api_key_required=record.api_key_required,
        
        # Model/Agent Configuration
        litellm_model_name=record.litellm_model_name,
        config_json=record.config_json or {},
        
        # Capabilities & Skills
        skills=record.skills,
        supported_input_modes=record.supported_input_modes,
        supported_output_modes=record.supported_output_modes,
        
        # Metadata
        description=record.description,
        version=record.version or "1.0.0",
        tags=record.tags,
        
        # Status & Lifecycle
        is_active=record.is_active,
        created_at=record.created_at,
        updated_at=record.updated_at
    )


class AgentRegistryRepository:
    """Repository for agent registry operations"""
    
    def __init__(self):
        """Initialize repository with database session"""
        self.db: Session = SessionLocal()
        logger.info("AgentRegistryRepository initialized with database session")
    
    def get_agent_by_id(self, agent_id: str) -> Optional[AgentRegistry]:
        """
        Get agent configuration by agent ID from PostgreSQL
        
        Args:
            agent_id: Agent identifier
            
        Returns:
            AgentRegistry if found, None otherwise
        """
        try:
            agent_record = self.db.query(AgentRegistryTable).filter(
                AgentRegistryTable.agent_id == agent_id
            ).first()
            
            if not agent_record:
                logger.warning(f"Agent not found in registry: {agent_id}")
                return None
            
            agent = _record_to_agent(agent_record)
            logger.info(f"Retrieved agent from registry: {agent_id}")
            return agent
            
        except Exception as e:
            logger.error(f"Error reading agent from database: {str(e)}", exc_info=True)
            return None
    
    def get_all_agents(self, active_only: bool = True) -> List[AgentRegistry]:
        """
        Get all agents from the registry
        
        Args:
            active_only: If True, return only active agents
            
        Returns:
            List of AgentRegistry objects
        """
        try:
            query = self.db.query(AgentRegistryTable)
            
            if active_only:
                query = query.filter(AgentRegistryTable.is_active == True)
            
            agent_records = query.all()
            agents = [_record_to_agent(record) for record in agent_records]
            
            logger.info(f"Retrieved {len(agents)} agents from registry")
            return agents
            
        except Exception as e:
            logger.error(f"Error reading agents from database: {str(e)}", exc_info=True)
            return []
    
    def get_agents_by_type(self, agent_type: str, active_only: bool = True) -> List[AgentRegistry]:
        """
        Get agents filtered by type
        
        Args:
            agent_type: Agent type (hyperscalar, framework, or a2a)
            active_only: If True, return only active agents
            
        Returns:
            List of AgentRegistry objects
        """
        try:
            query = self.db.query(AgentRegistryTable).filter(
                AgentRegistryTable.agent_type == agent_type
            )
            
            if active_only:
                query = query.filter(AgentRegistryTable.is_active == True)
            
            agent_records = query.all()
            agents = [_record_to_agent(record) for record in agent_records]
            
            logger.info(f"Retrieved {len(agents)} agents of type {agent_type}")
            return agents
            
        except Exception as e:
            logger.error(f"Error reading agents by type: {str(e)}", exc_info=True)
            return []
    
    def get_agents_by_provider(self, provider: str, active_only: bool = True) -> List[AgentRegistry]:
        """
        Get agents filtered by provider
        
        Args:
            provider: Provider name
            active_only: If True, return only active agents
            
        Returns:
            List of AgentRegistry objects
        """
        try:
            query = self.db.query(AgentRegistryTable).filter(
                AgentRegistryTable.provider == provider
            )
            
            if active_only:
                query = query.filter(AgentRegistryTable.is_active == True)
            
            agent_records = query.all()
            agents = [_record_to_agent(record) for record in agent_records]
            
            logger.info(f"Retrieved {len(agents)} agents for provider {provider}")
            return agents
            
        except Exception as e:
            logger.error(f"Error reading agents by provider: {str(e)}", exc_info=True)
            return []
    
    def get_agent_by_litellm_model(self, litellm_model_name: str) -> Optional[AgentRegistry]:
        """
        Get agent by LiteLLM model name
        
        Args:
            litellm_model_name: LiteLLM model format string (e.g., 'bedrock/anthropic.claude-3-5-sonnet')
            
        Returns:
            AgentRegistry if found, None otherwise
        """
        try:
            agent_record = self.db.query(AgentRegistryTable).filter(
                AgentRegistryTable.litellm_model_name == litellm_model_name,
                AgentRegistryTable.is_active == True
            ).first()
            
            if not agent_record:
                logger.warning(f"Agent not found for LiteLLM model: {litellm_model_name}")
                return None
            
            return _record_to_agent(agent_record)
            
        except Exception as e:
            logger.error(f"Error reading agent by litellm model: {str(e)}", exc_info=True)
            return None
    
    def get_agents_by_tags(self, tags: List[str], active_only: bool = True) -> List[AgentRegistry]:
        """
        Get agents that have any of the specified tags
        
        Args:
            tags: List of tags to filter by
            active_only: If True, return only active agents
            
        Returns:
            List of AgentRegistry objects
        """
        try:
            from sqlalchemy import func
            
            query = self.db.query(AgentRegistryTable).filter(
                AgentRegistryTable.tags.overlap(tags)
            )
            
            if active_only:
                query = query.filter(AgentRegistryTable.is_active == True)
            
            agent_records = query.all()
            agents = [_record_to_agent(record) for record in agent_records]
            
            logger.info(f"Retrieved {len(agents)} agents with tags {tags}")
            return agents
            
        except Exception as e:
            logger.error(f"Error reading agents by tags: {str(e)}", exc_info=True)
            return []
    
    def create_agent(self, agent: AgentRegistryCreate) -> bool:
        """
        Create a new agent in the registry
        
        Args:
            agent: AgentRegistryCreate object
            
        Returns:
            True if successful, False otherwise
        """
        try:
            agent_record = AgentRegistryTable(
                # Core Identity
                agent_id=agent.agent_id,
                agent_name=agent.agent_name,
                agent_type=agent.agent_type,
                provider=agent.provider,
                
                # Agent Card (A2A Protocol)
                agent_card=agent.agent_card,
                
                # Connection Details
                api_base=agent.api_base,
                api_endpoint=agent.api_endpoint,
                api_version=agent.api_version,
                
                # Authentication
                auth_type=agent.auth_type,
                api_key_required=agent.api_key_required,
                
                # Model/Agent Configuration
                litellm_model_name=agent.litellm_model_name,
                config_json=agent.config_json,
                
                # Capabilities & Skills
                skills=agent.skills,
                supported_input_modes=agent.supported_input_modes,
                supported_output_modes=agent.supported_output_modes,
                
                # Metadata
                description=agent.description,
                version=agent.version,
                tags=agent.tags,
                
                # Status
                is_active=agent.is_active
            )
            
            self.db.add(agent_record)
            self.db.commit()
            
            logger.info(f"Created agent in registry: {agent.agent_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error creating agent: {str(e)}", exc_info=True)
            self.db.rollback()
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
        try:
            agent_record = self.db.query(AgentRegistryTable).filter(
                AgentRegistryTable.agent_id == agent_id
            ).first()
            
            if not agent_record:
                logger.warning(f"Agent not found for update: {agent_id}")
                return False
            
            # Update only provided fields
            update_data = agent_update.model_dump(exclude_unset=True)
            for field, value in update_data.items():
                setattr(agent_record, field, value)
            
            self.db.commit()
            
            logger.info(f"Updated agent in registry: {agent_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error updating agent: {str(e)}", exc_info=True)
            self.db.rollback()
            return False
    
    def delete_agent(self, agent_id: str) -> bool:
        """
        Delete an agent from the registry
        
        Args:
            agent_id: Agent identifier
            
        Returns:
            True if successful, False otherwise
        """
        try:
            agent_record = self.db.query(AgentRegistryTable).filter(
                AgentRegistryTable.agent_id == agent_id
            ).first()
            
            if not agent_record:
                logger.warning(f"Agent not found for deletion: {agent_id}")
                return False
            
            self.db.delete(agent_record)
            self.db.commit()
            
            logger.info(f"Deleted agent from registry: {agent_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error deleting agent: {str(e)}", exc_info=True)
            self.db.rollback()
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
        """Close database connection"""
        self.db.close()
        logger.info("AgentRegistryRepository connection closed")
