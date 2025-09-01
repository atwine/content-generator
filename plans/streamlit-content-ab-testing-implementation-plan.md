# Streamlit Content A/B Testing Engine - Implementation Plan

## Project Overview

**Goal**: Build a Streamlit-based Content A/B Testing Engine powered by local Ollama models that generates content variations, streams responses in real time, and manages experiments and analytics via SQLite.

**Technology Stack**: Python 3.11+, Streamlit, Ollama, SQLite, pandas, plotly, asyncio, Docker

**Performance Targets**: <2s response time, OLLAMA_MAX_LOADED_MODELS=2, OLLAMA_NUM_PARALLEL=2

## System Architecture

### Core Components
```
streamlit-content-app/
├── src/
│   ├── llm/                    # Ollama integration
│   │   ├── __init__.py
│   │   ├── client.py           # Ollama client wrapper
│   │   ├── model_router.py     # Smart model routing
│   │   └── streaming.py        # Real-time streaming handlers
│   ├── ui/                     # Streamlit components
│   │   ├── __init__.py
│   │   ├── main_app.py         # Main Streamlit interface
│   │   ├── experiment_ui.py    # A/B test management UI
│   │   ├── analytics_ui.py     # Analytics dashboard
│   │   └── content_ui.py       # Content generation UI
│   ├── utils/                  # Configuration and helpers
│   │   ├── __init__.py
│   │   ├── config.py           # Configuration management
│   │   ├── database.py         # SQLite operations
│   │   └── statistics.py       # A/B test statistics
│   └── data/
│       ├── experiments.db      # SQLite database
│       └── templates/          # Prompt templates
├── docker-compose.yml          # Docker development setup
├── Dockerfile                  # Application container
├── requirements.txt            # Python dependencies
├── .env.example               # Environment variables template
└── README.md                  # Project documentation
```

### Database Schema
```sql
-- Experiments table
CREATE TABLE experiments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    description TEXT,
    status TEXT DEFAULT 'draft',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    config JSON
);

-- Variations table
CREATE TABLE variations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    experiment_id INTEGER,
    name TEXT NOT NULL,
    content JSON,
    model_used TEXT,
    prompt_template TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (experiment_id) REFERENCES experiments (id)
);

-- User assignments table
CREATE TABLE user_assignments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL,
    experiment_id INTEGER,
    variation_id INTEGER,
    assigned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (experiment_id) REFERENCES experiments (id),
    FOREIGN KEY (variation_id) REFERENCES variations (id)
);

-- Events table
CREATE TABLE events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL,
    experiment_id INTEGER,
    variation_id INTEGER,
    event_type TEXT,
    event_data JSON,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (experiment_id) REFERENCES experiments (id),
    FOREIGN KEY (variation_id) REFERENCES variations (id)
);
```

## Implementation Phases

### Phase 1: Foundation Setup (Days 1-2)
**Objective**: Set up project structure and core dependencies

#### Task 1: Project Structure Creation
**Objective**: Create complete directory structure and initialize Python environment

- [x] Create root project directory `streamlit-content-app/`
- [x] Create `src/` directory
- [x] Create `src/llm/` directory with `__init__.py`
- [x] Create `src/ui/` directory with `__init__.py`
- [x] Create `src/utils/` directory with `__init__.py`
- [x] Create `src/data/` directory
- [x] Create `src/data/templates/` directory
- [x] Navigate to project root directory
- [x] Run `python -m venv venv` to create virtual environment
- [x] Activate virtual environment (`venv\Scripts\activate` on Windows)
- [x] Upgrade pip: `python -m pip install --upgrade pip`
- [x] Create `requirements.txt` with core dependencies:
  - [x] Add `streamlit>=1.28.0`
  - [x] Add `ollama>=0.1.7`
  - [x] Add `sqlite3` (built-in)
  - [x] Add `sqlalchemy>=2.0.0`
  - [x] Add `pandas>=2.0.0`
  - [x] Add `plotly>=5.15.0`
  - [x] Add `asyncio` (built-in)
  - [x] Add `pydantic>=2.0.0`
  - [x] Add `python-dotenv>=1.0.0`
- [x] Install dependencies: `pip install -r requirements.txt`
- [x] Verify installation by importing key modules in Python REPL

#### Task 2: Environment Configuration
**Objective**: Set up configuration management and environment variables

- [x] Create `.env.example` file in project root
- [x] Add Ollama configuration variables to `.env.example`:
  - [x] `OLLAMA_HOST=http://localhost:11434`
  - [x] `OLLAMA_MAX_LOADED_MODELS=2`
  - [x] `OLLAMA_NUM_PARALLEL=2`
  - [x] `DATABASE_PATH=src/data/experiments.db`
  - [x] `LOG_LEVEL=INFO`
- [x] Create `src/utils/config.py` file
- [x] Implement configuration class in `config.py`:
  - [x] Import `os` and `dotenv`
  - [x] Create `Config` class with all environment variables
  - [x] Add `load_dotenv()` call
  - [x] Add validation for required variables
  - [x] Add default values for optional variables
- [x] Create `src/utils/logger.py` file
- [x] Implement logging configuration:
  - [x] Import `logging` and `config`
  - [x] Set up log format with timestamp and level
  - [x] Configure file and console handlers
  - [x] Create `get_logger()` function
- [x] Test configuration loading by creating test script
- [x] Verify all environment variables load correctly

#### Task 3: Database Setup
**Objective**: Implement SQLite database schema and basic operations

- [x] Create `src/utils/database.py` file
- [x] Import required modules:
  - [x] `sqlite3`
  - [x] `sqlalchemy`
  - [x] `json`
  - [x] `datetime`
  - [x] Local `config` and `logger`
- [x] Define database schema:
  - [x] Create `experiments` table SQL
  - [x] Create `variations` table SQL
  - [x] Create `user_assignments` table SQL
  - [x] Create `events` table SQL
