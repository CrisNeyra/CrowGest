export function digitsOnly(value: unknown): string {
  return String(value || '').replace(/\D/g, '');
}

export function normalizeArWhatsapp(phone: unknown): string {
  let digits = digitsOnly(phone);
  if (!digits) return '';
  if (digits.startsWith('54')) return digits;
  if (digits.startsWith('0')) digits = digits.slice(1);
  if (digits.startsWith('15') && digits.length >= 10) {
    digits = digits.slice(2);
  }
  return `54${digits}`;
}

export function whatsappShareUrl(phone: unknown, text: string): string {
  const number = normalizeArWhatsapp(phone);
  if (!number) return '';
  return `https://wa.me/${number}?text=${encodeURIComponent(text)}`;
}

export function mailtoShareUrl({
  to,
  subject,
  body,
}: {
  to?: string;
  subject?: string;
  body?: string;
}): string {
  const params = new URLSearchParams();
  if (subject) params.set('subject', subject);
  if (body) params.set('body', body);
  const query = params.toString().replace(/\+/g, '%20');
  return `mailto:${to || ''}?${query}`;
}

export function shareMessage({
  tipo,
  numero,
  partyName,
  total,
}: {
  tipo?: string;
  numero?: string;
  partyName?: string;
  total?: number | string | null;
}): string {
  const monto = Number(total || 0).toLocaleString('es-AR', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
  return `Hola${partyName ? ` ${partyName}` : ''}, te comparto el ${tipo} ${numero} de Gest Crow. Total: $${monto}. Adjuntá el PDF descargado desde el sistema.`;
}
