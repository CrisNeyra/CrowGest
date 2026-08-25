import { describe, expect, it } from 'vitest';
import { desglosarIva, totalesCompra } from './iva';

describe('IVA compras', () => {
  it('discrimina 21% sobre el neto', () => {
    expect(desglosarIva(100)).toEqual({ neto: 100, iva: 21, total: 121 });
  });

  it('suma líneas y aplica IVA', () => {
    const t = totalesCompra([
      { precioUnitario: 50, cantidad: 2 },
      { precio: 10, cantidad: 1 },
    ]);
    expect(t.neto).toBe(110);
    expect(t.iva).toBe(23.1);
    expect(t.total).toBe(133.1);
  });
});
