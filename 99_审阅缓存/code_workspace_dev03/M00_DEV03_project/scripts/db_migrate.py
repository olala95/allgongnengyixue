"""Explicit local/test Alembic entrypoint, only upgrade head or show current.

Downgrade intentionally unavailable from this wrapper. Use manual audited process.
"""
from __future__ import annotations
import os
import sys
from alembic import command
from alembic.config import Config
from nutrition_agent.settings import Settings

def main(argv: list[str]) -> int:
    if len(argv) != 1 or argv[0] not in {"upgrade", "current"}:
        print("Usage: python scripts/db_migrate.py upgrade|current")
        return 2
    settings = Settings()
    settings.assert_dev02_allowed()
    if not settings.db_enabled:
        print("DEV03_MIGRATION=DB_DISABLED")
        return 2
    # Alembic config reads PN_ vars; no URL inside alembic.ini.
    if not os.getenv("PN_DATABASE_URL"):
        print("DEV03_MIGRATION=DB_URL_MISSING")
        return 2
    cfg = Config("alembic.ini")
    try:
        if argv[0] == "upgrade":
            command.upgrade(cfg, "head")
        else:
            command.current(cfg)
        print("DEV03_MIGRATION=" + argv[0].upper() + "_OK")
        return 0
    except Exception as exc:
        print("DEV03_MIGRATION=FAILED:" + type(exc).__name__)
        return 2

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
