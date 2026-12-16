import { apiClient } from "@/services/api";
import type { ApiEnvelope, NotificationItem, PaginatedResponse } from "@/types";

export const notificationService = {
  async list(params?: {
    unread_only?: boolean;
    notification_type?: string;
    page?: number;
    page_size?: number;
  }): Promise<PaginatedResponse<NotificationItem>> {
    const cleanParams = Object.fromEntries(
      Object.entries(params ?? {}).filter(([, val]) => val !== undefined && val !== ""),
    );
    const { data } = await apiClient.get<ApiEnvelope<PaginatedResponse<NotificationItem>>>("/notifications", {
      params: cleanParams,
    });
    return data.data;
  },
  async markRead(id: string): Promise<NotificationItem> {
    const { data } = await apiClient.patch<ApiEnvelope<NotificationItem>>(`/notifications/${id}/read`);
    return data.data;
  },
  async markAllRead(): Promise<{ detail: string }> {
    const { data } = await apiClient.post<ApiEnvelope<{ detail: string }>>("/notifications/read-all");
    return data.data;
  },
  async sync(): Promise<{ created_count: number; unread_count: number }> {
    const { data } = await apiClient.post<ApiEnvelope<{ created_count: number; unread_count: number }>>(
      "/notifications/sync",
    );
    return data.data;
  },
};
