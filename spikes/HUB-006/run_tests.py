"""
Master Test Runner for HUB-006 POC
Runs all connector-specific test suites
"""
import sys
import unittest
from datetime import datetime

# Import test modules
from tests.test_salesforce import run_salesforce_tests
from tests.test_servicenow import run_servicenow_tests
from tests.test_zendesk import run_zendesk_tests
from audit import audit_service


def print_banner(text, char="="):
    """Print a formatted banner"""
    width = 80
    print("\n" + char * width)
    print(text.center(width))
    print(char * width + "\n")


def run_all_tests():
    """Run all connector test suites"""
    print_banner("HUB-006 POC: COMPREHENSIVE TEST SUITE", "=")
    print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("\nTesting Configuration-Driven Auth Shim Pattern")
    print("- Salesforce: OAuth 2.0 Password Grant")
    print("- ServiceNow: API Key Authentication")
    print("- Zendesk: OAuth 2.0 JWT Bearer")
    print("\n" + "="*80)
    
    results = {}
    
    # Run Salesforce tests
    try:
        results["salesforce"] = run_salesforce_tests()
    except Exception as e:
        print(f"\n❌ Salesforce tests failed with exception: {e}")
        results["salesforce"] = False
    
    # Run ServiceNow tests
    try:
        results["servicenow"] = run_servicenow_tests()
    except Exception as e:
        print(f"\n❌ ServiceNow tests failed with exception: {e}")
        results["servicenow"] = False
    
    # Run Zendesk tests
    try:
        results["zendesk"] = run_zendesk_tests()
    except Exception as e:
        print(f"\n❌ Zendesk tests failed with exception: {e}")
        results["zendesk"] = False
    
    # Print summary
    print_banner("TEST SUMMARY", "=")
    
    total_suites = len(results)
    passed_suites = sum(1 for v in results.values() if v)
    
    for connector, passed in results.items():
        status = "PASSED" if passed else "FAILED"  # Remove emojis
        print(f"{connector.upper():20s}: {status}")
    
    print("\n" + "-"*80)
    print(f"Total Suites: {total_suites}")
    print(f"Passed: {passed_suites}")
    print(f"Failed: {total_suites - passed_suites}")
    
    all_passed = all(results.values())
    
    if all_passed:
        print("\n[SUCCESS] ALL TEST SUITES PASSED!")
    else:
        print("\n[FAILED] SOME TEST SUITES FAILED!")
    
    print("\n" + "="*80)
    print(f"Completed: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*80 + "\n")
    
    # Export audit events to JSON
    print("Exporting audit events to JSON...")
    export_result = audit_service.export_to_json("tests/output")
    print(f"✓ Created {export_result['files_created']['trace_count']} trace files")
    print(f"✓ Created {export_result['files_created']['event_type_count']} event type files")
    print(f"✓ Total events: {audit_service.get_statistics()['total_events']}")
    print(f"✓ Output directory: {export_result['output_dir']}/")
    print("\n")
    
    return all_passed


def run_specific_connector(connector: str):
    """Run tests for a specific connector"""
    connector_lower = connector.lower()
    
    if connector_lower == "salesforce":
        return run_salesforce_tests()
    elif connector_lower == "servicenow":
        return run_servicenow_tests()
    elif connector_lower == "zendesk":
        return run_zendesk_tests()
    else:
        print(f"❌ Unknown connector: {connector}")
        print("Available connectors: salesforce, servicenow, zendesk")
        return False


if __name__ == "__main__":
    if len(sys.argv) > 1:
        # Run specific connector tests
        connector = sys.argv[1]
        print(f"\nRunning tests for {connector.upper()} only...\n")
        success = run_specific_connector(connector)
    else:
        # Run all tests
        success = run_all_tests()
    
    sys.exit(0 if success else 1)
