"""Tests del flujo WSAA/WSFEv1 con cliente mockeado (sin llamar a ARCA)."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.core.exceptions import AppError
from app.core.settings import Settings
from app.modules.ventas.afip_service import AfipEmissionRequest, AfipService
from app.modules.ventas.afip_wsfe import (
    WsfeCaeResult,
    _extraer_token_sign,
    _parse_wsfe_response,
    armar_detalle_wsfe,
    codigo_comprobante_afip,
    desglosar_iva_21,
)
from app.modules.ventas.service import VentasService


class _FakeWsfeClient:
    """Simula la respuesta aprobada de WSFE sin tocar la red."""

    def __init__(self) -> None:
        self.llamadas = []

    def solicitar_cae(self, **kwargs) -> WsfeCaeResult:
        self.llamadas.append(kwargs)
        return WsfeCaeResult(
            cae="61234567890123",
            cae_vencimiento=datetime(2026, 7, 15, tzinfo=UTC),
            numero_fiscal=kwargs["numero_fiscal"],
            resultado="A",
        )


def _request() -> AfipEmissionRequest:
    return AfipEmissionRequest(
        tipo_comprobante="FB",
        letra="B",
        punto_venta=1,
        numero_fiscal=42,
        total=Decimal("1210.00"),
        cliente_id="cliente-1",
    )


def test_homologacion_usa_wsfe_client() -> None:
    settings = Settings(afip_mode="homologacion", afip_cuit="20111111112")
    fake = _FakeWsfeClient()
    service = AfipService(settings=settings, wsfe_client=fake)

    result = service.emitir(_request())

    assert result.cae == "61234567890123"
    assert result.numero_fiscal == "00000042"
    assert result.modo == "homologacion"
    assert fake.llamadas[0]["punto_venta"] == 1
    assert fake.llamadas[0]["total"] == Decimal("1210.00")


def test_simulado_no_usa_wsfe() -> None:
    settings = Settings(afip_mode="simulated")
    service = AfipService(settings=settings)
    result = service.emitir(_request())
    assert len(result.cae) == 14
    assert result.modo == "simulated"


def test_codigo_comprobante_afip_mapea_letras() -> None:
    assert codigo_comprobante_afip("FA", "A") == 1
    assert codigo_comprobante_afip("FB", "B") == 6
    assert codigo_comprobante_afip("NC", "A") == 3


def test_codigo_comprobante_afip_rechaza_desconocido() -> None:
    with pytest.raises(HTTPException):
        codigo_comprobante_afip("XX", "Z")


def test_desglosar_iva_21_sin_float() -> None:
    total, neto, iva = desglosar_iva_21(Decimal("1210.00"))
    assert total == Decimal("1210.00")
    assert neto == Decimal("1000.00")
    assert iva == Decimal("210.00")
    assert neto + iva == total


def test_detalle_b_incluye_iva_y_condicion_final() -> None:
    detalle = armar_detalle_wsfe(
        tipo_comprobante="FB",
        letra="B",
        total=Decimal("121.00"),
        numero_fiscal=8,
        doc_tipo=99,
        doc_nro=0,
    )
    assert detalle["ImpIVA"] == Decimal("21.00")
    assert detalle["CondicionIVAReceptorId"] == 5
    assert detalle["CbteDesde"] == 8
    assert "CbtesAsoc" not in detalle


def test_detalle_c_no_discrimina_iva() -> None:
    detalle = armar_detalle_wsfe(
        tipo_comprobante="FC",
        letra="C",
        total=Decimal("100.00"),
        numero_fiscal=1,
        doc_tipo=99,
        doc_nro=0,
    )
    assert detalle["ImpIVA"] == Decimal("0.00")
    assert detalle["ImpNeto"] == Decimal("100.00")
    assert "Iva" not in detalle


def test_detalle_nota_credito_cita_el_origen() -> None:
    detalle = armar_detalle_wsfe(
        tipo_comprobante="NC",
        letra="B",
        total=Decimal("121.00"),
        numero_fiscal=1,
        doc_tipo=99,
        doc_nro=0,
        cbte_asoc_tipo="FB",
        cbte_asoc_letra="B",
        cbte_asoc_punto_venta=1,
        cbte_asoc_numero=8,
    )
    asociado = detalle["CbtesAsoc"]["CbteAsoc"][0]
    assert asociado == {"Tipo": 6, "PtoVta": 1, "Nro": 8}


def test_factura_a_sin_cuit_se_rechaza() -> None:
    with pytest.raises(AppError) as exc:
        armar_detalle_wsfe(
            tipo_comprobante="FA",
            letra="A",
            total=Decimal("121.00"),
            numero_fiscal=1,
            doc_tipo=99,
            doc_nro=0,
        )
    assert exc.value.code == "AFIP_DOC_INVALIDO"


def test_wsfe_rechazado_expone_el_mensaje() -> None:
    response = SimpleNamespace(
        Errors=None,
        FeDetResp=SimpleNamespace(
            FECAEDetResponse=[
                SimpleNamespace(
                    Resultado="R",
                    Observaciones=SimpleNamespace(
                        Obs=[SimpleNamespace(Code=10016, Msg="numero no correlativo")]
                    ),
                )
            ]
        ),
    )
    with pytest.raises(AppError) as exc:
        _parse_wsfe_response(response, 1)
    assert exc.value.code == "AFIP_WSFE_RECHAZADO"
    assert "10016" in exc.value.message


def test_wsaa_extrae_token_y_sign() -> None:
    xml = (
        "<loginTicketResponse><credentials>"
        "<token>abc</token><sign>xyz</sign>"
        "</credentials></loginTicketResponse>"
    )
    assert _extraer_token_sign(xml) == ("abc", "xyz")


def test_production_cambia_las_urls_de_homologacion() -> None:
    settings = Settings(
        environment="test",
        afip_mode="production",
        afip_wsaa_url="https://wsaahomo.afip.gov.ar/ws/services/LoginCms?wsdl",
        afip_wsfe_url="https://wswhomo.afip.gov.ar/wsfev1/service.asmx?WSDL",
    )
    assert settings.afip_wsaa_url.startswith("https://wsaa.afip.gov.ar")
    assert settings.afip_wsfe_url.startswith("https://servicios1.afip.gov.ar")


def test_modo_real_usa_el_ultimo_numero_de_arca() -> None:
    servicio = VentasService.__new__(VentasService)

    class _Afip:
        modo_real = True

        def ultimo_autorizado(self, punto_venta: int, tipo: str, letra: str) -> int:
            assert (punto_venta, tipo, letra) == (1, "FB", "B")
            return 7

    servicio._afip = _Afip()
    assert servicio._resolver_numero_fiscal(1, "FB", "B") == 8


def test_desglosar_iva_21_redondeo_centavos() -> None:
    total, neto, iva = desglosar_iva_21(Decimal("100.00"))
    assert neto + iva == total
    assert total.as_tuple().exponent == -2
    assert neto.as_tuple().exponent == -2
    assert iva.as_tuple().exponent == -2
