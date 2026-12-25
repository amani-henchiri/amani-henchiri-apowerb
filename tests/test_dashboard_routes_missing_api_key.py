"""BASE_URL set, API_KEY empty: the dashboard routes answer 503 (#95)."""

from unittest.mock import AsyncMock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from apowerb.auth.dependencies import get_current_user
from apowerb.bi import refresh_router as mod
from apowerb.configs.settings import Settings
from apowerb.scheduler import mage


@pytest.fixture
def client(monkeypatch):
    settings = Settings(
        working_mode="development",
        encrypt_key="k" * 32,
        rag_webhook_secret="a-real-secret-value",
        base_url="http://mage.test",
        api_key="",
        orchestrator="mage",
    )
    monkeypatch.setattr(mage, "settings", settings)
    monkeypatch.setattr(mod, "get_settings", lambda: settings)
    monkeypatch.setattr(mage, "_orchestrator_instance", None)
    monkeypatch.setattr(mage.MageAPIClient, "_instance", None)

    app = FastAPI()
    app.include_router(mod.router)
    app.dependency_overrides[get_current_user] = lambda: object()
    # The dashboard exists: only the orchestrator settings are wrong.
    service = mod.ServiceDep.__metadata__[0].dependency
    app.dependency_overrides[service] = lambda: AsyncMock()
    return TestClient(app, raise_server_exceptions=False)


@pytest.mark.parametrize(
    "method, suffix", [("GET", "/d1/schedules"), ("DELETE", "/d1/schedules/1")]
)
def test_missing_api_key_answers_503(client, method, suffix):
    response = client.request(method, mod.router.prefix + suffix)

    assert response.status_code == 503
    assert "api_key" in response.json()["detail"]
