"""Verificacion de JWT de Firebase y dependencia get_current_user."""

from __future__ import annotations

import json
import threading
from dataclasses import dataclass
from typing import Any

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.exceptions import AppError
from app.core.logging import get_logger
from app.core.rbac import permissions_for_role, permissions_from_claims
from app.core.settings import Settings, get_settings

logger = get_logger(__name__)

_firebase_lock = threading.Lock()
_firebase_initialized = False
bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True, slots=True)
class CurrentUser:
    """Representacion del usuario autenticado."""

    uid: str
    email: str | None = None
    name: str | None = None
    claims: dict[str, Any] | None = None
    permissions: tuple[str, ...] = ()


def _init_firebase_if_needed(settings: Settings) -> None:
    """Inicializa firebase_admin una unica vez en forma lazy."""

    global _firebase_initialized

    if _firebase_initialized or settings.auth_disabled:
        return

    with _firebase_lock:
        if _firebase_initialized:
            return

        try:
            import firebase_admin
            from firebase_admin import credentials
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError("firebase-admin no esta instalado") from exc

        if settings.firebase_credentials_json is None:
            logger.warning(
                "FIREBASE_CREDENTIALS_JSON no configurado; usando credenciales por defecto"
            )
            firebase_admin.initialize_app()
        else:
            cred = _credential_from_setting(settings.firebase_credentials_json, credentials)
            firebase_admin.initialize_app(cred)

        _firebase_initialized = True
        logger.info("firebase_admin inicializado")


def _credential_from_setting(value: str, credentials: Any) -> Any:
    """Arma la credencial desde JSON inline, JSON doblemente codificado o una ruta."""

    text = value.strip().lstrip("\ufeff")
    if not text:
        raise ValueError("FIREBASE_CREDENTIALS_JSON vacio")
    if text[0] in '{["':
        parsed: object = json.loads(text)
        if isinstance(parsed, str):
            parsed = json.loads(parsed)
        if not isinstance(parsed, dict):
            raise ValueError("FIREBASE_CREDENTIALS_JSON debe ser un objeto")
        return credentials.Certificate(parsed)
    return credentials.Certificate(text)


def _verify_token(token: str, settings: Settings) -> CurrentUser:
    try:
        _init_firebase_if_needed(settings)
    except Exception as exc:
        # El mensaje de la excepcion puede incluir la credencial: no se registra.
        logger.error("No se pudo inicializar Firebase Auth: %s", type(exc).__name__)
        raise AppError(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "No se pudo validar la sesion",
            "FIREBASE_AUTH_UNAVAILABLE",
        ) from exc

    from firebase_admin import auth as fb_auth

    try:
        decoded = fb_auth.verify_id_token(token, check_revoked=True)
    except Exception as exc:
        logger.info("Token Firebase invalido: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales invalidas",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    uid = decoded.get("uid") or decoded.get("user_id")
    if not isinstance(uid, str):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token sin uid",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return CurrentUser(
        uid=uid,
        email=decoded.get("email"),
        name=decoded.get("name"),
        claims=decoded,
        permissions=permissions_from_claims(decoded),
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    settings: Settings = Depends(get_settings),
) -> CurrentUser:
    """Dependencia FastAPI que devuelve el usuario autenticado.

    En modo `auth_disabled=True` (solo ENVIRONMENT=test) devuelve un usuario stub.
    En produccion exige un Bearer token valido emitido por Firebase Auth.
    """

    if settings.auth_disabled:
        return CurrentUser(
            uid="dev-user",
            email="dev@crowgest.local",
            name="Dev User",
            permissions=("*",),
        )

    token = None
    if credentials is not None and credentials.scheme.lower() == "bearer":
        token = credentials.credentials
    if (
        token
        and settings.demo_access_token
        and token == settings.demo_access_token
        and settings.environment in ("test", "development")
    ):
        return CurrentUser(
            uid="demo-local-user",
            email="demo@crowgest.local",
            name="Demo",
            permissions=permissions_for_role("supervisor"),
        )

    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Falta header Authorization: Bearer <token>",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return _verify_token(credentials.credentials, settings)
