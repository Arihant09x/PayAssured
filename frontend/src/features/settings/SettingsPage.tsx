import { useEffect, useState } from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, Moon, Plus, Sun, UserPlus, Wallet } from "lucide-react";
import { useForm } from "react-hook-form";
import { toast } from "sonner";
import { z } from "zod";
import { CardGridSkeleton, ErrorState } from "@/components/common/DataState";
import { PageHeader } from "@/components/common/PageHeader";
import { StatCard } from "@/components/common/StatCard";
import { StatusBadge } from "@/components/common/StatusBadge";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { useAuth } from "@/hooks/useAuth";
import { useTheme } from "@/hooks/useTheme";
import { extractApiErrorMessage } from "@/lib/errors";
import { formatCurrency, formatDateTime, formatLabel } from "@/lib/formatters";
import { authService } from "@/services/auth.service";
import { settingsService } from "@/services/settings.service";

const orgSchema = z.object({
  organization_name: z.string().min(2),
  currency_code: z.string().min(3).max(10),
  monthly_tech_budget: z.string().refine((v) => Number(v) >= 0, "Must be >= 0"),
  warranty_alert_days: z.coerce.number().int().min(1).max(365),
  renewal_alert_days: z.coerce.number().int().min(1).max(365),
  low_utilization_threshold_pct: z.coerce.number().int().min(1).max(100),
});

const createUserSchema = z.object({
  full_name: z.string().min(2, "Full name is required"),
  email: z.string().email("Enter a valid email"),
  password: z.string().min(8, "Password must be >= 8 characters"),
  role: z.enum(["admin", "manager", "viewer"]),
});

type OrgFormValues = z.infer<typeof orgSchema>;
type CreateUserValues = z.infer<typeof createUserSchema>;

