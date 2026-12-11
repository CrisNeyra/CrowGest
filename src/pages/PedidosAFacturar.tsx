import { useEffect, useMemo, useRef, useState } from 'react';
import { motion } from 'framer-motion';
import { Search, FileText, Receipt, Plus, ShieldCheck, History } from 'lucide-react';
import { Link, useSearchParams } from 'react-router-dom';
import { toast } from 'sonner';
import PageShell from '../components/ui/PageShell';
import { useClientes, useProductos } from '../hooks/useMaestros';
import { useFacturas } from '../hooks/useFacturas';
import { useVentas } from '../hooks/useVentas';
import { usePermissions } from '../context/PermissionsContext';
import NuevaFacturaModal from '../components/ventas/NuevaFacturaModal';
import FacturasHistorialPanel from '../components/ventas/FacturasHistorialPanel';
import ComprobantesFiscalPanel from '../components/ventas/ComprobantesFiscalPanel';
import { itemsPedidoALineas } from '../utils/comprobantesFiscales';
import type { FacturaResumen, PedidoVenta } from '../types/ventas';

const TABS = [
  { id: 'pendientes', label: 'Pendientes', icon: Receipt },
  { id: 'historial', label: 'Historial', icon: History },
  { id: 'fiscal', label: 'Fiscal AFIP', icon: ShieldCheck },
] as const;

type TabId = (typeof TABS)[number]['id'];

