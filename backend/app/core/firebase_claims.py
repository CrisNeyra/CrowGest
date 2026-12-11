"""Sincroniza custom claims de Firebase Auth con el rol de negocio."""

from __future__ import annotations

from app.core.exceptions import bad_request, service_unavailable
from app.core.logging import get_logger
from app.core.rbac import ALLOWED_ROLES
from app.core.settings import Settings, get_settings

logger = get_logger(__name__)


def sync_role_claims(uid: str, role: str, settings: Settings | None = None) -> bool:
    """Setea claims `role`/`rol`. Devuelve False si auth esta deshabilitada (tests)."""

    cfg = settings or get_settings()
    if role not in ALLOWED_ROLES:
        raise bad_request(f"Rol invalido: {role}", "INVALID_ROLE")
    if not uid.strip():
        raise bad_request("uid requerido", "INVALID_UID")
    if cfg.auth_disabled:
        logger.info("Omitiendo claims Firebase (AUTH_DISABLED) uid=%s role=%s", uid, role)
        return False

    from app.core.auth import _init_firebase_if_needed

    try:
        _init_firebase_if_needed(cfg)
        from firebase_admin import auth as fb_auth

        fb_auth.set_custom_user_claims(uid, {"role": role, "rol": role})
    except Exception as exc:
        logger.exception("No se pudieron setear custom claims uid=%s", uid)
        raise service_unavailable(
            "No se pudo sincronizar el rol con Firebase Auth",
            "FIREBASE_CLAIMS_SYNC_FAILED",
        ) from exc

    logger.info("Custom claims actualizados uid=%s role=%s", uid, role)
    return True
