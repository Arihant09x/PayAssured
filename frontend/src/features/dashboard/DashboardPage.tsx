import { useQuery } from "@tanstack/react-query";
import {
  AlertTriangle,
  BellRing,
  CalendarClock,
  CheckCircle2,
  CreditCard,
  Laptop,
  PackageCheck,
  Sparkles,
  TrendingUp,
  Users,
  Wallet,
  Wrench,
} from "lucide-react";
import { Link } from "react-router-dom";
import { AssetCategoryDonutChart } from "@/components/charts/AssetCategoryDonutChart";
import { AssetStatusChart } from "@/components/charts/AssetStatusChart";
import { CategorySpendChart } from "@/components/charts/CategorySpendChart";
import { LicenseUtilizationChart } from "@/components/charts/LicenseUtilizationChart";
import { CardGridSkeleton, EmptyState, ErrorState } from "@/components/common/DataState";
import { PageHeader } from "@/components/common/PageHeader";
import { StatCard } from "@/components/common/StatCard";
import { StatusBadge } from "@/components/common/StatusBadge";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { formatCurrency, formatDate, formatLabel } from "@/lib/formatters";
import { dashboardService } from "@/services/dashboard.service";
import { reportService } from "@/services/report.service";

export function DashboardPage() {
  const summaryQuery = useQuery({
    queryKey: ["dashboard-summary"],
    queryFn: dashboardService.getSummary,
  });

  const expensesQuery = useQuery({
    queryKey: ["dashboard-expenses"],
    queryFn: dashboardService.getExpenses,
  });

  const recommendationsQuery = useQuery({
    queryKey: ["reports-recommendations"],
    queryFn: reportService.recommendations,
  });

  if (summaryQuery.isLoading || expensesQuery.isLoading) {
    return (
      <div className="space-y-6">
        <PageHeader
          title="Executive IT Dashboard"
          description="Live hardware custody, SaaS run-rate, license utilization, and compliance telemetry"
        />
        <CardGridSkeleton count={8} />
      </div>
    );
  }

  if (summaryQuery.isError || !summaryQuery.data) {
    return (
      <ErrorState
        title="Dashboard metrics unavailable"
        message="Could not fetch live telemetry from the PayAssured API."
        onRetry={() => {
          summaryQuery.refetch();
          expensesQuery.refetch();
        }}
      />
    );
  }

  const data = summaryQuery.data;
  const expenses = expensesQuery.data;
  const recommendations = recommendationsQuery.data ?? [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Executive IT Dashboard"
        description="Real-time hardware inventory, SaaS recurring expenses, renewals, and optimization insights"
      />

      {/* Top 8 Mandatory KPI Cards */}
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          title="Total IT Assets"
          value={data.total_assets}
          subtitle={`${data.retired_assets_count} retired in lifecycle`}
          icon={Laptop}
          tone="primary"
        />
        <StatCard
          title="Assigned Assets"
          value={data.assigned_assets_count}
          subtitle={`${data.active_employees} active employees`}
          icon={Users}
          tone="primary"
        />
        <StatCard
          title="Available Assets"
          value={data.available_assets_count}
          subtitle="Ready for immediate deployment"
          icon={PackageCheck}
          tone="success"
        />
        <StatCard
          title="Under Maintenance"
          value={data.maintenance_assets_count}
          subtitle="Hardware undergoing service"
          icon={Wrench}
          tone={data.maintenance_assets_count > 0 ? "warning" : "success"}
        />
        <StatCard
          title="Active Subscriptions"
          value={data.active_subscriptions}
          subtitle={`${data.total_subscriptions} total tracked tools`}
          icon={CheckCircle2}
          tone="success"
        />
        <StatCard
          title="Monthly SaaS Expenses"
          value={formatCurrency(data.monthly_subscription_spend, data.currency_code)}
          subtitle={`${data.budget_utilization_pct}% of ${formatCurrency(data.monthly_tech_budget, data.currency_code)} budget`}
          icon={CreditCard}
          tone={data.is_over_budget ? "danger" : "primary"}
        />
        <StatCard
          title="Annual SaaS Expenses"
          value={formatCurrency(data.annualized_subscription_spend, data.currency_code)}
          subtitle="Active recurring annualized run-rate"
          icon={TrendingUp}
          tone="primary"
        />
        <StatCard
          title="Upcoming Renewals"
          value={data.renewing_within_30_days_count}
          subtitle="Renewing within next 30 days"
          icon={CalendarClock}
          tone={data.renewing_within_30_days_count > 0 ? "warning" : "success"}
        />
      </div>

      {/* Secondary Executive Metrics Strip */}
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          title="Asset Purchase Value"
          value={formatCurrency(data.total_asset_value, data.currency_code)}
          subtitle="Total hardware capital recorded"
          icon={Wallet}
          tone="primary"
        />
        <StatCard
          title="Warranty Expirations"
          value={data.warranties_expiring_within_30_days_count}
          subtitle="Non-retired assets within 30 days"
          icon={AlertTriangle}
          tone={data.warranties_expiring_within_30_days_count > 0 ? "warning" : "success"}
        />
        <StatCard
          title="Unused Software Licenses"
          value={data.total_unused_licenses}
          subtitle="Unallocated seats across active tools"
          icon={Users}
          tone="warning"
        />
        <StatCard
          title="Est. Unused License Cost"
          value={formatCurrency(data.estimated_monthly_unused_license_cost, data.currency_code)}
          subtitle="Monthly proportional estimate (not guaranteed)"
          icon={Sparkles}
          tone="danger"
        />
      </div>

      {/* 4 Required Recharts Visualizations */}
      <div className="grid gap-6 lg:grid-cols-2">
        <AssetCategoryDonutChart data={data.asset_category_breakdown} />
        <AssetStatusChart data={data.asset_status_breakdown} />
        <CategorySpendChart data={data.subscription_category_breakdown} currencyCode={data.currency_code} />
        <LicenseUtilizationChart data={expenses?.license_utilization_details ?? []} />
      </div>

      {/* Upcoming Renewals & Warranty Expiry */}
      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle className="flex items-center gap-2 text-base">
                <BellRing className="h-4 w-4 text-primary" />
                Upcoming Renewals (Next 30 Days)
              </CardTitle>
              <CardDescription>Active subscriptions scheduled for renewal</CardDescription>
            </div>
            <Link to="/subscriptions" className="text-xs font-medium text-primary hover:underline">
              Manage all
            </Link>
          </CardHeader>
          <CardContent className="space-y-3">
            {data.upcoming_renewals.length === 0 ? (
              <EmptyState title="No upcoming renewals" description="No active subscriptions renew in the next 30 days." />
            ) : (
              data.upcoming_renewals.map((item) => (
                <Link
                  key={item.id}
                  to={`/subscriptions/${item.id}`}
                  className="flex items-center justify-between gap-3 rounded-lg border p-3 transition-colors hover:border-primary/40 hover:bg-muted/40"
                >
                  <div className="min-w-0">
                    <p className="truncate text-sm font-semibold">{item.subscription_name}</p>
                    <p className="text-xs text-muted-foreground">
                      {item.service_provider} · {formatDate(item.next_renewal_date)} ·{" "}
                      {formatCurrency(item.subscription_cost, data.currency_code)} ({formatLabel(item.billing_cycle)})
                    </p>
                  </div>
                  <div className="flex shrink-0 items-center gap-2">
                    <Badge variant={item.auto_renewal ? "success" : "muted"}>
                      {item.auto_renewal ? "Auto-renew" : "Manual"}
                    </Badge>
                    <Badge variant={item.days_remaining <= 10 ? "danger" : "warning"}>
                      {item.days_remaining}d left
                    </Badge>
                  </div>
                </Link>
              ))
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle className="flex items-center gap-2 text-base">
                <AlertTriangle className="h-4 w-4 text-warning" />
                Warranty Expiry Watchlist
              </CardTitle>
              <CardDescription>Non-retired hardware expiring within 30 days</CardDescription>
            </div>
            <Link to="/assets" className="text-xs font-medium text-primary hover:underline">
              View assets
            </Link>
          </CardHeader>
          <CardContent className="space-y-3">
            {data.expiring_warranties.length === 0 ? (
              <EmptyState title="All warranties healthy" description="No hardware warranties expire within 30 days." />
            ) : (
              data.expiring_warranties.map((item) => (
                <Link
                  key={item.id}
                  to={`/assets/${item.id}`}
                  className="flex items-center justify-between gap-3 rounded-lg border p-3 transition-colors hover:border-primary/40 hover:bg-muted/40"
                >
                  <div className="min-w-0">
                    <p className="truncate text-sm font-semibold">
                      {item.asset_code} · {item.asset_name}
                    </p>
                    <p className="text-xs text-muted-foreground">
                      {formatLabel(item.asset_category)} · {item.assigned_employee_name || "Stockroom"} ·{" "}
                      {formatDate(item.warranty_expiry_date)}
                    </p>
                  </div>
                  <Badge variant={item.days_remaining <= 10 ? "danger" : "warning"}>
                    {item.days_remaining}d left
                  </Badge>
                </Link>
              ))
            )}
          </CardContent>
        </Card>
      </div>

      {/* Low Utilization & Cost Optimization */}
      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Low License Utilization (&lt; 50%)</CardTitle>
            <CardDescription>Subscriptions with underutilized or zero assigned seats</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            {data.underutilized_subscriptions.length === 0 ? (
              <EmptyState title="Optimal utilization" description="All active subscriptions meet the 50% seat target." />
            ) : (
              data.underutilized_subscriptions.map((item) => (
                <Link
                  key={item.id}
                  to={`/subscriptions/${item.id}`}
                  className="flex items-center justify-between gap-3 rounded-lg border p-3 transition-colors hover:border-primary/40 hover:bg-muted/40"
                >
                  <div className="min-w-0">
                    <p className="truncate text-sm font-semibold">{item.subscription_name}</p>
                    <p className="text-xs text-muted-foreground">
                      {item.used_licenses}/{item.total_licenses} used · {item.unused_licenses} unused · Est.{" "}
                      {formatCurrency(item.estimated_monthly_unused_cost, data.currency_code)}/mo
                    </p>
                  </div>
                  <Badge variant={item.used_licenses === 0 ? "danger" : "warning"}>
                    {item.utilization_percentage}%
                  </Badge>
                </Link>
              ))
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle className="flex items-center gap-2 text-base">
                <Sparkles className="h-4 w-4 text-primary" />
                Cost Optimization Recommendations
              </CardTitle>
              <CardDescription>Rule-based insights backed by live PostgreSQL evidence</CardDescription>
            </div>
            <Link to="/cost-optimization" className="text-xs font-medium text-primary hover:underline">
              Explore all
            </Link>
          </CardHeader>
          <CardContent className="space-y-3">
            {recommendations.length === 0 ? (
              <EmptyState title="No recommendations" description="No optimization triggers detected right now." />
            ) : (
              recommendations.slice(0, 4).map((rec, idx) => (
                <div key={`${rec.rule_code}-${idx}`} className="rounded-lg border p-3">
                  <div className="flex items-center justify-between gap-2">
                    <p className="text-sm font-semibold">{rec.title}</p>
                    <StatusBadge status={rec.priority} />
                  </div>
                  <p className="mt-1 text-xs text-muted-foreground">{rec.description}</p>
                  {rec.estimated_monthly_cost_impact && (
                    <p className="mt-1.5 text-xs font-medium text-amber-400">
                      Estimated monthly impact:{" "}
                      {formatCurrency(rec.estimated_monthly_cost_impact, data.currency_code)} (estimate only)
                    </p>
                  )}
                </div>
              ))
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
