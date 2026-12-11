import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { apiGet, apiPost } from './httpClient';

const PRESUPUESTOS_KEY = ['ventas', 'presupuestos'];
const PEDIDOS_KEY = ['ventas', 'pedidos'];
const REMITOS_KEY = ['ventas', 'remitos'];

const METADATA_KEYS = [
  'vendedorId',
  'vendedorNombre',
  'condicionVentaId',
  'condicionVentaNombre',
  'condicionVentaDiasPago',
  'bonificacionId',
  'bonificacionNombre',
  'bonificacionTipo',
  'bonificacionValor',
  'subtotalBruto',
  'descuentoCondicion',
  'recargoCondicion',
  'descuentoBonificacion',
  'validezDias',
  'validezHasta',
  'presupuestoNumero',
  'fechaAutorizacion',
  'fechaRemito',
  'remitoNumero',
  'canal',
];

function mapItemFromApi(item) {
  return {
    productoId: item.producto_id ?? item.productoId,
    cantidad: Number(item.cantidad ?? 0),
    precioUnitario: Number(item.precio_unitario ?? item.precioUnitario ?? 0),
    subtotal: Number(item.subtotal ?? 0),
    nombre: item.nombre || '',
  };
}

function mapItemsFromApi(items = []) {
  return items.map(mapItemFromApi);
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

function buildMetadata(doc) {
  const meta = {};
  for (const key of METADATA_KEYS) {
    if (doc[key] !== undefined && doc[key] !== null) {
      meta[key] = doc[key];
    }
  }
  return Object.keys(meta).length > 0 ? meta : null;
}

function spreadMetadata(meta = {}) {
  const out = {};
  for (const key of METADATA_KEYS) {
    if (meta[key] !== undefined) {
      out[key] = meta[key];
    }
  }
  return out;
}

function mapPresupuestoFromApi(row) {
  const meta = row.metadata || {};
  return {
    id: row.id,
    numero: row.numero,
    clienteId: row.cliente_id,
    clienteNombre: row.cliente_nombre || '',
    estado: row.estado,
    total: Number(row.total ?? 0),
    items: mapItemsFromApi(row.items),
    observaciones: row.observaciones || '',
    pedidoId: row.pedido_id || null,
    fecha: row.created_at,
    createdAt: row.created_at,
    ...spreadMetadata(meta),
  };
}

function mapPedidoFromApi(row) {
  const meta = row.metadata || {};
  return {
    id: row.id,
    numero: row.numero,
    clienteId: row.cliente_id,
    clienteNombre: row.cliente_nombre || '',
    presupuestoId: row.presupuesto_id || null,
    presupuestoNumero: row.presupuesto_numero || meta.presupuestoNumero || null,
    remitoId: row.remito_id || null,
    estado: row.estado,
    total: Number(row.total ?? 0),
    items: mapItemsFromApi(row.items),
    observaciones: row.observaciones || '',
    fecha: row.created_at,
    createdAt: row.created_at,
    fechaAutorizacion: row.fecha_autorizacion || meta.fechaAutorizacion || null,
    canal: meta.canal || null,
    ...spreadMetadata(meta),
  };
}

function mapRemitoFromApi(row) {
  return {
    id: row.id,
    numero: row.numero,
    pedidoId: row.pedido_id,
    pedidoIds: row.pedido_ids || (row.pedido_id ? [row.pedido_id] : []),
    pedidoNumero: row.pedido_numero,
    clienteId: row.cliente_id,
    total: Number(row.total ?? 0),
    items: mapItemsFromApi(row.items),
    observaciones: row.observaciones || '',
    estado: row.estado === 'emitido' ? 'emitido' : row.estado,
    stockRevertido: row.stock_revertido ?? false,
    facturaIds: row.factura_ids || [],
    fecha: row.created_at,
    createdAt: row.created_at,
  };
}

function mapPresupuestoToApi(presupuesto, clientes = []) {
  const cliente = clientes.find((c) => c.id === presupuesto.clienteId);
  return {
    cliente_id: presupuesto.clienteId,
    cliente_nombre: cliente?.nombre || presupuesto.clienteNombre || null,
    items: mapItemsToApi(presupuesto.items),
    observaciones: presupuesto.observaciones || null,
    metadata: buildMetadata(presupuesto),
  };
}

function mapPedidoToApi(pedido, clientes = []) {
  const cliente = clientes.find((c) => c.id === pedido.clienteId);
  return {
    cliente_id: pedido.clienteId,
    cliente_nombre: cliente?.nombre || pedido.clienteNombre || null,
    presupuesto_id: pedido.presupuestoId || null,
    presupuesto_numero: pedido.presupuestoNumero || null,
    items: mapItemsToApi(pedido.items),
    observaciones: pedido.observaciones || null,
    metadata: buildMetadata(pedido),
  };
}

// --- Queries ---

export function usePresupuestosQuery({ enabled = true } = {}) {
  return useQuery({
    queryKey: PRESUPUESTOS_KEY,
    enabled,
    queryFn: async () => {
      const rows = await apiGet('/api/v1/ventas/presupuestos');
      return rows.map(mapPresupuestoFromApi);
    },
  });
}

export function usePedidosQuery({ enabled = true } = {}) {
  return useQuery({
    queryKey: PEDIDOS_KEY,
    enabled,
    queryFn: async () => {
      const rows = await apiGet('/api/v1/ventas/pedidos');
      return rows.map(mapPedidoFromApi);
    },
  });
}

export function useRemitosQuery({ enabled = true } = {}) {
  return useQuery({
    queryKey: REMITOS_KEY,
    enabled,
    queryFn: async () => {
      const rows = await apiGet('/api/v1/ventas/remitos');
      return rows.map(mapRemitoFromApi);
    },
  });
}

// --- Imperative API (DataContext) ---

export async function fetchPresupuestos() {
  const rows = await apiGet('/api/v1/ventas/presupuestos');
  return rows.map(mapPresupuestoFromApi);
}

export async function fetchPedidos() {
  const rows = await apiGet('/api/v1/ventas/pedidos');
  return rows.map(mapPedidoFromApi);
}

export async function fetchRemitos() {
  const rows = await apiGet('/api/v1/ventas/remitos');
  return rows.map(mapRemitoFromApi);
}

export async function createPresupuestoApi(presupuesto, clientes = []) {
  const row = await apiPost('/api/v1/ventas/presupuestos', mapPresupuestoToApi(presupuesto, clientes));
  return mapPresupuestoFromApi(row);
}

export async function anularPresupuestoApi(id) {
  const row = await apiPost(`/api/v1/ventas/presupuestos/${id}/anular`, {});
  return mapPresupuestoFromApi(row);
}

export async function convertirPresupuestoAPedidoApi(id) {
  const row = await apiPost(`/api/v1/ventas/presupuestos/${id}/convertir-pedido`, {});
  return mapPedidoFromApi(row);
}

export async function createPedidoApi(pedido, clientes = []) {
  const row = await apiPost('/api/v1/ventas/pedidos', mapPedidoToApi(pedido, clientes));
  return mapPedidoFromApi(row);
}

export async function autorizarPedidoApi(id) {
  const row = await apiPost(`/api/v1/ventas/pedidos/${id}/autorizar`, {});
  return mapPedidoFromApi(row);
}

export async function cancelarPedidoApi(id) {
  const row = await apiPost(`/api/v1/ventas/pedidos/${id}/cancelar`, {});
  return mapPedidoFromApi(row);
}

export async function emitirRemitoApi(pedidosInput, observaciones = '', extras = {}) {
  const pedidos = Array.isArray(pedidosInput) ? pedidosInput : [pedidosInput];
  const items = pedidos.flatMap((p) => p.items || []);
  const total = pedidos.reduce((acc, p) => acc + Number(p.total || 0), 0);
  const row = await apiPost('/api/v1/ventas/remitos', {
    pedido_id: pedidos[0].id,
    pedido_ids: pedidos.map((p) => p.id),
    pedido_numero: pedidos.map((p) => p.numero).join(', '),
    cliente_id: extras.clienteId || pedidos[0].clienteId,
    items: mapItemsToApi(items),
    total: String(total),
    observaciones: (observaciones || '').trim() || null,
    fecha: extras.fecha || null,
  });
  return mapRemitoFromApi(row);
}

export function useCreatePresupuesto() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ presupuesto, clientes = [] }) => createPresupuestoApi(presupuesto, clientes),
    onSuccess: () => qc.invalidateQueries({ queryKey: PRESUPUESTOS_KEY }),
  });
}

