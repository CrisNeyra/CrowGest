import { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { onAuthStateChanged, signOut } from 'firebase/auth';
import { auth } from '../firebase';
import { DEMO_ACCESS, isDemoAccessEnabled } from '../config/demoAccess';

const DEMO_SESSION_KEY = 'crowgest-demo-session';

const DEMO_USER = {
  uid: 'demo-local-user',
  email: DEMO_ACCESS.email,
  displayName: 'Administrador demo',
};

const AuthContext = createContext();

function hasDemoSession() {
  try {
    return isDemoAccessEnabled() && sessionStorage.getItem(DEMO_SESSION_KEY) === '1';
  } catch {
    return false;
  }
}

export function AuthProvider({ children }) {
  const [currentUser, setCurrentUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!auth) {
      if (hasDemoSession()) {
        setCurrentUser(DEMO_USER);
      }
      setLoading(false);
      return undefined;
    }

    const unsubscribe = onAuthStateChanged(
      auth,
      (user) => {
        if (hasDemoSession()) {
          setCurrentUser(DEMO_USER);
        } else {
          setCurrentUser(user);
        }
        setLoading(false);
      },
      (error) => {
        console.error('Firebase auth no pudo inicializarse:', error);
        if (hasDemoSession()) {
          setCurrentUser(DEMO_USER);
        }
        setLoading(false);
      }
    );

    return unsubscribe;
  }, []);

  const loginDemo = useCallback(() => {
    if (!isDemoAccessEnabled()) {
      return;
    }
    try {
      sessionStorage.setItem(DEMO_SESSION_KEY, '1');
    } catch {
      /* ignore */
    }
    setCurrentUser(DEMO_USER);
  }, []);

  const logout = useCallback(async () => {
    try {
      sessionStorage.removeItem(DEMO_SESSION_KEY);
    } catch {
      /* ignore */
    }
    setCurrentUser(null);
    if (auth) {
      await signOut(auth);
    }
  }, []);

  const value = {
    currentUser,
    loginDemo,
    logout,
  };

  return (
    <AuthContext.Provider value={value}>
      {!loading && children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => {
  return useContext(AuthContext);
};
