import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { apiDelete, apiGet, apiPatch, apiPost } from './httpClient';

const CLIENTES_KEY = ['maestros', 'clientes'];
const PRODUCTOS_KEY = ['maestros', 'productos'];
const PROVEEDORES_KEY = ['maestros', 'proveedores'];

function mapClienteFromApi(row) {
  return {
    id: row.id,
    nombre: row.nombre,
    cuit: row.cuit || '',
    email: row.email || '',
    telefono: row.telefono || '',
    direccion: row.direccion || '',
    saldo: Number(row.saldo ?? 0),
    createdAt: row.created_at,
  };
}

function mapProductoFromApi(row) {
  return {
    id: row.id,
    nombre: row.nombre,
    codigo: row.codigo || '',
    categoria: row.categoria || '',
    descripcion: row.descripcion || '',
    precio: Number(row.precio ?? 0),
    costo: Number(row.costo ?? 0),
    stock: Number(row.stock ?? 0),
    stockMinimo: Number(row.stock_minimo ?? 0),
    createdAt: row.created_at,
  };
}

function mapProveedorFromApi(row) {
  return {
    id: row.id,
    nombre: row.nombre,
    cuit: row.cuit || '',
    contacto: row.contacto || '',
    email: row.email || '',
    telefono: row.telefono || '',
    direccion: row.direccion || '',
    banco: row.banco || '',
    cbu: row.cbu || '',
    aliasCbu: row.alias_cbu || '',
    titularCuenta: row.titular_cuenta || '',
    saldoPendiente: Number(row.saldo ?? 0),
    createdAt: row.created_at,
  };
}

function mapProductoToApi(producto) {
  const payload = {};
  if (producto.nombre !== undefined) payload.nombre = producto.nombre;
  if (producto.codigo !== undefined) payload.codigo = producto.codigo || null;
  if (producto.categoria !== undefined) payload.categoria = producto.categoria || null;
  if (producto.descripcion !== undefined) payload.descripcion = producto.descripcion || null;
  if (producto.precio !== undefined) payload.precio = String(producto.precio);
  if (producto.costo !== undefined) payload.costo = String(producto.costo);
  if (producto.stock !== undefined) payload.stock = Number(producto.stock);
  if (producto.stockMinimo !== undefined) payload.stock_minimo = Number(producto.stockMinimo);
  return payload;
}

function mapClienteToApi(cliente) {
  const payload = {};
  if (cliente.nombre !== undefined) payload.nombre = cliente.nombre;
  if (cliente.cuit !== undefined) payload.cuit = cliente.cuit || null;
  if (cliente.email !== undefined) payload.email = cliente.email || null;
  if (cliente.telefono !== undefined) payload.telefono = cliente.telefono || null;
  if (cliente.direccion !== undefined) payload.direccion = cliente.direccion || null;
  return payload;
}

function mapProveedorToApi(proveedor) {
  const payload = {};
  if (proveedor.nombre !== undefined) payload.nombre = proveedor.nombre;
  if (proveedor.cuit !== undefined) payload.cuit = proveedor.cuit || null;
  if (proveedor.contacto !== undefined) payload.contacto = proveedor.contacto || null;
  if (proveedor.email !== undefined) payload.email = proveedor.email || null;
  if (proveedor.telefono !== undefined) payload.telefono = proveedor.telefono || null;
  if (proveedor.direccion !== undefined) payload.direccion = proveedor.direccion || null;
  if (proveedor.banco !== undefined) payload.banco = proveedor.banco || null;
  if (proveedor.cbu !== undefined) payload.cbu = proveedor.cbu || null;
  if (proveedor.aliasCbu !== undefined) payload.alias_cbu = proveedor.aliasCbu || null;
  if (proveedor.alias_cbu !== undefined) payload.alias_cbu = proveedor.alias_cbu || null;
  if (proveedor.titularCuenta !== undefined) payload.titular_cuenta = proveedor.titularCuenta || null;
  if (proveedor.titular_cuenta !== undefined) payload.titular_cuenta = proveedor.titular_cuenta || null;
  return payload;
}

