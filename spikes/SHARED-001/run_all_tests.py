"""
Run all tests for Multi-Region Data Residency Pattern spike.
"""
import sys
import os
from datetime import datetime

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tests.test_region_routing import test_region_routing
from tests.test_data_residency import test_data_residency
from tests.test_global_metadata import test_global_metadata
from tests.test_end_to_end import test_end_to_end


def run_all_tests():
    """Run all tests and generate summary report."""
    print("=" * 80)
    print("Multi-Region Data Residency Pattern - Comprehensive Test Suite")
    print("=" * 80)
    print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    results = {}
    start_time = datetime.now()
    
    # Test 1: Region Routing
    print("\n" + "=" * 80)
    print("TEST 1: Region Routing")
    print("=" * 80)
    try:
        test_start = datetime.now()
        results["region_routing"] = test_region_routing()
        test_duration = (datetime.now() - test_start).total_seconds()
        results["region_routing_duration"] = test_duration
    except Exception as e:
        print(f"[FAIL] Region Routing Test Failed: {e}")
        results["region_routing"] = False
        import traceback
        traceback.print_exc()
    
    # Test 2: Data Residency
    print("\n" + "=" * 80)
    print("TEST 2: Data Residency Enforcement")
    print("=" * 80)
    try:
        test_start = datetime.now()
        results["data_residency"] = test_data_residency()
        test_duration = (datetime.now() - test_start).total_seconds()
        results["data_residency_duration"] = test_duration
    except Exception as e:
        print(f"[FAIL] Data Residency Test Failed: {e}")
        results["data_residency"] = False
        import traceback
        traceback.print_exc()
    
    # Test 3: Global Metadata
    print("\n" + "=" * 80)
    print("TEST 3: Global Metadata Access")
    print("=" * 80)
    try:
        test_start = datetime.now()
        results["global_metadata"] = test_global_metadata()
        test_duration = (datetime.now() - test_start).total_seconds()
        results["global_metadata_duration"] = test_duration
    except Exception as e:
        print(f"[FAIL] Global Metadata Test Failed: {e}")
        results["global_metadata"] = False
        import traceback
        traceback.print_exc()
    
    # Test 4: End-to-End
    print("\n" + "=" * 80)
    print("TEST 4: End-to-End Flow")
    print("=" * 80)
    try:
        test_start = datetime.now()
        results["end_to_end"] = test_end_to_end()
        test_duration = (datetime.now() - test_start).total_seconds()
        results["end_to_end_duration"] = test_duration
    except Exception as e:
        print(f"[FAIL] End-to-End Test Failed: {e}")
        results["end_to_end"] = False
        import traceback
        traceback.print_exc()
    
    # Generate summary report
    total_duration = (datetime.now() - start_time).total_seconds()
    
    print("\n" + "=" * 80)
    print("TEST SUMMARY REPORT")
    print("=" * 80)
    print(f"Completed: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    print(f"{'Test':<40} {'Status':<15} {'Duration':<10}")
    print("-" * 80)
    
    test_names = {
        "region_routing": "Region Routing",
        "data_residency": "Data Residency Enforcement",
        "global_metadata": "Global Metadata Access",
        "end_to_end": "End-to-End Flow"
    }
    
    all_passed = True
    for test_key, test_name in test_names.items():
        status = results.get(test_key, False)
        duration = results.get(f"{test_key}_duration", 0)
        status_str = "[OK] PASSED" if status else "[FAIL] FAILED"
        duration_str = f"{duration:.2f}s"
        print(f"{test_name:<40} {status_str:<15} {duration_str:<10}")
        if not status:
            all_passed = False
    
    print("-" * 80)
    print(f"{'TOTAL':<40} {'':<15} {total_duration:.2f}s")
    print()
    
    # Acceptance Criteria Status
    print("=" * 80)
    print("ACCEPTANCE CRITERIA STATUS")
    print("=" * 80)
    
    criteria = {
        "Requests routed to correct region": results.get("region_routing", False),
        "Data never leaves designated region": results.get("data_residency", False),
        "Global metadata accessible cross-region": results.get("global_metadata", False),
        "End-to-end flow works correctly": results.get("end_to_end", False),
    }
    
    for criterion, passed in criteria.items():
        status = "[OK]" if passed else "[FAIL]"
        print(f"{status} {criterion}")
    
    print()
    
    if all_passed:
        print("=" * 80)
        print("[OK] ALL TESTS PASSED - Spike Complete!")
        print("=" * 80)
        return True
    else:
        print("=" * 80)
        print("[FAIL] SOME TESTS FAILED - Review results above")
        print("=" * 80)
        return False


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
