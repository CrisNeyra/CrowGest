"""Tests del modulo comprobantes fiscales."""

from __future__ import annotations

import uuid
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.db import engine
from app.core.exceptions import bad_request
from app.modules.maestros.models import Product
from app.modules.ventas.afip_service import AfipService
from app.modules.ventas.models import Comprobante, Remito


def _item(producto_id: str = "prod-1") -> dict[str, object]:
    return {
        "producto_id": producto_id,
        "cantidad": "2",
        "precio_unitario": "100",
        "subtotal": "200",
        "nombre": "Producto test",
    }


def _seed_cliente_producto(
    client: TestClient, *, stock: str = "10", nombre: str = "Cliente fiscal"
) -> tuple[str, str]:
    cliente = client.post("/api/v1/maestros/clientes", json={"nombre": nombre}).json()
    producto = client.post(
        "/api/v1/maestros/productos",
        json={"nombre": "Producto test", "precio": "100", "stock": stock},
    ).json()
    return cliente["id"], producto["id"]


def _pedido_autorizado(client: TestClient, cliente_id: str, producto_id: str) -> dict[str, str]:
    pedido = client.post(
        "/api/v1/ventas/pedidos",
        json={"cliente_id": cliente_id, "items": [_item(producto_id)]},
    ).json()
    auth = client.post(f"/api/v1/ventas/pedidos/{pedido['id']}/autorizar", json={})
    assert auth.status_code == 200
    return pedido


def test_crear_y_emitir_comprobante(client: TestClient) -> None:
    cliente_id, producto_id = _seed_cliente_producto(client)
    pedido = _pedido_autorizado(client, cliente_id, producto_id)
    create_resp = client.post(
        "/api/v1/ventas/comprobantes",
        json={
            "cliente_id": cliente_id,
            "pedido_id": pedido["id"],
            "pedido_numero": pedido["numero"],
            "items": [_item(producto_id)],
        },
    )
    assert create_resp.status_code == 201
    comp_id = create_resp.json()["id"]

    emit_resp = client.post(
        f"/api/v1/ventas/comprobantes/{comp_id}/emitir",
        json={"tipo_comprobante": "FB", "letra": "B", "punto_venta": 1, "usar_cae_simulado": True},
    )
    assert emit_resp.status_code == 200
    body = emit_resp.json()
    assert body["cae"] is not None
    assert len(body["cae"]) == 14
    assert body["bloqueado"] is True
    assert body["estado_fiscal"] == "emitido"
    assert body["cta_cte_impactada"] is True
    assert body["numero_fiscal"] is not None

    stock = client.get("/api/v1/maestros/productos").json()
    row = next(item for item in stock if item["id"] == producto_id)
    assert Decimal(str(row["stock"])) == Decimal("8")


def test_no_factura_pedido_pending(client: TestClient) -> None:
    cliente_id, producto_id = _seed_cliente_producto(client, nombre="Pendiente")
    pedido = client.post(
        "/api/v1/ventas/pedidos",
        json={"cliente_id": cliente_id, "items": [_item(producto_id)]},
    ).json()
    resp = client.post(
        "/api/v1/ventas/comprobantes",
        json={
            "cliente_id": cliente_id,
            "pedido_id": pedido["id"],
            "items": [_item(producto_id)],
        },
    )
    assert resp.status_code == 409
    assert resp.json()["code"] == "ORDER_NOT_AUTHORIZED"


def test_emitir_sin_cliente_no_marca_cta_cte(client: TestClient) -> None:
    _cliente, producto_id = _seed_cliente_producto(client, nombre="Otro")
    create_resp = client.post(
        "/api/v1/ventas/comprobantes",
        json={"cliente_id": "cliente-inexistente", "items": [_item(producto_id)]},
    )
    assert create_resp.status_code == 201
    emit_resp = client.post(
        f"/api/v1/ventas/comprobantes/{create_resp.json()['id']}/emitir",
        json={"usar_cae_simulado": True},
    )
    assert emit_resp.status_code == 404
    assert emit_resp.json()["code"] == "CUSTOMER_NOT_FOUND"
    with Session(engine) as db:
        comp = db.get(Comprobante, uuid.UUID(create_resp.json()["id"]))
        assert comp is not None
        assert comp.cta_cte_impactada is False
        assert comp.numero_fiscal is None
        assert comp.cae is None