- [x] Implement `DatabaseManager` class:
  - [x] Add `__init__` method with database path
  - [x] Add `create_tables()` method
  - [x] Add `get_connection()` method
  - [x] Add proper connection closing and error handling
- [x] Implement CRUD operations for experiments:
  - [x] `create_experiment(name, description, config)`
  - [x] `get_experiment(experiment_id)`
  - [x] `update_experiment(experiment_id, **kwargs)`
  - [x] `delete_experiment(experiment_id)`
  - [x] `list_experiments(status=None)`
- [x] Implement CRUD operations for variations:
  - [x] `create_variation(experiment_id, name, content, model_used, prompt_template)`
  - [x] `get_variation(variation_id)`
  - [x] `get_variations_by_experiment(experiment_id)`
  - [x] `update_variation(variation_id, **kwargs)`
  - [x] `delete_variation(variation_id)`
- [x] Create database initialization script
- [x] Test database operations with sample data
- [x] Verify JSON fields work correctly
- [x] Add database backup functionality

#### Task 4: Basic Ollama Integration
**Objective**: Implement Ollama client wrapper and test connectivity

- [x] Create `src/llm/client.py` file
- [x] Import required modules:
  - [x] `ollama`
  - [x] `asyncio`
  - [x] `typing`
  - [x] Local `config` and `logger`
- [x] Implement `OllamaClient` class:
  - [x] Add `__init__` method with host configuration
  - [x] Add connection validation in `__init__`
  - [x] Add `list_models()` method
  - [x] Add `pull_model(model_name)` method
  - [x] Add `is_model_available(model_name)` method
  - [x] Add error handling for connection issues
- [x] Implement basic chat functionality:
  - [x] Add `chat(model, messages, stream=False)` method
  - [x] Add `chat_stream(model, messages)` async method
  - [x] Add response validation and error handling
  - [x] Add timeout configuration
- [x] Implement model discovery:
  - [x] Add `discover_available_models()` method
  - [x] Add `auto_pull_missing_models(required_models)` method
  - [x] Add model capability detection
- [x] Create test script for Ollama integration:
  - [x] Test connection to Ollama server
  - [x] Test model listing
  - [x] Test pulling a small model (e.g., `gemma2:2b`)
  - [x] Test basic chat functionality
  - [x] Test streaming functionality
- [x] Add comprehensive error handling:
  - [x] Connection timeout errors
  - [x] Model not found errors
  - [x] Invalid response format errors
  - [x] Network connectivity issues
- [x] Verify all basic functionality works correctly

**Acceptance Criteria**:
- [x] Project structure created and virtual environment activated
- [x] All dependencies installed and importable
- [x] Environment configuration loading correctly
- [x] Database schema implemented and tested with sample data
- [x] Basic Ollama connection established and tested
- [x] Model discovery and pulling functionality working
- [x] Basic chat and streaming functionality verified

### Phase 2: Core LLM Integration (Days 3-4)
**Objective**: Implement smart model routing and streaming capabilities

#### Task 1: Smart Model Routing
**Objective**: Implement intelligent model selection based on content type and capabilities

- [x] Create `src/llm/model_router.py` file
- [x] Import required modules:
  - [x] `typing`
  - [x] `enum`
  - [x] `dataclasses`
  - [x] Local `client` and `logger`
- [x] Define model capabilities mapping:
  - [x] Create `ModelCapability` enum (coding, creative_writing, structured_output, etc.)
  - [x] Create `MODEL_CAPABILITIES` dictionary mapping models to capabilities
  - [x] Add Qwen2.5 capabilities: coding, analysis, structured_output
  - [x] Add Llama3.1 capabilities: creative_writing, few_shot_learning, reasoning
  - [x] Add Gemma2 capabilities: role_playing, json_output, structured_tasks
- [x] Implement `ModelRouter` class:
  - [x] Add `__init__` method with model capabilities
  - [x] Add `get_best_model(content_type, requirements)` method
  - [x] Add `is_model_suitable(model, requirements)` method
  - [x] Add fallback logic for unavailable models
- [x] Create performance tracking:
  - [x] Add `ModelPerformance` dataclass (response_time, success_rate, quality_score)
  - [x] Add `track_performance(model, metrics)` method
  - [x] Add `get_performance_stats(model)` method
  - [x] Add performance-based model selection
- [x] Implement content type detection:
  - [x] Add `detect_content_type(prompt)` method
  - [x] Add keyword-based classification
  - [x] Add prompt pattern recognition
- [x] Create test script for model routing:
  - [x] Test routing for different content types
  - [x] Test fallback mechanisms
  - [x] Test performance tracking
- [x] Verify routing logic works correctly

#### Task 2: Real-time Streaming
**Objective**: Implement streaming handlers for real-time content generation

- [x] Create `src/llm/streaming.py` file
- [x] Import required modules:
  - [x] `asyncio`
  - [x] `typing`
  - [x] `streamlit as st`
  - [x] Local `client` and `logger`
- [x] Implement `StreamHandler` class:
  - [x] Add `__init__` method with client reference
  - [x] Add `stream_content(model, messages)` async method
  - [x] Add `stream_to_streamlit(stream)` method
  - [x] Add error handling for stream interruptions
- [x] Create Streamlit integration:
  - [x] Add `create_streamlit_generator(stream)` function
  - [x] Add compatibility with `st.write_stream()`
  - [x] Add typewriter effect configuration
  - [x] Add stream cancellation support
- [x] Implement parallel streaming:
  - [x] Add `stream_multiple_variations(prompts, models)` async method
  - [x] Add concurrent stream management
  - [x] Add resource limiting (max concurrent streams)
  - [x] Add stream synchronization utilities
- [x] Add streaming optimizations:
  - [x] Add chunk buffering for smooth display
  - [x] Add adaptive delay based on content length
  - [x] Add stream quality monitoring
  - [x] Add bandwidth-aware streaming
