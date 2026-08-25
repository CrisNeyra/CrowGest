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
