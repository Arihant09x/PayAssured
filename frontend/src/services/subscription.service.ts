import { apiClient } from "@/services/api";
import type {
  ApiEnvelope,
  BillingCycle,
  PaginatedResponse,
  Subscription,
  SubscriptionCategory,
  SubscriptionRenewalHistoryItem,
  SubscriptionStatus,
} from "@/types";

export interface SubscriptionListParams {
  search?: string;
  category?: SubscriptionCategory | "";
  billing_cycle?: BillingCycle | "";
  status?: SubscriptionStatus | "";
  sort_by?: "next_renewal_date" | "subscription_cost" | "subscription_name" | "created_at";
  sort_order?: "asc" | "desc";
  page?: number;
  page_size?: number;
}

export const subscriptionService = {
  async list(params?: SubscriptionListParams): Promise<PaginatedResponse<Subscription>> {
    const cleanParams = Object.fromEntries(
      Object.entries(params ?? {}).filter(([, val]) => val !== undefined && val !== ""),
    );
    const { data } = await apiClient.get<ApiEnvelope<PaginatedResponse<Subscription>>>("/subscriptions", {
      params: cleanParams,
    });
    return data.data;
  },
  async getById(id: string): Promise<Subscription> {
    const { data } = await apiClient.get<ApiEnvelope<Subscription>>(`/subscriptions/${id}`);
    return data.data;
  },
  async create(payload: {
    subscription_name: string;
    service_provider: string;
    subscription_category: SubscriptionCategory;
    subscription_cost: string;
    billing_cycle: BillingCycle;
    subscription_start_date: string;
    next_renewal_date?: string | null;
    total_licenses: number;
    used_licenses: number;
    subscription_status: SubscriptionStatus;
    auto_renewal: boolean;
    notes?: string | null;
  }): Promise<Subscription> {
    const { data } = await apiClient.post<ApiEnvelope<Subscription>>("/subscriptions", payload);
    return data.data;
  },
  async update(
    id: string,
    payload: Partial<{
      subscription_name: string;
      service_provider: string;
      subscription_category: SubscriptionCategory;
      subscription_cost: string;
      billing_cycle: BillingCycle;
      subscription_start_date: string;
      next_renewal_date: string | null;
      total_licenses: number;
      used_licenses: number;
      subscription_status: SubscriptionStatus;
      auto_renewal: boolean;
      notes: string | null;
    }>,
  ): Promise<Subscription> {
    const { data } = await apiClient.patch<ApiEnvelope<Subscription>>(`/subscriptions/${id}`, payload);
    return data.data;
  },
  async renew(
    subscriptionId: string,
    payload: { new_cost?: string | null; notes?: string | null },
  ): Promise<Subscription> {
    const { data } = await apiClient.post<ApiEnvelope<Subscription>>(
      `/subscriptions/${subscriptionId}/renew`,
      payload,
    );
    return data.data;
  },
  async getHistory(subscriptionId: string): Promise<SubscriptionRenewalHistoryItem[]> {
    const { data } = await apiClient.get<ApiEnvelope<SubscriptionRenewalHistoryItem[]>>(
      `/subscriptions/${subscriptionId}/history`,
    );
    return data.data;
  },
};
