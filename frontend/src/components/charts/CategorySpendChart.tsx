import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { EmptyState } from "@/components/common/DataState";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import type { CategorySpendBreakdown } from "@/types";

export function CategorySpendChart({
  data,
  currencyCode,
}: {
  data: CategorySpendBreakdown[];
  currencyCode: string;
}) {
  const chartData = data.map((item) => ({
    category: item.category,
    monthlySpend: Number(item.monthly_spend),
    count: item.count,
  }));

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">Subscription Expenses by Category</CardTitle>
        <CardDescription>Active monthly normalized run-rate ({currencyCode})</CardDescription>
      </CardHeader>
      <CardContent className="h-72">
        {chartData.length === 0 ? (
          <EmptyState title="No active SaaS spend" description="Active subscriptions will populate category spend." />
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={chartData} margin={{ top: 8, right: 12, left: 0, bottom: 20 }}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="var(--border)" />
              <XAxis
                dataKey="category"
                tick={{ fontSize: 11, fill: "var(--text-secondary)" }}
                interval={0}
                angle={-15}
                textAnchor="end"
              />
              <YAxis tick={{ fontSize: 11, fill: "var(--text-secondary)" }} />
              <Tooltip
                contentStyle={{
                  backgroundColor: "var(--card)",
                  borderColor: "var(--border)",
                  color: "var(--text-primary)",
                  borderRadius: "8px",
                }}
              />
              <Bar dataKey="monthlySpend" name={`Monthly (${currencyCode})`} fill="#6366F1" radius={[6, 6, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        )}
      </CardContent>
    </Card>
  );
}