export function useAnularPresupuesto() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id) => anularPresupuestoApi(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: PRESUPUESTOS_KEY }),
  });
}

export function useConvertirPresupuesto() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id) => convertirPresupuestoAPedidoApi(id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: PRESUPUESTOS_KEY });
      qc.invalidateQueries({ queryKey: PEDIDOS_KEY });
    },
  });
}

export function useCreatePedido() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ pedido, clientes = [] }) => createPedidoApi(pedido, clientes),
    onSuccess: () => qc.invalidateQueries({ queryKey: PEDIDOS_KEY }),
  });
}

export function useAutorizarPedido() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id) => autorizarPedidoApi(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: PEDIDOS_KEY }),
  });
}

export function useCancelarPedido() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id) => cancelarPedidoApi(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: PEDIDOS_KEY }),
  });
}

const SKIP_GLOBAL_RELOAD = { skipGlobalReload: true };

export async function anularRemitoApi(remitoId, motivo = 'Anulación de remito') {
  const row = await apiPost(`/api/v1/ventas/remitos/${remitoId}/anular`, { motivo });
  return mapRemitoFromApi(row);
}

export async function vincularRemitoApi(remitoId, comprobanteId) {
  await apiPost(`/api/v1/ventas/remitos/${remitoId}/vincular/${comprobanteId}`, {});
}

