import {
  useAutorizarOrdenCompra,
  useCancelarOrdenCompra,
  useComprobantesProveedorQuery,
  useCreateOrdenCompra,
  useOrdenesCompraQuery,
  useRegistrarRecepcionCompra,
  useRemitosCompraQuery,
} from '../api/comprasApi';
import { useProveedoresQuery } from '../api/maestrosApi';
import { isApiEnabled, isFullApiMode } from '../api/httpClient';
import { useData } from '../context/DataContext';

export function useCompras(): any {
  const api = isFullApiMode() && isApiEnabled();
  const ctx = useData();
  const ordenesQ = useOrdenesCompraQuery({ enabled: api });
  const remitosQ = useRemitosCompraQuery({ enabled: api });
  const compsQ = useComprobantesProveedorQuery({ enabled: api });
  const proveedoresQ = useProveedoresQuery({ enabled: api });
  const createOc = useCreateOrdenCompra() as any;
  const autorizar = useAutorizarOrdenCompra() as any;
  const cancelar = useCancelarOrdenCompra() as any;
  const recepcion = useRegistrarRecepcionCompra() as any;

  if (api) {
    return {
      ordenesCompra: ordenesQ.data ?? [],
      remitosCompra: remitosQ.data ?? [],
      comprobantesProveedor: compsQ.data ?? [],
      loading: ordenesQ.isLoading || remitosQ.isLoading || compsQ.isLoading,
      addOrdenCompra: (orden) =>
        createOc.mutateAsync({ orden, proveedores: proveedoresQ.data ?? [] }),
      autorizarOrdenCompra: (id) => autorizar.mutateAsync(id),
      cancelarOrdenCompra: (id) => cancelar.mutateAsync(id),
      registrarRecepcionCompra: (ordenId, lineas, observaciones) => {
        const orden = (ordenesQ.data ?? []).find((row) => row.id === ordenId);
        if (!orden) {
          return Promise.reject(new Error('Orden no encontrada'));
        }
        return recepcion.mutateAsync({ orden, items: lineas, observaciones });
      },
    };
  }

  return {
    ordenesCompra: ctx.ordenesCompra,
    remitosCompra: ctx.remitosCompra,
    comprobantesProveedor: ctx.comprobantesProveedor,
    loading: ctx.loading,
    addOrdenCompra: ctx.addOrdenCompra,
    autorizarOrdenCompra: ctx.autorizarOrdenCompra,
    cancelarOrdenCompra: ctx.cancelarOrdenCompra,
    registrarRecepcionCompra: ctx.registrarRecepcionCompra,
  };
}
