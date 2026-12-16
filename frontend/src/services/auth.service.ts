import { apiClient, refreshSessionViaCookie, setAccessToken } from "@/services/api";
import type { ApiEnvelope, TokenResponse, UserRole, UserSummary } from "@/types";

export const authService = {
  async login(email: string, password: string): Promise<TokenResponse> {
    const { data } = await apiClient.post<ApiEnvelope<TokenResponse>>("/auth/login", { email, password });
    setAccessToken(data.data.access_token);
    return data.data;
  },
  async refresh(): Promise<TokenResponse> {
    return refreshSessionViaCookie();
  },
  async logout(): Promise<void> {
    try {
      await apiClient.post("/auth/logout", {});
    } finally {
      setAccessToken(null);
    }
  },
  async me(): Promise<UserSummary> {
    const { data } = await apiClient.get<ApiEnvelope<UserSummary>>("/auth/me");
    return data.data;
  },
  async listUsers(): Promise<UserSummary[]> {
    const { data } = await apiClient.get<ApiEnvelope<UserSummary[]>>("/auth/users");
    return data.data;
  },
  async createUser(payload: {
    full_name: string;
    email: string;
    password: string;
    role: UserRole;
  }): Promise<UserSummary> {
    const { data } = await apiClient.post<ApiEnvelope<UserSummary>>("/auth/users", payload);
    return data.data;
  },
};