- [x] Create streaming test utilities:
  - [x] Add mock stream generator for testing
  - [x] Add stream performance measurement
  - [x] Add stream reliability testing
- [x] Test streaming functionality:
  - [x] Test single stream with Streamlit
  - [x] Test parallel streaming
  - [x] Test error recovery
  - [x] Test stream cancellation

#### Task 3: Prompt Template System
**Objective**: Create comprehensive prompt template management and versioning

- [x] Create `src/data/templates/` directory structure:
  - [x] Create `base/` subdirectory for base templates
  - [x] Create `content_types/` subdirectory for specialized templates
  - [x] Create `few_shot/` subdirectory for example templates
- [x] Create `src/utils/templates.py` file
- [x] Import required modules:
  - [x] `json`
  - [x] `pathlib`
  - [x] `typing`
  - [x] `jinja2`
  - [x] Local `config` and `logger`
- [x] Define template structure:
  - [x] Create `PromptTemplate` dataclass (name, content, variables, metadata)
  - [x] Create `FewShotExample` dataclass (input, output, context)
  - [x] Create template validation schema
- [x] Implement `TemplateManager` class:
  - [x] Add `__init__` method with template directory
  - [x] Add `load_template(name)` method
  - [x] Add `save_template(template)` method
  - [x] Add `list_templates(category=None)` method
  - [x] Add `delete_template(name)` method
- [x] Create template rendering:
  - [x] Add `render_template(template, variables)` method
  - [x] Add Jinja2 integration for variable substitution
  - [x] Add template inheritance support
  - [x] Add macro and filter support
- [x] Implement few-shot integration:
  - [x] Add `add_few_shot_examples(template, examples)` method
  - [x] Add `format_few_shot_prompt(template, examples, query)` method
  - [x] Add example selection based on similarity
  - [x] Add dynamic example count adjustment
- [x] Create template versioning:
  - [x] Add version metadata to templates
  - [x] Add `create_template_version(template)` method
  - [x] Add `get_template_history(name)` method
  - [x] Add template rollback functionality
- [x] Create default templates:
  - [x] Create base content generation template
  - [x] Create A/B testing variation template
  - [x] Create analysis and comparison template
  - [x] Create structured output template
- [x] Test template system:
  - [x] Test template loading and saving
  - [x] Test variable substitution
  - [x] Test few-shot integration
  - [x] Test versioning functionality

#### Task 4: Error Handling & Reliability
**Objective**: Implement comprehensive error handling and reliability patterns

- [x] Create `src/utils/reliability.py` file
- [x] Import required modules:
  - [x] `asyncio`
  - [x] `time`
  - [x] `random`
  - [x] `functools`
  - [x] `typing`
  - [x] Local `logger`
- [x] Implement retry logic:
  - [x] Create `@retry_with_backoff` decorator
  - [x] Add exponential backoff calculation
  - [x] Add jitter to prevent thundering herd
  - [x] Add maximum retry attempts configuration
  - [x] Add retry condition customization
- [x] Implement circuit breaker pattern:
  - [x] Create `CircuitBreaker` class
  - [x] Add failure threshold configuration
  - [x] Add timeout and recovery logic
  - [x] Add circuit state monitoring (closed, open, half-open)
  - [x] Add circuit breaker metrics
- [x] Create error classification:
  - [x] Define `ErrorType` enum (network, model, validation, system)
  - [x] Create `classify_error(exception)` function
  - [x] Add error severity levels
  - [x] Add error recovery strategies
- [x] Implement graceful degradation:
  - [x] Add `fallback_model_selection()` function
  - [x] Add cached response serving
  - [x] Add simplified functionality modes
  - [x] Add user notification for degraded service
- [x] Create comprehensive logging:
  - [x] Add structured error logging
  - [x] Add performance metrics logging
  - [x] Add user action logging
  - [x] Add system health monitoring
- [x] Implement health checks:
  - [x] Add `check_ollama_health()` function
  - [x] Add `check_database_health()` function
  - [x] Add `check_system_resources()` function
  - [x] Add automated health monitoring
- [x] Create error recovery mechanisms:
  - [x] Add automatic model reloading
  - [x] Add database connection recovery
  - [x] Add stream reconnection logic
  - [x] Add state recovery after failures
- [x] Test reliability features:
  - [x] Test retry logic with simulated failures
  - [x] Test circuit breaker functionality
  - [x] Test graceful degradation
  - [x] Test error recovery mechanisms

**Acceptance Criteria**:
- [x] Smart model routing working for different content types with performance tracking
- [x] Real-time streaming integrated with Streamlit and supporting parallel generation
- [x] Prompt template system functional with versioning and few-shot support
- [x] Error handling robust with retry logic, circuit breakers, and graceful degradation
- [x] All components tested and verified working together

#### Validation Scripts
Minimal combined validator added and passing: `validate_phase1_2.py`.

- How to run:
  - `python validate_phase1_2.py [--quiet|-q] [--phase all|1|2]`
  - Examples:
    - `python validate_phase1_2.py --quiet` (run both phases with reduced log noise)
    - `python validate_phase1_2.py --phase 1` (foundation only)
    - `python validate_phase1_2.py --phase 2` (LLM integration only)
- Exit codes: 0 on success, non-zero on failure.
- Notes: `validate_phase2.py` remains runnable standalone (`python validate_phase2.py`).

### Phase 3: Streamlit UI Development (Days 5-6)
**Objective**: Build comprehensive user interface for content generation and A/B testing

#### Task 1: Main Application Interface
**Objective**: Create main Streamlit application with navigation and configuration

- [ ] Create `src/ui/main_app.py` file
- [ ] Import required modules:
  - [ ] `streamlit as st`
  - [ ] `typing`
  - [ ] Local modules: `config`, `database`, `model_router`, `logger`
- [ ] Implement main application structure:
  - [ ] Add page configuration with title and icon
  - [ ] Create sidebar navigation menu
  - [ ] Add page routing logic
  - [ ] Add error boundary for graceful error handling
