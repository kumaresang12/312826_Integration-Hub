"""
SDK Connector for LiteLLM
Direct integration with LiteLLM SDK for model inference
"""

import litellm
from typing import Optional, Dict, Any, List
import logging

logger = logging.getLogger(__name__)


class SDKConnector:
    """
    Connector for direct SDK-based model inference using LiteLLM
    """
    
    def __init__(self, api_keys: Optional[Dict[str, str]] = None, **kwargs):
        """
        Initialize SDK Connector
        
        Args:
            api_keys: Dictionary of API keys for different providers
                     e.g., {'openai': 'sk-...', 'anthropic': 'sk-ant-...'}
            **kwargs: Additional configuration parameters
        """
        self.api_keys = api_keys or {}
        self.config = kwargs
        self._setup_api_keys()
        logger.info("SDKConnector initialized")
    
    def _setup_api_keys(self):
        """Set up API keys for various providers"""
        if self.api_keys:
            for provider, key in self.api_keys.items():
                if provider == 'openai':
                    litellm.openai_key = key
                elif provider == 'anthropic':
                    litellm.anthropic_key = key
                elif provider == 'cohere':
                    litellm.cohere_key = key
                elif provider == 'replicate':
                    litellm.replicate_key = key
                # Add more providers as needed
    
    def complete(
        self,
        model: str,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Perform completion using LiteLLM SDK
        
        Args:
            model: Model identifier (e.g., 'gpt-4', 'claude-3-opus-20240229')
            messages: List of message dictionaries with 'role' and 'content'
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            **kwargs: Additional parameters for the model
            
        Returns:
            Dictionary containing the response
        """
        try:
            logger.info(f"Making SDK completion request to model: {model}")
            
            response = litellm.completion(
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                **kwargs
            )
            
            result = {
                'success': True,
                'model': model,
                'response': response.choices[0].message.content,
                'usage': {
                    'prompt_tokens': response.usage.prompt_tokens,
                    'completion_tokens': response.usage.completion_tokens,
                    'total_tokens': response.usage.total_tokens
                },
                'raw_response': response
            }
            
            logger.info(f"SDK completion successful for model: {model}")
            return result
            
        except Exception as e:
            logger.error(f"Error in SDK completion: {str(e)}")
            return {
                'success': False,
                'model': model,
                'error': str(e)
            }
    
    def stream_complete(
        self,
        model: str,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ):
        """
        Perform streaming completion using LiteLLM SDK
        
        Args:
            model: Model identifier
            messages: List of message dictionaries
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            **kwargs: Additional parameters
            
        Yields:
            Chunks of the response as they arrive
        """
        try:
            logger.info(f"Making SDK streaming request to model: {model}")
            
            response = litellm.completion(
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=True,
                **kwargs
            )
            
            for chunk in response:
                if chunk.choices[0].delta.content:
                    yield {
                        'success': True,
                        'chunk': chunk.choices[0].delta.content,
                        'raw_chunk': chunk
                    }
                    
        except Exception as e:
            logger.error(f"Error in SDK streaming: {str(e)}")
            yield {
                'success': False,
                'error': str(e)
            }
    
    def get_available_models(self) -> List[str]:
        """
        Get list of available models
        
        Returns:
            List of model identifiers
        """
        # This is a basic implementation - can be enhanced
        return [
            'gpt-4',
            'gpt-3.5-turbo',
            'claude-3-opus-20240229',
            'claude-3-sonnet-20240229',
            'command-r-plus',
            # Add more models
        ]
