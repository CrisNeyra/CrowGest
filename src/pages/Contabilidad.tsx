import { useEffect, useMemo, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { toast } from 'sonner';
import PageShell from '../components/ui/PageShell';
import { usePermissions } from '../context/PermissionsContext';
import {
  cerrarPeriodoApi,
  createAsientoApi,
  fetchAsientos,
  fetchBalance,
  fetchIvaCompras,
  fetchIvaVentas,
  fetchMayor,
  fetchPeriodos,
  fetchPlanCuentas,
} from '../api/contabilidadApi';

const TABS = [
  { id: 'plan' as const, path: '/contabilidad/plan', label: 'Plan de cuentas' },
  { id: 'diario' as const, path: '/contabilidad/diario', label: 'Libro diario' },
  { id: 'mayor' as const, path: '/contabilidad/mayor', label: 'Mayor' },
  { id: 'balance' as const, path: '/contabilidad/balance', label: 'Balance' },
  { id: 'iva' as const, path: '/contabilidad/iva', label: 'IVA' },
  { id: 'asiento' as const, path: '/contabilidad/asiento', label: 'Asiento manual' },
];

const money = (value: any) =>
  new Intl.NumberFormat('es-AR', { style: 'currency', currency: 'ARS', maximumFractionDigits: 2 }).format(
    Number(value) || 0
  );

const tabFromPath = (pathname) => TABS.find((tab) => pathname.startsWith(tab.path))?.id || 'plan';

export default function Contabilidad() {
  const { pathname } = useLocation();
  const navigate = useNavigate();
  const { can } = usePermissions();
  const tab = tabFromPath(pathname);
  const [plan, setPlan] = useState<any[]>([]);
  const [asientos, setAsientos] = useState<any[]>([]);
  const [balance, setBalance] = useState<any[]>([]);
  const [ivaVentas, setIvaVentas] = useState<any[]>([]);
  const [ivaCompras, setIvaCompras] = useState<any[]>([]);
  const [periodos, setPeriodos] = useState<any[]>([]);
  const [mayorCuenta, setMayorCuenta] = useState('1.1.10');
  const [mayor, setMayor] = useState<any[]>([]);
  const [concepto, setConcepto] = useState('');
  const [lineas, setLineas] = useState<any[]>([
    { cuenta_codigo: '1.1.01', debe: '0', haber: '0' },
    { cuenta_codigo: '4.1.10', debe: '0', haber: '0' },
  ]);

  const load = async () => {
    try {
      const [planRows, asientoRows, balanceRows, ventas, compras, periodoRows] = await Promise.all([
        fetchPlanCuentas(),
        fetchAsientos(),
        fetchBalance(),
        fetchIvaVentas(),
        fetchIvaCompras(),
        fetchPeriodos(),
      ]);
      setPlan(planRows);
      setAsientos(asientoRows);
      setBalance(balanceRows);
      setIvaVentas(ventas);
      setIvaCompras(compras);
      setPeriodos(periodoRows);
    } catch (error: any) {
      toast.error(error.message || 'No se pudo cargar contabilidad');
    }
  };

  useEffect(() => {
    load();
  }, []);

  useEffect(() => {
    if (tab !== 'mayor') return undefined;
    fetchMayor(mayorCuenta)
      .then(setMayor)
      .catch((error: any) => toast.error(error.message || 'No se pudo cargar el mayor'));
    return undefined;
  }, [tab, mayorCuenta]);

  const imputables = useMemo(() => plan.filter((cuenta) => cuenta.imputable), [plan]);
  const abierto = periodos.find((item) => item.estado === 'abierto');

  const submitAsiento = async (event) => {
    event.preventDefault();
    try {
      await createAsientoApi({
        concepto,
        lineas: lineas.map((lin) => ({
          cuenta_codigo: lin.cuenta_codigo,
          debe: String(lin.debe || 0),
          haber: String(lin.haber || 0),
        })),
      });
      toast.success('Asiento registrado');
      setConcepto('');
      await load();
      navigate('/contabilidad/diario');
    } catch (error: any) {
      toast.error(error.message || 'Asiento rechazado');
    }
  };

  const cerrar = async () => {
    if (!abierto) return;
    try {
      await cerrarPeriodoApi(abierto.id);
      toast.success('Ejercicio cerrado');
      await load();
    } catch (error: any) {
      toast.error(error.message || 'No se pudo cerrar el ejercicio');
    }
  };

  return (
    <PageShell
      title="Contabilidad"
      actions={
        can('accounting:close') && abierto ? (
          <button type="button" className="btn-secondary" onClick={cerrar}>
            Cerrar {abierto.nombre}
          </button>
        ) : null
      }
    >
      <div className="mb-4 flex flex-wrap gap-2">
        {TABS.map((item) => (
          <button
            key={item.id}
            type="button"
            onClick={() => navigate(item.path)}
            className={`rounded-xl border px-3 py-1.5 text-sm ${
              tab === item.id
                ? 'border-sky-500 bg-sky-50 text-sky-900 dark:border-indigo-500 dark:bg-indigo-950/40 dark:text-indigo-100'
                : 'border-edge-light bg-white/70 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-200'
            }`}
          >
            {item.label}
          </button>
        ))}
      </div>

      {tab === 'plan' && (
        <div className="card overflow-x-auto p-0">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-pastel-muted">
                <th className="px-4 py-3">Código</th>
                <th className="px-4 py-3">Nombre</th>
                <th className="px-4 py-3">Tipo</th>
                <th className="px-4 py-3">Imputable</th>
              </tr>
            </thead>
            <tbody>
              {plan.map((cuenta) => (
                <tr key={cuenta.id} className="border-t border-edge-light dark:border-slate-800">
                  <td className="px-4 py-2 font-mono">{cuenta.codigo}</td>
                  <td className="px-4 py-2">{cuenta.nombre}</td>
                  <td className="px-4 py-2">{cuenta.tipo}</td>
                  <td className="px-4 py-2">{cuenta.imputable ? 'Sí' : 'No'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === 'diario' && (
        <div className="space-y-4">
          {asientos.map((asiento) => (
            <div key={asiento.id} className="card p-4">
              <div className="mb-2 flex flex-wrap justify-between gap-2 text-sm">
                <strong>{asiento.numero}</strong>
                <span>{asiento.concepto}</span>
                <span className="text-pastel-muted">
                  {asiento.es_estorno ? 'Estorno' : asiento.origen_tipo || 'manual'}
                </span>
              </div>
              <table className="w-full text-sm">
                <tbody>
                  {asiento.lineas.map((lin) => (
                    <tr key={lin.id}>
                      <td className="py-1 font-mono">{lin.cuenta_codigo}</td>
                      <td className="py-1">{lin.cuenta_nombre}</td>
                      <td className="py-1 text-right">{money(lin.debe)}</td>
                      <td className="py-1 text-right">{money(lin.haber)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ))}
        </div>
      )}

      {tab === 'mayor' && (
        <div className="space-y-3">
          <select
            className="input-field max-w-md"
            value={mayorCuenta}
            onChange={(event) => setMayorCuenta(event.target.value)}
          >
            {imputables.map((cuenta) => (
              <option key={cuenta.id} value={cuenta.codigo}>
                {cuenta.codigo} — {cuenta.nombre}
              </option>
            ))}
          </select>
          <div className="card overflow-x-auto p-0">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left">
                  <th className="px-4 py-3">Fecha</th>
                  <th className="px-4 py-3">Asiento</th>
                  <th className="px-4 py-3">Concepto</th>
                  <th className="px-4 py-3 text-right">Debe</th>
                  <th className="px-4 py-3 text-right">Haber</th>
                  <th className="px-4 py-3 text-right">Saldo</th>
                </tr>
              </thead>
              <tbody>
                {mayor.map((row, idx) => (
                  <tr key={`${row.asiento_numero}-${idx}`} className="border-t border-edge-light dark:border-slate-800">
                    <td className="px-4 py-2">{new Date(row.fecha).toLocaleDateString('es-AR')}</td>
                    <td className="px-4 py-2">{row.asiento_numero}</td>
                    <td className="px-4 py-2">{row.concepto}</td>
                    <td className="px-4 py-2 text-right">{money(row.debe)}</td>
                    <td className="px-4 py-2 text-right">{money(row.haber)}</td>
                    <td className="px-4 py-2 text-right">{money(row.saldo)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === 'balance' && (
        <div className="card overflow-x-auto p-0">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left">
                <th className="px-4 py-3">Código</th>
                <th className="px-4 py-3">Cuenta</th>
                <th className="px-4 py-3 text-right">Debe</th>
                <th className="px-4 py-3 text-right">Haber</th>
                <th className="px-4 py-3 text-right">Saldo</th>
              </tr>
            </thead>
            <tbody>
              {balance.map((row) => (
                <tr key={row.cuenta_id} className="border-t border-edge-light dark:border-slate-800">
                  <td className="px-4 py-2 font-mono">{row.codigo}</td>
                  <td className="px-4 py-2">{row.nombre}</td>
                  <td className="px-4 py-2 text-right">{money(row.debe)}</td>
                  <td className="px-4 py-2 text-right">{money(row.haber)}</td>
                  <td className="px-4 py-2 text-right">{money(row.saldo)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === 'iva' && (
        <div className="grid gap-6 lg:grid-cols-2">
          <section className="card overflow-x-auto p-0">
            <h2 className="px-4 pt-4 text-sm font-semibold">Libro IVA ventas</h2>
            <table className="w-full text-sm">
              <tbody>
                {ivaVentas.map((row, idx) => (
                  <tr key={`v-${idx}`} className="border-t border-edge-light dark:border-slate-800">
                    <td className="px-4 py-2">{row.tipo} {row.numero}</td>
                    <td className="px-4 py-2 text-right">{money(row.neto)}</td>
                    <td className="px-4 py-2 text-right">{money(row.iva)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
          <section className="card overflow-x-auto p-0">
            <h2 className="px-4 pt-4 text-sm font-semibold">Libro IVA compras</h2>
            <table className="w-full text-sm">
              <tbody>
                {ivaCompras.map((row, idx) => (
                  <tr key={`c-${idx}`} className="border-t border-edge-light dark:border-slate-800">
                    <td className="px-4 py-2">{row.contraparte} {row.numero}</td>
                    <td className="px-4 py-2 text-right">{money(row.neto)}</td>
                    <td className="px-4 py-2 text-right">{money(row.iva)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
        </div>
      )}

      {tab === 'asiento' && can('accounting:write') && (
        <form onSubmit={submitAsiento} className="card max-w-3xl space-y-4 p-5">
          <input
            className="input-field"
            placeholder="Concepto"
            value={concepto}
            onChange={(event) => setConcepto(event.target.value)}
            required
          />
          {lineas.map((lin, idx) => (
            <div key={idx} className="grid grid-cols-1 gap-2 md:grid-cols-3">
              <select
                className="input-field"
                value={lin.cuenta_codigo}
                onChange={(event) => {
                  const next = [...lineas];
                  next[idx] = { ...lin, cuenta_codigo: event.target.value };
                  setLineas(next);
                }}
              >
                {imputables.map((cuenta) => (
                  <option key={cuenta.id} value={cuenta.codigo}>
                    {cuenta.codigo} {cuenta.nombre}
                  </option>
                ))}
              </select>
              <input
                className="input-field"
                type="number"
                step="0.0001"
                min="0"
                placeholder="Debe"
                value={lin.debe}
                onChange={(event) => {
                  const next = [...lineas];
                  next[idx] = { ...lin, debe: event.target.value };
                  setLineas(next);
                }}
              />
              <input
                className="input-field"
                type="number"
                step="0.0001"
                min="0"
                placeholder="Haber"
                value={lin.haber}
                onChange={(event) => {
                  const next = [...lineas];
                  next[idx] = { ...lin, haber: event.target.value };
                  setLineas(next);
                }}
              />
            </div>
          ))}
          <button type="submit" className="btn-primary">
            Registrar asiento
          </button>
        </form>
      )}
    </PageShell>
  );
}
