import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Info, Sparkles } from "lucide-react";
import { CardGridSkeleton, EmptyState, ErrorState } from "@/components/common/DataState";
import { PageHeader } from "@/components/common/PageHeader";
import { StatusBadge } from "@/components/common/StatusBadge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { formatCurrency, formatLabel } from "@/lib/formatters";
import { dashboardService } from "@/services/dashboard.service";
import { reportService } from "@/services/report.service";

export function CostOptimizationPage() {
  const [priorityFilter, setPriorityFilter] = useState<"" | "high" | "medium" | "low">("");
  const recsQuery = useQuery({ queryKey: ["reports-recommendations"], queryFn: reportService.recommendations });
  const expensesQuery = useQuery({ queryKey: ["dashboard-expenses"], queryFn: dashboardService.getExpenses });

  if (recsQuery.isLoading || expensesQuery.isLoading) {
    return <CardGridSkeleton count={4} />;
  }

  if (recsQuery.isError) {
    return <ErrorState message="Failed to load cost optimization recommendations." onRetry={() => recsQuery.refetch()} />;
  }

  const currency = expensesQuery.data?.currency_code ?? "INR";
  const recs = (recsQuery.data ?? []).filter((r) => !priorityFilter || r.priority === priorityFilter);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Cost Optimization & Governance"
        description="Transparent rule-based recommendations backed by live database evidence"
      />

      <div className="flex items-start gap-2.5 rounded-xl border border-amber-500/30 bg-amber-500/10 p-4 text-xs text-amber-300">
        <Info className="mt-0.5 h-4 w-4 shrink-0" />
        <span>
          Estimated monthly cost impacts represent proportional unused license capacity calculated from current billing
          cycles. They are analytical indicators only and not guaranteed or realized savings.
        </span>
      </div>

      <div className="flex items-center gap-3">
        <select
          aria-label="Filter by priority"
          className="h-9 rounded-md border bg-card px-3 text-sm"
          value={priorityFilter}
          onChange={(e) => setPriorityFilter(e.target.value as "" | "high" | "medium" | "low")}
        >
          <option value="">All priorities</option>
          <option value="high">High Priority</option>
          <option value="medium">Medium Priority</option>
          <option value="low">Low Priority</option>
        </select>
      </div>

      {recs.length === 0 ? (
        <EmptyState
          title="No recommendations for this filter"
          description="All tracked licenses and assets satisfy the selected optimization rules."
        />
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {recs.map((rec, idx) => (
            <Card key={`${rec.rule_code}-${idx}`}>
              <CardHeader>
                <div className="flex items-start justify-between gap-3">
                  <CardTitle className="flex items-center gap-2 text-base">
                    <Sparkles className="h-4 w-4 text-primary" />
                    {rec.title}
                  </CardTitle>
                  <StatusBadge status={rec.priority} />
                </div>
                <CardDescription>{formatLabel(rec.rule_code.toLowerCase())}</CardDescription>
              </CardHeader>
              <CardContent className="space-y-3">
                <p className="text-sm text-muted-foreground">{rec.description}</p>

                {rec.estimated_monthly_cost_impact && (
                  <p className="text-sm font-semibold text-amber-400">
                    Estimated Monthly Cost Impact:{" "}
                    {formatCurrency(rec.estimated_monthly_cost_impact, currency)} (estimate)
                  </p>
                )}

                <div className="rounded-lg border bg-background p-3">
                  <p className="mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">
                    Supporting Database Evidence
                  </p>
                  <div className="grid gap-1 text-xs">
                    {Object.entries(rec.evidence).map(([key, value]) => (
                      <div key={key} className="flex justify-between gap-2">
                        <span className="text-muted-foreground">{formatLabel(key)}:</span>
                        <span className="truncate font-mono text-foreground">
                          {Array.isArray(value) ? value.join(", ") : String(value)}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
