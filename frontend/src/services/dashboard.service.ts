import { apiClient } from "@/services/api";
import type {
  ApiEnvelope,
  DashboardExpenses,
  DashboardSummary,
  ExpiringWarrantyItem,
  UpcomingRenewalItem,
} from "@/types";

export const dashboardService = {
  async getSummary(): Promise<DashboardSummary> {
    const { data } = await apiClient.get<ApiEnvelope<DashboardSummary>>("/dashboard/summary");
    return data.data;
  },
  async getExpenses(): Promise<DashboardExpenses> {
    const { data } = await apiClient.get<ApiEnvelope<DashboardExpenses>>("/dashboard/expenses");
    return data.data;
  },
  async getUpcomingRenewals(days = 30): Promise<UpcomingRenewalItem[]> {
    const { data } = await apiClient.get<ApiEnvelope<UpcomingRenewalItem[]>>(
      "/dashboard/upcoming-renewals",
      { params: { days } },
    );
    return data.data;
  },
  async getWarrantyExpiry(days = 30): Promise<ExpiringWarrantyItem[]> {
    const { data } = await apiClient.get<ApiEnvelope<ExpiringWarrantyItem[]>>(
      "/dashboard/warranty-expiry",
      { params: { days } },
    );
    return data.data;
  },
};
