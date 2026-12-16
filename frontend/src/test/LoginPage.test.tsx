import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { LoginPage } from "@/features/auth/LoginPage";
import { authService } from "@/services/auth.service";

vi.mock("@/services/auth.service", () => ({
  authService: {
    login: vi.fn(),
    refresh: vi.fn(),
    logout: vi.fn(),
    me: vi.fn(),
    listUsers: vi.fn(),
    createUser: vi.fn(),
  },
}));

import { AuthProvider } from "@/hooks/useAuth";

function renderLogin() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <AuthProvider>
        <MemoryRouter>
          <LoginPage />
        </MemoryRouter>
      </AuthProvider>
    </QueryClientProvider>,
  );
}

describe("LoginPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(authService.refresh).mockRejectedValue(new Error("no session"));
  });

  it("validates email and password before submitting", async () => {
    const user = userEvent.setup();
    renderLogin();

    await waitFor(() => expect(screen.getByRole("button", { name: /sign in/i })).toBeInTheDocument());
    await user.click(screen.getByRole("button", { name: /sign in/i }));

    expect(await screen.findByText(/enter a valid work email/i)).toBeInTheDocument();
    expect(await screen.findByText(/password must be at least 8 characters/i)).toBeInTheDocument();
    expect(authService.login).not.toHaveBeenCalled();
  });

  it("submits credentials to authService.login", async () => {
    const user = userEvent.setup();
    vi.mocked(authService.login).mockResolvedValue({
      access_token: "tok",
      refresh_token: "ref",
      token_type: "bearer",
      expires_in: 1800,
      user: {
        id: "u1",
        full_name: "Admin User",
        email: "admin@example.com",
        role: "admin",
        is_active: true,
        last_login_at: null,
        created_at: "2026-01-01T00:00:00Z",
      },
    });

    renderLogin();
    await waitFor(() => expect(screen.getByLabelText(/work email/i)).toBeInTheDocument());
    await user.type(screen.getByLabelText(/work email/i), "admin@example.com");
    await user.type(screen.getByLabelText(/password/i), "StrongPass123!");
    await user.click(screen.getByRole("button", { name: /sign in/i }));

    await waitFor(() => expect(authService.login).toHaveBeenCalledWith("admin@example.com", "StrongPass123!"));
  });
});
