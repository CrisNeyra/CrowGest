/** Demo solo con flag explícito. La clave no se hardcodea: viene de VITE_DEMO_PASSWORD. */
export const isDemoAccessEnabled = () =>
  import.meta.env.PROD !== true && import.meta.env.VITE_ENABLE_DEMO_ACCESS === 'true';

export const DEMO_ACCESS = {
  email: import.meta.env.VITE_DEMO_EMAIL || 'demo@crowgest.local',
  password: import.meta.env.VITE_DEMO_PASSWORD || '',
  token: import.meta.env.VITE_DEMO_TOKEN || 'crowgest-demo-dev',
  role: 'supervisor',
};

export const isDemoUser = (email) =>
  isDemoAccessEnabled() &&
  Boolean(DEMO_ACCESS.password) &&
  (email || '').trim().toLowerCase() === DEMO_ACCESS.email.toLowerCase();
