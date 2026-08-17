import {
  useClientesQuery,
  useCreateCliente,
  useUpdateCliente,
  useDeleteCliente,
  useProductosQuery,
  useCreateProducto,
  useUpdateProducto,
  useDeleteProducto,
  useProveedoresQuery,
  useCreateProveedor,
  useUpdateProveedor,
  useDeleteProveedor,
} from '../api/maestrosApi';
import { isApiEnabled, isFullApiMode } from '../api/httpClient';
import { useData } from '../context/DataContext';

/** Maestros vía TanStack Query cuando la API es la fuente; si no, DataContext. */
export function useClientes() {
  const api = isFullApiMode();
  const ctx = useData();
  const query = useClientesQuery({ enabled: api && isApiEnabled() });
  const create = useCreateCliente();
  const update = useUpdateCliente();
  const remove = useDeleteCliente();

  if (api) {
    return {
      clientes: query.data ?? [],
      loading: query.isLoading,
      addCliente: (payload) => create.mutateAsync(payload),
      updateCliente: (id, payload) => update.mutateAsync({ id, ...payload }),
      deleteCliente: (id) => remove.mutateAsync(id),
    };
  }

  return {
    clientes: ctx.clientes,
    loading: ctx.loading,
    addCliente: ctx.addCliente,
    updateCliente: ctx.updateCliente,
    deleteCliente: ctx.deleteCliente,
  };
}

export function useProductos() {
  const api = isFullApiMode();
  const ctx = useData();
  const query = useProductosQuery({ enabled: api && isApiEnabled() });
  const create = useCreateProducto();
  const update = useUpdateProducto();
  const remove = useDeleteProducto();

  if (api) {
    return {
      productos: query.data ?? [],
      loading: query.isLoading,
      addProducto: (payload) => create.mutateAsync(payload),
      updateProducto: (id, payload) => update.mutateAsync({ id, ...payload }),
      deleteProducto: (id) => remove.mutateAsync(id),
    };
  }

  return {
    productos: ctx.productos,
    loading: ctx.loading,
    addProducto: ctx.addProducto,
    updateProducto: ctx.updateProducto,
    deleteProducto: ctx.deleteProducto,
  };
}

export function useProveedores() {
  const api = isFullApiMode();
  const ctx = useData();
  const query = useProveedoresQuery({ enabled: api && isApiEnabled() });
  const create = useCreateProveedor();
  const update = useUpdateProveedor();
  const remove = useDeleteProveedor();

  if (api) {
    return {
      proveedores: query.data ?? [],
      loading: query.isLoading,
      addProveedor: (payload) => create.mutateAsync(payload),
      updateProveedor: (id, payload) => update.mutateAsync({ id, ...payload }),
      deleteProveedor: (id) => remove.mutateAsync(id),
    };
  }

  return {
    proveedores: ctx.proveedores,
    loading: ctx.loading,
    addProveedor: ctx.addProveedor,
    updateProveedor: ctx.updateProveedor,
    deleteProveedor: ctx.deleteProveedor,
  };
}
