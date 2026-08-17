from decimal import Decimal

from fastapi.testclient import TestClient

from app.core.auth import CurrentUser, get_current_user
from app.core.db import SessionLocal
from app.core.rbac import has_permission, permissions_for_role, permissions_from_claims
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


def test_authorize_forbidden_without_permission(client: TestClient) -> None:
    def _no_perms() -> CurrentUser:
        return CurrentUser(uid="x", email="x@test.com", permissions=("orders:create",))

    client.app.dependency_overrides[get_current_user] = _no_perms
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
    auth = client.post(f"/api/v1/ventas/pedidos/{pedido.json()['id']}/autorizar", json={})
    assert auth.status_code == 403
    client.app.dependency_overrides.clear()


def test_customer_saldo_after_pago(client: TestClient) -> None:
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
