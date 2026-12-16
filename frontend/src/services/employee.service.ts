import { apiClient } from "@/services/api";
import type { ApiEnvelope, Asset, Employee, EmploymentStatus, PaginatedResponse } from "@/types";

export interface EmployeeListParams {
  search?: string;
  department?: string;
  status?: EmploymentStatus | "";
  sort_by?: "employee_name" | "employee_id" | "department" | "created_at";
  sort_order?: "asc" | "desc";
  page?: number;
  page_size?: number;
}

export const employeeService = {
  async list(params?: EmployeeListParams): Promise<PaginatedResponse<Employee>> {
    const cleanParams = Object.fromEntries(
      Object.entries(params ?? {}).filter(([, val]) => val !== undefined && val !== ""),
    );
    const { data } = await apiClient.get<ApiEnvelope<PaginatedResponse<Employee>>>("/employees", {
      params: cleanParams,
    });
    return data.data;
  },
  async getById(id: string): Promise<Employee> {
    const { data } = await apiClient.get<ApiEnvelope<Employee>>(`/employees/${id}`);
    return data.data;
  },
  async getAssignedAssets(id: string): Promise<Asset[]> {
    const { data } = await apiClient.get<ApiEnvelope<Asset[]>>(`/employees/${id}/assets`);
    return data.data;
  },
  async create(payload: {
    employee_id: string;
    employee_name: string;
    email: string;
    department: string;
    employment_status: EmploymentStatus;
  }): Promise<Employee> {
    const { data } = await apiClient.post<ApiEnvelope<Employee>>("/employees", payload);
    return data.data;
  },
  async update(
    id: string,
    payload: Partial<{
      employee_name: string;
      email: string;
      department: string;
      employment_status: EmploymentStatus;
    }>,
  ): Promise<Employee> {
    const { data } = await apiClient.patch<ApiEnvelope<Employee>>(`/employees/${id}`, payload);
    return data.data;
  },
};