- [ ] Create navigation system:
  - [ ] Add "Content Generation" page option
  - [ ] Add "Experiment Management" page option
  - [ ] Add "Analytics Dashboard" page option
  - [ ] Add "Settings" page option
  - [ ] Add active page highlighting
- [ ] Implement session state initialization:
  - [ ] Create unique session ID generation
  - [ ] Initialize session state variables
  - [ ] Add session state persistence
  - [ ] Add session cleanup on timeout
- [ ] Create model selection interface:
  - [ ] Add model dropdown with available models
  - [ ] Add model status indicators (loaded/available/downloading)
  - [ ] Add model capability display
  - [ ] Add model performance metrics display
- [ ] Add global configuration UI:
  - [ ] Add temperature slider for model creativity
  - [ ] Add max tokens configuration
  - [ ] Add streaming speed control
  - [ ] Add debug mode toggle
- [ ] Implement status monitoring:
  - [ ] Add Ollama connection status indicator
  - [ ] Add database connection status
  - [ ] Add system resource monitoring
  - [ ] Add real-time health checks
- [ ] Create responsive layout:
  - [ ] Add mobile-friendly design
  - [ ] Add proper spacing and margins
  - [ ] Add loading states and spinners
  - [ ] Add consistent styling
- [ ] Test main application:
  - [ ] Test navigation between pages
  - [ ] Test session state persistence
  - [ ] Test model selection functionality
  - [ ] Test responsive design

#### Task 2: Content Generation UI
**Objective**: Build interface for content generation with real-time streaming

- [ ] Create `src/ui/content_ui.py` file
- [ ] Import required modules:
  - [ ] `streamlit as st`
  - [ ] `asyncio`
  - [ ] Local modules: `streaming`, `templates`, `model_router`
- [ ] Create content generation interface:
  - [ ] Add prompt input text area with syntax highlighting
  - [ ] Add template selection dropdown
  - [ ] Add content type selection (creative, technical, marketing, etc.)
  - [ ] Add generation parameters (temperature, max_tokens, etc.)
- [ ] Implement template integration:
  - [ ] Add template preview functionality
  - [ ] Add template variable input fields
  - [ ] Add template customization options
  - [ ] Add template saving and loading
- [ ] Create generation controls:
  - [ ] Add "Generate" button with loading state
  - [ ] Add "Stop Generation" button for cancellation
  - [ ] Add "Regenerate" button for variations
  - [ ] Add "Clear" button to reset interface
- [ ] Implement real-time streaming display:
  - [ ] Add streaming output container
  - [ ] Integrate with `st.write_stream()`
  - [ ] Add typewriter effect configuration
  - [ ] Add stream progress indicators
- [ ] Create variation management:
  - [ ] Add "Generate Variation" functionality
  - [ ] Add side-by-side comparison view
  - [ ] Add variation saving and naming
  - [ ] Add variation rating system
- [ ] Add content enhancement features:
  - [ ] Add content length estimation
  - [ ] Add readability scoring
  - [ ] Add keyword density analysis
  - [ ] Add tone detection
- [ ] Implement export functionality:
  - [ ] Add copy to clipboard button
  - [ ] Add download as text file
  - [ ] Add save to database option
  - [ ] Add sharing functionality
- [ ] Create content history:
  - [ ] Add generation history sidebar
  - [ ] Add search and filter options
  - [ ] Add favorite content marking
  - [ ] Add content categorization
- [ ] Test content generation:
  - [ ] Test prompt input and processing
  - [ ] Test real-time streaming
  - [ ] Test variation generation
  - [ ] Test export functionality

#### Task 3: Experiment Management UI
**Objective**: Create interface for A/B test setup and management

- [ ] Create `src/ui/experiment_ui.py` file
- [ ] Import required modules:
  - [ ] `streamlit as st`
  - [ ] `pandas as pd`
  - [ ] Local modules: `database`, `statistics`, `templates`
- [ ] Create experiment creation interface:
  - [ ] Add experiment name and description fields
  - [ ] Add experiment objective selection
  - [ ] Add success metrics configuration
  - [ ] Add experiment duration settings
- [ ] Implement variation setup:
  - [ ] Add variation creation form
  - [ ] Add prompt template selection for each variation
  - [ ] Add model assignment for variations
  - [ ] Add variation preview functionality
- [ ] Create traffic allocation interface:
  - [ ] Add traffic split configuration (50/50, 70/30, etc.)
  - [ ] Add user targeting options
  - [ ] Add randomization settings
  - [ ] Add sample size calculator
- [ ] Add experiment controls:
  - [ ] Add "Start Experiment" button
  - [ ] Add "Pause/Resume" functionality
  - [ ] Add "Stop Experiment" option
  - [ ] Add experiment status indicators
- [ ] Implement experiment monitoring:
  - [ ] Add real-time participant count
  - [ ] Add conversion rate tracking
  - [ ] Add statistical significance monitoring
  - [ ] Add early stopping recommendations
- [ ] Create variation comparison:
  - [ ] Add side-by-side variation display
  - [ ] Add performance metrics comparison
  - [ ] Add statistical test results
  - [ ] Add confidence interval visualization
- [ ] Add experiment history:
  - [ ] Add list of all experiments
  - [ ] Add experiment status filtering
  - [ ] Add experiment search functionality
  - [ ] Add experiment cloning option
- [ ] Implement user assignment logic:
  - [ ] Add session-based assignment
  - [ ] Add consistent user experience
  - [ ] Add assignment tracking
  - [ ] Add assignment override for testing
- [ ] Test experiment management:
  - [ ] Test experiment creation workflow
  - [ ] Test variation setup and preview
  - [ ] Test traffic allocation
  - [ ] Test experiment controls

#### Task 4: Session State Management
**Objective**: Implement robust session state management and user isolation

- [ ] Create `src/utils/session.py` file
- [ ] Import required modules:
  - [ ] `streamlit as st`
  - [ ] `uuid`
  - [ ] `datetime`
  - [ ] `hashlib`
  - [ ] Local modules: `database`, `logger`
