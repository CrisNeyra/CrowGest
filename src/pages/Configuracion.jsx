import { useState } from 'react';
import { motion } from 'framer-motion';
import { Save, RefreshCw, Database, Palette, Bell, Shield, UploadCloud, Car } from 'lucide-react';
import { toast } from 'sonner';
import PageShell from '../components/ui/PageShell';
import { useData } from '../context/DataContext';
import { usePermissions } from '../context/PermissionsContext';
import { useConfirm } from '../components/ui/ConfirmDialog';
import { DATA_SOURCE } from '../config/dataSource';
import { cargarDemoRepuestos } from '../utils/seedDemoRepuestos';

export default function Configuracion() {
  const { migrateToFirebase } = useData();
  const { profile, usuarios, can, isAdmin, updateUserRole, roles, loading: permsLoading } = usePermissions();
  const confirm = useConfirm();
  const [isMigrating, setIsMigrating] = useState(false);
  const [isSeeding, setIsSeeding] = useState(false);
  const [settings, setSettings] = useState({
    nombreEmpresa: 'Mi Empresa',
    moneda: 'ARS',
    iva: '21',
    notificacionesStock: true,
    notificacionesVencimiento: true,
    backupAutomatico: false
  });

  const handleSave = () => {
    localStorage.setItem('crowgest_settings', JSON.stringify(settings));
    toast.success('Configuración guardada correctamente');
  };

  const handleResetData = async () => {
    const ok = await confirm({
      title: 'Eliminar datos locales',
      message: '¿Seguro? Esta acción no se puede deshacer.',
      danger: true,
      confirmLabel: 'Eliminar',
    });
    if (ok) {
      localStorage.removeItem('crowgest_data');
      window.location.reload();
    }
  };

  return (
    <PageShell title="Configuración">
      <div className="max-w-4xl">
        <div className="space-y-6">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="rounded-2xl border border-edge-light bg-white/70 p-6 shadow-sm backdrop-blur-sm dark:border-slate-800 dark:bg-slate-900"
          >
            <div className="flex items-center gap-3 mb-6">
              <div className="rounded-lg bg-sky-100 p-2 dark:bg-indigo-500/20">
                <Palette size={20} className="text-sky-700 dark:text-indigo-300" />
              </div>
              <h3 className="text-lg font-semibold text-pastel-ink dark:text-slate-100">General</h3>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div>
                <label className="mb-1.5 block text-sm font-medium text-pastel-muted dark:text-slate-300">Nombre de la Empresa</label>
                <input
                  type="text"
                  value={settings.nombreEmpresa}
                  onChange={(e) => setSettings({ ...settings, nombreEmpresa: e.target.value })}
                  className="w-full rounded-xl border border-edge-light bg-white/75 px-4 py-2.5 text-pastel-ink placeholder:text-pastel-muted focus:border-sky-500 focus:outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100"
                />
              </div>
              <div>
                <label className="mb-1.5 block text-sm font-medium text-pastel-muted dark:text-slate-300">Moneda</label>
                <select
                  value={settings.moneda}
                  onChange={(e) => setSettings({ ...settings, moneda: e.target.value })}
                  className="w-full rounded-xl border border-edge-light bg-white/75 px-4 py-2.5 text-pastel-ink focus:border-sky-500 focus:outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100"
                >
                  <option value="ARS">ARS - Peso Argentino</option>
                  <option value="USD">USD - Dólar</option>
                  <option value="EUR">EUR - Euro</option>
                  <option value="MXN">MXN - Peso Mexicano</option>
                </select>
              </div>
              <div>
                <label className="mb-1.5 block text-sm font-medium text-pastel-muted dark:text-slate-300">IVA (%)</label>
                <input
                  type="number"
                  value={settings.iva}
                  onChange={(e) => setSettings({ ...settings, iva: e.target.value })}
                  className="w-full rounded-xl border border-edge-light bg-white/75 px-4 py-2.5 text-pastel-ink placeholder:text-pastel-muted focus:border-sky-500 focus:outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100"
                  min="0"
                  max="100"
                />
              </div>
            </div>
          </motion.div>

          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="rounded-2xl border border-edge-light bg-white/70 p-6 shadow-sm backdrop-blur-sm dark:border-slate-800 dark:bg-slate-900"
          >
            <div className="flex items-center gap-3 mb-3">
              <div className="rounded-lg bg-emerald-100 p-2 dark:bg-emerald-500/20">
                <Database size={20} className="text-emerald-600 dark:text-emerald-300" />
              </div>
              <h3 className="text-lg font-semibold text-pastel-ink dark:text-slate-100">Fuente de datos</h3>
            </div>
            <p className="text-sm text-pastel-muted dark:text-slate-400">
              Modo actual:{' '}
              <span className="font-semibold text-pastel-ink dark:text-slate-100">{DATA_SOURCE}</span>
              {DATA_SOURCE === 'api'
                ? ' — maestros y ventas operativas van a PostgreSQL vía FastAPI. Órdenes de compra y bonificaciones siguen en Firestore.'
                : ' — la operación vive en Firestore (Firebase). PostgreSQL entra si VITE_DATA_SOURCE=api y Docker/backend están levantados.'}
            </p>
          </motion.div>

          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.1 }}
            className="rounded-2xl border border-edge-light bg-white/70 p-6 shadow-sm backdrop-blur-sm dark:border-slate-800 dark:bg-slate-900"
          >
            <div className="flex items-center gap-3 mb-6">
              <div className="rounded-lg bg-amber-100 p-2 dark:bg-amber-500/20">
                <Bell size={20} className="text-amber-600 dark:text-amber-300" />
              </div>
              <h3 className="text-lg font-semibold text-pastel-ink dark:text-slate-100">Notificaciones</h3>
            </div>

            <div className="space-y-4">
              <label className="flex cursor-pointer items-center justify-between rounded-xl border border-edge-light bg-white/70 p-4 transition-colors hover:bg-white/90 dark:border-slate-700 dark:bg-slate-800 dark:hover:bg-slate-700">
                <div>
                  <p className="font-medium text-pastel-ink dark:text-slate-100">Alertas de stock bajo</p>
                  <p className="text-sm text-pastel-muted dark:text-slate-400">Recibir notificaciones cuando un producto esté bajo en stock</p>
                </div>
                <input
                  type="checkbox"
                  checked={settings.notificacionesStock}
                  onChange={(e) => setSettings({ ...settings, notificacionesStock: e.target.checked })}
                  className="h-5 w-5 rounded border-edge-light text-sky-600 focus:ring-sky-500 dark:border-slate-600 dark:bg-slate-700"
                />
              </label>

              <label className="flex cursor-pointer items-center justify-between rounded-xl border border-edge-light bg-white/70 p-4 transition-colors hover:bg-white/90 dark:border-slate-700 dark:bg-slate-800 dark:hover:bg-slate-700">
                <div>
                  <p className="font-medium text-pastel-ink dark:text-slate-100">Alertas de vencimiento</p>
                  <p className="text-sm text-pastel-muted dark:text-slate-400">Recibir notificaciones de facturas próximas a vencer</p>
                </div>
                <input
                  type="checkbox"
                  checked={settings.notificacionesVencimiento}
                  onChange={(e) => setSettings({ ...settings, notificacionesVencimiento: e.target.checked })}
                  className="h-5 w-5 rounded border-edge-light text-sky-600 focus:ring-sky-500 dark:border-slate-600 dark:bg-slate-700"
                />
              </label>
            </div>
          </motion.div>

          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.2 }}
            className="rounded-2xl border border-edge-light bg-white/70 p-6 shadow-sm backdrop-blur-sm dark:border-slate-800 dark:bg-slate-900"
          >
            <div className="flex items-center gap-3 mb-6">
              <div className="rounded-lg bg-emerald-100 p-2 dark:bg-emerald-500/20">
                <Database size={20} className="text-emerald-600 dark:text-emerald-300" />
              </div>
              <h3 className="text-lg font-semibold text-pastel-ink dark:text-slate-100">Datos</h3>
            </div>

            <div className="space-y-4">
              <label className="flex cursor-pointer items-center justify-between rounded-xl border border-edge-light bg-white/70 p-4 transition-colors hover:bg-white/90 dark:border-slate-700 dark:bg-slate-800 dark:hover:bg-slate-700">
                <div>
                  <p className="font-medium text-pastel-ink dark:text-slate-100">Backup automático</p>
                  <p className="text-sm text-pastel-muted dark:text-slate-400">Los datos se guardan automáticamente en el navegador</p>
                </div>
                <input
                  type="checkbox"
                  checked={settings.backupAutomatico}
                  onChange={(e) => setSettings({ ...settings, backupAutomatico: e.target.checked })}
                  className="h-5 w-5 rounded border-edge-light text-sky-600 focus:ring-sky-500 dark:border-slate-600 dark:bg-slate-700"
                />
              </label>

              <div className="rounded-xl border border-red-500/30 bg-red-500/10 p-4">
                <div className="flex items-start gap-3">
                  <Shield size={20} className="mt-0.5 text-red-500 dark:text-red-300" />
                  <div className="flex-1">
                    <p className="font-medium text-red-600 dark:text-red-300">Zona de peligro</p>
                    <p className="mb-3 text-sm text-pastel-muted dark:text-slate-300">Esta acción eliminará todos los datos del sistema</p>
                    <button
                      onClick={handleResetData}
                      className="inline-flex items-center gap-2 rounded-lg bg-red-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-red-500"
                    >
                      <RefreshCw size={16} />
                      Resetear todos los datos
                    </button>
                  </div>
                </div>
              </div>

              {/* Botón de Migración a Firebase */}
              <div className="rounded-xl border border-sky-500/30 bg-sky-500/10 p-4 dark:border-indigo-500/30 dark:bg-indigo-500/10">
                <div className="flex items-start gap-3">
                  <UploadCloud size={20} className="mt-0.5 text-sky-600 dark:text-indigo-400" />
                  <div className="flex-1">
                    <p className="font-medium text-sky-700 dark:text-indigo-300">Migrar datos locales a la Nube</p>
                    <p className="mb-3 text-sm text-pastel-muted dark:text-slate-300">
                      Si tenías datos guardados en tu navegador, presiona este botón para subirlos a Firebase.
                    </p>
                    <button
                      onClick={async () => {
                        if (await confirm('¿Migrar los datos locales a Firebase?')) {
                          setIsMigrating(true);
                          try {
                            await migrateToFirebase();
                            toast.success('¡Datos migrados exitosamente a la nube!');
                          } catch (error) {
                            console.error(error);
                            toast.error('Hubo un error al migrar los datos.');
                          } finally {
                            setIsMigrating(false);
                          }
                        }
                      }}
                      disabled={isMigrating}
                      className="inline-flex items-center gap-2 rounded-lg bg-sky-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-sky-500 disabled:opacity-50 dark:bg-indigo-600 dark:hover:bg-indigo-500"
                    >
                      <UploadCloud size={16} />
                      {isMigrating ? 'Migrando...' : 'Subir a Firebase'}
                    </button>
                  </div>
                </div>
              </div>
            </div>
          </motion.div>

          {isAdmin && (
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.22 }}
              className="rounded-2xl border border-edge-light bg-white/70 p-6 shadow-sm backdrop-blur-sm dark:border-slate-800 dark:bg-slate-900"
            >
              <div className="mb-4 flex items-center gap-3">
                <div className="rounded-lg bg-emerald-100 p-2 dark:bg-emerald-500/20">
                  <Car size={20} className="text-emerald-700 dark:text-emerald-300" />
                </div>
                <div>
                  <h3 className="text-lg font-semibold text-pastel-ink dark:text-slate-100">
                    Datos demo — Repuestos automotrices
                  </h3>
                  <p className="text-sm text-pastel-muted dark:text-slate-400">
                    5 clientes (Gol 2015, Classic, Sandero), productos, pedidos y 2 deudas próximas a vencer.
                  </p>
                </div>
              </div>
              <button
                type="button"
                onClick={async () => {
                  if (!(await confirm('¿Cargar datos demo de repuestos? Solo se ejecuta una vez.'))) return;
                  setIsSeeding(true);
                  try {
                    const result = await cargarDemoRepuestos();
                    toast.success(`Demo cargado: ${result.clientes} clientes, ${result.productos} productos`);
                  } catch (error) {
                    console.error(error);
                    toast.error(error.message || 'No se pudo cargar el demo');
                  } finally {
                    setIsSeeding(false);
                  }
                }}
                disabled={isSeeding}
                className="inline-flex items-center gap-2 rounded-lg bg-emerald-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-emerald-500 disabled:opacity-50"
              >
                <Database size={16} />
                {isSeeding ? 'Cargando demo...' : 'Cargar datos demo repuestos'}
              </button>
            </motion.div>
          )}

          {can('users:manage') && (
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.25 }}
              className="rounded-2xl border border-edge-light bg-white/70 p-6 shadow-sm backdrop-blur-sm dark:border-slate-800 dark:bg-slate-900"
            >
              <div className="mb-6 flex items-center gap-3">
                <div className="rounded-lg bg-violet-100 p-2 dark:bg-violet-500/20">
                  <Shield size={20} className="text-violet-700 dark:text-violet-300" />
                </div>
                <div>
                  <h3 className="text-lg font-semibold text-pastel-ink dark:text-slate-100">
                    Usuarios y permisos
                  </h3>
                  <p className="text-sm text-pastel-muted dark:text-slate-400">
                    Tu rol: <strong>{roles[profile?.rol]?.label || profile?.rol}</strong>
                  </p>
                </div>
              </div>

              {permsLoading ? (
                <p className="text-sm text-pastel-muted">Cargando usuarios...</p>
              ) : (
                <div className="overflow-x-auto rounded-xl border border-edge-light dark:border-slate-700">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="table-header">
                        <th className="p-3 text-left">Email</th>
                        <th className="p-3 text-left">Nombre</th>
                        <th className="p-3 text-left">Rol</th>
                      </tr>
                    </thead>
                    <tbody>
                      {usuarios.map((u) => (
                        <tr key={u.id} className="table-row">
                          <td className="p-3">{u.email}</td>
                          <td className="p-3">{u.nombre}</td>
                          <td className="p-3">
                            <select
                              value={u.rol || 'vendedor'}
                              onChange={async (e) => {
                                try {
                                  await updateUserRole(u.id, e.target.value);
                                  toast.success('Rol actualizado');
                                } catch (error) {
                                  toast.error(error.message || 'No se pudo actualizar');
                                }
                              }}
                              className="select-field py-1.5 text-sm"
                            >
                              {Object.entries(roles).map(([key, meta]) => (
                                <option key={key} value={key}>
                                  {meta.label}
                                </option>
                              ))}
                            </select>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}

              <p className="mt-4 text-xs text-pastel-muted dark:text-slate-500">
                El primer usuario del sistema recibe rol Administrador. Los demás ingresan como Vendedor hasta
                que un admin les asigne otro rol.
              </p>
            </motion.div>
          )}

          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.3 }}
            className="flex justify-end"
          >
            <button
              onClick={handleSave}
              className="inline-flex items-center gap-2 rounded-xl bg-sky-600 px-5 py-2.5 font-medium text-white transition hover:bg-sky-500 dark:bg-indigo-600 dark:hover:bg-indigo-500"
            >
              <Save size={20} />
              Guardar Configuración
            </button>
          </motion.div>
        </div>
      </div>
    </PageShell>
  );
}
