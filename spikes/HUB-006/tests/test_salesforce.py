"""
Test Suite for Salesforce Connector
Tests OAuth Password flow and Salesforce-specific filtering
"""
import unittest
from datetime import datetime

from hub import hub
from audit import audit_service, AuditEventType
from shim import auth_shim


class TestSalesforceOAuthPassword(unittest.TestCase):
    """Test Salesforce OAuth Password authentication flow"""
    
    def setUp(self):
        """Reset audit service before each test"""
        audit_service.events = []
    
    def test_oauth_password_token_exchange(self):
        """Verify OAuth Password flow generates proper tokens"""
        token = auth_shim.auth_handler.generate_token(
            connector_id="salesforce",
            tenant_id="acme-corp",
            region="us-east-1",
            operation="get_account"
        )
        
        # Verify token structure
        self.assertIn("access_token", token)
        self.assertEqual(token["token_type"], "Bearer")
        self.assertEqual(token["auth_strategy"], "oauth_password")
        self.assertIn("scope", token)
        self.assertIn("expires_at", token)
        self.assertIn("instance_url", token)
        
        # Verify no raw credentials
        self.assertNotIn("password", token)
        self.assertNotIn("client_secret", token)
        self.assertNotIn("security_token", token)
    
    def test_salesforce_get_account_flow(self):
        """Test complete flow: Hub → Gateway → Shim → Salesforce → Filter → Hub"""
        # Create workflow run
        run_id = hub.create_run(
            tenant_id="acme-corp",
            region="us-east-1",
            workflow_id="wf-001"
        )
        
        # Execute Salesforce step
        result = hub.execute_connector_step(
            run_id=run_id,
            connector_id="salesforce",
                operation="get_account",
                payload={
                    "account_id": "001"
                }
        )
        
        # Verify success
        self.assertTrue(result["success"])
        self.assertEqual(result["connector_id"], "salesforce")
        
        # Verify filtering applied
        self.assertIn("redaction_summary", result)
        
        # Verify sensitive fields were redacted
        filtered_data = result["filtered_data"]
        account = filtered_data.get("data", {})
        
        # Phone and Email should be redacted based on Salesforce config
        if "Owner" in account:
            owner = account["Owner"]
            # These should be filtered per salesforce config
            self.assertNotEqual(owner.get("Phone"), "555-987-6543")
            self.assertNotEqual(owner.get("Email"), "john.doe@salesforce.com")
    
    def test_salesforce_pii_filtering(self):
        """Test Salesforce-specific PII filtering rules"""
        # Mock response with PII
        response = {
            "success": True,
            "data": {
                "Id": "001",
                "Name": "Acme Corp",
                "Phone": "555-123-4567",
                "Email": "contact@acme.com",
                "Owner": {
                    "Name": "John Doe",
                    "Email": "john.doe@salesforce.com",
                    "Phone": "555-987-6543"
                }
            }
        }
        
        # Apply filtering
        filtered = auth_shim.response_filter.filter_response(
            response,
            connector_id="salesforce"
        )
        
        # Verify redaction summary
        self.assertIn("redaction_summary", filtered)
        summary = filtered["redaction_summary"]
        
        self.assertEqual(summary["connector_id"], "salesforce")
        self.assertGreater(summary["redaction_count"], 0)
        
        # Verify PII patterns detected
        if summary["pii_detected"]:
            self.assertIn("email", summary["pii_detected"])


class TestSalesforceAuditTrail(unittest.TestCase):
    """Test Salesforce audit events"""
    
    def setUp(self):
        """Reset audit service before each test"""
        audit_service.events = []
    
    def test_salesforce_audit_events(self):
        """Verify all boundary events are emitted for Salesforce"""
        # Create and execute run
        run_id = hub.create_run(
            tenant_id="acme-corp",
            region="us-east-1",
            workflow_id="wf-salesforce-001"
        )
        
        hub.execute_connector_step(
            run_id=run_id,
            connector_id="salesforce",
                operation="get_account",
                payload={"account_id": "001"}
        )
        
        # Verify event sequence
        event_types = [e["event_type"] for e in audit_service.events]
        
        required_events = [
            AuditEventType.HUB_REQUEST,
            AuditEventType.GATEWAY_REQUEST,
            AuditEventType.POLICY_CHECK,
            AuditEventType.SECRET_ACCESS,
            AuditEventType.SHIM_TOKEN_EXCHANGE,
            AuditEventType.SHIM_REQUEST,
            AuditEventType.CONNECTOR_REQUEST,
            AuditEventType.CONNECTOR_RESPONSE,
            AuditEventType.SHIM_FILTER_APPLIED,
            AuditEventType.SHIM_RESPONSE,
            AuditEventType.GATEWAY_RESPONSE,
            AuditEventType.HUB_RESPONSE,
        ]
        
        for required_event in required_events:
            self.assertIn(required_event.value, event_types,
                         f"Missing required event: {required_event}")
    
    def test_oauth_password_strategy_logged(self):
        """Verify OAuth Password strategy is logged in audit"""
        run_id = hub.create_run(
            tenant_id="test-tenant",
            region="us-west-2",
            workflow_id="wf-test"
        )
        
        hub.execute_connector_step(
            run_id=run_id,
            connector_id="salesforce",
                operation="query",
                payload={"query": "SELECT Id FROM Account"}
        )
        
        # Find token exchange event
        token_events = [
            e for e in audit_service.events
            if e["event_type"] == AuditEventType.SHIM_TOKEN_EXCHANGE.value
        ]
        
        self.assertGreater(len(token_events), 0)
        
        token_event = token_events[0]
        self.assertEqual(token_event["metadata"]["auth_strategy"], "oauth_password")
        self.assertEqual(token_event["metadata"]["token_type"], "Bearer")


class TestSalesforceQueryOperations(unittest.TestCase):
    """Test Salesforce SOQL query operations"""
    
    def setUp(self):
        """Reset audit service"""
        audit_service.events = []
    
    def test_soql_query_contacts(self):
        """Test SOQL query for contacts with PII filtering"""
        run_id = hub.create_run(
            tenant_id="acme-corp",
            region="us-east-1",
            workflow_id="wf-query"
        )
        
        result = hub.execute_connector_step(
            run_id=run_id,
            connector_id="salesforce",
                operation="query",
                payload={
                    "query": "SELECT Id, FirstName, LastName, Email, SSN FROM Contact"
                }
        )
        
        # Verify success
        self.assertTrue(result["success"])
        
        # Verify SSN is filtered (sensitive PII)
        filtered_data = result["filtered_data"]
        records = filtered_data.get("data", {}).get("records", [])
        
        for record in records:
            # SSN should be masked per Salesforce filtering config
            if "SSN" in record:
                self.assertNotIn("123-45-6789", str(record["SSN"]))
                self.assertNotIn("987-65-4321", str(record["SSN"]))


def run_salesforce_tests():
    """Run all Salesforce tests"""
    print("\n" + "="*80)
    print("SALESFORCE CONNECTOR TEST SUITE")
    print("="*80)
    print("\nAuth Strategy: OAuth 2.0 Password Grant")
    print("Filtering Config: config/filtering_rules.json (salesforce section)")
    print("="*80 + "\n")
    
    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Add test classes
    suite.addTests(loader.loadTestsFromTestCase(TestSalesforceOAuthPassword))
    suite.addTests(loader.loadTestsFromTestCase(TestSalesforceAuditTrail))
    suite.addTests(loader.loadTestsFromTestCase(TestSalesforceQueryOperations))
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    return result.wasSuccessful()


if __name__ == "__main__":
    success = run_salesforce_tests()
    exit(0 if success else 1)
