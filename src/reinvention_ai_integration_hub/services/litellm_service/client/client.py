"""
LiteLLM Client
Unified client interface for routing requests to SDK or Proxy connectors
"""

import logging
from typing import Optional, Dict, Any, List, Union
from enum import Enum

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from connectors.sdk_connector import SDKConnector
from connectors.proxy_connector import ProxyConnector

logger = logging.getLogger(__name__)


class ConnectorType(Enum):
    """Enum for connector types"""
    SDK = "sdk"
    PROXY = "proxy"


class LiteLLMClient:
    """
    Unified client for LiteLLM model inference
    Routes requests to appropriate connector (SDK or Proxy)
    """
    
    def __init__(
        self,
        connector_type: Union[ConnectorType, str] = ConnectorType.SDK,
        **connector_config
    ):
        """
        Initialize LiteLLM Client
        
        Args:
            connector_type: Type of connector to use ('sdk' or 'proxy')
            **connector_config: Configuration parameters for the connector
                
                For SDK connector:
                    - api_keys: Dict of API keys for providers
                    
                For Proxy connector:
                    - proxy_url: URL of proxy server (required)
                    - api_key: API key for proxy authentication
                    - timeout: Request timeout
        """
        if isinstance(connector_type, str):
            connector_type = ConnectorType(connector_type.lower())
        
        self.connector_type = connector_type
        self.connector = self._initialize_connector(connector_config)
        
        logger.info(f"LiteLLMClient initialized with {self.connector_type.value} connector")
    
    def _initialize_connector(self, config: Dict[str, Any]):
        """Initialize the appropriate connector based on type"""
        if self.connector_type == ConnectorType.SDK:
            return SDKConnector(**config)
        elif self.connector_type == ConnectorType.PROXY:
            if 'proxy_url' not in config:
                raise ValueError("proxy_url is required for Proxy connector")
            return ProxyConnector(**config)
        else:
            raise ValueError(f"Invalid connector type: {self.connector_type}")
    
    def complete(
        self,
        model: str,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Perform model completion
        
        Args:
            model: Model identifier (e.g., 'gpt-4', 'claude-3-opus-20240229')
            messages: List of message dictionaries with 'role' and 'content'
                     Example: [{'role': 'user', 'content': 'Hello!'}]
            temperature: Sampling temperature (0.0 to 1.0)
            max_tokens: Maximum tokens to generate
            **kwargs: Additional model-specific parameters
            
        Returns:
            Dictionary containing:
                - success: Boolean indicating success/failure
                - model: Model used
                - response: Generated text (if successful)
                - usage: Token usage information (if successful)
                - error: Error message (if failed)
        """
        logger.info(f"Completing with model: {model} using {self.connector_type.value}")
        
        return self.connector.complete(
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs
        )
    
    def stream_complete(
        self,
        model: str,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ):
        """
        Perform streaming model completion
        
        Args:
            model: Model identifier
            messages: List of message dictionaries
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            **kwargs: Additional parameters
            
        Yields:
            Dictionary chunks containing:
                - success: Boolean indicating success/failure
                - chunk: Text chunk (if successful)
                - error: Error message (if failed)
        """
        logger.info(f"Streaming with model: {model} using {self.connector_type.value}")
        
        yield from self.connector.stream_complete(
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs
        )
    
    def get_available_models(self) -> List[str]:
        """
        Get list of available models
        
        Returns:
            List of model identifiers
        """
        return self.connector.get_available_models()
    
    def switch_connector(
        self,
        connector_type: Union[ConnectorType, str],
        **connector_config
    ):
        """
        Switch to a different connector type
        
        Args:
            connector_type: New connector type ('sdk' or 'proxy')
            **connector_config: Configuration for the new connector
        """
        if isinstance(connector_type, str):
            connector_type = ConnectorType(connector_type.lower())
        
        logger.info(f"Switching connector from {self.connector_type.value} to {connector_type.value}")
        
        self.connector_type = connector_type
        self.connector = self._initialize_connector(connector_config)
        
        logger.info("Connector switched successfully")
    
    def health_check(self) -> bool:
        """
        Check connector health
        
        Returns:
            True if healthy, False otherwise
        """
        if self.connector_type == ConnectorType.PROXY:
            return self.connector.health_check()
        else:
            # SDK connector is always "healthy" if initialized
            return True
