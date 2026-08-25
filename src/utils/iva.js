export const IVA_TASA_DEFAULT = 0.21;

export function desglosarIva(neto, tasa = IVA_TASA_DEFAULT) {
  const netoNum = Number(neto) || 0;
  const iva = Math.round(netoNum * tasa * 10000) / 10000;
  return {
    neto: netoNum,
    iva,
    total: netoNum + iva,
  };
}

export function totalesCompra(items, tasa = IVA_TASA_DEFAULT) {
  const neto = (items || []).reduce(
    (acc, item) => acc + Number(item.precioUnitario ?? item.precio ?? 0) * Number(item.cantidad || 0),
    0
  );
  return desglosarIva(neto, tasa);
}
