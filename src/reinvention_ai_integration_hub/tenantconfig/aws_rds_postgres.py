"""
AWS RDS PostgreSQL Adapter
Implementation for AWS RDS PostgreSQL database operations
"""

from sqlalchemy.orm import Session
from typing import Optional, List
from datetime import datetime
import json
import logging

from tenantconfig.adapter import DatabaseAdapter
from tenantconfig.database import TenantConfigTable, SessionLocal
from models.tenant_config import TenantConfig

logger = logging.getLogger(__name__)


class AWSRDSPostgresAdapter(DatabaseAdapter):
    """AWS RDS PostgreSQL implementation of DatabaseAdapter"""
    
    def __init__(self):
        """Initialize AWS RDS PostgreSQL adapter"""
        logger.info("Initialized AWS RDS PostgreSQL adapter")
    
    def _get_session(self) -> Session:
        """Get a fresh database session"""
        return SessionLocal()
    
    def get_tenant_config(self, tenant_id: str) -> Optional[TenantConfig]:
        """
        Get tenant configuration from AWS RDS PostgreSQL
        
        Args:
            tenant_id: Tenant identifier
            
        Returns:
            TenantConfig if found, None otherwise
        """
        db = self._get_session()
        try:
            # Query AWS RDS PostgreSQL
            tenant_record = db.query(TenantConfigTable).filter(
                TenantConfigTable.tenant_id == tenant_id
            ).first()
            
            if not tenant_record:
                logger.warning(f"Tenant configuration not found in AWS RDS: {tenant_id}")
                return None
            
            # Handle MCP server URLs - stored as JSON array string
            try:
                mcp_server_urls = json.loads(tenant_record.mcp_server_urls) if tenant_record.mcp_server_urls else []
            except (json.JSONDecodeError, TypeError):
                # Fallback for comma-separated format (backwards compatibility)
                mcp_server_urls = tenant_record.mcp_server_urls.split(",") if tenant_record.mcp_server_urls else []
                mcp_server_urls = [url.strip() for url in mcp_server_urls if url.strip()]

            # Handle allowed_models - stored as JSON array string, NULL = no restriction
            allowed_models_raw = getattr(tenant_record, 'allowed_models', None)
            try:
                allowed_models = json.loads(allowed_models_raw) if allowed_models_raw else None
            except (json.JSONDecodeError, TypeError):
                allowed_models = None

            # Handle mcp_allowed_tools - JSON array of tool names, NULL = no restriction
            mcp_allowed_tools_raw = getattr(tenant_record, 'mcp_allowed_tools', None)
            try:
                mcp_allowed_tools = json.loads(mcp_allowed_tools_raw) if mcp_allowed_tools_raw else []
            except (json.JSONDecodeError, TypeError):
                mcp_allowed_tools = []

            # Handle llm_cache_config - JSON object (preferred) or JSON string fallback.
            llm_cache_config_raw = getattr(tenant_record, 'llm_cache_config', None)
            if isinstance(llm_cache_config_raw, dict):
                llm_cache_config = llm_cache_config_raw
            else:
                try:
                    llm_cache_config = json.loads(llm_cache_config_raw) if llm_cache_config_raw else None
                except (json.JSONDecodeError, TypeError):
                    llm_cache_config = None

            # Create TenantConfig
            tenant_config = TenantConfig(
                tenant_id=tenant_record.tenant_id,
                tenant_name=tenant_record.tenant_name,
                litellm_proxy_url=tenant_record.litellm_proxy_url,
                litellm_api_key=tenant_record.litellm_api_key,
                LLM_CACHE_CONFIG=llm_cache_config,
                mcp_server_urls=mcp_server_urls,
                mcp_allowed_tools=mcp_allowed_tools,
                enable_fallback_agent=getattr(tenant_record, 'enable_fallback_agent', True),
                fallback_agent_id=getattr(tenant_record, 'fallback_agent_id', None),
                enable_secondary_agents=getattr(tenant_record, 'enable_secondary_agents', True),
                max_secondary_agents=getattr(tenant_record, 'max_secondary_agents', 3),
                allowed_models=allowed_models,
            )
            
            logger.info(f"Retrieved tenant config from AWS RDS: {tenant_id}")
            return tenant_config
            
        except Exception as e:
            logger.error(f"Error reading from AWS RDS: {str(e)}", exc_info=True)
            db.rollback()
            return None
        finally:
            db.close()
    
    def create_tenant_config(self, tenant_config: TenantConfig) -> bool:
        """
        Create tenant configuration in AWS RDS PostgreSQL
        
        Args:
            tenant_config: TenantConfig object
            
        Returns:
            True if successful, False otherwise
        """
        db = self._get_session()
        try:
            # Handle MCP server URLs as a comma-separated string
            mcp_server_urls_str = ",".join(tenant_config.mcp_server_urls)
            
            # Create record for AWS RDS
            tenant_record = TenantConfigTable(
                tenant_id=tenant_config.tenant_id,
                tenant_name=tenant_config.tenant_name,
                litellm_proxy_url=tenant_config.litellm_proxy_url,
                litellm_api_key=tenant_config.litellm_api_key,
                llm_cache_config=(
                    tenant_config.LLM_CACHE_CONFIG.model_dump(exclude_none=True)
                    if tenant_config.LLM_CACHE_CONFIG is not None
                    else None
                ),
                mcp_server_urls=mcp_server_urls_str,
                mcp_allowed_tools=json.dumps(tenant_config.mcp_allowed_tools) if tenant_config.mcp_allowed_tools else None,
                enable_fallback_agent=tenant_config.enable_fallback_agent,
                fallback_agent_id=tenant_config.fallback_agent_id,
                enable_secondary_agents=tenant_config.enable_secondary_agents,
                max_secondary_agents=tenant_config.max_secondary_agents,
                allowed_models=json.dumps(tenant_config.allowed_models) if tenant_config.allowed_models is not None else None,
            )
            
            db.add(tenant_record)
            db.commit()
            
            logger.info(f"Created tenant config in AWS RDS: {tenant_config.tenant_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error writing to AWS RDS: {str(e)}", exc_info=True)
            db.rollback()
            return False
        finally:
            db.close()
    
    def update_tenant_config(self, tenant_config: TenantConfig) -> bool:
        """
        Update tenant configuration in AWS RDS PostgreSQL
        
        Args:
            tenant_config: TenantConfig object
            
        Returns:
            True if successful, False otherwise
        """
        db = self._get_session()
        try:
            tenant_record = db.query(TenantConfigTable).filter(
                TenantConfigTable.tenant_id == tenant_config.tenant_id
            ).first()
            
            if not tenant_record:
                logger.warning(f"Tenant not found for update in AWS RDS: {tenant_config.tenant_id}")
                return False
            
            # Update fields in AWS RDS
            tenant_record.tenant_name = tenant_config.tenant_name
            tenant_record.litellm_proxy_url = tenant_config.litellm_proxy_url
            tenant_record.litellm_api_key = tenant_config.litellm_api_key
            tenant_record.llm_cache_config = (
                tenant_config.LLM_CACHE_CONFIG.model_dump(exclude_none=True)
                if tenant_config.LLM_CACHE_CONFIG is not None
                else None
            )
            tenant_record.mcp_server_urls = ",".join(tenant_config.mcp_server_urls)
            tenant_record.mcp_allowed_tools = json.dumps(tenant_config.mcp_allowed_tools) if tenant_config.mcp_allowed_tools else None
            tenant_record.enable_fallback_agent = tenant_config.enable_fallback_agent
            tenant_record.fallback_agent_id = tenant_config.fallback_agent_id
            tenant_record.enable_secondary_agents = tenant_config.enable_secondary_agents
            tenant_record.max_secondary_agents = tenant_config.max_secondary_agents
            tenant_record.allowed_models = json.dumps(tenant_config.allowed_models) if tenant_config.allowed_models is not None else None
            
            db.commit()
            
            logger.info(f"Updated tenant config in AWS RDS: {tenant_config.tenant_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error updating AWS RDS: {str(e)}", exc_info=True)
            db.rollback()
            return False
        finally:
            db.close()    
    def get_all_tenant_ids(self) -> list[str]:
        """
        Get all tenant IDs from AWS RDS PostgreSQL
        
        Returns:
            List of tenant ID strings
        """
        db = self._get_session()
        try:
            # Query all tenant IDs from AWS RDS
            tenant_records = db.query(TenantConfigTable.tenant_id).all()
            tenant_ids = [record.tenant_id for record in tenant_records]
            
            logger.info(f"Retrieved {len(tenant_ids)} tenant IDs from AWS RDS: {tenant_ids}")
            return tenant_ids
            
        except Exception as e:
            logger.error(f"Error reading tenant IDs from AWS RDS: {str(e)}", exc_info=True)
            return []
        finally:
            db.close()    
    def close(self):
        """Close AWS RDS connection (no-op with per-request sessions)"""
        logger.debug("AWS RDS PostgreSQL adapter close called")
