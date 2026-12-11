"""Schemas de asignacion de rol."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.core.exceptions import bad_request
from app.core.rbac import ALLOWED_ROLES


class UserRoleUpdateSchema(BaseModel):
    rol: str = Field(min_length=1, max_length=32)


class UserRoleReadSchema(BaseModel):
    uid: str
    rol: str
    claims_synced: bool


class UsuarioActualSchema(BaseModel):
    uid: str
    email: str | None = None
    nombre: str | None = None
    rol: str
    permissions: list[str]


class UsuarioListItemSchema(BaseModel):
    uid: str
    email: str | None = None
    nombre: str | None = None
    rol: str


class UsuarioListSchema(BaseModel):
    fuente: str
    usuarios: list[UsuarioListItemSchema]


def parse_role(value: str) -> str:
    role = value.strip().lower()
    if role not in ALLOWED_ROLES:
        raise bad_request(f"Rol invalido: {value}", "INVALID_ROLE")
    return role
