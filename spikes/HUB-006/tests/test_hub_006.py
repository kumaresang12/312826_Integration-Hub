"""
Test Suite for HUB-006 POC
Validates acceptance criteria and security properties
"""
import unittest
from hub import hub
from gateway import gateway
from audit import audit_service, AuditEventType
from policy import opa_engine, PolicyDecision
from vault import vault_service
from shim import auth_shim


class TestTokenExchange(unittest.TestCase):
    """Test token exchange without exposing secrets"""
    
    def test_token_generated_with_vault_credentials(self):
        """Verify short-lived token is generated from Vault credentials"""
        token = vault_service.generate_short_lived_token(
            tenant_id="tenant-123",
            region="us-east-1",
            connector_id="salesforce",
            operation="query",
            ttl_seconds=300
        )
        
        self.assertIsNotNone(token)
        self.assertIn("access_token", token)
        self.assertIn("expires_at", token)
        self.assertIn("scope", token)
        self.assertEqual(token["scope"], "salesforce:query")
    
    def test_credentials_not_exposed_to_connector(self):
        """Verify connector receives token, NOT raw credentials"""
        run_id = hub.create_run(
            tenant_id="tenant-123",
            region="us-east-1",
            workflow_id="test-workflow"
        )
        
        result = hub.execute_connector_step(
            run_id=run_id,
            connector_id="salesforce",
            operation="query",
            payload={"query": "SELECT Id FROM Account"}
        )
        
        self.assertTrue(result.get("success"))
        
        # Verify no credentials in audit trail
        run = hub.runs[run_id]
        events = audit_service.get_events_by_trace(run["trace_id"])
        
        for event in events:
            event_str = str(event)
            self.assertNotIn("client_secret", event_str.lower())
            self.assertNotIn("password", event_str.lower())
    
    def test_token_hash_logged_not_actual_token(self):
        """Verify only token hash is logged, not actual token"""
        run_id = hub.create_run(
            tenant_id="tenant-123",
            region="us-east-1",
            workflow_id="test-workflow"
        )
        
        result = hub.execute_connector_step(
            run_id=run_id,
            connector_id="salesforce",
            operation="query",
            payload={"query": "SELECT Id FROM Account"}
        )
        
        run = hub.runs[run_id]
        token_events = [
            e for e in audit_service.get_events_by_trace(run["trace_id"])
            if e["event_type"] == AuditEventType.SHIM_TOKEN_EXCHANG.valueE.value
        ]
        
        self.assertGreater(len(token_events), 0)
        
        for event in token_events:
            self.assertIn("token_hash", event["metadata"])
            self.assertNotIn("access_token", event["metadata"])


class TestPolicyEnforcement(unittest.TestCase):
    """Test OPA policy checks before invocation"""
    
    def test_deny_by_default(self):
        """Verify deny-by-default for tenant without policy"""
        decision = opa_engine.check_policy(
            tenant_id="unknown-tenant",
            region="us-east-1",
            connector_id="salesforce",
            operation="query",
            classification="confidential"
        )
        
        self.assertEqual(decision["decision"], PolicyDecision.DENY.value)
        self.assertEqual(decision["reason"], "no_tenant_policy")
    
    def test_allowed_operation_passes(self):
        """Verify allowed operation passes policy check"""
        decision = opa_engine.check_policy(
            tenant_id="tenant-123",
            region="us-east-1",
            connector_id="salesforce",
            operation="query",
            classification="confidential"
        )
        
        self.assertEqual(decision["decision"], PolicyDecision.ALLOW.value)
    
    def test_denied_operation_blocked(self):
        """Verify denied operation is blocked"""
        decision = opa_engine.check_policy(
            tenant_id="tenant-123",
            region="us-east-1",
            connector_id="salesforce",
            operation="delete_all",  # Not in allowlist
            classification="confidential"
        )
        
        self.assertEqual(decision["decision"], PolicyDecision.DENY.value)
    
    def test_unauthorized_connector_blocked(self):
        """Verify unauthorized connector is blocked"""
        decision = opa_engine.check_policy(
            tenant_id="tenant-123",
            region="us-east-1",
            connector_id="unauthorized-connector",
            operation="any",
            classification="confidential"
        )
        
        self.assertEqual(decision["decision"], PolicyDecision.DENY.value)
        self.assertEqual(decision["reason"], "connector_not_allowed")
    
    def test_policy_denial_prevents_invocation(self):
        """Verify policy denial prevents connector invocation"""
        run_id = hub.create_run(
            tenant_id="tenant-123",
            region="us-east-1",
            workflow_id="test-workflow"
        )
        
        result = hub.execute_connector_step(
            run_id=run_id,
            connector_id="salesforce",
            operation="delete_all",  # Not allowed
            payload={}
        )
        
        self.assertFalse(result.get("success"))
        self.assertEqual(result.get("error"), "policy_denied")
        
        # Verify connector was NOT invoked
        run = hub.runs[run_id]
        events = audit_service.get_events_by_trace(run["trace_id"])
        connector_events = [
            e for e in events
            if e["event_type"] == AuditEventType.CONNECTOR_REQUES.valueT.value
        ]
        
        self.assertEqual(len(connector_events), 0)


