import { jsPDF } from 'jspdf';
import 'jspdf-autotable';

export function downloadOperativePdf({
  title,
  numero,
  partyLabel,
  partyName,
  fecha,
  items = [],
  extraLines = [],
  totals,
  fileName,
}) {
  const doc = new jsPDF();
  doc.setFontSize(16);
  doc.text(title, 14, 18);
  doc.setFontSize(10);
  doc.text(`Nº: ${numero}`, 14, 26);
  if (fecha) {
    doc.text(`Fecha: ${new Date(fecha).toLocaleDateString('es-AR')}`, 14, 32);
  }
  doc.text(`${partyLabel}: ${partyName || '-'}`, 14, 38);
  extraLines.forEach((line, index) => {
    doc.text(line, 14, 44 + index * 6);
  });

  const startY = 50 + extraLines.length * 6;
  doc.autoTable({
    head: [['Producto', 'Cant.', 'P. unit. neto', 'Subtotal']],
    body: items.map((item) => [
      item.nombre || 'Ítem',
      String(item.cantidad ?? ''),
      `$${Number(item.precioUnitario ?? item.precio ?? 0).toLocaleString('es-AR')}`,
      `$${Number(item.subtotal ?? 0).toLocaleString('es-AR')}`,
    ]),
    startY,
    headStyles: { fillColor: [2, 132, 199] },
  });

  let y = doc.lastAutoTable.finalY + 10;
  if (totals?.neto != null) {
    doc.text(`Neto: $${Number(totals.neto).toLocaleString('es-AR')}`, 14, y);
    y += 6;
    doc.text(`IVA 21%: $${Number(totals.iva).toLocaleString('es-AR')}`, 14, y);
    y += 6;
  }
  doc.setFontSize(12);
  doc.text(`Total: $${Number(totals?.total ?? 0).toLocaleString('es-AR')}`, 14, y);
  doc.save(fileName || `${numero}.pdf`);
}
