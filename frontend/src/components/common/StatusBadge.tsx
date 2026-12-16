import { Badge } from "@/components/ui/badge";
import { formatLabel } from "@/lib/formatters";

const STATUS_VARIANTS: Record<string, "success" | "warning" | "danger" | "default" | "muted"> = {
  active: "success",
  available: "success",
  assigned: "default",
  on_leave: "warning",
  under_maintenance: "warning",
  expired: "danger",
  offboarded: "muted",
  retired: "muted",
  cancelled: "muted",
  high: "danger",
  medium: "warning",
  low: "default",
};

export function StatusBadge({ status }: { status: string }) {
  return <Badge variant={STATUS_VARIANTS[status.toLowerCase()] ?? "default"}>{formatLabel(status)}</Badge>;
}
