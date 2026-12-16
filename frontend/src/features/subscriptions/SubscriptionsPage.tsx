import { useEffect, useState } from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertCircle, Eye, Plus, RotateCcw, Search } from "lucide-react";
import { useForm } from "react-hook-form";
import { Link, useSearchParams } from "react-router-dom";
import { toast } from "sonner";
import { z } from "zod";
import { EmptyState, ErrorState, TableSkeleton } from "@/components/common/DataState";
import { PageHeader } from "@/components/common/PageHeader";
import { PaginationBar } from "@/components/common/PaginationBar";
import { SortHeaderButton } from "@/components/common/SortHeaderButton";
import { StatusBadge } from "@/components/common/StatusBadge";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useAuth } from "@/hooks/useAuth";
import { useDebounce } from "@/hooks/useDebounce";
import { extractApiErrorMessage } from "@/lib/errors";
import { formatCurrency, formatDate, formatLabel } from "@/lib/formatters";
import { subscriptionService } from "@/services/subscription.service";
import type { BillingCycle, SubscriptionCategory, SubscriptionStatus } from "@/types";

const SUB_CATEGORIES: SubscriptionCategory[] = [
  "Productivity Software",
  "Cloud Infrastructure",
  "Artificial Intelligence",
  "Developer Tools",
  "Security",
  "Domain and Hosting",
  "Communication",
  "Other",
];

const createSubSchema = z
  .object({
    subscription_name: z.string().min(2, "Subscription name is required"),
    service_provider: z.string().min(2, "Provider is required"),
    subscription_category: z.enum([
      "Productivity Software",
      "Cloud Infrastructure",
      "Artificial Intelligence",
      "Developer Tools",
      "Security",
      "Domain and Hosting",
      "Communication",
      "Other",
    ]),
    subscription_cost: z.string().refine((v) => Number(v) > 0, "Cost must be greater than 0"),
    billing_cycle: z.enum(["monthly", "quarterly", "half_yearly", "yearly"]),
    subscription_start_date: z.string().min(1, "Start date is required"),
    next_renewal_date: z.string().optional(),
    total_licenses: z.coerce.number().int().min(1, "Must be >= 1"),
    used_licenses: z.coerce.number().int().min(0, "Must be >= 0"),
    subscription_status: z.enum(["active", "expired", "cancelled"]),
    auto_renewal: z.boolean(),
    notes: z.string().optional(),
  })
  .refine((d) => d.used_licenses <= d.total_licenses, {
    message: "Used licenses cannot exceed purchased licenses",
    path: ["used_licenses"],
  })
  .refine((d) => !d.next_renewal_date || d.next_renewal_date >= d.subscription_start_date, {
    message: "Next renewal date cannot precede start date",
    path: ["next_renewal_date"],
  });

type CreateSubValues = z.infer<typeof createSubSchema>;

