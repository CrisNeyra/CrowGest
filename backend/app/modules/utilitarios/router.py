"""Router de utilitarios."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.core.auth import CurrentUser, get_current_user
from app.core.exceptions import service_unavailable
from app.core.settings import Settings, get_settings
from app.modules.utilitarios.schemas import EnviarEmailSchema

router = APIRouter(prefix="/utilitarios", tags=["utilitarios"])


@router.post("/enviar-email")
def enviar_email(
    data: EnviarEmailSchema,
    _user: CurrentUser = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
) -> dict[str, str]:
    if not settings.smtp_host:
        raise service_unavailable(
            "SMTP no configurado. Usá mailto en el cliente hasta cargar SMTP_HOST.",
            "SMTP_NOT_CONFIGURED",
        )
    raise service_unavailable(
        "El envío SMTP aún no está habilitado en este entorno",
        "SMTP_NOT_CONFIGURED",
    )
