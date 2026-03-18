"""
Database adapter interface
Defines the contract for database operations
"""

from abc import ABC, abstractmethod
from typing import Optional
from models.tenant_config import TenantConfig


class DatabaseAdapter(ABC):
    """Abstract base class for database adapters"""
    
    @abstractmethod
    def get_tenant_config(self, tenant_id: str) -> Optional[TenantConfig]:
        """
        Get tenant configuration by tenant ID
        
        Args:
            tenant_id: Tenant identifier
            
        Returns:
            TenantConfig if found, None otherwise
        """
        pass
    
    @abstractmethod
    def create_tenant_config(self, tenant_config: TenantConfig) -> bool:
        """
        Create a new tenant configuration
        
        Args:
            tenant_config: TenantConfig object
            
        Returns:
            True if successful, False otherwise
        """
        pass
    
    @abstractmethod
    def update_tenant_config(self, tenant_config: TenantConfig) -> bool:
        """
        Update an existing tenant configuration
        
        Args:
            tenant_config: TenantConfig object
            
        Returns:
            True if successful, False otherwise
        """
        pass
    
    @abstractmethod
    def get_all_tenant_ids(self) -> list[str]:
        """
        Get all tenant IDs from the database
        
        Returns:
            List of tenant ID strings
        """
        pass
    
    @abstractmethod
    def close(self):
        """Close database connection"""
        pass
