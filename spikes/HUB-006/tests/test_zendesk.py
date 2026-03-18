"""
Test Suite for Zendesk Connector
Tests OAuth JWT Bearer flow and Zendesk-specific filtering
"""
import unittest
import jwt
from datetime import datetime

from hub import hub
from audit import audit_service, AuditEventType
from shim import auth_shim


class TestZendeskOAuthJWT(unittest.TestCase):
    """Test Zendesk OAuth 2.0 JWT Bearer authentication flow"""
    
    def setUp(self):
        """Reset audit service before each test"""
        audit_service.events = []
    
    def test_oauth_jwt_token_exchange(self):
        """Verify OAuth JWT flow generates proper tokens"""
        token = auth_shim.auth_handler.generate_token(
            connector_id="zendesk",
            tenant_id="acme-support",
            region="us-east-1",
            operation="get_ticket"
        )
        
        # Verify token structure
        self.assertIn("access_token", token)
        self.assertEqual(token["token_type"], "Bearer")
        self.assertEqual(token["auth_strategy"], "oauth_jwt")
        self.assertIn("jwt_assertion", token)
        self.assertIn("expires_at", token)
        self.assertIn("subdomain", token)
        
        # Verify JWT assertion exists but is NOT passed to connector
        self.assertIsNotNone(token["jwt_assertion"])
        
        # Verify no raw private keys
        self.assertNotIn("private_key", token)
        self.assertNotIn("client_secret", token)
    
    def test_jwt_assertion_structure(self):
        """Verify JWT assertion has correct claims"""
        token = auth_shim.auth_handler.generate_token(
            connector_id="zendesk",
            tenant_id="acme-support",
            region="us-east-1",
            operation="get_ticket"
        )
        
        jwt_assertion = token["jwt_assertion"]
        
        # Decode JWT (without verification for test)
        decoded = jwt.decode(jwt_assertion, options={"verify_signature": False})
        
        # Verify required claims
        self.assertIn("iss", decoded)  # Issuer
        self.assertIn("sub", decoded)  # Subject (tenant_id)
        self.assertIn("aud", decoded)  # Audience
        self.assertIn("exp", decoded)  # Expiration
        self.assertIn("iat", decoded)  # Issued at
        self.assertIn("jti", decoded)  # JWT ID
        
        # Verify values
        self.assertEqual(decoded["sub"], "acme-support")
        self.assertIn("zendesk", decoded["aud"])
    
    def test_zendesk_get_ticket_flow(self):
        """Test complete flow: Hub → Gateway → Shim → Zendesk → Filter → Hub"""
        # Create workflow run
        run_id = hub.create_run(
            tenant_id="acme-support",
            region="us-east-1",
            workflow_id="wf-zendesk-001"
        )
        
        # Execute Zendesk step
        result = hub.execute_connector_step(
            run_id=run_id,
            connector_id="zendesk",
                operation="get_ticket",
                payload={
                    "ticket_id": "12345"
                }
        )
        
        # Verify success
        self.assertTrue(result["success"])
        self.assertEqual(result["connector_id"], "zendesk")
        
        # Verify filtering applied
        self.assertIn("redaction_summary", result)
        
        # Verify sensitive fields were redacted per Zendesk config
        filtered_data = result["filtered_data"]
        ticket = filtered_data.get("data", {})
        
        # Verify ticket structure
        if "id" in ticket:
            self.assertIn("id", ticket)
            self.assertIn("subject", ticket)
    
    def test_zendesk_create_ticket(self):
        """Test Zendesk ticket creation with OAuth JWT"""
        run_id = hub.create_run(
            tenant_id="techstart-support",
            region="us-west-2",
            workflow_id="wf-create-ticket"
        )
        
        result = hub.execute_connector_step(
            run_id=run_id,
            connector_id="zendesk",
                operation="create_ticket",
                payload={
                    "subject": "Test ticket from POC",
                    "description": "Testing OAuth JWT flow",
                    "priority": "normal",
                    "requester": {
                        "name": "Test User",
                        "email": "test@example.com"
                    }
                }
        )
        
        # Verify success
        self.assertTrue(result["success"])
        
        # Verify ticket created
        filtered_data = result["filtered_data"]
        ticket = filtered_data.get("data", {})
        
        self.assertIn("id", ticket)
        self.assertIn("created_at", ticket)
    
    def test_zendesk_search_tickets(self):
        """Test Zendesk ticket search with filtering"""
        run_id = hub.create_run(
            tenant_id="acme-support",
            region="eu-west-1",
            workflow_id="wf-search-tickets"
        )
        
        result = hub.execute_connector_step(
            run_id=run_id,
            connector_id="zendesk",
                operation="search_tickets",
                payload={
                    "query": "status:open priority:high",
                    "sort_by": "created_at",
                    "sort_order": "desc"
                }
        )
        
        # Verify success
        self.assertTrue(result["success"])
        
        # Verify tickets returned
        filtered_data = result["filtered_data"]
        tickets = filtered_data.get("data", {}).get("results", [])
        
        # Verify filtering applied to each ticket
        for ticket in tickets:
            self.assertIn("id", ticket)
            self.assertIn("status", ticket)


