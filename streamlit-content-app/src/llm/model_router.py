"""
Smart Model Routing System for Ollama Models
Implements intelligent model selection based on content type and capabilities
"""

from typing import Dict, List, Optional, Tuple, Any
from enum import Enum
from dataclasses import dataclass, field
from datetime import datetime
import re
import time

from utils.logger import get_logger
from .client import OllamaClient

logger = get_logger(__name__)


class ModelCapability(Enum):
    """Model capability types for intelligent routing"""
    CODING = "coding"
    CREATIVE_WRITING = "creative_writing"
    STRUCTURED_OUTPUT = "structured_output"
    ANALYSIS = "analysis"
    FEW_SHOT_LEARNING = "few_shot_learning"
    REASONING = "reasoning"
    ROLE_PLAYING = "role_playing"
    JSON_OUTPUT = "json_output"
    STRUCTURED_TASKS = "structured_tasks"
    CONVERSATIONAL = "conversational"
    GENERAL_PURPOSE = "general_purpose"


class ContentType(Enum):
    """Content type classification for routing decisions"""
    CODE = "code"
    CREATIVE = "creative"
    TECHNICAL = "technical"
    MARKETING = "marketing"
    ANALYSIS = "analysis"
    STRUCTURED = "structured"
    CONVERSATIONAL = "conversational"
    UNKNOWN = "unknown"


@dataclass
class ModelPerformance:
    """Track model performance metrics"""
    model_name: str
    response_time: float = 0.0
    success_rate: float = 1.0
    quality_score: float = 0.8
    total_requests: int = 0
    successful_requests: int = 0
    last_updated: datetime = field(default_factory=datetime.now)
    
    def update_metrics(self, response_time: float, success: bool, quality: Optional[float] = None):
        """Update performance metrics with new data"""
        self.total_requests += 1
        if success:
            self.successful_requests += 1
        
        # Update response time (moving average)
        if self.total_requests == 1:
            self.response_time = response_time
        else:
            self.response_time = (self.response_time * 0.8) + (response_time * 0.2)
        
        # Update success rate
        self.success_rate = self.successful_requests / self.total_requests
        
        # Update quality score if provided
        if quality is not None:
            self.quality_score = (self.quality_score * 0.7) + (quality * 0.3)
        
        self.last_updated = datetime.now()