- [ ] Implement session ID generation:
  - [ ] Create unique session ID using UUID4
  - [ ] Add browser fingerprinting for consistency
  - [ ] Add session ID validation
  - [ ] Add session ID regeneration logic
- [ ] Create session state initialization:
  - [ ] Add `initialize_session()` function
  - [ ] Set default session state variables
  - [ ] Add session metadata (start_time, user_agent, etc.)
  - [ ] Add session state validation
- [ ] Implement experiment assignment tracking:
  - [ ] Add `assign_to_experiment(session_id, experiment_id)` function
  - [ ] Add consistent assignment logic
  - [ ] Add assignment persistence across page reloads
  - [ ] Add assignment history tracking
- [ ] Create session isolation:
  - [ ] Add unique Streamlit widget keys per session
  - [ ] Add session-specific data storage
  - [ ] Add session-specific cache management
  - [ ] Add cross-session data protection
- [ ] Implement session persistence:
  - [ ] Add session data serialization
  - [ ] Add session state backup and restore
  - [ ] Add session timeout handling
  - [ ] Add session cleanup on expiry
- [ ] Create session monitoring:
  - [ ] Add session activity tracking
  - [ ] Add session duration monitoring
  - [ ] Add session event logging
  - [ ] Add session analytics
- [ ] Add session security:
  - [ ] Add session token validation
  - [ ] Add session hijacking protection
  - [ ] Add session data encryption
  - [ ] Add session audit logging
- [ ] Implement session utilities:
  - [ ] Add `get_session_data(key)` function
  - [ ] Add `set_session_data(key, value)` function
  - [ ] Add `clear_session_data()` function
  - [ ] Add `is_session_valid()` function
- [ ] Test session management:
  - [ ] Test session creation and persistence
  - [ ] Test experiment assignment consistency
  - [ ] Test session isolation between users
  - [ ] Test session cleanup and timeout

**Acceptance Criteria**:
- [ ] Main Streamlit interface functional and intuitive with proper navigation
- [ ] Content generation working with real-time streaming and variation support
- [ ] Experiment creation and management operational with proper controls
- [ ] Session state properly isolated between users with consistent assignment
- [ ] All UI components responsive and user-friendly
- [ ] Error handling graceful with informative user feedback

### Phase 4: A/B Testing Engine (Days 7-8)
**Objective**: Implement complete A/B testing workflow and analytics

#### Task 1: A/B Testing Logic
**Objective**: Implement core A/B testing algorithms and experiment lifecycle

- [ ] Create `src/utils/ab_testing.py` file
- [ ] Import required modules:
  - [ ] `random`
  - [ ] `hashlib`
  - [ ] `datetime`
  - [ ] `typing`
  - [ ] Local modules: `database`, `session`, `logger`
- [ ] Implement user assignment algorithms:
  - [ ] Create `hash_based_assignment(session_id, experiment_id)` function
  - [ ] Add consistent assignment using hash of session_id + experiment_id
  - [ ] Add traffic allocation percentage support
  - [ ] Add assignment validation and logging
- [ ] Create experiment lifecycle management:
  - [ ] Define experiment states: draft, active, paused, completed, archived
  - [ ] Add `start_experiment(experiment_id)` function
  - [ ] Add `pause_experiment(experiment_id)` function
  - [ ] Add `stop_experiment(experiment_id)` function
  - [ ] Add state transition validation
- [ ] Implement assignment tracking:
  - [ ] Add `assign_user_to_variation(session_id, experiment_id)` function
  - [ ] Add assignment persistence in database
  - [ ] Add assignment history tracking
  - [ ] Add assignment override functionality for testing
- [ ] Create event tracking system:
  - [ ] Add `track_event(session_id, experiment_id, event_type, event_data)` function
  - [ ] Define standard event types: view, click, conversion, engagement
  - [ ] Add event validation and sanitization
  - [ ] Add batch event processing for performance
- [ ] Implement experiment validation:
  - [ ] Add minimum sample size validation
  - [ ] Add experiment duration validation
  - [ ] Add variation configuration validation
  - [ ] Add statistical power calculation
- [ ] Create assignment utilities:
  - [ ] Add `get_user_assignment(session_id, experiment_id)` function
  - [ ] Add `is_user_in_experiment(session_id, experiment_id)` function
  - [ ] Add `get_variation_for_user(session_id, experiment_id)` function
  - [ ] Add assignment caching for performance
- [ ] Test A/B testing logic:
  - [ ] Test assignment consistency across sessions
  - [ ] Test traffic allocation percentages
  - [ ] Test experiment lifecycle transitions
  - [ ] Test event tracking accuracy

#### Task 2: Statistical Analysis
**Objective**: Implement statistical significance calculations and metrics

- [ ] Create `src/utils/statistics.py` file
- [ ] Import required modules:
  - [ ] `scipy.stats`
  - [ ] `numpy as np`
  - [ ] `pandas as pd`
  - [ ] `math`
  - [ ] Local modules: `database`, `logger`
- [ ] Implement basic statistical functions:
  - [ ] Add `calculate_conversion_rate(conversions, total_users)` function
  - [ ] Add `calculate_confidence_interval(rate, sample_size, confidence=0.95)` function
  - [ ] Add `calculate_standard_error(rate, sample_size)` function
  - [ ] Add `calculate_z_score(rate1, rate2, se1, se2)` function
- [ ] Create hypothesis testing:
  - [ ] Add `two_proportion_z_test(control_data, treatment_data)` function
  - [ ] Add `calculate_p_value(z_score)` function
  - [ ] Add `is_statistically_significant(p_value, alpha=0.05)` function
  - [ ] Add `calculate_effect_size(control_rate, treatment_rate)` function