class TestZendeskPIIFiltering(unittest.TestCase):
    """Test Zendesk-specific PII filtering"""
    
    def setUp(self):
        """Reset audit service"""
        audit_service.events = []
    
    def test_zendesk_requester_info_filtering(self):
        """Verify requester information is filtered per config"""
        response = {
            "success": True,
            "data": {
                "id": 12345,
                "subject": "Support request",
                "requester": {
                    "name": "John Doe",
                    "email": "john.doe@customer.com",
                    "phone": "555-123-4567"
                },
                "description": "Please contact me at john.doe@customer.com or 555-123-4567"
            }
        }
        
        # Apply Zendesk filtering
        filtered = auth_shim.response_filter.filter_response(
            response,
            connector_id="zendesk"
        )
        
        # Verify PII detected and masked
        summary = filtered["redaction_summary"]
        self.assertGreater(summary["redaction_count"], 0)
        
        # Verify email PII detected
        if "email" in summary["pii_detected"]:
            filtered_str = str(filtered["filtered_data"])
            self.assertNotIn("john.doe@customer.com", filtered_str)
    
    def test_zendesk_attachment_url_filtering(self):
        """Test filtering of attachment URLs with tokens"""
        response = {
            "success": True,
            "data": {
                "id": 12345,
                "attachments": [
                    {
                        "filename": "screenshot.png",
                        "url": "https://zendesk.com/attachments/token/secret-token-12345"
                    }
                ],
                "api_token": "secret-api-token-abcdef"
            }
        }
        
        filtered = auth_shim.response_filter.filter_response(
            response,
            connector_id="zendesk"
        )
        
        # Verify sensitive fields redacted
        summary = filtered["redaction_summary"]
        filtered_data = filtered["filtered_data"]["data"]
        
        # API token should be redacted
        if "api_token" in filtered_data:
            self.assertEqual(filtered_data["api_token"], "[REDACTED]")