class ModelRouter:
    """Intelligent model routing system"""
    
    # Model capabilities mapping based on your available models
    MODEL_CAPABILITIES = {
        "qwen3:8b": [
            ModelCapability.CODING,
            ModelCapability.ANALYSIS,
            ModelCapability.STRUCTURED_OUTPUT,
            ModelCapability.REASONING,
            ModelCapability.GENERAL_PURPOSE
        ],
        "llama3.1:8b": [
            ModelCapability.CREATIVE_WRITING,
            ModelCapability.FEW_SHOT_LEARNING,
            ModelCapability.REASONING,
            ModelCapability.CONVERSATIONAL,
            ModelCapability.GENERAL_PURPOSE
        ],
        "gemma3:4b": [
            ModelCapability.ROLE_PLAYING,
            ModelCapability.JSON_OUTPUT,
            ModelCapability.STRUCTURED_TASKS,
            ModelCapability.CONVERSATIONAL,
            ModelCapability.GENERAL_PURPOSE
        ],
        "mistral:latest": [
            ModelCapability.ANALYSIS,
            ModelCapability.REASONING,
            ModelCapability.STRUCTURED_OUTPUT,
            ModelCapability.GENERAL_PURPOSE
        ],
        "deepcoder:1.5b-preview-fp16": [
            ModelCapability.CODING,
            ModelCapability.STRUCTURED_OUTPUT
        ]
    }
    
    # Content type patterns for automatic detection
    CONTENT_PATTERNS = {
        ContentType.CODE: [
            r'\b(function|class|def|import|from|#include|public|private|var|let|const)\b',
            r'[{}();]',
            r'\b(python|javascript|java|cpp|html|css|sql)\b'
        ],
        ContentType.CREATIVE: [
            r'\b(story|poem|creative|narrative|character|plot|imagine)\b',
            r'\b(write|create|generate).*\b(story|poem|article|blog)\b'
        ],
        ContentType.TECHNICAL: [
            r'\b(documentation|technical|specification|architecture|design)\b',
            r'\b(explain|describe|analyze|implement)\b'
        ],
        ContentType.MARKETING: [
            r'\b(marketing|advertisement|campaign|brand|product|sales)\b',
            r'\b(persuasive|compelling|engaging|catchy)\b'
        ],
        ContentType.ANALYSIS: [
            r'\b(analyze|analysis|compare|evaluate|assess|review)\b',
            r'\b(data|statistics|metrics|performance|results)\b'
        ],
        ContentType.STRUCTURED: [
            r'\b(json|xml|yaml|csv|table|format|structure)\b',
            r'\b(list|bullet|numbered|organized)\b'
        ]
    }
    
    def __init__(self, ollama_client: OllamaClient):
        """Initialize model router with Ollama client"""
        self.client = ollama_client
        self.performance_tracker: Dict[str, ModelPerformance] = {}
        self.available_models = self._discover_available_models()
        logger.info(f"ModelRouter initialized with {len(self.available_models)} available models")
    
    def _discover_available_models(self) -> List[str]:
        """Discover available models from Ollama"""
        try:
            models = self.client.list_models()
            available = [model['name'] for model in models]
            logger.info(f"Discovered available models: {available}")
            
            # Initialize performance tracking for available models
            for model_name in available:
                if model_name not in self.performance_tracker:
                    self.performance_tracker[model_name] = ModelPerformance(model_name)
            
            return available
        except Exception as e:
            logger.error(f"Failed to discover models: {e}")
            return []
    
    def detect_content_type(self, prompt: str) -> ContentType:
        """Detect content type from prompt using pattern matching"""
        prompt_lower = prompt.lower()
        
        # Score each content type based on pattern matches
        scores = {}
        for content_type, patterns in self.CONTENT_PATTERNS.items():
            score = 0
            for pattern in patterns:
                matches = len(re.findall(pattern, prompt_lower, re.IGNORECASE))
                score += matches
            scores[content_type] = score
        
        # Return the content type with highest score, or UNKNOWN if no matches
        if max(scores.values()) > 0:
            return max(scores, key=scores.get)
        return ContentType.UNKNOWN
    
    def get_required_capabilities(self, content_type: ContentType) -> List[ModelCapability]:
        """Map content type to required model capabilities"""
        capability_mapping = {
            ContentType.CODE: [ModelCapability.CODING, ModelCapability.STRUCTURED_OUTPUT],
            ContentType.CREATIVE: [ModelCapability.CREATIVE_WRITING, ModelCapability.FEW_SHOT_LEARNING],
            ContentType.TECHNICAL: [ModelCapability.ANALYSIS, ModelCapability.REASONING],
            ContentType.MARKETING: [ModelCapability.CREATIVE_WRITING, ModelCapability.ROLE_PLAYING],
            ContentType.ANALYSIS: [ModelCapability.ANALYSIS, ModelCapability.REASONING],
            ContentType.STRUCTURED: [ModelCapability.STRUCTURED_OUTPUT, ModelCapability.JSON_OUTPUT],
            ContentType.CONVERSATIONAL: [ModelCapability.ROLE_PLAYING, ModelCapability.FEW_SHOT_LEARNING],
            ContentType.UNKNOWN: [ModelCapability.GENERAL_PURPOSE]
        }
        return capability_mapping.get(content_type, [ModelCapability.GENERAL_PURPOSE])
    
    def is_model_suitable(self, model_name: str, required_capabilities: List[ModelCapability]) -> bool:
        """Check if model has required capabilities"""
        if model_name not in self.MODEL_CAPABILITIES:
            return False
        
        model_caps = self.MODEL_CAPABILITIES[model_name]
        
        # Check if model has at least one required capability
        return any(cap in model_caps for cap in required_capabilities)
    
    def calculate_model_score(self, model_name: str, required_capabilities: List[ModelCapability]) -> float:
        """Calculate suitability score for a model"""
        if model_name not in self.available_models:
            return 0.0
        
        if not self.is_model_suitable(model_name, required_capabilities):
            return 0.0
        
        # Base score from capability match
        model_caps = self.MODEL_CAPABILITIES.get(model_name, [])
        capability_score = len(set(required_capabilities) & set(model_caps)) / len(required_capabilities)
        
        # Performance score from historical data
        performance = self.performance_tracker.get(model_name)
        if performance:
            performance_score = (
                performance.success_rate * 0.4 +
                performance.quality_score * 0.4 +
                (1.0 / (1.0 + performance.response_time)) * 0.2  # Inverse of response time
            )
        else:
            performance_score = 0.5  # Default score for new models
        
        # Combined score (70% capability, 30% performance)
        final_score = capability_score * 0.7 + performance_score * 0.3
        
        return final_score
    
    def get_best_model(self, prompt: str, content_type: Optional[ContentType] = None) -> Tuple[str, float]:
        """Get the best model for a given prompt and content type"""
        # Detect content type if not provided
        if content_type is None:
            content_type = self.detect_content_type(prompt)
        
        required_capabilities = self.get_required_capabilities(content_type)
        
        logger.info(f"Routing for content type: {content_type.value}, required capabilities: {[c.value for c in required_capabilities]}")
        
        # Score all available models
        model_scores = {}
        for model_name in self.available_models:
            score = self.calculate_model_score(model_name, required_capabilities)
            if score > 0:
                model_scores[model_name] = score
        
        if not model_scores:
            # Fallback to first available model
            fallback_model = self.available_models[0] if self.available_models else "qwen3:8b"
            logger.warning(f"No suitable models found, falling back to: {fallback_model}")
            return fallback_model, 0.5
        
        # Return model with highest score
        best_model = max(model_scores, key=model_scores.get)
        best_score = model_scores[best_model]
        
        logger.info(f"Selected model: {best_model} (score: {best_score:.3f})")
        return best_model, best_score
    
    def track_performance(self, model_name: str, response_time: float, success: bool, quality_score: Optional[float] = None):
        """Track model performance metrics"""
        if model_name not in self.performance_tracker:
            self.performance_tracker[model_name] = ModelPerformance(model_name)
        
        self.performance_tracker[model_name].update_metrics(response_time, success, quality_score)
        
        logger.debug(f"Updated performance for {model_name}: "
                    f"response_time={response_time:.3f}s, success={success}, "
                    f"success_rate={self.performance_tracker[model_name].success_rate:.3f}")
    
    def get_performance_stats(self, model_name: str) -> Optional[ModelPerformance]:
        """Get performance statistics for a model"""
        return self.performance_tracker.get(model_name)
    
    def get_all_performance_stats(self) -> Dict[str, ModelPerformance]:
        """Get performance statistics for all models"""
        return self.performance_tracker.copy()
    
    def refresh_available_models(self):
        """Refresh the list of available models"""
        self.available_models = self._discover_available_models()
        logger.info(f"Refreshed available models: {self.available_models}")
