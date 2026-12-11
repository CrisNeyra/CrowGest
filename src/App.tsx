import { Suspense, lazy } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { QueryClientProvider } from '@tanstack/react-query';
import { Toaster } from 'sonner';
import { queryClient } from './api/queryClient';
import { DataProvider, useData } from './context/DataContext';
import { ThemeProvider } from './context/ThemeContext';
import { AuthProvider, useAuth } from './context/AuthContext';
import { PermissionsProvider, usePermissions } from './context/PermissionsContext';
import { ConfirmProvider } from './components/ui/ConfirmDialog';
import ErrorBoundary from './components/ui/ErrorBoundary';
import Dashboard from './pages/Dashboard';
import Login from './pages/Login';

const lazyPage = (loader: any) =>
  lazy(async () => {
    try {
      return await loader();
    } catch (error: any) {
      const message = String(error?.message || error);
      if (message.includes('Failed to fetch dynamically imported module') || error?.name === 'ChunkLoadError') {
        window.location.reload();
        return new Promise(() => {});
      }
      throw error;
    }
  });
const Clientes = lazyPage(() => import('./pages/Clientes'));
const Productos = lazyPage(() => import('./pages/Productos'));
const StockKardex = lazyPage(() => import('./pages/StockKardex'));
const Maestros = lazyPage(() => import('./pages/Maestros'));
const Ventas = lazyPage(() => import('./pages/Ventas'));
const Presupuestos = lazyPage(() => import('./pages/Presupuestos'));
const Pedidos = lazyPage(() => import('./pages/Pedidos'));
const PedidosAFacturar = lazyPage(() => import('./pages/PedidosAFacturar'));
const Remitos = lazyPage(() => import('./pages/Remitos'));
const Proveedores = lazyPage(() => import('./pages/Proveedores'));
const Pagos = lazyPage(() => import('./pages/Pagos'));
const OrdenesCompra = lazyPage(() => import('./pages/OrdenesCompra'));
const RemitosCompra = lazyPage(() => import('./pages/RemitosCompra'));
const ComprobantesProveedor = lazyPage(() => import('./pages/ComprobantesProveedor'));
const CuentaCorriente = lazyPage(() => import('./pages/CuentaCorriente'));
const CuentaCorrienteProveedores = lazyPage(() => import('./pages/CuentaCorrienteProveedores'));
const Movimientos = lazyPage(() => import('./pages/Movimientos'));
const Reportes = lazyPage(() => import('./pages/Reportes'));
const Tesoreria = lazyPage(() => import('./pages/Tesoreria'));
const Comisiones = lazyPage(() => import('./pages/Comisiones'));
const Auditoria = lazyPage(() => import('./pages/Auditoria'));
const Contabilidad = lazyPage(() => import('./pages/Contabilidad'));
const Configuracion = lazyPage(() => import('./pages/Configuracion'));

const AppLoader = ({ message = 'Cargando módulo...' }: any) => (
  <div className="flex min-h-screen items-center justify-center bg-base-light dark:bg-slate-950">
    <div className="flex flex-col items-center gap-4">
      <div className="h-12 w-12 animate-spin rounded-full border-4 border-sky-600 border-t-transparent dark:border-indigo-500 dark:border-t-transparent"></div>
      <p className="font-medium text-pastel-muted dark:text-slate-400">{message}</p>
    </div>
  </div>
);

// Componente para proteger las rutas privadas
const PrivateRoute = ({ children, permission }: any) => {
  const { currentUser } = useAuth();
  const { can, loading } = usePermissions();

  if (!currentUser) {
    return <Navigate to="/login" />;
  }
  if (permission && !loading && !can(permission)) {
    return <Navigate to="/" replace />;
  }

  return children;
};

// Componente para redirigir si ya está logueado
const PublicRoute = ({ children }: any) => {
  const { currentUser } = useAuth();
  
  if (currentUser) {
    return <Navigate to="/" />;
  }
  
  return children;
};

