import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import apiClient, {
  REFRESH_STORAGE_KEY,
  TOKEN_STORAGE_KEY,
  USER_STORAGE_KEY,
} from "../api/client";

const AuthContext = createContext(null);

function readStoredUser() {
  try {
    const raw = localStorage.getItem(USER_STORAGE_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => localStorage.getItem(TOKEN_STORAGE_KEY));
  const [user, setUser] = useState(() => readStoredUser());

  const clearAuth = useCallback(() => {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
    localStorage.removeItem(REFRESH_STORAGE_KEY);
    localStorage.removeItem(USER_STORAGE_KEY);
    setToken(null);
    setUser(null);
  }, []);

  useEffect(() => {
    const handleUnauthorized = () => {
      clearAuth();
    };
    window.addEventListener("auth:unauthorized", handleUnauthorized);
    return () => window.removeEventListener("auth:unauthorized", handleUnauthorized);
  }, [clearAuth]);

  const login = useCallback(async ({ username, password }) => {
    const response = await apiClient.post("/api/auth/login", { username, password });
    const { access, refresh, user: userData } = response.data;

    localStorage.setItem(TOKEN_STORAGE_KEY, access);
    if (refresh) {
      localStorage.setItem(REFRESH_STORAGE_KEY, refresh);
    }
    localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(userData));

    setToken(access);
    setUser(userData);
    return userData;
  }, []);

  const register = useCallback(async ({ username, email, password }) => {
    const response = await apiClient.post("/api/auth/register", {
      username,
      email,
      password,
    });
    return response.data;
  }, []);

  const logout = useCallback(() => {
    clearAuth();
  }, [clearAuth]);

  const value = useMemo(
    () => ({
      user,
      token,
      isAuthenticated: Boolean(token && user),
      isAdmin: user?.role === "admin",
      login,
      register,
      logout,
    }),
    [user, token, login, register, logout]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within an AuthProvider.");
  }
  return context;
}
