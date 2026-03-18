"""
Mock API Service - Handles requests and routes to correct region.
"""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, Any
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from router.region_router import route_request, get_region_for_tenant
from regions.region_factory import get_region_store
from enforcement.region_enforcement import validate_tenant_region, can_access_tenant_data
from metadata.global_metadata import global_metadata
from config import API_PORT, ENABLE_LOGGING

app = FastAPI(title="Multi-Region Data Residency API")


class TenantDataRequest(BaseModel):
    """Request model for tenant data."""
    tenant_id: str
    region: Optional[str] = None  # Optional: if not provided, will be looked up


class TenantDataResponse(BaseModel):
    """Response model for tenant data."""
    success: bool
    tenant_id: str
    region: str
    data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "service": "Multi-Region Data Residency API",
        "status": "running",
        "description": "Routes requests to correct region and enforces data residency"
    }


@app.get("/api/tenant/{tenant_id}/data", response_model=TenantDataResponse)
async def get_tenant_data(tenant_id: str, region: Optional[str] = None):
    """
    Get tenant data - automatically routed to correct region.
    
    Args:
        tenant_id: The tenant identifier
        region: Optional region override (for testing)
        
    Returns:
        Tenant data from the correct region
    """
    # Step 1: Route request to correct region
    routing_result = route_request(tenant_id)
    
    if not routing_result["routed"]:
        raise HTTPException(
            status_code=404,
            detail=routing_result["error"]
        )
    
    target_region = routing_result["region"]
    
    # Step 2: If region is provided in query, validate it matches
    if region and region != target_region:
        # This simulates trying to access from wrong region
        validation = validate_tenant_region(tenant_id, region)
        if not validation["allowed"]:
            raise HTTPException(
                status_code=403,
                detail=validation["error"]
            )
        target_region = region
    
    # Step 3: Get region store
    region_store = get_region_store(target_region)
    if not region_store:
        raise HTTPException(
            status_code=500,
            detail=f"Region store not found for region: {target_region}"
        )
    
    # Step 4: Validate tenant belongs to this region (enforcement)
    validation = validate_tenant_region(tenant_id, target_region)
    if not validation["allowed"]:
        raise HTTPException(
            status_code=403,
            detail=validation["error"]
        )
    
    # Step 5: Get tenant data from region store
    tenant_data = region_store.get_tenant_data(tenant_id)
    
    if not tenant_data:
        raise HTTPException(
            status_code=404,
            detail=f"Tenant '{tenant_id}' data not found in region '{target_region}'"
        )
    
    return TenantDataResponse(
        success=True,
        tenant_id=tenant_id,
        region=target_region,
        data=tenant_data,
        error=None
    )


@app.get("/api/tenant/{tenant_id}/metadata")
async def get_tenant_metadata(tenant_id: str):
    """
    Get tenant metadata (accessible from any region).
    
    Args:
        tenant_id: The tenant identifier
        
    Returns:
        Tenant metadata from global metadata store
    """
    metadata = global_metadata.get_tenant_config(tenant_id)
    
    if not metadata:
        raise HTTPException(
            status_code=404,
            detail=f"Tenant '{tenant_id}' metadata not found"
        )
    
    return {
        "success": True,
        "tenant_id": tenant_id,
        "metadata": metadata
    }


@app.get("/api/region/{region}/tenants")
async def get_tenants_in_region(region: str):
    """
    Get all tenants in a specific region.
    
    Args:
        region: The region identifier
        
    Returns:
        List of tenant IDs in that region
    """
    region_store = get_region_store(region)
    
    if not region_store:
        raise HTTPException(
            status_code=404,
            detail=f"Region '{region}' not found"
        )
    
    tenants = region_store.get_all_tenants()
    
    return {
        "success": True,
        "region": region,
        "tenants": tenants,
        "count": len(tenants)
    }


@app.post("/api/test/cross-region-access")
async def test_cross_region_access(request: TenantDataRequest):
    """
    Test endpoint to attempt cross-region access (should fail).
    
    Args:
        request: Request with tenant_id and region
        
    Returns:
        Error response if cross-region access is attempted
    """
    tenant_id = request.tenant_id
    requested_region = request.region
    
    if not requested_region:
        raise HTTPException(
            status_code=400,
            detail="Region must be provided for cross-region access test"
        )
    
    # Validate tenant region
    validation = validate_tenant_region(tenant_id, requested_region)
    
    if not validation["allowed"]:
        return {
            "success": False,
            "blocked": True,
            "error": validation["error"],
            "tenant_region": validation["tenant_region"],
            "requested_region": validation["requested_region"]
        }
    
    # If allowed, get the data
    region_store = get_region_store(requested_region)
    if not region_store:
        raise HTTPException(
            status_code=500,
            detail=f"Region store not found for region: {requested_region}"
        )
    
    tenant_data = region_store.get_tenant_data(tenant_id)
    
    return {
        "success": True,
        "blocked": False,
        "tenant_id": tenant_id,
        "region": requested_region,
        "data": tenant_data
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=API_PORT)