- [ ] Implement advanced metrics:
  - [ ] Add `calculate_lift(control_rate, treatment_rate)` function
  - [ ] Add `calculate_relative_improvement(control_rate, treatment_rate)` function
  - [ ] Add `calculate_sample_size_needed(baseline_rate, mde, power=0.8)` function
  - [ ] Add `calculate_test_duration(daily_users, sample_size_needed)` function
- [ ] Create statistical monitoring:
  - [ ] Add `check_early_stopping_criteria(experiment_data)` function
  - [ ] Add `calculate_sequential_p_value(data_stream)` function
  - [ ] Add `monitor_experiment_health(experiment_id)` function
  - [ ] Add `detect_statistical_anomalies(experiment_data)` function
- [ ] Implement Bayesian analysis:
  - [ ] Add `bayesian_ab_test(control_data, treatment_data)` function
  - [ ] Add `calculate_probability_of_superiority(control_data, treatment_data)` function
  - [ ] Add `calculate_expected_loss(control_data, treatment_data)` function
  - [ ] Add `bayesian_credible_interval(posterior_samples)` function
- [ ] Create reporting utilities:
  - [ ] Add `generate_experiment_report(experiment_id)` function
  - [ ] Add `calculate_all_metrics(experiment_data)` function
  - [ ] Add `format_statistical_results(results)` function
  - [ ] Add `create_statistical_summary(experiment_id)` function
- [ ] Test statistical functions:
  - [ ] Test with known datasets and expected results
  - [ ] Test edge cases (small samples, zero conversions)
  - [ ] Test statistical significance detection
  - [ ] Test Bayesian analysis accuracy

#### Task 3: Analytics Dashboard
**Objective**: Build comprehensive analytics interface with real-time monitoring

- [ ] Create `src/ui/analytics_ui.py` file
- [ ] Import required modules:
  - [ ] `streamlit as st`
  - [ ] `plotly.express as px`
  - [ ] `plotly.graph_objects as go`
  - [ ] `pandas as pd`
  - [ ] Local modules: `database`, `statistics`, `ab_testing`
- [ ] Create dashboard layout:
  - [ ] Add experiment selection dropdown
  - [ ] Add date range selector
  - [ ] Add real-time refresh toggle
  - [ ] Add dashboard sections: overview, detailed metrics, visualizations
- [ ] Implement experiment overview:
  - [ ] Add experiment status card
  - [ ] Add participant count metrics
  - [ ] Add conversion rate summary
  - [ ] Add statistical significance indicator
- [ ] Create key metrics display:
  - [ ] Add conversion rate comparison chart
  - [ ] Add confidence interval visualization
  - [ ] Add statistical significance timeline
  - [ ] Add lift and improvement metrics
- [ ] Build detailed analytics:
  - [ ] Add funnel analysis visualization
  - [ ] Add cohort analysis charts
  - [ ] Add time-series performance graphs
  - [ ] Add segment-based analysis
- [ ] Implement real-time monitoring:
  - [ ] Add live participant counter
  - [ ] Add real-time conversion tracking
  - [ ] Add statistical significance monitoring
  - [ ] Add alert system for significant changes
- [ ] Create comparison tools:
  - [ ] Add side-by-side variation comparison
  - [ ] Add performance trend analysis
  - [ ] Add statistical test results display
  - [ ] Add recommendation engine
- [ ] Add interactive features:
  - [ ] Add drill-down capabilities
  - [ ] Add filter and segment options
  - [ ] Add custom date range selection
  - [ ] Add metric customization
- [ ] Implement data visualization:
  - [ ] Add conversion funnel charts
  - [ ] Add distribution plots
  - [ ] Add heatmaps for user behavior
  - [ ] Add statistical confidence visualizations
- [ ] Test analytics dashboard:
  - [ ] Test with sample experiment data
  - [ ] Test real-time updates
  - [ ] Test interactive features
  - [ ] Test visualization accuracy

#### Task 4: Export Functionality
**Objective**: Implement comprehensive data export and reporting features

- [ ] Create `src/utils/export.py` file
- [ ] Import required modules:
  - [ ] `pandas as pd`
  - [ ] `json`
  - [ ] `csv`
  - [ ] `io`
  - [ ] `datetime`
  - [ ] Local modules: `database`, `statistics`
- [ ] Implement CSV export:
  - [ ] Add `export_experiment_to_csv(experiment_id)` function
  - [ ] Add participant data export
  - [ ] Add event data export
  - [ ] Add statistical results export
- [ ] Create JSON export:
  - [ ] Add `export_experiment_to_json(experiment_id)` function
  - [ ] Add structured data export
  - [ ] Add metadata inclusion
  - [ ] Add nested data handling
- [ ] Implement data filtering:
  - [ ] Add date range filtering
  - [ ] Add variation filtering
  - [ ] Add event type filtering
  - [ ] Add custom field selection
- [ ] Create data aggregation:
  - [ ] Add daily/weekly/monthly aggregation
  - [ ] Add variation-level aggregation
  - [ ] Add metric-specific aggregation
  - [ ] Add custom aggregation functions
- [ ] Add automated reporting:
  - [ ] Create `generate_experiment_report(experiment_id)` function
  - [ ] Add executive summary generation
  - [ ] Add detailed analysis report
  - [ ] Add recommendation generation
- [ ] Implement export scheduling:
  - [ ] Add scheduled export functionality
  - [ ] Add email report delivery
  - [ ] Add export format customization
  - [ ] Add export history tracking
- [ ] Create export utilities:
  - [ ] Add `prepare_export_data(experiment_id, filters)` function
  - [ ] Add data validation before export
  - [ ] Add export progress tracking
  - [ ] Add export error handling
- [ ] Test export functionality:
  - [ ] Test CSV export accuracy
  - [ ] Test JSON export structure
  - [ ] Test data filtering
  - [ ] Test automated reporting

