import { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Search, Edit, Trash2, X } from 'lucide-react';
import { toast } from 'sonner';
import PageShell from '../components/ui/PageShell';
import FilterBar from '../components/ui/FilterBar';
import DataTable from '../components/ui/DataTable';
import { useConfirm } from '../components/ui/ConfirmDialog';
import { useClientes } from '../hooks/useMaestros';
import { usePermissions } from '../context/PermissionsContext';
import { isValidCuit, normalizeCuit } from '../utils/cuit';

const EMPTY_CLIENTE = { nombre: '', cuit: '', direccion: '', telefono: '', email: '' };

export default function Clientes() {
  const { clientes, loading, addCliente, updateCliente, deleteCliente } = useClientes();
  const { can } = usePermissions();
  const canWrite = can('maestros:write');
  const confirm = useConfirm();
  const [searchTerm, setSearchTerm] = useState('');
  const [showModal, setShowModal] = useState(false);
  const [editingCliente, setEditingCliente] = useState(null);
  const [formData, setFormData] = useState(EMPTY_CLIENTE);

  const filteredClientes = clientes.filter((cliente) => {
    const term = searchTerm.toLowerCase();
    return (
      (cliente.nombre || '').toLowerCase().includes(term) ||
      (cliente.email || '').toLowerCase().includes(term) ||
      (cliente.cuit || '').includes(term)
    );
  });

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
      if (editingCliente) {
        await updateCliente(editingCliente.id, payload);
        toast.success('Cliente actualizado correctamente');
      } else {
        await addCliente(payload);
        toast.success('Cliente creado correctamente');
      }
      setShowModal(false);
      setEditingCliente(null);
      setFormData(EMPTY_CLIENTE);
    } catch (error) {
      console.error(error);
      toast.error('Hubo un error al guardar el cliente');
    }
  };

  const handleEdit = (cliente) => {
    setEditingCliente(cliente);
    setFormData({
      nombre: cliente.nombre || '',
      cuit: cliente.cuit || '',
      direccion: cliente.direccion || '',
      telefono: cliente.telefono || '',
      email: cliente.email || '',
    });
    setShowModal(true);
  };

  const handleDelete = async (id) => {
    const ok = await confirm({
      message: '¿Estás seguro de eliminar este cliente?',
      danger: true,
      confirmLabel: 'Eliminar',
    });
    if (!ok) return;
    try {
      await deleteCliente(id);
      toast.success('Cliente eliminado');
    } catch (error) {
      console.error(error);
      toast.error('Hubo un error al eliminar el cliente');
    }
  };

  const columns = [
    {
      key: 'nombre',
      header: 'Razón social',
      render: (c) => (
        <div className="flex items-center gap-2">
          <span className="flex h-7 w-7 items-center justify-center rounded-md bg-cg-primary/15 text-xs font-bold text-cg-primaryDark dark:bg-indigo-500/20 dark:text-indigo-300">
            {c.nombre?.charAt(0).toUpperCase()}
          </span>
          <span className="font-medium">{c.nombre}</span>
        </div>
      ),
    },
    { key: 'cuit', header: 'CUIT', render: (c) => c.cuit || '-' },
    { key: 'email', header: 'Email', render: (c) => c.email || '-' },
    { key: 'telefono', header: 'Teléfono', render: (c) => c.telefono || '-' },
    { key: 'direccion', header: 'Dirección', render: (c) => c.direccion || '-' },
    {
      key: 'saldo',
      header: 'Saldo',
      align: 'right',
      render: (c) => (
        <span
          className={`font-semibold ${
            c.saldo > 0
              ? 'text-amber-600 dark:text-amber-400'
              : c.saldo < 0
                ? 'text-emerald-600 dark:text-emerald-400'
                : 'text-cg-muted'
          }`}
        >
          ${Math.abs(c.saldo || 0).toLocaleString()}
          {c.saldo > 0 ? ' (debe)' : c.saldo < 0 ? ' (a favor)' : ''}
        </span>
      ),
    },
    {
      key: 'acciones',
      header: 'Acciones',
      align: 'center',
      render: (c) =>
        canWrite ? (
        <div className="flex items-center justify-center gap-1">
          <button
            onClick={() => handleEdit(c)}
            className="rounded-md p-1.5 text-cg-muted transition hover:bg-cg-primary/10 hover:text-cg-primaryDark dark:hover:bg-slate-700"
            title="Editar"
          >
            <Edit size={16} />
          </button>
          <button
            onClick={() => handleDelete(c.id)}
            className="rounded-md p-1.5 text-cg-muted transition hover:bg-red-50 hover:text-red-600 dark:hover:bg-red-900/30 dark:hover:text-red-400"
            title="Eliminar"
          >
            <Trash2 size={16} />
          </button>
        </div>
        ) : null,
    },
  ];

  return (
    <PageShell title="Clientes">
      <FilterBar onNew={canWrite ? () => { setEditingCliente(null); setFormData(EMPTY_CLIENTE); setShowModal(true); } : undefined} newLabel="Nuevo">
        <FilterBar.Group label="Buscar por" className="sm:max-w-md">
          <div className="relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-cg-muted" size={18} />
            <input
              type="text"
              placeholder="Razón social, CUIT o email..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="input-field pl-10"
            />
          </div>
        </FilterBar.Group>
      </FilterBar>

      <DataTable
        columns={columns}
        rows={filteredClientes}
        loading={loading}
        emptyMessage="No se encontraron clientes"
      />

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
                className="modal-content max-w-md"
                onClick={(e) => e.stopPropagation()}
              >
                <div className="flex items-center justify-between mb-6">
                  <h2 className="text-xl font-bold text-pastel-ink dark:text-slate-100">
                    {editingCliente ? 'Editar Cliente' : 'Nuevo Cliente'}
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
                  <div className="flex gap-3 pt-4">
                    <button type="button" onClick={() => setShowModal(false)} className="btn-secondary flex-1">
                      Cancelar
                    </button>
                    <button type="submit" className="btn-primary flex-1">
                      {editingCliente ? 'Guardar' : 'Crear'}
                    </button>
                  </div>
                </form>
              </motion.div>
            </motion.div>
          )}
        </AnimatePresence>
    </PageShell>
  );
}
