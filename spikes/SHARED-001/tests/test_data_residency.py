"""
Test data residency enforcement.
Verifies that data cannot be accessed from wrong region.
"""
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from enforcement.region_enforcement import (
    validate_tenant_region,
    can_access_tenant_data,
    block_cross_region_access
)
from regions.region_factory import get_region_store


def test_data_residency():
    """Test that data residency is enforced."""
    print("=" * 60)
    print("Test: Data Residency Enforcement")
    print("=" * 60)
    
    # Test 1: Valid access (tenant in correct region)
    print("\n1. Testing valid access (tenant in correct region)...")
    
    validation = validate_tenant_region("acme-corp", "eu-west-1")
    assert validation["allowed"] == True, "Should allow access to correct region"
    assert validation["tenant_region"] == "eu-west-1", "Tenant should be in EU"
    print(f"   [OK] Valid access allowed: {validation['tenant_region']} -> {validation['requested_region']}")
    
    # Test 2: Cross-region access blocked
    print("\n2. Testing cross-region access blocking...")
    
    # Try to access EU tenant from US region
    validation = validate_tenant_region("acme-corp", "us-east-1")
    assert validation["allowed"] == False, "Should block cross-region access"
    assert validation["error"] is not None, "Should have error message"
    print(f"   [OK] Cross-region access blocked: {validation['error']}")
    
    # Try to access US tenant from EU region
    validation = validate_tenant_region("us-corp", "eu-west-1")
    assert validation["allowed"] == False, "Should block cross-region access"
    print(f"   [OK] Cross-region access blocked: {validation['error']}")
    
    # Test 3: Can access tenant data check
    print("\n3. Testing can_access_tenant_data function...")
    
    assert can_access_tenant_data("acme-corp", "eu-west-1") == True, \
        "Should allow access to correct region"
    assert can_access_tenant_data("acme-corp", "us-east-1") == False, \
        "Should block access from wrong region"
    print("   [OK] can_access_tenant_data works correctly")
    
    # Test 4: Block cross-region access function
    print("\n4. Testing block_cross_region_access function...")
    
    blocking_result = block_cross_region_access("acme-corp", "us-east-1")
    assert blocking_result["blocked"] == True, "Should block cross-region access"
    assert blocking_result["error"] is not None, "Should have error message"
    print(f"   [OK] Cross-region access blocked: {blocking_result['error']}")
    
    # Test 5: Data actually stays in region
    print("\n5. Testing that data stays in designated region...")
    
    # Get EU region store
    eu_store = get_region_store("eu-west-1")
    eu_data = eu_store.get_tenant_data("acme-corp")
    assert eu_data is not None, "EU tenant data should exist in EU region"
    assert eu_data["region"] == "eu-west-1", "Data should be in EU region"
    print(f"   [OK] EU tenant data found in EU region: {eu_data['account_name']}")
    
    # Try to get EU tenant data from US region store (should not exist)
    us_store = get_region_store("us-east-1")
    us_data = us_store.get_tenant_data("acme-corp")
    assert us_data is None, "EU tenant data should NOT exist in US region"
    print("   [OK] EU tenant data NOT found in US region (as expected)")
    
    # Test 6: Multiple tenants in different regions
    print("\n6. Testing multiple tenants in different regions...")
    
    test_cases = [
        ("acme-corp", "eu-west-1", True),   # EU tenant, EU access
        ("acme-corp", "us-east-1", False),  # EU tenant, US access (blocked)
        ("us-corp", "us-east-1", True),     # US tenant, US access
        ("us-corp", "eu-west-1", False),    # US tenant, EU access (blocked)
        ("india-tech", "ap-south-1", True), # AP tenant, AP access
        ("india-tech", "eu-west-1", False), # AP tenant, EU access (blocked)
    ]
    
    for tenant_id, region, should_allow in test_cases:
        allowed = can_access_tenant_data(tenant_id, region)
        assert allowed == should_allow, \
            f"Tenant {tenant_id} access from {region} should be {should_allow}, got {allowed}"
        status = "ALLOWED" if allowed else "BLOCKED"
        print(f"   [OK] {tenant_id} from {region}: {status}")
    
    print("\n" + "=" * 60)
    print("[OK] Data Residency Test Passed!")
    print("=" * 60)
    return True


if __name__ == "__main__":
    success = test_data_residency()
    exit(0 if success else 1)
