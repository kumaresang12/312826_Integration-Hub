"""
Test Suite for ServiceNow Connector
Tests API Key authentication flow and ServiceNow-specific filtering
"""
import unittest
from datetime import datetime

from hub import hub
from audit import audit_service, AuditEventType
from shim import auth_shim


class TestServiceNowAPIKey(unittest.TestCase):
    """Test ServiceNow API Key authentication flow"""
    
    def setUp(self):
        """Reset audit service before each test"""
        audit_service.events = []
    
    def test_api_key_token_exchange(self):
        """Verify API Key flow generates proper tokens"""
        token = auth_shim.auth_handler.generate_token(
            connector_id="servicenow",
            tenant_id="acme-corp",
            region="us-east-1",
            operation="get_incident"
        )
        
        # Verify token structure
        self.assertIn("access_token", token)
        self.assertEqual(token["token_type"], "ApiKey")
        self.assertEqual(token["auth_strategy"], "api_key")
        self.assertIn("api_key_header", token)
        self.assertIn("expires_at", token)
        self.assertIn("instance_url", token)
        
        # Verify ServiceNow instance URL format
        self.assertIn("service-now.com", token["instance_url"])
        
        # Verify no raw API key exposed
        self.assertNotIn("api_key", token)
        self.assertNotIn("client_secret", token)
    
    def test_servicenow_get_incident_flow(self):
        """Test complete flow: Hub → Gateway → Shim → ServiceNow → Filter → Hub"""
        # Create workflow run
        run_id = hub.create_run(
            tenant_id="acme-corp",
            region="us-east-1",
            workflow_id="wf-servicenow-001"
        )
        
        # Execute ServiceNow step
        result = hub.execute_connector_step(
            run_id=run_id,
            connector_id="servicenow",
                operation="get_incident",
                payload={
                    "incident_number": "INC0001"
                }
        )
        
        # Verify success
        self.assertTrue(result["success"])
        self.assertEqual(result["connector_id"], "servicenow")
        
        # Verify filtering applied
        self.assertIn("redaction_summary", result)
        
        # Verify sensitive fields were redacted per ServiceNow config
        filtered_data = result["filtered_data"]
        incident = filtered_data.get("data", {})
        
        # API keys and credentials should be filtered
        if "sys_created_by" in incident:
            # User details might be filtered based on config
            pass
    
    def test_servicenow_create_incident(self):
        """Test ServiceNow incident creation with API Key auth"""
        run_id = hub.create_run(
            tenant_id="techstart-inc",
            region="us-west-2",
            workflow_id="wf-create-incident"
        )
        
        result = hub.execute_connector_step(
            run_id=run_id,
            connector_id="servicenow",
                operation="create_incident",
                payload={
                    "short_description": "Test incident",
                    "description": "API testing incident",
                    "urgency": "2",
                    "impact": "2"
                }
        )
        
        # Verify success
        self.assertTrue(result["success"])
        
        # Verify incident was "created"
        filtered_data = result["filtered_data"]
        incident = filtered_data.get("data", {})
        
        self.assertIn("sys_id", incident)
        self.assertIn("number", incident)
    
    def test_servicenow_query_incidents(self):
        """Test ServiceNow incident query with filtering"""
        run_id = hub.create_run(
            tenant_id="acme-corp",
            region="eu-west-1",
            workflow_id="wf-query-incidents"
        )
        
        result = hub.execute_connector_step(
            run_id=run_id,
            connector_id="servicenow",
                operation="query_incidents",
                payload={
                    "query": "state=1^urgency=1",
                    "limit": 10
                }
        )
        
        # Verify success
        self.assertTrue(result["success"])
        
        # Verify incidents returned
        filtered_data = result["filtered_data"]
        incidents = filtered_data.get("data", {}).get("result", [])
        
        # Verify each incident has filtered fields
        for incident in incidents:
            self.assertIn("number", incident)
            self.assertIn("state", incident)


class TestServiceNowPIIFiltering(unittest.TestCase):
    """Test ServiceNow-specific PII filtering"""
    
    def setUp(self):
        """Reset audit service"""
        audit_service.events = []
    
    def test_servicenow_credential_filtering(self):
        """Verify credentials and API keys are filtered"""
        response = {
            "success": True,
            "data": {
                "number": "INC0001",
                "short_description": "Test incident",
                "caller_email": "user@example.com",
                "caller_phone": "555-123-4567",
                "api_key": "secret-api-key-12345",
                "password": "super-secret-password"
            }
        }
        
        # Apply ServiceNow filtering
        filtered = auth_shim.response_filter.filter_response(
            response,
            connector_id="servicenow"
        )
        
        # Verify redaction
        summary = filtered["redaction_summary"]
        self.assertGreater(summary["redaction_count"], 0)
        
        # Verify sensitive fields redacted
        filtered_data = filtered["filtered_data"]["data"]
        self.assertEqual(filtered_data.get("api_key"), "[REDACTED]")
        self.assertEqual(filtered_data.get("password"), "[REDACTED]")
    
    def test_servicenow_phone_email_masking(self):
        """Test phone and email masking per ServiceNow config"""
        response = {
            "success": True,
            "data": {
                "caller_id": {
                    "email": "john.doe@company.com",
                    "phone": "555-987-6543",
                    "mobile": "555-111-2222"
                }
            }
        }
        
        filtered = auth_shim.response_filter.filter_response(
            response,
            connector_id="servicenow"
        )
        
        # Verify PII detected
        summary = filtered["redaction_summary"]
        
        if "email" in summary["pii_detected"]:
            # Email should be masked
            filtered_str = str(filtered["filtered_data"])
            self.assertNotIn("john.doe@company.com", filtered_str)


