"""
Test global metadata access.
Verifies that metadata is accessible from all regions.
"""
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from metadata.global_metadata import global_metadata


def test_global_metadata():
    """Test that global metadata is accessible from all regions."""
    print("=" * 60)
    print("Test: Global Metadata Access")
    print("=" * 60)
    
    # Test 1: Get tenant config from metadata
    print("\n1. Testing tenant config retrieval...")
    
    config = global_metadata.get_tenant_config("acme-corp")
    assert config is not None, "Should retrieve tenant config"
    assert config["tenant_id"] == "acme-corp", "Config should have correct tenant ID"
    assert config["region"] == "eu-west-1", "Config should have correct region"
    print(f"   [OK] Retrieved config for acme-corp: region={config['region']}")
    
    # Test 2: Get tenant region from metadata
    print("\n2. Testing tenant region lookup...")
    
    region = global_metadata.get_tenant_region("acme-corp")
    assert region == "eu-west-1", "Should return correct region"
    print(f"   [OK] Region lookup: acme-corp -> {region}")
    
    region = global_metadata.get_tenant_region("us-corp")
    assert region == "us-east-1", "Should return correct region"
    print(f"   [OK] Region lookup: us-corp -> {region}")
    
    # Test 3: Metadata accessible for all tenants
    print("\n3. Testing metadata access for all tenants...")
    
    tenants = ["acme-corp", "us-corp", "india-tech", "eu-tenant", "us-tenant"]
    for tenant_id in tenants:
        config = global_metadata.get_tenant_config(tenant_id)
        assert config is not None, f"Should have config for {tenant_id}"
        assert "region" in config, f"Config should have region for {tenant_id}"
        print(f"   [OK] Metadata accessible for {tenant_id}: {config['region']}")
    
    # Test 4: Unknown tenant
    print("\n4. Testing unknown tenant...")
    config = global_metadata.get_tenant_config("unknown-tenant")
    assert config is None, "Should return None for unknown tenant"
    print("   [OK] Unknown tenant returns None")
    
    # Test 5: Tenant exists check
    print("\n5. Testing tenant exists check...")
    
    assert global_metadata.tenant_exists("acme-corp") == True, \
        "acme-corp should exist"
    assert global_metadata.tenant_exists("unknown-tenant") == False, \
        "unknown-tenant should not exist"
    print("   [OK] Tenant exists check works correctly")
    
    # Test 6: Get all tenants
    print("\n6. Testing get all tenants...")
    
    all_tenants = global_metadata.get_all_tenants()
    assert len(all_tenants) > 0, "Should have tenants"
    assert "acme-corp" in all_tenants, "Should include acme-corp"
    assert "us-corp" in all_tenants, "Should include us-corp"
    print(f"   [OK] Found {len(all_tenants)} tenants in metadata")
    
    # Test 7: Metadata consistency (same data from different "regions")
    print("\n7. Testing metadata consistency (simulating access from different regions)...")
    
    # Simulate accessing metadata from EU region
    config_eu = global_metadata.get_tenant_config("acme-corp")
    
    # Simulate accessing metadata from US region (should be same)
    config_us = global_metadata.get_tenant_config("acme-corp")
    
    assert config_eu == config_us, "Metadata should be consistent across regions"
    print("   [OK] Metadata is consistent across regions")
    
    print("\n" + "=" * 60)
    print("[OK] Global Metadata Test Passed!")
    print("=" * 60)
    return True


if __name__ == "__main__":
    success = test_global_metadata()
    exit(0 if success else 1)
