import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { registerSessionExpiredHandler, setAccessToken } from "@/services/api";
import { authService } from "@/services/auth.service";
import type { UserSummary } from "@/types";

interface AuthContextValue {
  user: UserSummary | null;
  isLoading: boolean;
  sessionExpired: boolean;
  login: (email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  clearSessionExpired: () => void;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<UserSummary | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [sessionExpired, setSessionExpired] = useState<boolean>(false);
  const queryClient = useQueryClient();

  useEffect(() => {
    registerSessionExpiredHandler(() => {
      setUser(null);
      setSessionExpired(true);
      queryClient.clear();
    });

    // Silently restore session via HttpOnly refresh cookie if present (no localStorage tokens).
    authService
      .refresh()
      .then((tokens) => {
        setUser(tokens.user);
        setSessionExpired(false);
      })
      .catch(() => {
        setAccessToken(null);
        setUser(null);
      })
      .finally(() => setIsLoading(false));
  }, [queryClient]);

  const login = useCallback(async (email: string, password: string) => {
    const tokens = await authService.login(email, password);
    setUser(tokens.user);
    setSessionExpired(false);
  }, []);

  const logout = useCallback(async () => {
    await authService.logout();
    setUser(null);
    setSessionExpired(false);
    queryClient.clear();
  }, [queryClient]);

  const clearSessionExpired = useCallback(() => setSessionExpired(false), []);

  return (
    <AuthContext.Provider value={{ user, isLoading, sessionExpired, login, logout, clearSessionExpired }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return ctx;
}
