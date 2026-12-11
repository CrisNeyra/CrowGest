"""Tests de partida doble, IVA y estorno."""

from __future__ import annotations

from decimal import Decimal

from fastapi.testclient import TestClient


def test_asiento_desbalanceado(client: TestClient) -> None:
    plan = client.get("/api/v1/contabilidad/plan")
    assert plan.status_code == 200
    assert any(row["codigo"] == "1.1.01" for row in plan.json())

    bad = client.post(
        "/api/v1/contabilidad/asientos",
        json={
            "concepto": "desbalance",
            "lineas": [
                {"cuenta_codigo": "1.1.01", "debe": "100", "haber": "0"},
                {"cuenta_codigo": "4.1.10", "debe": "0", "haber": "50"},
            ],
        },
    )
    assert bad.status_code == 400
    assert bad.json()["code"] == "ASIENTO_DESBALANCEADO"


def test_asiento_manual_balancea(client: TestClient) -> None:
    ok = client.post(
        "/api/v1/contabilidad/asientos",
        json={
            "concepto": "ajuste caja",
            "lineas": [
                {"cuenta_codigo": "1.1.01", "debe": "10", "haber": "0"},
                {"cuenta_codigo": "4.1.10", "debe": "0", "haber": "10"},
            ],
        },
    )
    assert ok.status_code == 201
    body = ok.json()
    assert body["numero"].startswith("ASI-")
    diario = client.get("/api/v1/contabilidad/diario")
    assert diario.status_code == 200
    assert any(item["id"] == body["id"] for item in diario.json())


def test_factura_genera_asiento_con_iva_y_nc_estorna(client: TestClient) -> None:
    cli = client.post("/api/v1/maestros/clientes", json={"nombre": "Contable SA"}).json()
    prod = client.post(
        "/api/v1/maestros/productos",
        json={"nombre": "Servicio", "precio": "121", "stock": 5},
    ).json()
    pedido = client.post(
        "/api/v1/ventas/pedidos",
        json={
            "cliente_id": cli["id"],
            "items": [
                {
                    "producto_id": prod["id"],
                    "cantidad": "1",
                    "precio_unitario": "121",
                    "subtotal": "121",
                    "nombre": "Servicio",
                }
            ],
        },
    ).json()
    client.post(f"/api/v1/ventas/pedidos/{pedido['id']}/autorizar", json={})
    comp = client.post(
        "/api/v1/ventas/comprobantes",
        json={
            "cliente_id": cli["id"],
            "pedido_id": pedido["id"],
            "items": [
                {
                    "producto_id": prod["id"],
                    "cantidad": "1",
                    "precio_unitario": "121",
                    "subtotal": "121",
                    "nombre": "Servicio",
                }
            ],
        },
    ).json()
    emitido = client.post(
        f"/api/v1/ventas/comprobantes/{comp['id']}/emitir",
        json={
            "tipo_comprobante": "FB",
            "letra": "B",
            "punto_venta": 1,
            "usar_cae_simulado": True,
        },
    )
    assert emitido.status_code == 200

    asientos = client.get("/api/v1/contabilidad/asientos").json()
    venta = next(item for item in asientos if item["origen_tipo"] == "comprobante_venta")
    debe = sum(Decimal(str(lin["debe"])) for lin in venta["lineas"])
    haber = sum(Decimal(str(lin["haber"])) for lin in venta["lineas"])
    assert debe == haber
    iva_line = next(
        lin for lin in venta["lineas"] if Decimal(str(lin["haber"])) == Decimal("21.0000")
    )
    assert iva_line["cuenta_codigo"] == "2.1.20"

    iva_ventas = client.get("/api/v1/contabilidad/iva/ventas")
    assert iva_ventas.status_code == 200
    assert any(Decimal(str(row["iva"])) == Decimal("21.0000") for row in iva_ventas.json())

    nc = client.post(
        f"/api/v1/ventas/comprobantes/{emitido.json()['id']}/nota-credito",
        json={"motivo": "anulacion contable"},
    )
    assert nc.status_code == 201
    asientos_nc = client.get("/api/v1/contabilidad/asientos").json()
    assert any(item["es_estorno"] for item in asientos_nc)

    mayor = client.get("/api/v1/contabilidad/mayor", params={"cuenta": "1.1.10"})
    assert mayor.status_code == 200
    balance = client.get("/api/v1/contabilidad/balance")
    assert balance.status_code == 200
    deudores = next(row for row in balance.json() if row["codigo"] == "1.1.10")
    assert Decimal(str(deudores["saldo"])) == Decimal("0")
