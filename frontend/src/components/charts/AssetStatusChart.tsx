import { Cell, Legend, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";
import { EmptyState } from "@/components/common/DataState";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { formatLabel } from "@/lib/formatters";
import type { AssetStatusBreakdown } from "@/types";

const STATUS_COLORS: Record<string, string> = {
  available: "#10B981",
  assigned: "#6366F1",
  under_maintenance: "#F59E0B",
  retired: "#64748B",
};

export function AssetStatusChart({ data }: { data: AssetStatusBreakdown[] }) {
  const chartData = data.map((item) => ({
    rawStatus: item.status,
    name: formatLabel(item.status),
    value: item.count,
  }));

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">IT Assets by Status</CardTitle>
        <CardDescription>Custody, stockroom, maintenance, and retired states</CardDescription>
      </CardHeader>
      <CardContent className="h-72">
        {chartData.length === 0 ? (
          <EmptyState title="No assets recorded" description="Register assets to view status allocation." />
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
                {chartData.map((item, idx) => (
                  <Cell key={idx} fill={STATUS_COLORS[item.rawStatus] ?? "#6366F1"} />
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
