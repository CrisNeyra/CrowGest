from app.modules.compras.extraccion import extract_comprobante_from_text
from app.modules.ventas.afip_docs import documento_receptor


def test_documento_receptor_cuit() -> None:
    tipo, nro = documento_receptor(cuit="20-12345678-9")
    assert tipo == 80
    assert nro == 20123456789


def test_documento_receptor_consumidor_final() -> None:
    assert documento_receptor() == (99, 0)


def test_extract_comprobante_from_text() -> None:
    texto = """
    Razon social: Repuestos Sur SA
    CUIT 30-70987654-1
    FA 0001-00001234
    Total: $1.210,00
    """
    result = extract_comprobante_from_text(texto)
    assert result.cuit == "30-70987654-1"
    assert result.numero is not None
    assert result.total is not None
    assert result.confidence >= 0.6