def test_afip_falla_no_persiste_numero_fiscal(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    cliente_id, producto_id = _seed_cliente_producto(client, nombre="AFIP")

    def _boom(_self: AfipService, _request: object) -> None:
        raise bad_request("AFIP no respondio", "AFIP_TIMEOUT")

    monkeypatch.setattr(AfipService, "emitir", _boom)
    create_resp = client.post(
        "/api/v1/ventas/comprobantes",
        json={"cliente_id": cliente_id, "items": [_item(producto_id)]},
    )
    comp_id = create_resp.json()["id"]
    emit_resp = client.post(
        f"/api/v1/ventas/comprobantes/{comp_id}/emitir",
        json={"usar_cae_simulado": True},
    )
    assert emit_resp.status_code == 400
    assert emit_resp.json()["code"] == "AFIP_TIMEOUT"
    with Session(engine) as db:
        comp = db.get(Comprobante, uuid.UUID(comp_id))
        assert comp is not None
        assert comp.numero_fiscal is None
        assert comp.cae is None
        product = db.get(Product, producto_id)
        assert product is not None
        assert product.stock == Decimal("10")


def test_factura_con_remito_no_descuenta_stock_dos_veces(client: TestClient) -> None:
    cliente_id, producto_id = _seed_cliente_producto(client, stock="20", nombre="Con remito")
    pedido = _pedido_autorizado(client, cliente_id, producto_id)
    rem = client.post(
        "/api/v1/ventas/remitos",
        json={
            "pedido_id": pedido["id"],
            "cliente_id": cliente_id,
            "items": [_item(producto_id)],
            "total": "1",
        },
    )
    assert rem.status_code == 201
    assert Decimal(str(rem.json()["total"])) == Decimal("200")
    create_resp = client.post(
        "/api/v1/ventas/comprobantes",
        json={
            "cliente_id": cliente_id,
            "pedido_id": pedido["id"],
            "items": [_item(producto_id)],
        },
    )
    emit_resp = client.post(
        f"/api/v1/ventas/comprobantes/{create_resp.json()['id']}/emitir",
        json={"usar_cae_simulado": True},
    )
    assert emit_resp.status_code == 200
    stock = client.get("/api/v1/maestros/productos").json()
    row = next(item for item in stock if item["id"] == producto_id)
    assert Decimal(str(row["stock"])) == Decimal("18")


def test_desvincular_con_reversion(client: TestClient) -> None:
    with Session(engine) as db:
        db.add(
            Product(
                id="prod-1",
                nombre="Producto test",
                precio=Decimal("100"),
                costo=Decimal("50"),
                stock=18,
            )
        )
        remito = Remito(
            numero="REM-000001",
            pedido_id="ped-1",
            pedido_numero="PED-000001",
            cliente_id="cliente-1",
            total=Decimal("200"),
            items=[_item()],
            estado="emitido",
        )
        db.add(remito)
        db.flush()

        comp = Comprobante(
            numero_interno="F-000001",
            cliente_id="cliente-1",
            total=Decimal("200"),
            saldo_pendiente=Decimal("200"),
            items=[_item()],
            cta_cte_impactada=True,
        )
        db.add(comp)
        db.commit()
        remito_id = str(remito.id)
        comp_id = str(comp.id)

    client.post(f"/api/v1/ventas/remitos/{remito_id}/vincular/{comp_id}")

    desv = client.post(
        f"/api/v1/ventas/remitos/{remito_id}/desvincular/{comp_id}",
        json={
            "motivo": "Error de imputacion en prueba",
            "revertir_stock": True,
            "revertir_cta_cte": True,
        },
    )
    assert desv.status_code == 200
    result = desv.json()
    assert result["stock_revertido"] is True
    assert result["cta_cte_revertida"] is True

    with Session(engine) as db:
        product = db.get(Product, "prod-1")
        assert product is not None
        assert product.stock == 20


def test_no_desvincular_comprobante_con_cae(client: TestClient) -> None:
    cliente_id, producto_id = _seed_cliente_producto(client, nombre="CAE")
    create_resp = client.post(
        "/api/v1/ventas/comprobantes",
        json={"cliente_id": cliente_id, "items": [_item(producto_id)]},
    )
    comp_id = create_resp.json()["id"]
    client.post(
        f"/api/v1/ventas/comprobantes/{comp_id}/emitir",
        json={"usar_cae_simulado": True},
    )

    with Session(engine) as db:
        remito = Remito(
            numero="REM-000002",
            pedido_id="p2",
            pedido_numero="PED-2",
            cliente_id=cliente_id,
            total=Decimal("200"),
            items=[_item()],
        )
        db.add(remito)
        db.commit()
        remito_id = str(remito.id)

    client.post(f"/api/v1/ventas/remitos/{remito_id}/vincular/{comp_id}")
    desv = client.post(
        f"/api/v1/ventas/remitos/{remito_id}/desvincular/{comp_id}",
        json={"motivo": "Intento invalido", "revertir_stock": False, "revertir_cta_cte": False},
    )
    assert desv.status_code == 409
    assert desv.json()["code"] == "COMPROBANTE_LOCKED"


def test_emitir_segunda_vez_queda_bloqueado(client: TestClient) -> None:
    cliente_id, producto_id = _seed_cliente_producto(client, nombre="Lock")
    create_resp = client.post(
        "/api/v1/ventas/comprobantes",
        json={"cliente_id": cliente_id, "items": [_item(producto_id)]},
    )
    comp_id = create_resp.json()["id"]
    first = client.post(
        f"/api/v1/ventas/comprobantes/{comp_id}/emitir",
        json={"usar_cae_simulado": True},
    )
    assert first.status_code == 200
    second = client.post(
        f"/api/v1/ventas/comprobantes/{comp_id}/emitir",
        json={"usar_cae_simulado": True},
    )
    assert second.status_code == 409
    assert second.json()["code"] == "COMPROBANTE_LOCKED"


def _stock(client: TestClient, producto_id: str) -> Decimal:
    productos = client.get("/api/v1/maestros/productos").json()
    row = next(item for item in productos if item["id"] == producto_id)
    return Decimal(str(row["stock"]))


def _emitir(
    client: TestClient, cliente_id: str, producto_id: str, pedido_id: str | None = None
) -> str:
    body: dict[str, object] = {"cliente_id": cliente_id, "items": [_item(producto_id)]}
    if pedido_id:
        body["pedido_id"] = pedido_id
    comp = client.post("/api/v1/ventas/comprobantes", json=body)
    assert comp.status_code == 201
    emitido = client.post(
        f"/api/v1/ventas/comprobantes/{comp.json()['id']}/emitir",
        json={"usar_cae_simulado": True},
    )
    assert emitido.status_code == 200
    return str(emitido.json()["id"])


def test_nota_credito_parcial_no_anula_y_devuelve_stock(client: TestClient) -> None:
    cliente_id, producto_id = _seed_cliente_producto(client, stock="10", nombre="NC parcial")
    comp_id = _emitir(client, cliente_id, producto_id)
    assert _stock(client, producto_id) == Decimal("8")

    parcial = client.post(
        f"/api/v1/ventas/comprobantes/{comp_id}/nota-credito",
        json={
            "motivo": "devolucion de una unidad",
            "items": [{"producto_id": producto_id, "cantidad": "1"}],
        },
    )
    assert parcial.status_code == 201
    assert Decimal(parcial.json()["total"]) == Decimal("100")
    assert _stock(client, producto_id) == Decimal("9")
    origen = next(
        row for row in client.get("/api/v1/ventas/comprobantes").json() if row["id"] == comp_id
    )
    assert origen["estado_fiscal"] == "emitido"
    assert Decimal(str(origen["saldo_pendiente"])) == Decimal("100")
    assert Decimal(origen["items"][0]["cantidad_acreditada"]) == Decimal("1")

    excede = client.post(
        f"/api/v1/ventas/comprobantes/{comp_id}/nota-credito",
        json={
            "motivo": "mas de lo pendiente",
            "items": [{"producto_id": producto_id, "cantidad": "2"}],
        },
    )
    assert excede.status_code == 400
    assert excede.json()["code"] == "NC_CANTIDAD_EXCEDE"
    ajeno = client.post(
        f"/api/v1/ventas/comprobantes/{comp_id}/nota-credito",
        json={
            "motivo": "producto ajeno",
            "items": [{"producto_id": "otro", "cantidad": "1"}],
        },
    )
    assert ajeno.status_code == 400
    assert ajeno.json()["code"] == "NC_ITEM_AJENO"
    assert _stock(client, producto_id) == Decimal("9")

    cierre = client.post(
        f"/api/v1/ventas/comprobantes/{comp_id}/nota-credito",
        json={
            "motivo": "devolucion del resto",
            "items": [{"producto_id": producto_id, "cantidad": "1"}],
        },
    )
    assert cierre.status_code == 201
    assert _stock(client, producto_id) == Decimal("10")
    cerrado = next(
        row for row in client.get("/api/v1/ventas/comprobantes").json() if row["id"] == comp_id
    )
    assert cerrado["estado_fiscal"] == "anulado"
    assert Decimal(str(cerrado["saldo_pendiente"])) == Decimal("0")


def test_nota_credito_parcial_desvincula_solo_el_remito_agotado(client: TestClient) -> None:
    cliente_id, producto_id = _seed_cliente_producto(client, stock="20", nombre="NC remito")
    pedido = _pedido_autorizado(client, cliente_id, producto_id)
    remito = client.post(
        "/api/v1/ventas/remitos",
        json={
            "pedido_id": pedido["id"],
            "cliente_id": cliente_id,
            "items": [_item(producto_id)],
            "total": "200",
        },
    )
    assert remito.status_code == 201
    remito_id = remito.json()["id"]
    comp_id = _emitir(client, cliente_id, producto_id, pedido["id"])
    assert _stock(client, producto_id) == Decimal("18")
    vinculo = client.post(f"/api/v1/ventas/remitos/{remito_id}/vincular/{comp_id}")
    assert vinculo.status_code == 204

    parcial = client.post(
        f"/api/v1/ventas/comprobantes/{comp_id}/nota-credito",
        json={
            "motivo": "una unidad del remito",
            "items": [{"producto_id": producto_id, "cantidad": "1"}],
        },
    )
    assert parcial.status_code == 201
    assert _stock(client, producto_id) == Decimal("19")
    remitos = client.get("/api/v1/ventas/remitos").json()
    row = next(item for item in remitos if item["id"] == remito_id)
    assert row["estado"] == "emitido"
    assert Decimal(row["items"][0]["cantidad"]) == Decimal("1")
    origen = next(
        item for item in client.get("/api/v1/ventas/comprobantes").json() if item["id"] == comp_id
    )
    assert origen["estado_fiscal"] == "emitido"
    assert origen["remito_id"] == remito_id

    cierre = client.post(
        f"/api/v1/ventas/comprobantes/{comp_id}/nota-credito",
        json={"motivo": "cierra el remito"},
    )
    assert cierre.status_code == 201
    assert _stock(client, producto_id) == Decimal("20")
    remitos = client.get("/api/v1/ventas/remitos").json()
    cerrado = next(item for item in remitos if item["id"] == remito_id)
    assert cerrado["estado"] == "stock_revertido"
    origen = next(
        item for item in client.get("/api/v1/ventas/comprobantes").json() if item["id"] == comp_id
    )
    assert origen["estado_fiscal"] == "anulado"
    assert origen["remito_id"] is None
