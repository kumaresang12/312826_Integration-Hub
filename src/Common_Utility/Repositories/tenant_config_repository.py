"""
Repository for tenant configuration
Uses adapter pattern for database operations (AWS RDS PostgreSQL)
"""

from typing import Optional
import logging

from reinvention_ai_integration_hub.tenantconfig.factory import get_database_adapter
from reinvention_ai_integration_hub.models.tenant_config import TenantConfig

logger = logging.getLogger(__name__)


class TenantConfigRepository:
    """Repository for tenant configuration operations using adapter pattern"""
    
    def __init__(self, adapter_type: Optional[str] = None):
        """Initialize repository with database adapter factory"""
        self.adapter = get_database_adapter(adapter_type)
        logger.info(f"TenantConfigRepository initialized with adapter: {type(self.adapter).__name__}")
    
    def get_tenant_config(self, tenant_id: str) -> Optional[TenantConfig]:
        """
        Get tenant configuration by tenant ID from AWS RDS PostgreSQL
        
        Args:
            tenant_id: Tenant identifier
            
        Returns:
            TenantConfig if found, None otherwise
        """
        return self.adapter.get_tenant_config(tenant_id)
    
    def create_tenant_config(self, tenant_config: TenantConfig) -> bool:
        """
        Create tenant configuration in AWS RDS PostgreSQL
        
        Args:
            tenant_config: TenantConfig object
            
        Returns:
            True if successful, False otherwise
        """
        return self.adapter.create_tenant_config(tenant_config)
    
    def update_tenant_config(self, tenant_config: TenantConfig) -> bool:
        """
        Update tenant configuration in AWS RDS PostgreSQL
        
        Args:
            tenant_config: TenantConfig object
            
        Returns:
            True if successful, False otherwise
        """
        return self.adapter.update_tenant_config(tenant_config)
    
    def get_all_tenant_ids(self) -> list[str]:
        """
        Get all tenant IDs from AWS RDS PostgreSQL
        
        Returns:
            List of tenant ID strings
        """
        return self.adapter.get_all_tenant_ids()
