"""Comisiones paginadas con totales de todo el universo, no de la página."""

from datetime import date, timedelta
from decimal import Decimal

from fastapi.testclient import TestClient


def _vender(client: TestClient, nombre: str, pct: str) -> str:
    vendedor = client.post(
        "/api/v1/maestros/vendedores",
        json={"nombre": nombre, "comision_porcentaje": pct},
    ).json()
    cli = client.post("/api/v1/maestros/clientes", json={"nombre": f"Cli {nombre}"}).json()
    prod = client.post(
        "/api/v1/maestros/productos",
        json={"nombre": f"Item {nombre}", "precio": "1000", "stock": 5},
    ).json()
    pedido = client.post(
        "/api/v1/ventas/pedidos",
        json={
            "cliente_id": cli["id"],
            "items": [
                {
                    "producto_id": prod["id"],
                    "cantidad": "1",
                    "precio_unitario": "1000",
                    "subtotal": "1000",
                    "nombre": f"Item {nombre}",
                }
            ],
            "metadata": {"vendedorId": vendedor["id"]},
        },
    ).json()
    assert (
        client.post(f"/api/v1/ventas/pedidos/{pedido['id']}/autorizar", json={}).status_code == 200
    )
    comp = client.post(
        "/api/v1/ventas/comprobantes",
        json={
            "cliente_id": cli["id"],
            "pedido_id": pedido["id"],
            "items": [
                {
                    "producto_id": prod["id"],
                    "cantidad": "1",
                    "precio_unitario": "1000",
                    "subtotal": "1000",
                    "nombre": f"Item {nombre}",
                }
            ],
        },
    ).json()
    emitido = client.post(
        f"/api/v1/ventas/comprobantes/{comp['id']}/emitir",
        json={"usar_cae_simulado": True},
    )
    assert emitido.status_code == 200
    return str(vendedor["id"])


def test_comisiones_pagina_y_total_de_todo_el_periodo(client: TestClient) -> None:
    _vender(client, "Ana", "10")
    _vender(client, "Beto", "5")
    pagina = client.get(
        "/api/v1/comisiones",
        params={"modo": "facturado", "page": 1, "page_size": 1},
    )
    assert pagina.status_code == 200
    cuerpo = pagina.json()
    assert cuerpo["total"] == 2
    assert len(cuerpo["items"]) == 1
    assert Decimal(str(cuerpo["totales"]["base_facturada"])) == Decimal("2000")
    assert Decimal(str(cuerpo["totales"]["comision"])) == Decimal("150")
    assert Decimal(str(cuerpo["totales"]["base_productos"])) == Decimal("2000")

    segunda = client.get(
        "/api/v1/comisiones",
        params={"modo": "facturado", "page": 2, "page_size": 1},
    ).json()
    assert len(segunda["items"]) == 1
    assert segunda["items"][0]["vendedor_id"] != cuerpo["items"][0]["vendedor_id"]
    assert Decimal(str(segunda["totales"]["comision"])) == Decimal("150")

    futuro = (date.today() + timedelta(days=30)).isoformat()
    vacio = client.get(
        "/api/v1/comisiones",
        params={"fecha_desde": futuro, "fecha_hasta": futuro},
    )
    assert vacio.status_code == 200
    assert vacio.json()["total"] == 0
    assert Decimal(str(vacio.json()["totales"]["comision"])) == Decimal("0")
