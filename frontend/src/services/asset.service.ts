import { apiClient } from "@/services/api";
import type {
  ApiEnvelope,
  Asset,
  AssetAssignmentHistoryItem,
  AssetCategory,
  AssetStatus,
  PaginatedResponse,
} from "@/types";

export interface AssetListParams {
  search?: string;
  category?: AssetCategory | "";
  status?: AssetStatus | "";
  assigned_employee_id?: string;
  sort_by?: "purchase_price" | "purchase_date" | "asset_code" | "created_at";
  sort_order?: "asc" | "desc";
  page?: number;
  page_size?: number;
}

export const assetService = {
  async enablePublicAccess(id: string): Promise<{ public_url: string; qr_png_base64: string }> {
    const { data } = await apiClient.post<ApiEnvelope<{ public_url: string; qr_png_base64: string }>>(
      `/assets/${id}/public-access`,
    );
    return data.data;
  },
  async disablePublicAccess(id: string): Promise<void> {
    await apiClient.delete(`/assets/${id}/public-access`);
  },
  async getPublicAsset(token: string) {
    const { data } = await apiClient.get<ApiEnvelope<{
      asset_name: string; asset_category: AssetCategory; asset_code: string | null;
      brand: string; model: string; asset_status: AssetStatus;
      warranty_expiry_date: string | null; updated_at: string;
    }>>(`/public/assets/${encodeURIComponent(token)}`);
    return data.data;
  },
  async list(params?: AssetListParams): Promise<PaginatedResponse<Asset>> {
    const cleanParams = Object.fromEntries(
      Object.entries(params ?? {}).filter(([, val]) => val !== undefined && val !== ""),
    );
    const { data } = await apiClient.get<ApiEnvelope<PaginatedResponse<Asset>>>("/assets", {
      params: cleanParams,
    });
    return data.data;
  },
  async getById(id: string): Promise<Asset> {
    const { data } = await apiClient.get<ApiEnvelope<Asset>>(`/assets/${id}`);
    return data.data;
  },
  async create(payload: {
    asset_code: string;
    asset_name: string;
    asset_category: AssetCategory;
    brand: string;
    model: string;
    serial_number: string;
    purchase_date: string;
    purchase_price: string;
    warranty_expiry_date?: string | null;
    notes?: string | null;
  }): Promise<Asset> {
    const { data } = await apiClient.post<ApiEnvelope<Asset>>("/assets", payload);
    return data.data;
  },
  async update(
    id: string,
    payload: Partial<{
      asset_name: string;
      asset_category: AssetCategory;
      brand: string;
      model: string;
      purchase_date: string;
      purchase_price: string;
      warranty_expiry_date: string | null;
      asset_status: AssetStatus;
      notes: string | null;
    }>,
  ): Promise<Asset> {
    const { data } = await apiClient.patch<ApiEnvelope<Asset>>(`/assets/${id}`, payload);
    return data.data;
  },
  async assign(assetId: string, employeeId: string, notes?: string): Promise<Asset> {
    const { data } = await apiClient.post<ApiEnvelope<Asset>>(`/assets/${assetId}/assign`, {
      employee_id: employeeId,
      notes: notes || null,
    });
    return data.data;
  },
  async unassign(assetId: string, targetStatus: AssetStatus = "available", notes?: string): Promise<Asset> {
    const { data } = await apiClient.post<ApiEnvelope<Asset>>(`/assets/${assetId}/unassign`, {
      target_status: targetStatus,
      notes: notes || null,
    });
    return data.data;
  },
  async getHistory(assetId: string): Promise<AssetAssignmentHistoryItem[]> {
    const { data } = await apiClient.get<ApiEnvelope<AssetAssignmentHistoryItem[]>>(
      `/assets/${assetId}/history`,
    );
    return data.data;
  },
};
