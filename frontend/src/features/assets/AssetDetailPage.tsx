import { useEffect, useState } from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ArrowLeft,
  Download,
  Laptop,
  Pencil,
  QrCode,
  Search,
  UserMinus,
  UserPlus,
  Wrench,
} from "lucide-react";
import { useForm } from "react-hook-form";
import { Link, useParams } from "react-router-dom";
import { toast } from "sonner";
import { z } from "zod";
import { ConfirmDialog } from "@/components/common/ConfirmDialog";
import { EmptyState, ErrorState, TableSkeleton } from "@/components/common/DataState";
import { PageHeader } from "@/components/common/PageHeader";
import { StatusBadge } from "@/components/common/StatusBadge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useAuth } from "@/hooks/useAuth";
import { extractApiErrorMessage } from "@/lib/errors";
import { saveDownload } from "@/lib/download";
import { formatCurrency, formatDate, formatDateTime, formatLabel } from "@/lib/formatters";
import { assetService } from "@/services/asset.service";
import { employeeService } from "@/services/employee.service";
import type { AssetStatus } from "@/types";

const editAssetSchema = z.object({
  asset_name: z.string().min(2),
  asset_category: z.enum([
    "laptop",
    "desktop",
    "mobile_phone",
    "monitor",
    "networking_equipment",
    "accessories",
    "other",
  ]),
  brand: z.string().min(1),
  model: z.string().min(1),
  purchase_date: z.string().min(1),
  purchase_price: z.string().refine((v) => Number(v) > 0, "Must be > 0"),
  warranty_expiry_date: z.string().optional(),
  notes: z.string().optional(),
});

type EditAssetValues = z.infer<typeof editAssetSchema>;

