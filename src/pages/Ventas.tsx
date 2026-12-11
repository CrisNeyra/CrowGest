import { useMemo, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import { Plus, Search, ShoppingCart, Trash2, X, Minus, FileText, Download } from 'lucide-react';
import { toast } from 'sonner';
import { jsPDF } from 'jspdf';
import 'jspdf-autotable';
import * as XLSX from 'xlsx';
import PageShell from '../components/ui/PageShell';
import { useClientes, useProductos } from '../hooks/useMaestros';
import { useVentas } from '../hooks/useVentas';
import { mulMoney, sumMoney } from '../utils/money';
import type { LineaCarrito, ProductoCatalogo } from '../types/ventas';

type PdfDoc = { autoTable: (opts: Record<string, unknown>) => void };

export default function Ventas() {
  const navigate = useNavigate();
  const { ventas, addVenta } = useVentas();
  const { clientes } = useClientes();
  const { productos } = useProductos();
  const [searchTerm, setSearchTerm] = useState('');
  const [showModal, setShowModal] = useState(false);
  const [selectedCliente, setSelectedCliente] = useState('');
  const [carrito, setCarrito] = useState<LineaCarrito[]>([]);
  const [productoSearch, setProductoSearch] = useState('');

  const filteredVentas = useMemo(
    () =>
      ventas
        .filter((venta) => {
          const cliente = clientes.find((c) => c.id === venta.clienteId);
          return (
            venta.numero.toLowerCase().includes(searchTerm.toLowerCase()) ||
            (cliente?.nombre || '').toLowerCase().includes(searchTerm.toLowerCase())
          );
        })
        .reverse(),
    [ventas, clientes, searchTerm]
  );

  const filteredProductos = productos.filter(
    (p: ProductoCatalogo) =>
      p.nombre.toLowerCase().includes(productoSearch.toLowerCase()) ||
      (p.codigo || '').toLowerCase().includes(productoSearch.toLowerCase())
  );

  const agregarAlCarrito = (producto: ProductoCatalogo) => {
    const existente = carrito.find((item) => item.productoId === producto.id);
    if (existente) {
      if (existente.cantidad < producto.stock) {
        setCarrito(
          carrito.map((item) =>
            item.productoId === producto.id ? { ...item, cantidad: item.cantidad + 1 } : item
          )
        );
      }
    } else if (producto.stock > 0) {
      setCarrito([
        ...carrito,
        {
          productoId: producto.id,
          nombre: producto.nombre,
          precio: Number(producto.precio),
          cantidad: 1,
          stockDisponible: Number(producto.stock),
        },
      ]);
    }
  };

  const actualizarCantidad = (productoId: string, nuevaCantidad: number) => {
    if (nuevaCantidad <= 0) {
      setCarrito(carrito.filter((item) => item.productoId !== productoId));
    } else {
      setCarrito(
        carrito.map((item) =>
          item.productoId === productoId
            ? { ...item, cantidad: Math.min(nuevaCantidad, item.stockDisponible) }
            : item
        )
      );
    }
  };

  const eliminarDelCarrito = (productoId: string) => {
    setCarrito(carrito.filter((item) => item.productoId !== productoId));
  };

  const calcularTotal = () => sumMoney(carrito.map((item) => mulMoney(item.precio, item.cantidad)));

  const handleSubmit = async () => {
    if (!selectedCliente || carrito.length === 0) return;
    try {
      const created = await addVenta({
        clienteId: selectedCliente,
        items: carrito.map((item) => ({
          productoId: item.productoId,
          nombre: item.nombre,
          cantidad: item.cantidad,
          precioUnitario: item.precio,
          subtotal: mulMoney(item.precio, item.cantidad),
        })),
        total: calcularTotal(),
      });
      const pedidoQs = created?.pedidoId
        ? `?pedido=${encodeURIComponent(created.pedidoId)}`
        : '';
      toast.success('Venta de mostrador registrada. Stock descontado y remito emitido.', {
        action: {
          label: 'Facturar',
          onClick: () => navigate(`/pedidos-a-facturar${pedidoQs}`),
        },
      });
      setShowModal(false);
      setSelectedCliente('');
      setCarrito([]);
      setProductoSearch('');
    } catch (error) {
      console.error(error);
      toast.error(error instanceof Error ? error.message : 'Hubo un error al registrar la venta');
    }
  };

  const exportToPDF = () => {
    const doc = new jsPDF();
    doc.text('Mostrador - CrowGest', 14, 15);
    const tableData = filteredVentas.map((venta) => {
      const cliente = clientes.find((c) => c.id === venta.clienteId);
      return [
        venta.numero,
        cliente?.nombre || 'Desconocido',
        new Date(venta.fecha).toLocaleDateString('es-AR'),
        String(venta.items?.length || 0),
        `$${Number(venta.total || 0).toLocaleString('es-AR')}`,
        venta.estado || '',
      ];
    });
    (doc as unknown as PdfDoc).autoTable({
      head: [['Número', 'Cliente', 'Fecha', 'Items', 'Total', 'Estado']],
      body: tableData,
      startY: 25,
    });
    doc.save('mostrador_crowgest.pdf');
    toast.success('PDF exportado correctamente');
  };

  const exportToExcel = () => {
    const dataToExport = filteredVentas.map((venta) => {
      const cliente = clientes.find((c) => c.id === venta.clienteId);
      return {
        Número: venta.numero,
        Cliente: cliente?.nombre || 'Desconocido',
        Fecha: new Date(venta.fecha).toLocaleDateString('es-AR'),
        Items: venta.items?.length || 0,
        Total: venta.total,
        Estado: venta.estado,
      };
    });
    const ws = XLSX.utils.json_to_sheet(dataToExport);
    const wb = XLSX.utils.book_new();
    XLSX.utils.book_append_sheet(wb, ws, 'Mostrador');
    XLSX.writeFile(wb, 'mostrador_crowgest.xlsx');
    toast.success('Excel exportado correctamente');
  };

  return (
    <PageShell title="Mostrador">
      <div>
        <p className="mb-6 rounded-xl border border-sky-200/70 bg-sky-50/80 px-4 py-3 text-sm text-sky-950 dark:border-sky-900/40 dark:bg-sky-950/30 dark:text-sky-100">
          Venta rápida con descuento de stock y remito automático. No reemplaza el ciclo presupuesto
          → pedido. Para facturar un pedido autorizado usá{' '}
          <Link to="/pedidos-a-facturar" className="font-semibold underline">
            A Facturar
          </Link>
          .
        </p>
        <div className="mb-6 flex flex-col justify-between gap-4 sm:flex-row">
          <div className="relative max-w-md flex-1">
            <Search
              className="absolute left-3 top-1/2 -translate-y-1/2 text-pastel-muted dark:text-slate-500"
              size={20}
            />
            <input
              type="text"
              placeholder="Buscar ventas de mostrador..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="input-field pl-10"
            />
          </div>
          <div className="flex gap-3">
            <button type="button" onClick={exportToPDF} className="btn-secondary">
              <FileText size={18} className="text-red-500" /> PDF
            </button>
            <button type="button" onClick={exportToExcel} className="btn-secondary">
              <Download size={18} className="text-emerald-500" /> Excel
            </button>
            <button type="button" onClick={() => setShowModal(true)} className="btn-primary">
              <Plus size={18} /> Nueva venta
            </button>
          </div>
        </div>

        <div className="card overflow-hidden p-0">
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="table-header">
                  <th className="p-4 text-left">Número</th>
                  <th className="p-4 text-left">Cliente</th>
                  <th className="p-4 text-left">Fecha</th>
                  <th className="p-4 text-center">Ítems</th>
                  <th className="p-4 text-right">Total</th>
                  <th className="p-4 text-center">Estado</th>
                </tr>
              </thead>
              <tbody>
                {filteredVentas.map((venta, index) => {
                  const cliente = clientes.find((c) => c.id === venta.clienteId);
                  return (
                    <motion.tr
                      key={venta.id}
                      initial={{ opacity: 0 }}
                      animate={{ opacity: 1 }}
                      transition={{ delay: index * 0.03 }}
                      className="table-row"
                    >
                      <td className="p-4">
                        <span className="font-mono text-sky-700 dark:text-indigo-400">{venta.numero}</span>
                      </td>
                      <td className="p-4 text-pastel-ink dark:text-slate-100">
                        {cliente?.nombre || 'Cliente eliminado'}
                      </td>
                      <td className="p-4 text-pastel-muted dark:text-slate-400">
                        {new Date(venta.fecha).toLocaleDateString('es-AR', {
                          day: '2-digit',
                          month: 'short',
                          year: 'numeric',
                          hour: '2-digit',
                          minute: '2-digit',
                        })}
                      </td>
                      <td className="p-4 text-center text-pastel-muted dark:text-slate-400">
                        {venta.items?.length || 0} producto(s)
                      </td>
                      <td className="p-4 text-right font-semibold text-pastel-ink dark:text-slate-100">
                        ${Number(venta.total || 0).toLocaleString('es-AR')}
                      </td>
                      <td className="p-4 text-center">
                        <span className="badge-success">{venta.estado}</span>
                      </td>
                    </motion.tr>
                  );
                })}
              </tbody>
            </table>
          </div>

          {filteredVentas.length === 0 && (
            <div className="py-12 text-center">
              <ShoppingCart size={48} className="mx-auto mb-4 text-pastel-muted/40 dark:text-slate-700" />
              <p className="text-pastel-muted dark:text-slate-500">No hay ventas de mostrador</p>
            </div>
          )}
        </div>

        <AnimatePresence>
          {showModal && (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="modal-overlay"
              onClick={() => setShowModal(false)}
            >
              <motion.div
                initial={{ opacity: 0, scale: 0.95 }}
                animate={{ opacity: 1, scale: 1 }}
                exit={{ opacity: 0, scale: 0.95 }}
                className="modal-content flex max-h-[90vh] max-w-4xl flex-col overflow-hidden p-0"
                onClick={(e) => e.stopPropagation()}
              >
                <div className="flex items-center justify-between border-b border-edge-light p-6 dark:border-slate-800">
                  <h2 className="text-xl font-bold text-pastel-ink dark:text-slate-100">
                    Nueva venta de mostrador
                  </h2>
                  <button
                    type="button"
                    onClick={() => setShowModal(false)}
                    className="rounded-lg p-2 text-pastel-muted transition-colors hover:bg-pastel-mist hover:text-pastel-ink dark:text-slate-400 dark:hover:bg-slate-800 dark:hover:text-slate-100"
                  >
                    <X size={20} />
                  </button>
                </div>

                <div className="flex flex-1 flex-col overflow-hidden lg:flex-row">
                  <div className="flex-1 overflow-y-auto border-edge-light p-6 lg:border-r dark:border-slate-800">
                    <div className="mb-4">
                      <label className="label">Cliente</label>
                      <select
                        value={selectedCliente}
                        onChange={(e) => setSelectedCliente(e.target.value)}
                        className="select-field"
                      >
                        <option value="">Seleccionar cliente</option>
                        {clientes.map((cliente) => (
                          <option key={cliente.id} value={cliente.id}>
                            {cliente.nombre}
                          </option>
                        ))}
                      </select>
                    </div>

                    <div className="mb-4">
                      <label className="label">Buscar productos</label>
                      <div className="relative">
                        <Search
                          className="absolute left-3 top-1/2 -translate-y-1/2 text-pastel-muted dark:text-slate-500"
                          size={18}
                        />
                        <input
                          type="text"
                          value={productoSearch}
                          onChange={(e) => setProductoSearch(e.target.value)}
                          placeholder="Buscar por nombre o código..."
                          className="input-field pl-10"
                        />
                      </div>
                    </div>

                    <div className="max-h-80 space-y-2 overflow-y-auto">
                      {filteredProductos.map((producto: ProductoCatalogo) => (
                        <div
                          key={producto.id}
                          onClick={() => agregarAlCarrito(producto)}
                          onKeyDown={(e) => {
                            if (e.key === 'Enter') agregarAlCarrito(producto);
                          }}
                          role="button"
                          tabIndex={0}
                          className={`cursor-pointer rounded-xl border p-3 transition-all ${
                            producto.stock === 0
                              ? 'cursor-not-allowed border-edge-light bg-pastel-mist/40 opacity-50 dark:border-slate-800 dark:bg-slate-800/30'
                              : 'border-edge-light bg-white/70 hover:border-sky-500/50 hover:bg-white dark:border-slate-700 dark:bg-slate-800 dark:hover:border-indigo-500/50 dark:hover:bg-slate-700'
                          }`}
                        >
                          <div className="flex items-center justify-between">
                            <div>
                              <p className="font-medium text-pastel-ink dark:text-slate-100">
                                {producto.nombre}
                              </p>
                              <p className="text-xs text-pastel-muted dark:text-slate-400">
                                {producto.codigo}
                              </p>
                            </div>
                            <div className="text-right">
                              <p className="font-semibold text-pastel-ink dark:text-slate-100">
                                ${Number(producto.precio).toLocaleString('es-AR')}
                              </p>
                              <p
                                className={`text-xs ${
                                  producto.stock <= (producto.stockMinimo || 0)
                                    ? 'text-amber-600 dark:text-amber-400'
                                    : 'text-pastel-muted dark:text-slate-500'
                                }`}
                              >
                                Stock: {producto.stock}
                              </p>
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>

                  <div className="flex w-full flex-col bg-pastel-mist/40 p-6 dark:bg-slate-800/30 lg:w-96">
                    <h3 className="mb-4 flex items-center gap-2 text-lg font-semibold text-pastel-ink dark:text-slate-100">
                      <ShoppingCart size={20} />
                      Carrito ({carrito.length})
                    </h3>

                    <div className="mb-4 flex-1 space-y-3 overflow-y-auto">
                      {carrito.length === 0 ? (
                        <p className="py-8 text-center text-pastel-muted dark:text-slate-500">
                          El carrito está vacío
                        </p>
                      ) : (
                        carrito.map((item) => (
                          <div
                            key={item.productoId}
                            className="rounded-xl border border-edge-light bg-white p-3 dark:border-slate-700 dark:bg-slate-800"
                          >
                            <div className="mb-2 flex items-start justify-between">
                              <p className="text-sm font-medium text-pastel-ink dark:text-slate-100">
                                {item.nombre}
                              </p>
                              <button
                                type="button"
                                onClick={() => eliminarDelCarrito(item.productoId)}
                                className="text-pastel-muted transition-colors hover:text-red-500 dark:text-slate-400 dark:hover:text-red-400"
                              >
                                <Trash2 size={14} />
                              </button>
                            </div>
                            <div className="flex items-center justify-between">
                              <div className="flex items-center gap-2">
                                <button
                                  type="button"
                                  onClick={() => actualizarCantidad(item.productoId, item.cantidad - 1)}
                                  className="flex h-7 w-7 items-center justify-center rounded bg-pastel-mist text-pastel-ink transition-colors hover:bg-edge-light dark:bg-slate-700 dark:text-slate-100 dark:hover:bg-slate-600"
                                >
                                  <Minus size={14} />
                                </button>
                                <span className="w-8 text-center text-pastel-ink dark:text-slate-100">
                                  {item.cantidad}
                                </span>
                                <button
                                  type="button"
                                  onClick={() => actualizarCantidad(item.productoId, item.cantidad + 1)}
                                  className="flex h-7 w-7 items-center justify-center rounded bg-pastel-mist text-pastel-ink transition-colors hover:bg-edge-light dark:bg-slate-700 dark:text-slate-100 dark:hover:bg-slate-600"
                                >
                                  <Plus size={14} />
                                </button>
                              </div>
                              <p className="font-semibold text-sky-700 dark:text-indigo-400">
                                ${mulMoney(item.precio, item.cantidad).toLocaleString('es-AR')}
                              </p>
                            </div>
                          </div>
                        ))
                      )}
                    </div>

                    <div className="border-t border-edge-light pt-4 dark:border-slate-700">
                      <div className="mb-4 flex items-center justify-between">
                        <span className="text-pastel-muted dark:text-slate-400">Total</span>
                        <span className="text-2xl font-bold text-pastel-ink dark:text-slate-100">
                          ${calcularTotal().toLocaleString('es-AR')}
                        </span>
                      </div>
                      <button
                        type="button"
                        onClick={handleSubmit}
                        disabled={!selectedCliente || carrito.length === 0}
                        className="btn-primary w-full"
                      >
                        Confirmar venta (sin factura fiscal)
                      </button>
                    </div>
                  </div>
                </div>
              </motion.div>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </PageShell>
  );
}