// --- Clientes ---

export function useClientesQuery({ enabled = true } = {}) {
  return useQuery({
    queryKey: CLIENTES_KEY,
    enabled,
    queryFn: async () => {
      const rows = await apiGet('/api/v1/maestros/clientes');
      return rows.map(mapClienteFromApi);
    },
  });
}

export function useCreateCliente() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload) => apiPost('/api/v1/maestros/clientes', mapClienteToApi(payload)),
    onSuccess: () => qc.invalidateQueries({ queryKey: CLIENTES_KEY }),
  });
}

export function useUpdateCliente() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, ...payload }) =>
      apiPatch(`/api/v1/maestros/clientes/${id}`, mapClienteToApi(payload)),
    onSuccess: () => qc.invalidateQueries({ queryKey: CLIENTES_KEY }),
  });
}

export function useDeleteCliente() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id) => apiDelete(`/api/v1/maestros/clientes/${id}`),
    onSuccess: () => qc.invalidateQueries({ queryKey: CLIENTES_KEY }),
  });
}

export async function fetchClientes() {
  const rows = await apiGet('/api/v1/maestros/clientes');
  return rows.map(mapClienteFromApi);
}

export async function createClienteApi(payload) {
  const row = await apiPost('/api/v1/maestros/clientes', mapClienteToApi(payload));
  return mapClienteFromApi(row);
}

export async function updateClienteApi(id, payload) {
  const row = await apiPatch(`/api/v1/maestros/clientes/${id}`, mapClienteToApi(payload));
  return mapClienteFromApi(row);
}

export async function deleteClienteApi(id) {
  await apiDelete(`/api/v1/maestros/clientes/${id}`);
}

// --- Productos ---

export function useProductosQuery({ enabled = true } = {}) {
  return useQuery({
    queryKey: PRODUCTOS_KEY,
    enabled,
    queryFn: async () => {
      const rows = await apiGet('/api/v1/maestros/productos');
      return rows.map(mapProductoFromApi);
    },
  });
}

export function useCreateProducto() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload) =>
      apiPost('/api/v1/maestros/productos', mapProductoToApi(payload)),
    onSuccess: () => qc.invalidateQueries({ queryKey: PRODUCTOS_KEY }),
  });
}

export function useUpdateProducto() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, ...payload }) =>
      apiPatch(`/api/v1/maestros/productos/${id}`, mapProductoToApi(payload)),
    onSuccess: () => qc.invalidateQueries({ queryKey: PRODUCTOS_KEY }),
  });
}

export function useDeleteProducto() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id) => apiDelete(`/api/v1/maestros/productos/${id}`),
    onSuccess: () => qc.invalidateQueries({ queryKey: PRODUCTOS_KEY }),
  });
}

export async function fetchProductos() {
  const rows = await apiGet('/api/v1/maestros/productos');
  return rows.map(mapProductoFromApi);
}

export async function createProductoApi(producto) {
  const row = await apiPost('/api/v1/maestros/productos', mapProductoToApi(producto));
  return mapProductoFromApi(row);
}

export async function updateProductoApi(id, updates) {
  const row = await apiPatch(`/api/v1/maestros/productos/${id}`, mapProductoToApi(updates));
  return mapProductoFromApi(row);
}

export async function deleteProductoApi(id) {
  await apiDelete(`/api/v1/maestros/productos/${id}`);
}

// --- Proveedores ---

export function useProveedoresQuery({ enabled = true } = {}) {
  return useQuery({
    queryKey: PROVEEDORES_KEY,
    enabled,
    queryFn: async () => {
      const rows = await apiGet('/api/v1/maestros/proveedores');
      return rows.map(mapProveedorFromApi);
    },
  });
}

export function useCreateProveedor() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload) =>
      apiPost('/api/v1/maestros/proveedores', mapProveedorToApi(payload)),
    onSuccess: () => qc.invalidateQueries({ queryKey: PROVEEDORES_KEY }),
  });
}

