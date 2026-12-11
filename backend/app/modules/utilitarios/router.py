"""Router de utilitarios."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.core.auth import CurrentUser, get_current_user
from app.core.exceptions import service_unavailable
from app.core.settings import Settings, get_settings
from app.modules.utilitarios.schemas import EnviarEmailSchema, SmtpStatusSchema

router = APIRouter(prefix="/utilitarios", tags=["utilitarios"])


@router.get("/smtp-status", response_model=SmtpStatusSchema)
def smtp_status(
    _user: CurrentUser = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
) -> SmtpStatusSchema:
    if settings.smtp_host:
        return SmtpStatusSchema(
            configured=False,
            detail="SMTP_HOST está definido, pero el envío servidor aún no está habilitado.",
        )
    return SmtpStatusSchema(
        configured=False,
        detail="Usá WhatsApp o mailto. El servidor no envía correo hasta configurar SMTP.",
    )


@router.post("/enviar-email")
def enviar_email(
    _data: EnviarEmailSchema,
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
