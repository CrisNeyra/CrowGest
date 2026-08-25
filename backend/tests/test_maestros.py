"""Tests del modulo maestros."""

from __future__ import annotations

from decimal import Decimal

from fastapi.testclient import TestClient


def test_crud_cliente(client: TestClient) -> None:
    create = client.post(
        "/api/v1/maestros/clientes",
        json={"nombre": "Acme SA", "email": "acme@test.com", "cuit": "20-12345678-6"},
    )
    assert create.status_code == 201
    body = create.json()
    assert body["nombre"] == "Acme SA"
    assert body["cuit"] == "20123456786"
    assert body["saldo"] == "0.0000"

    listed = client.get("/api/v1/maestros/clientes")
    assert listed.status_code == 200
    assert len(listed.json()) == 1

    cid = body["id"]
    updated = client.patch(
        f"/api/v1/maestros/clientes/{cid}",
        json={"telefono": "1111-2222"},
    )
    assert updated.status_code == 200
    assert updated.json()["telefono"] == "1111-2222"

    deleted = client.delete(f"/api/v1/maestros/clientes/{cid}")
    assert deleted.status_code == 204


def test_cliente_cuit_invalido(client: TestClient) -> None:
    create = client.post(
        "/api/v1/maestros/clientes",
        json={"nombre": "Bad CUIT", "cuit": "20123456780"},
    )
    assert create.status_code == 422


def test_smtp_no_configurado(client: TestClient) -> None:
    resp = client.post(
        "/api/v1/utilitarios/enviar-email",
        json={"to": "a@b.com", "subject": "Hola", "body": "Texto"},
    )
    assert resp.status_code == 503
    assert resp.json()["detail"]["code"] == "SMTP_NOT_CONFIGURED"


def test_crud_producto(client: TestClient) -> None:
    create = client.post(
        "/api/v1/maestros/productos",
        json={"nombre": "Tornillo", "precio": "10.50", "stock": 100},
    )
    assert create.status_code == 201
    assert Decimal(str(create.json()["stock"])) == Decimal("100")


def test_crud_proveedor(client: TestClient) -> None:
    create = client.post(
        "/api/v1/maestros/proveedores",
        json={
            "nombre": "Proveedor X",
            "contacto": "Juan",
            "banco": "Nación",
            "cbu": "0000000000000000000000",
        },
    )
    assert create.status_code == 201
    assert create.json()["contacto"] == "Juan"
    assert create.json()["cbu"] == "0000000000000000000000"


def test_cliente_not_found(client: TestClient) -> None:
    updated = client.patch(
        "/api/v1/maestros/clientes/no-existe",
        json={"telefono": "1111"},
    )
    assert updated.status_code == 404
    assert updated.json()["detail"]["code"] == "CUSTOMER_NOT_FOUND"


def test_crud_vendedor(client: TestClient) -> None:
    create = client.post(
        "/api/v1/maestros/vendedores",
        json={"nombre": "Ana", "comision_porcentaje": "5.5"},
    )
    assert create.status_code == 201
    body = create.json()
    assert body["nombre"] == "Ana"
    vid = body["id"]
    listed = client.get("/api/v1/maestros/vendedores")
    assert listed.status_code == 200
    assert any(item["id"] == vid for item in listed.json())
    updated = client.patch(
        f"/api/v1/maestros/vendedores/{vid}",
        json={"telefono": "111"},
    )
    assert updated.status_code == 200
    assert updated.json()["telefono"] == "111"
    deleted = client.delete(f"/api/v1/maestros/vendedores/{vid}")
    assert deleted.status_code == 204


def test_producto_update_parcial(client: TestClient) -> None:
    create = client.post(
        "/api/v1/maestros/productos",
        json={"nombre": "Cable", "precio": "5", "stock": 10},
    )
    pid = create.json()["id"]
    updated = client.patch(
        f"/api/v1/maestros/productos/{pid}",
        json={"stock_minimo": 3},
    )
    assert updated.status_code == 200
    assert Decimal(str(updated.json()["stock_minimo"])) == Decimal("3")
    assert updated.json()["nombre"] == "Cable"
