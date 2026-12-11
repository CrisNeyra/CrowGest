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
    orden_recibida = client.get("/api/v1/compras/ordenes").json()
    assert next(o for o in orden_recibida if o["id"] == orden_id)["estado"] == "received"

    duplicado = client.post(
        "/api/v1/compras/remitos",
        json={
            "orden_id": orden_id,
            "proveedor_id": proveedor.id,
            "total": "1",
            "items": [
                {
                    "producto_id": producto.id,
                    "cantidad": "1",
                    "precio_unitario": "50",
                    "subtotal": "50",
                }
            ],
        },
    )
    assert duplicado.status_code == 409
    assert duplicado.json()["code"] == "OC_ALREADY_RECEIVED"
    prod_again = client.get("/api/v1/maestros/productos").json()
    item_again = next(p for p in prod_again if p["id"] == producto.id)
    assert Decimal(str(item_again["stock"])) == Decimal("15")
    anulado = client.post(
        f"/api/v1/compras/remitos/{remito.json()['id']}/anular",
        json={"motivo": "recepcion duplicada por error"},
    )
    assert anulado.status_code == 200
    assert anulado.json()["estado"] == "anulado"
    ordenes = client.get("/api/v1/compras/ordenes").json()
    assert next(o for o in ordenes if o["id"] == orden_id)["estado"] == "authorized"
    stock_final = client.get("/api/v1/maestros/productos").json()
    assert Decimal(str(next(p for p in stock_final if p["id"] == producto.id)["stock"])) == Decimal(
        "5"
    )

    from sqlalchemy import select

    from app.core.db import SessionLocal
    from app.modules.ventas.models import AuditLog

    db = SessionLocal()
    try:
        logs = list(
            db.scalars(select(AuditLog).where(AuditLog.action == "remito_compra.recibido")).all()
        )
        assert len(logs) == 1
    finally:
        db.close()


def _orden_autorizada(
    client: TestClient, proveedor_id: str, producto_id: str, cantidad: str
) -> str:
    orden = client.post(
        "/api/v1/compras/ordenes",
        json={
            "proveedor_id": proveedor_id,
            "proveedor_nombre": "Prov SA",
            "items": [
                {
                    "producto_id": producto_id,
                    "cantidad": cantidad,
                    "precio_unitario": "50",
                    "subtotal": str(Decimal(cantidad) * Decimal("50")),
                    "nombre": "Insumo",
                }
            ],
        },
    )
    assert orden.status_code == 201
    orden_id = orden.json()["id"]
    auth = client.post(f"/api/v1/compras/ordenes/{orden_id}/autorizar", json={})
    assert auth.status_code == 200
    return str(orden_id)


def _recibir(
    client: TestClient, orden_id: str, proveedor_id: str, producto_id: str, cantidad: str
) -> object:
    return client.post(
        "/api/v1/compras/remitos",
        json={
            "orden_id": orden_id,
            "proveedor_id": proveedor_id,
            "total": "1",
            "numero_proveedor": "R-10",
            "items": [
                {
                    "producto_id": producto_id,
                    "cantidad": cantidad,
                    "precio_unitario": "1",
                    "subtotal": "1",
                    "nombre": "precio cliente ignorado",
                }
            ],
        },
    )


