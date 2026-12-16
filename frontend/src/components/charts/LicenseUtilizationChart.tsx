import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { EmptyState } from "@/components/common/DataState";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import type { LicenseUtilizationDetail } from "@/types";

export function LicenseUtilizationChart({ data }: { data: LicenseUtilizationDetail[] }) {
  const chartData = data.map((item) => ({
    name: item.subscription_name,
    utilization: Number(item.utilization_percentage),
    isLow: item.is_low_utilization,
  }));

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">License Utilization (%)</CardTitle>
        <CardDescription>Horizontal seat occupancy across active subscriptions (amber/red &lt; 50%)</CardDescription>
      </CardHeader>
      <CardContent className="h-72">
        {chartData.length === 0 ? (
          <EmptyState title="No active licenses" description="Add active subscriptions to analyze seat utilization." />
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={chartData} layout="vertical" margin={{ top: 4, right: 20, left: 20, bottom: 4 }}>
              <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="var(--border)" />
              <XAxis type="number" domain={[0, 100]} tick={{ fontSize: 11, fill: "var(--text-secondary)" }} />
              <YAxis
                type="category"
                dataKey="name"
                width={150}
                tick={{ fontSize: 11, fill: "var(--text-secondary)" }}
              />
              <Tooltip
                contentStyle={{
                  backgroundColor: "var(--card)",
                  borderColor: "var(--border)",
                  color: "var(--text-primary)",
                  borderRadius: "8px",
                }}
              />
              <Bar dataKey="utilization" name="Utilization %" radius={[0, 6, 6, 0]}>
                {chartData.map((entry, idx) => (
                  <Cell
                    key={idx}
                    fill={entry.utilization === 0 ? "#EF4444" : entry.isLow ? "#F59E0B" : "#10B981"}
                  />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        )}
      </CardContent>
    </Card>
  );
}
