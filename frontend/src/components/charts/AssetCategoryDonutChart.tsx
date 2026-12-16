import { Cell, Legend, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";
import { EmptyState } from "@/components/common/DataState";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { formatLabel } from "@/lib/formatters";
import type { CategorySpendBreakdown } from "@/types";

const COLORS = ["#6366F1", "#10B981", "#F59E0B", "#38BDF8", "#A855F7", "#EC4899", "#64748B"];

export function AssetCategoryDonutChart({ data }: { data: CategorySpendBreakdown[] }) {
  const chartData = data.map((item) => ({
    name: formatLabel(item.category),
    value: item.count,
  }));

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">IT Assets by Category</CardTitle>
        <CardDescription>Hardware distribution across asset classes</CardDescription>
      </CardHeader>
      <CardContent className="h-72">
        {chartData.length === 0 ? (
          <EmptyState title="No asset categories" description="Add hardware assets to view category distribution." />
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie
                data={chartData}
                dataKey="value"
                nameKey="name"
                innerRadius={58}
                outerRadius={88}
                paddingAngle={3}
              >
                {chartData.map((_, idx) => (
                  <Cell key={idx} fill={COLORS[idx % COLORS.length]} />
                ))}
              </Pie>
              <Tooltip
                contentStyle={{
                  backgroundColor: "var(--card)",
                  borderColor: "var(--border)",
                  color: "var(--text-primary)",
                  borderRadius: "8px",
                }}
              />
              <Legend wrapperStyle={{ fontSize: "12px" }} />
            </PieChart>
          </ResponsiveContainer>
        )}
      </CardContent>
    </Card>
  );
}
