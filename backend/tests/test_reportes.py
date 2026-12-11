from datetime import date, timedelta
from decimal import Decimal

from fastapi.testclient import TestClient


def test_smtp_status_indica_no_configurado(client: TestClient) -> None:
    resp = client.get("/api/v1/utilitarios/smtp-status")
    assert resp.status_code == 200
    body = resp.json()
    assert body["configured"] is False
    assert "mailto" in body["detail"].lower() or "smtp" in body["detail"].lower()


def test_reportes_resumen_y_filtro_fecha(client: TestClient) -> None:
    client.post("/api/v1/maestros/clientes", json={"nombre": "Reporte"})
    vacio = client.get("/api/v1/reportes/ventas/resumen")
    assert vacio.status_code == 200
    futuro = date.today() + timedelta(days=30)
    filtrado = client.get(
        "/api/v1/reportes/ventas/resumen",
        params={"fecha_desde": futuro.isoformat(), "fecha_hasta": futuro.isoformat()},
    )
    assert filtrado.status_code == 200
    assert filtrado.json()["total_comprobantes"] == 0
    maestros = client.get("/api/v1/reportes/maestros/resumen")
    assert maestros.json()["clientes"] >= 1
    comisiones = client.get("/api/v1/reportes/comisiones", params={"limit": 10})
    assert comisiones.status_code == 200
    assert isinstance(comisiones.json(), list)


def _emitir_con_vendedor(client: TestClient, pct: str = "10") -> dict[str, str]:
    vendedor = client.post(
        "/api/v1/maestros/vendedores",
        json={"nombre": "Ana", "comision_porcentaje": pct},
    ).json()
    cli = client.post("/api/v1/maestros/clientes", json={"nombre": "Cli Comision"}).json()
    prod = client.post(
        "/api/v1/maestros/productos",
        json={"nombre": "Item", "precio": "1000", "stock": 10},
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
                    "nombre": "Item",
                }
            ],
            "metadata": {"vendedorId": vendedor["id"]},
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
                    "precio_unitario": "1000",
                    "subtotal": "1000",
                    "nombre": "Item",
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
    return {
        "vendedor_id": vendedor["id"],
        "cliente_id": cli["id"],
        "comprobante_id": emitido["id"],
    }


def test_comisiones_facturado_y_cobrado(client: TestClient) -> None:
    ids = _emitir_con_vendedor(client)
    facturado = client.get(
        "/api/v1/reportes/comisiones",
        params={"modo": "facturado", "vendedor_id": ids["vendedor_id"]},
    )
    assert facturado.status_code == 200
    row = facturado.json()[0]
    assert Decimal(str(row["base_facturada"])) == Decimal("1000")
    assert Decimal(str(row["comision"])) == Decimal("100")

    pago = client.post(
        "/api/v1/tesoreria/pagos",
        json={
            "cliente_id": ids["cliente_id"],
            "comprobante_id": ids["comprobante_id"],
            "monto": "400",
            "metodo": "efectivo",
        },
    )
    assert pago.status_code == 201
    cobrado = client.get(
        "/api/v1/reportes/comisiones",
        params={"modo": "cobrado", "vendedor_id": ids["vendedor_id"]},
    ).json()[0]
    assert Decimal(str(cobrado["base_cobrada"])) == Decimal("400")
    assert Decimal(str(cobrado["comision"])) == Decimal("40")
    assert Decimal(str(cobrado["base_sin_acreditar"])) == Decimal("400")

    cuenta = client.post(
        "/api/v1/tesoreria/cuentas",
        json={"nombre": "Banco", "tipo": "banco", "saldo": "0"},
    ).json()
    mov = client.post(
        "/api/v1/tesoreria/movimientos",
        json={
            "cuenta_id": cuenta["id"],
            "tipo": "ingreso",
            "monto": "400",
            "referencia": pago.json()["id"],
        },
    ).json()
    client.post(
        f"/api/v1/tesoreria/movimientos/{mov['id']}/conciliar",
        json={"conciliado": True},
    )
    acreditado = client.get(
        "/api/v1/reportes/comisiones",
        params={"modo": "acreditado", "vendedor_id": ids["vendedor_id"]},
    ).json()[0]
    assert Decimal(str(acreditado["base_acreditada"])) == Decimal("400")
    assert Decimal(str(acreditado["comision"])) == Decimal("40")

    detalle = client.get(
        "/api/v1/reportes/comisiones/detalle",
        params={"vendedor_id": ids["vendedor_id"], "modo": "facturado"},
    )
    assert detalle.status_code == 200
    assert len(detalle.json()) == 1


def test_export_csv_xlsx_pdf_y_tabla(client: TestClient) -> None:
    _emitir_con_vendedor(client)
    tabla = client.get("/api/v1/reportes/tablas/ventas_cliente")
    assert tabla.status_code == 200
    assert tabla.json()["rows"]
    csv_resp = client.get(
        "/api/v1/reportes/export",
        params={"tipo": "comisiones", "formato": "csv"},
    )
    assert csv_resp.status_code == 200
    assert b"Vendedor" in csv_resp.content
    xlsx = client.get(
        "/api/v1/reportes/export",
        params={"tipo": "ventas_cliente", "formato": "xlsx"},
    )
    assert xlsx.status_code == 200
    assert xlsx.content[:2] == b"PK"
    pdf = client.get("/api/v1/reportes/export", params={"tipo": "pedidos_estado", "formato": "pdf"})
    assert pdf.status_code == 200
    assert pdf.content.startswith(b"%PDF")
    bad = client.get("/api/v1/reportes/tablas/no_existe")
    assert bad.status_code == 400
