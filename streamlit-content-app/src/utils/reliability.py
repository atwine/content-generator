"""
Error Handling & Reliability System
Comprehensive error handling with retry logic, circuit breakers, and graceful degradation
"""

import asyncio
import time
import random
import functools
from typing import Dict, List, Optional, Any, Callable, Union
from enum import Enum
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import traceback

from utils.logger import get_logger

logger = get_logger(__name__)


class ErrorType(Enum):
    """Classification of error types"""
    NETWORK = "network"
    MODEL = "model"
    VALIDATION = "validation"
    SYSTEM = "system"
    TIMEOUT = "timeout"
    RATE_LIMIT = "rate_limit"
    UNKNOWN = "unknown"


class ErrorSeverity(Enum):
    """Error severity levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class ErrorInfo:
    """Detailed error information"""
    error_type: ErrorType
    severity: ErrorSeverity
    message: str
    timestamp: datetime
    traceback: Optional[str] = None
    context: Optional[Dict[str, Any]] = None
    retry_count: int = 0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for logging"""
        return {
            'error_type': self.error_type.value,
            'severity': self.severity.value,
            'message': self.message,
            'timestamp': self.timestamp.isoformat(),
            'traceback': self.traceback,
            'context': self.context,
            'retry_count': self.retry_count
        }


class CircuitBreakerState(Enum):
    """Circuit breaker states"""
    CLOSED = "closed"      # Normal operation
    OPEN = "open"          # Failing, rejecting requests
    HALF_OPEN = "half_open"  # Testing if service recovered


@dataclass
class CircuitBreakerConfig:
    """Circuit breaker configuration"""
    failure_threshold: int = 5
    recovery_timeout: int = 60  # seconds
    success_threshold: int = 2  # successes needed to close from half-open
    timeout: float = 30.0  # operation timeout


class CircuitBreaker:
    """Circuit breaker pattern implementation"""
    
    def __init__(self, name: str, config: CircuitBreakerConfig = None):
        """Initialize circuit breaker"""
        self.name = name
        self.config = config or CircuitBreakerConfig()
        self.state = CircuitBreakerState.CLOSED
        self.failure_count = 0
        self.success_count = 0
        self.last_failure_time = None
        self.last_success_time = None
        
        logger.info(f"CircuitBreaker '{name}' initialized")
    
    def __call__(self, func: Callable) -> Callable:
        """Decorator to apply circuit breaker to function"""
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            return await self.call(func, *args, **kwargs)
        return wrapper
    
    async def call(self, func: Callable, *args, **kwargs) -> Any:
        """Execute function with circuit breaker protection"""
        # Check if circuit is open
        if self.state == CircuitBreakerState.OPEN:
            if self._should_attempt_reset():
                self.state = CircuitBreakerState.HALF_OPEN
                logger.info(f"CircuitBreaker '{self.name}' moved to HALF_OPEN")
            else:
                raise CircuitBreakerOpenException(f"Circuit breaker '{self.name}' is OPEN")
        
        try:
            # Execute function with timeout
            if asyncio.iscoroutinefunction(func):
                result = await asyncio.wait_for(func(*args, **kwargs), timeout=self.config.timeout)
            else:
                result = func(*args, **kwargs)
            
            # Record success
            self._record_success()
            return result
            
        except Exception as e:
            # Record failure
            self._record_failure()
            raise
    
    def _should_attempt_reset(self) -> bool:
        """Check if enough time has passed to attempt reset"""
        if not self.last_failure_time:
            return True
        
        time_since_failure = datetime.now() - self.last_failure_time
        return time_since_failure.total_seconds() >= self.config.recovery_timeout
    
    def _record_success(self):
        """Record successful operation"""
        self.last_success_time = datetime.now()
        
        if self.state == CircuitBreakerState.HALF_OPEN:
            self.success_count += 1
            if self.success_count >= self.config.success_threshold:
                self.state = CircuitBreakerState.CLOSED
                self.failure_count = 0
                self.success_count = 0
                logger.info(f"CircuitBreaker '{self.name}' moved to CLOSED")
        elif self.state == CircuitBreakerState.CLOSED:
            self.failure_count = 0  # Reset failure count on success
    
    def _record_failure(self):
        """Record failed operation"""
        self.last_failure_time = datetime.now()
        self.failure_count += 1
        
        if self.state == CircuitBreakerState.CLOSED:
            if self.failure_count >= self.config.failure_threshold:
                self.state = CircuitBreakerState.OPEN
                logger.warning(f"CircuitBreaker '{self.name}' moved to OPEN after {self.failure_count} failures")
        elif self.state == CircuitBreakerState.HALF_OPEN:
            self.state = CircuitBreakerState.OPEN
            self.success_count = 0
            logger.warning(f"CircuitBreaker '{self.name}' moved back to OPEN")
    
    def get_state(self) -> Dict[str, Any]:
        """Get current circuit breaker state"""
        return {
            'name': self.name,
            'state': self.state.value,
            'failure_count': self.failure_count,
            'success_count': self.success_count,
            'last_failure_time': self.last_failure_time.isoformat() if self.last_failure_time else None,
            'last_success_time': self.last_success_time.isoformat() if self.last_success_time else None
        }


