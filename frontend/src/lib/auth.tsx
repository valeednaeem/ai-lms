import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { apiLogin, apiLogout, apiMe, apiRegister, type MeResponse } from "./api";

interface AuthState {
  user: MeResponse["user"] | null;
  profile: MeResponse["learning_profile"];
  dashboard: MeResponse["dashboard"] | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  refresh: () => Promise<void>;
}

const AuthContext = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<MeResponse["user"] | null>(null);
  const [profile, setProfile] = useState<MeResponse["learning_profile"]>(null);
  const [dashboard, setDashboard] = useState<MeResponse["dashboard"] | null>(null);
  const [loading, setLoading] = useState(true);

  async function refresh() {
    try {
      const me = await apiMe();
      setUser(me.user);
      setProfile(me.learning_profile);
      setDashboard(me.dashboard);
    } catch {
      setUser(null);
      setProfile(null);
      setDashboard(null);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void refresh();
  }, []);

  async function login(email: string, password: string) {
    await apiLogin(email, password);
    await refresh();
  }

  async function register(email: string, password: string) {
    await apiRegister(email, password);
    await apiLogin(email, password);
    await refresh();
  }

  async function logout() {
    await apiLogout();
    setUser(null);
    setProfile(null);
    setDashboard(null);
  }

  return (
    <AuthContext.Provider value={{ user, profile, dashboard, loading, login, register, logout, refresh }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthState {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
