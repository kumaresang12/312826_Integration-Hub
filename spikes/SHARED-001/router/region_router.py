"""
Region Router - Routes requests to the correct region based on tenant ID.
"""
from typing import Optional
from config import TENANT_REGION_MAPPING, REGIONS


def get_region_for_tenant(tenant_id: str) -> Optional[str]:
    """
    Get the region for a given tenant ID.
    
    Args:
        tenant_id: The tenant identifier
        
    Returns:
        Region identifier (e.g., "eu-west-1") or None if tenant not found
        
    Example:
        >>> get_region_for_tenant("acme-corp")
        'eu-west-1'
    """
    return TENANT_REGION_MAPPING.get(tenant_id)


def route_request(tenant_id: str) -> dict:
    """
    Route a request to the correct region.
    
    Args:
        tenant_id: The tenant identifier
        
    Returns:
        Dictionary with routing information:
        {
            "region": "eu-west-1",
            "routed": True,
            "error": None
        }
        
    Example:
        >>> route_request("acme-corp")
        {'region': 'eu-west-1', 'routed': True, 'error': None}
    """
    region = get_region_for_tenant(tenant_id)
    
    if not region:
        return {
            "region": None,
            "routed": False,
            "error": f"Tenant '{tenant_id}' not found in region mapping"
        }
    
    if not is_valid_region(region):
        return {
            "region": region,
            "routed": False,
            "error": f"Invalid region '{region}' for tenant '{tenant_id}'"
        }
    
    return {
        "region": region,
        "routed": True,
        "error": None
    }


def is_valid_region(region: str) -> bool:
    """
    Check if a region is valid.
    
    Args:
        region: Region identifier
        
    Returns:
        True if region is valid, False otherwise
    """
    return region in REGIONS


def get_all_tenants_for_region(region: str) -> list:
    """
    Get all tenants for a given region.
    
    Args:
        region: Region identifier
        
    Returns:
        List of tenant IDs in that region
    """
    return [
        tenant_id 
        for tenant_id, tenant_region in TENANT_REGION_MAPPING.items()
        if tenant_region == region
    ]
