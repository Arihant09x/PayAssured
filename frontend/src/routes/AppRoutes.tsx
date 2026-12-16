import { lazy, Suspense, useEffect } from "react";
import { Navigate, Route, Routes, useLocation } from "react-router-dom";
const AppShell = lazy(() => import("@/components/layout/AppShell").then((m) => ({ default: m.AppShell })));
const AssetDetailPage = lazy(() => import("@/features/assets/AssetDetailPage").then((m) => ({ default: m.AssetDetailPage })));
const PublicAssetPage = lazy(() => import("@/features/assets/PublicAssetPage").then((m) => ({ default: m.PublicAssetPage })));
const AssetsPage = lazy(() => import("@/features/assets/AssetsPage").then((m) => ({ default: m.AssetsPage })));
const LoginPage = lazy(() => import("@/features/auth/LoginPage").then((m) => ({ default: m.LoginPage })));
const UnauthorizedPage = lazy(() => import("@/features/auth/UnauthorizedPage").then((m) => ({ default: m.UnauthorizedPage })));
const DashboardPage = lazy(() => import("@/features/dashboard/DashboardPage").then((m) => ({ default: m.DashboardPage })));
const EmployeeDetailPage = lazy(() => import("@/features/employees/EmployeeDetailPage").then((m) => ({ default: m.EmployeeDetailPage })));
const EmployeesPage = lazy(() => import("@/features/employees/EmployeesPage").then((m) => ({ default: m.EmployeesPage })));
const NotificationsPage = lazy(() => import("@/features/notifications/NotificationsPage").then((m) => ({ default: m.NotificationsPage })));
const CostOptimizationPage = lazy(() => import("@/features/reports/CostOptimizationPage").then((m) => ({ default: m.CostOptimizationPage })));
const ReportsPage = lazy(() => import("@/features/reports/ReportsPage").then((m) => ({ default: m.ReportsPage })));
const SettingsPage = lazy(() => import("@/features/settings/SettingsPage").then((m) => ({ default: m.SettingsPage })));
const SubscriptionDetailPage = lazy(() => import("@/features/subscriptions/SubscriptionDetailPage").then((m) => ({ default: m.SubscriptionDetailPage })));
const SubscriptionsPage = lazy(() => import("@/features/subscriptions/SubscriptionsPage").then((m) => ({ default: m.SubscriptionsPage })));
import { useAuth } from "@/hooks/useAuth";

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { user, isLoading } = useAuth();
  if (isLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-background text-sm text-muted-foreground">
        Verifying authenticated session...
      </div>
    );
  }
  if (!user) {
    return <Navigate to="/login" replace />;
  }
  return <>{children}</>;
}

function RouteMetadata() {
  const { pathname } = useLocation();
  useEffect(() => {
    const page = pathname === "/" ? "Dashboard" : pathname.startsWith("/employees") ? "Employees"
      : pathname.startsWith("/assets") ? "Assets" : pathname.startsWith("/subscriptions") ? "Subscriptions"
      : pathname.startsWith("/reports") ? "Reports" : pathname.startsWith("/cost-optimization") ? "Cost Optimization"
      : pathname.startsWith("/notifications") ? "Notifications" : pathname.startsWith("/settings") ? "Settings"
      : pathname.startsWith("/public/assets") ? "Public Asset" : pathname === "/login" ? "Sign In" : "Page";
    document.title = `${page} | PayAssured`;
    const robots = document.querySelector<HTMLMetaElement>('meta[name="robots"]');
    if (robots) robots.content = "noindex, nofollow";
  }, [pathname]);
  return null;
}

export function AppRoutes() {
  return (
    <Suspense fallback={<div className="flex min-h-screen items-center justify-center bg-background text-sm text-muted-foreground">Loading PayAssured…</div>}>
    <RouteMetadata />
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/public/assets/:token" element={<PublicAssetPage />} />
      <Route
        path="/"
        element={
          <ProtectedRoute>
            <AppShell />
          </ProtectedRoute>
        }
      >
        <Route index element={<DashboardPage />} />
        <Route path="employees" element={<EmployeesPage />} />
        <Route path="employees/:id" element={<EmployeeDetailPage />} />
        <Route path="assets" element={<AssetsPage />} />
        <Route path="assets/:id" element={<AssetDetailPage />} />
        <Route path="subscriptions" element={<SubscriptionsPage />} />
        <Route path="subscriptions/:id" element={<SubscriptionDetailPage />} />
        <Route path="reports" element={<ReportsPage />} />
        <Route path="cost-optimization" element={<CostOptimizationPage />} />
        <Route path="notifications" element={<NotificationsPage />} />
        <Route path="settings" element={<SettingsPage />} />
        <Route path="unauthorized" element={<UnauthorizedPage />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
    </Suspense>
  );
}