class TestResponseFiltering(unittest.TestCase):
    """Test response filtering at shim layer"""
    
    def test_pii_detected_and_masked(self):
        """Verify PII is detected and masked"""
        run_id = hub.create_run(
            tenant_id="tenant-123",
            region="us-east-1",
            workflow_id="test-workflow"
        )
        
        result = hub.execute_connector_step(
            run_id=run_id,
            connector_id="salesforce",
            operation="list_contacts",
            payload={}
        )
        
        self.assertTrue(result.get("success"))
        
        # Check redaction summary
        redaction = result["metadata"]["redaction_summary"]
        self.assertGreater(redaction["redaction_count"], 0)
        self.assertIn("ssn", redaction["pii_detected"])
    
    def test_sensitive_fields_redacted(self):
        """Verify sensitive field names are redacted"""
        response = {
            "user": {
                "name": "John",
                "password": "secret123",
                "api_key": "key123"
            }
        }
        
        filtered = auth_shim.response_filter.filter_response(response)
        
        self.assertEqual(filtered["filtered_data"]["user"]["password"], "[REDACTED]")
        self.assertEqual(filtered["filtered_data"]["user"]["api_key"], "[REDACTED]")
        self.assertEqual(filtered["filtered_data"]["user"]["name"], "John")
    
    def test_ssn_masked_in_strings(self):
        """Verify SSN patterns are masked"""
        response = {
            "text": "SSN: 123-45-6789"
        }
        
        filtered = auth_shim.response_filter.filter_response(response)
        
        self.assertNotIn("123-45-6789", filtered["filtered_data"]["text"])
        self.assertIn("XXX-XX-XXXX", filtered["filtered_data"]["text"])
    
    def test_email_masked(self):
        """Verify email addresses are masked"""
        response = {
            "email": "user@example.com"
        }
        
        filtered = auth_shim.response_filter.filter_response(response)
        
        self.assertNotIn("user@example.com", str(filtered["filtered_data"]))


class TestAuditTrail(unittest.TestCase):
    """Test audit events at all boundaries"""
    
    def test_all_boundary_events_emitted(self):
        """Verify events emitted at each boundary"""
        run_id = hub.create_run(
            tenant_id="tenant-123",
            region="us-east-1",
            workflow_id="test-workflow"
        )
        
        result = hub.execute_connector_step(
            run_id=run_id,
            connector_id="salesforce",
            operation="query",
            payload={"query": "SELECT Id FROM Account"}
        )
        
        run = hub.runs[run_id]
        events = audit_service.get_events_by_trace(run["trace_id"])
        event_types = {e["event_type"] for e in events}
        
        # Verify required events
        required = {
            AuditEventType.HUB_REQUEST.value,
            AuditEventType.GATEWAY_REQUEST.value,
            AuditEventType.POLICY_CHECK.value,
            AuditEventType.SHIM_TOKEN_EXCHANGE.value,
            AuditEventType.SHIM_REQUEST.value,
            AuditEventType.CONNECTOR_REQUEST.value,
            AuditEventType.CONNECTOR_RESPONSE.value,
            AuditEventType.SHIM_RESPONSE.value,
            AuditEventType.GATEWAY_RESPONSE.value,
            AuditEventType.HUB_RESPONSE.value,
        }
        
        self.assertTrue(required.issubset(event_types))
    
    def test_audit_completeness_validation(self):
        """Verify audit completeness check works"""
        run_id = hub.create_run(
            tenant_id="tenant-123",
            region="us-east-1",
            workflow_id="test-workflow"
        )
        
        result = hub.execute_connector_step(
            run_id=run_id,
            connector_id="salesforce",
            operation="query",
            payload={"query": "SELECT Id FROM Account"}
        )
        
        run = hub.runs[run_id]
        completeness = audit_service.verify_audit_completeness(run["trace_id"])
        
        self.assertTrue(completeness["complete"])
        self.assertTrue(completeness["has_policy_check"])
        self.assertTrue(completeness["has_token_exchange"])
    
    def test_evidence_report_generation(self):
        """Verify evidence report can be generated"""
        run_id = hub.create_run(
            tenant_id="tenant-123",
            region="us-east-1",
            workflow_id="test-workflow"
        )
        
        result = hub.execute_connector_step(
            run_id=run_id,
            connector_id="salesforce",
            operation="query",
            payload={"query": "SELECT Id FROM Account"}
        )
        
        evidence = audit_service.generate_evidence_report("tenant-123")
        
        self.assertGreater(evidence["summary"]["policy_checks_performed"], 0)
        self.assertGreater(evidence["summary"]["token_exchanges"], 0)
        self.assertTrue(evidence["evidence"]["secrets_never_exposed"])


class TestResidency(unittest.TestCase):
    """Test residency enforcement"""
    
    def test_residency_check_passes_same_region(self):
        """Verify residency check passes when regions match"""
        decision = opa_engine.check_residency(
            tenant_id="tenant-123",
            tenant_region="us-east-1",
            execution_region="us-east-1"
        )
        
        self.assertEqual(decision["decision"], PolicyDecision.ALLOW.value)
    
    def test_residency_check_fails_different_region(self):
        """Verify residency check fails when regions differ"""
        decision = opa_engine.check_residency(
            tenant_id="tenant-123",
            tenant_region="us-east-1",
            execution_region="eu-west-1"
        )
        
        self.assertEqual(decision["decision"], PolicyDecision.DENY.value)
        self.assertEqual(decision["reason"], "residency_violation")


def run_tests():
    """Run all tests"""
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    suite.addTests(loader.loadTestsFromTestCase(TestTokenExchange))
    suite.addTests(loader.loadTestsFromTestCase(TestPolicyEnforcement))
    suite.addTests(loader.loadTestsFromTestCase(TestResponseFiltering))
    suite.addTests(loader.loadTestsFromTestCase(TestAuditTrail))
    suite.addTests(loader.loadTestsFromTestCase(TestResidency))
    
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    return result.wasSuccessful()


if __name__ == "__main__":
    run_tests()
