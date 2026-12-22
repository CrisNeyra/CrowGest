"""Punto de entrada de la API FastAPI de CrowGest."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.health import router as health_router
from app.core.db import init_db_tables
from app.core.exceptions import AppError
from app.core.logging import configure_logging, get_logger
from app.core.settings import get_settings
from app.modules.comisiones.router import router as comisiones_router
from app.modules.compras.router import router as compras_router
from app.modules.contabilidad.router import router as contabilidad_router
from app.modules.ctacte.router import router as ctacte_router
from app.modules.inventario.router import router as inventario_router
from app.modules.maestros.comercial_router import router as maestros_comercial_router
from app.modules.maestros.router import router as maestros_router
from app.modules.reportes.router import router as reportes_router
from app.modules.tesoreria.router import router as tesoreria_router
from app.modules.usuarios.router import router as usuarios_router
from app.modules.utilitarios.router import router as utilitarios_router
from app.modules.ventas.auditoria_router import router as auditoria_router
from app.modules.ventas.router import router as ventas_router


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Hook de arranque/cierre de la app."""

    configure_logging()
    logger = get_logger(__name__)
    settings = get_settings()
    logger.info(
        "Iniciando %s v%s en entorno=%s",
        settings.app_name,
        settings.app_version,
        settings.environment,
    )
    if settings.environment == "test" and settings.database_url.startswith("sqlite"):
        init_db_tables()
        logger.info("Tablas SQLite inicializadas para entorno test")
    yield
    logger.info("Cerrando %s", settings.app_name)


def create_app() -> FastAPI:
    """Factory de la aplicacion FastAPI."""

    settings = get_settings()
    docs_enabled = settings.environment in ("development", "test")

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="API REST del sistema de gestion CrowGest (ERP/CRM).",
        openapi_url=f"{settings.api_v1_prefix}/openapi.json" if docs_enabled else None,
        docs_url=f"{settings.api_v1_prefix}/docs" if docs_enabled else None,
        redoc_url=f"{settings.api_v1_prefix}/redoc" if docs_enabled else None,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.exception_handler(AppError)
    async def app_error_handler(_request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.message, "code": exc.code},
        )

    @app.exception_handler(Exception)
    async def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
        # Starlette arma el 500 fuera de CORSMiddleware. Sin estos headers el
        # navegador muestra "Failed to fetch" y oculta el error.
        get_logger(__name__).error("Error no controlado: %s", type(exc).__name__)
        response = JSONResponse(
            status_code=500,
            content={"detail": "Error interno", "code": "INTERNAL_ERROR"},
        )
        origin = request.headers.get("origin")
        if origin and origin in settings.cors_origins:
            response.headers["Access-Control-Allow-Origin"] = origin
            response.headers["Access-Control-Allow-Credentials"] = "true"
            response.headers["Vary"] = "Origin"
        return response

    app.include_router(health_router, prefix=settings.api_v1_prefix)
    app.include_router(maestros_router, prefix=settings.api_v1_prefix)
    app.include_router(maestros_comercial_router, prefix=settings.api_v1_prefix)
    app.include_router(inventario_router, prefix=settings.api_v1_prefix)
    app.include_router(ventas_router, prefix=settings.api_v1_prefix)
    app.include_router(compras_router, prefix=settings.api_v1_prefix)
    app.include_router(tesoreria_router, prefix=settings.api_v1_prefix)
    app.include_router(ctacte_router, prefix=settings.api_v1_prefix)
    app.include_router(reportes_router, prefix=settings.api_v1_prefix)
    app.include_router(comisiones_router, prefix=settings.api_v1_prefix)
    app.include_router(utilitarios_router, prefix=settings.api_v1_prefix)
    app.include_router(usuarios_router, prefix=settings.api_v1_prefix)
    app.include_router(auditoria_router, prefix=settings.api_v1_prefix)
    app.include_router(contabilidad_router, prefix=settings.api_v1_prefix)

    return app


app = create_app()
