"""Tests del modulo compras con inventario."""

from __future__ import annotations

from decimal import Decimal

from fastapi.testclient import TestClient

from app.modules.maestros.schemas import ProductCreateSchema, SupplierCreateSchema
from app.modules.maestros.service import MaestrosService


def test_remito_compra_suma_stock(client: TestClient) -> None:
    from app.core.db import SessionLocal

    db = SessionLocal()
    maestros = MaestrosService(db)
    producto = maestros.create_product(
        ProductCreateSchema(nombre="Insumo", precio=Decimal("50"), stock=5)
    )
    proveedor = maestros.create_supplier(SupplierCreateSchema(nombre="Prov SA"))
    db.close()

    orden = client.post(
        "/api/v1/compras/ordenes",
        json={
            "proveedor_id": proveedor.id,
            "proveedor_nombre": "Prov SA",
            "items": [
                {
                    "producto_id": producto.id,
                    "cantidad": "10",
                    "precio_unitario": "50",
                    "subtotal": "500",
                }
            ],
        },
    )
    assert orden.status_code == 201
    assert orden.json()["numero"] == "OC-000001"
    assert Decimal(orden.json()["neto"]) == Decimal("500")
    assert Decimal(orden.json()["iva"]) == Decimal("105.0000")
    assert Decimal(orden.json()["total"]) == Decimal("605.0000")
    orden_id = orden.json()["id"]
    auth = client.post(f"/api/v1/compras/ordenes/{orden_id}/autorizar", json={})
    assert auth.status_code == 200
    assert auth.json()["estado"] == "authorized"

    remito = client.post(
        "/api/v1/compras/remitos",
        json={
            "orden_id": orden_id,
            "proveedor_id": proveedor.id,
            "total": "500",
            "items": [
                {
                    "producto_id": producto.id,
                    "cantidad": "10",
                    "precio_unitario": "50",
                    "subtotal": "500",
                }
            ],
        },
    )
    assert remito.status_code == 201

    prod = client.get("/api/v1/maestros/productos")
    item = next(p for p in prod.json() if p["id"] == producto.id)
    assert Decimal(str(item["stock"])) == Decimal("15")


def test_secuencia_oc_inviolable(client: TestClient) -> None:
    from app.core.db import SessionLocal

    db = SessionLocal()
    maestros = MaestrosService(db)
    proveedor = maestros.create_supplier(SupplierCreateSchema(nombre="Prov Seq"))
    db.close()

    payload = {
        "proveedor_id": proveedor.id,
        "items": [
            {
                "producto_id": "p1",
                "cantidad": "1",
                "precio_unitario": "10",
                "subtotal": "10",
            }
        ],
    }
    a = client.post("/api/v1/compras/ordenes", json=payload)
    b = client.post("/api/v1/compras/ordenes", json=payload)
    assert a.json()["numero"] == "OC-000001"
    assert b.json()["numero"] == "OC-000002"