export function useUpdateProveedor() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, ...payload }) =>
      apiPatch(`/api/v1/maestros/proveedores/${id}`, mapProveedorToApi(payload)),
    onSuccess: () => qc.invalidateQueries({ queryKey: PROVEEDORES_KEY }),
  });
}

export function useDeleteProveedor() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id) => apiDelete(`/api/v1/maestros/proveedores/${id}`),
    onSuccess: () => qc.invalidateQueries({ queryKey: PROVEEDORES_KEY }),
  });
}

export async function fetchProveedores() {
  const rows = await apiGet('/api/v1/maestros/proveedores');
  return rows.map(mapProveedorFromApi);
}

export async function createProveedorApi(proveedor) {
  const row = await apiPost('/api/v1/maestros/proveedores', mapProveedorToApi(proveedor));
  return mapProveedorFromApi(row);
}

export async function updateProveedorApi(id, updates) {
  const row = await apiPatch(`/api/v1/maestros/proveedores/${id}`, mapProveedorToApi(updates));
  return mapProveedorFromApi(row);
}

export async function deleteProveedorApi(id) {
  await apiDelete(`/api/v1/maestros/proveedores/${id}`);
}

function mapVendedorFromApi(row) {
  return {
    id: row.id,
    nombre: row.nombre,
    email: row.email || '',
    telefono: row.telefono || '',
    comisionPorcentaje: Number(row.comision_porcentaje ?? 0),
    activo: row.activo !== false,
    createdAt: row.created_at,
  };
}

function mapCondicionFromApi(row) {
  return {
    id: row.id,
    nombre: row.nombre,
    diasPago: Number(row.dias_pago ?? 0),
    recargoPorcentaje: Number(row.recargo_porcentaje ?? 0),
    descuentoPorcentaje: Number(row.descuento_porcentaje ?? 0),
    activo: row.activo !== false,
    createdAt: row.created_at,
  };
}

function mapTipoFromApi(row) {
  return {
    id: row.id,
    codigo: row.codigo,
    nombre: row.nombre,
    letra: row.letra,
    afipCodigo: row.afip_codigo || '',
    mueveStock: Boolean(row.mueve_stock),
    mueveCtaCte: Boolean(row.mueve_cta_cte),
    activo: row.activo !== false,
    createdAt: row.created_at,
  };
}

function mapBonificacionFromApi(row) {
  return {
    id: row.id,
    nombre: row.nombre,
    tipo: row.tipo,
    valor: Number(row.valor ?? 0),
    aplicaA: row.aplica_a,
    activo: row.activo !== false,
    createdAt: row.created_at,
  };
}

const VENDEDORES_KEY = ['maestros', 'vendedores'];
const CONDICIONES_KEY = ['maestros', 'condiciones'];
const TIPOS_KEY = ['maestros', 'tipos'];
const BONIF_KEY = ['maestros', 'bonificaciones'];

export function useVendedoresQuery({ enabled = true } = {}) {
  return useQuery({
    queryKey: VENDEDORES_KEY,
    enabled,
    queryFn: fetchVendedores,
  });
}

export function useCreateVendedor() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: createVendedorApi,
    onSuccess: () => qc.invalidateQueries({ queryKey: VENDEDORES_KEY }),
  });
}

export function useUpdateVendedor() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, ...payload }) => updateVendedorApi(id, payload),
    onSuccess: () => qc.invalidateQueries({ queryKey: VENDEDORES_KEY }),
  });
}

export function useDeleteVendedor() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: deleteVendedorApi,
    onSuccess: () => qc.invalidateQueries({ queryKey: VENDEDORES_KEY }),
  });
}

export function useCondicionesVentaQuery({ enabled = true } = {}) {
  return useQuery({
    queryKey: CONDICIONES_KEY,
    enabled,
    queryFn: fetchCondicionesVenta,
  });
}

export function useCreateCondicionVenta() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: createCondicionVentaApi,
    onSuccess: () => qc.invalidateQueries({ queryKey: CONDICIONES_KEY }),
  });
}

