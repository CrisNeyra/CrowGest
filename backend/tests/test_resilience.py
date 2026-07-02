"""Tests de resiliencia AFIP."""

from __future__ import annotations

import pytest

from app.core.exceptions import AppError
from app.core.resilience import with_retries
from app.modules.ventas.wsaa_token_cache import WsaaTokenCache


def test_with_retries_exhausted_raises_service_unavailable() -> None:
    calls = {"n": 0}

    def failing() -> None:
        calls["n"] += 1
        raise ConnectionError("red caida")

    with pytest.raises(AppError) as exc:
        with_retries(failing, max_attempts=2)
    assert exc.value.status_code == 503
    assert calls["n"] == 2


def test_wsaa_token_cache_reuses_valid_token() -> None:
    from datetime import UTC, datetime, timedelta

    cache = WsaaTokenCache(skew_seconds=60)
    expires = datetime.now(UTC) + timedelta(hours=2)
    cache.set("tok", "sig", expires_at=expires)
    creds = cache.get()
    assert creds is not None
    assert creds.token == "tok"
