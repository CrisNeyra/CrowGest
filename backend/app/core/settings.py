"""Configuracion centralizada cargada desde variables de entorno."""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuracion de la aplicacion."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "CrowGest API"
    app_version: str = "0.1.0"
    environment: Literal["development", "staging", "production", "test"] = "development"
    debug: bool = False
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"

    api_v1_prefix: str = "/api/v1"
    cors_origins: list[str] = Field(
        default_factory=lambda: [
            "http://localhost:3000",
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:4173",
            "http://127.0.0.1:4173",
        ]
    )

    database_url: str = Field(
        default="postgresql+psycopg://crowgest:crowgest@localhost:5432/crowgest",
        description="DSN SQLAlchemy. En tests se usa sqlite+pysqlite:///:memory:",
    )

    @field_validator("database_url", mode="before")
    @classmethod
    def normalize_database_url(cls, value: object) -> object:
        if isinstance(value, str):
            if value.startswith("postgresql://") and "+psycopg" not in value:
                return value.replace("postgresql://", "postgresql+psycopg://", 1)
            if value.startswith("postgres://"):
                return value.replace("postgres://", "postgresql+psycopg://", 1)
        return value

    database_echo: bool = False
    database_pool_size: int = 5
    database_max_overflow: int = 10

    firebase_project_id: str | None = None
    firebase_credentials_json: str | None = Field(
        default=None,
        description="Path al service account JSON o JSON inline.",
    )
    auth_disabled: bool = Field(
        default=False,
        description="Usuario stub si True (solo ENVIRONMENT=test).",
    )
    demo_access_token: str | None = Field(
        default=None,
        description="Bearer de sesion demo local (solo test/development).",
    )

    afip_mode: Literal["simulated", "homologacion", "production"] = Field(
        default="simulated",
        description=(
            "simulated genera CAE de prueba; homologacion usa WSAA/WSFE de testing de ARCA; "
            "production usa los servicios productivos (requiere certificados)."
        ),
    )
    afip_cuit: str | None = Field(default=None, description="CUIT del emisor para WSFE.")
    afip_punto_venta_default: int = Field(default=1, ge=1)
    afip_cae_dias_validez: int = Field(default=10, ge=1, le=30)

    # Certificado digital ARCA (X.509) y clave privada para firmar el TRA de WSAA.
    afip_cert_path: str | None = Field(
        default=None, description="Ruta al certificado .crt/.pem emitido por ARCA."
    )
    afip_key_path: str | None = Field(
        default=None, description="Ruta a la clave privada .key/.pem del certificado."
    )
    # URLs de WSAA / WSFEv1. Por defecto apuntan a homologacion.
    afip_wsaa_url: str = Field(
        default="https://wsaahomo.afip.gov.ar/ws/services/LoginCms?wsdl"
    )
    afip_wsfe_url: str = Field(
        default="https://wswhomo.afip.gov.ar/wsfev1/service.asmx?WSDL"
    )

    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_user: str | None = None
    smtp_password: str | None = None
    smtp_from: str | None = None

    @model_validator(mode="after")
    def reject_insecure_runtime_config(self) -> Settings:
        if self.auth_disabled and self.environment != "test":
            raise ValueError("AUTH_DISABLED solo esta permitido cuando ENVIRONMENT=test")
        if self.environment in ("production", "staging") and self.demo_access_token:
            raise ValueError("DEMO_ACCESS_TOKEN no esta permitido en staging ni production")
        if "*" in self.cors_origins or any(origin.strip() == "*" for origin in self.cors_origins):
            raise ValueError("CORS_ORIGINS no puede incluir *")
        if (
            not self.auth_disabled
            and self.environment in ("staging", "production")
            and not self.firebase_credentials_json
        ):
            raise ValueError("FIREBASE_CREDENTIALS_JSON es obligatorio con auth activo")
        if self.environment == "production" and self.afip_mode == "simulated":
            raise ValueError("AFIP_MODE=simulated no esta permitido en production")
        if self.afip_mode == "production":
            if "wsaahomo" in self.afip_wsaa_url:
                self.afip_wsaa_url = "https://wsaa.afip.gov.ar/ws/services/LoginCms?wsdl"
            if "wswhomo" in self.afip_wsfe_url:
                self.afip_wsfe_url = "https://servicios1.afip.gov.ar/wsfev1/service.asmx?WSDL"
        if (
            self.environment != "test"
            and self.afip_mode in ("homologacion", "production")
            and (not self.afip_cuit or not self.afip_cert_path or not self.afip_key_path)
        ):
            raise ValueError("AFIP homologacion/production requiere CUIT, certificado y clave")
        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Devuelve la instancia cacheada de Settings."""

    return Settings()
