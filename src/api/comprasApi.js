import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { apiGet, apiPatch, apiPost } from './httpClient';

function mapItemsFromApi(items = []) {
  return items.map((item) => ({
    productoId: item.producto_id ?? item.productoId,
    cantidad: Number(item.cantidad ?? 0),
    cantidadRecibida: Number(item.cantidad_recibida ?? item.cantidadRecibida ?? 0),
    precioUnitario: Number(item.precio_unitario ?? item.precioUnitario ?? 0),
    subtotal: Number(item.subtotal ?? 0),
    nombre: item.nombre || '',
  }));
}

function mapItemsToApi(items = []) {
  return items.map((item) => ({
    producto_id: item.productoId,
    cantidad: String(item.cantidad),
    precio_unitario: String(item.precioUnitario ?? item.precio ?? 0),
    subtotal: String(item.subtotal ?? 0),
    nombre: item.nombre || null,
  }));
}

export function mapOrdenFromApi(row) {
  return {
    id: row.id,
    numero: row.numero,
    proveedorId: row.proveedor_id,
    proveedorNombre: row.proveedor_nombre || '',
    estado: row.estado,
    total: Number(row.total ?? 0),
    items: mapItemsFromApi(row.items),
    observaciones: row.observaciones || '',
    fecha: row.created_at,
    createdAt: row.created_at,
    recepciones: [],
  };
}

export function mapRemitoCompraFromApi(row) {
  return {
    id: row.id,
    numero: row.numero,
    ordenId: row.orden_id,
    ordenCompraId: row.orden_id,
    proveedorId: row.proveedor_id,
    numeroProveedor: row.numero_proveedor || '',
    fechaProveedor: row.fecha_proveedor || '',
    total: Number(row.total ?? 0),
    items: mapItemsFromApi(row.items),
    estado: row.estado,
    fecha: row.created_at,
    createdAt: row.created_at,
  };
}

export function mapComprobanteProveedorFromApi(row) {
  return {
    id: row.id,
    numero: row.numero,
    numeroProveedor: row.numero,
    observaciones: row.observaciones || '',
    fechaEmision: row.fecha_emision || '',
    fechaVencimiento: row.fecha_vencimiento || '',
    proveedorId: row.proveedor_id,
    tipo: row.tipo,
    total: Number(row.total ?? 0),
    saldoPendiente: Number(row.saldo_pendiente ?? row.total ?? 0),
    items: mapItemsFromApi(row.items),
    estado: row.estado,
    remitoIds: row.remito_ids || [],
    ordenIds: row.orden_ids || [],
    ordenCompraId: (row.orden_ids || [])[0] || null,
    remitoCompraId: (row.remito_ids || [])[0] || null,
    fecha: row.created_at,
    createdAt: row.created_at,
  };
}

export async function fetchOrdenesCompra() {
  const rows = await apiGet('/api/v1/compras/ordenes');
  return rows.map(mapOrdenFromApi);
}

export async function fetchRemitosCompra() {
  const rows = await apiGet('/api/v1/compras/remitos');
  return rows.map(mapRemitoCompraFromApi);
}

export async function fetchComprobantesProveedor() {
  const rows = await apiGet('/api/v1/compras/comprobantes');
  return rows.map(mapComprobanteProveedorFromApi);
}

export async function createOrdenCompraApi(orden, proveedores = []) {
  const proveedor = proveedores.find((p) => p.id === orden.proveedorId);
  const row = await apiPost('/api/v1/compras/ordenes', {
    proveedor_id: orden.proveedorId,
    proveedor_nombre: proveedor?.nombre || orden.proveedorNombre || null,
    items: mapItemsToApi(orden.items),
    observaciones: orden.observaciones || null,
  });
  return mapOrdenFromApi(row);
}

export async function autorizarOrdenCompraApi(id) {
  return mapOrdenFromApi(await apiPost(`/api/v1/compras/ordenes/${id}/autorizar`, {}));
}

export async function cancelarOrdenCompraApi(id) {
  return mapOrdenFromApi(await apiPost(`/api/v1/compras/ordenes/${id}/cancelar`, {}));
}

export async function createRemitoCompraApi({ orden, items, observaciones }) {
  const extra = typeof observaciones === 'string' ? { observaciones } : observaciones || {};
  const row = await apiPost('/api/v1/compras/remitos', {
    orden_id: orden.id,
    proveedor_id: orden.proveedorId,
    items: mapItemsToApi(items),
    total: String(items.reduce((sum, item) => sum + Number(item.subtotal || 0), 0)),
    observaciones: extra.observaciones || null,
    numero_proveedor: extra.numeroRemitoProveedor || null,
    fecha_proveedor: extra.fechaRemitoProveedor || null,
  });
  return mapRemitoCompraFromApi(row);
}

