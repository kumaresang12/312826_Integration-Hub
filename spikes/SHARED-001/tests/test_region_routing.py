"""
Test region routing functionality.
Verifies that requests are routed to the correct region.
"""
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from router.region_router import get_region_for_tenant, route_request, is_valid_region


def test_region_routing():
    """Test that requests are routed to correct region."""
    print("=" * 60)
    print("Test: Region Routing")
    print("=" * 60)
    
    # Test 1: Get region for known tenants
    print("\n1. Testing region lookup for known tenants...")
    
    test_cases = [
        ("acme-corp", "eu-west-1"),
        ("us-corp", "us-east-1"),
        ("india-tech", "ap-south-1"),
        ("eu-tenant", "eu-west-1"),
        ("us-tenant", "us-east-1"),
    ]
    
    for tenant_id, expected_region in test_cases:
        region = get_region_for_tenant(tenant_id)
        assert region == expected_region, \
            f"Expected {expected_region} for {tenant_id}, got {region}"
        print(f"   [OK] {tenant_id} -> {region}")
    
    # Test 2: Unknown tenant
    print("\n2. Testing unknown tenant...")
    region = get_region_for_tenant("unknown-tenant")
    assert region is None, f"Expected None for unknown tenant, got {region}"
    print(f"   [OK] Unknown tenant returns None")
    
    # Test 3: Route request for all regions
    print("\n3. Testing request routing for all regions...")
    
    routing_test_cases = [
        ("acme-corp", "eu-west-1", "EU"),
        ("us-corp", "us-east-1", "US"),
        ("india-tech", "ap-south-1", "Asia Pacific"),
    ]
    
    for tenant_id, expected_region, region_name in routing_test_cases:
        routing_result = route_request(tenant_id)
        assert routing_result["routed"] == True, f"Request for {tenant_id} should be routed"
        assert routing_result["region"] == expected_region, f"Should route {tenant_id} to {region_name} ({expected_region})"
        assert routing_result["error"] is None, f"Should not have error for {tenant_id}"
        print(f"   [OK] {tenant_id} routed to {region_name} ({routing_result['region']})")
    
    # Test 4: Route request for unknown tenant
    print("\n4. Testing routing for unknown tenant...")
    routing_result = route_request("unknown-tenant")
    assert routing_result["routed"] == False, "Request should not be routed"
    assert routing_result["error"] is not None, "Should have error message"
    print(f"   [OK] Unknown tenant routing fails as expected: {routing_result['error']}")
    
    # Test 5: Validate regions
    print("\n5. Testing region validation...")
    assert is_valid_region("eu-west-1") == True, "EU region should be valid"
    assert is_valid_region("us-east-1") == True, "US region should be valid"
    assert is_valid_region("ap-south-1") == True, "AP region should be valid"
    assert is_valid_region("invalid-region") == False, "Invalid region should be invalid"
    print("   [OK] Region validation works correctly")
    
    print("\n" + "=" * 60)
    print("[OK] Region Routing Test Passed!")
    print("=" * 60)
    return True


if __name__ == "__main__":
    success = test_region_routing()
    exit(0 if success else 1)
