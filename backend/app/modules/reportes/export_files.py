"""Generadores CSV / XLSX / PDF sin dependencias extra."""

from __future__ import annotations

import csv
import io
import zipfile
from decimal import Decimal
from xml.sax.saxutils import escape
from zipfile import ZipInfo

Cell = str | int | Decimal | None


def _cell_text(value: Cell) -> str:
    if value is None:
        return ""
    return str(value)


def build_csv(headers: list[str], rows: list[list[Cell]]) -> bytes:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(headers)
    for row in rows:
        writer.writerow([_cell_text(cell) for cell in row])
    return buffer.getvalue().encode("utf-8-sig")


def _col_letter(index: int) -> str:
    result = ""
    n = index
    while n > 0:
        n, rem = divmod(n - 1, 26)
        result = chr(65 + rem) + result
    return result


def _xlsx_cell(col: int, row: int, value: Cell) -> str:
    ref = f"{_col_letter(col)}{row}"
    if isinstance(value, int) and not isinstance(value, bool):
        return f'<c r="{ref}"><v>{value}</v></c>'
    if isinstance(value, Decimal):
        return f'<c r="{ref}"><v>{value}</v></c>'
    text = escape(_cell_text(value), {"'": "&apos;", '"': "&quot;"})
    return f'<c r="{ref}" t="inlineStr"><is><t xml:space="preserve">{text}</t></is></c>'


def build_xlsx(headers: list[str], rows: list[list[Cell]]) -> bytes:
    cells: list[str] = []
    header_xml = "".join(_xlsx_cell(i + 1, 1, h) for i, h in enumerate(headers))
    cells.append(f'<row r="1">{header_xml}</row>')
    for r_idx, row in enumerate(rows, start=2):
        row_xml = "".join(_xlsx_cell(c_idx + 1, r_idx, cell) for c_idx, cell in enumerate(row))
        cells.append(f'<row r="{r_idx}">{row_xml}</row>')
    sheet = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f"<sheetData>{''.join(cells)}</sheetData></worksheet>"
    )
    workbook = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        '<sheets><sheet name="Reporte" sheetId="1" r:id="rId1"/></sheets></workbook>'
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/'
        'relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>'
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/worksheets/sheet1.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        "</Types>"
    )
    root_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/'
        'relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>'
    )
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, data in (
            ("[Content_Types].xml", content_types),
            ("_rels/.rels", root_rels),
            ("xl/workbook.xml", workbook),
            ("xl/_rels/workbook.xml.rels", rels),
            ("xl/worksheets/sheet1.xml", sheet),
        ):
            info = ZipInfo(name)
            zf.writestr(info, data.encode("utf-8"))
    return buffer.getvalue()


def _pdf_escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def build_pdf(title: str, headers: list[str], rows: list[list[Cell]]) -> bytes:
    lines = [title, ""]
    lines.append(" | ".join(headers))
    lines.append("-" * min(90, max(20, len(lines[-1]))))
    for row in rows:
        lines.append(" | ".join(_cell_text(cell) for cell in row))
    if len(lines) == 3:
        lines.append("(sin filas)")

    content_parts: list[str] = []
    y = 800
    page_streams: list[bytes] = []

    def flush_page() -> None:
        nonlocal content_parts, y
        stream = "BT /F1 9 Tf 40 800 Td\n" + "\n".join(content_parts) + "\nET"
        page_streams.append(stream.encode("latin-1", errors="replace"))
        content_parts = []
        y = 800

    for line in lines:
        clipped = line[:110]
        content_parts.append(f"({_pdf_escape(clipped)}) Tj 0 -12 Td")
        y -= 12
        if y < 50:
            flush_page()

    if content_parts:
        flush_page()

    objects: list[bytes] = []
    objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    kids = " ".join(f"{3 + i} 0 R" for i in range(len(page_streams)))
    objects.append(f"<< /Type /Pages /Kids [{kids}] /Count {len(page_streams)} >>".encode())
    font_obj_num = 3 + len(page_streams) * 2
    for i, _stream in enumerate(page_streams):
        content_num = 3 + len(page_streams) + i
        objects.append(
            (
                f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
                f"/Contents {content_num} 0 R /Resources << /Font << /F1 {font_obj_num} 0 R >> >> >>"
            ).encode()
        )
    for stream in page_streams:
        objects.append(f"<< /Length {len(stream)} >>\nstream\n".encode() + stream + b"\nendstream")
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")

    out = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for idx, obj in enumerate(objects, start=1):
        offsets.append(len(out))
        out.extend(f"{idx} 0 obj\n".encode())
        out.extend(obj)
        out.extend(b"\nendobj\n")
    xref_pos = len(out)
    out.extend(f"xref\n0 {len(objects) + 1}\n".encode())
    out.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        out.extend(f"{off:010d} 00000 n \n".encode())
    out.extend(
        f"trailer << /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode()
    )
    return bytes(out)