function AppRoutes() {
  const { loading } = useData();
  const { currentUser } = useAuth();

  // Solo mostramos el loader de datos si el usuario está logueado
  if (currentUser && loading) {
    return (
      <AppLoader message="Conectando con la base de datos..." />
    );
  }

  return (
    <ErrorBoundary>
      <Suspense fallback={<AppLoader />}>
      <Routes>
        <Route path="/login" element={<PublicRoute><Login /></PublicRoute>} />
      
      <Route path="/" element={<PrivateRoute><Dashboard /></PrivateRoute>} />
      <Route path="/clientes" element={<PrivateRoute permission="maestros:read"><Clientes /></PrivateRoute>} />
      <Route path="/productos" element={<PrivateRoute permission="maestros:read"><Productos /></PrivateRoute>} />
      <Route path="/stock-kardex" element={<PrivateRoute permission="stock:adjust"><StockKardex /></PrivateRoute>} />
      <Route path="/maestros" element={<PrivateRoute permission="maestros:write"><Maestros /></PrivateRoute>} />
      <Route path="/ventas" element={<PrivateRoute permission="orders:create"><Ventas /></PrivateRoute>} />
      <Route path="/presupuestos" element={<PrivateRoute permission="orders:create"><Presupuestos /></PrivateRoute>} />
      <Route path="/pedidos" element={<PrivateRoute permission="orders:create"><Pedidos /></PrivateRoute>} />
      <Route path="/pedidos-a-facturar" element={<PrivateRoute permission="invoices:create"><PedidosAFacturar /></PrivateRoute>} />
      <Route path="/remitos" element={<PrivateRoute permission="orders:dispatch"><Remitos /></PrivateRoute>} />
      <Route path="/comprobantes" element={<Navigate to="/pedidos-a-facturar?tab=fiscal" replace />} />
      <Route path="/facturas" element={<Navigate to="/pedidos-a-facturar?tab=historial" replace />} />
      <Route path="/proveedores" element={<PrivateRoute permission="maestros:read"><Proveedores /></PrivateRoute>} />
      <Route path="/ordenes-compra" element={<PrivateRoute permission="purchases:create"><OrdenesCompra /></PrivateRoute>} />
      <Route path="/remitos-compra" element={<PrivateRoute permission="purchases:receive"><RemitosCompra /></PrivateRoute>} />
      <Route path="/comprobantes-proveedor" element={<PrivateRoute permission="purchases:create"><ComprobantesProveedor /></PrivateRoute>} />
      <Route path="/pagos" element={<PrivateRoute permission="payments:create"><Pagos /></PrivateRoute>} />
      <Route path="/cuenta-corriente" element={<PrivateRoute permission="maestros:read"><CuentaCorriente /></PrivateRoute>} />
      <Route path="/cuenta-corriente-proveedores" element={<PrivateRoute permission="maestros:read"><CuentaCorrienteProveedores /></PrivateRoute>} />
      <Route path="/movimientos" element={<PrivateRoute permission="payments:create"><Movimientos /></PrivateRoute>} />
      <Route path="/reportes" element={<PrivateRoute permission="reports:read"><Reportes /></PrivateRoute>} />
      <Route path="/tesoreria" element={<PrivateRoute permission="payments:create"><Tesoreria /></PrivateRoute>} />
      <Route path="/comisiones" element={<PrivateRoute permission="reports:read"><Comisiones /></PrivateRoute>} />
      <Route path="/auditoria" element={<PrivateRoute permission="users:manage"><Auditoria /></PrivateRoute>} />
      <Route path="/contabilidad" element={<Navigate to="/contabilidad/plan" replace />} />
      <Route path="/contabilidad/plan" element={<PrivateRoute permission="accounting:read"><Contabilidad /></PrivateRoute>} />
      <Route path="/contabilidad/diario" element={<PrivateRoute permission="accounting:read"><Contabilidad /></PrivateRoute>} />
      <Route path="/contabilidad/mayor" element={<PrivateRoute permission="accounting:read"><Contabilidad /></PrivateRoute>} />
      <Route path="/contabilidad/balance" element={<PrivateRoute permission="accounting:read"><Contabilidad /></PrivateRoute>} />
      <Route path="/contabilidad/iva" element={<PrivateRoute permission="accounting:read"><Contabilidad /></PrivateRoute>} />
      <Route path="/contabilidad/asiento" element={<PrivateRoute permission="accounting:write"><Contabilidad /></PrivateRoute>} />
        <Route path="/configuracion" element={<PrivateRoute permission="users:manage"><Configuracion /></PrivateRoute>} />
      </Routes>
      </Suspense>
    </ErrorBoundary>
  );
}

function AppDataShell() {
  const { currentUser } = useAuth();
  const { loading: permissionsLoading } = usePermissions();

  if (currentUser && permissionsLoading) {
    return (
      <AppLoader message="Validando permisos..." />
    );
  }

  return (
    <DataProvider>
      <ConfirmProvider>
        <BrowserRouter>
          <Toaster position="top-right" richColors />
          <AppRoutes />
        </BrowserRouter>
      </ConfirmProvider>
    </DataProvider>
  );
}

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <ThemeProvider>
        <ErrorBoundary>
          <AuthProvider>
            <PermissionsProvider>
              <AppDataShell />
            </PermissionsProvider>
          </AuthProvider>
        </ErrorBoundary>
      </ThemeProvider>
    </QueryClientProvider>
  );
}

export default App;