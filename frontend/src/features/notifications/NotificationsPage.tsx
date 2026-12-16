import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowUpRight, CheckCheck, RefreshCw } from "lucide-react";
import { Link } from "react-router-dom";
import { toast } from "sonner";
import { EmptyState, ErrorState, TableSkeleton } from "@/components/common/DataState";
import { PageHeader } from "@/components/common/PageHeader";
import { PaginationBar } from "@/components/common/PaginationBar";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { useAuth } from "@/hooks/useAuth";
import { extractApiErrorMessage } from "@/lib/errors";
import { formatDate, formatDateTime, formatLabel } from "@/lib/formatters";
import { notificationService } from "@/services/notification.service";

export function NotificationsPage() {
  const { user } = useAuth();
  const canSync = user?.role === "admin" || user?.role === "manager";
  const [unreadOnly, setUnreadOnly] = useState(false);
  const [typeFilter, setTypeFilter] = useState("");
  const [page, setPage] = useState(1);
  const queryClient = useQueryClient();

  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ["notifications", unreadOnly, typeFilter, page],
    queryFn: () =>
      notificationService.list({
        unread_only: unreadOnly || undefined,
        notification_type: typeFilter || undefined,
        page,
        page_size: 15,
      }),
  });

  const invalidateAll = () => {
    queryClient.invalidateQueries({ queryKey: ["notifications"] });
    queryClient.invalidateQueries({ queryKey: ["notifications-topbar"] });
    queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
  };

  const syncMutation = useMutation({
    mutationFn: notificationService.sync,
    onSuccess: (res) => {
      toast.success(`Synced alerts: ${res.created_count} new notification(s)`);
      invalidateAll();
    },
    onError: (err) => toast.error(extractApiErrorMessage(err, "Failed to synchronize alerts")),
  });

  const markReadMutation = useMutation({
    mutationFn: notificationService.markRead,
    onSuccess: () => {
      toast.success("Notification marked as read");
      invalidateAll();
    },
    onError: (err) => toast.error(extractApiErrorMessage(err, "Failed to update notification")),
  });

  const markAllMutation = useMutation({
    mutationFn: notificationService.markAllRead,
    onSuccess: () => {
      toast.success("All notifications marked as read");
      invalidateAll();
    },
    onError: (err) => toast.error(extractApiErrorMessage(err, "Failed to mark notifications read")),
  });

  return (
    <div className="space-y-6">
      <PageHeader
        title="Notification Center"
        description="Automated alerts for 30-day renewals, warranty expirations, low utilization, and maintenance"
        actions={
          <div className="flex flex-wrap items-center gap-2">
            {canSync && (
              <Button variant="outline" onClick={() => syncMutation.mutate()} disabled={syncMutation.isPending}>
                <RefreshCw className="h-4 w-4" /> {syncMutation.isPending ? "Syncing..." : "Sync Alerts"}
              </Button>
            )}
            <Button onClick={() => markAllMutation.mutate()} disabled={markAllMutation.isPending}>
              <CheckCheck className="h-4 w-4" /> Mark All Read
            </Button>
          </div>
        }
      />

      <Card>
        <CardContent className="pt-5">
          <div className="mb-4 flex flex-wrap items-center gap-3">
            <select
              aria-label="Filter read state"
              className="h-9 rounded-md border bg-background px-3 text-sm"
              value={unreadOnly ? "unread" : "all"}
              onChange={(e) => {
                setUnreadOnly(e.target.value === "unread");
                setPage(1);
              }}
            >
              <option value="all">All notifications</option>
              <option value="unread">Unread only</option>
            </select>

            <select
              aria-label="Filter notification type"
              className="h-9 rounded-md border bg-background px-3 text-sm"
              value={typeFilter}
              onChange={(e) => {
                setTypeFilter(e.target.value);
                setPage(1);
              }}
            >
              <option value="">All alert types</option>
              <option value="subscription_renewal">Subscription Renewal</option>
              <option value="warranty_expiring">Warranty Expiring</option>
              <option value="low_license_utilization">Low License Utilization</option>
              <option value="unused_licenses">Unused Licenses</option>
              <option value="asset_under_maintenance">Asset Under Maintenance</option>
              <option value="budget_threshold">Budget Threshold</option>
            </select>
          </div>

          {isLoading ? (
            <TableSkeleton rows={5} />
          ) : isError ? (
            <ErrorState message="Failed to load notifications." onRetry={() => refetch()} />
          ) : (data?.items.length ?? 0) === 0 ? (
            <EmptyState
              title="No notifications found"
              description="You are caught up on all IT governance alerts."
            />
          ) : (
            <>
              <div className="divide-y">
                {data?.items.map((item) => (
                  <div
                    key={item.id}
                    className={`flex flex-col gap-3 py-4 sm:flex-row sm:items-center sm:justify-between ${
                      item.is_read ? "opacity-75" : ""
                    }`}
                  >
                    <div className="space-y-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <Badge variant={item.is_read ? "muted" : "warning"}>
                          {formatLabel(item.notification_type)}
                        </Badge>
                        <p className="font-semibold text-foreground">{item.title}</p>
                        {!item.is_read && <span className="h-2 w-2 rounded-full bg-primary" />}
                      </div>
                      <p className="text-sm text-muted-foreground">{item.description}</p>
                      <div className="flex flex-wrap items-center gap-3 text-xs text-muted-foreground">
                        <span>Created {formatDateTime(item.created_at)}</span>
                        {item.due_date && <span className="text-amber-400">Due {formatDate(item.due_date)}</span>}
                        {item.related_asset_id && (
                          <Link
                            to={`/assets/${item.related_asset_id}`}
                            className="inline-flex items-center gap-0.5 font-medium text-primary hover:underline"
                          >
                            View Asset <ArrowUpRight className="h-3 w-3" />
                          </Link>
                        )}
                        {item.related_subscription_id && (
                          <Link
                            to={`/subscriptions/${item.related_subscription_id}`}
                            className="inline-flex items-center gap-0.5 font-medium text-primary hover:underline"
                          >
                            View Subscription <ArrowUpRight className="h-3 w-3" />
                          </Link>
                        )}
                      </div>
                    </div>

                    {!item.is_read && (
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => markReadMutation.mutate(item.id)}
                        disabled={markReadMutation.isPending}
                      >
                        Mark as read
                      </Button>
                    )}
                  </div>
                ))}
              </div>

              {data && (
                <PaginationBar
                  page={data.page}
                  totalPages={data.total_pages}
                  total={data.total}
                  onPageChange={setPage}
                />
              )}
            </>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