**Acceptance Criteria**:
- [ ] A/B testing workflow complete and functional with proper assignment algorithms
- [ ] Statistical significance calculations accurate with both frequentist and Bayesian methods
- [ ] Analytics dashboard displaying meaningful metrics with real-time updates
- [ ] Export functionality working for CSV and JSON formats with filtering options
- [ ] All components integrated and tested with sample data
- [ ] Performance optimized for real-time analytics

### Phase 5: Docker Integration & Optimization (Days 9-10)
**Objective**: Containerize application and optimize performance

#### Task 1: Docker Configuration
**Objective**: Create containerized deployment with Ollama service integration

- [ ] Create `Dockerfile` in project root
- [ ] Import base image and dependencies:
  - [ ] Use `python:3.11-slim` as base image
  - [ ] Add system dependencies for compilation
  - [ ] Add Python package installation
  - [ ] Add application code copying
- [ ] Configure application container:
  - [ ] Set working directory to `/app`
  - [ ] Copy requirements.txt and install dependencies
  - [ ] Copy application source code
  - [ ] Set environment variables for production
  - [ ] Expose port 8501 for Streamlit
  - [ ] Add health check endpoint
- [ ] Create `docker-compose.yml` file
- [ ] Configure Ollama service:
  - [ ] Use `ollama/ollama:latest` image
  - [ ] Add volume for model storage
  - [ ] Configure restart policy
  - [ ] Set environment variables for performance
- [ ] Configure application service:
  - [ ] Build from local Dockerfile
  - [ ] Add dependency on Ollama service
  - [ ] Mount source code for development
  - [ ] Set environment variables
- [ ] Add GPU support configuration:
  - [ ] Configure nvidia runtime for Ollama
  - [ ] Add GPU device reservations
  - [ ] Set GPU capabilities
  - [ ] Add fallback for CPU-only systems
- [ ] Create development override:
  - [ ] Create `docker-compose.override.yml`
  - [ ] Add volume mounts for hot reloading
  - [ ] Add debug environment variables
  - [ ] Add port mapping for development
- [ ] Test Docker configuration:
  - [ ] Test container builds successfully
  - [ ] Test services start and communicate
  - [ ] Test GPU acceleration (if available)
  - [ ] Test volume persistence

#### Task 2: Performance Optimization
**Objective**: Implement performance optimizations for production deployment

- [ ] Create `src/utils/performance.py` file
- [ ] Import required modules:
  - [ ] `asyncio`
  - [ ] `functools`
  - [ ] `time`
  - [ ] `cachetools`
  - [ ] Local modules: `config`, `logger`
- [ ] Implement async patterns:
  - [ ] Create `AsyncContentGenerator` class
  - [ ] Add `generate_multiple_async(prompts, models)` method
  - [ ] Add async queue management for requests
  - [ ] Add concurrent request limiting
- [ ] Add caching system:
  - [ ] Create `ModelCache` class with LRU eviction
  - [ ] Add `cache_model_response(key, response)` method
  - [ ] Add `get_cached_response(key)` method
  - [ ] Add cache invalidation strategies
- [ ] Optimize database operations:
  - [ ] Add database connection pooling
  - [ ] Create indexes on frequently queried columns
  - [ ] Add batch insert operations
  - [ ] Add prepared statement caching
- [ ] Implement response caching:
  - [ ] Add Redis integration for distributed caching
  - [ ] Create cache key generation strategies
  - [ ] Add cache warming for popular content
  - [ ] Add cache analytics and monitoring
- [ ] Add memory optimization:
  - [ ] Implement streaming response processing
  - [ ] Add garbage collection optimization
  - [ ] Add memory usage monitoring
  - [ ] Add memory leak detection
- [ ] Create performance monitoring:
  - [ ] Add response time tracking
  - [ ] Add throughput monitoring
  - [ ] Add resource usage metrics
  - [ ] Add performance alerting
- [ ] Test performance optimizations:
  - [ ] Benchmark before and after optimizations
  - [ ] Test concurrent request handling
  - [ ] Test cache hit rates
  - [ ] Verify <2s response time target

#### Task 3: Environment Profiles
**Objective**: Create flexible deployment configurations for different environments

- [ ] Create `docker/` directory structure:
  - [ ] Create `docker/development/` subdirectory
  - [ ] Create `docker/production/` subdirectory
  - [ ] Create `docker/testing/` subdirectory
- [ ] Create CPU profile configuration:
  - [ ] Create `docker-compose.cpu.yml`
  - [ ] Remove GPU-specific configurations
  - [ ] Optimize for CPU-only deployment
  - [ ] Add CPU resource limits
- [ ] Create GPU profile configuration:
  - [ ] Create `docker-compose.gpu.yml`
  - [ ] Add nvidia runtime configuration
  - [ ] Configure GPU device access
  - [ ] Add GPU memory limits
- [ ] Implement development configuration:
  - [ ] Create `docker-compose.dev.yml`
  - [ ] Add volume mounts for live reloading
  - [ ] Add debug environment variables
  - [ ] Add development tool containers
- [ ] Create production configuration:
  - [ ] Create `docker-compose.prod.yml`
  - [ ] Add production environment variables
  - [ ] Configure logging and monitoring
  - [ ] Add security hardening
- [ ] Add health checks and monitoring:
  - [ ] Create health check endpoints
  - [ ] Add container health monitoring
  - [ ] Add service dependency checks
  - [ ] Add automated restart policies
- [ ] Create deployment scripts:
  - [ ] Create `scripts/deploy-dev.sh`
  - [ ] Create `scripts/deploy-prod.sh`
  - [ ] Add environment validation
  - [ ] Add deployment rollback capabilities
- [ ] Test environment profiles:
  - [ ] Test CPU-only deployment
  - [ ] Test GPU-enabled deployment
  - [ ] Test development environment
  - [ ] Test production configuration

#### Task 4: Documentation & Testing
**Objective**: Create comprehensive documentation and testing suite

- [ ] Create comprehensive `README.md`:
  - [ ] Add project overview and features
  - [ ] Add installation instructions
  - [ ] Add usage examples and screenshots
  - [ ] Add configuration options
  - [ ] Add troubleshooting guide