export function SettingsPage() {
  const { user } = useAuth();
  const { theme, setTheme } = useTheme();
  const isAdmin = user?.role === "admin";
  const [userModalOpen, setUserModalOpen] = useState(false);
  const queryClient = useQueryClient();

  const settingsQuery = useQuery({ queryKey: ["organization-settings"], queryFn: settingsService.get });
  const budgetQuery = useQuery({ queryKey: ["budget-status"], queryFn: settingsService.getBudgetStatus });
  const usersQuery = useQuery({
    queryKey: ["admin-users"],
    queryFn: authService.listUsers,
    enabled: isAdmin,
  });

  const orgForm = useForm<OrgFormValues>({ resolver: zodResolver(orgSchema) });
  const userForm = useForm<CreateUserValues>({
    resolver: zodResolver(createUserSchema),
    defaultValues: { role: "manager" },
  });

  useEffect(() => {
    if (settingsQuery.data) {
      orgForm.reset({
        organization_name: settingsQuery.data.organization_name,
        currency_code: settingsQuery.data.currency_code,
        monthly_tech_budget: settingsQuery.data.monthly_tech_budget,
        warranty_alert_days: settingsQuery.data.warranty_alert_days,
        renewal_alert_days: settingsQuery.data.renewal_alert_days,
        low_utilization_threshold_pct: settingsQuery.data.low_utilization_threshold_pct,
      });
    }
  }, [settingsQuery.data, orgForm]);

  const updateSettingsMutation = useMutation({
    mutationFn: settingsService.update,
    onSuccess: () => {
      toast.success("Organization settings & budget updated");
      queryClient.invalidateQueries({ queryKey: ["organization-settings"] });
      queryClient.invalidateQueries({ queryKey: ["budget-status"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-expenses"] });
    },
    onError: (err) => toast.error(extractApiErrorMessage(err, "Failed to update settings")),
  });

  const createUserMutation = useMutation({
    mutationFn: authService.createUser,
    onSuccess: () => {
      toast.success("User account created");
      queryClient.invalidateQueries({ queryKey: ["admin-users"] });
      userForm.reset({ role: "manager" });
      setUserModalOpen(false);
    },
    onError: (err) => toast.error(extractApiErrorMessage(err, "Failed to create user")),
  });

  if (settingsQuery.isLoading || budgetQuery.isLoading) {
    return <CardGridSkeleton count={4} />;
  }

  if (settingsQuery.isError || budgetQuery.isError) {
    return <ErrorState message="Failed to load organization settings." onRetry={() => settingsQuery.refetch()} />;
  }

  const budget = budgetQuery.data!;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Settings & Governance"
        description="Manage your profile, monthly IT budget, organization policies, theme, and user access"
      />

      <Tabs defaultValue="budget">
        <TabsList className="flex-wrap h-auto">
          <TabsTrigger value="budget">Technology Budget</TabsTrigger>
          <TabsTrigger value="organization">Organization</TabsTrigger>
          <TabsTrigger value="profile">User Profile</TabsTrigger>
          <TabsTrigger value="appearance">Theme</TabsTrigger>
          {isAdmin && <TabsTrigger value="users">User Management</TabsTrigger>}
        </TabsList>

        <TabsContent value="budget" className="space-y-6">
          {budget.is_over_budget && (
            <div className="flex items-start gap-2.5 rounded-xl border border-rose-500/40 bg-rose-500/10 p-4 text-sm text-rose-300">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
              <span>
                <strong>Over-Budget Warning:</strong> Monthly recurring subscription expenses (
                {formatCurrency(budget.monthly_recurring_expenses, budget.currency_code)}) exceed the configured{" "}
                {formatCurrency(budget.monthly_budget, budget.currency_code)} budget.
              </span>
            </div>
          )}

          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <StatCard
              title="Monthly Tech Budget"
              value={formatCurrency(budget.monthly_budget, budget.currency_code)}
              icon={Wallet}
            />
            <StatCard
              title="Monthly Recurring Expense"
              value={formatCurrency(budget.monthly_recurring_expenses, budget.currency_code)}
              icon={Wallet}
              tone={budget.is_over_budget ? "danger" : "primary"}
            />
            <StatCard
              title="Remaining Budget"
              value={formatCurrency(budget.remaining_budget, budget.currency_code)}
              icon={Wallet}
              tone={Number(budget.remaining_budget) < 0 ? "danger" : "success"}
            />
            <StatCard
              title="Budget Utilization"
              value={`${budget.budget_utilization_percentage}%`}
              subtitle={budget.is_over_budget ? "Over budget" : "Within budget"}
              icon={Wallet}
              tone={budget.is_over_budget ? "danger" : "success"}
            />
          </div>

          <Card className="max-w-xl">
            <CardHeader>
              <CardTitle className="text-base">Configure Monthly Technology Budget</CardTitle>
              <CardDescription>
                {isAdmin
                  ? "Adjusting the monthly budget immediately recalculates dashboard utilization."
                  : "Administrator privileges are required to modify the monthly budget."}
              </CardDescription>
            </CardHeader>
            <CardContent>
              <form
                onSubmit={orgForm.handleSubmit((v) =>
                  updateSettingsMutation.mutate({ monthly_tech_budget: v.monthly_tech_budget }),
                )}
                className="flex flex-col gap-3 sm:flex-row sm:items-end"
              >
                <div className="flex-1 space-y-1">
                  <Label htmlFor="budget-input">Monthly Tech Budget ({budget.currency_code})</Label>
                  <Input
                    id="budget-input"
                    type="number"
                    step="0.01"
                    disabled={!isAdmin}
                    {...orgForm.register("monthly_tech_budget")}
                  />
                </div>
                {isAdmin && (
                  <Button type="submit" disabled={updateSettingsMutation.isPending}>
                    {updateSettingsMutation.isPending ? "Updating..." : "Update Budget"}
                  </Button>
                )}
              </form>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="organization">
          <Card className="max-w-2xl">
            <CardHeader>
              <CardTitle className="text-base">Organization & Alert Thresholds</CardTitle>
              <CardDescription>Controls currency formatting and automated alert windows</CardDescription>
            </CardHeader>
            <CardContent>
              <form
                onSubmit={orgForm.handleSubmit((v) => updateSettingsMutation.mutate(v))}
                className="grid gap-4 sm:grid-cols-2"
              >
                <div className="space-y-1 sm:col-span-2">
                  <Label>Organization Name</Label>
                  <Input disabled={!isAdmin} {...orgForm.register("organization_name")} />
                </div>
                <div className="space-y-1">
                  <Label>Currency Code</Label>
                  <Input disabled={!isAdmin} {...orgForm.register("currency_code")} />
                </div>
                <div className="space-y-1">
                  <Label>Low Utilization Threshold (%)</Label>
                  <Input type="number" disabled={!isAdmin} {...orgForm.register("low_utilization_threshold_pct")} />
                </div>
                <div className="space-y-1">
                  <Label>Warranty Alert Window (Days)</Label>
                  <Input type="number" disabled={!isAdmin} {...orgForm.register("warranty_alert_days")} />
                </div>
                <div className="space-y-1">
                  <Label>Renewal Alert Window (Days)</Label>
                  <Input type="number" disabled={!isAdmin} {...orgForm.register("renewal_alert_days")} />
                </div>
                {isAdmin && (
                  <div className="sm:col-span-2">
                    <Button type="submit" disabled={updateSettingsMutation.isPending}>
                      {updateSettingsMutation.isPending ? "Saving..." : "Save Organization Policy"}
                    </Button>
                  </div>
                )}
              </form>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="profile">
          <Card className="max-w-lg">
            <CardHeader>
              <CardTitle className="text-base">Current User Profile</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3 text-sm">
              <div className="flex justify-between">
                <span className="text-muted-foreground">Full Name</span>
                <span className="font-semibold">{user?.full_name}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">Email</span>
                <span>{user?.email}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">Role</span>
                <Badge>{user ? formatLabel(user.role) : "—"}</Badge>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">Last Sign-in</span>
                <span>{formatDateTime(user?.last_login_at)}</span>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="appearance">
          <Card className="max-w-lg">
            <CardHeader>
              <CardTitle className="text-base">Theme Preferences</CardTitle>
              <CardDescription>Choose between enterprise dark slate and high-contrast light mode</CardDescription>
            </CardHeader>
            <CardContent className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                {theme === "dark" ? <Moon className="h-5 w-5 text-primary" /> : <Sun className="h-5 w-5 text-warning" />}
                <div>
                  <p className="text-sm font-medium">{theme === "dark" ? "Dark Mode" : "Light Mode"}</p>
                  <p className="text-xs text-muted-foreground">Applies immediately across charts, tables, and sidebars</p>
                </div>
              </div>
              <Switch
                checked={theme === "dark"}
                onCheckedChange={(checked) => setTheme(checked ? "dark" : "light")}
                aria-label="Dark mode switch"
              />
            </CardContent>
          </Card>
        </TabsContent>

        {isAdmin && (
          <TabsContent value="users">
            <Card>
              <CardHeader className="flex flex-row items-center justify-between">
                <div>
                  <CardTitle className="text-base">Platform User Accounts</CardTitle>
                  <CardDescription>Manage Admin, Manager, and Viewer credentials</CardDescription>
                </div>
                <Dialog open={userModalOpen} onOpenChange={setUserModalOpen}>
                  <DialogTrigger asChild>
                    <Button size="sm">
                      <Plus className="h-4 w-4" /> Create User
                    </Button>
                  </DialogTrigger>
                  <DialogContent>
                    <DialogHeader>
                      <DialogTitle className="flex items-center gap-2">
                        <UserPlus className="h-4 w-4 text-primary" /> Provision User Account
                      </DialogTitle>
                    </DialogHeader>
                    <form
                      onSubmit={userForm.handleSubmit((v) => createUserMutation.mutate(v))}
                      className="space-y-3.5"
                    >
                      <div className="space-y-1">
                        <Label>Full Name</Label>
                        <Input placeholder="IT Manager" {...userForm.register("full_name")} />
                      </div>
                      <div className="space-y-1">
                        <Label>Email</Label>
                        <Input type="email" placeholder="manager@payassured.example" {...userForm.register("email")} />
                      </div>
                      <div className="space-y-1">
                        <Label>Password (Argon2id hashed)</Label>
                        <Input type="password" {...userForm.register("password")} />
                      </div>
                      <div className="space-y-1">
                        <Label>Role</Label>
                        <select className="h-9 w-full rounded-md border bg-background px-3 text-sm" {...userForm.register("role")}>
                          <option value="admin">Admin</option>
                          <option value="manager">Manager</option>
                          <option value="viewer">Viewer</option>
                        </select>
                      </div>
                      <Button type="submit" className="w-full" disabled={createUserMutation.isPending}>
                        {createUserMutation.isPending ? "Creating..." : "Create User"}
                      </Button>
                    </form>
                  </DialogContent>
                </Dialog>
              </CardHeader>
              <CardContent className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="border-b text-xs uppercase text-muted-foreground">
                    <tr>
                      <th className="py-2.5 pr-4">Name</th>
                      <th className="py-2.5 pr-4">Email</th>
                      <th className="py-2.5 pr-4">Role</th>
                      <th className="py-2.5 pr-4">Status</th>
                      <th className="py-2.5">Last Login</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y">
                    {(usersQuery.data ?? []).map((u) => (
                      <tr key={u.id}>
                        <td className="py-2.5 pr-4 font-medium">{u.full_name}</td>
                        <td className="py-2.5 pr-4 text-muted-foreground">{u.email}</td>
                        <td className="py-2.5 pr-4">
                          <Badge>{formatLabel(u.role)}</Badge>
                        </td>
                        <td className="py-2.5 pr-4">
                          <StatusBadge status={u.is_active ? "active" : "offboarded"} />
                        </td>
                        <td className="py-2.5 text-xs text-muted-foreground">{formatDateTime(u.last_login_at)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </CardContent>
            </Card>
          </TabsContent>
        )}
      </Tabs>
    </div>
  );
}
