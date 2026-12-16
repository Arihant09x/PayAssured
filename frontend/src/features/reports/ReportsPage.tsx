import { useQuery } from "@tanstack/react-query";
import { Download } from "lucide-react";
import { toast } from "sonner";
import { CardGridSkeleton, EmptyState, ErrorState } from "@/components/common/DataState";
import { PageHeader } from "@/components/common/PageHeader";
import { StatCard } from "@/components/common/StatCard";
import { StatusBadge } from "@/components/common/StatusBadge";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { extractApiErrorMessage } from "@/lib/errors";
import { saveDownload } from "@/lib/download";
import { formatCurrency, formatDate, formatLabel } from "@/lib/formatters";
import { assetService } from "@/services/asset.service";
import { dashboardService } from "@/services/dashboard.service";
import { reportService } from "@/services/report.service";

export function ReportsPage() {
  const overviewQuery = useQuery({ queryKey: ["reports-overview"], queryFn: reportService.overview });
  const expensesQuery = useQuery({ queryKey: ["dashboard-expenses"], queryFn: dashboardService.getExpenses });
  const summaryQuery = useQuery({ queryKey: ["dashboard-summary"], queryFn: dashboardService.getSummary });
  const assetsQuery = useQuery({
    queryKey: ["reports-assets"],
    queryFn: () => assetService.list({ page_size: 100 }),
  });

  const handleExport = async (kind: "assets" | "employees" | "subscriptions" | "expenses", filename: string) => {
    try {
      const result = await reportService.downloadCsv(kind);
      saveDownload(result.blob, filename, result.contentDisposition);
      toast.success(`Exported ${filename}`);
    } catch (err) {
      toast.error(extractApiErrorMessage(err, "Failed to export CSV"));
    }
  };

  if (overviewQuery.isLoading || expensesQuery.isLoading || summaryQuery.isLoading) {
    return <CardGridSkeleton count={4} />;
  }

  if (overviewQuery.isError || expensesQuery.isError || summaryQuery.isError) {
    return <ErrorState message="Failed to generate executive reports." onRetry={() => overviewQuery.refetch()} />;
  }

  const overview = overviewQuery.data!;
  const expenses = expensesQuery.data!;
  const summary = summaryQuery.data!;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Executive Reports"
        description="Auditable hardware inventory, SaaS recurring spend, license utilization, and CSV exports"
        actions={
          <div className="flex flex-wrap gap-2">
            <Button variant="outline" size="sm" onClick={() => handleExport("assets", "payassured-assets-report.csv")}>
              <Download className="h-3.5 w-3.5" /> Assets CSV
            </Button>
            <Button
              variant="outline"
              size="sm"
              onClick={() => handleExport("subscriptions", "payassured-subscriptions-report.csv")}
            >
              <Download className="h-3.5 w-3.5" /> Subscriptions CSV
            </Button>
            <Button
              variant="outline"
              size="sm"
              onClick={() => handleExport("employees", "payassured-employees-report.csv")}
            >
              <Download className="h-3.5 w-3.5" /> Employees CSV
            </Button>
            <Button variant="outline" size="sm" onClick={() => handleExport("expenses", "payassured-expenses-report.csv")}>
              <Download className="h-3.5 w-3.5" /> Expenses CSV
            </Button>
          </div>
        }
      />

      {/* Monthly & Annual Recurring Expense Summary */}
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          title="Monthly Recurring Spend"
          value={formatCurrency(expenses.monthly_expense_total, expenses.currency_code)}
          subtitle={`${expenses.active_subscription_count} active subscriptions`}
          icon={Download}
        />
        <StatCard
          title="Annual Expense Summary"
          value={formatCurrency(expenses.annual_expense_total, expenses.currency_code)}
          subtitle="Excludes expired & cancelled tools"
          icon={Download}
        />
        <StatCard
          title="Unused Licenses"
          value={expenses.total_unused_licenses}
          subtitle="Across active SaaS agreements"
          icon={Download}
          tone="warning"
        />
        <StatCard
          title="Est. Monthly Unused Cost"
          value={formatCurrency(overview.total_monthly_unused_license_cost_estimate, overview.currency_code)}
          subtitle="Proportional seat cost estimate"
          icon={Download}
          tone="danger"
        />
      </div>

      <Tabs defaultValue="expenses">
        <TabsList className="flex-wrap h-auto">
          <TabsTrigger value="expenses">Subscription Expense & Utilization</TabsTrigger>
          <TabsTrigger value="assets">Asset Inventory & Department</TabsTrigger>
          <TabsTrigger value="renewals">Upcoming Renewals</TabsTrigger>
          <TabsTrigger value="warranties">Warranty Expiry</TabsTrigger>
        </TabsList>

        <TabsContent value="expenses" className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle className="text-base">License Utilization & Expense Breakdown</CardTitle>
              <CardDescription>
                Monthly/annual equivalents normalized via Decimal precision; below 50% highlighted
              </CardDescription>
            </CardHeader>
            <CardContent className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="border-b text-xs uppercase text-muted-foreground">
                  <tr>
                    <th className="py-3 pr-4">Subscription</th>
                    <th className="py-3 pr-4">Provider</th>
                    <th className="py-3 pr-4">Cycle</th>
                    <th className="py-3 pr-4">Seats</th>
                    <th className="py-3 pr-4">Utilization</th>
                    <th className="py-3 pr-4">Monthly</th>
                    <th className="py-3 pr-4">Annual</th>
                    <th className="py-3">Est. Unused Cost</th>
                  </tr>
                </thead>
                <tbody className="divide-y">
                  {overview.subscription_efficiency.map((row) => (
                    <tr key={`${row.subscription_name}-${row.service_provider}`}>
                      <td className="py-3 pr-4 font-medium">{row.subscription_name}</td>
                      <td className="py-3 pr-4 text-muted-foreground">{row.service_provider}</td>
                      <td className="py-3 pr-4">{formatLabel(row.billing_cycle)}</td>
                      <td className="py-3 pr-4">
                        {row.used_licenses}/{row.total_licenses}
                      </td>
                      <td className="py-3 pr-4">
                        <Badge variant={row.is_low_utilization ? "warning" : "success"}>
                          {row.utilization_percentage}%
                        </Badge>
                      </td>
                      <td className="py-3 pr-4">{formatCurrency(row.monthly_cost, overview.currency_code)}</td>
                      <td className="py-3 pr-4">{formatCurrency(row.annual_cost, overview.currency_code)}</td>
                      <td className="py-3 font-medium text-amber-400">
                        {formatCurrency(row.estimated_wasted_monthly_cost, overview.currency_code)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="assets" className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Department Hardware Allocations</CardTitle>
            </CardHeader>
            <CardContent className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="border-b text-xs uppercase text-muted-foreground">
                  <tr>
                    <th className="py-3 pr-4">Department</th>
                    <th className="py-3 pr-4">Employees</th>
                    <th className="py-3 pr-4">Assigned Assets</th>
                    <th className="py-3">Portfolio Value</th>
                  </tr>
                </thead>
                <tbody className="divide-y">
                  {overview.department_allocations.map((row) => (
                    <tr key={row.department}>
                      <td className="py-3 pr-4 font-medium">{row.department}</td>
                      <td className="py-3 pr-4">{row.employee_count}</td>
                      <td className="py-3 pr-4">{row.assigned_asset_count}</td>
                      <td className="py-3 font-medium">
                        {formatCurrency(row.assigned_asset_value, overview.currency_code)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="text-base">Asset Inventory Ledger</CardTitle>
            </CardHeader>
            <CardContent className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="border-b text-xs uppercase text-muted-foreground">
                  <tr>
                    <th className="py-3 pr-4">Code</th>
                    <th className="py-3 pr-4">Asset</th>
                    <th className="py-3 pr-4">Category</th>
                    <th className="py-3 pr-4">Purchase Price</th>
                    <th className="py-3">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y">
                  {(assetsQuery.data?.items ?? []).map((asset) => (
                    <tr key={asset.id}>
                      <td className="py-3 pr-4 font-mono text-xs">{asset.asset_code}</td>
                      <td className="py-3 pr-4 font-medium">{asset.asset_name}</td>
                      <td className="py-3 pr-4">{formatLabel(asset.asset_category)}</td>
                      <td className="py-3 pr-4">{formatCurrency(asset.purchase_price, overview.currency_code)}</td>
                      <td className="py-3">
                        <StatusBadge status={asset.asset_status} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="renewals">
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Upcoming Renewal Schedule (Next 30 Days)</CardTitle>
            </CardHeader>
            <CardContent>
              {summary.upcoming_renewals.length === 0 ? (
                <EmptyState title="No upcoming renewals" description="No active renewals within 30 days." />
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-sm">
                    <thead className="border-b text-xs uppercase text-muted-foreground">
                      <tr>
                        <th className="py-3 pr-4">Subscription</th>
                        <th className="py-3 pr-4">Provider</th>
                        <th className="py-3 pr-4">Renewal Date</th>
                        <th className="py-3 pr-4">Cost</th>
                        <th className="py-3">Days Left</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y">
                      {summary.upcoming_renewals.map((r) => (
                        <tr key={r.id}>
                          <td className="py-3 pr-4 font-medium">{r.subscription_name}</td>
                          <td className="py-3 pr-4">{r.service_provider}</td>
                          <td className="py-3 pr-4">{formatDate(r.next_renewal_date)}</td>
                          <td className="py-3 pr-4">{formatCurrency(r.subscription_cost, overview.currency_code)}</td>
                          <td className="py-3">
                            <Badge variant={r.days_remaining <= 10 ? "danger" : "warning"}>
                              {r.days_remaining} days
                            </Badge>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="warranties">
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Warranty Expiry Report (Next 30 Days)</CardTitle>
            </CardHeader>
            <CardContent>
              {summary.expiring_warranties.length === 0 ? (
                <EmptyState title="No expiring warranties" description="No hardware warranties expire within 30 days." />
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-sm">
                    <thead className="border-b text-xs uppercase text-muted-foreground">
                      <tr>
                        <th className="py-3 pr-4">Asset Code</th>
                        <th className="py-3 pr-4">Asset Name</th>
                        <th className="py-3 pr-4">Category</th>
                        <th className="py-3 pr-4">Expiry Date</th>
                        <th className="py-3">Days Left</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y">
                      {summary.expiring_warranties.map((w) => (
                        <tr key={w.id}>
                          <td className="py-3 pr-4 font-mono text-xs">{w.asset_code}</td>
                          <td className="py-3 pr-4 font-medium">{w.asset_name}</td>
                          <td className="py-3 pr-4">{formatLabel(w.asset_category)}</td>
                          <td className="py-3 pr-4">{formatDate(w.warranty_expiry_date)}</td>
                          <td className="py-3">
                            <Badge variant={w.days_remaining <= 10 ? "danger" : "warning"}>
                              {w.days_remaining} days
                            </Badge>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
}
