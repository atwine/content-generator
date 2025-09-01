"""
Real-time Streaming System for Ollama Models
Implements streaming handlers for real-time content generation with Streamlit integration
"""

import asyncio
from typing import AsyncGenerator, Dict, List, Optional, Any, Callable
import time
from datetime import datetime
import streamlit as st

from utils.logger import get_logger
from .client import OllamaClient

logger = get_logger(__name__)


class StreamHandler:
    """Handle real-time streaming from Ollama models"""
    
    def __init__(self, ollama_client: OllamaClient):
        """Initialize stream handler with Ollama client"""
        self.client = ollama_client
        self.active_streams: Dict[str, bool] = {}
        self.stream_metrics: Dict[str, Dict] = {}
        logger.info("StreamHandler initialized")
    
    async def stream_content(self, model: str, messages: List[Dict], stream_id: Optional[str] = None) -> AsyncGenerator[str, None]:
        """Stream content from Ollama model"""
        if stream_id is None:
            stream_id = f"stream_{int(time.time() * 1000)}"
        
        self.active_streams[stream_id] = True
        start_time = time.time()
        total_tokens = 0
        
        try:
            logger.info(f"Starting stream {stream_id} with model {model}")
            
            # Initialize stream metrics
            self.stream_metrics[stream_id] = {
                'start_time': start_time,
                'model': model,
                'total_tokens': 0,
                'chunks_received': 0,
                'status': 'streaming'
            }
            
            # Stream from Ollama
            async for chunk in self.client.chat_stream(model, messages):
                # Check if stream was cancelled
                if not self.active_streams.get(stream_id, False):
                    logger.info(f"Stream {stream_id} cancelled")
                    break
                
                if chunk and 'message' in chunk and 'content' in chunk['message']:
                    content = chunk['message']['content']
                    if content:
                        total_tokens += len(content.split())
                        self.stream_metrics[stream_id]['chunks_received'] += 1
                        self.stream_metrics[stream_id]['total_tokens'] = total_tokens
                        
                        yield content
            
            # Mark stream as completed
            self.stream_metrics[stream_id]['status'] = 'completed'
            self.stream_metrics[stream_id]['duration'] = time.time() - start_time
            
            logger.info(f"Stream {stream_id} completed: {total_tokens} tokens in {time.time() - start_time:.2f}s")
            
        except Exception as e:
            logger.error(f"Stream {stream_id} error: {e}")
            self.stream_metrics[stream_id]['status'] = 'error'
            self.stream_metrics[stream_id]['error'] = str(e)
            raise
        finally:
            # Clean up
            self.active_streams.pop(stream_id, None)
    
    def cancel_stream(self, stream_id: str):
        """Cancel an active stream"""
        if stream_id in self.active_streams:
            self.active_streams[stream_id] = False
            logger.info(f"Stream {stream_id} cancellation requested")
    
    def get_stream_metrics(self, stream_id: str) -> Optional[Dict]:
        """Get metrics for a specific stream"""
        return self.stream_metrics.get(stream_id)
    
    def get_active_streams(self) -> List[str]:
        """Get list of currently active stream IDs"""
        return [sid for sid, active in self.active_streams.items() if active]


class StreamlitStreamHandler:
    """Streamlit-specific streaming handler with UI integration"""
    
    def __init__(self, stream_handler: StreamHandler):
        """Initialize with base stream handler"""
        self.stream_handler = stream_handler
        self.typewriter_delay = 0.02  # Default delay between characters
        logger.info("StreamlitStreamHandler initialized")
    
    def create_streamlit_generator(self, stream: AsyncGenerator[str, None]) -> AsyncGenerator[str, None]:
        """Create a generator compatible with st.write_stream()"""
        async def streamlit_generator():
            buffer = ""
            async for chunk in stream:
                buffer += chunk
                # Yield character by character for typewriter effect
                for char in chunk:
                    yield char
                    if self.typewriter_delay > 0:
                        await asyncio.sleep(self.typewriter_delay)
        
        return streamlit_generator()
    
    def stream_to_container(self, container, stream: AsyncGenerator[str, None], 
                          placeholder_text: str = "Generating content...") -> str:
        """Stream content to a Streamlit container with real-time updates"""
        full_content = ""
        
        # Create placeholder
        placeholder = container.empty()
        placeholder.markdown(f"*{placeholder_text}*")
        
        try:
            # Note: This is a simplified version. In practice, you'd need to handle
            # the async nature properly with Streamlit's event loop
            async def stream_to_ui():
                nonlocal full_content
                async for chunk in stream:
                    full_content += chunk
                    # Update the container with accumulated content
                    placeholder.markdown(full_content + "▌")  # Add cursor
                
                # Remove cursor when done
                placeholder.markdown(full_content)
                return full_content
            
            # For now, return a synchronous version
            # In a real implementation, you'd integrate this with Streamlit's async handling
            return full_content
            
        except Exception as e:
            logger.error(f"Error streaming to container: {e}")
            placeholder.error(f"Streaming error: {e}")
            return full_content
    
    def set_typewriter_delay(self, delay: float):
        """Set delay between characters for typewriter effect"""
        self.typewriter_delay = max(0, delay)
        logger.debug(f"Typewriter delay set to {delay}s")


