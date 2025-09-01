"""
Combined Phase 1 & 2 Validation Script
- Phase 1: Foundation (config, logger, database CRUD)
- Phase 2: Core LLM Integration (delegates to existing validate_phase2.validate_phase2)

Notes:
- Keeps changes minimal and targeted per consult-first rule.
- Database writes are cleaned up to avoid residue.
"""

import os
import sys
from pathlib import Path
from uuid import uuid4
import argparse

# Ensure local src/ imports work
# Minimal pre-parse: set quiet mode before importing logger/config
if '--quiet' in sys.argv or '-q' in sys.argv:
    # Set LOG_LEVEL env to WARNING before logger/config import
    # so handlers initialize with reduced verbosity
    os.environ['LOG_LEVEL'] = 'WARNING'

sys.path.insert(0, 'src')

from utils.config import config  # Phase 1: config
from utils.logger import get_logger  # Phase 1: logger
from utils.database import DatabaseManager  # Phase 1: database


def validate_phase1() -> bool:
    """Validate Phase 1 foundation components.

    Tests:
    - Config sanity
    - Logger setup and file creation
    - Database schema + basic CRUD (with cleanup)
    """
    print("\n🔍 Phase 1: Foundation Validation")
    print("=" * 50)

    all_ok = True

    # 1) Config Sanity
    try:
        print("\n1. Configuration:")
        print(f"   ✅ OLLAMA_HOST: {config.OLLAMA_HOST}")
        print(f"   ✅ DATABASE_PATH: {config.DATABASE_PATH}")
        db_url = config.get_database_url()
        if not db_url.startswith("sqlite:///"):
            raise ValueError(f"Unexpected DB URL format: {db_url}")
        print(f"   ✅ Database URL: {db_url}")
    except Exception as e:
        print(f"   ❌ Config error: {e}")
        all_ok = False

    # 2) Logger Setup
    try:
        print("\n2. Logger setup:")
        logger = get_logger(__name__)
        logger.info("Phase 1 validation logger test message")
        log_file = Path('logs') / 'app.log'
        if not log_file.exists():
            raise FileNotFoundError("logs/app.log was not created")
        print(f"   ✅ Logger initialized (file: {log_file})")
    except Exception as e:
        print(f"   ❌ Logger error: {e}")
        all_ok = False

    # 3) Database CRUD
    exp_id = None
    try:
        print("\n3. Database CRUD:")
        db = DatabaseManager()

        # Create experiment
        exp_id = db.create_experiment(
            name="phase1_validation_test",
            description="Temporary experiment for Phase 1 validation",
            config_data={"goal": "validation"}
        )
        print(f"   ✅ Experiment created (id: {exp_id})")

        # Create variation
        var_id = db.create_variation(
            experiment_id=exp_id,
            name="v1",
            content={"text": "hello world"},
            model_used="test-model",
            prompt_template="base_content_generation"
        )
        print(f"   ✅ Variation created (id: {var_id})")

        # Track event
        session_id = f"phase1_{uuid4().hex[:8]}"
        event_id = db.track_event(
            session_id=session_id,
            experiment_id=exp_id,
            variation_id=var_id,
            event_type="click",
            event_data={"source": "validator"}
        )
        print(f"   ✅ Event tracked (id: {event_id})")

        # Read back experiment
        fetched = db.get_experiment(exp_id)
        if not fetched or fetched.get("name") != "phase1_validation_test":
            raise AssertionError("Fetched experiment does not match created record")
        print("   ✅ Experiment read-back verified")

        # Optional: confirm DB file now exists on disk
        db_path = Path(config.DATABASE_PATH)
        if not db_path.exists():
            # sqlite creates file on first write; it should exist by now
            raise FileNotFoundError(f"Database file not found at {db_path}")
        print(f"   ✅ Database file present ({db_path})")

    except Exception as e:
        print(f"   ❌ Database error: {e}")
        all_ok = False
    finally:
        # Cleanup to avoid polluting user data
        try:
            if exp_id is not None:
                DatabaseManager().delete_experiment(exp_id)
                print(f"   🧹 Cleaned up experiment (id: {exp_id})")
        except Exception as ce:
            # Do not fail the whole validation for cleanup issues, but report
            print(f"   ⚠️  Cleanup warning: {ce}")

    # Summary
    return all_ok


def main() -> int:
    # Parse CLI flags (minimal interface)
    parser = argparse.ArgumentParser(
        description="Run Phase 1 (foundation), Phase 2 (LLM), or both validations."
    )
    parser.add_argument(
        "--phase",
        choices=["1", "2", "all"],
        default="all",
        help="Select which phase(s) to validate (default: all)",
    )
    parser.add_argument(
        "-q", "--quiet", action="store_true", help="Reduce log noise to warnings only"
    )
    args = parser.parse_args()

    print("\n🚦 Starting Combined Phase 1 & 2 Validation")
    print("=" * 50)
    print(f"Selected phase: {args.phase}")

    phase1_ok = True
    phase2_ok = True

    if args.phase in ("1", "all"):
        phase1_ok = validate_phase1()
    else:
        print("\n⏭️  Skipping Phase 1 checks (per --phase)")

    if args.phase in ("2", "all"):
        # Import and delegate Phase 2 tests (LLM, routing, streaming, templates, reliability)
        try:
            from validate_phase2 import validate_phase2
            phase2_ok = validate_phase2()
        except Exception as e:
            print(f"\n❌ Failed to run Phase 2 validator: {e}")
            phase2_ok = False
    else:
        print("\n⏭️  Skipping Phase 2 checks (per --phase)")

    all_ok = phase1_ok and phase2_ok

    print("\n" + "=" * 50)
    if all_ok:
        print("🎉 ALL PHASE 1 & 2 TESTS PASSED!")
        print("✅ Foundation and Core LLM Integration are functional")
        print("🚀 Ready for Phase 3: Streamlit UI Development")
        return 0
    else:
        print("❌ Some tests failed - see details above")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
