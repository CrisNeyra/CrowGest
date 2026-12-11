import { useEffect } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import { COMPROBANTES_KEY, useComprobantesQuery } from '../api/comprobantesApi';
import { isApiEnabled, isFullApiMode } from '../api/httpClient';
import { useData } from '../context/DataContext';

export function useFacturas() {
  const api = isFullApiMode() && isApiEnabled();
  const ctx = useData();
  const qc = useQueryClient();
  const query = useComprobantesQuery({ enabled: api });

  useEffect(() => {
    if (!api) return undefined;
    const onMutated = () => {
      qc.invalidateQueries({ queryKey: COMPROBANTES_KEY });
    };
    window.addEventListener('crowgest-api-mutated', onMutated);
    return () => window.removeEventListener('crowgest-api-mutated', onMutated);
  }, [api, qc]);

  if (api) {
    return {
      facturas: query.data ?? [],
      loading: query.isLoading,
    };
  }

  return {
    facturas: ctx.facturas,
    loading: ctx.loading,
  };
}
