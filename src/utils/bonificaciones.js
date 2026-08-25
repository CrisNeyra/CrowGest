export function bonificacionesAplicables({
  bonificaciones = [],
  clienteId,
  productoIds = [],
} = {}) {
  return bonificaciones.filter((b) => {
    if (b.activo === false) return false;
    const aplica = b.aplicaA || 'general';
    if (aplica === 'general') return true;
    if (aplica === 'cliente') return Boolean(clienteId) && b.aplicaClienteId === clienteId;
    if (aplica === 'producto') {
      return productoIds.includes(b.aplicaProductoId);
    }
    return false;
  });
}

export function descuentoBonificacion({ bonificacion, base, items = [] }) {
  if (!bonificacion) return 0;
  let baseAplicacion = Number(base) || 0;
  if (bonificacion.aplicaA === 'producto') {
    baseAplicacion = items
      .filter((item) => item.productoId === bonificacion.aplicaProductoId)
      .reduce(
        (acc, item) => acc + Number(item.precio ?? item.precioUnitario ?? 0) * Number(item.cantidad || 0),
        0
      );
  }
  if (baseAplicacion <= 0) return 0;
  if (bonificacion.tipo === 'monto_fijo') {
    return Math.min(baseAplicacion, Number(bonificacion.valor) || 0);
  }
  return baseAplicacion * ((Number(bonificacion.valor) || 0) / 100);
}
