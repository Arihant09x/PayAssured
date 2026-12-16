import { useEffect, useState } from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQueries, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, Laptop, Mail, Pencil, Users } from "lucide-react";
import { useForm } from "react-hook-form";
import { Link, useParams } from "react-router-dom";
import { toast } from "sonner";
import { z } from "zod";
import { EmptyState, ErrorState, TableSkeleton } from "@/components/common/DataState";
import { PageHeader } from "@/components/common/PageHeader";
import { StatusBadge } from "@/components/common/StatusBadge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useAuth } from "@/hooks/useAuth";
import { extractApiErrorMessage } from "@/lib/errors";
import { formatCurrency, formatDate, formatDateTime, formatLabel } from "@/lib/formatters";
import { assetService } from "@/services/asset.service";
import { employeeService } from "@/services/employee.service";

const editSchema = z.object({
  employee_name: z.string().min(2),
  email: z.string().email(),
  department: z.string().min(2),
  employment_status: z.enum(["active", "on_leave", "offboarded"]),
});

type EditValues = z.infer<typeof editSchema>;

export function EmployeeDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { user } = useAuth();
  const isAdmin = user?.role === "admin";
  const [editOpen, setEditOpen] = useState(false);
  const queryClient = useQueryClient();

  const employeeQuery = useQuery({
    queryKey: ["employee", id],
    queryFn: () => employeeService.getById(id!),
    enabled: Boolean(id),
  });

  const assetsQuery = useQuery({
    queryKey: ["employee-assets", id],
    queryFn: () => employeeService.getAssignedAssets(id!),
    enabled: Boolean(id),
  });

  const assignedAssets = assetsQuery.data ?? [];
  const historyQueries = useQueries({
    queries: assignedAssets.map((asset) => ({
      queryKey: ["asset-history", asset.id],
      queryFn: () => assetService.getHistory(asset.id),
      enabled: Boolean(asset.id),
    })),
  });

  const employeeHistory = historyQueries
    .flatMap((q, idx) =>
      (q.data ?? [])
        .filter((item) => item.employee_id === id)
        .map((item) => ({ ...item, asset: assignedAssets[idx] })),
    )
    .sort((a, b) => new Date(b.assigned_at).getTime() - new Date(a.assigned_at).getTime());

  const { register, handleSubmit, reset } = useForm<EditValues>({
    resolver: zodResolver(editSchema),
  });

  useEffect(() => {
    if (employeeQuery.data) {
      reset({
        employee_name: employeeQuery.data.employee_name,
        email: employeeQuery.data.email,
        department: employeeQuery.data.department,
        employment_status: employeeQuery.data.employment_status,
      });
    }
  }, [employeeQuery.data, reset]);

  const updateMutation = useMutation({
    mutationFn: (values: EditValues) => employeeService.update(id!, values),
    onSuccess: () => {
      toast.success("Employee details updated");
      queryClient.invalidateQueries({ queryKey: ["employee", id] });
      queryClient.invalidateQueries({ queryKey: ["employees"] });
      setEditOpen(false);
    },
    onError: (err) => toast.error(extractApiErrorMessage(err, "Failed to update employee")),
  });

  if (employeeQuery.isLoading) {
    return <TableSkeleton rows={6} />;
  }

  if (employeeQuery.isError || !employeeQuery.data) {
    return <ErrorState message="Employee not found or could not be loaded." onRetry={() => employeeQuery.refetch()} />;
  }

  const emp = employeeQuery.data;

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-2">
        <Button asChild variant="ghost" size="sm">
          <Link to="/employees">
            <ArrowLeft className="h-4 w-4" /> Back to Employees
          </Link>
        </Button>
      </div>

      <PageHeader
        title={emp.employee_name}
        description={`${emp.employee_id} · ${emp.department}`}
        actions={
          isAdmin && (
            <Button variant="outline" onClick={() => setEditOpen(true)}>
              <Pencil className="h-4 w-4" /> Edit Details
            </Button>
          )
        }
      />

      <div className="grid gap-6 lg:grid-cols-3">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <Users className="h-4 w-4 text-primary" /> Employee Profile
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-sm">
            <div className="flex justify-between">
              <span className="text-muted-foreground">Employee ID</span>
              <span className="font-mono font-semibold">{emp.employee_id}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-muted-foreground">Status</span>
              <StatusBadge status={emp.employment_status} />
            </div>
            <div className="flex justify-between">
              <span className="text-muted-foreground">Department</span>
              <span className="font-medium">{emp.department}</span>
            </div>
            <div className="flex items-center justify-between gap-2">
              <span className="text-muted-foreground">Email</span>
              <span className="flex items-center gap-1 truncate text-xs">
                <Mail className="h-3.5 w-3.5 text-muted-foreground" /> {emp.email}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-muted-foreground">Assigned Assets</span>
              <span className="font-semibold">{emp.assigned_asset_count}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-muted-foreground">Added On</span>
              <span>{formatDate(emp.created_at)}</span>
            </div>
          </CardContent>
        </Card>

        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <Laptop className="h-4 w-4 text-primary" /> Assigned Hardware Assets
            </CardTitle>
            <CardDescription>Active hardware currently in this employee&apos;s custody</CardDescription>
          </CardHeader>
          <CardContent>
            {assetsQuery.isLoading ? (
              <TableSkeleton rows={3} />
            ) : assignedAssets.length === 0 ? (
              <EmptyState title="No assigned assets" description="This employee currently holds no IT equipment." />
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="border-b text-xs uppercase text-muted-foreground">
                    <tr>
                      <th className="py-2.5 pr-4">Asset ID</th>
                      <th className="py-2.5 pr-4">Asset</th>
                      <th className="py-2.5 pr-4">Category</th>
                      <th className="py-2.5 pr-4">Price</th>
                      <th className="py-2.5">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y">
                    {assignedAssets.map((asset) => (
                      <tr key={asset.id} className="hover:bg-muted/40">
                        <td className="py-2.5 pr-4 font-mono text-xs font-semibold text-primary">
                          <Link to={`/assets/${asset.id}`} className="hover:underline">
                            {asset.asset_code}
                          </Link>
                        </td>
                        <td className="py-2.5 pr-4">
                          <p className="font-medium">{asset.asset_name}</p>
                          <p className="text-xs text-muted-foreground">
                            {asset.brand} {asset.model}
                          </p>
                        </td>
                        <td className="py-2.5 pr-4">{formatLabel(asset.asset_category)}</td>
                        <td className="py-2.5 pr-4">{formatCurrency(asset.purchase_price)}</td>
                        <td className="py-2.5">
                          <StatusBadge status={asset.asset_status} />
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

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Assignment History</CardTitle>
          <CardDescription>Custody timeline for hardware assigned to {emp.employee_name}</CardDescription>
        </CardHeader>
        <CardContent>
          {employeeHistory.length === 0 ? (
            <EmptyState title="No custody records" description="No assignment timeline entries found." />
          ) : (
            <div className="space-y-3">
              {employeeHistory.map((row) => (
                <div key={row.id} className="flex flex-col justify-between gap-2 rounded-lg border p-3 sm:flex-row sm:items-center">
                  <div>
                    <Link to={`/assets/${row.asset_id}`} className="text-sm font-semibold text-primary hover:underline">
                      {row.asset?.asset_code} — {row.asset?.asset_name}
                    </Link>
                    <p className="text-xs text-muted-foreground">
                      Assigned {formatDateTime(row.assigned_at)}
                      {row.performed_by_name ? ` by ${row.performed_by_name}` : ""}
                    </p>
                    {row.notes && <p className="mt-1 text-xs text-muted-foreground">{row.notes}</p>}
                  </div>
                  <StatusBadge status={row.unassigned_at ? "retired" : "assigned"} />
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      <Dialog open={editOpen} onOpenChange={setEditOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Edit {emp.employee_name}</DialogTitle>
          </DialogHeader>
          <form onSubmit={handleSubmit((v) => updateMutation.mutate(v))} className="space-y-3.5">
            <div className="space-y-1">
              <Label>Full Name</Label>
              <Input {...register("employee_name")} />
            </div>
            <div className="space-y-1">
              <Label>Email</Label>
              <Input type="email" {...register("email")} />
            </div>
            <div className="space-y-1">
              <Label>Department</Label>
              <Input {...register("department")} />
            </div>
            <div className="space-y-1">
              <Label>Employment Status</Label>
              <select className="h-9 w-full rounded-md border bg-background px-3 text-sm" {...register("employment_status")}>
                <option value="active">Active</option>
                <option value="on_leave">On Leave</option>
                <option value="offboarded">Offboarded</option>
              </select>
            </div>
            <Button type="submit" className="w-full" disabled={updateMutation.isPending}>
              {updateMutation.isPending ? "Saving..." : "Save Changes"}
            </Button>
          </form>
        </DialogContent>
      </Dialog>
    </div>
  );
}
