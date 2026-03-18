"""
Asia Pacific Region Data Store (Mock).
Stores tenant data for AP region (ap-south-1).
"""
from typing import Dict, Any, Optional


class APRegion:
    """Mock Asia Pacific region data store."""
    
    def __init__(self):
        """Initialize AP region with mock data."""
        # Mock data storage - in production, this would be a real database
        self._data_store: Dict[str, Dict[str, Any]] = {
            "india-tech": {
                "tenant_id": "india-tech",
                "region": "ap-south-1",
                "account_name": "India Tech Solutions",
                "balance": 30000.00,
                "currency": "INR",
                "created_at": "2024-01-05T08:00:00Z",
                "data": {
                    "employees": 100,
                    "location": "Bangalore, India",
                    "industry": "Software"
                }
            }
        }
    
    def get_tenant_data(self, tenant_id: str) -> Optional[Dict[str, Any]]:
        """
        Get tenant data from AP region.
        
        Args:
            tenant_id: The tenant identifier
            
        Returns:
            Tenant data dictionary or None if not found
        """
        return self._data_store.get(tenant_id)
    
    def store_tenant_data(self, tenant_id: str, data: Dict[str, Any]) -> bool:
        """
        Store tenant data in AP region.
        
        Args:
            tenant_id: The tenant identifier
            data: Data to store
            
        Returns:
            True if successful, False otherwise
        """
        if not tenant_id:
            return False
        
        self._data_store[tenant_id] = {
            "tenant_id": tenant_id,
            "region": "ap-south-1",
            **data
        }
        return True
    
    def tenant_exists(self, tenant_id: str) -> bool:
        """
        Check if tenant exists in AP region.
        
        Args:
            tenant_id: The tenant identifier
            
        Returns:
            True if tenant exists, False otherwise
        """
        return tenant_id in self._data_store
    
    def get_all_tenants(self) -> list:
        """
        Get all tenant IDs in AP region.
        
        Returns:
            List of tenant IDs
        """
        return list(self._data_store.keys())


# Global instance
ap_region = APRegion()