def test_recepcion_parcial_respeta_pendiente(client: TestClient) -> None:
    from app.core.db import SessionLocal

    db = SessionLocal()
    maestros = MaestrosService(db)
    producto = maestros.create_product(
        ProductCreateSchema(nombre="Insumo parcial", precio=Decimal("50"), stock=5)
    )
    proveedor = maestros.create_supplier(SupplierCreateSchema(nombre="Prov Parcial"))
    db.close()

    orden_id = _orden_autorizada(client, proveedor.id, producto.id, "10")
    parcial = _recibir(client, orden_id, proveedor.id, producto.id, "4")
    assert parcial.status_code == 201
    cuerpo = parcial.json()
    assert Decimal(cuerpo["items"][0]["cantidad"]) == Decimal("4")
    assert Decimal(cuerpo["items"][0]["precio_unitario"]) == Decimal("50")
    assert Decimal(cuerpo["total"]) == Decimal("200")
    assert cuerpo["numero_proveedor"] == "R-10"

    orden = next(o for o in client.get("/api/v1/compras/ordenes").json() if o["id"] == orden_id)
    assert orden["estado"] == "partial"
    assert Decimal(orden["items"][0]["cantidad_recibida"]) == Decimal("4")
    stock = next(
        p for p in client.get("/api/v1/maestros/productos").json() if p["id"] == producto.id
    )
    assert Decimal(str(stock["stock"])) == Decimal("9")

    excede = _recibir(client, orden_id, proveedor.id, producto.id, "7")
    assert excede.status_code == 400
    assert excede.json()["code"] == "RECEPCION_CANTIDAD_EXCEDE"
    ajeno = client.post(
        "/api/v1/compras/remitos",
        json={
            "orden_id": orden_id,
            "proveedor_id": proveedor.id,
            "total": "1",
            "items": [
                {
                    "producto_id": "otro-producto",
                    "cantidad": "1",
                    "precio_unitario": "1",
                    "subtotal": "1",
                }
            ],
        },
    )
    assert ajeno.status_code == 400
    assert ajeno.json()["code"] == "RECEPCION_ITEM_AJENO"

    cierre = client.post(
        "/api/v1/compras/remitos",
        json={"orden_id": orden_id, "proveedor_id": proveedor.id, "total": "0", "items": []},
    )
    assert cierre.status_code == 201
    assert Decimal(cierre.json()["items"][0]["cantidad"]) == Decimal("6")
    orden_cerrada = next(
        o for o in client.get("/api/v1/compras/ordenes").json() if o["id"] == orden_id
    )
    assert orden_cerrada["estado"] == "received"
    stock_cerrado = next(
        p for p in client.get("/api/v1/maestros/productos").json() if p["id"] == producto.id
    )
    assert Decimal(str(stock_cerrado["stock"])) == Decimal("15")

    duplicado = _recibir(client, orden_id, proveedor.id, producto.id, "1")
    assert duplicado.status_code == 409
    assert duplicado.json()["code"] == "OC_ALREADY_RECEIVED"

    anulado = client.post(
        f"/api/v1/compras/remitos/{cierre.json()['id']}/anular",
        json={"motivo": "volver a pendiente"},
    )
    assert anulado.status_code == 200
    orden_reabierta = next(
        o for o in client.get("/api/v1/compras/ordenes").json() if o["id"] == orden_id
    )
    assert orden_reabierta["estado"] == "partial"
    assert Decimal(orden_reabierta["items"][0]["cantidad_recibida"]) == Decimal("4")
    stock_reabierto = next(
        p for p in client.get("/api/v1/maestros/productos").json() if p["id"] == producto.id
    )
    assert Decimal(str(stock_reabierto["stock"])) == Decimal("9")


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


def test_comprobante_proveedor_deja_auditoria(client: TestClient) -> None:
    from sqlalchemy import select

    from app.core.db import SessionLocal
    from app.modules.ventas.models import AuditLog

    db = SessionLocal()
    maestros = MaestrosService(db)
    proveedor = maestros.create_supplier(SupplierCreateSchema(nombre="Prov Factura"))
    db.close()

    resp = client.post(
        "/api/v1/compras/comprobantes",
        json={
            "proveedor_id": proveedor.id,
            "numero": "0001-00000001",
            "tipo": "FA",
            "total": "121",
            "items": [
                {
                    "producto_id": "srv",
                    "cantidad": "1",
                    "precio_unitario": "100",
                    "subtotal": "100",
                    "nombre": "Servicio",
                }
            ],
        },
    )
    assert resp.status_code == 201
    db = SessionLocal()
    try:
        logs = list(
            db.scalars(
                select(AuditLog).where(AuditLog.action == "comprobante_proveedor.creado")
            ).all()
        )
        assert len(logs) == 1
        assert logs[0].payload is not None
        assert logs[0].payload.get("remito_ids") == []
    finally:
        db.close()