class CircuitBreakerOpenException(Exception):
    """Exception raised when circuit breaker is open"""
    pass


def retry_with_backoff(max_retries: int = 3, base_delay: float = 1.0, 
                      max_delay: float = 60.0, exponential_base: float = 2.0,
                      jitter: bool = True, retry_on: List[Exception] = None):
    """Decorator for retry logic with exponential backoff"""
    
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            last_exception = None
            
            for attempt in range(max_retries + 1):
                try:
                    if asyncio.iscoroutinefunction(func):
                        return await func(*args, **kwargs)
                    else:
                        return func(*args, **kwargs)
                        
                except Exception as e:
                    last_exception = e
                    
                    # Check if we should retry this exception
                    if retry_on and not any(isinstance(e, exc_type) for exc_type in retry_on):
                        raise
                    
                    # Don't retry on last attempt
                    if attempt == max_retries:
                        break
                    
                    # Calculate delay with exponential backoff
                    delay = min(base_delay * (exponential_base ** attempt), max_delay)
                    
                    # Add jitter to prevent thundering herd
                    if jitter:
                        delay *= (0.5 + random.random() * 0.5)
                    
                    logger.warning(f"Attempt {attempt + 1} failed: {e}. Retrying in {delay:.2f}s...")
                    await asyncio.sleep(delay)
            
            # All retries exhausted
            logger.error(f"All {max_retries + 1} attempts failed. Last error: {last_exception}")
            raise last_exception
        
        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            # For sync functions, run the async wrapper in event loop
            return asyncio.run(async_wrapper(*args, **kwargs))
        
        # Return appropriate wrapper based on function type
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator


class ErrorClassifier:
    """Classify and analyze errors"""
    
    @staticmethod
    def classify_error(exception: Exception, context: Optional[Dict] = None) -> ErrorInfo:
        """Classify exception into error type and severity"""
        error_message = str(exception)
        error_type = ErrorType.UNKNOWN
        severity = ErrorSeverity.MEDIUM
        
        # Network-related errors
        if any(keyword in error_message.lower() for keyword in 
               ['connection', 'network', 'timeout', 'unreachable', 'dns']):
            error_type = ErrorType.NETWORK
            severity = ErrorSeverity.HIGH
        
        # Model-related errors
        elif any(keyword in error_message.lower() for keyword in 
                ['model', 'ollama', 'generation', 'inference']):
            error_type = ErrorType.MODEL
            severity = ErrorSeverity.HIGH
        
        # Validation errors
        elif any(keyword in error_message.lower() for keyword in 
                ['validation', 'invalid', 'format', 'schema']):
            error_type = ErrorType.VALIDATION
            severity = ErrorSeverity.LOW
        
        # Timeout errors
        elif 'timeout' in error_message.lower():
            error_type = ErrorType.TIMEOUT
            severity = ErrorSeverity.MEDIUM
        
        # Rate limiting
        elif any(keyword in error_message.lower() for keyword in 
                ['rate limit', 'too many requests', 'quota']):
            error_type = ErrorType.RATE_LIMIT
            severity = ErrorSeverity.MEDIUM
        
        # System errors
        elif any(keyword in error_message.lower() for keyword in 
                ['memory', 'disk', 'permission', 'system']):
            error_type = ErrorType.SYSTEM
            severity = ErrorSeverity.CRITICAL
        
        return ErrorInfo(
            error_type=error_type,
            severity=severity,
            message=error_message,
            timestamp=datetime.now(),
            traceback=traceback.format_exc(),
            context=context
        )


class GracefulDegradation:
    """Handle graceful degradation of service"""
    
    def __init__(self):
        """Initialize graceful degradation handler"""
        self.fallback_models = ["qwen3:8b", "gemma3:4b", "mistral:latest"]
        self.cached_responses: Dict[str, Any] = {}
        self.degraded_mode = False
        self.degradation_start_time = None
        
        logger.info("GracefulDegradation initialized")
    
    def enable_degraded_mode(self, reason: str):
        """Enable degraded mode"""
        self.degraded_mode = True
        self.degradation_start_time = datetime.now()
        logger.warning(f"Enabled degraded mode: {reason}")
    
    def disable_degraded_mode(self):
        """Disable degraded mode"""
        if self.degraded_mode:
            duration = datetime.now() - self.degradation_start_time
            self.degraded_mode = False
            self.degradation_start_time = None
            logger.info(f"Disabled degraded mode after {duration.total_seconds():.1f}s")
    
    def get_fallback_model(self, preferred_model: str) -> str:
        """Get fallback model if preferred is unavailable"""
        if preferred_model in self.fallback_models:
            # Return next model in fallback list
            try:
                current_index = self.fallback_models.index(preferred_model)
                if current_index < len(self.fallback_models) - 1:
                    return self.fallback_models[current_index + 1]
            except ValueError:
                pass
        
        # Return first fallback model
        return self.fallback_models[0]
    
    def cache_response(self, key: str, response: Any, ttl: int = 3600):
        """Cache response for fallback"""
        self.cached_responses[key] = {
            'response': response,
            'timestamp': datetime.now(),
            'ttl': ttl
        }
    
    def get_cached_response(self, key: str) -> Optional[Any]:
        """Get cached response if available and valid"""
        if key not in self.cached_responses:
            return None
        
        cached = self.cached_responses[key]
        age = (datetime.now() - cached['timestamp']).total_seconds()
        
        if age > cached['ttl']:
            del self.cached_responses[key]
            return None
        
        return cached['response']
    
    def is_degraded(self) -> bool:
        """Check if system is in degraded mode"""
        return self.degraded_mode


