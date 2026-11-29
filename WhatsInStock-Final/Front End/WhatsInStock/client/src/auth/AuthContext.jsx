import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
} from "react";

import { authApi } from "../api/api";

const AuthContext = createContext(null);

const TOKEN_KEY = "whatsinstock_access_token";

export function AuthProvider({ children }) {
  // Capture the session token that existed when the app first loaded.
  const [initialToken] = useState(
    () => sessionStorage.getItem(TOKEN_KEY)
  );

  const [token, setToken] = useState(initialToken);
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  // Restore only the session that existed at initial application load.
  // Logging in later will not trigger another /auth/me request.
  useEffect(() => {
    let active = true;

    async function restoreSession() {
      if (!initialToken) {
        setUser(null);
        setLoading(false);
        return;
      }

      try {
        const currentUser = await authApi.me();

        if (active) {
          setUser(currentUser);
        }
      } catch {
        if (active) {
          sessionStorage.removeItem(TOKEN_KEY);
          setToken(null);
          setUser(null);
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    restoreSession();

    return () => {
      active = false;
    };
  }, [initialToken]);

  const login = useCallback(async (username, password) => {
    const response = await authApi.login({
      username: username.trim(),
      password,
    });

    if (!response.access_token) {
      throw new Error("The server did not return an access token.");
    }

    sessionStorage.setItem(TOKEN_KEY, response.access_token);

    try {
      const currentUser = await authApi.me();

      setUser(currentUser);
      setToken(response.access_token);

      return currentUser;
    } catch (error) {
      sessionStorage.removeItem(TOKEN_KEY);
      setToken(null);
      setUser(null);
      throw error;
    }
  }, []);

  const logout = useCallback(() => {
    sessionStorage.removeItem(TOKEN_KEY);
    setToken(null);
    setUser(null);
  }, []);

  const value = useMemo(
    () => ({
      user,
      token,
      loading,
      isAuthenticated: Boolean(token && user),
      login,
      logout,
    }),
    [user, token, loading, login, logout]
  );

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
}

// eslint-disable-next-line react-refresh/only-export-components
export function useAuth() {
  const context = useContext(AuthContext);

  if (!context) {
    throw new Error("useAuth must be used inside an AuthProvider.");
  }

  return context;
}
