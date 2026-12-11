import {
  useAnularPresupuesto,
  useAutorizarPedido,
  useCancelarPedido,
  useConvertirPresupuesto,
  useCreatePedido,
  useCreatePresupuesto,
  useCreateMostrador,
  useAnularRemito,
  useDesvincularRemito,
  useEmitirRemito,
  useMostradorQuery,
  useVincularRemito,
  usePedidosQuery,
  usePresupuestosQuery,
  useRemitosQuery,
} from '../api/ventasApi';
import { isApiEnabled, isFullApiMode } from '../api/httpClient';
import { useClientesQuery } from '../api/maestrosApi';
import { useData } from '../context/DataContext';

/** Documentos de venta vía TanStack Query cuando la API es la fuente. */
export function useVentas(): any {
  const api = isFullApiMode();
  const ctx = useData();
  const enabled = api && isApiEnabled();
  const clientesQ = useClientesQuery({ enabled });
  const presupuestosQ = usePresupuestosQuery({ enabled });
  const pedidosQ = usePedidosQuery({ enabled });
  const remitosQ = useRemitosQuery({ enabled });
  const createPresupuesto = useCreatePresupuesto() as any;
  const anularPresupuestoMut = useAnularPresupuesto() as any;
  const convertirMut = useConvertirPresupuesto() as any;
  const createPedido = useCreatePedido() as any;
  const autorizarMut = useAutorizarPedido() as any;
  const cancelarMut = useCancelarPedido() as any;
  const emitirMut = useEmitirRemito() as any;
  const anularRemitoMut = useAnularRemito() as any;
  const vincularMut = useVincularRemito() as any;
  const desvincularMut = useDesvincularRemito() as any;
  const mostradorQ = useMostradorQuery({ enabled });
  const createMostrador = useCreateMostrador() as any;

  if (api) {
    return {
      presupuestos: presupuestosQ.data ?? [],
      pedidos: pedidosQ.data ?? [],
      remitos: remitosQ.data ?? [],
      ventas: mostradorQ.data ?? [],
      loading:
        presupuestosQ.isLoading ||
        pedidosQ.isLoading ||
        remitosQ.isLoading ||
        mostradorQ.isLoading,
      addPresupuesto: (payload) =>
        createPresupuesto.mutateAsync({
          presupuesto: payload,
          clientes: clientesQ.data ?? [],
        }),
      anularPresupuesto: (id) => anularPresupuestoMut.mutateAsync(id),
      convertirPresupuestoAPedido: (id) => convertirMut.mutateAsync(id),
      addPedido: (payload) =>
        createPedido.mutateAsync({ pedido: payload, clientes: clientesQ.data ?? [] }),
      autorizarPedido: (id) => autorizarMut.mutateAsync(id),
      cancelarPedido: (id) => cancelarMut.mutateAsync(id),
      emitirRemito: (pedido, observaciones = '', extras = {}) =>
        emitirMut.mutateAsync({ pedido, observaciones, extras }),
      addVenta: (payload) => createMostrador.mutateAsync(payload),
      anularRemito: (remitoId) => anularRemitoMut.mutateAsync(remitoId),
      vincularFacturaARemito: (facturaId, remitoId) =>
        vincularMut.mutateAsync({ remitoId, comprobanteId: facturaId }),
      desvincularFacturaDeRemito: (facturaId, opciones, remitoId) =>
        desvincularMut.mutateAsync({
          remitoId: remitoId || opciones?.remitoId,
          comprobanteId: facturaId,
          opciones,
        }),
    };
  }

  return {
    presupuestos: ctx.presupuestos,
    pedidos: ctx.pedidos,
    remitos: ctx.remitos,
    ventas: ctx.ventas,
    loading: ctx.loading,
    addPresupuesto: ctx.addPresupuesto,
    anularPresupuesto: ctx.anularPresupuesto,
    convertirPresupuestoAPedido: ctx.convertirPresupuestoAPedido,
    addPedido: ctx.addPedido,
    autorizarPedido: ctx.autorizarPedido,
    cancelarPedido: ctx.cancelarPedido,
    emitirRemito: ctx.emitirRemito,
    addVenta: ctx.addVenta,
    anularRemito: ctx.anularRemito,
    vincularFacturaARemito: ctx.vincularFacturaARemito,
    desvincularFacturaDeRemito: ctx.desvincularFacturaDeRemito,
  };
}
