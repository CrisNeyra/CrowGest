from decimal import Decimal

from fastapi.testclient import TestClient


def test_pago_actualiza_saldo_pendiente(client: TestClient) -> None:
    cli = client.post("/api/v1/maestros/clientes", json={"nombre": "Pagador"}).json()
    prod = client.post(
        "/api/v1/maestros/productos",
        json={"nombre": "X", "precio": "100", "stock": 5},
    ).json()
    pedido = client.post(
        "/api/v1/ventas/pedidos",
        json={
            "cliente_id": cli["id"],
            "items": [
                {
                    "producto_id": prod["id"],
                    "cantidad": "1",
                    "precio_unitario": "100",
                    "subtotal": "100",
                    "nombre": "X",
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
                    "precio_unitario": "100",
                    "subtotal": "100",
                    "nombre": "X",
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
    ).json()
    assert Decimal(str(emitido["saldo_pendiente"])) == Decimal("100")

    pago = client.post(
        "/api/v1/tesoreria/pagos",
        json={
            "cliente_id": cli["id"],
            "comprobante_id": emitido["id"],
            "monto": "40",
            "metodo": "efectivo",
        },
    )
    assert pago.status_code == 201
    movimientos = client.get("/api/v1/tesoreria/movimientos").json()
    assert any(item["referencia"] == pago.json()["id"] for item in movimientos)
    cuentas = client.get("/api/v1/tesoreria/cuentas").json()
    caja = next(item for item in cuentas if item["nombre"] == "Caja")
    assert Decimal(str(caja["saldo"])) == Decimal("40")
    listed = client.get("/api/v1/ventas/comprobantes").json()
    row = next(item for item in listed if item["id"] == emitido["id"])
    assert Decimal(str(row["saldo_pendiente"])) == Decimal("60")

    dual = client.post(
        "/api/v1/tesoreria/pagos",
        json={
            "cliente_id": cli["id"],
            "proveedor_id": "x",
            "monto": "1",
            "metodo": "efectivo",
        },
    )
    assert dual.status_code == 400

    nc = client.post(
        f"/api/v1/ventas/comprobantes/{emitido['id']}/nota-credito",
        json={"motivo": "ajuste saldo parcial"},
    )
    assert nc.status_code == 201
    listed_nc = client.get("/api/v1/ventas/comprobantes").json()
    origen = next(item for item in listed_nc if item["id"] == emitido["id"])
    assert Decimal(str(origen["saldo_pendiente"])) == Decimal("0")
    assert origen["estado_fiscal"] == "anulado"


def test_anular_pago_restaura_saldo(client: TestClient) -> None:
    cli = client.post("/api/v1/maestros/clientes", json={"nombre": "Anula"}).json()
    prod = client.post(
        "/api/v1/maestros/productos",
        json={"nombre": "Y", "precio": "80", "stock": 3},
    ).json()
    pedido = client.post(
        "/api/v1/ventas/pedidos",
        json={
            "cliente_id": cli["id"],
            "items": [
                {
                    "producto_id": prod["id"],
                    "cantidad": "1",
                    "precio_unitario": "80",
                    "subtotal": "80",
                    "nombre": "Y",
                }
            ],
        },
    ).json()
    client.post(f"/api/v1/ventas/pedidos/{pedido['id']}/autorizar", json={})
    comp = client.post(
        "/api/v1/ventas/comprobantes",
        json={
            "cliente_id": cli["id"],
            "items": [
                {
                    "producto_id": prod["id"],
                    "cantidad": "1",
                    "precio_unitario": "80",
                    "subtotal": "80",
                    "nombre": "Y",
                }
            ],
        },
    ).json()
    emitido = client.post(
        f"/api/v1/ventas/comprobantes/{comp['id']}/emitir",
        json={"usar_cae_simulado": True},
    ).json()
    pago = client.post(
        "/api/v1/tesoreria/pagos",
        json={
            "cliente_id": cli["id"],
            "comprobante_id": emitido["id"],
            "monto": "30",
            "metodo": "transferencia",
        },
    ).json()
    anulado = client.post(f"/api/v1/tesoreria/pagos/{pago['id']}/anular")
    assert anulado.status_code == 200
    assert anulado.json()["estado"] == "anulado"
    listed = client.get("/api/v1/ventas/comprobantes").json()
    row = next(item for item in listed if item["id"] == emitido["id"])
    assert Decimal(str(row["saldo_pendiente"])) == Decimal("80")
    again = client.post(f"/api/v1/tesoreria/pagos/{pago['id']}/anular")
    assert again.status_code == 400


def test_cuenta_se_desactiva_por_api(client: TestClient) -> None:
    cuenta = client.post(
        "/api/v1/tesoreria/cuentas",
        json={"nombre": "Caja chica", "tipo": "caja", "saldo": "0"},
    )
    assert cuenta.status_code == 201
    actualizada = client.patch(
        f"/api/v1/tesoreria/cuentas/{cuenta.json()['id']}",
        json={"activa": False},
    )
    assert actualizada.status_code == 200
    assert actualizada.json()["activa"] is False


def test_conciliar_movimiento_toggle(client: TestClient) -> None:
    cuenta = client.post(
        "/api/v1/tesoreria/cuentas",
        json={"nombre": "Caja", "tipo": "caja", "saldo": "10"},
    ).json()
    mov = client.post(
        "/api/v1/tesoreria/movimientos",
        json={"cuenta_id": cuenta["id"], "tipo": "egreso", "monto": "3", "concepto": "gasto"},
    ).json()
    on = client.post(
        f"/api/v1/tesoreria/movimientos/{mov['id']}/conciliar",
        json={"conciliado": True},
    )
    assert on.json()["conciliado"] is True
    off = client.post(
        f"/api/v1/tesoreria/movimientos/{mov['id']}/conciliar",
        json={"conciliado": False},
    )
    assert off.json()["conciliado"] is False
    bad = client.post(
        "/api/v1/tesoreria/movimientos",
        json={"cuenta_id": cuenta["id"], "tipo": "otro", "monto": "1", "concepto": "x"},
    )
    assert bad.status_code == 400


def test_pago_excede_saldo_comprobante(client: TestClient) -> None:
    cli = client.post("/api/v1/maestros/clientes", json={"nombre": "Exceso"}).json()
    prod = client.post(
        "/api/v1/maestros/productos",
        json={"nombre": "Z", "precio": "10", "stock": 2},
    ).json()
    pedido = client.post(
        "/api/v1/ventas/pedidos",
        json={
            "cliente_id": cli["id"],
            "items": [
                {
                    "producto_id": prod["id"],
                    "cantidad": "1",
                    "precio_unitario": "10",
                    "subtotal": "10",
                    "nombre": "Z",
                }
            ],
        },
    ).json()
    client.post(f"/api/v1/ventas/pedidos/{pedido['id']}/autorizar", json={})
    comp = client.post(
        "/api/v1/ventas/comprobantes",
        json={
            "cliente_id": cli["id"],
            "items": [
                {
                    "producto_id": prod["id"],
                    "cantidad": "1",
                    "precio_unitario": "10",
                    "subtotal": "10",
                    "nombre": "Z",
                }
            ],
        },
    ).json()
    emitido = client.post(
        f"/api/v1/ventas/comprobantes/{comp['id']}/emitir",
        json={"usar_cae_simulado": True},
    ).json()
    overflow = client.post(
        "/api/v1/tesoreria/pagos",
        json={
            "cliente_id": cli["id"],
            "comprobante_id": emitido["id"],
            "monto": "99",
            "metodo": "efectivo",
        },
    )
    assert overflow.status_code == 400
    assert overflow.json()["code"] == "SALDO_EXCEDIDO"
    ajeno = client.post(
        "/api/v1/tesoreria/pagos",
        json={
            "cliente_id": "otro-cliente",
            "comprobante_id": emitido["id"],
            "monto": "1",
            "metodo": "efectivo",
        },
    )
    assert ajeno.status_code == 400
    assert ajeno.json()["code"] == "CLIENTE_MISMATCH"

    nc = client.post(
        f"/api/v1/ventas/comprobantes/{emitido['id']}/nota-credito",
        json={"motivo": "ajuste saldo parcial"},
    )
    assert nc.status_code == 201
    listed_nc = client.get("/api/v1/ventas/comprobantes").json()
    origen = next(item for item in listed_nc if item["id"] == emitido["id"])
    assert Decimal(str(origen["saldo_pendiente"])) == Decimal("0")
    assert origen["estado_fiscal"] == "anulado"


def test_importacion_bancaria_concilia(client: TestClient) -> None:
    cuenta = client.post(
        "/api/v1/tesoreria/cuentas",
        json={"nombre": "Banco", "tipo": "banco", "saldo": "0"},
    ).json()
    mov = client.post(
        "/api/v1/tesoreria/movimientos",
        json={
            "cuenta_id": cuenta["id"],
            "tipo": "ingreso",
            "monto": "100",
            "concepto": "transferencia",
        },
    ).json()
    imp = client.post(
        "/api/v1/tesoreria/importaciones",
        json={
            "cuenta_id": cuenta["id"],
            "file_name": "extracto.csv",
            "rows": [
                {
                    "selected": True,
                    "suggestedMovimientoId": mov["id"],
                    "montoBanco": 100,
                }
            ],
        },
    )
    assert imp.status_code == 201
    assert imp.json()["conciliadas"] == 1
    movimientos = client.get("/api/v1/tesoreria/movimientos").json()
    row = next(item for item in movimientos if item["id"] == mov["id"])
    assert row["conciliado"] is True


def test_permissions_star_claim_ignored() -> None:
    from app.core.rbac import permissions_from_claims

    assert "*" not in permissions_from_claims({"permissions": ["*"]})
    assert "orders:create" in permissions_from_claims(
        {"role": "vendedor", "permissions": ["*"]}
    )