def test_comprobante_proveedor_imputa_varios_remitos(client: TestClient) -> None:
    from app.core.db import SessionLocal

    db = SessionLocal()
    maestros = MaestrosService(db)
    producto = maestros.create_product(
        ProductCreateSchema(nombre="Insumo factura", precio=Decimal("50"), stock=0)
    )
    proveedor = maestros.create_supplier(SupplierCreateSchema(nombre="Prov Factura Remito"))
    otro = maestros.create_supplier(SupplierCreateSchema(nombre="Otro Prov"))
    db.close()

    orden_id = _orden_autorizada(client, proveedor.id, producto.id, "10")
    primero = _recibir(client, orden_id, proveedor.id, producto.id, "4")
    segundo = _recibir(client, orden_id, proveedor.id, producto.id, "6")
    assert primero.status_code == 201
    assert segundo.status_code == 201
    remito_ids = [primero.json()["id"], segundo.json()["id"]]

    factura = client.post(
        "/api/v1/compras/comprobantes",
        json={
            "proveedor_id": proveedor.id,
            "numero": "0002-00000010",
            "tipo": "factura_a",
            "total": "605",
            "items": [],
            "remito_ids": remito_ids,
        },
    )
    assert factura.status_code == 201
    cuerpo = factura.json()
    assert Decimal(cuerpo["total"]) == Decimal("605")
    assert set(cuerpo["remito_ids"]) == set(remito_ids)
    assert cuerpo["orden_ids"] == [orden_id]

    repetido = client.post(
        "/api/v1/compras/comprobantes",
        json={
            "proveedor_id": proveedor.id,
            "numero": "0002-00000011",
            "total": "10",
            "items": [],
            "remito_ids": [remito_ids[0]],
        },
    )
    assert repetido.status_code == 409
    assert repetido.json()["code"] == "REMITO_YA_IMPUTADO"

    ajeno = client.post(
        "/api/v1/compras/comprobantes",
        json={
            "proveedor_id": otro.id,
            "numero": "0001-00000001",
            "total": "10",
            "items": [],
            "remito_ids": [remito_ids[0]],
        },
    )
    assert ajeno.status_code == 400
    assert ajeno.json()["code"] == "PROVEEDOR_MISMATCH"

    anulado = client.post(
        f"/api/v1/compras/remitos/{remito_ids[0]}/anular",
        json={"motivo": "ya facturado"},
    )
    assert anulado.status_code == 409
    assert anulado.json()["code"] == "REMITO_COMPRA_IMPUTADO"
    productos = client.get("/api/v1/maestros/productos").json()
    stock = next(p for p in productos if p["id"] == producto.id)
    assert Decimal(str(stock["stock"])) == Decimal("10")


def test_comprobante_proveedor_se_edita_y_anula_por_api(client: TestClient) -> None:
    from app.core.db import SessionLocal
    from app.modules.maestros.models import Supplier

    db = SessionLocal()
    maestros = MaestrosService(db)
    proveedor = maestros.create_supplier(SupplierCreateSchema(nombre="Prov Anula"))
    db.close()

    creado = client.post(
        "/api/v1/compras/comprobantes",
        json={
            "proveedor_id": proveedor.id,
            "numero": "A-1",
            "tipo": "FA",
            "total": "100",
            "observaciones": "original",
            "fecha_emision": "2026-12-01",
        },
    )
    assert creado.status_code == 201
    comp_id = creado.json()["id"]

    editado = client.patch(
        f"/api/v1/compras/comprobantes/{comp_id}",
        json={"numero": "A-2", "observaciones": "corregido", "fecha_vencimiento": "2026-12-20"},
    )
    assert editado.status_code == 200
    assert editado.json()["numero"] == "A-2"
    assert editado.json()["observaciones"] == "corregido"
    assert editado.json()["fecha_vencimiento"] == "2026-12-20"

    anulado = client.post(
        f"/api/v1/compras/comprobantes/{comp_id}/anular",
        json={"motivo": "carga duplicada"},
    )
    assert anulado.status_code == 200
    assert anulado.json()["estado"] == "anulado"
    assert Decimal(str(anulado.json()["saldo_pendiente"])) == Decimal("0")

    db = SessionLocal()
    saldo = db.get(Supplier, proveedor.id)
    assert saldo is not None
    assert Decimal(str(saldo.saldo)) == Decimal("0")
    db.close()

    otra = client.post(
        f"/api/v1/compras/comprobantes/{comp_id}/anular",
        json={"motivo": "de nuevo"},
    )
    assert otra.status_code == 409
    assert otra.json()["code"] == "COMPROBANTE_ANULADO"
