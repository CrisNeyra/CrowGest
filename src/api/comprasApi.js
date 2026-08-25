import { apiGet, apiPost } from './httpClient';

function mapItemsFromApi(items = []) {
  return items.map((item) => ({
    productoId: item.producto_id ?? item.productoId,
    cantidad: Number(item.cantidad ?? 0),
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
    proveedorId: row.proveedor_id,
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
    proveedorId: row.proveedor_id,
    tipo: row.tipo,
    total: Number(row.total ?? 0),
    saldoPendiente: Number(row.saldo_pendiente ?? row.total ?? 0),
    items: mapItemsFromApi(row.items),
    estado: row.estado,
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

export async function createRemitoCompraApi({ orden, items }) {
  const row = await apiPost('/api/v1/compras/remitos', {
    orden_id: orden.id,
    proveedor_id: orden.proveedorId,
    items: mapItemsToApi(items),
    total: String(items.reduce((sum, item) => sum + Number(item.subtotal || 0), 0)),
  });
  return mapRemitoCompraFromApi(row);
}

export async function createComprobanteProveedorApi(comprobante) {
  const row = await apiPost('/api/v1/compras/comprobantes', {
    proveedor_id: comprobante.proveedorId,
    numero: comprobante.numero,
    tipo: comprobante.tipo || 'FA',
    items: mapItemsToApi(comprobante.items),
    total: String(comprobante.total ?? 0),
  });
  return mapComprobanteProveedorFromApi(row);
}

export async function extraerComprobanteProveedorApi(texto) {
  return apiPost('/api/v1/compras/comprobantes/extraer', { texto });
}
