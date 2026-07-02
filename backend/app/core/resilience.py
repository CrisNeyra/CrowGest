"""Reintentos con backoff exponencial y mapeo de errores transitorios."""

from __future__ import annotations

import random
import time
from collections.abc import Callable
from typing import TypeVar

from app.core.exceptions import service_unavailable

T = TypeVar("T")

_TRANSIENT_EXCEPTIONS: tuple[type[BaseException], ...] = (
    ConnectionError,
    TimeoutError,
    OSError,
)


def with_retries(
    fn: Callable[[], T],
    *,
    max_attempts: int = 3,
    base_delay: float = 0.5,
    max_delay: float = 8.0,
    retryable: Callable[[BaseException], bool] | None = None,
) -> T:
    """Ejecuta `fn` reintentando errores transitorios con backoff + jitter."""

    last_exc: BaseException | None = None
    for attempt in range(1, max_attempts + 1):
        try:
            return fn()
        except BaseException as exc:
            last_exc = exc
            is_retryable = isinstance(exc, _TRANSIENT_EXCEPTIONS) or (
                retryable is not None and retryable(exc)
            )
            if not is_retryable or attempt >= max_attempts:
                break
            delay = min(max_delay, base_delay * (2 ** (attempt - 1)))
            jitter = random.uniform(0, delay * 0.25)
            time.sleep(delay + jitter)

    assert last_exc is not None
    if isinstance(last_exc, _TRANSIENT_EXCEPTIONS):
        raise service_unavailable(
            "Servicio externo no disponible. Reintentá en unos minutos.",
            "SERVICE_UNAVAILABLE",
        ) from last_exc
    raise last_exc