export function SubscriptionsPage() {
  const { user } = useAuth();
  const isAdmin = user?.role === "admin";
  const [searchParams] = useSearchParams();
  const [search, setSearch] = useState(() => searchParams.get("search") ?? "");
  const [categoryFilter, setCategoryFilter] = useState<SubscriptionCategory | "">("");
  const [statusFilter, setStatusFilter] = useState<SubscriptionStatus | "">("");
  const [cycleFilter, setCycleFilter] = useState<BillingCycle | "">("");
  const [autoRenewFilter, setAutoRenewFilter] = useState<"" | "true" | "false">("");
  const [sortBy, setSortBy] = useState<"next_renewal_date" | "subscription_cost" | "subscription_name" | "created_at">(
    "next_renewal_date",
  );
  const [sortOrder, setSortOrder] = useState<"asc" | "desc">("asc");
  const [page, setPage] = useState(1);
  const [createOpen, setCreateOpen] = useState(false);

  const debouncedSearch = useDebounce(search, 300);
  const queryClient = useQueryClient();

  useEffect(() => {
    const q = searchParams.get("search");
    if (q !== null) setSearch(q);
  }, [searchParams]);

  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ["subscriptions", debouncedSearch, categoryFilter, statusFilter, cycleFilter, sortBy, sortOrder, page],
    queryFn: () =>
      subscriptionService.list({
        search: debouncedSearch || undefined,
        category: categoryFilter,
        status: statusFilter,
        billing_cycle: cycleFilter,
        sort_by: sortBy,
        sort_order: sortOrder,
        page,
        page_size: 10,
      }),
  });

  const form = useForm<CreateSubValues>({
    resolver: zodResolver(createSubSchema),
    defaultValues: {
      subscription_category: "Productivity Software",
      billing_cycle: "monthly",
      subscription_status: "active",
      auto_renewal: true,
      total_licenses: 10,
      used_licenses: 0,
    },
  });

  const createMutation = useMutation({
    mutationFn: (values: CreateSubValues) =>
      subscriptionService.create({
        ...values,
        next_renewal_date: values.next_renewal_date || null,
        notes: values.notes || null,
      }),
    onSuccess: () => {
      toast.success("Subscription created successfully");
      queryClient.invalidateQueries({ queryKey: ["subscriptions"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-expenses"] });
      form.reset({
        subscription_category: "Productivity Software",
        billing_cycle: "monthly",
        subscription_status: "active",
        auto_renewal: true,
        total_licenses: 10,
        used_licenses: 0,
      });
      setCreateOpen(false);
    },
    onError: (err) => toast.error(extractApiErrorMessage(err, "Failed to create subscription")),
  });

  const handleSort = (field: string) => {
    const typed = field as typeof sortBy;
    if (sortBy === typed) {
      setSortOrder((prev) => (prev === "asc" ? "desc" : "asc"));
    } else {
      setSortBy(typed);
      setSortOrder("asc");
    }
    setPage(1);
  };

  const resetFilters = () => {
    setSearch("");
    setCategoryFilter("");
    setStatusFilter("");
    setCycleFilter("");
    setAutoRenewFilter("");
    setSortBy("next_renewal_date");
    setSortOrder("asc");
    setPage(1);
  };

  const visibleItems = (data?.items ?? []).filter((sub) => {
    if (autoRenewFilter === "true") return sub.auto_renewal;
    if (autoRenewFilter === "false") return !sub.auto_renewal;
    return true;
  });

  return (
    <div className="space-y-6">
      <PageHeader
        title="Software Subscriptions"
        description="Monitor SaaS renewals, seat utilization (<50% flagged), and recurring vendor spend"
        actions={
          isAdmin && (
            <Dialog open={createOpen} onOpenChange={setCreateOpen}>
              <DialogTrigger asChild>
                <Button>
                  <Plus className="h-4 w-4" /> Add Subscription
                </Button>
              </DialogTrigger>
              <DialogContent className="max-w-xl">
                <DialogHeader>
                  <DialogTitle>Register Software Subscription</DialogTitle>
                  <DialogDescription>Track recurring SaaS cost, renewal schedule, and license capacity.</DialogDescription>
                </DialogHeader>
                <form
                  onSubmit={form.handleSubmit((v) => createMutation.mutate(v))}
                  className="grid gap-3.5 sm:grid-cols-2"
                >
                  <div className="space-y-1">
                    <Label htmlFor="sub-name">Subscription Name</Label>
                    <Input id="sub-name" placeholder="Notion Business" {...form.register("subscription_name")} />
                    {form.formState.errors.subscription_name && (
                      <p className="text-xs text-danger">{form.formState.errors.subscription_name.message}</p>
                    )}
                  </div>
                  <div className="space-y-1">
                    <Label htmlFor="sub-provider">Service Provider</Label>
                    <Input id="sub-provider" placeholder="Notion Labs" {...form.register("service_provider")} />
                  </div>
                  <div className="space-y-1">
                    <Label htmlFor="sub-category">Category</Label>
                    <select
                      id="sub-category"
                      className="h-9 w-full rounded-md border bg-background px-3 text-sm"
                      {...form.register("subscription_category")}
                    >
                      {SUB_CATEGORIES.map((cat) => (
                        <option key={cat} value={cat}>
                          {cat}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div className="space-y-1">
                    <Label htmlFor="sub-cost">Subscription Cost (INR)</Label>
                    <Input id="sub-cost" type="number" step="0.01" placeholder="25000.00" {...form.register("subscription_cost")} />
                    {form.formState.errors.subscription_cost && (
                      <p className="text-xs text-danger">{form.formState.errors.subscription_cost.message}</p>
                    )}
                  </div>
                  <div className="space-y-1">
                    <Label htmlFor="sub-cycle">Billing Cycle</Label>
                    <select
                      id="sub-cycle"
                      className="h-9 w-full rounded-md border bg-background px-3 text-sm"
                      {...form.register("billing_cycle")}
                    >
                      <option value="monthly">Monthly</option>
                      <option value="quarterly">Quarterly</option>
                      <option value="half_yearly">Half-Yearly</option>
                      <option value="yearly">Yearly</option>
                    </select>
                  </div>
                  <div className="space-y-1">
                    <Label htmlFor="sub-status">Status</Label>
                    <select
                      id="sub-status"
                      className="h-9 w-full rounded-md border bg-background px-3 text-sm"
                      {...form.register("subscription_status")}
                    >
                      <option value="active">Active</option>
                      <option value="expired">Expired</option>
                      <option value="cancelled">Cancelled</option>
                    </select>
                  </div>
                  <div className="space-y-1">
                    <Label htmlFor="sub-start">Start Date</Label>
                    <Input id="sub-start" type="date" {...form.register("subscription_start_date")} />
                  </div>
                  <div className="space-y-1">
                    <Label htmlFor="sub-renewal">Next Renewal Date</Label>
                    <Input id="sub-renewal" type="date" {...form.register("next_renewal_date")} />
                    {form.formState.errors.next_renewal_date && (
                      <p className="text-xs text-danger">{form.formState.errors.next_renewal_date.message}</p>
                    )}
                  </div>
                  <div className="space-y-1">
                    <Label htmlFor="sub-total">Purchased Licenses</Label>
                    <Input id="sub-total" type="number" {...form.register("total_licenses")} />
                  </div>
                  <div className="space-y-1">
                    <Label htmlFor="sub-used">Used Licenses</Label>
                    <Input id="sub-used" type="number" {...form.register("used_licenses")} />
                    {form.formState.errors.used_licenses && (
                      <p className="text-xs text-danger">{form.formState.errors.used_licenses.message}</p>
                    )}
                  </div>
                  <div className="flex items-center gap-2 sm:col-span-2">
                    <input
                      id="sub-autorenew"
                      type="checkbox"
                      className="h-4 w-4 rounded border"
                      {...form.register("auto_renewal")}
                    />
                    <Label htmlFor="sub-autorenew">Auto-renewal enabled</Label>
                  </div>
                  <div className="space-y-1 sm:col-span-2">
                    <Label htmlFor="sub-notes">Notes</Label>
                    <Input id="sub-notes" placeholder="Team scope or contract reference" {...form.register("notes")} />
                  </div>
                  <div className="sm:col-span-2">
                    <Button type="submit" className="w-full" disabled={createMutation.isPending}>
                      {createMutation.isPending ? "Creating..." : "Create Subscription"}
                    </Button>
                  </div>
                </form>
              </DialogContent>
            </Dialog>
          )
        }
      />

      <Card>
        <CardContent className="pt-5">
          <div className="mb-4 flex flex-wrap items-center gap-3">
            <div className="relative min-w-[220px] flex-1 max-w-sm">
              <Search className="absolute left-3 top-2.5 h-4 w-4 text-muted-foreground" />
              <Input
                className="pl-9"
                aria-label="Search subscriptions"
                placeholder="Search subscription or provider..."
                value={search}
                onChange={(e) => {
                  setSearch(e.target.value);
                  setPage(1);
                }}
              />
            </div>

            <select
              aria-label="Filter by category"
              className="h-9 rounded-md border bg-background px-3 text-sm"
              value={categoryFilter}
              onChange={(e) => {
                setCategoryFilter(e.target.value as SubscriptionCategory | "");
                setPage(1);
              }}
            >
              <option value="">All categories</option>
              {SUB_CATEGORIES.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>

            <select
              aria-label="Filter by status"
              className="h-9 rounded-md border bg-background px-3 text-sm"
              value={statusFilter}
              onChange={(e) => {
                setStatusFilter(e.target.value as SubscriptionStatus | "");
                setPage(1);
              }}
            >
              <option value="">All statuses</option>
              <option value="active">Active</option>
              <option value="expired">Expired</option>
              <option value="cancelled">Cancelled</option>
            </select>

            <select
              aria-label="Filter by billing cycle"
              className="h-9 rounded-md border bg-background px-3 text-sm"
              value={cycleFilter}
              onChange={(e) => {
                setCycleFilter(e.target.value as BillingCycle | "");
                setPage(1);
              }}
            >
              <option value="">All billing cycles</option>
              <option value="monthly">Monthly</option>
              <option value="quarterly">Quarterly</option>
              <option value="half_yearly">Half-Yearly</option>
              <option value="yearly">Yearly</option>
            </select>

            <select
              aria-label="Filter by auto-renewal"
              className="h-9 rounded-md border bg-background px-3 text-sm"
              value={autoRenewFilter}
              onChange={(e) => setAutoRenewFilter(e.target.value as "" | "true" | "false")}
            >
              <option value="">Auto-renewal: Any</option>
              <option value="true">Auto-renewal ON</option>
              <option value="false">Auto-renewal OFF</option>
            </select>

            <Button variant="ghost" size="sm" onClick={resetFilters}>
              <RotateCcw className="h-3.5 w-3.5" /> Reset
            </Button>
          </div>

          {isLoading ? (
            <TableSkeleton />
          ) : isError ? (
            <ErrorState message="Failed to load software subscriptions." onRetry={() => refetch()} />
          ) : visibleItems.length === 0 ? (
            <EmptyState title="No subscriptions found" description="Try clearing filters or add a new subscription." />
          ) : (
            <>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="border-b text-xs">
                    <tr>
                      <th className="py-3 pr-4">
                        <SortHeaderButton
                          label="Subscription"
                          field="subscription_name"
                          activeField={sortBy}
                          order={sortOrder}
                          onSort={handleSort}
                        />
                      </th>
                      <th className="py-3 pr-4 uppercase tracking-wider text-muted-foreground">Provider</th>
                      <th className="py-3 pr-4 uppercase tracking-wider text-muted-foreground">Category</th>
                      <th className="py-3 pr-4">
                        <SortHeaderButton
                          label="Cost"
                          field="subscription_cost"
                          activeField={sortBy}
                          order={sortOrder}
                          onSort={handleSort}
                        />
                      </th>
                      <th className="py-3 pr-4 uppercase tracking-wider text-muted-foreground">Cycle</th>
                      <th className="py-3 pr-4">
                        <SortHeaderButton
                          label="Next Renewal"
                          field="next_renewal_date"
                          activeField={sortBy}
                          order={sortOrder}
                          onSort={handleSort}
                        />
                      </th>
                      <th className="py-3 pr-4 uppercase tracking-wider text-muted-foreground">Total</th>
                      <th className="py-3 pr-4 uppercase tracking-wider text-muted-foreground">Used</th>
                      <th className="py-3 pr-4 uppercase tracking-wider text-muted-foreground">Utilization</th>
                      <th className="py-3 pr-4 uppercase tracking-wider text-muted-foreground">Status</th>
                      <th className="py-3 uppercase tracking-wider text-muted-foreground">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y">
                    {visibleItems.map((sub) => {
                      const lowUtil = sub.subscription_status === "active" && Number(sub.utilization_percentage) < 50;
                      return (
                        <tr
                          key={sub.id}
                          className={`transition-colors hover:bg-muted/40 ${
                            lowUtil ? "bg-amber-500/5" : ""
                          }`}
                        >
                          <td className="py-3 pr-4 font-medium">
                            <Link to={`/subscriptions/${sub.id}`} className="text-primary hover:underline">
                              {sub.subscription_name}
                            </Link>
                          </td>
                          <td className="py-3 pr-4 text-muted-foreground">{sub.service_provider}</td>
                          <td className="py-3 pr-4">{sub.subscription_category}</td>
                          <td className="py-3 pr-4 font-semibold">{formatCurrency(sub.subscription_cost)}</td>
                          <td className="py-3 pr-4">{formatLabel(sub.billing_cycle)}</td>
                          <td className="py-3 pr-4">{formatDate(sub.next_renewal_date)}</td>
                          <td className="py-3 pr-4">{sub.total_licenses}</td>
                          <td className="py-3 pr-4">{sub.used_licenses}</td>
                          <td className="py-3 pr-4">
                            <div className="flex items-center gap-1.5">
                              <Badge variant={sub.used_licenses === 0 ? "danger" : lowUtil ? "warning" : "success"}>
                                {sub.utilization_percentage}%
                              </Badge>
                              {lowUtil && (
                                <span title="Utilization below 50%">
                                  <AlertCircle className="h-3.5 w-3.5 text-warning" />
                                </span>
                              )}
                            </div>
                          </td>
                          <td className="py-3 pr-4">
                            <StatusBadge status={sub.subscription_status} />
                          </td>
                          <td className="py-3">
                            <Button asChild size="sm" variant="outline">
                              <Link to={`/subscriptions/${sub.id}`}>
                                <Eye className="h-3.5 w-3.5" /> Details
                              </Link>
                            </Button>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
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
