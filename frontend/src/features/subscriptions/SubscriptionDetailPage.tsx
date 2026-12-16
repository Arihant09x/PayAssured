import { useEffect, useState } from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, CalendarCheck, CreditCard, Pencil, RefreshCw } from "lucide-react";
import { useForm } from "react-hook-form";
import { Link, useParams } from "react-router-dom";
import { toast } from "sonner";
import { z } from "zod";
import { ConfirmDialog } from "@/components/common/ConfirmDialog";
import { EmptyState, ErrorState, TableSkeleton } from "@/components/common/DataState";
import { PageHeader } from "@/components/common/PageHeader";
import { StatCard } from "@/components/common/StatCard";
import { StatusBadge } from "@/components/common/StatusBadge";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";
import { useAuth } from "@/hooks/useAuth";
import { extractApiErrorMessage } from "@/lib/errors";
import { formatCurrency, formatDate, formatDateTime, formatLabel } from "@/lib/formatters";
import { subscriptionService } from "@/services/subscription.service";
import type { SubscriptionStatus } from "@/types";

const editSubSchema = z
  .object({
    subscription_cost: z.string().refine((v) => Number(v) > 0, "Cost must be > 0"),
    total_licenses: z.coerce.number().int().min(1),
    used_licenses: z.coerce.number().int().min(0),
    next_renewal_date: z.string().optional(),
    subscription_status: z.enum(["active", "expired", "cancelled"]),
    auto_renewal: z.boolean(),
    notes: z.string().optional(),
  })
  .refine((d) => d.used_licenses <= d.total_licenses, {
    message: "Used licenses cannot exceed total licenses",
    path: ["used_licenses"],
  });

type EditSubValues = z.infer<typeof editSubSchema>;

