import { MutationCache, QueryClient } from '@tanstack/react-query';

function notifyApiMutation() {
  if (typeof window !== 'undefined') {
    window.dispatchEvent(new CustomEvent('crowgest-api-mutated'));
  }
}

export const queryClient = new QueryClient({
  mutationCache: new MutationCache({
    onSuccess: (_data, _variables, _context, mutation) => {
      if (mutation?.meta?.skipGlobalReload) return;
      notifyApiMutation();
    },
  }),
  defaultOptions: {
    queries: {
      staleTime: 30_000,
      retry: 1,
      refetchOnWindowFocus: false,
    },
    mutations: {
      retry: 0,
    },
  },
});
