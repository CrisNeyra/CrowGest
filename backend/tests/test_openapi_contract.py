def test_openapi_exposes_domain_contracts(client) -> None:
    payload = client.get("/api/v1/openapi.json").json()
    paths = payload["paths"]
    assert "/api/v1/compras/comprobantes/extraer" in paths
    assert "/api/v1/tesoreria/pagos/{pago_id}/anular" in paths
    assert "/api/v1/ctacte/movimientos" in paths
