"""
End-to-end test of the complete flow.
Tests the entire request → routing → region → data access flow.
"""
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from router.region_router import route_request, get_region_for_tenant
from regions.region_factory import get_region_store
from enforcement.region_enforcement import validate_tenant_region, can_access_tenant_data
from metadata.global_metadata import global_metadata


def test_end_to_end():
    """Test the complete end-to-end flow."""
    print("=" * 60)
    print("Test: End-to-End Flow")
    print("=" * 60)
    
    # Scenario 1: Valid flow - EU tenant accessing from EU region
    print("\n1. Testing valid flow: EU tenant -> EU region...")
    
    tenant_id = "acme-corp"
    
    # Step 1: Route request
    routing = route_request(tenant_id)
    assert routing["routed"] == True, "Request should be routed"
    assert routing["region"] == "eu-west-1", "Should route to EU"
    print(f"   [OK] Request routed to: {routing['region']}")
    
    # Step 2: Validate region
    validation = validate_tenant_region(tenant_id, routing["region"])
    assert validation["allowed"] == True, "Should allow access"
    print(f"   [OK] Region validation passed")
    
    # Step 3: Get region store
    region_store = get_region_store(routing["region"])
    assert region_store is not None, "Should get region store"
    print(f"   [OK] Region store retrieved")
    
    # Step 4: Get tenant data
    tenant_data = region_store.get_tenant_data(tenant_id)
    assert tenant_data is not None, "Should get tenant data"
    assert tenant_data["region"] == "eu-west-1", "Data should be in EU"
    print(f"   [OK] Tenant data retrieved: {tenant_data['account_name']}")
    
    # Scenario 2: Cross-region access attempt (should fail)
    print("\n2. Testing cross-region access attempt (should fail)...")
    
    tenant_id = "acme-corp"  # EU tenant
    wrong_region = "us-east-1"  # Trying to access from US
    
    # Step 1: Route request (will route to EU)
    routing = route_request(tenant_id)
    assert routing["region"] == "eu-west-1", "Should route to EU"
    
    # Step 2: Try to validate access from wrong region
    validation = validate_tenant_region(tenant_id, wrong_region)
    assert validation["allowed"] == False, "Should block cross-region access"
    print(f"   [OK] Cross-region access blocked: {validation['error']}")
    
    # Step 3: Try to get data from wrong region store
    wrong_region_store = get_region_store(wrong_region)
    wrong_region_data = wrong_region_store.get_tenant_data(tenant_id)
    assert wrong_region_data is None, "Data should not exist in wrong region"
    print("   [OK] Data not found in wrong region (as expected)")
    
    # Scenario 3: Global metadata access
    print("\n3. Testing global metadata access...")
    
    # Get metadata for tenant
    metadata = global_metadata.get_tenant_config(tenant_id)
    assert metadata is not None, "Should get metadata"
    assert metadata["region"] == "eu-west-1", "Metadata should have correct region"
    print(f"   [OK] Metadata retrieved: region={metadata['region']}")
    
    # Scenario 4: Multiple tenants in different regions
    print("\n4. Testing multiple tenants in different regions...")
    
    test_cases = [
        ("acme-corp", "eu-west-1", True),
        ("us-corp", "us-east-1", True),
        ("india-tech", "ap-south-1", True),
    ]
    
    for tenant_id, expected_region, should_succeed in test_cases:
        # Route
        routing = route_request(tenant_id)
        assert routing["routed"] == True, f"Should route {tenant_id}"
        assert routing["region"] == expected_region, \
            f"{tenant_id} should route to {expected_region}"
        
        # Validate
        validation = validate_tenant_region(tenant_id, expected_region)
        assert validation["allowed"] == should_succeed, \
            f"Should allow access for {tenant_id}"
        
        # Get data
        region_store = get_region_store(expected_region)
        data = region_store.get_tenant_data(tenant_id)
        assert data is not None, f"Should get data for {tenant_id}"
        
        print(f"   [OK] {tenant_id} -> {expected_region}: Success")
    
    # Scenario 5: Complete flow with error handling
    print("\n5. Testing complete flow with error handling...")
    
    # Unknown tenant
    routing = route_request("unknown-tenant")
    assert routing["routed"] == False, "Should not route unknown tenant"
    print(f"   [OK] Unknown tenant handled: {routing['error']}")
    
    print("\n" + "=" * 60)
    print("[OK] End-to-End Test Passed!")
    print("=" * 60)
    print("\nSummary:")
    print("  [OK] Requests routed to correct region")
    print("  [OK] Cross-region access blocked")
    print("  [OK] Data stays in designated region")
    print("  [OK] Global metadata accessible")
    print("  [OK] Complete flow works correctly")
    
    return True


if __name__ == "__main__":
    success = test_end_to_end()
    exit(0 if success else 1)
