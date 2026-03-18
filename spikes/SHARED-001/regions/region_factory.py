"""
Region Factory - Gets the appropriate region data store.
"""
from typing import Optional
from regions.eu_region import eu_region
from regions.us_region import us_region
from regions.ap_region import ap_region


def get_region_store(region: str):
    """
    Get the region data store for a given region.
    
    Args:
        region: Region identifier (e.g., "eu-west-1", "us-east-1", "ap-south-1")
        
    Returns:
        Region store instance or None if region not found
        
    Example:
        >>> store = get_region_store("eu-west-1")
        >>> data = store.get_tenant_data("acme-corp")
    """
    region_map = {
        "eu-west-1": eu_region,
        "us-east-1": us_region,
        "ap-south-1": ap_region,
    }
    
    return region_map.get(region)
