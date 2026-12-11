import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { apiGet, apiPatch, apiPost } from './httpClient';

export function mapCuentaFromApi(row) {
  const saldo = Number(row.saldo ?? 0);
  return {
    id: row.id,
    nombre: row.nombre,
    tipo: row.tipo,
    saldoInicial: saldo,
    saldoActual: saldo,
    activa: row.activa !== false,
    createdAt: row.created_at,
  };
}

export function mapMovimientoTesoreriaFromApi(row) {
  return {
    id: row.id,
    cuentaId: row.cuenta_id,
    tipo: row.tipo,
    monto: Number(row.monto ?? 0),
    concepto: row.concepto || '',
    referencia: row.referencia || '',
    conciliado: Boolean(row.conciliado),
    anulado: Boolean(row.anulado),
    fecha: row.created_at,
    createdAt: row.created_at,
  };
}

export function mapPagoFromApi(row) {
  return {
    id: row.id,
    numero: `P-${String(row.id).slice(0, 8)}`,
    clienteId: row.cliente_id,
    proveedorId: row.proveedor_id,
    monto: Number(row.monto ?? 0),
    metodoPago: row.metodo,
    metodo: row.metodo,
    concepto: row.concepto || '',
    estado: row.estado,
    tipo: row.cliente_id ? 'cliente' : row.proveedor_id ? 'proveedor' : 'otro',
    fecha: row.created_at,
    createdAt: row.created_at,
  };
}

export async function fetchCuentasTesoreria() {
  const rows = await apiGet('/api/v1/tesoreria/cuentas');
  return rows.map(mapCuentaFromApi);
}

export async function fetchMovimientosTesoreria() {
  const rows = await apiGet('/api/v1/tesoreria/movimientos');
  return rows.map(mapMovimientoTesoreriaFromApi);
}

export async function fetchPagos() {
  const rows = await apiGet('/api/v1/tesoreria/pagos');
  return rows.map(mapPagoFromApi);
}

export async function createCuentaTesoreriaApi(cuenta) {
  const row = await apiPost('/api/v1/tesoreria/cuentas', {
    nombre: cuenta.nombre,
    tipo: cuenta.tipo || 'caja',
    saldo: String(cuenta.saldoInicial ?? cuenta.saldo ?? 0),
  });
  return mapCuentaFromApi(row);
}

export async function updateCuentaTesoreriaApi(id, updates) {
  const row = await apiPatch(`/api/v1/tesoreria/cuentas/${id}`, {
    activa: updates.activa !== false,
  });
  return mapCuentaFromApi(row);
}

export async function createMovimientoTesoreriaApi(movimiento) {
  const row = await apiPost('/api/v1/tesoreria/movimientos', {
    cuenta_id: movimiento.cuentaId,
    tipo: movimiento.tipo,
    monto: String(movimiento.monto),
    concepto: movimiento.concepto || null,
    referencia: movimiento.referencia || null,
  });
  return mapMovimientoTesoreriaFromApi(row);
}

export async function createPagoApi(pago) {
  const row = await apiPost('/api/v1/tesoreria/pagos', {
    cliente_id: pago.clienteId || null,
    proveedor_id: pago.proveedorId || null,
    monto: String(pago.monto),
    metodo: pago.metodoPago || pago.metodo || 'transferencia',
    concepto: pago.concepto || pago.observaciones || null,
  });
  return mapPagoFromApi(row);
}

export async function conciliarMovimientoApi(id, conciliado) {
  return mapMovimientoTesoreriaFromApi(
    await apiPost(`/api/v1/tesoreria/movimientos/${id}/conciliar`, { conciliado: Boolean(conciliado) })
  );
}

export async function anularPagoApi(id) {
  return mapPagoFromApi(await apiPost(`/api/v1/tesoreria/pagos/${id}/anular`, {}));
}

export async function suggestConciliacionApi({ cuentaId, bankLines, movimientos }) {
  const payload = {
    cuenta_id: cuentaId,
    bank_lines: bankLines.map((row, index) => ({
      index: row.index ?? index,
      fecha: row.fechaBanco,
      descripcion: row.descripcionBanco || '',
      referencia: row.referenciaBanco || '',
      tipo: row.tipo,
      monto: String(row.monto),
    })),
    movimientos: movimientos.map((mov) => ({
      id: mov.id,
      cuenta_id: mov.cuentaId || mov.cuenta_id,
      tipo: mov.tipo,
      monto: String(mov.monto),
      concepto: mov.concepto || null,
      fecha: mov.fecha || mov.createdAt,
      conciliado: Boolean(mov.conciliado),
      anulado: Boolean(mov.anulado),
    })),
  };
  const result = await apiPost('/api/v1/tesoreria/conciliacion/sugerencias', payload);
  return result.suggestions || [];
}

export async function fetchImportacionesBancarias() {
  const rows = await apiGet('/api/v1/tesoreria/importaciones');
  return rows.map((row) => ({
    id: row.id,
    cuentaId: row.cuenta_id,
    cuentaNombre: row.cuenta_nombre,
    fileName: row.file_name,
    totalFilas: row.total_filas,
    conciliadas: row.conciliadas,
    rows: row.rows || [],
    createdAt: row.created_at,
  }));
}

export async function createImportacionBancariaApi({ cuentaId, fileName, rows }) {
  const row = await apiPost('/api/v1/tesoreria/importaciones', {
    cuenta_id: cuentaId,
    file_name: fileName,
    rows,
  });
  return {
    importacionId: row.id,
    conciliadas: row.conciliadas,
  };
}

export function applyConciliacionSuggestions(rows, suggestions) {
  const byIndex = new Map(suggestions.map((item) => [item.bank_index, item]));
  return rows.map((row, index) => {
    const match = byIndex.get(row.index ?? index);
    if (!match?.movimiento_id) {
      return { ...row, suggestedMovimientoId: '', score: 0, selected: false };
    }
    return {
      ...row,
      suggestedMovimientoId: match.movimiento_id,
      score: match.score || 0,
      selected: Boolean(match.selected),
    };
  });
}

const PAGOS_KEY = ['tesoreria', 'pagos'];
const MOV_TES_KEY = ['tesoreria', 'movimientos'];
const CUENTAS_KEY = ['tesoreria', 'cuentas'];

export function usePagosQuery({ enabled = true } = {}) {
  return useQuery({ queryKey: PAGOS_KEY, enabled, queryFn: fetchPagos });
}

export function useCreatePago() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: createPagoApi,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: PAGOS_KEY });
      qc.invalidateQueries({ queryKey: ['maestros', 'clientes'] });
      qc.invalidateQueries({ queryKey: ['maestros', 'proveedores'] });
      qc.invalidateQueries({ queryKey: ['ventas', 'comprobantes'] });
    },
  });
}

export function useAnularPago() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: anularPagoApi,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: PAGOS_KEY });
      qc.invalidateQueries({ queryKey: ['maestros', 'clientes'] });
      qc.invalidateQueries({ queryKey: ['maestros', 'proveedores'] });
    },
  });
}

export function useCuentasTesoreriaQuery({ enabled = true } = {}) {
  return useQuery({ queryKey: CUENTAS_KEY, enabled, queryFn: fetchCuentasTesoreria });
}

export function useMovimientosTesoreriaQuery({ enabled = true } = {}) {
  return useQuery({ queryKey: MOV_TES_KEY, enabled, queryFn: fetchMovimientosTesoreria });
}
