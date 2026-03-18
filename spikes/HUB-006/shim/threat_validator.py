"""
Threat Model Validation
Provides automated security threat detection and validation.

This module provides:
- Input validation and sanitization
- Rate limiting and anomaly detection
- Threat scoring and risk assessment
- SQL injection and XSS detection
- Behavioral analysis
"""
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
from collections import defaultdict
import re
import json

from audit import audit_service, AuditEventType


class ThreatLevel:
    """Threat severity levels"""
    NONE = "none"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ThreatValidator:
    """
    Threat Model Validation.
    
    Analyzes requests for security threats before reaching connectors.
    Implements defense-in-depth with multiple validation layers.
    """
    
    def __init__(self):
        # Rate limiting tracking
        self.request_counts = defaultdict(list)  # tenant_id -> [timestamps]
        self.blocked_ips = {}  # ip -> block_until_timestamp
        
        # Anomaly detection
        self.baseline_patterns = defaultdict(dict)  # tenant_id -> operation -> stats
        
        # Known attack patterns
        self.sql_injection_patterns = [
            r"(\bOR\b|\bAND\b).*=.*",
            r";\s*DROP\s+TABLE",
            r";\s*DELETE\s+FROM",
            r"UNION\s+SELECT",
            r"--\s*$",
            r"\/\*.*\*\/",
            r"xp_cmdshell",
            r"exec\s*\(",
        ]
        
        self.xss_patterns = [
            r"<script[^>]*>.*?</script>",
            r"javascript:",
            r"onerror\s*=",
            r"onload\s*=",
            r"<iframe",
            r"eval\s*\(",
        ]
        
        self.path_traversal_patterns = [
            r"\.\./",
            r"\.\.\\",
            r"%2e%2e",
            r"~root",
            r"/etc/passwd",
            r"C:\\Windows",
        ]
        
    def validate_request(
        self,
        connector_id: str,
        operation: str,
        payload: Dict[str, Any],
        metadata: Dict[str, Any]
    ) -> Tuple[bool, Optional[str], str, int]:
        """
        Validate request for security threats.
        
        Args:
            connector_id: Target connector
            operation: Operation to perform
            payload: Request payload
            metadata: Request metadata
        
        Returns:
            Tuple of (is_valid, error_message, threat_level, threat_score)
        """
        tenant_id = metadata.get("tenant_id", "unknown")
        trace_id = metadata.get("trace_id", "unknown")
        client_ip = metadata.get("client_ip", "0.0.0.0")
        
        threat_score = 0
        threats_detected = []
        
        # 1. Check if IP is blocked
        if self._is_ip_blocked(client_ip):
            return False, "IP temporarily blocked due to suspicious activity", ThreatLevel.CRITICAL, 100
        
        # 2. Rate limiting check
        rate_limit_ok, rate_limit_threat = self._check_rate_limit(tenant_id, client_ip)
        if not rate_limit_ok:
            threat_score += 30
            threats_detected.append("rate_limit_exceeded")
            self._block_ip(client_ip, minutes=15)
            return False, "Rate limit exceeded", ThreatLevel.HIGH, threat_score
        threat_score += rate_limit_threat
        
        # 3. Input validation - SQL injection
        sql_threat, sql_details = self._detect_sql_injection(payload)
        if sql_threat > 0:
            threat_score += sql_threat
            threats_detected.append(f"sql_injection:{sql_details}")
            if sql_threat >= 50:
                self._block_ip(client_ip, minutes=30)
                return False, f"SQL injection detected: {sql_details}", ThreatLevel.CRITICAL, threat_score
        
        # 4. Input validation - XSS
        xss_threat, xss_details = self._detect_xss(payload)
        if xss_threat > 0:
            threat_score += xss_threat
            threats_detected.append(f"xss:{xss_details}")
            if xss_threat >= 50:
                return False, f"XSS attack detected: {xss_details}", ThreatLevel.HIGH, threat_score
        
        # 5. Path traversal detection
        traversal_threat, traversal_details = self._detect_path_traversal(payload)
        if traversal_threat > 0:
            threat_score += traversal_threat
            threats_detected.append(f"path_traversal:{traversal_details}")
            if traversal_threat >= 50:
                return False, f"Path traversal detected: {traversal_details}", ThreatLevel.HIGH, threat_score
        
        # 6. Anomaly detection - unusual patterns
        anomaly_threat = self._detect_anomalies(tenant_id, operation, payload)
        if anomaly_threat > 0:
            threat_score += anomaly_threat
            threats_detected.append("anomalous_behavior")
        
        # 7. Payload size validation
        size_threat = self._validate_payload_size(payload)
        if size_threat > 0:
            threat_score += size_threat
            threats_detected.append("oversized_payload")
            if size_threat >= 50:
                return False, "Payload size exceeds limits", ThreatLevel.MEDIUM, threat_score
        
        # Determine threat level
        threat_level = self._calculate_threat_level(threat_score)
        
        # Audit threat validation
        audit_service.emit(
            event_type=AuditEventType.POLICY_EVALUATION,
            tenant_id=tenant_id,
            region=metadata.get("region", "unknown"),
            trace_id=trace_id,
            component="threat_validator",
            action="validate_request",
            metadata={
                "connector_id": connector_id,
                "operation": operation,
                "threat_score": threat_score,
                "threat_level": threat_level,
                "threats_detected": threats_detected,
                "client_ip": client_ip,
            },
            status="success" if threat_score < 70 else "blocked"
        )
        
        # Block high-risk requests
        if threat_score >= 70:
            return False, f"Request blocked - threat score: {threat_score}", threat_level, threat_score
        
        # Allow with monitoring for medium-risk requests
        if threat_score >= 40:
            return True, f"Request allowed with elevated monitoring (score: {threat_score})", threat_level, threat_score
        
        return True, None, threat_level, threat_score
    
    def _is_ip_blocked(self, ip: str) -> bool:
        """Check if IP is currently blocked"""
        if ip in self.blocked_ips:
            if datetime.now() < self.blocked_ips[ip]:
                return True
            else:
                del self.blocked_ips[ip]
        return False
    
    def _block_ip(self, ip: str, minutes: int = 15):
        """Block IP for specified duration"""
        self.blocked_ips[ip] = datetime.now() + timedelta(minutes=minutes)
    
    def _check_rate_limit(self, tenant_id: str, client_ip: str) -> Tuple[bool, int]:
        """
        Check rate limiting.
        
        Returns: (is_allowed, threat_score)
        """
        key = f"{tenant_id}:{client_ip}"
        now = datetime.now()
        
        # Remove old timestamps (older than 1 minute)
        cutoff = now - timedelta(minutes=1)
        self.request_counts[key] = [
            ts for ts in self.request_counts[key]
            if ts > cutoff
        ]
        
        # Add current request
        self.request_counts[key].append(now)
        
        # Check limits
        count_1min = len(self.request_counts[key])
        
        # Thresholds
        if count_1min > 100:  # More than 100 req/min
            return False, 50
        elif count_1min > 50:  # More than 50 req/min
            return True, 30
        elif count_1min > 30:  # More than 30 req/min
            return True, 10
        
        return True, 0
    
    def _detect_sql_injection(self, payload: Dict[str, Any]) -> Tuple[int, str]:
        """
        Detect SQL injection attempts.
        
        Returns: (threat_score, details)
        """
        payload_str = json.dumps(payload).lower()
        
        for pattern in self.sql_injection_patterns:
            if re.search(pattern, payload_str, re.IGNORECASE):
                return 80, f"Pattern: {pattern}"
        
        # Check for suspicious keywords
        suspicious_keywords = ['drop', 'delete', 'truncate', 'exec', 'execute']
        found_keywords = [kw for kw in suspicious_keywords if kw in payload_str]
        if found_keywords:
            return 40, f"Keywords: {', '.join(found_keywords)}"
        
        return 0, ""
    
    def _detect_xss(self, payload: Dict[str, Any]) -> Tuple[int, str]:
        """
        Detect XSS attempts.
        
        Returns: (threat_score, details)
        """
        payload_str = json.dumps(payload)
        
        for pattern in self.xss_patterns:
            if re.search(pattern, payload_str, re.IGNORECASE):
                return 70, f"Pattern: {pattern}"
        
        # Check for HTML tags
        if re.search(r'<[^>]+>', payload_str):
            return 30, "HTML tags detected"
        
        return 0, ""
    
    def _detect_path_traversal(self, payload: Dict[str, Any]) -> Tuple[int, str]:
        """
        Detect path traversal attempts.
        
        Returns: (threat_score, details)
        """
        payload_str = json.dumps(payload)
        
        for pattern in self.path_traversal_patterns:
            if re.search(pattern, payload_str, re.IGNORECASE):
                return 75, f"Pattern: {pattern}"
        
        return 0, ""
    
    def _detect_anomalies(
        self,
        tenant_id: str,
        operation: str,
        payload: Dict[str, Any]
    ) -> int:
        """
        Detect anomalous behavior patterns.
        
        Returns: threat_score
        """
        key = f"{tenant_id}:{operation}"
        
        # Calculate payload characteristics
        payload_size = len(json.dumps(payload))
        field_count = len(payload)
        
        # Get baseline
        if key not in self.baseline_patterns:
            self.baseline_patterns[key] = {
                "avg_size": payload_size,
                "avg_fields": field_count,
                "count": 1
            }
            return 0
        
        baseline = self.baseline_patterns[key]
        
        # Update baseline (exponential moving average)
        alpha = 0.1
        baseline["avg_size"] = alpha * payload_size + (1 - alpha) * baseline["avg_size"]
        baseline["avg_fields"] = alpha * field_count + (1 - alpha) * baseline["avg_fields"]
        baseline["count"] += 1
        
        # Check for anomalies
        threat = 0
        
        # Size anomaly
        if payload_size > baseline["avg_size"] * 3:
            threat += 20
        
        # Field count anomaly
        if field_count > baseline["avg_fields"] * 2:
            threat += 15
        
        return threat
    
    def _validate_payload_size(self, payload: Dict[str, Any]) -> int:
        """
        Validate payload size.
        
        Returns: threat_score
        """
        payload_str = json.dumps(payload)
        size_bytes = len(payload_str.encode('utf-8'))
        
        # Thresholds
        if size_bytes > 10 * 1024 * 1024:  # 10MB
            return 60
        elif size_bytes > 5 * 1024 * 1024:  # 5MB
            return 30
        elif size_bytes > 1 * 1024 * 1024:  # 1MB
            return 10
        
        return 0
    
    def _calculate_threat_level(self, score: int) -> str:
        """Calculate threat level from score"""
        if score >= 70:
            return ThreatLevel.CRITICAL
        elif score >= 50:
            return ThreatLevel.HIGH
        elif score >= 30:
            return ThreatLevel.MEDIUM
        elif score >= 10:
            return ThreatLevel.LOW
        else:
            return ThreatLevel.NONE
    
    def get_security_metrics(self) -> Dict[str, Any]:
        """Get current security metrics"""
        return {
            "blocked_ips": len(self.blocked_ips),
            "baseline_patterns": len(self.baseline_patterns),
            "active_rate_limits": len(self.request_counts),
            "threat_patterns": {
                "sql_injection": len(self.sql_injection_patterns),
                "xss": len(self.xss_patterns),
                "path_traversal": len(self.path_traversal_patterns),
            }
        }


# Global validator instance
threat_validator = ThreatValidator()