export function AssetDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { user } = useAuth();
  const isAdmin = user?.role === "admin";
  const canManageCustody = user?.role === "admin" || user?.role === "manager";
  const queryClient = useQueryClient();

  const [editOpen, setEditOpen] = useState(false);
  const [assignOpen, setAssignOpen] = useState(false);
  const [unassignConfirmOpen, setUnassignConfirmOpen] = useState(false);
  const [statusTarget, setStatusTarget] = useState<AssetStatus | null>(null);
  const [empSearch, setEmpSearch] = useState("");
  const [selectedEmpId, setSelectedEmpId] = useState("");
  const [assignNotes, setAssignNotes] = useState("");
  const [qrUrl, setQrUrl] = useState<string | null>(null);
  const [publicUrl, setPublicUrl] = useState<string | null>(null);

  const assetQuery = useQuery({
    queryKey: ["asset", id],
    queryFn: () => assetService.getById(id!),
    enabled: Boolean(id),
  });

  const historyQuery = useQuery({
    queryKey: ["asset-history", id],
    queryFn: () => assetService.getHistory(id!),
    enabled: Boolean(id),
  });

  const employeesQuery = useQuery({
    queryKey: ["employees-assign-dialog"],
    queryFn: () => employeeService.list({ page_size: 100 }),
    enabled: assignOpen,
  });

  const editForm = useForm<EditAssetValues>({
    resolver: zodResolver(editAssetSchema),
  });

  useEffect(() => {
    if (assetQuery.data) {
      editForm.reset({
        asset_name: assetQuery.data.asset_name,
        asset_category: assetQuery.data.asset_category,
        brand: assetQuery.data.brand,
        model: assetQuery.data.model,
        purchase_date: assetQuery.data.purchase_date,
        purchase_price: assetQuery.data.purchase_price,
        warranty_expiry_date: assetQuery.data.warranty_expiry_date ?? "",
        notes: assetQuery.data.notes ?? "",
      });
    }
  }, [assetQuery.data, editForm]);

  useEffect(() => {
    return () => {
      if (qrUrl) URL.revokeObjectURL(qrUrl);
    };
  }, [qrUrl]);

  const invalidateAssetData = () => {
    queryClient.invalidateQueries({ queryKey: ["asset", id] });
    queryClient.invalidateQueries({ queryKey: ["asset-history", id] });
    queryClient.invalidateQueries({ queryKey: ["assets"] });
    queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
  };

  const editMutation = useMutation({
    mutationFn: (values: EditAssetValues) =>
      assetService.update(id!, {
        ...values,
        warranty_expiry_date: values.warranty_expiry_date || null,
        notes: values.notes || null,
      }),
    onSuccess: () => {
      toast.success("Asset updated");
      invalidateAssetData();
      setEditOpen(false);
    },
    onError: (err) => toast.error(extractApiErrorMessage(err, "Update failed")),
  });

  const assignMutation = useMutation({
    mutationFn: () => assetService.assign(id!, selectedEmpId, assignNotes),
    onSuccess: () => {
      toast.success("Asset assigned to employee");
      invalidateAssetData();
      setAssignOpen(false);
      setSelectedEmpId("");
      setAssignNotes("");
    },
    onError: (err) => toast.error(extractApiErrorMessage(err, "Assignment failed")),
  });

  const unassignMutation = useMutation({
    mutationFn: () => assetService.unassign(id!, "available", "Returned to IT stockroom"),
    onSuccess: () => {
      toast.success("Asset unassigned and returned to stock");
      invalidateAssetData();
      setUnassignConfirmOpen(false);
    },
    onError: (err) => toast.error(extractApiErrorMessage(err, "Unassignment failed")),
  });

  const statusMutation = useMutation({
    mutationFn: (newStatus: AssetStatus) => assetService.update(id!, { asset_status: newStatus }),
    onSuccess: () => {
      toast.success("Asset status updated");
      invalidateAssetData();
      setStatusTarget(null);
    },
    onError: (err) => toast.error(extractApiErrorMessage(err, "Status change failed")),
  });

  const handleLoadQr = async () => {
    if (assetQuery.data?.public_access_enabled && !window.confirm("Regenerating the public QR token will invalidate previously printed QR codes. Continue?")) return;
    try {
      const result = await assetService.enablePublicAccess(id!);
      setPublicUrl(result.public_url);
      setQrUrl(`data:image/png;base64,${result.qr_png_base64}`);
      invalidateAssetData();
      toast.success("Public QR access enabled");
    } catch (err) {
      toast.error(extractApiErrorMessage(err, "Failed to generate QR code"));
    }
  };

  const disablePublicQr = async () => {
    if (!window.confirm("Disable public access? Existing QR links will stop working.")) return;
    try {
      await assetService.disablePublicAccess(id!);
      setPublicUrl(null);
      setQrUrl(null);
      invalidateAssetData();
      toast.success("Public QR access disabled");
    } catch (err) {
      toast.error(extractApiErrorMessage(err, "Failed to disable public access"));
    }
  };

  if (assetQuery.isLoading) return <TableSkeleton rows={6} />;
  if (assetQuery.isError || !assetQuery.data) {
    return <ErrorState message="Asset could not be found." onRetry={() => assetQuery.refetch()} />;
  }

  const asset = assetQuery.data;
  const filteredEmployees = (employeesQuery.data?.items ?? []).filter((emp) => {
    const q = empSearch.trim().toLowerCase();
    if (!q) return true;
    return (
      emp.employee_name.toLowerCase().includes(q) ||
      emp.employee_id.toLowerCase().includes(q) ||
      emp.department.toLowerCase().includes(q)
    );
  });

  return (
    <div className="space-y-6">
      <div>
        <Button asChild variant="ghost" size="sm">
          <Link to="/assets">
            <ArrowLeft className="h-4 w-4" /> Back to IT Assets
          </Link>
        </Button>
      </div>

      <PageHeader
        title={`${asset.asset_code} — ${asset.asset_name}`}
        description={`${asset.brand} ${asset.model} · Serial ${asset.serial_number}`}
        actions={
          <div className="flex flex-wrap items-center gap-2">
            {canManageCustody && asset.asset_status === "available" && (
              <Button onClick={() => setAssignOpen(true)}>
                <UserPlus className="h-4 w-4" /> Assign Asset
              </Button>
            )}
            {canManageCustody && asset.asset_status === "assigned" && (
              <Button variant="outline" onClick={() => setUnassignConfirmOpen(true)}>
                <UserMinus className="h-4 w-4" /> Unassign Asset
              </Button>
            )}
            {isAdmin && (
              <>
                <Button variant="outline" onClick={() => setEditOpen(true)}>
                  <Pencil className="h-4 w-4" /> Edit
                </Button>
                {asset.asset_status === "available" && (
                  <Button variant="outline" onClick={() => setStatusTarget("under_maintenance")}>
                    <Wrench className="h-4 w-4" /> Send to Maintenance
                  </Button>
                )}
                {asset.asset_status === "under_maintenance" && (
                  <Button variant="outline" onClick={() => setStatusTarget("available")}>
                    Mark Available
                  </Button>
                )}
                {asset.asset_status !== "assigned" && asset.asset_status !== "retired" && (
                  <Button variant="destructive" onClick={() => setStatusTarget("retired")}>
                    Retire Asset
                  </Button>
                )}
              </>
            )}
              <Button variant="outline" onClick={handleLoadQr}>
              <QrCode className="h-4 w-4" /> Generate Public QR
            </Button>
          </div>
        }
      />

      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <Laptop className="h-4 w-4 text-primary" /> Hardware Specification & Custody
            </CardTitle>
          </CardHeader>
          <CardContent className="grid gap-4 text-sm sm:grid-cols-2">
            <div>
              <p className="text-xs text-muted-foreground">Status</p>
              <div className="mt-1">
                <StatusBadge status={asset.asset_status} />
              </div>
            </div>
            <div>
              <p className="text-xs text-muted-foreground">Category</p>
              <p className="mt-1 font-medium">{formatLabel(asset.asset_category)}</p>
            </div>
            <div>
              <p className="text-xs text-muted-foreground">Purchase Price</p>
              <p className="mt-1 font-semibold">{formatCurrency(asset.purchase_price)}</p>
            </div>
            <div>
              <p className="text-xs text-muted-foreground">Purchase Date</p>
              <p className="mt-1">{formatDate(asset.purchase_date)}</p>
            </div>
            <div>
              <p className="text-xs text-muted-foreground">Warranty Expiry</p>
              <p className="mt-1">{formatDate(asset.warranty_expiry_date)}</p>
            </div>
            <div>
              <p className="text-xs text-muted-foreground">Assigned Employee</p>
              <p className="mt-1">
                {asset.assigned_employee ? (
                  <Link
                    to={`/employees/${asset.assigned_employee.id}`}
                    className="font-semibold text-primary hover:underline"
                  >
                    {asset.assigned_employee.employee_name} ({asset.assigned_employee.department})
                  </Link>
                ) : (
                  <span className="text-muted-foreground">Unassigned</span>
                )}
              </p>
            </div>
            {asset.notes && (
              <div className="sm:col-span-2">
                <p className="text-xs text-muted-foreground">Notes</p>
                <p className="mt-1 text-muted-foreground">{asset.notes}</p>
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <QrCode className="h-4 w-4 text-primary" /> Asset Label QR
            </CardTitle>
            <CardDescription>{asset.public_access_enabled ? "Public access is enabled. Regenerating the token invalidates old labels." : "Public link shows limited asset details. Token is stored as a hash."}</CardDescription>
          </CardHeader>
          <CardContent className="flex flex-col items-center gap-3">
            {qrUrl ? (
              <img src={qrUrl} alt={`QR code for ${asset.asset_code}`} className="h-40 w-40 rounded-lg border bg-white p-2" />
            ) : (
              <Button variant="outline" onClick={handleLoadQr}>
                {asset.public_access_enabled ? "Regenerate Public QR" : "Enable Public Access & Generate"}
              </Button>
            )}
            {qrUrl && <>
              <Button size="sm" variant="secondary" onClick={() => { const encoded = qrUrl.split(",")[1] ?? ""; const bytes = Uint8Array.from(atob(encoded), (char) => char.charCodeAt(0)); saveDownload(new Blob([bytes], { type: "image/png" }), `${asset.asset_code}-public-qr.png`); }}><Download className="h-3.5 w-3.5" /> Download PNG</Button>
              {publicUrl && <><Button size="sm" variant="outline" onClick={() => navigator.clipboard.writeText(publicUrl).then(() => toast.success("Public URL copied"))}>Copy public URL</Button><a className="text-xs text-primary underline" href={publicUrl} target="_blank" rel="noreferrer">Open public asset page</a></>}
              <Button size="sm" variant="destructive" onClick={disablePublicQr}>Disable public access</Button>
            </>}
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Assignment History</CardTitle>
          <CardDescription>Immutable audit trail of employee assignments and returns</CardDescription>
        </CardHeader>
        <CardContent>
          {historyQuery.isLoading ? (
            <TableSkeleton rows={3} />
          ) : (historyQuery.data?.length ?? 0) === 0 ? (
            <EmptyState title="No assignment history" description="This asset has not been assigned yet." />
          ) : (
            <div className="space-y-3">
              {historyQuery.data?.map((row) => (
                <div key={row.id} className="flex flex-col justify-between gap-2 rounded-lg border p-3 sm:flex-row sm:items-center">
                  <div>
                    <p className="text-sm font-semibold">
                      {row.employee_name} ({row.employee_code})
                    </p>
                    <p className="text-xs text-muted-foreground">
                      Assigned: {formatDateTime(row.assigned_at)}
                      {row.unassigned_at ? ` · Returned: ${formatDateTime(row.unassigned_at)}` : " · Active custody"}
                      {row.performed_by_name ? ` · By ${row.performed_by_name}` : ""}
                    </p>
                    {row.notes && <p className="mt-1 text-xs text-muted-foreground">{row.notes}</p>}
                  </div>
                  <StatusBadge status={row.unassigned_at ? "available" : "assigned"} />
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Assign Asset Dialog */}
      <Dialog open={assignOpen} onOpenChange={setAssignOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Assign {asset.asset_code}</DialogTitle>
            <DialogDescription>
              Only active employees can receive assets. Inactive employees are disabled.
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4">
            <div className="relative">
              <Search className="absolute left-3 top-2.5 h-4 w-4 text-muted-foreground" />
              <Input
                className="pl-9"
                placeholder="Search employee by name, ID, or department..."
                value={empSearch}
                onChange={(e) => setEmpSearch(e.target.value)}
              />
            </div>

            <div className="max-h-56 space-y-1.5 overflow-y-auto rounded-lg border p-2">
              {filteredEmployees.map((emp) => {
                const inactive = emp.employment_status !== "active";
                const selected = selectedEmpId === emp.id;
                return (
                  <button
                    key={emp.id}
                    type="button"
                    disabled={inactive}
                    onClick={() => setSelectedEmpId(emp.id)}
                    className={`flex w-full items-center justify-between rounded-md border px-3 py-2 text-left text-sm transition-colors ${
                      inactive
                        ? "cursor-not-allowed opacity-45"
                        : selected
                          ? "border-primary bg-primary/15"
                          : "border-transparent hover:bg-muted"
                    }`}
                  >
                    <div>
                      <p className="font-medium">
                        {emp.employee_name} <span className="font-mono text-xs text-muted-foreground">({emp.employee_id})</span>
                      </p>
                      <p className="text-xs text-muted-foreground">{emp.department}</p>
                    </div>
                    <StatusBadge status={emp.employment_status} />
                  </button>
                );
              })}
            </div>

            <div className="space-y-1">
              <Label>Assignment Notes (Optional)</Label>
              <Input
                placeholder="e.g., Remote workstation kit"
                value={assignNotes}
                onChange={(e) => setAssignNotes(e.target.value)}
              />
            </div>

            <Button
              className="w-full"
              disabled={!selectedEmpId || assignMutation.isPending}
              onClick={() => assignMutation.mutate()}
            >
              {assignMutation.isPending ? "Assigning..." : "Confirm Assignment"}
            </Button>
          </div>
        </DialogContent>
      </Dialog>

      {/* Edit Asset Dialog */}
      <Dialog open={editOpen} onOpenChange={setEditOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Edit {asset.asset_code}</DialogTitle>
          </DialogHeader>
          <form onSubmit={editForm.handleSubmit((v) => editMutation.mutate(v))} className="grid gap-3 sm:grid-cols-2">
            <div className="space-y-1 sm:col-span-2">
              <Label>Asset Name</Label>
              <Input {...editForm.register("asset_name")} />
            </div>
            <div className="space-y-1">
              <Label>Brand</Label>
              <Input {...editForm.register("brand")} />
            </div>
            <div className="space-y-1">
              <Label>Model</Label>
              <Input {...editForm.register("model")} />
            </div>
            <div className="space-y-1">
              <Label>Purchase Price</Label>
              <Input type="number" step="0.01" {...editForm.register("purchase_price")} />
            </div>
            <div className="space-y-1">
              <Label>Warranty Expiry</Label>
              <Input type="date" {...editForm.register("warranty_expiry_date")} />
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
        open={unassignConfirmOpen}
        onOpenChange={setUnassignConfirmOpen}
        title={`Unassign ${asset.asset_code}?`}
        description="This will close the open assignment history record and return the asset to Available stock."
        confirmLabel="Unassign Asset"
        isPending={unassignMutation.isPending}
        onConfirm={() => unassignMutation.mutate()}
      />

      <ConfirmDialog
        open={Boolean(statusTarget)}
        onOpenChange={(open) => !open && setStatusTarget(null)}
        title={`Change status to ${statusTarget ? formatLabel(statusTarget) : ""}?`}
        description="Confirm updating the hardware lifecycle status."
        variant={statusTarget === "retired" ? "destructive" : "default"}
        confirmLabel="Confirm Status Change"
        isPending={statusMutation.isPending}
        onConfirm={() => statusTarget && statusMutation.mutate(statusTarget)}
      />
    </div>
  );
}
