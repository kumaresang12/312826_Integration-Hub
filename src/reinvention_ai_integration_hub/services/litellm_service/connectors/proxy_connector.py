"""
Proxy Connector for LiteLLM
Connect to LiteLLM proxy server for model inference
"""

import requests
import logging
from typing import Optional, Dict, Any, List
import json

logger = logging.getLogger(__name__)


class ProxyConnector:
    """
    Connector for proxy-based model inference using LiteLLM Proxy Server
    """
    
    def __init__(
        self,
        proxy_url: str,
        api_key: Optional[str] = None,
        timeout: int = 120,
        **kwargs
    ):
        """
        Initialize Proxy Connector
        
        Args:
            proxy_url: URL of the LiteLLM proxy server (e.g., 'http://localhost:4000')
            api_key: API key for proxy authentication
            timeout: Request timeout in seconds
            **kwargs: Additional configuration parameters
        """
        self.proxy_url = proxy_url.rstrip('/')
        self.api_key = api_key
        self.timeout = timeout
        self.config = kwargs
        self.headers = self._build_headers()
        logger.info(f"ProxyConnector initialized with URL: {self.proxy_url}")
    
    def _build_headers(self) -> Dict[str, str]:
        """Build request headers"""
        headers = {
            'Content-Type': 'application/json'
        }
        if self.api_key:
            headers['Authorization'] = f'Bearer {self.api_key}'
        return headers
    
    def complete(
        self,
        model: str,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Perform completion using LiteLLM Proxy
        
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
            logger.info(f"Making proxy completion request to model: {model}")
            
            payload = {
                'model': model,
                'messages': messages,
                'temperature': temperature,
            }
            
            if max_tokens:
                payload['max_tokens'] = max_tokens
            
            # Add any additional parameters
            payload.update(kwargs)
            
            response = requests.post(
                f'{self.proxy_url}/chat/completions',
                headers=self.headers,
                json=payload,
                timeout=self.timeout
            )
            
            response.raise_for_status()
            data = response.json()
            
            result = {
                'success': True,
                'model': model,
                'response': data['choices'][0]['message']['content'],
                'usage': data.get('usage', {}),
                'raw_response': data
            }
            
            logger.info(f"Proxy completion successful for model: {model}")
            return result
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Error in proxy completion: {str(e)}")
            return {
                'success': False,
                'model': model,
                'error': str(e)
            }
        except Exception as e:
            logger.error(f"Unexpected error in proxy completion: {str(e)}")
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
        Perform streaming completion using LiteLLM Proxy
        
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
            logger.info(f"Making proxy streaming request to model: {model}")
            
            payload = {
                'model': model,
                'messages': messages,
                'temperature': temperature,
                'stream': True
            }
            
            if max_tokens:
                payload['max_tokens'] = max_tokens
            
            payload.update(kwargs)
            
            response = requests.post(
                f'{self.proxy_url}/chat/completions',
                headers=self.headers,
                json=payload,
                timeout=self.timeout,
                stream=True
            )
            
            response.raise_for_status()
            
            for line in response.iter_lines():
                if line:
                    line = line.decode('utf-8')
                    if line.startswith('data: '):
                        data_str = line[6:]
                        if data_str.strip() == '[DONE]':
                            break
                        try:
                            data = json.loads(data_str)
                            if data['choices'][0].get('delta', {}).get('content'):
                                yield {
                                    'success': True,
                                    'chunk': data['choices'][0]['delta']['content'],
                                    'raw_chunk': data
                                }
                        except json.JSONDecodeError:
                            continue
                            
        except Exception as e:
            logger.error(f"Error in proxy streaming: {str(e)}")
            yield {
                'success': False,
                'error': str(e)
            }
    
    def get_available_models(self) -> List[str]:
        """
        Get list of available models from proxy server
        
        Returns:
            List of model identifiers
        """
        try:
            response = requests.get(
                f'{self.proxy_url}/models',
                headers=self.headers,
                timeout=self.timeout
            )
            response.raise_for_status()
            data = response.json()
            
            # Extract model IDs from response
            models = [model['id'] for model in data.get('data', [])]
            logger.info(f"Retrieved {len(models)} models from proxy")
            return models
            
        except Exception as e:
            logger.error(f"Error getting models from proxy: {str(e)}")
            return []
    
    def health_check(self) -> bool:
        """
        Check if proxy server is healthy
        
        Returns:
            True if server is healthy, False otherwise
        """
        try:
            response = requests.get(
                f'{self.proxy_url}/health',
                timeout=10
            )
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Proxy health check failed: {str(e)}")
            return False
