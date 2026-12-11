from decimal import Decimal

from fastapi.testclient import TestClient

from app.core.auth import CurrentUser, get_current_user
from app.core.db import SessionLocal
from app.core.rbac import (
    ALLOWED_ROLES,
    ROLE_PERMISSIONS,
    has_permission,
    permissions_for_role,
    permissions_from_claims,
)
from app.modules.ctacte.service import apply_customer_saldo


def test_has_permission_wildcard() -> None:
    assert has_permission(("*",), "orders:authorize")
    assert has_permission(("orders:*",), "orders:authorize")
    assert not has_permission(("orders:create",), "orders:authorize")


def test_permissions_from_claims_role() -> None:
    assert "*" in permissions_from_claims({"role": "admin"})
    assert "orders:create" in permissions_from_claims({"rol": "vendedor"})
    assert permissions_from_claims({}) == ()


def test_permissions_for_role_unknown() -> None:
    assert permissions_for_role("desconocido") == ()


def test_allowed_roles_alineados_al_mapa() -> None:
    assert set(ALLOWED_ROLES) == set(ROLE_PERMISSIONS)


def test_authorize_forbidden_without_permission(client: TestClient) -> None:
    def _vendedor() -> CurrentUser:
        return CurrentUser(
            uid="x",
            email="x@test.com",
            permissions=("orders:create", "maestros:read"),
        )

    def _writer() -> CurrentUser:
        return CurrentUser(
            uid="w",
            email="w@test.com",
            permissions=("maestros:write", "maestros:read", "orders:create"),
        )

    client.app.dependency_overrides[get_current_user] = _writer
    created = client.post("/api/v1/maestros/clientes", json={"nombre": "Cli"})
    prod = client.post(
        "/api/v1/maestros/productos",
        json={"nombre": "Prod", "precio": "10", "stock": 5},
    )
    pedido = client.post(
        "/api/v1/ventas/pedidos",
        json={
            "cliente_id": created.json()["id"],
            "cliente_nombre": "Cli",
            "items": [
                {
                    "producto_id": prod.json()["id"],
                    "cantidad": "1",
                    "precio_unitario": "10",
                    "subtotal": "99",
                    "nombre": "Prod",
                }
            ],
        },
    )
    client.app.dependency_overrides[get_current_user] = _vendedor
    auth = client.post(f"/api/v1/ventas/pedidos/{pedido.json()['id']}/autorizar", json={})
    assert auth.status_code == 403
    forbidden_maestro = client.post("/api/v1/maestros/clientes", json={"nombre": "X"})
    assert forbidden_maestro.status_code == 403
    forbidden_reportes = client.get("/api/v1/reportes/ventas/resumen")
    assert forbidden_reportes.status_code == 403
    forbidden_compras = client.get("/api/v1/compras/ordenes")
    assert forbidden_compras.status_code == 403
    forbidden_stock = client.get("/api/v1/inventario/movimientos")
    assert forbidden_stock.status_code == 403
    listed_pedidos = client.get("/api/v1/ventas/pedidos")
    assert listed_pedidos.status_code == 200
    client.app.dependency_overrides.clear()


def test_maestros_write_and_stock_patch_rejected(client: TestClient) -> None:
    def _vendedor() -> CurrentUser:
        return CurrentUser(uid="v", permissions=("orders:create", "maestros:read"))

    client.app.dependency_overrides[get_current_user] = _vendedor
    assert client.post("/api/v1/maestros/clientes", json={"nombre": "No"}).status_code == 403
    client.app.dependency_overrides.clear()

    created = client.post(
        "/api/v1/maestros/productos",
        json={"nombre": "P", "precio": "1", "stock": 10},
    )
    pid = created.json()["id"]
    patched = client.patch(f"/api/v1/maestros/productos/{pid}", json={"stock": 999, "nombre": "P2"})
    assert patched.status_code == 200
    assert Decimal(str(patched.json()["stock"])) == Decimal("10")
    assert patched.json()["nombre"] == "P2"


def test_nota_credito_forbidden_without_fiscal(client: TestClient) -> None:
    def _no_fiscal() -> CurrentUser:
        return CurrentUser(
            uid="v",
            permissions=("invoices:create", "maestros:read", "orders:create"),
        )

    created = client.post("/api/v1/maestros/clientes", json={"nombre": "C"})
    prod = client.post(
        "/api/v1/maestros/productos",
        json={"nombre": "P", "precio": "10", "stock": 5},
    )
    pedido = client.post(
        "/api/v1/ventas/pedidos",
        json={
            "cliente_id": created.json()["id"],
            "items": [
                {
                    "producto_id": prod.json()["id"],
                    "cantidad": "1",
                    "precio_unitario": "10",
                    "subtotal": "10",
                    "nombre": "P",
                }
            ],
        },
    )
    client.post(f"/api/v1/ventas/pedidos/{pedido.json()['id']}/autorizar", json={})
    comp = client.post(
        "/api/v1/ventas/comprobantes",
        json={
            "cliente_id": created.json()["id"],
            "items": [
                {
                    "producto_id": prod.json()["id"],
                    "cantidad": "1",
                    "precio_unitario": "10",
                    "subtotal": "10",
                    "nombre": "P",
                }
            ],
        },
    )
    emitido = client.post(
        f"/api/v1/ventas/comprobantes/{comp.json()['id']}/emitir",
        json={
            "tipo_comprobante": "FB",
            "letra": "B",
            "punto_venta": 1,
            "usar_cae_simulado": True,
        },
    )
    client.app.dependency_overrides[get_current_user] = _no_fiscal
    nc = client.post(
        f"/api/v1/ventas/comprobantes/{emitido.json()['id']}/nota-credito",
        json={"motivo": "x"},
    )
    assert nc.status_code == 403
    client.app.dependency_overrides.clear()
    created = client.post("/api/v1/maestros/clientes", json={"nombre": "Deudor"})
    cid = created.json()["id"]
    db = SessionLocal()
    try:
        apply_customer_saldo(db, cid, Decimal("100"))
        db.commit()
    finally:
        db.close()

    pago = client.post(
        "/api/v1/tesoreria/pagos",
        json={"cliente_id": cid, "monto": "40", "metodo": "transferencia"},
    )
    assert pago.status_code == 201
    listed = client.get("/api/v1/ctacte/clientes")
    row = next(item for item in listed.json() if item["id"] == cid)
    assert Decimal(str(row["saldo"])) == Decimal("60")