export function useUpdateCondicionVenta() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, ...payload }) => updateCondicionVentaApi(id, payload),
    onSuccess: () => qc.invalidateQueries({ queryKey: CONDICIONES_KEY }),
  });
}

export function useDeleteCondicionVenta() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: deleteCondicionVentaApi,
    onSuccess: () => qc.invalidateQueries({ queryKey: CONDICIONES_KEY }),
  });
}

export function useTiposComprobanteQuery({ enabled = true } = {}) {
  return useQuery({
    queryKey: TIPOS_KEY,
    enabled,
    queryFn: fetchTiposComprobante,
  });
}

export function useCreateTipoComprobante() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: createTipoComprobanteApi,
    onSuccess: () => qc.invalidateQueries({ queryKey: TIPOS_KEY }),
  });
}

export function useUpdateTipoComprobante() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, ...payload }) => updateTipoComprobanteApi(id, payload),
    onSuccess: () => qc.invalidateQueries({ queryKey: TIPOS_KEY }),
  });
}

export function useDeleteTipoComprobante() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: deleteTipoComprobanteApi,
    onSuccess: () => qc.invalidateQueries({ queryKey: TIPOS_KEY }),
  });
}

export function useBonificacionesQuery({ enabled = true } = {}) {
  return useQuery({
    queryKey: BONIF_KEY,
    enabled,
    queryFn: fetchBonificaciones,
  });
}

export function useCreateBonificacion() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: createBonificacionApi,
    onSuccess: () => qc.invalidateQueries({ queryKey: BONIF_KEY }),
  });
}

export function useUpdateBonificacion() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, ...payload }) => updateBonificacionApi(id, payload),
    onSuccess: () => qc.invalidateQueries({ queryKey: BONIF_KEY }),
  });
}

export function useDeleteBonificacion() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: deleteBonificacionApi,
    onSuccess: () => qc.invalidateQueries({ queryKey: BONIF_KEY }),
  });
}

export async function fetchVendedores() {
  const rows = await apiGet('/api/v1/maestros/vendedores');
  return rows.map(mapVendedorFromApi);
}

export async function createVendedorApi(payload) {
  return mapVendedorFromApi(
    await apiPost('/api/v1/maestros/vendedores', {
      nombre: payload.nombre,
      email: payload.email || null,
      telefono: payload.telefono || null,
      comision_porcentaje: String(payload.comisionPorcentaje ?? 0),
      activo: payload.activo !== false,
    })
  );
}

export async function updateVendedorApi(id, payload) {
  const body = {};
  if (payload.nombre !== undefined) body.nombre = payload.nombre;
  if (payload.email !== undefined) body.email = payload.email || null;
  if (payload.telefono !== undefined) body.telefono = payload.telefono || null;
  if (payload.comisionPorcentaje !== undefined) {
    body.comision_porcentaje = String(payload.comisionPorcentaje);
  }
  if (payload.activo !== undefined) body.activo = payload.activo;
  return mapVendedorFromApi(await apiPatch(`/api/v1/maestros/vendedores/${id}`, body));
}

export async function deleteVendedorApi(id) {
  await apiDelete(`/api/v1/maestros/vendedores/${id}`);
}

export async function fetchCondicionesVenta() {
  const rows = await apiGet('/api/v1/maestros/condiciones-venta');
  return rows.map(mapCondicionFromApi);
}

export async function createCondicionVentaApi(payload) {
  return mapCondicionFromApi(
    await apiPost('/api/v1/maestros/condiciones-venta', {
      nombre: payload.nombre,
      dias_pago: Number(payload.diasPago ?? 0),
      recargo_porcentaje: String(payload.recargoPorcentaje ?? 0),
      descuento_porcentaje: String(payload.descuentoPorcentaje ?? 0),
      activo: payload.activo !== false,
    })
  );
}

