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
  useVendedoresQuery,
  useCreateVendedor,
  useUpdateVendedor,
  useDeleteVendedor,
  useCondicionesVentaQuery,
  useCreateCondicionVenta,
  useUpdateCondicionVenta,
  useDeleteCondicionVenta,
  useTiposComprobanteQuery,
  useCreateTipoComprobante,
  useUpdateTipoComprobante,
  useDeleteTipoComprobante,
  useBonificacionesQuery,
  useCreateBonificacion,
  useUpdateBonificacion,
  useDeleteBonificacion,
} from '../api/maestrosApi';
import { isApiEnabled, isFullApiMode } from '../api/httpClient';
import { useData } from '../context/DataContext';

function useApi(): boolean {
  return isFullApiMode() && isApiEnabled();
}

/** Maestros vía TanStack Query cuando la API es la fuente; si no, DataContext. */
export function useClientes(): any {
  const api = useApi();
  const ctx = useData();
  const query = useClientesQuery({ enabled: api });
  const create = useCreateCliente() as any;
  const update = useUpdateCliente() as any;
  const remove = useDeleteCliente() as any;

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

export function useProductos(): any {
  const api = useApi();
  const ctx = useData();
  const query = useProductosQuery({ enabled: api });
  const create = useCreateProducto() as any;
  const update = useUpdateProducto() as any;
  const remove = useDeleteProducto() as any;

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

export function useProveedores(): any {
  const api = useApi();
  const ctx = useData();
  const query = useProveedoresQuery({ enabled: api });
  const create = useCreateProveedor() as any;
  const update = useUpdateProveedor() as any;
  const remove = useDeleteProveedor() as any;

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

export function useCatalogosComerciales(): any {
  const api = useApi();
  const ctx = useData();
  const enabled = api;
  const vendedoresQ = useVendedoresQuery({ enabled });
  const condicionesQ = useCondicionesVentaQuery({ enabled });
  const tiposQ = useTiposComprobanteQuery({ enabled });
  const bonifQ = useBonificacionesQuery({ enabled });
  const createVendedor = useCreateVendedor() as any;
  const updateVendedor = useUpdateVendedor() as any;
  const deleteVendedor = useDeleteVendedor() as any;
  const createCondicion = useCreateCondicionVenta() as any;
  const updateCondicion = useUpdateCondicionVenta() as any;
  const deleteCondicion = useDeleteCondicionVenta() as any;
  const createTipo = useCreateTipoComprobante() as any;
  const updateTipo = useUpdateTipoComprobante() as any;
  const deleteTipo = useDeleteTipoComprobante() as any;
  const createBonif = useCreateBonificacion() as any;
  const updateBonif = useUpdateBonificacion() as any;
  const deleteBonif = useDeleteBonificacion() as any;

  if (api) {
    return {
      vendedores: vendedoresQ.data ?? [],
      condicionesVenta: condicionesQ.data ?? [],
      tiposComprobante: tiposQ.data ?? [],
      bonificaciones: bonifQ.data ?? [],
      loading:
        vendedoresQ.isLoading ||
        condicionesQ.isLoading ||
        tiposQ.isLoading ||
        bonifQ.isLoading,
      addVendedor: (payload) => createVendedor.mutateAsync(payload),
      updateVendedor: (id, payload) => updateVendedor.mutateAsync({ id, ...payload }),
      deleteVendedor: (id) => deleteVendedor.mutateAsync(id),
      addCondicionVenta: (payload) => createCondicion.mutateAsync(payload),
      updateCondicionVenta: (id, payload) => updateCondicion.mutateAsync({ id, ...payload }),
      deleteCondicionVenta: (id) => deleteCondicion.mutateAsync(id),
      addTipoComprobante: (payload) => createTipo.mutateAsync(payload),
      updateTipoComprobante: (id, payload) => updateTipo.mutateAsync({ id, ...payload }),
      deleteTipoComprobante: (id) => deleteTipo.mutateAsync(id),
      addBonificacion: (payload) => createBonif.mutateAsync(payload),
      updateBonificacion: (id, payload) => updateBonif.mutateAsync({ id, ...payload }),
      deleteBonificacion: (id) => deleteBonif.mutateAsync(id),
    };
  }

  return {
    vendedores: ctx.vendedores,
    condicionesVenta: ctx.condicionesVenta,
    tiposComprobante: ctx.tiposComprobante,
    bonificaciones: ctx.bonificaciones,
    loading: ctx.loading,
    addVendedor: ctx.addVendedor,
    updateVendedor: ctx.updateVendedor,
    deleteVendedor: ctx.deleteVendedor,
    addCondicionVenta: ctx.addCondicionVenta,
    updateCondicionVenta: ctx.updateCondicionVenta,
    deleteCondicionVenta: ctx.deleteCondicionVenta,
    addTipoComprobante: ctx.addTipoComprobante,
    updateTipoComprobante: ctx.updateTipoComprobante,
    deleteTipoComprobante: ctx.deleteTipoComprobante,
    addBonificacion: ctx.addBonificacion,
    updateBonificacion: ctx.updateBonificacion,
    deleteBonificacion: ctx.deleteBonificacion,
  };
}
