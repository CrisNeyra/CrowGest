import { useQuery } from '@tanstack/react-query';
import { apiFetch, apiGet, isApiEnabled } from './httpClient';

export { isApiEnabled };

export const COMPROBANTES_KEY = ['ventas', 'comprobantes'];

export function mapFacturaFromApi(row) {
  return {
    id: String(row.id),
    numero: row.numero_interno,
    numeroFiscal: row.numero_fiscal,
    clienteId: row.cliente_id,
    pedidoId: row.pedido_id,
    total: Number(row.total ?? 0),
    saldoPendiente: Number(row.saldo_pendiente ?? 0),
    estado: row.estado_fiscal === 'emitido' ? 'emitida' : row.estado_fiscal,
    estadoFiscal: row.estado_fiscal,
    esNotaCredito: Boolean(row.es_nota_credito),
    cae: row.cae,
    bloqueado: Boolean(row.bloqueado),
    remitoId: row.remito_id || null,
    items: row.items || [],
    ctaCteImpactada: Boolean(row.cta_cte_impactada),
    fecha: row.created_at || row.fecha_emision_fiscal,
    createdAt: row.created_at,
  };
}

export async function fetchComprobantes() {
  const rows = await apiGet('/api/v1/ventas/comprobantes');
  return rows.map(mapFacturaFromApi);
}

export function useComprobantesQuery(options = {}) {
  return useQuery({
    queryKey: COMPROBANTES_KEY,
    queryFn: fetchComprobantes,
    enabled: options.enabled !== false,
  });
}

export async function crearComprobanteBorrador(payload) {
  return apiFetch('/api/v1/ventas/comprobantes', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function emitirComprobanteFiscal(comprobanteId, payload) {
  return apiFetch(`/api/v1/ventas/comprobantes/${comprobanteId}/emitir`, {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function crearNotaCreditoFiscal(comprobanteId, payload) {
  return apiFetch(`/api/v1/ventas/comprobantes/${comprobanteId}/nota-credito`, {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function desvincularRemitoComprobante(remitoId, comprobanteId, payload) {
  return apiFetch(`/api/v1/ventas/remitos/${remitoId}/desvincular/${comprobanteId}`, {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function vincularRemitoComprobante(remitoId, comprobanteId) {
  return apiFetch(`/api/v1/ventas/remitos/${remitoId}/vincular/${comprobanteId}`, {
    method: 'POST',
  });
}
