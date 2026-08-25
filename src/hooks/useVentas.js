import {
  useAnularPresupuesto,
  useAutorizarPedido,
  useCancelarPedido,
  useConvertirPresupuesto,
  useCreatePedido,
  useCreatePresupuesto,
  useEmitirRemito,
  usePedidosQuery,
  usePresupuestosQuery,
  useRemitosQuery,
} from '../api/ventasApi';
import { isApiEnabled, isFullApiMode } from '../api/httpClient';
import { useData } from '../context/DataContext';

/** Documentos de venta vía TanStack Query cuando la API es la fuente. */
export function useVentas() {
  const api = isFullApiMode();
  const ctx = useData();
  const enabled = api && isApiEnabled();
  const presupuestosQ = usePresupuestosQuery({ enabled });
  const pedidosQ = usePedidosQuery({ enabled });
  const remitosQ = useRemitosQuery({ enabled });
  const createPresupuesto = useCreatePresupuesto();
  const anularPresupuestoMut = useAnularPresupuesto();
  const convertirMut = useConvertirPresupuesto();
  const createPedido = useCreatePedido();
  const autorizarMut = useAutorizarPedido();
  const cancelarMut = useCancelarPedido();
  const emitirMut = useEmitirRemito();

  if (api) {
    return {
      presupuestos: presupuestosQ.data ?? [],
      pedidos: pedidosQ.data ?? [],
      remitos: remitosQ.data ?? [],
      loading: presupuestosQ.isLoading || pedidosQ.isLoading || remitosQ.isLoading,
      addPresupuesto: (payload) => createPresupuesto.mutateAsync({ presupuesto: payload, clientes: ctx.clientes }),
      anularPresupuesto: (id) => anularPresupuestoMut.mutateAsync(id),
      convertirPresupuestoAPedido: (id) => convertirMut.mutateAsync(id),
      addPedido: (payload) => createPedido.mutateAsync({ pedido: payload, clientes: ctx.clientes }),
      autorizarPedido: (id) => autorizarMut.mutateAsync(id),
      cancelarPedido: (id) => cancelarMut.mutateAsync(id),
      emitirRemito: (pedido, observaciones) => emitirMut.mutateAsync({ pedido, observaciones }),
    };
  }

  return {
    presupuestos: ctx.presupuestos,
    pedidos: ctx.pedidos,
    remitos: ctx.remitos,
    loading: ctx.loading,
    addPresupuesto: ctx.addPresupuesto,
    anularPresupuesto: ctx.anularPresupuesto,
    convertirPresupuestoAPedido: ctx.convertirPresupuestoAPedido,
    addPedido: ctx.addPedido,
    autorizarPedido: ctx.autorizarPedido,
    cancelarPedido: ctx.cancelarPedido,
    emitirRemito: ctx.emitirRemito,
  };
}
