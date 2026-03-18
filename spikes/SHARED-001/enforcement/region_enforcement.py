"""
Region Enforcement - Prevents cross-region data access.
"""
from typing import Optional
from router.region_router import get_region_for_tenant
from config import STRICT_REGION_ENFORCEMENT


def validate_tenant_region(tenant_id: str, requested_region: str) -> dict:
    """
    Validate that a tenant belongs to the requested region.
    
    Args:
        tenant_id: The tenant identifier
        requested_region: The region being accessed
        
    Returns:
        Dictionary with validation result:
        {
            "allowed": True/False,
            "tenant_region": "eu-west-1",
            "requested_region": "us-east-1",
            "error": "Error message if not allowed"
        }
        
    Example:
        >>> validate_tenant_region("acme-corp", "eu-west-1")
        {'allowed': True, 'tenant_region': 'eu-west-1', 'requested_region': 'eu-west-1', 'error': None}
        
        >>> validate_tenant_region("acme-corp", "us-east-1")
        {'allowed': False, 'tenant_region': 'eu-west-1', 'requested_region': 'us-east-1', 'error': 'Tenant acme-corp belongs to eu-west-1, cannot access from us-east-1'}
    """
    tenant_region = get_region_for_tenant(tenant_id)
    
    if not tenant_region:
        return {
            "allowed": False,
            "tenant_region": None,
            "requested_region": requested_region,
            "error": f"Tenant '{tenant_id}' not found in region mapping"
        }
    
    if not STRICT_REGION_ENFORCEMENT:
        # If strict enforcement is disabled, allow access
        return {
            "allowed": True,
            "tenant_region": tenant_region,
            "requested_region": requested_region,
            "error": None
        }
    
    if tenant_region != requested_region:
        return {
            "allowed": False,
            "tenant_region": tenant_region,
            "requested_region": requested_region,
            "error": f"Tenant '{tenant_id}' belongs to '{tenant_region}', cannot access from '{requested_region}'. Data residency violation prevented."
        }
    
    return {
        "allowed": True,
        "tenant_region": tenant_region,
        "requested_region": requested_region,
        "error": None
    }


def can_access_tenant_data(tenant_id: str, from_region: str) -> bool:
    """
    Check if tenant data can be accessed from a given region.
    
    Args:
        tenant_id: The tenant identifier
        from_region: The region attempting to access the data
        
    Returns:
        True if access is allowed, False otherwise
    """
    result = validate_tenant_region(tenant_id, from_region)
    return result["allowed"]


def block_cross_region_access(tenant_id: str, from_region: str) -> dict:
    """
    Attempt to block cross-region access and return error if blocked.
    
    Args:
        tenant_id: The tenant identifier
        from_region: The region attempting to access the data
        
    Returns:
        Dictionary with blocking result:
        {
            "blocked": True/False,
            "error": "Error message if blocked"
        }
    """
    validation = validate_tenant_region(tenant_id, from_region)
    
    if not validation["allowed"]:
        return {
            "blocked": True,
            "error": validation["error"]
        }
    
    return {
        "blocked": False,
        "error": None
    }
