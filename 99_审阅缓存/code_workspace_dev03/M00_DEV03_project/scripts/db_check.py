"""Safe DB check CLI, no URL/SQL/pass printed. Does NOT migrate automatically."""
from __future__ import annotations
import sys
from alembic.config import Config
from alembic.script import ScriptDirectory
from nutrition_agent.db import check_database, create_db_engine
from nutrition_agent.settings import Settings

def main() -> int:
    config = Settings()
    config.assert_dev02_allowed()
    if not config.db_enabled:
        print("DEV03_DB_CHECK=DISABLED")
        return 2
    engine = create_db_engine(config)
    try:
        alembic_config = Config("alembic.ini")
        expected_head = ScriptDirectory.from_config(alembic_config).get_current_head()
        result = check_database(engine, expected_head)
        print("DEV03_DB_CHECK=" + result.status)
        return 0 if result.status == "READY" else 2
    finally:
        engine.dispose()

if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        # Hide full connection-string/password in unexpected import/driver errors.
        print("DEV03_DB_CHECK=FAILED:" + type(exc).__name__)
        sys.exit(2)
