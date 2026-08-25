"""Fixtures globales para los tests."""

from __future__ import annotations

import os
from collections.abc import Iterator

import pytest

os.environ.setdefault("ENVIRONMENT", "test")
os.environ.setdefault("DATABASE_URL", "sqlite+pysqlite:///:memory:")
os.environ.setdefault("AUTH_DISABLED", "true")

from fastapi.testclient import TestClient

from app.core.settings import get_settings
from app.main import create_app


@pytest.fixture(autouse=True)
def _clear_settings_cache() -> Iterator[None]:
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture()
def client() -> Iterator[TestClient]:
    get_settings.cache_clear()
    import app.core.sequence_model  # noqa: F401
    import app.modules.compras.models  # noqa: F401
    import app.modules.inventario.models  # noqa: F401
    import app.modules.maestros.models  # noqa: F401
    import app.modules.tesoreria.models  # noqa: F401
    import app.modules.ventas.models  # noqa: F401
    import app.modules.ventas.operaciones_models  # noqa: F401

    from app.core.db import Base, engine

    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    app = create_app()
    with TestClient(app) as test_client:
        yield test_client
    Base.metadata.drop_all(bind=engine)
