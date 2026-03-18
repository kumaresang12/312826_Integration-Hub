"""
US Region Data Store (Mock).
Stores tenant data for US region (us-east-1).
"""
from typing import Dict, Any, Optional


class USRegion:
    """Mock US region data store."""
    
    def __init__(self):
        """Initialize US region with mock data."""
        # Mock data storage - in production, this would be a real database
        self._data_store: Dict[str, Dict[str, Any]] = {
            "us-corp": {
                "tenant_id": "us-corp",
                "region": "us-east-1",
                "account_name": "US Corporation",
                "balance": 100000.00,
                "currency": "USD",
                "created_at": "2024-01-10T09:00:00Z",
                "data": {
                    "employees": 300,
                    "location": "New York, USA",
                    "industry": "Finance"
                }
            },
            "us-tenant": {
                "tenant_id": "us-tenant",
                "region": "us-east-1",
                "account_name": "US Tech Inc",
                "balance": 75000.00,
                "currency": "USD",
                "created_at": "2024-01-20T11:15:00Z",
                "data": {
                    "employees": 200,
                    "location": "San Francisco, USA",
                    "industry": "Technology"
                }
            }
        }
    
    def get_tenant_data(self, tenant_id: str) -> Optional[Dict[str, Any]]:
        """
        Get tenant data from US region.
        
        Args:
            tenant_id: The tenant identifier
            
        Returns:
            Tenant data dictionary or None if not found
        """
        return self._data_store.get(tenant_id)
    
    def store_tenant_data(self, tenant_id: str, data: Dict[str, Any]) -> bool:
        """
        Store tenant data in US region.
        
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
            "region": "us-east-1",
            **data
        }
        return True
    
    def tenant_exists(self, tenant_id: str) -> bool:
        """
        Check if tenant exists in US region.
        
        Args:
            tenant_id: The tenant identifier
            
        Returns:
            True if tenant exists, False otherwise
        """
        return tenant_id in self._data_store
    
    def get_all_tenants(self) -> list:
        """
        Get all tenant IDs in US region.
        
        Returns:
            List of tenant IDs
        """
        return list(self._data_store.keys())


# Global instance
us_region = USRegion()
