import { describe, expect, it } from 'vitest';
import { formatCuit, isValidCuit, normalizeCuit } from './cuit';

describe('CUIT AFIP', () => {
  it('acepta un CUIT con dígito verificador válido', () => {
    expect(isValidCuit('20123456786')).toBe(true);
    expect(isValidCuit('20-12345678-6')).toBe(true);
  });

  it('rechaza CUIT inválido o incompleto', () => {
    expect(isValidCuit('20123456780')).toBe(false);
    expect(isValidCuit('123')).toBe(false);
    expect(isValidCuit('')).toBe(false);
  });

  it('formatea y normaliza', () => {
    expect(formatCuit('20123456786')).toBe('20-12345678-6');
    expect(normalizeCuit('20-12345678-6')).toBe('20123456786');
  });
});
