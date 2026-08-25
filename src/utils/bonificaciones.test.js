import { describe, expect, it } from 'vitest';
import { bonificacionesAplicables, descuentoBonificacion } from './bonificaciones';

const general = { id: 'g', aplicaA: 'general', activo: true, tipo: 'porcentaje', valor: 10 };
const cliente = { id: 'c', aplicaA: 'cliente', aplicaClienteId: 'cli-1', activo: true, tipo: 'porcentaje', valor: 20 };
const producto = { id: 'p', aplicaA: 'producto', aplicaProductoId: 'prod-1', activo: true, tipo: 'monto_fijo', valor: 50 };

describe('bonificaciones', () => {
  it('filtra por aplicaA', () => {
    const list = [general, cliente, producto];
    expect(bonificacionesAplicables({ bonificaciones: list, clienteId: 'cli-2', productoIds: [] }).map((b) => b.id)).toEqual([
      'g',
    ]);
    expect(
      bonificacionesAplicables({ bonificaciones: list, clienteId: 'cli-1', productoIds: ['prod-1'] }).map((b) => b.id)
    ).toEqual(['g', 'c', 'p']);
  });

  it('calcula descuento de producto solo sobre esas líneas', () => {
    const items = [
      { productoId: 'prod-1', precio: 80, cantidad: 1 },
      { productoId: 'prod-2', precio: 100, cantidad: 1 },
    ];
    expect(descuentoBonificacion({ bonificacion: producto, base: 180, items })).toBe(50);
  });
});
