"""Tests del modulo inventario."""

from __future__ import annotations

from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from app.core.auth import CurrentUser
from app.core.db import SessionLocal
from app.core.exceptions import AppError
from app.modules.inventario.schemas import AjusteStockSchema
from app.modules.inventario.service import InventarioService
from app.modules.maestros.repository import MaestrosRepository
from app.modules.maestros.schemas import ProductCreateSchema
from app.modules.maestros.service import MaestrosService


@pytest.fixture()
def maestros_service(client: TestClient) -> MaestrosService:
    db = SessionLocal()
    try:
        yield MaestrosService(db)
    finally:
        db.close()


@pytest.fixture()
def inventario_service(client: TestClient) -> InventarioService:
    db = SessionLocal()
    try:
        yield InventarioService(db)
    finally:
        db.close()


@pytest.fixture()
def producto_id(maestros_service: MaestrosService) -> str:
    created = maestros_service.create_product(
        ProductCreateSchema(nombre="Tornillo M6", precio=Decimal("10"), stock=50)
    )
    return created.id


def test_ajuste_stock_manual_aumenta(
    client: TestClient, producto_id: str, inventario_service: InventarioService
) -> None:
    user = CurrentUser(uid="test", permissions=("stock:adjust",))
    result = inventario_service.ajustar_stock_manual(
        AjusteStockSchema(producto_id=producto_id, cantidad=Decimal("5"), motivo="Inventario"),
        user,
    )
    assert result.stock_anterior == 50
    assert result.stock_nuevo == 55
    assert result.movimiento.tipo == "ajuste_manual"


def test_ajuste_stock_insuficiente(
    inventario_service: InventarioService, producto_id: str
) -> None:
    user = CurrentUser(uid="test", permissions=("stock:adjust",))
    with pytest.raises(AppError) as exc:
        inventario_service.ajustar_stock_manual(
            AjusteStockSchema(
                producto_id=producto_id, cantidad=Decimal("-100"), motivo="Error"
            ),
            user,
        )
    assert exc.value.status_code == 400


def test_list_movimientos_http(client: TestClient, producto_id: str) -> None:
    client.post(
        "/api/v1/inventario/ajustes",
        json={"producto_id": producto_id, "cantidad": "3", "motivo": "Test"},
    )
    listed = client.get(f"/api/v1/inventario/movimientos?producto_id={producto_id}")
    assert listed.status_code == 200
    assert len(listed.json()) >= 1


def test_apply_items_stock_delta_salida(
    inventario_service: InventarioService, producto_id: str
) -> None:
    items = [{"producto_id": producto_id, "cantidad": 10}]
    inventario_service.apply_items_stock_delta(
        items=items,
        signo=-1,
        tipo="remito_venta",
        user_id="test",
        referencia_tipo="remito",
        referencia_id="rem-1",
    )
    db = SessionLocal()
    product = MaestrosRepository(db).get_product(producto_id)
    assert product is not None
    assert product.stock == 40
    db.close()
