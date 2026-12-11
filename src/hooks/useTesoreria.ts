import { useAnularPago, useCreatePago, usePagosQuery } from '../api/tesoreriaApi';
import { isApiEnabled, isFullApiMode } from '../api/httpClient';
import { useData } from '../context/DataContext';

export function useTesoreria(): any {
  const api = isFullApiMode() && isApiEnabled();
  const ctx = useData();
  const pagosQ = usePagosQuery({ enabled: api });
  const createPago = useCreatePago() as any;
  const anular = useAnularPago() as any;

  if (api) {
    return {
      pagos: pagosQ.data ?? [],
      loading: pagosQ.isLoading,
      addPago: (payload) => createPago.mutateAsync(payload),
      anularPago: (id) => anular.mutateAsync(id),
    };
  }

  return {
    pagos: ctx.pagos,
    loading: ctx.loading,
    addPago: ctx.addPago,
    anularPago: ctx.anularPago,
  };
}
