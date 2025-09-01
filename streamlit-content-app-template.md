# Project Prompt Template
<!-- 
  This is your project brief template. Copy this file and fill it out to define WHAT you want to build.
  The AI will use this to create a comprehensive step-by-step implementation plan.
-->

## 1. High-Level Goal
<!-- 
  **Your Goal:** In one or two sentences, describe the main objective of the project.
  **Example:** "I want to build a web app that converts currency using a public API."
-->

Build a Streamlit-based Content A/B Testing Engine powered by local Ollama models that generates content variations, streams responses in real time, and manages experiments and analytics via SQLite.

## 2. Core Features & Requirements
<!-- 
  **Your Goal:** List the essential features as a bulleted list. Be specific and detailed.
  **Example:**
  - Must have a dropdown to select the 'from' and 'to' currencies
  - Must have an input box for the amount
  - Must display the converted amount clearly
  - Must show the last updated time for the exchange rate
-->

- Streamlit UI with real-time LLM streaming (ollama.chat stream + st.write_stream) for immediate feedback
- Local Ollama integration with model discovery/selection and automatic pulling of missing models
- Smart model routing (e.g., Qwen2.5 for coding/analysis, Llama3.1 for few-shot creative, Gemma2 for structured JSON output)
- Session state management for experiments and variants (unique session keys, message history isolation)
- Prompt templates and few-shot examples for consistent style and controlled outputs
- A/B testing workflow: define experiments/variations, assign users, log events, compute metrics
- SQLite-backed storage for experiments, variations, user_assignments, and events (JSON fields allowed)
- Export functionality for results and content (CSV/JSON)
- Modular project structure: src/llm/ (Ollama integration), src/ui/ (Streamlit components), src/utils/ (config/helpers)
- Docker/dev workflow (docker-compose) for reproducible local development; GPU-enabled optional

## 3. Technology Stack
<!-- 
  **Your Goal:** List the programming languages, libraries, and frameworks you want to use.
  **Example:**
  - Language: JavaScript
  - Framework: React
  - Libraries: axios, Material-UI
  - Database: PostgreSQL
-->

- Language: Python 3.11+
- Framework: Streamlit
- Libraries: ollama (Python), sqlite3/SQLAlchemy, pandas, plotly/matplotlib, asyncio, pydantic (optional), Hydra (config)
- Database: SQLite (local, file-based)

## 4. Code Examples
<!-- 
  **Your Goal:** (Optional but powerful) If you have specific code patterns or styles, 
  create files in the `examples/` folder and reference them here.
  **Example:** "See `examples/my-api-handler.js` for how I want API calls to be structured."
-->

Reference proven integration patterns from rainchen/ollama-streamlit-client for streaming and ricardobalk/streamlit-ollama for Docker setup (to be added in examples/ folder alongside example prompts, streaming patterns, and DB schema snippets).

## 5. Documentation & References
<!-- 
  **Your Goal:** Provide links to official documentation for any libraries or APIs needed.
  This helps ensure current and correct implementation methods.
  **Example:** 
  - [React Docs](https://react.dev/)
  - [Currency API Docs](https://exchangerate-api.com/docs)
-->

- Streamlit Docs: https://docs.streamlit.io/
- Ollama Python Library: https://github.com/ollama/ollama-python
- SQLite Documentation: https://www.sqlite.org/docs.html
- GrowthBook Docs (A/B testing concepts): https://docs.growthbook.io/
- Ayrshare Social Media API (optional analytics/posting): https://www.ayrshare.com/docs/
- Hydra (config management): https://hydra.cc/docs/intro/
- Docker Compose Docs: https://docs.docker.com/compose/
- rainchen/ollama-streamlit-client: https://github.com/rainchen/ollama-streamlit-client (proven streaming patterns)
- ricardobalk/streamlit-ollama: https://github.com/ricardobalk/streamlit-ollama (Docker integration)

## 6. Other Considerations & Gotchas
<!-- 
  **Your Goal:** List anything else important. Tricky parts? Specific constraints? Performance requirements?
  **Example:** "The API has a rate limit of 10 requests per minute, so add error handling for that."
-->

- Performance: OLLAMA_MAX_LOADED_MODELS=2, OLLAMA_NUM_PARALLEL=2 for gaming laptop; target <2s response time for content generation; use async for parallel variant generation
- Reliability: implement retries with exponential backoff and circuit breakers for model calls and network issues; auto-pull models on 404
- Storage: models consume several GB; plan disk usage and backup strategy for generated content and databases
- Session isolation: ensure unique Streamlit keys per variant to avoid cross-talk in state
- Privacy: keep content local; avoid unintended external network calls unless explicitly configured
- Docker: GPU/runtime differences between dev environments; provide compose profiles for CPU/GPU
- External APIs (optional): respect social media API rate limits and auth flows if integrated later

## 7. Success Criteria
<!-- 
  **Your Goal:** Define what "done" looks like. How will you know the project is successful?
  **Example:** 
  - User can convert between any two supported currencies
  - Conversion happens in under 2 seconds
  - Error messages are clear and helpful
-->

- Users can generate and compare at least two content variations with real-time streaming in <2s initial latency
- Experiments, variations, assignments, and events persist correctly in SQLite and can be exported to CSV/JSON
- Statistical significance calculation works correctly for A/B test results
- Analytics dashboard displays engagement metrics and conversion rates clearly
- App runs via Docker Compose reproducibly

## 8. ML Project Flag (manual)
<!-- 
  Set this flag explicitly to control ML workflow routing. 
  true  -> ML workflows (e.g., TRIPOD+AI pipeline)
  false -> Standard software workflows
  Example values: true | false
-->

is_ml_project: false
