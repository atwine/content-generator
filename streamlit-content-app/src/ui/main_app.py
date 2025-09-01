"""
Minimal Streamlit UI skeleton for Phase 3 Task 1.
- Provides basic page shell, sidebar navigation, session initialization,
  and system health indicators.
- Uses existing utilities from `utils` with minimal imports.
- Avoids modifying other modules; this file can be deleted to roll back.
"""

import sys
import asyncio
from pathlib import Path
from uuid import uuid4
from typing import Dict, Any
from datetime import datetime

import streamlit as st

# Ensure 'src' directory is importable when running `streamlit run src/ui/main_app.py`
# Add parent directory of this file (which is `src`) to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# Local imports (validated in previous phases)
from utils.config import config
from utils.database import DatabaseManager  # used for minimal persistence
from utils.reliability import health_checker
from utils.logger import get_logger
from llm.client import OllamaClient

logger = get_logger(__name__)


def _init_session() -> None:
    """Initialize Streamlit session state with a unique session ID.
    Minimal and isolated to avoid side effects.
    """
    if "session_id" not in st.session_state:
        st.session_state.session_id = f"ui_{uuid4().hex[:8]}"
        logger.info(f"Initialized session_id={st.session_state.session_id}")


def _render_sidebar() -> str:
    """Render sidebar navigation and return selected page label."""
    st.sidebar.title("Navigation")
    page = st.sidebar.radio(
        "Go to",
        [
            "Content Generation",
            "Experiment Management",
            "Analytics",
            "Settings",
        ],
        key="nav_page",
    )

    with st.sidebar.expander("Status", expanded=True):
        st.write(f"DB: {config.get_database_url()}")
        st.write(f"Ollama: {config.OLLAMA_HOST}")
    return page


essential_services = {
    "ollama": "Ollama server connectivity",
    "database": "SQLite database",
    "system": "System resources",
}


def _render_health_section() -> None:
    """Run and display system health using existing health checker.
    Uses asyncio.run for simplicity; results are read-only.
    """
    st.subheader("System Health")
    try:
        results: Dict[str, Any] = asyncio.run(health_checker.comprehensive_health_check())
        overall = results.get("overall_status", "unknown")
        if overall == "healthy":
            st.success(f"Overall status: {overall}")
        elif overall in ("degraded", "partial"):
            st.warning(f"Overall status: {overall}")
        else:
            st.error(f"Overall status: {overall}")

        services = results.get("services", {})
        for name, desc in essential_services.items():
            status = services.get(name, {"status": "unknown"})
            badge = status.get("status")
            if badge == "healthy":
                st.write(f"• {name}: ✅ healthy — {desc}")
            elif badge in ("warning", "partial", "unavailable"):
                st.write(f"• {name}: ⚠️ {badge} — {desc}")
            elif badge == "error":
                err = status.get("error", "")
                st.write(f"• {name}: ❌ error — {err or desc}")
            else:
                st.write(f"• {name}: ℹ️ {badge} — {desc}")
    except Exception as e:
        st.error(f"Health check error: {e}")
        logger.exception("Health check failed")


def _render_page(page: str) -> None:
    """Render selected page placeholder content. No heavy features yet."""
    if page == "Content Generation":
        _render_content_generation()
    elif page == "Experiment Management":
        st.header("Experiment Management")
        st.info("Placeholder UI. Coming next.")
    elif page == "Analytics":
        st.header("Analytics Dashboard")
        st.info("Placeholder UI. Coming next.")
    else:
        st.header("Settings")
        st.info("Configure global options (placeholder).")


def main() -> None:
    # Basic page configuration
    st.set_page_config(
        page_title="Content A/B Testing Engine",
        page_icon="🧪",
        layout="wide",
    )

    _init_session()

    st.title("Content A/B Testing Engine")
    st.caption(f"Session: {st.session_state.session_id}")

    page = _render_sidebar()

    # Show health on top of each page for early signal
    _render_health_section()

    # Page content (skeleton only)
    _render_page(page)