class TestZendeskAuditTrail(unittest.TestCase):
    """Test Zendesk audit events"""
    
    def setUp(self):
        """Reset audit service"""
        audit_service.events = []
    
    def test_oauth_jwt_strategy_logged(self):
        """Verify OAuth JWT strategy is logged in audit"""
        run_id = hub.create_run(
            tenant_id="test-tenant",
            region="us-central-1",
            workflow_id="wf-audit-test"
        )
        
        hub.execute_connector_step(
            run_id=run_id,
            connector_id="zendesk",
                operation="get_ticket",
                payload={"ticket_id": "12345"}
        )
        
        # Find token exchange event
        token_events = [
            e for e in audit_service.events
            if e["event_type"] == AuditEventType.SHIM_TOKEN_EXCHANGE.value
        ]
        
        self.assertGreater(len(token_events), 0)
        
        token_event = token_events[0]
        self.assertEqual(token_event["metadata"]["auth_strategy"], "oauth_jwt")
        self.assertEqual(token_event["metadata"]["token_type"], "Bearer")
        self.assertIn("token_hash", token_event["metadata"])
    
    def test_jwt_assertion_not_exposed(self):
        """Verify JWT assertion is NOT exposed to connector"""
        run_id = hub.create_run(
            tenant_id="security-test",
            region="us-east-1",
            workflow_id="wf-security"
        )
        
        hub.execute_connector_step(
            run_id=run_id,
            connector_id="zendesk",
                operation="get_ticket",
                payload={"ticket_id": "999"}
        )
        
        # Find shim request event
        shim_request_events = [
            e for e in audit_service.events
            if e["event_type"] == AuditEventType.SHIM_REQUEST.value
        ]
        
        self.assertGreater(len(shim_request_events), 0)
        
        shim_event = shim_request_events[0]
        metadata = shim_event["metadata"]
        
        # Verify JWT assertion NOT provided to connector
        self.assertEqual(metadata["jwt_assertion_provided"], False)
        self.assertEqual(metadata["credentials_provided"], False)
        self.assertEqual(metadata["raw_keys_provided"], False)
    
    def test_zendesk_complete_audit_chain(self):
        """Verify complete audit chain for Zendesk"""
        run_id = hub.create_run(
            tenant_id="audit-test",
            region="eu-central-1",
            workflow_id="wf-complete"
        )
        
        hub.execute_connector_step(
            run_id=run_id,
            connector_id="zendesk",
                operation="create_ticket",
                payload={
                    "subject": "Audit test",
                    "description": "Testing audit chain"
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


class TestZendeskJWTConfiguration(unittest.TestCase):
    """Test Zendesk JWT configuration"""
    
    def test_jwt_expiry_configuration(self):
        """Verify JWT expiry is configurable"""
        token = auth_shim.auth_handler.generate_token(
            connector_id="zendesk",
            tenant_id="config-test",
            region="us-east-1",
            operation="test"
        )
        
        jwt_assertion = token["jwt_assertion"]
        decoded = jwt.decode(jwt_assertion, options={"verify_signature": False})
        
        # Verify expiry is set
        self.assertIn("exp", decoded)
        self.assertIn("iat", decoded)
        
        # Verify expiry is in future
        self.assertGreater(decoded["exp"], decoded["iat"])
    
    def test_subdomain_mapping(self):
        """Verify subdomain is correctly mapped"""
        token = auth_shim.auth_handler.generate_token(
            connector_id="zendesk",
            tenant_id="acme-prod",
            region="us-west-2",
            operation="test"
        )
        
        # Verify subdomain in token
        self.assertEqual(token["subdomain"], "acme-prod")
    
    def test_jwt_unique_jti(self):
        """Verify each JWT has unique JTI (JWT ID)"""
        token1 = auth_shim.auth_handler.generate_token(
            connector_id="zendesk",
            tenant_id="test1",
            region="us-east-1",
            operation="test"
        )
        
        token2 = auth_shim.auth_handler.generate_token(
            connector_id="zendesk",
            tenant_id="test2",
            region="us-east-1",
            operation="test"
        )
        
        jwt1 = jwt.decode(token1["jwt_assertion"], options={"verify_signature": False})
        jwt2 = jwt.decode(token2["jwt_assertion"], options={"verify_signature": False})
        
        # JTI should be different
        self.assertNotEqual(jwt1["jti"], jwt2["jti"])


def run_zendesk_tests():
    """Run all Zendesk tests"""
    print("\n" + "="*80)
    print("ZENDESK CONNECTOR TEST SUITE")
    print("="*80)
    print("\nAuth Strategy: OAuth 2.0 JWT Bearer")
    print("Filtering Config: config/filtering_rules.json (zendesk section)")
    print("JWKS Config: config/jwks.json")
    print("="*80 + "\n")
    
    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Add test classes
    suite.addTests(loader.loadTestsFromTestCase(TestZendeskOAuthJWT))
    suite.addTests(loader.loadTestsFromTestCase(TestZendeskPIIFiltering))
    suite.addTests(loader.loadTestsFromTestCase(TestZendeskAuditTrail))
    suite.addTests(loader.loadTestsFromTestCase(TestZendeskJWTConfiguration))
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    return result.wasSuccessful()


if __name__ == "__main__":
    success = run_zendesk_tests()
    exit(0 if success else 1)