export default function PedidosAFacturar() {
  const { facturas } = useFacturas();
  const { clientes } = useClientes();
  const { productos } = useProductos();
  const { pedidos, remitos } = useVentas();
  const { can } = usePermissions();
  const [searchParams, setSearchParams] = useSearchParams();
  const tabFromUrl = (searchParams.get('tab') || 'pendientes') as TabId;
  const pedidoDestacado = searchParams.get('pedido') || '';
  const [tab, setTab] = useState<TabId>(
    ['pendientes', 'historial', 'fiscal'].includes(tabFromUrl) ? tabFromUrl : 'pendientes'
  );
  const [searchTerm, setSearchTerm] = useState('');
  const [origenFiltro, setOrigenFiltro] = useState<'todos' | 'pedido' | 'mostrador'>('todos');
  const [showNuevaFactura, setShowNuevaFactura] = useState(false);
  const [modalInitialData, setModalInitialData] = useState(null);
  const [facturaPreseleccionada, setFacturaPreseleccionada] = useState<FacturaResumen | null>(null);
  const facturaAutoAbierta = useRef(false);

  useEffect(() => {
    if (['pendientes', 'historial', 'fiscal'].includes(tabFromUrl)) {
      setTab(tabFromUrl);
    }
  }, [tabFromUrl]);

  const changeTab = (nextTab: TabId) => {
    setTab(nextTab);
    const next: Record<string, string> = {};
    if (nextTab !== 'pendientes') next.tab = nextTab;
    if (pedidoDestacado) next.pedido = pedidoDestacado;
    setSearchParams(next);
  };

  const pedidosPendientes = useMemo(() => {
    const idsFacturados = new Set(
      (facturas as FacturaResumen[]).filter((f) => f.pedidoId).map((f) => f.pedidoId)
    );
    return (pedidos as PedidoVenta[])
      .filter((p) => p.estado === 'authorized' && !idsFacturados.has(p.id))
      .sort((a, b) => new Date(a.fecha || 0).getTime() - new Date(b.fecha || 0).getTime());
  }, [pedidos, facturas]);

  const remitoPorPedido = useMemo(() => {
    const map = new Map<string, string>();
    remitos.forEach((r: { pedidoId?: string; pedidoIds?: string[]; numero?: string; estado?: string }) => {
      if (r.estado && r.estado !== 'emitido') return;
      const ids = r.pedidoIds?.length ? r.pedidoIds : r.pedidoId ? [r.pedidoId] : [];
      ids.forEach((id) => {
        if (id && r.numero) map.set(id, r.numero);
      });
    });
    return map;
  }, [remitos]);

  const filtered = pedidosPendientes.filter((pedido) => {
    const cliente = clientes.find((c) => c.id === pedido.clienteId);
    const hay = searchTerm.toLowerCase();
    const matchTexto =
      pedido.numero.toLowerCase().includes(hay) ||
      (pedido.presupuestoNumero || '').toLowerCase().includes(hay) ||
      (cliente?.nombre || '').toLowerCase().includes(hay);
    const esMostrador = pedido.canal === 'mostrador';
    const matchOrigen =
      origenFiltro === 'todos' ||
      (origenFiltro === 'mostrador' && esMostrador) ||
      (origenFiltro === 'pedido' && !esMostrador);
    return matchTexto && matchOrigen;
  });

  const totalImporte = filtered.reduce((acc, p) => acc + Number(p.total || 0), 0);

  const openNuevaFactura = (initialData = null) => {
    setModalInitialData(initialData);
    setShowNuevaFactura(true);
  };

  const handleFacturarPedido = (pedido: PedidoVenta) => {
    openNuevaFactura({
      pedidoId: pedido.id,
      clienteId: pedido.clienteId,
      remitoId: pedido.remitoId || '',
      observaciones: pedido.observaciones || '',
      lineas: itemsPedidoALineas(pedido.items, productos),
    });
  };

  useEffect(() => {
    if (facturaAutoAbierta.current || !pedidoDestacado || !can('orders:invoice')) return;
    const pedido = pedidosPendientes.find((p) => p.id === pedidoDestacado);
    if (!pedido) return;
    facturaAutoAbierta.current = true;
    handleFacturarPedido(pedido);
    // Abrir una sola vez el pendiente indicado por ?pedido=
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [pedidoDestacado, pedidosPendientes, can, productos]);

  const handleGoFiscal = (factura: FacturaResumen) => {
    setFacturaPreseleccionada(factura);
    changeTab('fiscal');
  };

  return (
    <PageShell title="A Facturar">
      <p className="mb-4 rounded-xl border border-sky-200/70 bg-sky-50/80 px-4 py-3 text-sm text-sky-950 dark:border-sky-900/40 dark:bg-sky-950/30 dark:text-sky-100">
        Solo pedidos <strong>autorizados</strong> sin factura. El stock ya se movió si hay remito (o
        en mostrador). La venta de mostrador no se carga acá:{' '}
        <Link to="/ventas" className="font-semibold underline">
          Mostrador
        </Link>
        . Autorizá en{' '}
        <Link to="/pedidos" className="font-semibold underline">
          Pedidos
        </Link>
        .
      </p>
      {!can('orders:invoice') && tab === 'pendientes' && (
        <p className="rounded-xl border border-amber-200/60 bg-amber-50/80 px-4 py-2 text-sm text-amber-900 dark:border-amber-900/40 dark:bg-amber-950/30 dark:text-amber-200">
          Tu rol no puede generar facturas.
        </p>
      )}

      <div>
        <div className="mb-6 flex flex-wrap items-center justify-between gap-4">
          <div className="flex flex-wrap gap-2">
            {TABS.map((t) => {
              const Icon = t.icon;
              return (
                <button
                  key={t.id}
                  type="button"
                  onClick={() => changeTab(t.id)}
                  className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-sm font-medium transition ${
                    tab === t.id
                      ? 'bg-sky-600 text-white dark:bg-indigo-600'
                      : 'bg-pastel-mist text-pastel-ink hover:bg-white dark:bg-slate-800 dark:text-slate-200'
                  }`}
                >
                  <Icon size={16} />
                  {t.label}
                </button>
              );
            })}
          </div>
          {can('orders:invoice') && (
            <button
              type="button"
              onClick={() => openNuevaFactura()}
              className="btn-warning inline-flex shrink-0 items-center gap-2"
            >
              <Plus size={18} />
              Nueva Factura
            </button>
          )}
        </div>

        {tab === 'pendientes' && (
          <>
            <div className="mb-6 grid gap-4 sm:grid-cols-3">
              <div className="card p-4">
                <p className="text-sm text-pastel-muted dark:text-slate-400">Pedidos listos</p>
                <p className="text-2xl font-bold">{filtered.length}</p>
              </div>
              <div className="card p-4 sm:col-span-2">
                <p className="text-sm text-pastel-muted dark:text-slate-400">Importe total a facturar</p>
                <p className="text-2xl font-bold text-sky-700 dark:text-indigo-400">
                  ${totalImporte.toLocaleString('es-AR')}
                </p>
              </div>
            </div>

            <div className="mb-6 flex flex-col gap-3 sm:flex-row sm:items-center">
              <div className="relative max-w-md flex-1">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-pastel-muted" size={20} />
                <input
                  type="text"
                  placeholder="Buscar por pedido, presupuesto o cliente..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="input-field pl-10"
                />
              </div>
              <select
                value={origenFiltro}
                onChange={(e) =>
                  setOrigenFiltro(e.target.value as 'todos' | 'pedido' | 'mostrador')
                }
                className="select-field max-w-xs"
                aria-label="Filtrar por origen"
              >
                <option value="todos">Todos los orígenes</option>
                <option value="pedido">Pedidos</option>
                <option value="mostrador">Mostrador</option>
              </select>
            </div>

            <div className="card overflow-hidden p-0">
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead>
                    <tr className="table-header">
                      <th className="p-4 text-left">Pedido</th>
                      <th className="p-4 text-left">Origen</th>
                      <th className="p-4 text-left">Cliente</th>
                      <th className="p-4 text-left">Remito</th>
                      <th className="p-4 text-left">Fecha</th>
                      <th className="p-4 text-center">Ítems</th>
                      <th className="p-4 text-right">Total</th>
                      <th className="p-4 text-right">Acción</th>
                    </tr>
                  </thead>
                  <tbody>
                    {filtered.map((pedido, index) => {
                      const cliente = clientes.find((c) => c.id === pedido.clienteId);
                      const remitoNro =
                        pedido.remitoNumero || remitoPorPedido.get(pedido.id) || (pedido.remitoId ? 'Sí' : '—');
                      const origen = pedido.canal === 'mostrador' ? 'Mostrador' : 'Pedido';
                      return (
                        <motion.tr
                          key={pedido.id}
                          initial={{ opacity: 0 }}
                          animate={{ opacity: 1 }}
                          transition={{ delay: index * 0.03 }}
                          className={`table-row ${
                            pedidoDestacado === pedido.id
                              ? 'bg-sky-50/90 ring-2 ring-inset ring-sky-400 dark:bg-indigo-950/40'
                              : ''
                          }`}
                        >
                          <td className="p-4 font-mono text-sky-700 dark:text-indigo-400">
                            {pedido.numero}
                          </td>
                          <td className="p-4">
                            <span className={origen === 'Mostrador' ? 'badge-info' : 'badge-neutral'}>
                              {origen}
                            </span>
                          </td>
                          <td className="p-4">{cliente?.nombre || pedido.clienteNombre || '-'}</td>
                          <td className="p-4 font-mono text-sm text-pastel-muted">{remitoNro}</td>
                          <td className="p-4 text-pastel-muted">
                            {pedido.fecha ? new Date(pedido.fecha).toLocaleDateString('es-AR') : '-'}
                          </td>
                          <td className="p-4 text-center text-pastel-muted">
                            {pedido.items?.length || 0}
                          </td>
                          <td className="p-4 text-right font-semibold">
                            ${Number(pedido.total || 0).toLocaleString('es-AR')}
                          </td>
                          <td className="p-4 text-right">
                            {can('orders:invoice') ? (
                              <button
                                type="button"
                                onClick={() => handleFacturarPedido(pedido)}
                                className="btn-primary inline-flex items-center gap-2 py-2 text-sm"
                              >
                                <Receipt size={16} />
                                Facturar
                              </button>
                            ) : (
                              <span className="text-xs text-pastel-muted">Sin permiso</span>
                            )}
                          </td>
                        </motion.tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
              {filtered.length === 0 && (
                <div className="py-12 text-center">
                  <FileText size={48} className="mx-auto mb-4 text-pastel-muted/40" />
                  <p className="text-pastel-muted">No hay pedidos autorizados pendientes</p>
                  <p className="mt-2 text-sm text-pastel-muted">
                    Autorizá en{' '}
                    <Link to="/pedidos" className="font-medium text-sky-700 dark:text-indigo-400">
                      Pedidos
                    </Link>{' '}
                    o registrá una venta en{' '}
                    <Link to="/ventas" className="font-medium text-sky-700 dark:text-indigo-400">
                      Mostrador
                    </Link>
                  </p>
                </div>
              )}
            </div>
          </>
        )}

        {tab === 'historial' && <FacturasHistorialPanel onGoFiscal={handleGoFiscal} />}

        {tab === 'fiscal' && (
          <ComprobantesFiscalPanel
            facturaPreseleccionada={facturaPreseleccionada}
            onPreseleccionConsumida={() => setFacturaPreseleccionada(null)}
          />
        )}
      </div>

      <NuevaFacturaModal
        isOpen={showNuevaFactura}
        onClose={() => {
          setShowNuevaFactura(false);
          setModalInitialData(null);
        }}
        initialData={modalInitialData}
        onSuccess={() => {
          changeTab('historial');
          toast.success('Factura creada. Emití CAE en la pestaña Fiscal AFIP.', {
            action: {
              label: 'Fiscal AFIP',
              onClick: () => changeTab('fiscal'),
            },
          });
        }}
      />
    </PageShell>
  );
}