def _render_content_generation() -> None:
    """Minimal Content Generation page.
    - Avoids architectural changes: uses existing OllamaClient and DatabaseManager.
    - Non-streaming call for stability; we can add streaming later.
    """
    st.header("Content Generation")

    # Input area
    prompt = st.text_area("Enter prompt", height=150, placeholder="Write a short product description for a new eco-friendly water bottle...")

    # Discover available models via OllamaClient; fall back gracefully on errors
    model_names = []
    model_error = None
    try:
        oc = OllamaClient()
        models = oc.list_models()
        # Some Ollama client versions may return typed objects instead of dicts.
        # Collect names defensively to avoid KeyError or empty lists.
        names = []
        for m in models:
            # Accept dicts (name/model), strings, or typed objects
            if isinstance(m, dict):
                name = m.get('name') or m.get('model')
            elif isinstance(m, str):
                name = m
            else:
                name = getattr(m, 'name', None) or getattr(m, 'model', None)
            if name:
                names.append(name)
        model_names = names
    except Exception as e:
        # Keep UI functional even if Ollama is temporarily unavailable
        model_error = str(e)
        oc = None

    if model_names:
        model = st.selectbox("Model", options=model_names, index=0)
    else:
        st.warning("Could not list models from Ollama. Enter a model name manually.")
        model = st.text_input("Model", value="qwen3:8b", help="Ensure this model exists locally or is pullable.")
        if model_error:
            with st.expander("Details", expanded=False):
                st.code(model_error)

    col_gen, col_clear = st.columns([1, 1])
    with col_gen:
        generate = st.button("Generate", type="primary", use_container_width=True)
    with col_clear:
        clear = st.button("Clear", use_container_width=True)

    if clear:
        # Streamlit >=1.27 exposes st.rerun() (experimental_rerun removed).
        # Ref: https://docs.streamlit.io/develop/api-reference/execution-flow/st.rerun
        st.rerun()

    output_container = st.container()

    if generate:
        if not prompt.strip():
            st.error("Please enter a prompt.")
            return

        # Prepare messages for chat completion
        messages = [{"role": "user", "content": prompt.strip()}]

        # Ensure we have a client; re-create if listing failed earlier
        if oc is None:
            try:
                oc = OllamaClient()
            except Exception as e:
                st.error(f"Ollama connection error: {e}")
                return

        # Perform non-streaming generation for minimal moving parts
        with st.spinner("Generating..."):
            try:
                resp = oc.chat(model=model, messages=messages, stream=False)
                # Response may be a dict or a ChatResponse object.
                # Docs show both response['message']['content'] and response.message.content.
                # Ref: https://github.com/ollama/ollama-python (Usage section)
                if isinstance(resp, dict):
                    content = (resp.get("message") or {}).get("content")
                else:
                    # Fallback to attribute access without assuming exact type
                    try:
                        content = getattr(getattr(resp, "message", None), "content", None)
                    except Exception:
                        content = None
                if not content:
                    st.warning("No content received from model.")
                    content = ""

                # Display content
                with output_container:
                    st.subheader("Output")
                    st.markdown(content)

                # Minimal persistence: record experiment and variation
                try:
                    db = DatabaseManager()
                    exp_name = f"ContentGen {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
                    exp_desc = "Auto-created from Content Generation page"
                    exp_cfg = {"model": model}
                    exp_id = db.create_experiment(name=exp_name, description=exp_desc, config_data=exp_cfg)
                    var_payload: Dict[str, Any] = {"input_prompt": prompt.strip(), "output": content}
                    var_id = db.create_variation(experiment_id=exp_id, name="A", content=var_payload, model_used=model)
                    st.success(f"Saved experiment #{exp_id} with variation #{var_id}")
                except Exception as db_e:
                    # Do not fail UI if persistence fails; report and continue
                    st.warning(f"Saved output, but failed to persist experiment: {db_e}")

            except Exception as gen_e:
                st.error(f"Generation error: {gen_e}")
                logger.exception("Generation failed")


if __name__ == "__main__":
    main()
