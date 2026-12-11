import { createContext, useContext, useEffect, useState } from 'react';
import {
  collection,
  doc,
  onSnapshot,
  setDoc,
  updateDoc,
} from 'firebase/firestore';
import { db } from '../firebase';
import { useAuth } from './AuthContext';
import {
  getPermissionsForRole,
  hasPermission as checkPermission,
  ROLES,
} from '../utils/permissions';
import { clearActivePermissions, setActivePermissions } from '../utils/permissionStore';
import { DEMO_ACCESS, isDemoUser } from '../config/demoAccess';
import { isApiEnabled } from '../api/httpClient';
import { asignarRolApi, fetchUsuarioActual, fetchUsuariosApi } from '../api/usuariosApi';
import { auth } from '../firebase';

const PermissionsContext = createContext();

export function PermissionsProvider({ children }) {
  const { currentUser } = useAuth();
  const [profile, setProfile] = useState(null);
  const [permissions, setPermissions] = useState([]);
  const [usuarios, setUsuarios] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!currentUser) {
      setProfile(null);
      setPermissions([]);
      clearActivePermissions();
      setLoading(false);
      return undefined;
    }

    if (isApiEnabled() && !isDemoUser(currentUser.email)) {
      let cancelled = false;
      setLoading(true);
      fetchUsuarioActual()
        .then((me) => {
          if (cancelled) return;
          const rol = me.rol || 'vendedor';
          setProfile({
            id: me.uid,
            email: me.email || currentUser.email || '',
            nombre: me.nombre || currentUser.displayName || currentUser.email || 'Usuario',
            rol,
          });
          const perms = me.permissions?.includes('*')
            ? getPermissionsForRole('admin')
            : me.permissions?.length
              ? me.permissions
              : getPermissionsForRole(rol);
          setPermissions(perms);
          setActivePermissions(perms);
          setLoading(false);
        })
        .catch((error) => {
          console.error('No se pudo leer el perfil desde la API:', error);
          if (!cancelled) setLoading(false);
        });
      return () => {
        cancelled = true;
      };
    }

    if (!db || isDemoUser(currentUser.email)) {
      const rol = isDemoUser(currentUser.email) ? DEMO_ACCESS.role : 'vendedor';
      const localProfile = {
        id: currentUser.uid,
        email: currentUser.email || '',
        nombre: currentUser.displayName || currentUser.email?.split('@')[0] || 'Usuario',
        rol,
        createdAt: new Date().toISOString(),
      };
      setProfile(localProfile);
      const perms = getPermissionsForRole(rol);
      setPermissions(perms);
      setActivePermissions(perms);
      setLoading(false);
      return undefined;
    }

    setLoading(true);
    const userRef = doc(db, 'usuarios', currentUser.uid);

    const unsub = onSnapshot(
      userRef,
      async (snap) => {
        if (!snap.exists()) {
          const rol = isDemoUser(currentUser.email) ? DEMO_ACCESS.role : 'vendedor';
          const nuevo = {
            email: currentUser.email || '',
            nombre: currentUser.displayName || currentUser.email?.split('@')[0] || 'Usuario',
            rol,
            createdAt: new Date().toISOString(),
          };
          await setDoc(userRef, nuevo);
          setProfile({ id: currentUser.uid, ...nuevo });
          const perms = getPermissionsForRole(rol);
          setPermissions(perms);
          setActivePermissions(perms);
        } else {
          const data = snap.data();
          const rol = data.rol || 'vendedor';
          setProfile({ id: currentUser.uid, ...data, rol });
          const perms = getPermissionsForRole(rol);
          setPermissions(perms);
          setActivePermissions(perms);
        }
        setLoading(false);
      },
      (error) => {
        console.error('Error al cargar perfil de usuario:', error);
        setLoading(false);
      }
    );

    return unsub;
  }, [currentUser]);

  useEffect(() => {
    if (!currentUser || !checkPermission(permissions, 'users:manage')) {
      setUsuarios([]);
      return undefined;
    }

    let cancelled = false;
    let unsub = () => {};

    const escucharFirestore = () => {
      if (!db) return;
      unsub = onSnapshot(collection(db, 'usuarios'), (snapshot) => {
        if (cancelled) return;
        const list = snapshot.docs.map((d) => ({ id: d.id, ...d.data() }));
        setUsuarios(list.sort((a, b) => (a.email || '').localeCompare(b.email || '')));
      });
    };

    if (isApiEnabled()) {
      fetchUsuariosApi()
        .then((payload) => {
          if (cancelled) return;
          if (payload?.fuente === 'firebase') {
            const list = (payload.usuarios || []).map((user) => ({
              id: user.uid,
              email: user.email || '',
              nombre: user.nombre || '',
              rol: user.rol,
            }));
            setUsuarios(list.sort((a, b) => (a.email || '').localeCompare(b.email || '')));
            return;
          }
          escucharFirestore();
        })
        .catch((error) => {
          console.error('No se pudo listar usuarios desde la API:', error);
          if (!cancelled) escucharFirestore();
        });
    } else {
      escucharFirestore();
    }

    return () => {
      cancelled = true;
      unsub();
    };
  }, [currentUser, permissions]);

  const can = (permission) => checkPermission(permissions, permission);

  const updateUserRole = async (uid, rol) => {
    if (!can('users:manage')) {
      throw new Error('No tenés permiso para administrar usuarios');
    }
    if (!ROLES[rol]) {
      throw new Error('Rol inválido');
    }
    if (import.meta.env.PROD && !isApiEnabled()) {
      throw new Error('VITE_API_URL es obligatorio para asignar roles');
    }
    if (isApiEnabled()) {
      const result = await asignarRolApi(uid, rol);
      if (uid === currentUser?.uid) {
        await auth?.currentUser?.getIdToken(true);
      }
      if (import.meta.env.PROD && result?.claims_synced === false) {
        throw new Error(
          'No se pudieron sincronizar los claims de Firebase. El usuario debe reingresar cuando el backend tenga credenciales.'
        );
      }
    }
    if (db) {
      await updateDoc(doc(db, 'usuarios', uid), {
        rol,
        updatedAt: new Date().toISOString(),
      });
    }
    if (uid === currentUser?.uid) {
      const perms = getPermissionsForRole(rol);
      setPermissions(perms);
      setActivePermissions(perms);
    }
  };

  const value = {
    profile,
    permissions,
    usuarios,
    loading,
    can,
    isAdmin: profile?.rol === 'admin',
    updateUserRole,
    roles: ROLES,
  };

  return (
    <PermissionsContext.Provider value={value}>{children}</PermissionsContext.Provider>
  );
}

export const usePermissions = () => {
  const context = useContext(PermissionsContext);
  if (!context) {
    throw new Error('usePermissions debe usarse dentro de PermissionsProvider');
  }
  return context;
};
