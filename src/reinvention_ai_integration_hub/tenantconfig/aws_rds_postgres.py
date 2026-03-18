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
            
            # Create TenantConfig
            tenant_config = TenantConfig(
                tenant_id=tenant_record.tenant_id,
                tenant_name=tenant_record.tenant_name,
                litellm_proxy_url=tenant_record.litellm_proxy_url,
                litellm_api_key=tenant_record.litellm_api_key,
                mcp_server_urls=mcp_server_urls,
                enable_fallback_agent=getattr(tenant_record, 'enable_fallback_agent', True),
                fallback_agent_id=getattr(tenant_record, 'fallback_agent_id', None),
                enable_secondary_agents=getattr(tenant_record, 'enable_secondary_agents', True),
                max_secondary_agents=getattr(tenant_record, 'max_secondary_agents', 3)
            )
            
            # Load scoring_weights if available (with fallback to defaults)
            if hasattr(tenant_record, 'scoring_weights') and tenant_record.scoring_weights:
                try:
                    weights_dict = tenant_record.scoring_weights if isinstance(tenant_record.scoring_weights, dict) else json.loads(tenant_record.scoring_weights)
                    from models.tenant_config import ScoringWeights
                    tenant_config.scoring_weights = ScoringWeights(**weights_dict)
                except Exception as e:
                    logger.warning(f"Could not parse scoring_weights for tenant {tenant_id}: {e}. Using defaults.")
                    tenant_config.scoring_weights = ScoringWeights()
            else:
                from models.tenant_config import ScoringWeights
                tenant_config.scoring_weights = ScoringWeights()
            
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
            
            # Handle scoring_weights - convert to JSON
            scoring_weights_json = json.dumps(tenant_config.scoring_weights.model_dump()) if hasattr(tenant_config.scoring_weights, 'model_dump') else json.dumps(tenant_config.scoring_weights)
            
            # Create record for AWS RDS
            tenant_record = TenantConfigTable(
                tenant_id=tenant_config.tenant_id,
                tenant_name=tenant_config.tenant_name,
                litellm_proxy_url=tenant_config.litellm_proxy_url,
                litellm_api_key=tenant_config.litellm_api_key,
                mcp_server_urls=mcp_server_urls_str,
                enable_fallback_agent=tenant_config.enable_fallback_agent,
                fallback_agent_id=tenant_config.fallback_agent_id,
                enable_secondary_agents=tenant_config.enable_secondary_agents,
                max_secondary_agents=tenant_config.max_secondary_agents,
                scoring_weights=scoring_weights_json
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
            tenant_record.mcp_server_urls = ",".join(tenant_config.mcp_server_urls)
            tenant_record.enable_fallback_agent = tenant_config.enable_fallback_agent
            tenant_record.fallback_agent_id = tenant_config.fallback_agent_id
            tenant_record.enable_secondary_agents = tenant_config.enable_secondary_agents
            tenant_record.max_secondary_agents = tenant_config.max_secondary_agents
            
            # Update scoring_weights - convert to JSON
            if hasattr(tenant_config.scoring_weights, 'model_dump'):
                tenant_record.scoring_weights = json.dumps(tenant_config.scoring_weights.model_dump())
            else:
                tenant_record.scoring_weights = json.dumps(tenant_config.scoring_weights)
            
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