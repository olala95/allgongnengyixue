"""Create the formal service scaffold WITHOUT importing the isolated contract mock."""

from __future__ import annotations

from fastapi import FastAPI
from contextlib import asynccontextmanager

from nutrition_agent.db import (EXPECTED_SCHEMA_REVISION, check_database, create_db_engine,
                                make_session_factory)

from nutrition_agent.errors import register_error_handlers
from nutrition_agent.logging_config import configure_http_logging
from nutrition_agent.middleware import RequestIdentityMiddleware
from nutrition_agent.routers.health import router as health_router
from nutrition_agent.settings import Settings


def create_app(settings: Settings | None = None) -> FastAPI:
    config = settings or Settings()
    config.assert_dev02_allowed()  # No hidden production mode.
    logger = configure_http_logging(config.log_level)
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        # DB disabled by default; enabling it makes real PostgreSQL/schema a hard startup gate.
        app.state.db_engine = None
        app.state.db_session_factory = None
        if config.db_enabled:
            engine = create_db_engine(config)
            try:
                status = check_database(engine, EXPECTED_SCHEMA_REVISION)
                if status.status != "READY":
                    raise RuntimeError("Database is not ready: run local db_check/migration first")
                app.state.db_engine = engine
                app.state.db_session_factory = make_session_factory(engine)
            except BaseException:
                engine.dispose()
                raise
        try:
            yield
        finally:
            if app.state.db_engine is not None:
                app.state.db_engine.dispose()
            app.state.db_engine = None
            app.state.db_session_factory = None

    app = FastAPI(
        title="Precision Nutrition Agent · M00 DEV-03 non-production database scaffold",
        version=config.build_version,
        description="工程结构与本地PostgreSQL数据库基础；未接入正式鉴权、Worker、业务、健康记录或厨房生产。",
        debug=False,
        lifespan=lifespan,
        docs_url="/docs" if config.environment in {"local", "test"} else None,
        redoc_url=None,
        openapi_url="/openapi.json" if config.environment in {"local", "test"} else None,
    )
    app.state.settings = config
    app.state.http_logger = logger
    app.state.db_engine = None  # populated only by local/test lifespan after real schema check
    app.state.db_session_factory = None
    # Do not import isolated synthetic contract application.
    app.add_middleware(RequestIdentityMiddleware, logger=logger)
    register_error_handlers(app)
    app.include_router(health_router)
    return app


app = create_app()
