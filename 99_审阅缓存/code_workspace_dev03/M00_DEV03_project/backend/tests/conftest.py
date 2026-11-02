"""Synthetic, stateless tests — no external network or patient records."""

import pytest
from fastapi.testclient import TestClient

from nutrition_agent.main import create_app
from nutrition_agent.settings import Settings


@pytest.fixture
def app():
    return create_app(Settings(environment="test", _env_file=None))


@pytest.fixture
def client(app):
    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client
