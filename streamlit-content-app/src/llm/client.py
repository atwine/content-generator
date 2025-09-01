"""
Ollama client wrapper for Streamlit Content A/B Testing Engine
"""

import asyncio
import logging
from typing import Dict, List, Optional, Any, AsyncGenerator
import ollama

from utils.config import config
from utils.logger import get_logger

logger = get_logger(__name__)

class OllamaClient:
    """Ollama client wrapper with error handling and validation"""
    
    def __init__(self, host: str = None):
        """
        Initialize Ollama client
        
        Args:
            host: Ollama server host URL
        """
        # Resolve host from argument or environment configuration
        raw_host = host or config.OLLAMA_HOST
        
        # Guard: if the host uses 0.0.0.0 (bind address), remap to 127.0.0.1 for client connections
        # Rationale: clients cannot connect to 0.0.0.0; it's a wildcard bind. See verified issue:
        # https://github.com/ollama/ollama-python/issues/407
        if '0.0.0.0' in raw_host:
            logger.warning("OLLAMA_HOST uses 0.0.0.0 (bind address). Remapping to 127.0.0.1 for client connections.")
            raw_host = raw_host.replace('0.0.0.0', '127.0.0.1')
        
        # Ensure scheme is present for ollama.Client (expects http(s)://host:port)
        if not raw_host.startswith('http://') and not raw_host.startswith('https://'):
            raw_host = f'http://{raw_host}'
        
        self.host = raw_host
        self.client = ollama.Client(host=self.host)
        
        # Validate connection on initialization
        self._validate_connection()
        
        logger.info(f"Ollama client initialized with host: {self.host}")
    
    def _validate_connection(self):
        """Validate connection to Ollama server"""
        try:
            # Test connection by listing models
            self.list_models()
            logger.info("Ollama connection validated successfully")
        except Exception as e:
            logger.error(f"Failed to connect to Ollama server at {self.host}: {e}")
            raise ConnectionError(f"Cannot connect to Ollama server: {e}")
    
    def list_models(self) -> List[Dict[str, Any]]:
        """List available models"""
        try:
            response = self.client.list()
            # Some versions return a dict {"models": [...]}; newer typed clients may
            # return an object with a `.models` attribute; others may return a list.
            if isinstance(response, dict):
                models = response.get('models', [])
            elif hasattr(response, 'models'):
                models = getattr(response, 'models') or []
            else:
                models = response or []
            logger.debug(f"Found {len(models)} available models")
            return models
        except Exception as e:
            logger.error(f"Error listing models: {e}")
            raise
    
    def pull_model(self, model_name: str) -> bool:
        """
        Pull a model from Ollama registry
        
        Args:
            model_name: Name of the model to pull
            
        Returns:
            True if successful, False otherwise
        """
        try:
            logger.info(f"Pulling model: {model_name}")
            self.client.pull(model_name)
            logger.info(f"Successfully pulled model: {model_name}")
            return True
        except Exception as e:
            logger.error(f"Error pulling model {model_name}: {e}")
            return False
    
    def is_model_available(self, model_name: str) -> bool:
        """Check if a model is available locally"""
        try:
            models = self.list_models()
            names = []
            for m in models:
                # Accept dicts, strings, or typed objects with name/model attributes
                if isinstance(m, dict):
                    name = m.get('name') or m.get('model')
                elif isinstance(m, str):
                    name = m
                else:
                    name = getattr(m, 'name', None) or getattr(m, 'model', None)
                if name:
                    names.append(name)
            return model_name in names
        except Exception as e:
            logger.error(f"Error checking model availability: {e}")
            return False
    
    def chat(self, model: str, messages: List[Dict[str, str]], 
             stream: bool = False, **kwargs) -> Dict[str, Any]:
        """
        Send chat request to Ollama
        
        Args:
            model: Model name to use
            messages: List of message dictionaries
            stream: Whether to stream response
            **kwargs: Additional parameters
            
        Returns:
            Response from Ollama
        """
        try:
            if not self.is_model_available(model):
                logger.warning(f"Model {model} not available, attempting to pull...")
                if not self.pull_model(model):
                    raise ValueError(f"Model {model} not available and pull failed")
            
            response = self.client.chat(
                model=model,
                messages=messages,
                stream=stream,
                **kwargs
            )
            
            if not stream:
                logger.debug(f"Chat response received for model {model}")
            
            return response
            
        except Exception as e:
            logger.error(f"Error in chat request: {e}")
            raise
    
    async def chat_stream(self, model: str, messages: List[Dict[str, str]], 
                         **kwargs) -> AsyncGenerator[Dict[str, Any], None]:
        """
        Async streaming chat with Ollama
        
        Args:
            model: Model name to use
            messages: List of message dictionaries
            **kwargs: Additional parameters
            
        Yields:
            Streaming response chunks
        """
        try:
            if not self.is_model_available(model):
                logger.warning(f"Model {model} not available, attempting to pull...")
                if not self.pull_model(model):
                    raise ValueError(f"Model {model} not available and pull failed")
            
            # Use sync client with stream=True and convert to async
            stream = self.client.chat(
                model=model,
                messages=messages,
                stream=True,
                **kwargs
            )
            
            for chunk in stream:
                yield chunk
                # Allow other coroutines to run
                await asyncio.sleep(0)
                
        except Exception as e:
            logger.error(f"Error in streaming chat: {e}")
            raise
    
    def discover_available_models(self) -> Dict[str, List[str]]:
        """Discover and categorize available models"""
        try:
            models = self.list_models()
            categorized = {
                'coding': [],
                'creative': [],
                'general': [],
                'small': [],
                'large': []
            }
            
            for model in models:
                model_name = model['name'].lower()
                
                # Categorize based on model name patterns
                if any(keyword in model_name for keyword in ['code', 'qwen', 'deepseek']):
                    categorized['coding'].append(model['name'])
                elif any(keyword in model_name for keyword in ['llama', 'mistral']):
                    categorized['creative'].append(model['name'])
                elif any(keyword in model_name for keyword in ['gemma', 'phi']):
                    categorized['general'].append(model['name'])
                
                # Size categorization (rough estimation)
                if any(size in model_name for size in ['1b', '2b', '3b']):
                    categorized['small'].append(model['name'])
                elif any(size in model_name for size in ['7b', '8b', '13b', '14b']):
                    categorized['general'].append(model['name'])
                else:
                    categorized['large'].append(model['name'])
            
            return categorized
            
        except Exception as e:
            logger.error(f"Error discovering models: {e}")
            return {}
    
    def auto_pull_missing_models(self, required_models: List[str]) -> Dict[str, bool]:
        """
        Automatically pull missing required models
        
        Args:
            required_models: List of model names needed
            
        Returns:
            Dictionary mapping model names to pull success status
        """
        results = {}
        
        for model in required_models:
            if self.is_model_available(model):
                results[model] = True
                logger.info(f"Model {model} already available")
            else:
                logger.info(f"Pulling missing model: {model}")
                results[model] = self.pull_model(model)
        
        return results
    
    def get_model_info(self, model_name: str) -> Optional[Dict[str, Any]]:
        """Get detailed information about a model"""
        try:
            response = self.client.show(model_name)
            return response
        except Exception as e:
            logger.error(f"Error getting model info for {model_name}: {e}")
            return None
    
    def health_check(self) -> Dict[str, Any]:
        """Perform health check on Ollama connection"""
        health_status = {
            'connected': False,
            'models_available': 0,
            'host': self.host,
            'error': None
        }
        
        try:
            models = self.list_models()
            health_status['connected'] = True
            health_status['models_available'] = len(models)
            logger.debug("Ollama health check passed")
        except Exception as e:
            health_status['error'] = str(e)
            logger.error(f"Ollama health check failed: {e}")
        
        return health_status
