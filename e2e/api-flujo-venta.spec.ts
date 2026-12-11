import { test, expect } from '@playwright/test';

const API = process.env.E2E_API_URL || 'http://localhost:8000';

test.describe('API flujo venta (sin Firebase)', () => {
  test('health → cliente → pedido → autorizar → remito → comprobante simulado', async ({ request }) => {
    const health = await request.get(`${API}/api/v1/health`);
    expect(health.ok()).toBeTruthy();
    const healthBody = await health.json();
    expect(healthBody.status).toBe('ok');

    const clienteRes = await request.post(`${API}/api/v1/maestros/clientes`, {
      data: { nombre: 'E2E Cliente', email: 'e2e@test.com' },
    });
    expect(clienteRes.ok()).toBeTruthy();
    const cliente = await clienteRes.json();

    const productoRes = await request.post(`${API}/api/v1/maestros/productos`, {
      data: { nombre: 'E2E Producto', precio: '150', stock: 50 },
    });
    expect(productoRes.ok()).toBeTruthy();
    const producto = await productoRes.json();

    const pedidoRes = await request.post(`${API}/api/v1/ventas/pedidos`, {
      data: {
        cliente_id: cliente.id,
        cliente_nombre: cliente.nombre,
        items: [
          {
            producto_id: producto.id,
            cantidad: '1',
            precio_unitario: '150',
            subtotal: '150',
            nombre: producto.nombre,
          },
        ],
      },
    });
    expect(pedidoRes.ok()).toBeTruthy();
    const pedido = await pedidoRes.json();

    const authRes = await request.post(
      `${API}/api/v1/ventas/pedidos/${pedido.id}/autorizar`,
      { data: {} }
    );
    expect(authRes.ok()).toBeTruthy();

    const remitoRes = await request.post(`${API}/api/v1/ventas/remitos`, {
      data: {
        pedido_id: pedido.id,
        pedido_numero: pedido.numero,
        cliente_id: cliente.id,
        items: [
          {
            producto_id: producto.id,
            cantidad: '1',
            precio_unitario: '150',
            subtotal: '150',
            nombre: producto.nombre,
          },
        ],
        total: '150',
      },
    });
    expect(remitoRes.ok()).toBeTruthy();
    const remito = await remitoRes.json();
    expect(remito.estado).toBe('emitido');

    const stockRes = await request.get(`${API}/api/v1/maestros/productos`);
    const stockProd = (await stockRes.json()).find((p) => p.id === producto.id);
    expect(Number(stockProd.stock)).toBe(49);

    const compRes = await request.post(`${API}/api/v1/ventas/comprobantes`, {
      data: {
        cliente_id: cliente.id,
        pedido_id: pedido.id,
        pedido_numero: pedido.numero,
        items: [
          {
            producto_id: producto.id,
            cantidad: '1',
            precio_unitario: '150',
            subtotal: '150',
            nombre: producto.nombre,
          },
        ],
      },
    });
    expect(compRes.ok()).toBeTruthy();
    const comp = await compRes.json();

    const emitRes = await request.post(
      `${API}/api/v1/ventas/comprobantes/${comp.id}/emitir`,
      {
        data: {
          tipo_comprobante: 'FB',
          letra: 'B',
          punto_venta: 1,
          usar_cae_simulado: true,
        },
      }
    );
    expect(emitRes.ok()).toBeTruthy();
    const emitido = await emitRes.json();
    expect(emitido.cae).toBeTruthy();
    expect(emitido.estado_fiscal).toBe('emitido');

    const stockFinal = await request.get(`${API}/api/v1/maestros/productos`);
    const despuesDeFactura = (await stockFinal.json()).find((p) => p.id === producto.id);
    expect(Number(despuesDeFactura.stock)).toBe(49);
  });

  test('desvincular remito de borrador revierte el stock', async ({ request }) => {
    const cliente = await (
      await request.post(`${API}/api/v1/maestros/clientes`, { data: { nombre: 'E2E Desvincular' } })
    ).json();
    const producto = await (
      await request.post(`${API}/api/v1/maestros/productos`, {
        data: { nombre: 'E2E Stock', precio: '10', stock: 50 },
      })
    ).json();
    const pedido = await (
      await request.post(`${API}/api/v1/ventas/pedidos`, {
        data: {
          cliente_id: cliente.id,
          items: [
            {
              producto_id: producto.id,
              cantidad: '1',
              precio_unitario: '10',
              subtotal: '10',
              nombre: 'E2E Stock',
            },
          ],
        },
      })
    ).json();
    expect((await request.post(`${API}/api/v1/ventas/pedidos/${pedido.id}/autorizar`, { data: {} })).ok()).toBeTruthy();
    const remito = await (
      await request.post(`${API}/api/v1/ventas/remitos`, {
        data: {
          pedido_id: pedido.id,
          cliente_id: cliente.id,
          items: [
            {
              producto_id: producto.id,
              cantidad: '1',
              precio_unitario: '10',
              subtotal: '10',
              nombre: 'E2E Stock',
            },
          ],
          total: '10',
        },
      })
    ).json();
    const comp = await (
      await request.post(`${API}/api/v1/ventas/comprobantes`, {
        data: {
          cliente_id: cliente.id,
          pedido_id: pedido.id,
          items: [
            {
              producto_id: producto.id,
              cantidad: '1',
              precio_unitario: '10',
              subtotal: '10',
              nombre: 'E2E Stock',
            },
          ],
        },
      })
    ).json();
    const vinculo = await request.post(`${API}/api/v1/ventas/remitos/${remito.id}/vincular/${comp.id}`);
    expect(vinculo.ok()).toBeTruthy();
    const desv = await request.post(
      `${API}/api/v1/ventas/remitos/${remito.id}/desvincular/${comp.id}`,
      { data: { motivo: 'prueba e2e', revertir_stock: true, revertir_cta_cte: false } }
    );
    expect(desv.ok()).toBeTruthy();
    const body = await desv.json();
    expect(body.stock_revertido).toBe(true);
    const stock = await request.get(`${API}/api/v1/maestros/productos`);
    const row = (await stock.json()).find((p) => p.id === producto.id);
    expect(Number(row.stock)).toBe(50);
  });
});
