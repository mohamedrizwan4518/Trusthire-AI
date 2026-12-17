import React, { createContext, useContext, useEffect, useState } from "react";
import { apiRequest, getStoredToken, setStoredToken } from "@/lib/api";
import type { User } from "@/types/api";

interface NotificationItem {
  id: string;
  title: string;
  time: string;
}

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  notifications: NotificationItem[];
  pushNotification: (title: string) => void;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, fullName: string, password: string, role?: "recruiter" | "admin") => Promise<void>;
  startDemoSession: () => Promise<void>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);

  const pushNotification = (title: string) => {
    setNotifications((prev) => [
      { id: `${Date.now()}-${Math.random()}`, title, time: new Date().toLocaleTimeString() },
      ...prev.slice(0, 9),
    ]);
  };

  useEffect(() => {
    const token = getStoredToken();
    if (!token) {
      setLoading(false);
      return;
    }
    apiRequest<User>("/auth/me")
      .then((u) => setUser(u))
      .catch(() => {
        setStoredToken(null);
        setUser(null);
      })
      .finally(() => setLoading(false));
  }, []);

  const login = async (email: string, password: string) => {
    const data = await apiRequest<{ access_token: string; user: User }>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
    setStoredToken(data.access_token);
    setUser(data.user);
    pushNotification(`Signed in as ${data.user.full_name}`);
  };

  const register = async (
    email: string,
    fullName: string,
    password: string,
    role: "recruiter" | "admin" = "recruiter"
  ) => {
    await apiRequest<User>("/auth/register", {
      method: "POST",
      body: JSON.stringify({ email, full_name: fullName, password, role }),
    });
    await login(email, password);
  };

  const startDemoSession = async () => {
    const data = await apiRequest<{ access_token: string; user: User }>("/auth/demo-session", {
      method: "POST",
    });
    setStoredToken(data.access_token);
    setUser(data.user);
    pushNotification(`Signed in to Demo Workspace`);
  };

  const logout = async () => {
    try {
      await apiRequest("/auth/logout", { method: "POST" });
    } catch {
      // ignore if token already expired
    }
    setStoredToken(null);
    setUser(null);
  };

  return (
    <AuthContext.Provider
      value={{ user, loading, notifications, pushNotification, login, register, startDemoSession, logout }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
