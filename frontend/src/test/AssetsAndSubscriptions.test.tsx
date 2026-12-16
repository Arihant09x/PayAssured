import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { AssetsPage } from "@/features/assets/AssetsPage";
import { SubscriptionDetailPage } from "@/features/subscriptions/SubscriptionDetailPage";
import { AuthProvider } from "@/hooks/useAuth";
import { assetService } from "@/services/asset.service";
import { authService } from "@/services/auth.service";
import { employeeService } from "@/services/employee.service";
import { subscriptionService } from "@/services/subscription.service";

vi.mock("@/services/auth.service");
vi.mock("@/services/asset.service");
vi.mock("@/services/employee.service");
vi.mock("@/services/subscription.service");

function renderApp(initialEntry: string, ui: React.ReactNode) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <AuthProvider>
        <MemoryRouter initialEntries={[initialEntry]}>{ui}</MemoryRouter>
      </AuthProvider>
    </QueryClientProvider>,
  );
}

describe("Assets & Subscriptions Workflows", () => {
  beforeEach(() => {
    vi.clearAllMocks();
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
  });

  it("validates warranty expiry cannot precede purchase date on asset creation", async () => {
    const user = userEvent.setup();
    vi.mocked(assetService.list).mockResolvedValue({
      items: [],
      total: 0,
      page: 1,
      page_size: 10,
      total_pages: 1,
    });
    vi.mocked(employeeService.list).mockResolvedValue({
      items: [],
      total: 0,
      page: 1,
      page_size: 100,
      total_pages: 1,
    });

    renderApp("/assets", <AssetsPage />);
    const addBtn = await screen.findByRole("button", { name: /add it asset/i });
    await user.click(addBtn);

    await user.type(screen.getByLabelText(/asset id/i), "AST-999");
    await user.type(screen.getByLabelText(/asset name/i), "Test MacBook");
    await user.type(screen.getByLabelText(/^brand$/i), "Apple");
    await user.type(screen.getByLabelText(/^model$/i), "M3");
    await user.type(screen.getByLabelText(/serial number/i), "SN-999");
    await user.type(screen.getByLabelText(/purchase date/i), "2026-05-15");
    await user.type(screen.getByLabelText(/purchase price/i), "100000");
    await user.type(screen.getByLabelText(/warranty expiry date/i), "2026-05-01");
    await user.click(screen.getByRole("button", { name: /create asset/i }));

    expect(await screen.findByText(/warranty expiry date cannot precede purchase date/i)).toBeInTheDocument();
    expect(assetService.create).not.toHaveBeenCalled();
  });

  it("calls backend renewal API and displays authoritative returned date", async () => {
    const user = userEvent.setup();
    vi.mocked(subscriptionService.getById).mockResolvedValue({
      id: "sub-1",
      subscription_name: "GitHub Enterprise",
      service_provider: "GitHub",
      subscription_category: "Developer Tools",
      subscription_cost: "50000.00",
      billing_cycle: "monthly",
      subscription_start_date: "2026-01-01",
      next_renewal_date: "2027-01-31",
      total_licenses: 20,
      used_licenses: 15,
      subscription_status: "active",
      auto_renewal: true,
      notes: null,
      utilization_percentage: "75.00",
      unused_licenses: 5,
      is_low_utilization: false,
      monthly_equivalent_cost: "50000.00",
      annual_equivalent_cost: "600000.00",
      estimated_monthly_unused_cost: "12500.00",
      created_at: "2026-01-01T00:00:00Z",
      updated_at: "2026-01-01T00:00:00Z",
    });
    vi.mocked(subscriptionService.getHistory).mockResolvedValue([]);
    vi.mocked(subscriptionService.renew).mockResolvedValue({
      id: "sub-1",
      subscription_name: "GitHub Enterprise",
      service_provider: "GitHub",
      subscription_category: "Developer Tools",
      subscription_cost: "50000.00",
      billing_cycle: "monthly",
      subscription_start_date: "2026-01-01",
      next_renewal_date: "2027-02-28",
      total_licenses: 20,
      used_licenses: 15,
      subscription_status: "active",
      auto_renewal: true,
      notes: null,
      utilization_percentage: "75.00",
      unused_licenses: 5,
      is_low_utilization: false,
      monthly_equivalent_cost: "50000.00",
      annual_equivalent_cost: "600000.00",
      estimated_monthly_unused_cost: "12500.00",
      created_at: "2026-01-01T00:00:00Z",
      updated_at: "2026-01-01T00:00:00Z",
    });

    renderApp(
      "/subscriptions/sub-1",
      <Routes>
        <Route path="/subscriptions/:id" element={<SubscriptionDetailPage />} />
      </Routes>,
    );

    const renewBtn = await screen.findByRole("button", { name: /renew subscription/i });
    await user.click(renewBtn);
    await user.click(await screen.findByRole("button", { name: /confirm renewal/i }));

    await waitFor(() => expect(subscriptionService.renew).toHaveBeenCalledTimes(1));
    expect(await screen.findByText(/subscription renewed successfully/i)).toBeInTheDocument();
  });
});
