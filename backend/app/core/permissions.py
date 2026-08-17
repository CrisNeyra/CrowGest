"""Dependencia FastAPI require_permission."""

from __future__ import annotations

from collections.abc import Callable

from fastapi import Depends

from app.core.auth import CurrentUser, get_current_user
from app.core.exceptions import forbidden
from app.core.rbac import has_permission

__all__ = ["has_permission", "require_permission"]


def require_permission(code: str) -> Callable[..., CurrentUser]:
    def _dependency(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if not has_permission(user.permissions, code):
            raise forbidden(f"Sin permiso {code}", "FORBIDDEN")
        return user

    return _dependency
