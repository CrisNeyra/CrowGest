"""Caché en memoria del token WSAA (válido ~12 h)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from threading import Lock


@dataclass(frozen=True, slots=True)
class WsaaCredentials:
    token: str
    sign: str
    expires_at: datetime


class WsaaTokenCache:
    """Evita pedir un nuevo TA antes de que expire el anterior (error común en ARCA)."""

    def __init__(self, *, skew_seconds: int = 300) -> None:
        self._lock = Lock()
        self._credentials: WsaaCredentials | None = None
        self._skew = timedelta(seconds=skew_seconds)

    def get(self) -> WsaaCredentials | None:
        with self._lock:
            if self._credentials is None:
                return None
            if datetime.now(UTC) >= self._credentials.expires_at - self._skew:
                self._credentials = None
                return None
            return self._credentials

    def set(self, token: str, sign: str, *, expires_at: datetime) -> None:
        with self._lock:
            self._credentials = WsaaCredentials(
                token=token,
                sign=sign,
                expires_at=expires_at.astimezone(UTC),
            )

    def clear(self) -> None:
        with self._lock:
            self._credentials = None


_wsaa_cache = WsaaTokenCache()


def get_wsaa_cache() -> WsaaTokenCache:
    return _wsaa_cache
