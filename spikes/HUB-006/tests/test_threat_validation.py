"""
Test Threat Model Validation
Tests automated security threat detection for Salesforce connector.
"""
import unittest
from shim.auth_shim import AuthShim
from shim.threat_validator import threat_validator, ThreatLevel
from audit import audit_service


class TestThreatValidation(unittest.TestCase):
    """Test threat model validation"""
    
    def setUp(self):
        """Reset state before each test"""
        # Clear threat validator state
        threat_validator.request_counts.clear()
        threat_validator.blocked_ips.clear()
        threat_validator.baseline_patterns.clear()
        
        self.auth_shim = AuthShim()
    
    def test_sql_injection_detection(self):
        """Test SQL injection attempt is blocked"""
        # Arrange
        malicious_payload = {
            "query": "SELECT * FROM Account WHERE Name='Acme' OR 1=1--",
            "_client_ip": "192.168.1.100"
        }
        
        # Act & Assert
        with self.assertRaises(Exception) as context:
            self.auth_shim.prepare_connector_request(
                tenant_id="test-tenant",
                region="us-east-1",
                connector_id="salesforce",
                operation="query",
                payload=malicious_payload,
                trace_id="trace-sql-injection",
                run_id="run-001"
            )
        
        self.assertIn("Security validation failed", str(context.exception))
        self.assertIn("SQL injection", str(context.exception))
    
    def test_xss_detection(self):
        """Test XSS attempt is blocked"""
        # Arrange
        malicious_payload = {
            "lead": {
                "FirstName": "Test",
                "LastName": "<script>alert('XSS')</script>",
                "Email": "test@example.com"
            },
            "_client_ip": "192.168.1.101"
        }
        
        # Act & Assert
        with self.assertRaises(Exception) as context:
            self.auth_shim.prepare_connector_request(
                tenant_id="test-tenant",
                region="us-east-1",
                connector_id="salesforce",
                operation="create_lead",
                payload=malicious_payload,
                trace_id="trace-xss",
                run_id="run-002"
            )
        
        self.assertIn("Security validation failed", str(context.exception))
        self.assertIn("XSS", str(context.exception))
    
    def test_path_traversal_detection(self):
        """Test path traversal attempt is blocked"""
        # Arrange
        malicious_payload = {
            "file_path": "../../etc/passwd",
            "_client_ip": "192.168.1.102"
        }
        
        # Act & Assert
        with self.assertRaises(Exception) as context:
            self.auth_shim.prepare_connector_request(
                tenant_id="test-tenant",
                region="us-east-1",
                connector_id="salesforce",
                operation="get_account",
                payload=malicious_payload,
                trace_id="trace-path-traversal",
                run_id="run-003"
            )
        
        self.assertIn("Security validation failed", str(context.exception))
        self.assertIn("Path traversal", str(context.exception))
    
    def test_rate_limiting(self):
        """Test rate limiting blocks excessive requests"""
        # Arrange
        normal_payload = {
            "account_id": "001",
            "_client_ip": "192.168.1.103"
        }
        
        # Act - Make 101 requests rapidly
        successful_requests = 0
        blocked_requests = 0
        
        for i in range(101):
            try:
                self.auth_shim.prepare_connector_request(
                    tenant_id="test-tenant",
                    region="us-east-1",
                    connector_id="salesforce",
                    operation="get_account",
                    payload=normal_payload,
                    trace_id=f"trace-rate-{i}",
                    run_id=f"run-{i:03d}"
                )
                successful_requests += 1
            except Exception as e:
                if "Rate limit exceeded" in str(e):
                    blocked_requests += 1
        
        # Assert - Should block after threshold
        self.assertGreater(blocked_requests, 0, "Rate limiting should block excessive requests")
        self.assertLess(successful_requests, 101, "Not all requests should succeed")
    
    def test_oversized_payload_detection(self):
        """Test oversized payload is flagged"""
        # Arrange - Create very large payload (11MB exceeds 10MB limit)
        large_payload = {
            "data": "x" * (11 * 1024 * 1024),  # 11MB of data
            "_client_ip": "192.168.1.104"
        }
        
        # Act & Assert - Should be blocked
        with self.assertRaises(Exception) as context:
            self.auth_shim.prepare_connector_request(
                tenant_id="test-tenant",
                region="us-east-1",
                connector_id="salesforce",
                operation="query",
                payload=large_payload,
                trace_id="trace-oversized",
                run_id="run-004"
            )
        
        self.assertIn("Security validation failed", str(context.exception))
    
    def test_legitimate_request_allowed(self):
        """Test legitimate request is allowed"""
        # Arrange
        legitimate_payload = {
            "account_id": "001",
            "_client_ip": "192.168.1.105"
        }
        
        # Act
        request = self.auth_shim.prepare_connector_request(
            tenant_id="test-tenant",
            region="us-east-1",
            connector_id="salesforce",
            operation="get_account",
            payload=legitimate_payload,
            trace_id="trace-legitimate",
            run_id="run-005"
        )
        
        # Assert
        self.assertIsNotNone(request)
        self.assertEqual(request["connector_id"], "salesforce")
        self.assertEqual(request["operation"], "get_account")
        self.assertIn("auth", request)
        self.assertIn("token", request["auth"])
    
    def test_anomaly_detection_baseline(self):
        """Test anomaly detection establishes baseline"""
        # Arrange
        normal_payload = {
            "query": "SELECT Id, Name FROM Account LIMIT 10",
            "_client_ip": "192.168.1.106"
        }
        
        # Act - First few requests establish baseline
        for i in range(5):
            request = self.auth_shim.prepare_connector_request(
                tenant_id="test-tenant",
                region="us-east-1",
                connector_id="salesforce",
                operation="query",
                payload=normal_payload,
                trace_id=f"trace-baseline-{i}",
                run_id=f"run-{i:03d}"
            )
            self.assertIsNotNone(request)
        
        # Assert - Baseline should be established
        key = "test-tenant:query"
        self.assertIn(key, threat_validator.baseline_patterns)
        self.assertGreater(threat_validator.baseline_patterns[key]["count"], 0)
    
    def test_threat_validator_metrics(self):
        """Test threat validator provides security metrics"""
        # Act
        metrics = threat_validator.get_security_metrics()
        
        # Assert
        self.assertIn("blocked_ips", metrics)
        self.assertIn("baseline_patterns", metrics)
        self.assertIn("threat_patterns", metrics)
        self.assertIn("sql_injection", metrics["threat_patterns"])
        self.assertIn("xss", metrics["threat_patterns"])
        self.assertIn("path_traversal", metrics["threat_patterns"])
        
        # Verify pattern counts
        self.assertGreater(metrics["threat_patterns"]["sql_injection"], 0)
        self.assertGreater(metrics["threat_patterns"]["xss"], 0)
        self.assertGreater(metrics["threat_patterns"]["path_traversal"], 0)
    
    def test_non_salesforce_connector_skips_validation(self):
        """Test that non-Salesforce connectors skip threat validation"""
        # Arrange
        payload = {
            "table": "incident",
            "query": "OR 1=1",  # Would be caught if validated
            "_client_ip": "192.168.1.107"
        }
        
        # Act - ServiceNow connector should not trigger threat validation
        request = self.auth_shim.prepare_connector_request(
            tenant_id="test-tenant",
            region="us-east-1",
            connector_id="servicenow",
            operation="query_table",
            payload=payload,
            trace_id="trace-servicenow",
            run_id="run-006"
        )
        
        # Assert - Request should succeed (validation skipped for non-Salesforce)
        self.assertIsNotNone(request)
        self.assertEqual(request["connector_id"], "servicenow")


if __name__ == "__main__":
    unittest.main()
