"""Reglas de RBAC sin dependencias FastAPI (evita import circular con auth)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

ALLOWED_ROLES: tuple[str, ...] = (
    "admin",
    "supervisor",
    "vendedor",
    "compras",
    "tesoreria",
    "contador",
)

ROLE_PERMISSIONS: dict[str, tuple[str, ...]] = {
    "admin": ("*",),
    "supervisor": (
        "orders:*",
        "purchases:*",
        "invoices:*",
        "payments:create",
        "stock:*",
        "reports:read",
        "maestros:read",
        "maestros:write",
        "users:manage",
        "accounting:read",
        "accounting:write",
    ),
    "vendedor": (
        "orders:create",
        "orders:dispatch",
        "invoices:create",
        "maestros:read",
    ),
    "compras": ("purchases:*", "stock:adjust", "maestros:read", "maestros:write"),
    "tesoreria": (
        "payments:create",
        "payments:*",
        "invoices:fiscal",
        "reports:read",
        "maestros:read",
    ),
    "contador": (
        "accounting:read",
        "accounting:write",
        "accounting:close",
        "reports:read",
        "maestros:read",
        "invoices:fiscal",
    ),
}

_KNOWN_PERMISSIONS: frozenset[str] = frozenset(
    code
    for perms in ROLE_PERMISSIONS.values()
    for code in perms
    if code != "*"
)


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
    role = decoded.get("role") or decoded.get("rol")
    role_perms = permissions_for_role(role) if isinstance(role, str) else ()
    raw = decoded.get("permissions")
    extra: list[str] = []
    if isinstance(raw, list):
        for item in raw:
            code = str(item)
            if code == "*" or code.endswith(":*"):
                continue
            if code in _KNOWN_PERMISSIONS:
                extra.append(code)
    merged = tuple(dict.fromkeys((*role_perms, *extra)))
    return merged
