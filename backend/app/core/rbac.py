"""Reglas de RBAC sin dependencias FastAPI (evita import circular con auth)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

ROLE_PERMISSIONS: dict[str, tuple[str, ...]] = {
    "admin": ("*",),
    "supervisor": (
        "orders:*",
        "purchases:*",
        "invoices:*",
        "payments:create",
        "stock:*",
        "reports:read",
        "maestros:write",
    ),
    "vendedor": ("orders:create", "orders:dispatch", "invoices:create"),
    "compras": ("purchases:*", "stock:adjust"),
    "tesoreria": ("payments:create", "payments:*", "invoices:fiscal", "reports:read"),
}


def permissions_for_role(role: str | None) -> tuple[str, ...]:
    if not role:
        return ()
    return ROLE_PERMISSIONS.get(role.lower(), ())


def has_permission(granted: Sequence[str], required: str) -> bool:
    if not granted:
        return False
    if "*" in granted or required in granted:
        return True
    namespace = required.split(":", 1)[0]
    return f"{namespace}:*" in granted


def permissions_from_claims(decoded: Mapping[str, Any]) -> tuple[str, ...]:
    raw = decoded.get("permissions")
    if isinstance(raw, list) and raw:
        return tuple(str(item) for item in raw)
    role = decoded.get("role") or decoded.get("rol")
    if isinstance(role, str):
        return permissions_for_role(role)
    return ()
