"""Tests de ventas operativas: presupuesto, pedido, remito."""

from __future__ import annotations

from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from app.modules.maestros.schemas import CustomerCreateSchema, ProductCreateSchema
from app.modules.maestros.service import MaestrosService


@pytest.fixture()
def cliente_id(client: TestClient) -> str:
    from app.core.db import SessionLocal

    db = SessionLocal()
    svc = MaestrosService(db)
    created = svc.create_customer(CustomerCreateSchema(nombre="Cliente Test", email="c@test.com"))
    cid = created.id
    db.close()
    return cid


@pytest.fixture()
def producto_id(client: TestClient) -> str:
    from app.core.db import SessionLocal

    db = SessionLocal()
    svc = MaestrosService(db)
    created = svc.create_product(
        ProductCreateSchema(nombre="Producto A", precio=Decimal("100"), stock=20)
    )
    pid = created.id
    db.close()
    return pid


def _linea(producto_id: str) -> dict[str, str]:
    return {
        "producto_id": producto_id,
        "cantidad": "2",
        "precio_unitario": "100",
        "subtotal": "200",
        "nombre": "Producto A",
    }


def test_flujo_presupuesto_pedido_remito(
    client: TestClient, cliente_id: str, producto_id: str
) -> None:
    pres = client.post(
        "/api/v1/ventas/presupuestos",
        json={
            "cliente_id": cliente_id,
            "cliente_nombre": "Cliente Test",
            "items": [_linea(producto_id)],
            "metadata": {"vendedorId": "v1"},
        },
    )
    assert pres.status_code == 201
    pres_body = pres.json()
    assert pres_body["estado"] == "vigente"

    ped = client.post(
        f"/api/v1/ventas/presupuestos/{pres_body['id']}/convertir-pedido",
        json={},
    )
    assert ped.status_code == 201
    ped_body = ped.json()
    assert ped_body["estado"] == "pending"

    auth = client.post(f"/api/v1/ventas/pedidos/{ped_body['id']}/autorizar", json={})
    assert auth.status_code == 200
    assert auth.json()["estado"] == "authorized"

    rem = client.post(
        "/api/v1/ventas/remitos",
        json={
            "pedido_id": ped_body["id"],
            "pedido_numero": ped_body["numero"],
            "cliente_id": cliente_id,
            "items": [_linea(producto_id)],
            "total": "200",
        },
    )
    assert rem.status_code == 201
    assert rem.json()["estado"] == "emitido"

    prod = client.get("/api/v1/maestros/productos")
    producto = next(p for p in prod.json() if p["id"] == producto_id)
    assert Decimal(str(producto["stock"])) == Decimal("18")
    anulado = client.post(
        f"/api/v1/ventas/remitos/{rem.json()['id']}/anular",
        json={"motivo": "prueba de anulacion"},
    )
    assert anulado.status_code == 200
    assert anulado.json()["estado"] == "anulado"
    prod_after = client.get("/api/v1/maestros/productos").json()
    restored = next(p for p in prod_after if p["id"] == producto_id)
    assert Decimal(str(restored["stock"])) == Decimal("20")


def test_anular_presupuesto(client: TestClient, cliente_id: str, producto_id: str) -> None:
    pres = client.post(
        "/api/v1/ventas/presupuestos",
        json={"cliente_id": cliente_id, "items": [_linea(producto_id)]},
    )
    pid = pres.json()["id"]
    anulado = client.post(f"/api/v1/ventas/presupuestos/{pid}/anular", json={})
    assert anulado.status_code == 200
    assert anulado.json()["estado"] == "anulado"


def test_cancelar_pedido(client: TestClient, cliente_id: str, producto_id: str) -> None:
    ped = client.post(
        "/api/v1/ventas/pedidos",
        json={"cliente_id": cliente_id, "items": [_linea(producto_id)]},
    )
    ped_id = ped.json()["id"]
    cancelled = client.post(f"/api/v1/ventas/pedidos/{ped_id}/cancelar", json={})
    assert cancelled.status_code == 200
    assert cancelled.json()["estado"] == "cancelled"