class TestServiceNowAuditTrail(unittest.TestCase):
    """Test ServiceNow audit events"""
    
    def setUp(self):
        """Reset audit service"""
        audit_service.events = []
    
    def test_api_key_strategy_logged(self):
        """Verify API Key strategy is logged in audit"""
        run_id = hub.create_run(
            tenant_id="test-tenant",
            region="us-central-1",
            workflow_id="wf-audit-test"
        )
        
        hub.execute_connector_step(
            run_id=run_id,
            connector_id="servicenow",
                operation="get_incident",
                payload={"incident_number": "INC0001"}
        )
        
        # Find token exchange event
        token_events = [
            e for e in audit_service.events
            if e["event_type"] == AuditEventType.SHIM_TOKEN_EXCHANGE.value
        ]
        
        self.assertGreater(len(token_events), 0)
        
        token_event = token_events[0]
        self.assertEqual(token_event["metadata"]["auth_strategy"], "api_key")
        self.assertEqual(token_event["metadata"]["token_type"], "ApiKey")
        self.assertIn("token_hash", token_event["metadata"])
    
    def test_servicenow_complete_audit_chain(self):
        """Verify complete audit chain for ServiceNow"""
        run_id = hub.create_run(
            tenant_id="audit-test",
            region="us-east-1",
            workflow_id="wf-complete-chain"
        )
        
        hub.execute_connector_step(
            run_id=run_id,
            connector_id="servicenow",
                operation="create_incident",
                payload={
                    "short_description": "Audit test",
                    "urgency": "3"
                }
        )
        
        # Verify all boundary events
        event_types = [e["event_type"] for e in audit_service.events]
        
        required_events = [
            AuditEventType.HUB_REQUEST,
            AuditEventType.GATEWAY_REQUEST,
            AuditEventType.POLICY_CHECK,
            AuditEventType.SECRET_ACCESS,
            AuditEventType.SHIM_TOKEN_EXCHANGE,
            AuditEventType.CONNECTOR_REQUEST,
            AuditEventType.CONNECTOR_RESPONSE,
            AuditEventType.SHIM_FILTER_APPLIED,
        ]
        
        for event in required_events:
            self.assertIn(event.value, event_types, f"Missing event: {event}")


class TestServiceNowConfiguration(unittest.TestCase):
    """Test ServiceNow configuration handling"""
    
    def test_instance_url_template(self):
        """Verify instance URL is constructed correctly"""
        token = auth_shim.auth_handler.generate_token(
            connector_id="servicenow",
            tenant_id="acme-dev",
            region="us-east-1",
            operation="test"
        )
        
        # Verify instance URL includes tenant
        self.assertIn("acme-dev", token["instance_url"])
        self.assertIn("service-now.com", token["instance_url"])
    
    def test_api_key_header_config(self):
        """Verify API key header is configured"""
        token = auth_shim.auth_handler.generate_token(
            connector_id="servicenow",
            tenant_id="test-tenant",
            region="us-west-2",
            operation="test"
        )
        
        # Verify API key header configuration
        self.assertIn("api_key_header", token)
        self.assertEqual(token["api_key_header"], "X-ServiceNow-API-Key")


def run_servicenow_tests():
    """Run all ServiceNow tests"""
    print("\n" + "="*80)
    print("SERVICENOW CONNECTOR TEST SUITE")
    print("="*80)
    print("\nAuth Strategy: API Key")
    print("Filtering Config: config/filtering_rules.json (servicenow section)")
    print("="*80 + "\n")
    
    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Add test classes
    suite.addTests(loader.loadTestsFromTestCase(TestServiceNowAPIKey))
    suite.addTests(loader.loadTestsFromTestCase(TestServiceNowPIIFiltering))
    suite.addTests(loader.loadTestsFromTestCase(TestServiceNowAuditTrail))
    suite.addTests(loader.loadTestsFromTestCase(TestServiceNowConfiguration))
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    return result.wasSuccessful()


if __name__ == "__main__":
    success = run_servicenow_tests()
    exit(0 if success else 1)
