import React, { createContext, useContext, useEffect, useState } from 'react';
import { apiClient, getAccessToken, setAccessToken } from './api';

export interface Account { id: number; username: string; is_demo: boolean }
interface AuthState {
  user: Account | null; loading: boolean;
  login: (username: string, password: string) => Promise<void>;
  tryDemo: () => Promise<void>; logout: () => void;
}
const AuthContext = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<Account | null>(null);
  const [loading, setLoading] = useState(true);
  const logout = () => { setAccessToken(null); setUser(null); };
  useEffect(() => {
    let active = true;
    const restore = async () => {
      try {
        const restoringToken = getAccessToken();
        if (restoringToken) {
          const result = await apiClient.me();
          if (active && getAccessToken() === restoringToken) setUser(result.data);
        }
      } catch { if (active) logout(); }
      finally { if (active) setLoading(false); }
    };
    const expired = () => setUser(null);
    const storage = (event: StorageEvent) => {
      if (event.key === 'cad2boq_token') { setAccessToken(event.newValue); setUser(null); void restore(); }
    };
    window.addEventListener('auth-expired', expired);
    window.addEventListener('storage', storage);
    void restore();
    return () => { active = false; window.removeEventListener('auth-expired', expired); window.removeEventListener('storage', storage); };
  }, []);
  const login = async (username: string, password: string) => {
    const result = await apiClient.login(username, password);
    setAccessToken(result.data.access_token); setUser(result.data.user);
  };
  const tryDemo = async () => {
    const result = await apiClient.demoLogin();
    const previousToken = getAccessToken();
    setAccessToken(result.data.access_token);
    try {
      await apiClient.processSample();
      setUser(result.data.user);
    } catch (error) {
      setAccessToken(previousToken);
      throw error;
    }
  };
  return <AuthContext.Provider value={{ user, loading, login, tryDemo, logout }}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error('AuthProvider is required');
  return context;
}