def test_remito_sin_stock(client: TestClient, cliente_id: str, producto_id: str) -> None:
    ped = client.post(
        "/api/v1/ventas/pedidos",
        json={"cliente_id": cliente_id, "items": [_linea(producto_id)]},
    )
    ped_body = ped.json()
    client.post(f"/api/v1/ventas/pedidos/{ped_body['id']}/autorizar", json={})

    rem = client.post(
        "/api/v1/ventas/remitos",
        json={
            "pedido_id": ped_body["id"],
            "pedido_numero": ped_body["numero"],
            "cliente_id": cliente_id,
            "items": [
                {
                    "producto_id": producto_id,
                    "cantidad": "999",
                    "precio_unitario": "100",
                    "subtotal": "99900",
                }
            ],
            "total": "99900",
        },
    )
    assert rem.status_code == 400


def test_presupuesto_aplica_bonificacion_al_total(
    client: TestClient, cliente_id: str, producto_id: str
) -> None:
    pres = client.post(
        "/api/v1/ventas/presupuestos",
        json={
            "cliente_id": cliente_id,
            "items": [_linea(producto_id)],
            "metadata": {
                "descuentoBonificacion": "20",
                "descuentoCondicion": "0",
                "recargoCondicion": "0",
            },
        },
    )
    assert pres.status_code == 201
    assert Decimal(pres.json()["total"]) == Decimal("180")


def test_remito_multi_pedido(client: TestClient, cliente_id: str, producto_id: str) -> None:
    ped1 = client.post(
        "/api/v1/ventas/pedidos",
        json={"cliente_id": cliente_id, "items": [_linea(producto_id)]},
    ).json()
    ped2 = client.post(
        "/api/v1/ventas/pedidos",
        json={"cliente_id": cliente_id, "items": [_linea(producto_id)]},
    ).json()
    client.post(f"/api/v1/ventas/pedidos/{ped1['id']}/autorizar", json={})
    client.post(f"/api/v1/ventas/pedidos/{ped2['id']}/autorizar", json={})

    rem = client.post(
        "/api/v1/ventas/remitos",
        json={
            "pedido_ids": [ped1["id"], ped2["id"]],
            "cliente_id": cliente_id,
            "items": [_linea(producto_id), _linea(producto_id)],
            "total": "400",
        },
    )
    assert rem.status_code == 201
    body = rem.json()
    assert body["pedido_ids"] == [ped1["id"], ped2["id"]]

    prod = client.get("/api/v1/maestros/productos")
    producto = next(p for p in prod.json() if p["id"] == producto_id)
    assert Decimal(str(producto["stock"])) == Decimal("16")


def test_venta_mostrador_reserva_stock(
    client: TestClient, cliente_id: str, producto_id: str
) -> None:
    venta = client.post(
        "/api/v1/ventas/mostrador",
        json={
            "cliente_id": cliente_id,
            "items": [_linea(producto_id)],
        },
    )
    assert venta.status_code == 201
    body = venta.json()
    assert body["estado"] == "completada"
    assert body["pedido_id"]
    assert body["remito_id"]
    listed = client.get("/api/v1/ventas/mostrador")
    assert listed.status_code == 200
    assert any(item["id"] == body["id"] for item in listed.json())
    prod = client.get("/api/v1/maestros/productos").json()
    row = next(item for item in prod if item["id"] == producto_id)
    assert Decimal(str(row["stock"])) == Decimal("18")
    pedidos = client.get("/api/v1/ventas/pedidos").json()
    pedido = next(item for item in pedidos if item["id"] == body["pedido_id"])
    assert pedido["estado"] == "authorized"
    from sqlalchemy import select

    from app.core.db import SessionLocal
    from app.modules.ventas.models import AuditLog

    db = SessionLocal()
    try:
        log = db.scalar(
            select(AuditLog).where(
                AuditLog.action == "mostrador.create",
                AuditLog.entity_id == body["id"],
            )
        )
        assert log is not None
        assert log.payload is not None
        assert log.payload.get("atajo") == "mostrador_authorized"
        assert log.payload.get("permiso_transicion") == "orders:dispatch"
    finally:
        db.close()
