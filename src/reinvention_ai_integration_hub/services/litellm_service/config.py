"""
Configuration file for LiteLLM project
"""

import os
from typing import Dict, Any


class Config:
    """Configuration class for LiteLLM"""
    
    # SDK Configuration
    SDK_API_KEYS: Dict[str, str] = {
        'openai': os.getenv('OPENAI_API_KEY', ''),
        'anthropic': os.getenv('ANTHROPIC_API_KEY', ''),
        'cohere': os.getenv('COHERE_API_KEY', ''),
        'replicate': os.getenv('REPLICATE_API_KEY', ''),
    }
    
    # Proxy Configuration
    PROXY_URL: str = os.getenv('LITELLM_PROXY_URL', 'http://localhost:4000')
    PROXY_API_KEY: str = os.getenv('LITELLM_MASTER_KEY', os.getenv('LITELLM_PROXY_API_KEY', ''))
    PROXY_TIMEOUT: int = int(os.getenv('LITELLM_PROXY_TIMEOUT', '120'))
    
    # Default Model Settings
    DEFAULT_MODEL: str = 'gpt-3.5-turbo'
    DEFAULT_TEMPERATURE: float = 0.7
    DEFAULT_MAX_TOKENS: int = 1000
    
    # Logging Configuration
    LOG_LEVEL: str = os.getenv('LOG_LEVEL', 'INFO')
    LOG_FORMAT: str = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    
    @classmethod
    def get_sdk_config(cls) -> Dict[str, Any]:
        """Get SDK connector configuration"""
        return {
            'api_keys': cls.SDK_API_KEYS
        }
    
    @classmethod
    def get_proxy_config(cls) -> Dict[str, Any]:
        """Get Proxy connector configuration"""
        return {
            'proxy_url': cls.PROXY_URL,
            'api_key': cls.PROXY_API_KEY,
            'timeout': cls.PROXY_TIMEOUT
        }