export async function desvincularRemitoApi(remitoId, comprobanteId, opciones = {}) {
  return apiPost(`/api/v1/ventas/remitos/${remitoId}/desvincular/${comprobanteId}`, {
    motivo: opciones.motivo,
    revertir_stock: Boolean(opciones.revertirStock),
    revertir_cta_cte: Boolean(opciones.revertirCtaCte),
  });
}

function invalidarVinculos(qc) {
  qc.invalidateQueries({ queryKey: REMITOS_KEY });
  qc.invalidateQueries({ queryKey: ['ventas', 'comprobantes'] });
  qc.invalidateQueries({ queryKey: ['maestros', 'productos'] });
  qc.invalidateQueries({ queryKey: PEDIDOS_KEY });
}

export function useAnularRemito() {
  const qc = useQueryClient();
  return useMutation({
    meta: SKIP_GLOBAL_RELOAD,
    mutationFn: (remitoId) => anularRemitoApi(remitoId),
    onSuccess: () => invalidarVinculos(qc),
  });
}

export function useVincularRemito() {
  const qc = useQueryClient();
  return useMutation({
    meta: SKIP_GLOBAL_RELOAD,
    mutationFn: ({ remitoId, comprobanteId }) => vincularRemitoApi(remitoId, comprobanteId),
    onSuccess: () => invalidarVinculos(qc),
  });
}

export function useDesvincularRemito() {
  const qc = useQueryClient();
  return useMutation({
    meta: SKIP_GLOBAL_RELOAD,
    mutationFn: ({ remitoId, comprobanteId, opciones }) =>
      desvincularRemitoApi(remitoId, comprobanteId, opciones),
    onSuccess: () => invalidarVinculos(qc),
  });
}

export function useEmitirRemito() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ pedido, observaciones = '', extras = {} }) =>
      emitirRemitoApi(pedido, observaciones, extras),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: REMITOS_KEY });
      qc.invalidateQueries({ queryKey: PEDIDOS_KEY });
    },
  });
}

export async function fetchMostrador() {
  const rows = await apiGet('/api/v1/ventas/mostrador');
  return rows.map((row) => ({
    id: row.id,
    numero: row.numero,
    clienteId: row.cliente_id,
    total: Number(row.total ?? 0),
    items: (row.items || []).map((item) => ({
      productoId: item.producto_id || item.productoId,
      cantidad: Number(item.cantidad ?? 0),
      precioUnitario: Number(item.precio_unitario ?? item.precioUnitario ?? 0),
      subtotal: Number(item.subtotal ?? 0),
      nombre: item.nombre || '',
    })),
    pedidoId: row.pedido_id,
    remitoId: row.remito_id,
    estado: row.estado,
    fecha: row.created_at,
    createdAt: row.created_at,
  }));
}

export async function createMostradorApi(venta) {
  const row = await apiPost('/api/v1/ventas/mostrador', {
    cliente_id: venta.clienteId,
    items: mapItemsToApi(venta.items),
    observaciones: venta.observaciones || null,
  });
  return {
    id: row.id,
    numero: row.numero,
    clienteId: row.cliente_id,
    total: Number(row.total ?? 0),
    items: (row.items || venta.items || []).map((item) => ({
      productoId: item.producto_id || item.productoId,
      cantidad: Number(item.cantidad ?? 0),
      precioUnitario: Number(item.precio_unitario ?? item.precioUnitario ?? 0),
      subtotal: Number(item.subtotal ?? 0),
      nombre: item.nombre || '',
    })),
    pedidoId: row.pedido_id,
    remitoId: row.remito_id,
    estado: row.estado,
    fecha: row.created_at,
    createdAt: row.created_at,
  };
}

const MOSTRADOR_KEY = ['ventas', 'mostrador'];

export function useMostradorQuery(options = {}) {
  return useQuery({
    queryKey: MOSTRADOR_KEY,
    queryFn: fetchMostrador,
    enabled: options.enabled !== false,
  });
}

export function useCreateMostrador() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (venta) => createMostradorApi(venta),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: MOSTRADOR_KEY });
      qc.invalidateQueries({ queryKey: PEDIDOS_KEY });
      qc.invalidateQueries({ queryKey: REMITOS_KEY });
      qc.invalidateQueries({ queryKey: ['maestros', 'productos'] });
    },
  });
}
