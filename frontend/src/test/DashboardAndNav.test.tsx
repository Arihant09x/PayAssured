import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { DashboardPage } from "@/features/dashboard/DashboardPage";
import { EmployeesPage } from "@/features/employees/EmployeesPage";
import { AuthProvider } from "@/hooks/useAuth";
import { authService } from "@/services/auth.service";
import { dashboardService } from "@/services/dashboard.service";
import { employeeService } from "@/services/employee.service";
import { reportService } from "@/services/report.service";

vi.mock("@/services/auth.service");
vi.mock("@/services/dashboard.service");
vi.mock("@/services/report.service");
vi.mock("@/services/employee.service");

function renderWithProviders(ui: React.ReactNode) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <AuthProvider>
        <MemoryRouter>{ui}</MemoryRouter>
      </AuthProvider>
    </QueryClientProvider>,
  );
}

describe("DashboardPage & Role-Based UI", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders real dashboard KPIs from API responses", async () => {
    vi.mocked(authService.refresh).mockResolvedValue({
      access_token: "tok",
      refresh_token: "ref",
      token_type: "bearer",
      expires_in: 1800,
      user: {
        id: "u1",
        full_name: "Admin",
        email: "admin@example.com",
        role: "admin",
        is_active: true,
        last_login_at: null,
        created_at: "2026-01-01T00:00:00Z",
      },
    });
    vi.mocked(dashboardService.getSummary).mockResolvedValue({
      currency_code: "INR",
      total_employees: 7,
      active_employees: 6,
      total_assets: 12,
      assigned_assets_count: 6,
      available_assets_count: 3,
      maintenance_assets_count: 2,
      retired_assets_count: 1,
      total_asset_value: "1685200.00",
      total_subscriptions: 10,
      active_subscriptions: 8,
      monthly_subscription_spend: "413000.00",
      annualized_subscription_spend: "4956000.00",
      renewing_within_30_days_count: 6,
      warranties_expiring_within_30_days_count: 3,
      total_unused_licenses: 88,
      estimated_monthly_unused_license_cost: "123940.51",
      monthly_tech_budget: "450000.00",
      remaining_budget: "37000.00",
      budget_utilization_pct: "91.78",
      is_over_budget: false,
      unread_notifications_count: 15,
      asset_status_breakdown: [{ status: "available", count: 3, total_value: "298500.00" }],
      asset_category_breakdown: [{ category: "laptop", count: 4, monthly_spend: "0.00", total_value: "593500.00" }],
      subscription_category_breakdown: [
        { category: "Developer Tools", count: 1, monthly_spend: "65000.00", annual_spend: "780000.00", total_value: "780000.00" },
      ],
      upcoming_renewals: [],
      expiring_warranties: [],
      underutilized_subscriptions: [],
    });
    vi.mocked(dashboardService.getExpenses).mockResolvedValue({
      currency_code: "INR",
      active_subscription_count: 8,
      monthly_expense_total: "413000.00",
      annual_expense_total: "4956000.00",
      total_unused_licenses: 88,
      estimated_monthly_unused_license_cost: "123940.51",
      expenses_by_category: [],
      expenses_by_provider: [],
      license_utilization_details: [],
      budget_status: {
        currency_code: "INR",
        monthly_budget: "450000.00",
        monthly_recurring_expenses: "413000.00",
        remaining_budget: "37000.00",
        budget_utilization_percentage: "91.78",
        is_over_budget: false,
      },
    });
    vi.mocked(reportService.recommendations).mockResolvedValue([]);

    renderWithProviders(<DashboardPage />);

    expect(await screen.findByText("Total IT Assets")).toBeInTheDocument();
    expect(screen.getByText("12")).toBeInTheDocument();
    expect(screen.getByText("88")).toBeInTheDocument();
  });

  it("shows error state when dashboard API fails", async () => {
    vi.mocked(authService.refresh).mockRejectedValue(new Error("unauth"));
    vi.mocked(dashboardService.getSummary).mockRejectedValue(new Error("500"));
    vi.mocked(dashboardService.getExpenses).mockRejectedValue(new Error("500"));
    vi.mocked(reportService.recommendations).mockResolvedValue([]);

    renderWithProviders(<DashboardPage />);
    expect(await screen.findByText(/dashboard metrics unavailable/i)).toBeInTheDocument();
  });

  it("hides Add Employee button for viewer role", async () => {
    vi.mocked(authService.refresh).mockResolvedValue({
      access_token: "tok",
      refresh_token: "ref",
      token_type: "bearer",
      expires_in: 1800,
      user: {
        id: "u2",
        full_name: "Viewer",
        email: "viewer@example.com",
        role: "viewer",
        is_active: true,
        last_login_at: null,
        created_at: "2026-01-01T00:00:00Z",
      },
    });
    vi.mocked(employeeService.list).mockResolvedValue({
      items: [],
      total: 0,
      page: 1,
      page_size: 10,
      total_pages: 1,
    });

    renderWithProviders(<EmployeesPage />);
    await waitFor(() => expect(screen.getByText(/no employees found/i)).toBeInTheDocument());
    expect(screen.queryByRole("button", { name: /add employee/i })).not.toBeInTheDocument();
  });
});
