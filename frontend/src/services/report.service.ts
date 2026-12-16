import { apiClient } from "@/services/api";
import type { ApiEnvelope, CostRecommendationItem, ReportsOverview } from "@/types";

export const reportService = {
  async overview(): Promise<ReportsOverview> {
    const { data } = await apiClient.get<ApiEnvelope<ReportsOverview>>("/reports/overview");
    return data.data;
  },
  async recommendations(): Promise<CostRecommendationItem[]> {
    const { data } = await apiClient.get<ApiEnvelope<CostRecommendationItem[]>>("/reports/recommendations");
    return data.data;
  },
  async downloadCsv(kind: "assets" | "employees" | "subscriptions" | "expenses"): Promise<{ blob: Blob; contentDisposition?: string }> {
    const { data, headers } = await apiClient.get<Blob>(`/reports/export/${kind}`, {
      responseType: "blob",
    });
    return { blob: data, contentDisposition: headers["content-disposition"] };
  },
};