export function SubscriptionDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { user } = useAuth();
  const isAdmin = user?.role === "admin";
  const queryClient = useQueryClient();

  const [editOpen, setEditOpen] = useState(false);
  const [renewOpen, setRenewOpen] = useState(false);
  const [renewCost, setRenewCost] = useState("");
  const [renewNotes, setRenewNotes] = useState("");
  const [lastRenewedNextDate, setLastRenewedNextDate] = useState<string | null>(null);
  const [statusTarget, setStatusTarget] = useState<SubscriptionStatus | null>(null);

  const subQuery = useQuery({
    queryKey: ["subscription", id],
    queryFn: () => subscriptionService.getById(id!),
    enabled: Boolean(id),
  });

  const historyQuery = useQuery({
    queryKey: ["subscription-history", id],
    queryFn: () => subscriptionService.getHistory(id!),
    enabled: Boolean(id),
  });

  const editForm = useForm<EditSubValues>({
    resolver: zodResolver(editSubSchema),
  });

  useEffect(() => {
    if (subQuery.data) {
      editForm.reset({
        subscription_cost: subQuery.data.subscription_cost,
        total_licenses: subQuery.data.total_licenses,
        used_licenses: subQuery.data.used_licenses,
        next_renewal_date: subQuery.data.next_renewal_date ?? "",
        subscription_status: subQuery.data.subscription_status,
        auto_renewal: subQuery.data.auto_renewal,
        notes: subQuery.data.notes ?? "",
      });
    }
  }, [subQuery.data, editForm]);

  const invalidateSubData = () => {
    queryClient.invalidateQueries({ queryKey: ["subscription", id] });
    queryClient.invalidateQueries({ queryKey: ["subscription-history", id] });
    queryClient.invalidateQueries({ queryKey: ["subscriptions"] });
    queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
    queryClient.invalidateQueries({ queryKey: ["dashboard-expenses"] });
  };

  const editMutation = useMutation({
    mutationFn: (values: EditSubValues) =>
      subscriptionService.update(id!, {
        ...values,
        next_renewal_date: values.next_renewal_date || null,
        notes: values.notes || null,
      }),
    onSuccess: () => {
      toast.success("Subscription updated");
      invalidateSubData();
      setEditOpen(false);
    },
    onError: (err) => toast.error(extractApiErrorMessage(err, "Update failed")),
  });

  const toggleAutoRenewMutation = useMutation({
    mutationFn: (enabled: boolean) => subscriptionService.update(id!, { auto_renewal: enabled }),
    onSuccess: (updated) => {
      toast.success(`Auto-renewal ${updated.auto_renewal ? "enabled" : "disabled"}`);
      invalidateSubData();
    },
    onError: (err) => toast.error(extractApiErrorMessage(err, "Failed to update auto-renewal")),
  });

  const statusMutation = useMutation({
    mutationFn: (nextStatus: SubscriptionStatus) =>
      subscriptionService.update(id!, { subscription_status: nextStatus }),
    onSuccess: () => {
      toast.success("Subscription status updated");
      invalidateSubData();
      setStatusTarget(null);
    },
    onError: (err) => toast.error(extractApiErrorMessage(err, "Status update failed")),
  });

  const renewMutation = useMutation({
    mutationFn: () =>
      subscriptionService.renew(id!, {
        new_cost: renewCost || null,
        notes: renewNotes || null,
      }),
    onSuccess: (updated) => {
      setLastRenewedNextDate(updated.next_renewal_date);
      toast.success(`Renewed! Next renewal date: ${formatDate(updated.next_renewal_date)}`);
      invalidateSubData();
    },
    onError: (err) => toast.error(extractApiErrorMessage(err, "Renewal failed")),
  });

  if (subQuery.isLoading) return <TableSkeleton rows={6} />;
  if (subQuery.isError || !subQuery.data) {
    return <ErrorState message="Subscription not found." onRetry={() => subQuery.refetch()} />;
  }

  const sub = subQuery.data;

  return (
    <div className="space-y-6">
      <div>
        <Button asChild variant="ghost" size="sm">
          <Link to="/subscriptions">
            <ArrowLeft className="h-4 w-4" /> Back to Subscriptions
          </Link>
        </Button>
      </div>

      <PageHeader
        title={sub.subscription_name}
        description={`${sub.service_provider} · ${sub.subscription_category} · ${formatLabel(sub.billing_cycle)}`}
        actions={
          isAdmin && (
            <div className="flex flex-wrap items-center gap-2">
              {sub.subscription_status === "active" && (
                <Button
                  onClick={() => {
                    setRenewCost(sub.subscription_cost);
                    setRenewNotes("");
                    setLastRenewedNextDate(null);
                    setRenewOpen(true);
                  }}
                >
                  <RefreshCw className="h-4 w-4" /> Renew Subscription
                </Button>
              )}
              <Button variant="outline" onClick={() => setEditOpen(true)}>
                <Pencil className="h-4 w-4" /> Edit
              </Button>
              {sub.subscription_status === "active" && (
                <Button variant="destructive" onClick={() => setStatusTarget("cancelled")}>
                  Cancel Subscription
                </Button>
              )}
              {sub.subscription_status !== "active" && (
                <Button variant="outline" onClick={() => setStatusTarget("active")}>
                  Reactivate
                </Button>
              )}
            </div>
          )
        }
      />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          title="Monthly Equivalent"
          value={formatCurrency(sub.monthly_equivalent_cost)}
          subtitle="Normalized monthly run-rate"
          icon={CreditCard}
          tone="primary"
        />
        <StatCard
          title="Annual Equivalent"
          value={formatCurrency(sub.annual_equivalent_cost)}
          subtitle="Annualized recurring spend"
          icon={CreditCard}
          tone="primary"
        />
        <StatCard
          title="License Utilization"
          value={`${sub.utilization_percentage}%`}
          subtitle={`${sub.used_licenses} / ${sub.total_licenses} used (${sub.unused_licenses} unused)`}
          icon={CalendarCheck}
          tone={sub.is_low_utilization ? "warning" : "success"}
        />
        <StatCard
          title="Est. Unused Seat Cost"
          value={formatCurrency(sub.estimated_monthly_unused_cost)}
          subtitle="Monthly proportional estimate"
          icon={CreditCard}
          tone="danger"
        />
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Subscription Metadata</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-sm">
            <div className="flex justify-between">
              <span className="text-muted-foreground">Status</span>
              <StatusBadge status={sub.subscription_status} />
            </div>
            <div className="flex justify-between">
              <span className="text-muted-foreground">Billing Cycle Cost</span>
              <span className="font-semibold">{formatCurrency(sub.subscription_cost)}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-muted-foreground">Start Date</span>
              <span>{formatDate(sub.subscription_start_date)}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-muted-foreground">Next Renewal Date</span>
              <span className="font-semibold text-primary">{formatDate(sub.next_renewal_date)}</span>
            </div>
            <div className="flex items-center justify-between pt-1">
              <span className="text-muted-foreground">Auto-Renewal</span>
              <div className="flex items-center gap-2">
                <Switch
                  checked={sub.auto_renewal}
                  disabled={!isAdmin || toggleAutoRenewMutation.isPending}
                  onCheckedChange={(checked) => toggleAutoRenewMutation.mutate(checked)}
                  aria-label="Toggle auto renewal"
                />
                <Badge variant={sub.auto_renewal ? "success" : "muted"}>
                  {sub.auto_renewal ? "Enabled" : "Manual"}
                </Badge>
              </div>
            </div>
            {sub.notes && (
              <div className="border-t pt-3">
                <p className="text-xs text-muted-foreground">Notes</p>
                <p className="mt-1 text-xs">{sub.notes}</p>
              </div>
            )}
          </CardContent>
        </Card>

        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle className="text-base">Renewal History</CardTitle>
            <CardDescription>Server-computed calendar renewals and cost adjustments</CardDescription>
          </CardHeader>
          <CardContent>
            {historyQuery.isLoading ? (
              <TableSkeleton rows={3} />
            ) : (historyQuery.data?.length ?? 0) === 0 ? (
              <EmptyState title="No renewal events" description="Renew this subscription to log its renewal timeline." />
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="border-b text-xs uppercase text-muted-foreground">
                    <tr>
                      <th className="py-2.5 pr-4">Previous Date</th>
                      <th className="py-2.5 pr-4">New Renewal Date</th>
                      <th className="py-2.5 pr-4">Previous Cost</th>
                      <th className="py-2.5 pr-4">New Cost</th>
                      <th className="py-2.5">Performed By</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y">
                    {historyQuery.data?.map((row) => (
                      <tr key={row.id}>
                        <td className="py-2.5 pr-4">{formatDate(row.previous_renewal_date)}</td>
                        <td className="py-2.5 pr-4 font-semibold text-primary">
                          {formatDate(row.new_renewal_date)}
                        </td>
                        <td className="py-2.5 pr-4">{formatCurrency(row.previous_cost)}</td>
                        <td className="py-2.5 pr-4 font-medium">{formatCurrency(row.new_cost)}</td>
                        <td className="py-2.5 text-xs text-muted-foreground">
                          {row.performed_by_name || "System"} · {formatDateTime(row.renewed_at)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Renew Subscription Dialog (authoritative date computed by backend!) */}
      <Dialog open={renewOpen} onOpenChange={setRenewOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Renew {sub.subscription_name}</DialogTitle>
            <DialogDescription>
              Current renewal date is <strong>{formatDate(sub.next_renewal_date)}</strong> ({formatLabel(sub.billing_cycle)} cycle).
              The backend computes the authoritative next calendar renewal date upon confirmation.
            </DialogDescription>
          </DialogHeader>

          {lastRenewedNextDate ? (
            <div className="space-y-4">
              <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-4 text-sm">
                <p className="font-semibold text-emerald-400">Subscription Renewed Successfully</p>
                <p className="mt-1 text-muted-foreground">
                  Authoritative next renewal date returned by backend:{" "}
                  <strong className="text-foreground">{formatDate(lastRenewedNextDate)}</strong>
                </p>
              </div>
              <Button className="w-full" onClick={() => setRenewOpen(false)}>
                Done
              </Button>
            </div>
          ) : (
            <div className="space-y-4">
              <div className="space-y-1">
                <Label htmlFor="renew-cost">Renewal Cost (INR)</Label>
                <Input
                  id="renew-cost"
                  type="number"
                  step="0.01"
                  value={renewCost}
                  onChange={(e) => setRenewCost(e.target.value)}
                />
              </div>
              <div className="space-y-1">
                <Label htmlFor="renew-notes">Renewal Notes (Optional)</Label>
                <Input
                  id="renew-notes"
                  placeholder="Invoice # or PO reference"
                  value={renewNotes}
                  onChange={(e) => setRenewNotes(e.target.value)}
                />
              </div>
              <div className="flex justify-end gap-2">
                <Button variant="outline" onClick={() => setRenewOpen(false)}>
                  Cancel
                </Button>
                <Button disabled={!renewCost || renewMutation.isPending} onClick={() => renewMutation.mutate()}>
                  {renewMutation.isPending ? "Renewing..." : "Confirm Renewal"}
                </Button>
              </div>
            </div>
          )}
        </DialogContent>
      </Dialog>

      {/* Edit Subscription Dialog */}
      <Dialog open={editOpen} onOpenChange={setEditOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Edit {sub.subscription_name}</DialogTitle>
          </DialogHeader>
          <form onSubmit={editForm.handleSubmit((v) => editMutation.mutate(v))} className="grid gap-3 sm:grid-cols-2">
            <div className="space-y-1">
              <Label>Subscription Cost</Label>
              <Input type="number" step="0.01" {...editForm.register("subscription_cost")} />
            </div>
            <div className="space-y-1">
              <Label>Next Renewal Date</Label>
              <Input type="date" {...editForm.register("next_renewal_date")} />
            </div>
            <div className="space-y-1">
              <Label>Purchased Licenses</Label>
              <Input type="number" {...editForm.register("total_licenses")} />
            </div>
            <div className="space-y-1">
              <Label>Used Licenses</Label>
              <Input type="number" {...editForm.register("used_licenses")} />
            </div>
            <div className="space-y-1 sm:col-span-2">
              <Label>Status</Label>
              <select
                className="h-9 w-full rounded-md border bg-background px-3 text-sm"
                {...editForm.register("subscription_status")}
              >
                <option value="active">Active</option>
                <option value="expired">Expired</option>
                <option value="cancelled">Cancelled</option>
              </select>
            </div>
            <div className="space-y-1 sm:col-span-2">
              <Label>Notes</Label>
              <Input {...editForm.register("notes")} />
            </div>
            <div className="sm:col-span-2">
              <Button type="submit" className="w-full" disabled={editMutation.isPending}>
                {editMutation.isPending ? "Saving..." : "Save Changes"}
              </Button>
            </div>
          </form>
        </DialogContent>
      </Dialog>

      <ConfirmDialog
        open={Boolean(statusTarget)}
        onOpenChange={(open) => !open && setStatusTarget(null)}
        title={`Change status to ${statusTarget ? formatLabel(statusTarget) : ""}?`}
        description="Inactive subscriptions (Expired/Cancelled) are excluded from active recurring expense calculations."
        variant={statusTarget === "cancelled" ? "destructive" : "default"}
        isPending={statusMutation.isPending}
        onConfirm={() => statusTarget && statusMutation.mutate(statusTarget)}
      />
    </div>
  );
}