class HealthChecker:
    """System health monitoring"""
    
    def __init__(self):
        """Initialize health checker"""
        self.health_status: Dict[str, Dict] = {}
        self.last_check_time = None
        
        logger.info("HealthChecker initialized")
    
    async def check_ollama_health(self) -> Dict[str, Any]:
        """Check Ollama server health"""
        try:
            from llm.client import OllamaClient
            client = OllamaClient()
            
            start_time = time.time()
            health = client.health_check()
            response_time = time.time() - start_time
            
            status = {
                'service': 'ollama',
                'status': 'healthy' if health.get('connected') else 'unhealthy',
                'response_time': response_time,
                'details': health,
                'timestamp': datetime.now().isoformat()
            }
            
            self.health_status['ollama'] = status
            return status
            
        except Exception as e:
            status = {
                'service': 'ollama',
                'status': 'error',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
            self.health_status['ollama'] = status
            return status
    
    async def check_database_health(self) -> Dict[str, Any]:
        """Check database health"""
        try:
            from utils.database import DatabaseManager
            db = DatabaseManager()
            
            start_time = time.time()
            # Simple query to test database
            experiments = db.list_experiments()
            response_time = time.time() - start_time
            
            status = {
                'service': 'database',
                'status': 'healthy',
                'response_time': response_time,
                'details': {'experiment_count': len(experiments)},
                'timestamp': datetime.now().isoformat()
            }
            
            self.health_status['database'] = status
            return status
            
        except Exception as e:
            status = {
                'service': 'database',
                'status': 'error',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
            self.health_status['database'] = status
            return status
    
    async def check_system_resources(self) -> Dict[str, Any]:
        """Check system resource health"""
        try:
            import psutil
            
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            
            status = {
                'service': 'system',
                'status': 'healthy',
                'details': {
                    'cpu_percent': cpu_percent,
                    'memory_percent': memory.percent,
                    'disk_percent': disk.percent,
                    'memory_available_gb': memory.available / (1024**3),
                    'disk_free_gb': disk.free / (1024**3)
                },
                'timestamp': datetime.now().isoformat()
            }
            
            # Determine health based on thresholds
            if cpu_percent > 90 or memory.percent > 90 or disk.percent > 90:
                status['status'] = 'warning'
            
            self.health_status['system'] = status
            return status
            
        except ImportError:
            status = {
                'service': 'system',
                'status': 'unavailable',
                'error': 'psutil not available',
                'timestamp': datetime.now().isoformat()
            }
            self.health_status['system'] = status
            return status
        except Exception as e:
            status = {
                'service': 'system',
                'status': 'error',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
            self.health_status['system'] = status
            return status
    
    async def comprehensive_health_check(self) -> Dict[str, Any]:
        """Run comprehensive health check"""
        self.last_check_time = datetime.now()
        
        # Run all health checks
        ollama_health = await self.check_ollama_health()
        db_health = await self.check_database_health()
        system_health = await self.check_system_resources()
        
        # Determine overall health
        all_statuses = [ollama_health['status'], db_health['status'], system_health['status']]
        
        if any(status == 'error' for status in all_statuses):
            overall_status = 'unhealthy'
        elif any(status == 'warning' for status in all_statuses):
            overall_status = 'degraded'
        elif any(status == 'unavailable' for status in all_statuses):
            overall_status = 'partial'
        else:
            overall_status = 'healthy'
        
        return {
            'overall_status': overall_status,
            'timestamp': self.last_check_time.isoformat(),
            'services': {
                'ollama': ollama_health,
                'database': db_health,
                'system': system_health
            }
        }
    
    def get_health_summary(self) -> Dict[str, Any]:
        """Get current health summary"""
        return {
            'last_check': self.last_check_time.isoformat() if self.last_check_time else None,
            'services': self.health_status
        }


# Global instances
error_classifier = ErrorClassifier()
graceful_degradation = GracefulDegradation()
health_checker = HealthChecker()

# Circuit breakers for different services
ollama_circuit_breaker = CircuitBreaker("ollama", CircuitBreakerConfig(failure_threshold=3))
database_circuit_breaker = CircuitBreaker("database", CircuitBreakerConfig(failure_threshold=5))
