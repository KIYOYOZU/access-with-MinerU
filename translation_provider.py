#!/usr/bin/env python3
"""
Translation Provider Abstraction Layer
Supports OpenAI-compatible completion APIs with pluggable configuration
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Generator
import requests
import json


class TranslationProvider(ABC):
    """Abstract base class for translation providers"""
    
    @abstractmethod
    def complete(self, messages: List[Dict[str, str]], stream: bool = False) -> str:
        """
        Send completion request to the provider
        
        Args:
            messages: List of message dicts with 'role' and 'content'
            stream: Whether to stream the response
            
        Returns:
            The completion text
        """
        pass
    
    @abstractmethod
    def stream_complete(self, messages: List[Dict[str, str]]) -> Generator[str, None, None]:
        """
        Stream completion response from the provider
        
        Args:
            messages: List of message dicts with 'role' and 'content'
            
        Yields:
            Chunks of completion text
        """
        pass


class OpenAICompatibleProvider(TranslationProvider):
    """OpenAI-compatible API provider"""
    
    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.openai.com/v1",
        model: str = "gpt-4",
        temperature: float = 0.3,
        max_tokens: Optional[int] = None,
        timeout: int = 300
    ):
        """
        Initialize OpenAI-compatible provider
        
        Args:
            api_key: API key for authentication
            base_url: Base URL for the API endpoint
            model: Model identifier to use
            temperature: Sampling temperature (0-2)
            max_tokens: Maximum tokens to generate
            timeout: Request timeout in seconds
        """
        self.api_key = api_key
        self.base_url = base_url.rstrip('/')
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.timeout = timeout
        
    def _get_headers(self) -> Dict[str, str]:
        """Get request headers"""
        return {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }
    
    def complete(self, messages: List[Dict[str, str]], stream: bool = False) -> str:
        """
        Send completion request to the provider
        
        Args:
            messages: List of message dicts with 'role' and 'content'
            stream: Whether to stream the response (ignored, returns full response)
            
        Returns:
            The completion text
        """
        url = f"{self.base_url}/chat/completions"
        
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature,
            "stream": False
        }
        
        if self.max_tokens:
            payload["max_tokens"] = self.max_tokens
        
        try:
            response = requests.post(
                url,
                headers=self._get_headers(),
                json=payload,
                timeout=self.timeout
            )
            
            if response.status_code != 200:
                raise Exception(f"API request failed: HTTP {response.status_code} - {response.text}")
            
            result = response.json()
            return result["choices"][0]["message"]["content"]
            
        except requests.exceptions.Timeout:
            raise Exception(f"Request timed out after {self.timeout} seconds")
        except requests.exceptions.ConnectionError as e:
            raise Exception(f"Connection error: {e}")
        except Exception as e:
            raise Exception(f"Completion request failed: {e}")
    
    def stream_complete(self, messages: List[Dict[str, str]]) -> Generator[str, None, None]:
        """
        Stream completion response from the provider
        
        Args:
            messages: List of message dicts with 'role' and 'content'
            
        Yields:
            Chunks of completion text
        """
        url = f"{self.base_url}/chat/completions"
        
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature,
            "stream": True
        }
        
        if self.max_tokens:
            payload["max_tokens"] = self.max_tokens
        
        try:
            response = requests.post(
                url,
                headers=self._get_headers(),
                json=payload,
                timeout=self.timeout,
                stream=True
            )
            
            if response.status_code != 200:
                raise Exception(f"API request failed: HTTP {response.status_code} - {response.text}")
            
            for line in response.iter_lines():
                if not line:
                    continue
                    
                line_text = line.decode('utf-8')
                
                if line_text.startswith('data: '):
                    data_str = line_text[6:]
                    
                    if data_str.strip() == '[DONE]':
                        break
                    
                    try:
                        data = json.loads(data_str)
                        delta = data.get("choices", [{}])[0].get("delta", {})
                        content = delta.get("content", "")
                        
                        if content:
                            yield content
                            
                    except json.JSONDecodeError:
                        continue
                        
        except requests.exceptions.Timeout:
            raise Exception(f"Request timed out after {self.timeout} seconds")
        except requests.exceptions.ConnectionError as e:
            raise Exception(f"Connection error: {e}")
        except Exception as e:
            raise Exception(f"Stream completion request failed: {e}")


def create_provider(
    provider_type: str = "openai",
    api_key: Optional[str] = None,
    base_url: Optional[str] = None,
    model: Optional[str] = None,
    **kwargs
) -> TranslationProvider:
    """
    Factory function to create a translation provider
    
    Args:
        provider_type: Type of provider ("openai" or custom)
        api_key: API key for authentication
        base_url: Base URL for the API endpoint
        model: Model identifier to use
        **kwargs: Additional provider-specific arguments
        
    Returns:
        TranslationProvider instance
    """
    if provider_type.lower() == "openai":
        if not api_key:
            raise ValueError("API key is required for OpenAI provider")
        
        provider_kwargs = {
            "api_key": api_key,
            "base_url": base_url or "https://api.openai.com/v1",
            "model": model or "gpt-4",
        }
        provider_kwargs.update(kwargs)
        
        return OpenAICompatibleProvider(**provider_kwargs)
    else:
        raise ValueError(f"Unsupported provider type: {provider_type}")
