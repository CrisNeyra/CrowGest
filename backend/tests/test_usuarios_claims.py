def test_usuario_actual_en_auth_deshabilitado(client) -> None:
    resp = client.get("/api/v1/usuarios/me")
    assert resp.status_code == 200
    body = resp.json()
    assert body["rol"] == "admin"
    assert "*" in body["permissions"]


def test_listar_usuarios_sin_firebase(client) -> None:
    resp = client.get("/api/v1/usuarios")
    assert resp.status_code == 200
    assert resp.json()["fuente"] == "no_disponible"
    assert resp.json()["usuarios"] == []


def test_asignar_rol_ok_sin_firebase(client) -> None:
    resp = client.patch("/api/v1/usuarios/uid-123/rol", json={"rol": "supervisor"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["uid"] == "uid-123"
    assert body["rol"] == "supervisor"
    assert body["claims_synced"] is False


def test_asignar_rol_invalido(client) -> None:
    resp = client.patch("/api/v1/usuarios/uid-123/rol", json={"rol": "hacker"})
    assert resp.status_code == 400
    assert resp.json()["code"] == "INVALID_ROLE"