export async function updateCondicionVentaApi(id, payload) {
  const body = {};
  if (payload.nombre !== undefined) body.nombre = payload.nombre;
  if (payload.diasPago !== undefined) body.dias_pago = Number(payload.diasPago);
  if (payload.recargoPorcentaje !== undefined) {
    body.recargo_porcentaje = String(payload.recargoPorcentaje);
  }
  if (payload.descuentoPorcentaje !== undefined) {
    body.descuento_porcentaje = String(payload.descuentoPorcentaje);
  }
  if (payload.activo !== undefined) body.activo = payload.activo;
  return mapCondicionFromApi(await apiPatch(`/api/v1/maestros/condiciones-venta/${id}`, body));
}

export async function deleteCondicionVentaApi(id) {
  await apiDelete(`/api/v1/maestros/condiciones-venta/${id}`);
}

export async function fetchTiposComprobante() {
  const rows = await apiGet('/api/v1/maestros/tipos-comprobante');
  return rows.map(mapTipoFromApi);
}

export async function createTipoComprobanteApi(payload) {
  return mapTipoFromApi(
    await apiPost('/api/v1/maestros/tipos-comprobante', {
      codigo: payload.codigo,
      nombre: payload.nombre,
      letra: payload.letra || 'B',
      afip_codigo: payload.afipCodigo || null,
      mueve_stock: Boolean(payload.mueveStock),
      mueve_cta_cte: payload.mueveCtaCte !== false,
      activo: payload.activo !== false,
    })
  );
}

export async function updateTipoComprobanteApi(id, payload) {
  const body = {};
  if (payload.codigo !== undefined) body.codigo = payload.codigo;
  if (payload.nombre !== undefined) body.nombre = payload.nombre;
  if (payload.letra !== undefined) body.letra = payload.letra;
  if (payload.afipCodigo !== undefined) body.afip_codigo = payload.afipCodigo || null;
  if (payload.mueveStock !== undefined) body.mueve_stock = Boolean(payload.mueveStock);
  if (payload.mueveCtaCte !== undefined) body.mueve_cta_cte = Boolean(payload.mueveCtaCte);
  if (payload.activo !== undefined) body.activo = payload.activo;
  return mapTipoFromApi(await apiPatch(`/api/v1/maestros/tipos-comprobante/${id}`, body));
}

export async function deleteTipoComprobanteApi(id) {
  await apiDelete(`/api/v1/maestros/tipos-comprobante/${id}`);
}

export async function fetchBonificaciones() {
  const rows = await apiGet('/api/v1/maestros/bonificaciones');
  return rows.map(mapBonificacionFromApi);
}

export async function createBonificacionApi(payload) {
  return mapBonificacionFromApi(
    await apiPost('/api/v1/maestros/bonificaciones', {
      nombre: payload.nombre,
      tipo: payload.tipo || 'porcentaje',
      valor: String(payload.valor ?? 0),
      aplica_a: payload.aplicaA || 'general',
      activo: payload.activo !== false,
    })
  );
}

export async function updateBonificacionApi(id, payload) {
  const body = {};
  if (payload.nombre !== undefined) body.nombre = payload.nombre;
  if (payload.tipo !== undefined) body.tipo = payload.tipo;
  if (payload.valor !== undefined) body.valor = String(payload.valor);
  if (payload.aplicaA !== undefined) body.aplica_a = payload.aplicaA;
  if (payload.activo !== undefined) body.activo = payload.activo;
  return mapBonificacionFromApi(await apiPatch(`/api/v1/maestros/bonificaciones/${id}`, body));
}

export async function deleteBonificacionApi(id) {
  await apiDelete(`/api/v1/maestros/bonificaciones/${id}`);
}

export async function fetchAuditoria() {
  const rows = await apiGet('/api/v1/auditoria');
  return rows.map((row) => ({
    id: row.id,
    action: row.action,
    entity: row.entity,
    entityId: row.entity_id,
    entityLabel: row.entity_label || '',
    amount: row.amount,
    userId: row.user_id,
    userEmail: row.user_email || '',
    createdAt: row.created_at,
  }));
}

