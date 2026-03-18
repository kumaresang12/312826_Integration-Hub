"""
EU Region Data Store (Mock).
Stores tenant data for EU region (eu-west-1).
"""
from typing import Dict, Any, Optional


class EURegion:
    """Mock EU region data store."""
    
    def __init__(self):
        """Initialize EU region with mock data."""
        # Mock data storage - in production, this would be a real database
        self._data_store: Dict[str, Dict[str, Any]] = {
            "acme-corp": {
                "tenant_id": "acme-corp",
                "region": "eu-west-1",
                "account_name": "Acme Corporation",
                "balance": 50000.00,
                "currency": "EUR",
                "created_at": "2024-01-15T10:00:00Z",
                "data": {
                    "employees": 150,
                    "location": "Berlin, Germany",
                    "industry": "Manufacturing"
                }
            },
            "eu-tenant": {
                "tenant_id": "eu-tenant",
                "region": "eu-west-1",
                "account_name": "EU Tech Solutions",
                "balance": 25000.00,
                "currency": "EUR",
                "created_at": "2024-02-01T14:30:00Z",
                "data": {
                    "employees": 75,
                    "location": "Amsterdam, Netherlands",
                    "industry": "Technology"
                }
            }
        }
    
    def get_tenant_data(self, tenant_id: str) -> Optional[Dict[str, Any]]:
        """
        Get tenant data from EU region.
        
        Args:
            tenant_id: The tenant identifier
            
        Returns:
            Tenant data dictionary or None if not found
        """
        return self._data_store.get(tenant_id)
    
    def store_tenant_data(self, tenant_id: str, data: Dict[str, Any]) -> bool:
        """
        Store tenant data in EU region.
        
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
            "region": "eu-west-1",
            **data
        }
        return True
    
    def tenant_exists(self, tenant_id: str) -> bool:
        """
        Check if tenant exists in EU region.
        
        Args:
            tenant_id: The tenant identifier
            
        Returns:
            True if tenant exists, False otherwise
        """
        return tenant_id in self._data_store
    
    def get_all_tenants(self) -> list:
        """
        Get all tenant IDs in EU region.
        
        Returns:
            List of tenant IDs
        """
        return list(self._data_store.keys())


# Global instance
eu_region = EURegion()
