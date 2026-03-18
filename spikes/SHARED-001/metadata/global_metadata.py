"""
Global Metadata Store - Tenant configuration accessible from all regions.
"""
from typing import Dict, Any, Optional
from config import TENANT_REGION_MAPPING, GLOBAL_METADATA_ENABLED


class GlobalMetadataStore:
    """Global metadata store for tenant configuration."""
    
    def __init__(self):
        """Initialize global metadata store."""
        # In production, this would be a replicated database or cache
        # accessible from all regions
        self._metadata: Dict[str, Dict[str, Any]] = {
            tenant_id: {
                "tenant_id": tenant_id,
                "region": region,
                "created_at": "2024-01-01T00:00:00Z",
                "status": "active",
                "features": {
                    "data_residency_enforced": True,
                    "backup_enabled": True,
                    "monitoring_enabled": True
                }
            }
            for tenant_id, region in TENANT_REGION_MAPPING.items()
        }
    
    def get_tenant_config(self, tenant_id: str) -> Optional[Dict[str, Any]]:
        """
        Get tenant configuration (accessible from any region).
        
        Args:
            tenant_id: The tenant identifier
            
        Returns:
            Tenant configuration dictionary or None if not found
            
        Example:
            >>> metadata = GlobalMetadataStore()
            >>> config = metadata.get_tenant_config("acme-corp")
            >>> config["region"]
            'eu-west-1'
        """
        if not GLOBAL_METADATA_ENABLED:
            return None
        
        return self._metadata.get(tenant_id)
    
    def get_tenant_region(self, tenant_id: str) -> Optional[str]:
        """
        Get the region for a tenant (from global metadata).
        
        Args:
            tenant_id: The tenant identifier
            
        Returns:
            Region identifier or None if not found
        """
        config = self.get_tenant_config(tenant_id)
        if config:
            return config.get("region")
        return None
    
    def tenant_exists(self, tenant_id: str) -> bool:
        """
        Check if tenant exists in global metadata.
        
        Args:
            tenant_id: The tenant identifier
            
        Returns:
            True if tenant exists, False otherwise
        """
        return tenant_id in self._metadata
    
    def update_tenant_config(self, tenant_id: str, updates: Dict[str, Any]) -> bool:
        """
        Update tenant configuration (replicated to all regions).
        
        Args:
            tenant_id: The tenant identifier
            updates: Dictionary of updates to apply
            
        Returns:
            True if successful, False otherwise
        """
        if tenant_id not in self._metadata:
            return False
        
        self._metadata[tenant_id].update(updates)
        return True
    
    def get_all_tenants(self) -> list:
        """
        Get all tenant IDs from global metadata.
        
        Returns:
            List of tenant IDs
        """
        return list(self._metadata.keys())


# Global instance (accessible from all regions)
global_metadata = GlobalMetadataStore()
