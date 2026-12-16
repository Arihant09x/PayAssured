import { apiClient } from "@/services/api";
import type {
  ApiEnvelope,
  AuditLogItem,
  BudgetStatusSummary,
  OrganizationSettings,
  PaginatedResponse,
} from "@/types";

export const settingsService = {
  async get(): Promise<OrganizationSettings> {
    const { data } = await apiClient.get<ApiEnvelope<OrganizationSettings>>("/settings");
    return data.data;
  },
  async update(payload: Partial<OrganizationSettings>): Promise<OrganizationSettings> {
    const { data } = await apiClient.patch<ApiEnvelope<OrganizationSettings>>("/settings", payload);
    return data.data;
  },
  async getBudgetStatus(): Promise<BudgetStatusSummary> {
    const { data } = await apiClient.get<ApiEnvelope<BudgetStatusSummary>>("/settings/budget");
    return data.data;
  },
  async listAuditLogs(params?: { page?: number; page_size?: number }): Promise<PaginatedResponse<AuditLogItem>> {
    const { data } = await apiClient.get<ApiEnvelope<PaginatedResponse<AuditLogItem>>>("/audit-logs", {
      params,
    });
    return data.data;
  },
};