- [ ] Create `DEPLOYMENT.md`:
  - [ ] Add Docker deployment instructions
  - [ ] Add environment configuration guide
  - [ ] Add scaling and performance tuning
  - [ ] Add monitoring and maintenance
- [ ] Create API documentation:
  - [ ] Document all public functions and classes
  - [ ] Add code examples for each module
  - [ ] Create API reference documentation
  - [ ] Add integration examples
- [ ] Create `tests/` directory structure:
  - [ ] Create `tests/unit/` for unit tests
  - [ ] Create `tests/integration/` for integration tests
  - [ ] Create `tests/performance/` for performance tests
- [ ] Implement unit tests:
  - [ ] Create `test_database.py` for database operations
  - [ ] Create `test_ollama_client.py` for LLM integration
  - [ ] Create `test_statistics.py` for statistical functions
  - [ ] Create `test_ab_testing.py` for A/B testing logic
- [ ] Create integration tests:
  - [ ] Create `test_content_generation.py` for end-to-end content flow
  - [ ] Create `test_experiment_workflow.py` for A/B testing workflow
  - [ ] Create `test_analytics_pipeline.py` for analytics functionality
- [ ] Add performance tests:
  - [ ] Create `test_response_time.py` for response time validation
  - [ ] Create `test_concurrent_users.py` for load testing
  - [ ] Create `test_memory_usage.py` for memory optimization
- [ ] Create testing utilities:
  - [ ] Add test data generators
  - [ ] Add mock services for testing
  - [ ] Add test database setup/teardown
  - [ ] Add performance benchmarking tools
- [ ] Add continuous integration:
  - [ ] Create `.github/workflows/test.yml`
  - [ ] Add automated testing on pull requests
  - [ ] Add code coverage reporting
  - [ ] Add performance regression testing
- [ ] Test documentation accuracy:
  - [ ] Verify all installation steps work
  - [ ] Test all code examples
  - [ ] Validate configuration instructions
  - [ ] Check troubleshooting guides

**Acceptance Criteria**:
- [ ] Docker containers building and running successfully with both CPU and GPU profiles
- [ ] Performance targets met (<2s response time) with optimization features
- [ ] Environment profiles working for development, testing, and production
- [ ] Documentation complete and accurate with working examples
- [ ] Test suite comprehensive with >80% code coverage
- [ ] All components integrated and production-ready

## Technical Implementation Details

### Smart Model Routing Strategy
```python
# Model capabilities mapping
MODEL_CAPABILITIES = {
    'qwen2.5': ['coding', 'analysis', 'structured_output'],
    'llama3.1': ['creative_writing', 'few_shot_learning', 'reasoning'],
    'gemma2': ['role_playing', 'json_output', 'structured_tasks']
}

def route_model(content_type: str, task_requirements: list) -> str:
    """Route to optimal model based on content type and requirements"""
    # Implementation logic for intelligent model selection
```

### Streaming Integration Pattern
```python
async def generate_content_stream(prompt: str, model: str):
    """Generate content with real-time streaming"""
    stream = await ollama_client.chat(
        model=model,
        messages=[{'role': 'user', 'content': prompt}],
        stream=True
    )
    
    async for chunk in stream:
        yield chunk['message']['content']
```

### A/B Testing Statistical Functions
```python
def calculate_statistical_significance(control_data, treatment_data):
    """Calculate p-value and confidence intervals for A/B test"""
    # Implementation using scipy.stats
    # Return p_value, confidence_interval, effect_size
```

## Success Criteria & Validation

### Functional Requirements
- [ ] Users can generate and compare at least two content variations
- [ ] Real-time streaming works with <2s initial latency
- [ ] Experiments, variations, assignments, and events persist in SQLite
- [ ] Statistical significance calculations are accurate
- [ ] Analytics dashboard displays engagement metrics clearly
- [ ] App runs reproducibly via Docker Compose

### Performance Requirements
- [ ] Content generation completes within 2 seconds
- [ ] Concurrent model loading limited to 2 (OLLAMA_MAX_LOADED_MODELS=2)
- [ ] Parallel processing supports 2 simultaneous requests (OLLAMA_NUM_PARALLEL=2)
- [ ] Database operations complete within 100ms
- [ ] UI remains responsive during content generation

### Quality Requirements
- [ ] Error handling graceful with meaningful user feedback
- [ ] Session isolation prevents cross-user data leakage
- [ ] Export functionality produces valid CSV/JSON files
- [ ] Docker containers start reliably across different environments
- [ ] Code follows PEP 8 style guidelines with comprehensive documentation

## Risk Mitigation

### Technical Risks
1. **Ollama Model Availability**: Implement automatic model pulling and fallback strategies
2. **Performance Bottlenecks**: Use async patterns and implement caching
3. **Session State Conflicts**: Implement unique session keys and proper isolation
4. **Database Corruption**: Add backup strategies and data validation

### Operational Risks
1. **GPU Resource Limits**: Provide CPU fallback and resource monitoring
2. **Docker Environment Issues**: Include comprehensive setup documentation
3. **Model Storage Space**: Implement intelligent model management and cleanup
4. **Network Dependencies**: Add offline mode and local model caching

## Next Steps After Implementation

1. **Advanced Features**
   - Multi-variate testing support
   - Advanced statistical methods (Bayesian analysis)
   - Integration with external analytics platforms
   - Automated content optimization recommendations

2. **Scalability Improvements**
   - PostgreSQL migration for larger datasets
   - Redis caching for improved performance
   - Kubernetes deployment configurations
   - Load balancing for multiple instances

3. **User Experience Enhancements**
   - Advanced prompt engineering tools
   - Content template marketplace
   - Collaborative experiment management
   - Real-time collaboration features

---

**Plan Generated**: 2025-09-01  
**Estimated Timeline**: 10 days  
**Review Status**: Pending user approval
