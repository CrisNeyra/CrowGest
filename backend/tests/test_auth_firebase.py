"""La validacion de Firebase no debe tumbar la API ni ocultar el error al navegador."""

from __future__ import annotations

import contextlib

import firebase_admin
import pytest
from fastapi.testclient import TestClient

import app.core.auth as auth_module
from app.core.settings import get_settings
from app.main import create_app

ORIGIN = "https://crowgest.vercel.app"


def _reset_firebase() -> None:
    auth_module._firebase_initialized = False
    with contextlib.suppress(ValueError):
        firebase_admin.delete_app(firebase_admin.get_app())


@pytest.fixture(autouse=True)
def _firebase_auth_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ENVIRONMENT", "test")
    monkeypatch.setenv("AUTH_DISABLED", "false")
    monkeypatch.setenv("DATABASE_URL", "sqlite+pysqlite:///:memory:")
    monkeypatch.setenv("CORS_ORIGINS", f'["{ORIGIN}"]')
    get_settings.cache_clear()
    _reset_firebase()
    yield
    _reset_firebase()
    get_settings.cache_clear()


def _client() -> TestClient:
    get_settings.cache_clear()
    return TestClient(create_app())


def test_unreadable_firebase_credentials_return_503_with_cors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("FIREBASE_CREDENTIALS_JSON", "{")
    response = _client().get(
        "/api/v1/usuarios/me",
        headers={"Authorization": "Bearer invalid", "Origin": ORIGIN},
    )

    assert response.status_code == 503
    assert response.json()["code"] == "FIREBASE_AUTH_UNAVAILABLE"
    assert response.headers["access-control-allow-origin"] == ORIGIN


def test_missing_token_still_returns_401_with_cors(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FIREBASE_CREDENTIALS_JSON", "{")
    response = _client().get("/api/v1/usuarios/me", headers={"Origin": ORIGIN})

    assert response.status_code == 401
    assert response.headers["access-control-allow-origin"] == ORIGIN


def test_unhandled_error_keeps_cors(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FIREBASE_CREDENTIALS_JSON", "{}")
    app = create_app()

    @app.get("/boom")
    def boom() -> None:
        raise RuntimeError("boom")

    response = TestClient(app, raise_server_exceptions=False).get(
        "/boom", headers={"Origin": ORIGIN}
    )

    assert response.status_code == 500
    assert response.json()["code"] == "INTERNAL_ERROR"
    assert response.headers["access-control-allow-origin"] == ORIGIN
