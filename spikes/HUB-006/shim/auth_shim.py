"""
Enhanced Auth Shim - Configuration-Driven Token Exchange and Response Filtering
Critical security boundary between Gateway and Connectors.

Key responsibilities:
1. Multi-strategy token exchange (OAuth Password, API Key, OAuth JWT)
2. Configuration-driven response filtering per connector
3. Threat model validation and security checks
4. Audit events at boundaries
5. NEVER expose secrets to connectors
"""
import re
import jwt
import hashlib
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta

from audit import audit_service, AuditEventType
from vault import vault_service
from config import config_manager
from shim.threat_validator import threat_validator


class ConfigurableResponseFilter:
    """
    Configuration-driven response filter.
    Loads filtering rules from JSON config per connector.
    """
    
    # Base PII patterns (can be overridden by config)
    BASE_PII_PATTERNS = {
        "email": re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'),
        "phone": re.compile(r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b'),
        "ssn": re.compile(r'\b\d{3}-\d{2}-\d{4}\b'),
        "credit_card": re.compile(r'\b\d{4}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}\b'),
        "ip_address": re.compile(r'\b(?:\d{1,3}\.){3}\d{1,3}\b'),
    }
    
    def filter_response(
        self,
        response_data: Dict[str, Any],
        connector_id: str,
        redaction_policy: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Filter response using connector-specific configuration.
        
        Args:
            response_data: Raw response data from connector
            connector_id: Connector identifier
            redaction_policy: Optional policy overrides
        
        Returns:
            Filtered response with redaction summary
        """
        # Load connector-specific filtering rules
        response_filters = config_manager.get_response_filters(connector_id)
        
        if not response_filters:
            # Fallback to basic filtering if no config
            response_filters = {
                "sensitive_fields": [],
                "pii_patterns": {}
            }
        
        redaction_summary = {
            "fields_redacted": [],
            "pii_detected": [],
            "redaction_count": 0,
            "connector_id": connector_id
        }
        
        # Apply filtering
        filtered_data = self._recursive_filter(
            response_data,
            response_filters,
            redaction_summary,
            path=""
        )
        
        return {
            "filtered_data": filtered_data,
            "redaction_summary": redaction_summary,
        }
    
    def _recursive_filter(
        self,
        data: Any,
        filters: Dict[str, Any],
        summary: Dict[str, Any],
        path: str = ""
    ) -> Any:
        """Recursively filter data structure with configuration"""
        
        if isinstance(data, dict):
            filtered = {}
            for key, value in data.items():
                current_path = f"{path}.{key}" if path else key
                
                # Check if field name is in sensitive fields list
                if self._is_sensitive_field(key, filters.get("sensitive_fields", [])):
                    filtered[key] = "[REDACTED]"
                    summary["fields_redacted"].append(current_path)
                    summary["redaction_count"] += 1
                else:
                    filtered[key] = self._recursive_filter(value, filters, summary, current_path)
            return filtered
        
        elif isinstance(data, list):
            return [
                self._recursive_filter(item, filters, summary, f"{path}[]")
                for item in data
            ]
        
        elif isinstance(data, str):
            # Apply PII pattern filtering
            filtered_str, pii_found = self._filter_string_pii(
                data,
                filters.get("pii_patterns", {})
            )
            if pii_found:
                summary["pii_detected"].extend(pii_found)
                summary["redaction_count"] += len(pii_found)
            return filtered_str
        
        else:
            return data
    
    def _is_sensitive_field(self, field_name: str, sensitive_fields: List[str]) -> bool:
        """Check if field name matches sensitive field configuration"""
        field_lower = field_name.lower()
        
        for sensitive in sensitive_fields:
            if sensitive.lower() in field_lower:
                return True
        
        return False
    
    def _filter_string_pii(
        self,
        text: str,
        pii_config: Dict[str, Any]
    ) -> tuple[str, List[str]]:
        """
        Filter PII from string using configuration.
        Returns filtered string and list of PII types found.
        """
        filtered = text
        pii_found = []
        
        # Check each configured PII pattern
        for pii_type, pattern_config in pii_config.items():
            if not pattern_config.get("enabled", True):
                continue
            
            # Get pattern (use base pattern if available)
            pattern = self.BASE_PII_PATTERNS.get(pii_type)
            if not pattern:
                continue
            
            matches = pattern.findall(text)
            if matches:
                pii_found.append(pii_type)
                
                # Apply action from config
                action = pattern_config.get("action", "mask_full")
                
                if action == "mask_full":
                    if pii_type == "email":
                        filtered = pattern.sub("***@***.com", filtered)
                    elif pii_type == "phone":
                        filtered = pattern.sub("XXX-XXX-XXXX", filtered)
                    elif pii_type == "ssn":
                        filtered = pattern.sub("XXX-XX-XXXX", filtered)
                    elif pii_type == "credit_card":
                        filtered = pattern.sub("XXXX-XXXX-XXXX-XXXX", filtered)
                    elif pii_type == "ip_address":
                        filtered = pattern.sub("XXX.XXX.XXX.XXX", filtered)
                
                elif action == "mask_domain" and pii_type == "email":
                    filtered = pattern.sub(lambda m: self._mask_email_domain(m.group()), filtered)
                
                elif action == "mask_partial":
                    if pii_type == "phone":
                        filtered = pattern.sub("XXX-XXX-####", filtered)
                    elif pii_type == "ip_address":
                        filtered = pattern.sub("XXX.XXX.XXX.###", filtered)
        
        return filtered, pii_found
    
    @staticmethod
    def _mask_email_domain(email: str) -> str:
        """Mask email preserving domain"""
        parts = email.split('@')
        if len(parts) == 2:
            return f"***@{parts[1]}"
        return "***@***.com"


class AuthStrategyHandler:
    """
    Handles different authentication strategies based on configuration.
    """
    
    @staticmethod
    def generate_token(
        connector_id: str,
        tenant_id: str,
        region: str,
        operation: str
    ) -> Dict[str, Any]:
        """
        Generate token based on connector's auth strategy.
        
        Args:
            connector_id: Connector identifier
            tenant_id: Tenant ID
            region: Region
            operation: Operation being performed
        
        Returns:
            Token metadata dictionary
        """
        auth_strategy = config_manager.get_auth_strategy(connector_id)
        auth_config = config_manager.get_auth_config(connector_id)
        
        if not auth_strategy or not auth_config:
            raise Exception(f"No auth configuration found for connector: {connector_id}")
        
        # Route to appropriate strategy
        if auth_strategy == "oauth_password":
            return AuthStrategyHandler._oauth_password_flow(
                connector_id, tenant_id, region, operation, auth_config
            )
        
        elif auth_strategy == "api_key":
            return AuthStrategyHandler._api_key_flow(
                connector_id, tenant_id, region, operation, auth_config
            )
        
        elif auth_strategy == "oauth_jwt":
            return AuthStrategyHandler._oauth_jwt_flow(
                connector_id, tenant_id, region, operation, auth_config
            )
        
        else:
            raise Exception(f"Unsupported auth strategy: {auth_strategy}")
    
    @staticmethod
    def _oauth_password_flow(
        connector_id: str,
        tenant_id: str,
        region: str,
        operation: str,
        auth_config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        OAuth 2.0 Password Grant flow (e.g., Salesforce).
        """
        # In real implementation, this would:
        # 1. Get credentials from Vault
        # 2. Call token endpoint with password grant
        # 3. Return short-lived access token
        
        ttl = auth_config.get("token_ttl_seconds", 3600)
        
        return {
            "access_token": f"oauth_pwd_{connector_id}_{tenant_id[:8]}_token",
            "token_type": "Bearer",
            "scope": f"{connector_id}:read {connector_id}:write",
            "expires_at": (datetime.now() + timedelta(seconds=ttl)).isoformat(),
            "instance_url": f"https://{tenant_id}.{connector_id}.com",
            "auth_strategy": "oauth_password",
            "ttl_seconds": ttl
        }
    
    @staticmethod
    def _api_key_flow(
        connector_id: str,
        tenant_id: str,
        region: str,
        operation: str,
        auth_config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        API Key authentication flow (e.g., ServiceNow).
        """
        # In real implementation, this would:
        # 1. Get API key from Vault
        # 2. Wrap it as a short-lived token
        # 3. Return token metadata
        
        ttl = auth_config.get("token_ttl_seconds", 3600)
        instance_template = auth_config.get("instance_url_template", "https://{instance}.example.com")
        instance_url = instance_template.replace("{instance}", tenant_id)
        
        return {
            "access_token": f"apikey_{connector_id}_{tenant_id[:8]}_token",
            "token_type": "ApiKey",
            "scope": f"{connector_id}:api",
            "expires_at": (datetime.now() + timedelta(seconds=ttl)).isoformat(),
            "instance_url": instance_url,
            "auth_strategy": "api_key",
            "api_key_header": auth_config.get("api_key_header", "X-API-Key"),
            "ttl_seconds": ttl
        }
    
    @staticmethod
    def _oauth_jwt_flow(
        connector_id: str,
        tenant_id: str,
        region: str,
        operation: str,
        auth_config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        OAuth 2.0 JWT Bearer flow (e.g., Zendesk).
        Creates JWT assertion and exchanges for access token.
        """
        # In real implementation, this would:
        # 1. Get private key from Vault
        # 2. Create JWT assertion
        # 3. Exchange JWT for access token at token endpoint
        # 4. Return access token (NOT the JWT itself)
        
        # For POC: Create mock JWT (in production, this would be properly signed)
        jwt_expiry = auth_config.get("jwt_expiry_seconds", 300)
        token_ttl = auth_config.get("token_ttl_seconds", 1800)
        
        now = datetime.now()
        jwt_exp = now + timedelta(seconds=jwt_expiry)
        
        # Mock JWT payload (would be properly signed in production)
        jwt_payload = {
            "iss": auth_config.get("issuer", "integration-hub"),
            "sub": tenant_id,
            "aud": auth_config.get("audience", f"{connector_id}-api"),
            "exp": int(jwt_exp.timestamp()),
            "iat": int(now.timestamp()),
            "jti": hashlib.sha256(f"{tenant_id}{now.isoformat()}".encode()).hexdigest()[:16]
        }
        
        # In production: sign with private key from JWKS
        # For POC: use mock signing
        mock_jwt = jwt.encode(jwt_payload, "mock-secret-for-poc", algorithm="HS256")
        
        # Exchange JWT for access token (mocked)
        access_token = f"oauth_jwt_{connector_id}_{tenant_id[:8]}_access_token"
        
        return {
            "access_token": access_token,
            "token_type": "Bearer",
            "scope": f"{connector_id}:full_access",
            "expires_at": (datetime.now() + timedelta(seconds=token_ttl)).isoformat(),
            "subdomain": tenant_id,
            "auth_strategy": "oauth_jwt",
            "jwt_assertion": mock_jwt,  # This is NOT passed to connector
            "ttl_seconds": token_ttl
        }


class AuthShim:
    """
    Enhanced Auth Shim with configuration-driven filtering and multi-strategy auth.
    
    This is the critical security boundary that:
    1. Mediates credentials using configured auth strategies
    2. Filters responses per connector configuration
    3. Emits audit events at the boundary
    """
    
    def __init__(self):
        self.response_filter = ConfigurableResponseFilter()
        self.auth_handler = AuthStrategyHandler()
    
    def prepare_connector_request(
        self,
        tenant_id: str,
        region: str,
        connector_id: str,
        operation: str,
        payload: Dict[str, Any],
        trace_id: str,
        run_id: str
    ) -> Dict[str, Any]:
        """
        Prepare connector request with configuration-driven token exchange.
        
        Args:
            tenant_id: Tenant identifier
            region: Region identifier
            connector_id: Connector to invoke
            operation: Operation to perform
            payload: Request payload
            trace_id: Distributed trace ID
            run_id: Run identifier
        
        Returns:
            Prepared request with token (NOT raw credentials)
        """
        # Step 0: Threat Model Validation (for Salesforce connector as POC)
        if connector_id == "salesforce":
            is_valid, error_msg, threat_level, threat_score = threat_validator.validate_request(
                connector_id=connector_id,
                operation=operation,
                payload=payload,
                metadata={
                    "tenant_id": tenant_id,
                    "region": region,
                    "trace_id": trace_id,
                    "client_ip": payload.get("_client_ip", "0.0.0.0")  # Extract from payload
                }
            )
            
            if not is_valid:
                # Audit blocked request
                audit_service.emit(
                    event_type=AuditEventType.POLICY_EVALUATION,
                    tenant_id=tenant_id,
                    region=region,
                    trace_id=trace_id,
                    component="shim.threat_validator",
                    action="request_blocked",
                    metadata={
                        "connector_id": connector_id,
                        "operation": operation,
                        "threat_level": threat_level,
                        "threat_score": threat_score,
                        "reason": error_msg,
                    },
                    connector_id=connector_id,
                    operation=operation,
                    status="blocked"
                )
                raise Exception(f"Security validation failed: {error_msg}")
            
            # Log elevated threat levels for monitoring
            if threat_score >= 30:
                audit_service.emit(
                    event_type=AuditEventType.POLICY_EVALUATION,
                    tenant_id=tenant_id,
                    region=region,
                    trace_id=trace_id,
                    component="shim.threat_validator",
                    action="elevated_monitoring",
                    metadata={
                        "connector_id": connector_id,
                        "operation": operation,
                        "threat_level": threat_level,
                        "threat_score": threat_score,
                        "note": error_msg or "Request allowed with elevated monitoring",
                    },
                    connector_id=connector_id,
                    operation=operation,
                    status="monitoring"
                )
        
        # Step 1: Audit secret access
        secret_access = vault_service.audit_secret_access(
            tenant_id=tenant_id,
            region=region,
            connector_id=connector_id,
            accessed_by="auth-shim",
            purpose=f"token_exchange_for_{operation}"
        )
        
        audit_service.emit(
            event_type=AuditEventType.SECRET_ACCESS,
            tenant_id=tenant_id,
            region=region,
            trace_id=trace_id,
            component="shim",
            action="vault.access_credentials",
            metadata={
                "connector_id": connector_id,
                "purpose": secret_access["purpose"],
                "auth_strategy": config_manager.get_auth_strategy(connector_id),
            },
            connector_id=connector_id,
            operation=operation
        )
        
        # Step 2: Generate token using appropriate auth strategy
        token_metadata = self.auth_handler.generate_token(
            connector_id=connector_id,
            tenant_id=tenant_id,
            region=region,
            operation=operation
        )
        
        if not token_metadata:
            raise Exception(f"Failed to generate token for {connector_id}")
        
        # Step 3: Audit token exchange
        token_hash = hashlib.sha256(token_metadata["access_token"].encode()).hexdigest()[:16]
        
        audit_service.emit(
            event_type=AuditEventType.SHIM_TOKEN_EXCHANGE,
            tenant_id=tenant_id,
            region=region,
            trace_id=trace_id,
            component="shim",
            action="token.exchange",
            metadata={
                "token_hash": token_hash,
                "token_type": token_metadata["token_type"],
                "auth_strategy": token_metadata["auth_strategy"],
                "scope": token_metadata["scope"],
                "expires_at": token_metadata["expires_at"],
                "ttl_seconds": token_metadata.get("ttl_seconds", 0),
            },
            connector_id=connector_id,
            operation=operation
        )
        
        # Step 4: Prepare request (NEVER include raw credentials or JWT assertions)
        prepared_request = {
            "connector_id": connector_id,
            "operation": operation,
            "payload": payload,
            "auth": {
                # Only the access token, NEVER raw credentials, API keys, or JWT
                "token": token_metadata["access_token"],
                "token_type": token_metadata["token_type"],
                "instance_url": token_metadata.get("instance_url", ""),
                "subdomain": token_metadata.get("subdomain", ""),
            },
            "metadata": {
                "tenant_id": tenant_id,
                "region": region,
                "trace_id": trace_id,
                "run_id": run_id,
            }
        }
        
        # Audit shim request
        audit_service.emit(
            event_type=AuditEventType.SHIM_REQUEST,
            tenant_id=tenant_id,
            region=region,
            trace_id=trace_id,
            component="shim",
            action="connector.prepare_request",
            metadata={
                "connector_id": connector_id,
                "operation": operation,
                "token_provided": True,
                "credentials_provided": False,  # CRITICAL
                "raw_keys_provided": False,  # CRITICAL
                "jwt_assertion_provided": False,  # CRITICAL
            },
            connector_id=connector_id,
            operation=operation
        )
        
        return prepared_request
    
    def filter_connector_response(
        self,
        response_data: Dict[str, Any],
        tenant_id: str,
        region: str,
        connector_id: str,
        operation: str,
        trace_id: str,
        redaction_policy: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Filter response using connector-specific configuration.
        
        Args:
            response_data: Raw response from connector
            tenant_id: Tenant identifier
            region: Region identifier
            connector_id: Connector that produced response
            operation: Operation performed
            trace_id: Distributed trace ID
            redaction_policy: Optional policy overrides
        
        Returns:
            Filtered response with redaction summary
        """
        # Apply configuration-driven filtering
        filtered = self.response_filter.filter_response(
            response_data,
            connector_id,
            redaction_policy
        )
        
        # Audit filtering
        audit_service.emit(
            event_type=AuditEventType.SHIM_FILTER_APPLIED,
            tenant_id=tenant_id,
            region=region,
            trace_id=trace_id,
            component="shim",
            action="response.filter",
            metadata={
                "connector_id": connector_id,
                "operation": operation,
                "fields_redacted": filtered["redaction_summary"]["fields_redacted"],
                "pii_detected": filtered["redaction_summary"]["pii_detected"],
                "redaction_count": filtered["redaction_summary"]["redaction_count"],
                "config_driven": True,
            },
            connector_id=connector_id,
            operation=operation
        )
        
        # Audit shim response
        audit_service.emit(
            event_type=AuditEventType.SHIM_RESPONSE,
            tenant_id=tenant_id,
            region=region,
            trace_id=trace_id,
            component="shim",
            action="connector.response_filtered",
            metadata={
                "connector_id": connector_id,
                "operation": operation,
                "filtered": True,
                "redaction_applied": filtered["redaction_summary"]["redaction_count"] > 0,
            },
            connector_id=connector_id,
            operation=operation,
            status="success"
        )
        
        return filtered


# Global auth shim instance
auth_shim = AuthShim()
