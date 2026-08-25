import { describe, expect, it } from 'vitest';
import { mailtoShareUrl, normalizeArWhatsapp, shareMessage, whatsappShareUrl } from './shareLinks';

describe('shareLinks', () => {
  it('normaliza teléfonos argentinos a 54', () => {
    expect(normalizeArWhatsapp('11 5555-1234')).toBe('541155551234');
    expect(normalizeArWhatsapp('5491155551234')).toBe('5491155551234');
  });

  it('arma URL de WhatsApp y mailto', () => {
    expect(whatsappShareUrl('1155551234', 'Hola')).toContain('https://wa.me/541155551234?text=');
    expect(mailtoShareUrl({ to: 'a@b.com', subject: 'OC', body: 'texto' })).toContain(
      'mailto:a@b.com?'
    );
  });

  it('arma el texto de compartir', () => {
    expect(shareMessage({ tipo: 'presupuesto', numero: 'PRE-000001', partyName: 'Acme', total: 10 })).toContain(
      'PRE-000001'
    );
  });
});