export async function createComprobanteProveedorApi(comprobante) {
  const row = await apiPost('/api/v1/compras/comprobantes', {
    proveedor_id: comprobante.proveedorId,
    numero: comprobante.numeroProveedor || comprobante.numero,
    tipo: comprobante.tipo || 'FA',
    items: mapItemsToApi(comprobante.items || []),
    total: String(comprobante.total ?? 0),
    remito_ids: comprobante.remitoIds || comprobante.remitoCompraIds || [],
    observaciones: comprobante.observaciones || null,
    fecha_emision: comprobante.fechaEmision ? String(comprobante.fechaEmision).slice(0, 10) : null,
    fecha_vencimiento: comprobante.fechaVencimiento
      ? String(comprobante.fechaVencimiento).slice(0, 10)
      : null,
  });
  return mapComprobanteProveedorFromApi(row);
}

export async function updateComprobanteProveedorApi(id, updates) {
  const row = await apiPatch(`/api/v1/compras/comprobantes/${id}`, {
    numero: updates.numeroProveedor || updates.numero || undefined,
    observaciones: updates.observaciones ?? null,
    fecha_emision: updates.fechaEmision ? String(updates.fechaEmision).slice(0, 10) : null,
    fecha_vencimiento: updates.fechaVencimiento
      ? String(updates.fechaVencimiento).slice(0, 10)
      : null,
  });
  return mapComprobanteProveedorFromApi(row);
}

export async function anularComprobanteProveedorApi(id, motivo) {
  const row = await apiPost(`/api/v1/compras/comprobantes/${id}/anular`, {
    motivo: motivo || 'Anulación',
  });
  return mapComprobanteProveedorFromApi(row);
}

export async function extraerComprobanteProveedorApi(texto) {
  return apiPost('/api/v1/compras/comprobantes/extraer', { texto });
}

const OC_KEY = ['compras', 'ordenes'];
const REMITO_COMPRA_KEY = ['compras', 'remitos'];
const COMP_PROV_KEY = ['compras', 'comprobantes'];

export function useOrdenesCompraQuery({ enabled = true } = {}) {
  return useQuery({ queryKey: OC_KEY, enabled, queryFn: fetchOrdenesCompra });
}

export function useRemitosCompraQuery({ enabled = true } = {}) {
  return useQuery({ queryKey: REMITO_COMPRA_KEY, enabled, queryFn: fetchRemitosCompra });
}

export function useComprobantesProveedorQuery({ enabled = true } = {}) {
  return useQuery({ queryKey: COMP_PROV_KEY, enabled, queryFn: fetchComprobantesProveedor });
}

export function useCreateOrdenCompra() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ orden, proveedores }) => createOrdenCompraApi(orden, proveedores),
    onSuccess: () => qc.invalidateQueries({ queryKey: OC_KEY }),
  });
}

export function useAutorizarOrdenCompra() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: autorizarOrdenCompraApi,
    onSuccess: () => qc.invalidateQueries({ queryKey: OC_KEY }),
  });
}

export function useCancelarOrdenCompra() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: cancelarOrdenCompraApi,
    onSuccess: () => qc.invalidateQueries({ queryKey: OC_KEY }),
  });
}

export async function anularRemitoCompraApi(remitoId, motivo) {
  const row = await apiPost(`/api/v1/compras/remitos/${remitoId}/anular`, {
    motivo: motivo || 'Anulación de remito de compra',
  });
  return mapRemitoCompraFromApi(row);
}

export function useAnularRemitoCompra() {
  const qc = useQueryClient();
  return useMutation({
    meta: { skipGlobalReload: true },
    mutationFn: ({ id, motivo }) => anularRemitoCompraApi(id, motivo),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: OC_KEY });
      qc.invalidateQueries({ queryKey: REMITO_COMPRA_KEY });
      qc.invalidateQueries({ queryKey: ['maestros', 'productos'] });
    },
  });
}

export function useRegistrarRecepcionCompra() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: createRemitoCompraApi,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: OC_KEY });
      qc.invalidateQueries({ queryKey: REMITO_COMPRA_KEY });
      qc.invalidateQueries({ queryKey: ['maestros', 'productos'] });
    },
  });
}
