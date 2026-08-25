import { describe, expect, it } from 'vitest';
import { suggestBankMatches } from './bankImport';

describe('suggestBankMatches', () => {
  it('sugiere match por monto, tipo y fecha', () => {
    const fecha = '2026-08-17T00:00:00.000Z';
    const rows = [
      {
        index: 0,
        fechaBanco: fecha,
        descripcionBanco: 'Transferencia cliente',
        referenciaBanco: '',
        tipo: 'ingreso',
        monto: 1500,
      },
    ];
    const movimientos = [
      {
        id: 'mov-1',
        cuentaId: 'cta-1',
        tipo: 'ingreso',
        monto: 1500,
        concepto: 'Transferencia cliente',
        fecha,
        conciliado: false,
        anulado: false,
      },
    ];
    const result = suggestBankMatches(rows, movimientos, 'cta-1');
    expect(result[0].selected).toBe(true);
    expect(result[0].suggestedMovimientoId).toBe('mov-1');
  });
});
