"""
Configuration management for Streamlit Content A/B Testing Engine
"""

import os
from typing import Optional
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Config:
    """Configuration class for application settings"""
    
    def __init__(self):
        """Initialize configuration with environment variables and defaults"""
        # Ollama Configuration
        self.OLLAMA_HOST = os.getenv('OLLAMA_HOST', 'http://localhost:11434')
        self.OLLAMA_MAX_LOADED_MODELS = int(os.getenv('OLLAMA_MAX_LOADED_MODELS', '2'))
        self.OLLAMA_NUM_PARALLEL = int(os.getenv('OLLAMA_NUM_PARALLEL', '2'))
        
        # Database Configuration
        self.DATABASE_PATH = os.getenv('DATABASE_PATH', 'src/data/experiments.db')
        
        # Logging Configuration
        self.LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
        
        # Application Configuration
        self.STREAMLIT_PORT = int(os.getenv('STREAMLIT_PORT', '8501'))
        self.DEBUG_MODE = os.getenv('DEBUG_MODE', 'False').lower() == 'true'
        
        # Validate required configuration
        self._validate_config()
    
    def _validate_config(self):
        """Validate configuration values"""
        if not self.OLLAMA_HOST:
            raise ValueError("OLLAMA_HOST is required")
        
        if self.OLLAMA_MAX_LOADED_MODELS < 1:
            raise ValueError("OLLAMA_MAX_LOADED_MODELS must be at least 1")
        
        if self.OLLAMA_NUM_PARALLEL < 1:
            raise ValueError("OLLAMA_NUM_PARALLEL must be at least 1")
        
        if not self.DATABASE_PATH:
            raise ValueError("DATABASE_PATH is required")
    
    def get_database_url(self) -> str:
        """Get SQLite database URL"""
        return f"sqlite:///{self.DATABASE_PATH}"
    
    def get_ollama_config(self) -> dict:
        """Get Ollama configuration as dictionary"""
        return {
            'host': self.OLLAMA_HOST,
            'max_loaded_models': self.OLLAMA_MAX_LOADED_MODELS,
            'num_parallel': self.OLLAMA_NUM_PARALLEL
        }

# Global configuration instance
config = Config()
