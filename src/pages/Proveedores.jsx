import { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Search, Edit, Trash2, Mail, Phone, MapPin, X, DollarSign } from 'lucide-react';
import { toast } from 'sonner';
import PageShell from '../components/ui/PageShell';
import FilterBar from '../components/ui/FilterBar';
import { useConfirm } from '../components/ui/ConfirmDialog';
import { useData } from '../context/DataContext';
import { useProveedores } from '../hooks/useMaestros';
import { usePermissions } from '../context/PermissionsContext';
import { isValidCuit, normalizeCuit } from '../utils/cuit';

const EMPTY_PROVEEDOR = {
  nombre: '',
  cuit: '',
  direccion: '',
  telefono: '',
  email: '',
  contacto: '',
  banco: '',
  cbu: '',
  aliasCbu: '',
  titularCuenta: '',
};

export default function Proveedores() {
  const {
    comprobantesProveedor,
    loading: dataLoading,
    addPago,
  } = useData();
  const {
    proveedores,
    loading: proveedoresLoading,
    addProveedor,
    updateProveedor,
    deleteProveedor,
  } = useProveedores();
  const { can } = usePermissions();
  const canWrite = can('maestros:write');
  const loading = dataLoading || proveedoresLoading;
  const confirm = useConfirm();
  const [searchTerm, setSearchTerm] = useState('');
  const [showModal, setShowModal] = useState(false);
  const [showPagoModal, setShowPagoModal] = useState(false);
  const [editingProveedor, setEditingProveedor] = useState(null);
  const [selectedProveedor, setSelectedProveedor] = useState(null);
  const [selectedComprobante, setSelectedComprobante] = useState('');
  const [pagoMonto, setPagoMonto] = useState('');
  const [formData, setFormData] = useState(EMPTY_PROVEEDOR);

  const filteredProveedores = proveedores.filter((proveedor) => {
    const term = searchTerm.toLowerCase();
    return (
      (proveedor.nombre || '').toLowerCase().includes(term) ||
      (proveedor.contacto || '').toLowerCase().includes(term) ||
      (proveedor.cuit || '').includes(term)
    );
  });

  const totalDeuda = proveedores.reduce((total, p) => total + (p.saldoPendiente || 0), 0);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!formData.nombre.trim() || !formData.direccion.trim()) {
      toast.error('Razón social y dirección son obligatorios');
      return;
    }
    if (formData.cuit && !isValidCuit(formData.cuit)) {
      toast.error('CUIT inválido');
      return;
    }
    const payload = {
      ...formData,
      cuit: formData.cuit ? normalizeCuit(formData.cuit) : '',
    };
    try {
      if (editingProveedor) {
        await updateProveedor(editingProveedor.id, payload);
        toast.success('Proveedor actualizado correctamente');
      } else {
        await addProveedor(payload);
        toast.success('Proveedor creado correctamente');
      }
      setShowModal(false);
      setEditingProveedor(null);
      setFormData(EMPTY_PROVEEDOR);
    } catch (error) {
      console.error(error);
      toast.error('Hubo un error al guardar el proveedor');
    }
  };

  const handleEdit = (proveedor) => {
    setEditingProveedor(proveedor);
    setFormData({
      nombre: proveedor.nombre || '',
      cuit: proveedor.cuit || '',
      direccion: proveedor.direccion || '',
      telefono: proveedor.telefono || '',
      email: proveedor.email || '',
      contacto: proveedor.contacto || '',
      banco: proveedor.banco || '',
      cbu: proveedor.cbu || '',
      aliasCbu: proveedor.aliasCbu || '',
      titularCuenta: proveedor.titularCuenta || '',
    });
    setShowModal(true);
  };

  const handleDelete = async (id) => {
    const ok = await confirm({
      message: '¿Estás seguro de eliminar este proveedor?',
      danger: true,
      confirmLabel: 'Eliminar',
    });
    if (!ok) return;
    try {
      await deleteProveedor(id);
      toast.success('Proveedor eliminado');
    } catch (error) {
      console.error(error);
      toast.error('Hubo un error al eliminar el proveedor');
    }
  };

  const handlePago = async () => {
    if (!selectedProveedor || !pagoMonto) return;
    const monto = parseFloat(pagoMonto);
    const comprobante = selectedComprobante
      ? comprobantesProveedor.find((c) => c.id === selectedComprobante)
      : null;
    const maximo = comprobante?.saldoPendiente ?? selectedProveedor.saldoPendiente ?? 0;
    if (monto <= 0 || monto > maximo) {
      toast.error('El monto no puede superar la deuda seleccionada');
      return;
    }
    try {
      await addPago({
        tipo: 'proveedor',
        proveedorId: selectedProveedor.id,
        comprobanteProveedorId: selectedComprobante || null,
        monto: monto,
        metodoPago: 'transferencia'
      });
      toast.success('Pago registrado correctamente');
      setShowPagoModal(false);
      setSelectedProveedor(null);
      setSelectedComprobante('');
      setPagoMonto('');
    } catch (error) {
      console.error(error);
      toast.error('Hubo un error al registrar el pago');
    }
  };

  return (
    <PageShell title="Proveedores">
      <div>
        <div className="card mb-6 bg-gradient-to-r from-rose-500/5 to-rose-600/10 border-rose-200/60 dark:border-rose-900/40">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-pastel-muted dark:text-slate-400">Deuda Total a Proveedores</p>
              <p className="text-3xl font-bold text-rose-600 dark:text-rose-400">${totalDeuda.toLocaleString()}</p>
            </div>
            <div className="p-4 rounded-xl bg-rose-100 dark:bg-rose-500/20">
              <DollarSign size={32} className="text-rose-600 dark:text-rose-400" />
            </div>
          </div>
        </div>

        <div className="mb-6">
          <FilterBar onNew={canWrite ? () => { setEditingProveedor(null); setFormData(EMPTY_PROVEEDOR); setShowModal(true); } : undefined} newLabel="Nuevo">
            <FilterBar.Group label="Buscar por" className="sm:max-w-md">
              <div className="relative">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-cg-muted" size={18} />
                <input
                  type="text"
                  placeholder="Nombre del proveedor..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="input-field pl-10"
                />
              </div>
            </FilterBar.Group>
          </FilterBar>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {loading &&
            Array.from({ length: 6 }).map((_, i) => (
              <div key={`sk-${i}`} className="card animate-pulse h-48 bg-cg-panel dark:bg-slate-800/50" />
            ))}
          {!loading &&
            filteredProveedores.map((proveedor, index) => (
            (() => {
              const pendientesProveedor = comprobantesProveedor.filter(
                (c) => c.proveedorId === proveedor.id && (c.saldoPendiente || 0) > 0
              );
              return (
            <motion.div
              key={proveedor.id}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: index * 0.05 }}
              className="card-hover"
            >
              <div className="flex items-start justify-between mb-4">
                <div className="flex items-center gap-3">
                  <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-rose-500 to-rose-600 flex items-center justify-center">
                    <span className="text-white font-bold text-lg">
                      {proveedor.nombre.charAt(0).toUpperCase()}
                    </span>
                  </div>
                  <div>
                    <h3 className="font-semibold text-pastel-ink dark:text-slate-100">{proveedor.nombre}</h3>
                    <p className="text-xs text-pastel-muted dark:text-slate-400">
                      CUIT: {proveedor.cuit || '-'}
                    </p>
                  </div>
                </div>
                <div className="flex gap-1">
                  {canWrite && (
                  <>
                  <button
                    onClick={() => handleEdit(proveedor)}
                    className="p-2 rounded-lg text-pastel-muted hover:bg-pastel-mist hover:text-pastel-ink transition-colors dark:text-slate-400 dark:hover:bg-slate-800 dark:hover:text-slate-100"
                  >
                    <Edit size={16} />
                  </button>
                  <button
                    onClick={() => handleDelete(proveedor.id)}
                    className="p-2 rounded-lg text-pastel-muted hover:bg-red-50 hover:text-red-600 transition-colors dark:text-slate-400 dark:hover:bg-red-900/30 dark:hover:text-red-400"
                  >
                    <Trash2 size={16} />
                  </button>
                  </>
                  )}
                </div>
              </div>

              <div className="space-y-2">
                <div className="flex items-center gap-2 text-pastel-muted dark:text-slate-400">
                  <Mail size={16} />
                  <span className="text-sm">{proveedor.email}</span>
                </div>
                <div className="flex items-center gap-2 text-pastel-muted dark:text-slate-400">
                  <Phone size={16} />
                  <span className="text-sm">{proveedor.telefono}</span>
                </div>
                <div className="flex items-center gap-2 text-pastel-muted dark:text-slate-400">
                  <MapPin size={16} />
                  <span className="text-sm">{proveedor.direccion}</span>
                </div>
              </div>

              <div className="mt-4 pt-4 border-t border-edge-light dark:border-slate-800">
                <div className="flex justify-between items-center mb-3">
                  <span className="text-sm text-pastel-muted dark:text-slate-400">Saldo Pendiente</span>
                  <span className={`font-bold text-lg ${
                    proveedor.saldoPendiente > 0
                      ? 'text-rose-600 dark:text-rose-400'
                      : 'text-emerald-600 dark:text-emerald-400'
                  }`}>
                    ${(proveedor.saldoPendiente || 0).toLocaleString()}
                  </span>
                </div>
                {pendientesProveedor.length > 0 && (
                  <p className="mb-3 text-xs text-pastel-muted dark:text-slate-400">
                    {pendientesProveedor.length} comprobante{pendientesProveedor.length === 1 ? '' : 's'} pendiente{pendientesProveedor.length === 1 ? '' : 's'}
                  </p>
                )}
                {proveedor.saldoPendiente > 0 && (
                  <button
                    onClick={() => {
                      setSelectedProveedor(proveedor);
                      setSelectedComprobante('');
                      setPagoMonto('');
                      setShowPagoModal(true);
                    }}
                    className="btn-secondary w-full text-sm"
                  >
                    <DollarSign size={16} />
                    Registrar Pago
                  </button>
                )}
              </div>
            </motion.div>
              );
            })()
          ))}
        </div>

        {!loading && filteredProveedores.length === 0 && (
          <div className="text-center py-12">
            <p className="text-pastel-muted dark:text-slate-500">No se encontraron proveedores</p>
          </div>
        )}

        {/* Modal Nuevo/Editar Proveedor */}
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
                className="modal-content max-w-lg"
                onClick={(e) => e.stopPropagation()}
              >
                <div className="flex items-center justify-between mb-6">
                  <h2 className="text-xl font-bold text-pastel-ink dark:text-slate-100">
                    {editingProveedor ? 'Editar Proveedor' : 'Nuevo Proveedor'}
                  </h2>
                  <button
                    onClick={() => setShowModal(false)}
                    className="p-2 rounded-lg text-pastel-muted hover:bg-pastel-mist hover:text-pastel-ink transition-colors dark:text-slate-400 dark:hover:bg-slate-800 dark:hover:text-slate-100"
                  >
                    <X size={20} />
                  </button>
                </div>

                <form onSubmit={handleSubmit} className="space-y-4">
                  <div>
                    <label className="label">Razón social</label>
                    <input
                      type="text"
                      value={formData.nombre}
                      onChange={(e) => setFormData({ ...formData, nombre: e.target.value })}
                      className="input-field"
                      required
                    />
                  </div>
                  <div>
                    <label className="label">CUIT</label>
                    <input
                      type="text"
                      value={formData.cuit}
                      onChange={(e) => setFormData({ ...formData, cuit: e.target.value })}
                      className="input-field"
                      placeholder="20-12345678-6"
                    />
                  </div>
                  <div>
                    <label className="label">Dirección</label>
                    <input
                      type="text"
                      value={formData.direccion}
                      onChange={(e) => setFormData({ ...formData, direccion: e.target.value })}
                      className="input-field"
                      required
                    />
                  </div>
                  <div>
                    <label className="label">Teléfono (opcional)</label>
                    <input
                      type="text"
                      value={formData.telefono}
                      onChange={(e) => setFormData({ ...formData, telefono: e.target.value })}
                      className="input-field"
                    />
                  </div>
                  <div>
                    <label className="label">Correo electrónico (opcional)</label>
                    <input
                      type="email"
                      value={formData.email}
                      onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                      className="input-field"
                    />
                  </div>
                  <div>
                    <label className="label">Persona de contacto (opcional)</label>
                    <input
                      type="text"
                      value={formData.contacto}
                      onChange={(e) => setFormData({ ...formData, contacto: e.target.value })}
                      className="input-field"
                    />
                  </div>
                  <div className="rounded-xl border border-edge-light p-3 dark:border-slate-700">
                    <p className="mb-3 text-sm font-semibold text-pastel-ink dark:text-slate-100">
                      Datos bancarios
                    </p>
                    <div className="space-y-3">
                      <div>
                        <label className="label">Banco</label>
                        <input
                          type="text"
                          value={formData.banco}
                          onChange={(e) => setFormData({ ...formData, banco: e.target.value })}
                          className="input-field"
                        />
                      </div>
                      <div>
                        <label className="label">CBU</label>
                        <input
                          type="text"
                          value={formData.cbu}
                          onChange={(e) => setFormData({ ...formData, cbu: e.target.value })}
                          className="input-field"
                          placeholder="22 dígitos"
                        />
                      </div>
                      <div>
                        <label className="label">Alias</label>
                        <input
                          type="text"
                          value={formData.aliasCbu}
                          onChange={(e) => setFormData({ ...formData, aliasCbu: e.target.value })}
                          className="input-field"
                        />
                      </div>
                      <div>
                        <label className="label">Titular de la cuenta</label>
                        <input
                          type="text"
                          value={formData.titularCuenta}
                          onChange={(e) => setFormData({ ...formData, titularCuenta: e.target.value })}
                          className="input-field"
                        />
                      </div>
                    </div>
                  </div>
                  <div className="flex gap-3 pt-4">
                    <button type="button" onClick={() => setShowModal(false)} className="btn-secondary flex-1">
                      Cancelar
                    </button>
                    <button type="submit" className="btn-primary flex-1">
                      {editingProveedor ? 'Guardar' : 'Crear'}
                    </button>
                  </div>
                </form>
              </motion.div>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Modal Registrar Pago */}
        <AnimatePresence>
          {showPagoModal && selectedProveedor && (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="modal-overlay"
              onClick={() => setShowPagoModal(false)}
            >
              <motion.div
                initial={{ opacity: 0, scale: 0.95 }}
                animate={{ opacity: 1, scale: 1 }}
                exit={{ opacity: 0, scale: 0.95 }}
                className="modal-content max-w-md"
                onClick={(e) => e.stopPropagation()}
              >
                <div className="flex items-center justify-between mb-6">
                  <h2 className="text-xl font-bold text-pastel-ink dark:text-slate-100">Pago a Proveedor</h2>
                  <button
                    onClick={() => setShowPagoModal(false)}
                    className="p-2 rounded-lg text-pastel-muted hover:bg-pastel-mist hover:text-pastel-ink transition-colors dark:text-slate-400 dark:hover:bg-slate-800 dark:hover:text-slate-100"
                  >
                    <X size={20} />
                  </button>
                </div>

                <div className="space-y-4">
                  <div className="bg-pastel-mist border border-edge-light rounded-xl p-4 dark:bg-slate-800 dark:border-slate-700">
                    <div className="space-y-2">
                      <div className="flex justify-between">
                        <span className="text-pastel-muted dark:text-slate-400">Proveedor:</span>
                        <span className="text-pastel-ink dark:text-slate-100">{selectedProveedor.nombre}</span>
                      </div>
                      <div className="flex justify-between pt-2 border-t border-edge-light dark:border-slate-700">
                        <span className="text-pastel-muted dark:text-slate-400 font-medium">Deuda Actual:</span>
                        <span className="text-rose-600 dark:text-rose-400 font-bold">
                          ${selectedProveedor.saldoPendiente.toLocaleString()}
                        </span>
                      </div>
                    </div>
                  </div>

                  <div>
                    <label className="label">Imputar a</label>
                    <select
                      value={selectedComprobante}
                      onChange={(e) => {
                        const id = e.target.value;
                        setSelectedComprobante(id);
                        const comprobante = comprobantesProveedor.find((c) => c.id === id);
                        setPagoMonto(comprobante ? String(comprobante.saldoPendiente || '') : '');
                      }}
                      className="select-field"
                    >
                      <option value="">Deuda más antigua / saldo general</option>
                      {comprobantesProveedor
                        .filter(
                          (c) =>
                            c.proveedorId === selectedProveedor.id &&
                            (c.saldoPendiente || 0) > 0
                        )
                        .sort((a, b) => new Date(a.fecha) - new Date(b.fecha))
                        .map((c) => (
                          <option key={c.id} value={c.id}>
                            {c.numero} — {c.ordenCompraNumero || 'OC'} — ${c.saldoPendiente.toLocaleString()}
                          </option>
                        ))}
                    </select>
                  </div>

                  <div>
                    <label className="label">Monto a Pagar</label>
                    <input
                      type="number"
                      value={pagoMonto}
                      onChange={(e) => setPagoMonto(e.target.value)}
                      className="input-field"
                      min="0.01"
                      step="0.01"
                      max={
                        selectedComprobante
                          ? comprobantesProveedor.find((c) => c.id === selectedComprobante)?.saldoPendiente
                          : selectedProveedor.saldoPendiente
                      }
                      placeholder="Ingrese el monto"
                    />
                  </div>

                  <div className="flex gap-3 pt-4">
                    <button onClick={() => setShowPagoModal(false)} className="btn-secondary flex-1">
                      Cancelar
                    </button>
                    <button
                      onClick={handlePago}
                      disabled={
                        !pagoMonto ||
                        parseFloat(pagoMonto) <= 0 ||
                        parseFloat(pagoMonto) >
                          (selectedComprobante
                            ? comprobantesProveedor.find((c) => c.id === selectedComprobante)?.saldoPendiente || 0
                            : selectedProveedor.saldoPendiente || 0)
                      }
                      className="btn-success flex-1"
                    >
                      Confirmar Pago
                    </button>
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
