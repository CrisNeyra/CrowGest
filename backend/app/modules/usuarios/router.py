"""API para asignar roles (custom claims Firebase)."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.core.auth import CurrentUser, get_current_user
from app.core.firebase_claims import sync_role_claims
from app.core.logging import get_logger
from app.core.permissions import require_permission
from app.core.rbac import ALLOWED_ROLES
from app.core.settings import Settings, get_settings
from app.modules.usuarios.schemas import (
    UserRoleReadSchema,
    UserRoleUpdateSchema,
    UsuarioActualSchema,
    UsuarioListItemSchema,
    UsuarioListSchema,
    parse_role,
)

logger = get_logger(__name__)

router = APIRouter(prefix="/usuarios", tags=["usuarios"])


def _rol_de(user: CurrentUser) -> str:
    if user.permissions == ("*",):
        return "admin"
    claims = user.claims or {}
    raw = claims.get("role") or claims.get("rol")
    if isinstance(raw, str) and raw.lower() in ALLOWED_ROLES:
        return raw.lower()
    if user.uid == "demo-local-user":
        return "supervisor"
    return "vendedor"


@router.get("/me", response_model=UsuarioActualSchema)
def usuario_actual(user: CurrentUser = Depends(get_current_user)) -> UsuarioActualSchema:
    return UsuarioActualSchema(
        uid=user.uid,
        email=user.email,
        nombre=user.name,
        rol=_rol_de(user),
        permissions=list(user.permissions),
    )


@router.get("", response_model=UsuarioListSchema)
def listar_usuarios(
    _user: CurrentUser = Depends(require_permission("users:manage")),
    settings: Settings = Depends(get_settings),
) -> UsuarioListSchema:
    if settings.auth_disabled or not settings.firebase_credentials_json:
        return UsuarioListSchema(fuente="no_disponible", usuarios=[])
    try:
        from firebase_admin import auth as fb_auth  # noqa: PLC0415

        page = fb_auth.list_users()
    except Exception as exc:
        logger.info("No se pudo listar usuarios de Firebase: %s", exc)
        return UsuarioListSchema(fuente="no_disponible", usuarios=[])
    items: list[UsuarioListItemSchema] = []
    for record in page.users:
        claims = record.custom_claims or {}
        raw = claims.get("role") or claims.get("rol") or "vendedor"
        rol = raw if isinstance(raw, str) and raw.lower() in ALLOWED_ROLES else "vendedor"
        items.append(
            UsuarioListItemSchema(
                uid=record.uid,
                email=record.email,
                nombre=record.display_name,
                rol=rol.lower() if isinstance(raw, str) else "vendedor",
            )
        )
    return UsuarioListSchema(fuente="firebase", usuarios=items)


@router.patch("/{uid}/rol", response_model=UserRoleReadSchema)
def asignar_rol(
    uid: str,
    data: UserRoleUpdateSchema,
    _user: CurrentUser = Depends(require_permission("users:manage")),
    settings: Settings = Depends(get_settings),
) -> UserRoleReadSchema:
    rol = parse_role(data.rol)
    synced = sync_role_claims(uid, rol, settings)
    return UserRoleReadSchema(uid=uid, rol=rol, claims_synced=synced)
