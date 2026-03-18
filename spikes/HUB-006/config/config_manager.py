"""
Configuration Manager
Loads and manages connector and filtering configurations from JSON files.
"""
import json
import os
from typing import Dict, Any, Optional
from pathlib import Path


class ConfigManager:
    """
    Centralized configuration management for connectors and filtering rules.
    """
    
    def __init__(self, config_dir: str = None):
        if config_dir is None:
            # Default to config directory relative to this file
            config_dir = Path(__file__).parent.parent / "config"
        
        self.config_dir = Path(config_dir)
        self._connectors_config = None
        self._filtering_config = None
        self._jwks_config = None
        
        # Load configurations
        self._load_configs()
    
    def _load_configs(self):
        """Load all configuration files"""
        # Load connectors config
        connectors_path = self.config_dir / "connectors.json"
        if connectors_path.exists():
            with open(connectors_path, 'r') as f:
                self._connectors_config = json.load(f)
        else:
            raise FileNotFoundError(f"Connectors config not found: {connectors_path}")
        
        # Load filtering rules
        filtering_path = self.config_dir / "filtering_rules.json"
        if filtering_path.exists():
            with open(filtering_path, 'r') as f:
                self._filtering_config = json.load(f)
        else:
            raise FileNotFoundError(f"Filtering config not found: {filtering_path}")
        
        # Load JWKS (optional)
        jwks_path = self.config_dir / "jwks.json"
        if jwks_path.exists():
            with open(jwks_path, 'r') as f:
                self._jwks_config = json.load(f)
    
    def get_connector_config(self, connector_id: str) -> Optional[Dict[str, Any]]:
        """
        Get configuration for a specific connector.
        
        Args:
            connector_id: Connector identifier (e.g., 'salesforce', 'servicenow')
        
        Returns:
            Connector configuration dict or None if not found
        """
        if not self._connectors_config:
            return None
        
        return self._connectors_config.get("connectors", {}).get(connector_id)
    
    def get_auth_strategy(self, connector_id: str) -> Optional[str]:
        """
        Get authentication strategy for a connector.
        
        Returns: 'oauth_password', 'api_key', 'oauth_jwt', etc.
        """
        config = self.get_connector_config(connector_id)
        return config.get("auth_strategy") if config else None
    
    def get_auth_config(self, connector_id: str) -> Optional[Dict[str, Any]]:
        """Get authentication configuration for a connector"""
        config = self.get_connector_config(connector_id)
        return config.get("auth_config") if config else None
    
    def get_filtering_rules(self, connector_id: str) -> Optional[Dict[str, Any]]:
        """
        Get filtering rules for a specific connector.
        
        Args:
            connector_id: Connector identifier
        
        Returns:
            Filtering rules dict or None if not found
        """
        if not self._filtering_config:
            return None
        
        return self._filtering_config.get("filtering_rules", {}).get(connector_id)
    
    def get_request_filters(self, connector_id: str) -> Optional[Dict[str, Any]]:
        """Get request filtering rules for a connector"""
        rules = self.get_filtering_rules(connector_id)
        return rules.get("request_filters") if rules else None
    
    def get_response_filters(self, connector_id: str) -> Optional[Dict[str, Any]]:
        """Get response filtering rules for a connector"""
        rules = self.get_filtering_rules(connector_id)
        return rules.get("response_filters") if rules else None
    
    def get_sensitive_fields(self, connector_id: str) -> list:
        """Get list of sensitive field names for a connector"""
        response_filters = self.get_response_filters(connector_id)
        if response_filters:
            return response_filters.get("sensitive_fields", [])
        return []
    
    def get_pii_patterns(self, connector_id: str) -> Dict[str, Any]:
        """Get PII pattern rules for a connector"""
        response_filters = self.get_response_filters(connector_id)
        if response_filters:
            return response_filters.get("pii_patterns", {})
        return {}
    
    def get_jwks(self) -> Optional[Dict[str, Any]]:
        """Get JWKS configuration for OAuth JWT"""
        return self._jwks_config.get("jwks") if self._jwks_config else None
    
    def get_private_key(self) -> Optional[Dict[str, Any]]:
        """Get private key for JWT signing (mock for POC)"""
        return self._jwks_config.get("private_key") if self._jwks_config else None
    
    def list_connectors(self) -> list:
        """Get list of all configured connector IDs"""
        if not self._connectors_config:
            return []
        return list(self._connectors_config.get("connectors", {}).keys())
    
    def is_operation_allowed(self, connector_id: str, operation: str) -> bool:
        """Check if an operation is allowed for a connector"""
        config = self.get_connector_config(connector_id)
        if not config:
            return False
        
        allowed_ops = config.get("operations", [])
        return operation in allowed_ops
    
    def get_rate_limits(self, connector_id: str) -> Optional[Dict[str, int]]:
        """Get rate limit configuration for a connector"""
        config = self.get_connector_config(connector_id)
        return config.get("rate_limits") if config else None


# Global config manager instance
config_manager = ConfigManager()
