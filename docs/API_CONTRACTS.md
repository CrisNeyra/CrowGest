# Contratos API ↔ UI

Mapeo entre campos **camelCase** del frontend (Firestore/DataContext) y **snake_case** de la API FastAPI.

Generar tipos TypeScript desde OpenAPI:

```bash
npm run api:types
```

Requiere el backend corriendo en `http://localhost:8000` o `VITE_API_URL`.

## Maestros

| UI (camelCase) | API (snake_case) | Tipo |
|----------------|------------------|------|
| `nombre` | `nombre` | string |
| `email` | `email` | string \| null |
| `telefono` | `telefono` | string \| null |
| `direccion` | `direccion` | string \| null |
| `saldo` | `saldo` | decimal string |
| `stockMinimo` | `stock_minimo` | number |
| `saldoPendiente` | `saldo` (proveedor) | decimal string |
| `createdAt` | `created_at` | ISO datetime |

## Inventario / Kardex

| UI | API | Notas |
|----|-----|-------|
| `productoId` | `producto_id` | |
| `stockAnterior` | `stock_anterior` | |
| `stockNuevo` | `stock_nuevo` | |
| `tipo: ajuste_stock` | `tipo: ajuste_manual` | Mapper en `inventarioApi.js` |
| `descripcion` | `motivo` | |
| `fecha` | `created_at` | |

### Endpoints

- `GET /api/v1/inventario/movimientos?producto_id=`
- `POST /api/v1/inventario/ajustes` — `{ producto_id, cantidad, motivo }`

## Ventas operativas

### Líneas de documento

| UI | API |
|----|-----|
| `productoId` | `producto_id` |
| `precioUnitario` | `precio_unitario` |
| `cantidad` | `cantidad` (decimal string en POST) |
| `subtotal` | `subtotal` |

### Presupuesto / Pedido

Campos comerciales (`vendedorId`, `bonificacion*`, `condicionVenta*`, descuentos) viajan en `metadata` JSONB en el backend y se aplanan en el mapper `ventasApi.js`.

| UI | API |
|----|-----|
| `clienteId` | `cliente_id` |
| `clienteNombre` | `cliente_nombre` |
| `presupuestoId` | `presupuesto_id` |
| `presupuestoNumero` | `presupuesto_numero` |
| `remitoId` | `remito_id` |
| `fechaAutorizacion` | `fecha_autorizacion` |
| `estado: vigente` | `estado: vigente` (presupuesto) |
| `estado: pending` | `estado: pending` (pedido) |

### Endpoints ventas

| Acción | Método | Ruta |
|--------|--------|------|
| Listar presupuestos | GET | `/api/v1/ventas/presupuestos` |
| Crear presupuesto | POST | `/api/v1/ventas/presupuestos` |
| Anular presupuesto | POST | `/api/v1/ventas/presupuestos/{id}/anular` |
| Convertir a pedido | POST | `/api/v1/ventas/presupuestos/{id}/convertir-pedido` |
| Listar pedidos | GET | `/api/v1/ventas/pedidos` |
| Crear pedido | POST | `/api/v1/ventas/pedidos` |
| Autorizar pedido | POST | `/api/v1/ventas/pedidos/{id}/autorizar` |
| Cancelar pedido | POST | `/api/v1/ventas/pedidos/{id}/cancelar` |
| Emitir remito | POST | `/api/v1/ventas/remitos` |

## Errores

El backend devuelve:

```json
{ "detail": "mensaje legible", "code": "CODIGO_ESTABLE" }
```

Códigos frecuentes: `INSUFFICIENT_STOCK`, `ORDER_NOT_AUTHORIZED`, `CUSTOMER_NOT_FOUND`.
