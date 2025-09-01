"""
Phase 3 Validation Script - Streamlit UI Task 1 (Main Application Interface)

This script performs static checks against src/ui/main_app.py to validate:
- Health section present with spinner
- Settings page contains Temperature, Max tokens, Streaming speed, Debug mode
- Model Info expander present
- Local-only model filtering via get_model_info()
- Default model selection prefers a llama model

It intentionally avoids importing Streamlit to keep it side-effect free.
"""

import sys
from pathlib import Path
import argparse

ROOT = Path(__file__).resolve().parents[1]
MAIN_APP = ROOT / 'src' / 'ui' / 'main_app.py'


def check_contains(text: str, needle: str) -> bool:
    return needle in text


def validate_phase3_task1() -> bool:
    ok = True
    messages = []

    if not MAIN_APP.exists():
        print(f"❌ Missing file: {MAIN_APP}")
        return False

    src = MAIN_APP.read_text(encoding='utf-8', errors='ignore')

    # 1) Health section + spinner
    health_ok = all([
        check_contains(src, 'st.subheader("System Health")'),
        check_contains(src, 'with st.spinner("Checking system...")')
    ])
    messages.append(("Health section with spinner", health_ok))
    ok &= health_ok

    # 2) Settings controls
    settings_ok = all([
        check_contains(src, 'st.header("Settings")'),
        check_contains(src, 'st.slider("Temperature"'),
        check_contains(src, 'st.number_input("Max tokens"'),
        check_contains(src, 'st.selectbox("Streaming speed"'),
        check_contains(src, 'st.checkbox("Debug mode"'),
        check_contains(src, 'st.form("global_settings_form"')
    ])
    messages.append(("Settings controls present", settings_ok))
    ok &= settings_ok

    # 3) Model Info panel
    model_info_ok = check_contains(src, 'with st.expander("Model Info"')
    messages.append(("Model Info expander present", model_info_ok))
    ok &= model_info_ok

    # 4) Local-only model filtering via get_model_info
    local_filter_ok = all([
        check_contains(src, 'get_model_info('),
        check_contains(src, 'verified = []'),
        check_contains(src, 'model_names = verified or names')
    ])
    messages.append(("Local-only model filtering (get_model_info) present", local_filter_ok))
    ok &= local_filter_ok

    # 5) Default to llama
    default_llama_ok = check_contains(src, '"llama" in n.lower()')
    messages.append(("Default selection prefers llama", default_llama_ok))
    ok &= default_llama_ok

    # 6) Local model status in Model Info
    local_status_ok = all([
        check_contains(src, 'local_set = set(model_names)'),
        check_contains(src, 'Status: ✅ available (local)') or check_contains(src, "available (local)")
    ])
    messages.append(("Model Info shows local status for local models", local_status_ok))
    ok &= local_status_ok

    # Report
    print("\n🔍 Phase 3: Task 1 UI Validation")
    print("=" * 50)
    for title, passed in messages:
        print(f" - {'✅' if passed else '❌'} {title}")

    print("\n" + ("🎉 PHASE 3 TASK 1 CHECKS PASSED" if ok else "❌ PHASE 3 TASK 1 CHECKS FAILED"))
    return ok


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate Phase 3 Task 1 UI checks")
    parser.add_argument('-q', '--quiet', action='store_true', help='No-op for compatibility')
    _ = parser.parse_args()

    ok = validate_phase3_task1()
    return 0 if ok else 1


if __name__ == '__main__':
    raise SystemExit(main())