class ParallelStreamManager:
    """Manage multiple parallel streams for A/B testing variations"""
    
    def __init__(self, stream_handler: StreamHandler, max_concurrent: int = 3):
        """Initialize parallel stream manager"""
        self.stream_handler = stream_handler
        self.max_concurrent = max_concurrent
        self.active_parallel_streams: Dict[str, List[str]] = {}
        logger.info(f"ParallelStreamManager initialized with max_concurrent={max_concurrent}")
    
    async def stream_multiple_variations(self, 
                                       experiment_id: str,
                                       variations: List[Dict[str, Any]]) -> Dict[str, AsyncGenerator[str, None]]:
        """Stream multiple variations in parallel for A/B testing"""
        if len(variations) > self.max_concurrent:
            logger.warning(f"Requested {len(variations)} streams, limiting to {self.max_concurrent}")
            variations = variations[:self.max_concurrent]
        
        streams = {}
        stream_ids = []
        
        try:
            # Start all streams
            for i, variation in enumerate(variations):
                stream_id = f"{experiment_id}_var_{i}_{int(time.time() * 1000)}"
                stream_ids.append(stream_id)
                
                model = variation.get('model', 'qwen3:8b')
                messages = variation.get('messages', [])
                
                # Create stream generator
                stream = self.stream_handler.stream_content(model, messages, stream_id)
                streams[variation.get('name', f'variation_{i}')] = stream
                
                logger.info(f"Started parallel stream {stream_id} for variation {variation.get('name')}")
            
            # Track parallel streams
            self.active_parallel_streams[experiment_id] = stream_ids
            
            return streams
            
        except Exception as e:
            logger.error(f"Error starting parallel streams for experiment {experiment_id}: {e}")
            # Cancel any started streams
            for stream_id in stream_ids:
                self.stream_handler.cancel_stream(stream_id)
            raise
    
    def cancel_parallel_streams(self, experiment_id: str):
        """Cancel all streams for an experiment"""
        if experiment_id in self.active_parallel_streams:
            stream_ids = self.active_parallel_streams[experiment_id]
            for stream_id in stream_ids:
                self.stream_handler.cancel_stream(stream_id)
            
            del self.active_parallel_streams[experiment_id]
            logger.info(f"Cancelled all parallel streams for experiment {experiment_id}")
    
    def get_parallel_stream_status(self, experiment_id: str) -> Dict[str, Any]:
        """Get status of all parallel streams for an experiment"""
        if experiment_id not in self.active_parallel_streams:
            return {'status': 'not_found'}
        
        stream_ids = self.active_parallel_streams[experiment_id]
        status = {
            'experiment_id': experiment_id,
            'total_streams': len(stream_ids),
            'active_streams': 0,
            'completed_streams': 0,
            'error_streams': 0,
            'streams': {}
        }
        
        for stream_id in stream_ids:
            metrics = self.stream_handler.get_stream_metrics(stream_id)
            if metrics:
                stream_status = metrics.get('status', 'unknown')
                status['streams'][stream_id] = metrics
                
                if stream_status == 'streaming':
                    status['active_streams'] += 1
                elif stream_status == 'completed':
                    status['completed_streams'] += 1
                elif stream_status == 'error':
                    status['error_streams'] += 1
        
        return status


class StreamOptimizer:
    """Optimize streaming performance based on content and network conditions"""
    
    def __init__(self):
        """Initialize stream optimizer"""
        self.chunk_size_history: List[int] = []
        self.latency_history: List[float] = []
        self.optimal_chunk_size = 50  # Default chunk size
        logger.info("StreamOptimizer initialized")
    
    def calculate_optimal_chunk_size(self, content_length: int, target_latency: float = 0.1) -> int:
        """Calculate optimal chunk size based on content length and target latency"""
        if content_length < 100:
            return 10  # Small chunks for short content
        elif content_length < 1000:
            return 25  # Medium chunks for medium content
        else:
            return 50   # Larger chunks for long content
    
    def adapt_streaming_speed(self, network_latency: float) -> float:
        """Adapt streaming speed based on network conditions"""
        if network_latency < 0.05:
            return 0.01  # Fast streaming for low latency
        elif network_latency < 0.2:
            return 0.02  # Normal streaming
        else:
            return 0.05  # Slower streaming for high latency
    
    def track_performance(self, chunk_size: int, latency: float):
        """Track streaming performance metrics"""
        self.chunk_size_history.append(chunk_size)
        self.latency_history.append(latency)
        
        # Keep only recent history
        if len(self.chunk_size_history) > 100:
            self.chunk_size_history = self.chunk_size_history[-50:]
            self.latency_history = self.latency_history[-50:]
        
        # Update optimal chunk size based on performance
        if len(self.latency_history) >= 10:
            avg_latency = sum(self.latency_history[-10:]) / 10
            if avg_latency < 0.05:
                self.optimal_chunk_size = min(self.optimal_chunk_size + 5, 100)
            elif avg_latency > 0.2:
                self.optimal_chunk_size = max(self.optimal_chunk_size - 5, 10)
    
    def get_recommendations(self) -> Dict[str, Any]:
        """Get streaming optimization recommendations"""
        if not self.latency_history:
            return {'status': 'insufficient_data'}
        
        avg_latency = sum(self.latency_history) / len(self.latency_history)
        
        return {
            'optimal_chunk_size': self.optimal_chunk_size,
            'recommended_delay': self.adapt_streaming_speed(avg_latency),
            'average_latency': avg_latency,
            'performance_trend': 'improving' if len(self.latency_history) >= 2 and 
                               self.latency_history[-1] < self.latency_history[-2] else 'stable'
        }
