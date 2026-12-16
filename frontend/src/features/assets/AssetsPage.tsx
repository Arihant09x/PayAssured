import { useEffect, useState } from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Eye, Plus, RotateCcw, Search } from "lucide-react";
import { useForm } from "react-hook-form";
import { Link, useSearchParams } from "react-router-dom";
import { toast } from "sonner";
import { z } from "zod";
import { EmptyState, ErrorState, TableSkeleton } from "@/components/common/DataState";
import { PageHeader } from "@/components/common/PageHeader";
import { PaginationBar } from "@/components/common/PaginationBar";
import { SortHeaderButton } from "@/components/common/SortHeaderButton";
import { StatusBadge } from "@/components/common/StatusBadge";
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
import { assetService } from "@/services/asset.service";
import { employeeService } from "@/services/employee.service";
import type { AssetCategory, AssetStatus } from "@/types";

const createAssetSchema = z
  .object({
    asset_name: z.string().min(2, "Asset name is required"),
    asset_code: z.string().min(2, "Asset ID is required"),
    asset_category: z.enum([
      "laptop",
      "desktop",
      "mobile_phone",
      "monitor",
      "networking_equipment",
      "accessories",
      "other",
    ]),
    brand: z.string().min(1, "Brand is required"),
    model: z.string().min(1, "Model is required"),
    serial_number: z.string().min(2, "Serial number is required"),
    purchase_date: z.string().min(1, "Purchase date is required"),
    purchase_price: z.string().refine((v) => Number(v) > 0, "Purchase price must be greater than 0"),
    warranty_expiry_date: z.string().optional(),
    notes: z.string().optional(),
  })
  .refine(
    (data) => !data.warranty_expiry_date || data.warranty_expiry_date >= data.purchase_date,
    {
      message: "Warranty expiry date cannot precede purchase date",
      path: ["warranty_expiry_date"],
    },
  );

type CreateAssetValues = z.infer<typeof createAssetSchema>;

const CATEGORY_OPTIONS: Array<{ value: AssetCategory; label: string }> = [
  { value: "laptop", label: "Laptop" },
  { value: "desktop", label: "Desktop" },
  { value: "mobile_phone", label: "Mobile Phone" },
  { value: "monitor", label: "Monitor" },
  { value: "networking_equipment", label: "Networking Equipment" },
  { value: "accessories", label: "Accessories" },
  { value: "other", label: "Other" },
];

export function AssetsPage() {
  const { user } = useAuth();
  const isAdmin = user?.role === "admin";
  const [searchParams] = useSearchParams();
  const [search, setSearch] = useState(() => searchParams.get("search") ?? "");
  const [categoryFilter, setCategoryFilter] = useState<AssetCategory | "">("");
  const [statusFilter, setStatusFilter] = useState<AssetStatus | "">("");
  const [employeeFilter, setEmployeeFilter] = useState("");
  const [sortBy, setSortBy] = useState<"purchase_price" | "purchase_date" | "asset_code" | "created_at">("created_at");
  const [sortOrder, setSortOrder] = useState<"asc" | "desc">("desc");
  const [page, setPage] = useState(1);
  const [createOpen, setCreateOpen] = useState(false);

  const debouncedSearch = useDebounce(search, 300);
  const queryClient = useQueryClient();

  useEffect(() => {
    const q = searchParams.get("search");
    if (q !== null) setSearch(q);
  }, [searchParams]);

  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ["assets", debouncedSearch, categoryFilter, statusFilter, employeeFilter, sortBy, sortOrder, page],
    queryFn: () =>
      assetService.list({
        search: debouncedSearch || undefined,
        category: categoryFilter,
        status: statusFilter,
        assigned_employee_id: employeeFilter || undefined,
        sort_by: sortBy,
        sort_order: sortOrder,
        page,
        page_size: 10,
      }),
  });

  const employeesQuery = useQuery({
    queryKey: ["employees-filter-options"],
    queryFn: () => employeeService.list({ page_size: 100 }),
  });

  const form = useForm<CreateAssetValues>({
    resolver: zodResolver(createAssetSchema),
    defaultValues: { asset_category: "laptop" },
  });

  const createMutation = useMutation({
    mutationFn: (values: CreateAssetValues) =>
      assetService.create({
        ...values,
        warranty_expiry_date: values.warranty_expiry_date || null,
        notes: values.notes || null,
      }),
    onSuccess: () => {
      toast.success("IT asset registered with status Available");
      queryClient.invalidateQueries({ queryKey: ["assets"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
      form.reset({ asset_category: "laptop" });
      setCreateOpen(false);
    },
    onError: (err) => toast.error(extractApiErrorMessage(err, "Failed to register asset")),
  });

  const handleSort = (field: string) => {
    const typed = field as typeof sortBy;
    if (sortBy === typed) {
      setSortOrder((prev) => (prev === "asc" ? "desc" : "asc"));
    } else {
      setSortBy(typed);
      setSortOrder("desc");
    }
    setPage(1);
  };

  const resetFilters = () => {
    setSearch("");
    setCategoryFilter("");
    setStatusFilter("");
    setEmployeeFilter("");
    setSortBy("created_at");
    setSortOrder("desc");
    setPage(1);
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="IT Asset Inventory"
        description="Track hardware lifecycle, warranties, serial numbers, and employee custody"
        actions={
          isAdmin && (
            <Dialog open={createOpen} onOpenChange={setCreateOpen}>
              <DialogTrigger asChild>
                <Button>
                  <Plus className="h-4 w-4" /> Add IT Asset
                </Button>
              </DialogTrigger>
              <DialogContent className="max-w-xl">
                <DialogHeader>
                  <DialogTitle>Register New IT Asset</DialogTitle>
                  <DialogDescription>New assets default to Available status in inventory.</DialogDescription>
                </DialogHeader>
                <form
                  onSubmit={form.handleSubmit((v) => createMutation.mutate(v))}
                  className="grid gap-3.5 sm:grid-cols-2"
                >
                  <div className="space-y-1">
                    <Label htmlFor="asset-code">Asset ID</Label>
                    <Input id="asset-code" placeholder="AST-2026-015" {...form.register("asset_code")} />
                    {form.formState.errors.asset_code && (
                      <p className="text-xs text-danger">{form.formState.errors.asset_code.message}</p>
                    )}
                  </div>
                  <div className="space-y-1">
                    <Label htmlFor="asset-name">Asset Name</Label>
                    <Input id="asset-name" placeholder="MacBook Pro 14" {...form.register("asset_name")} />
                    {form.formState.errors.asset_name && (
                      <p className="text-xs text-danger">{form.formState.errors.asset_name.message}</p>
                    )}
                  </div>
                  <div className="space-y-1">
                    <Label htmlFor="asset-category">Category</Label>
                    <select
                      id="asset-category"
                      className="h-9 w-full rounded-md border bg-background px-3 text-sm"
                      {...form.register("asset_category")}
                    >
                      {CATEGORY_OPTIONS.map((opt) => (
                        <option key={opt.value} value={opt.value}>
                          {opt.label}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div className="space-y-1">
                    <Label htmlFor="asset-brand">Brand</Label>
                    <Input id="asset-brand" placeholder="Apple" {...form.register("brand")} />
                  </div>
                  <div className="space-y-1">
                    <Label htmlFor="asset-model">Model</Label>
                    <Input id="asset-model" placeholder="M3 Pro 16GB" {...form.register("model")} />
                  </div>
                  <div className="space-y-1">
                    <Label htmlFor="asset-serial">Serial Number</Label>
                    <Input id="asset-serial" placeholder="SN-APL-2026-15" {...form.register("serial_number")} />
                    {form.formState.errors.serial_number && (
                      <p className="text-xs text-danger">{form.formState.errors.serial_number.message}</p>
                    )}
                  </div>
                  <div className="space-y-1">
                    <Label htmlFor="asset-purchase-date">Purchase Date</Label>
                    <Input id="asset-purchase-date" type="date" {...form.register("purchase_date")} />
                  </div>
                  <div className="space-y-1">
                    <Label htmlFor="asset-price">Purchase Price (INR)</Label>
                    <Input id="asset-price" type="number" step="0.01" placeholder="145000.00" {...form.register("purchase_price")} />
                    {form.formState.errors.purchase_price && (
                      <p className="text-xs text-danger">{form.formState.errors.purchase_price.message}</p>
                    )}
                  </div>
                  <div className="space-y-1 sm:col-span-2">
                    <Label htmlFor="asset-warranty">Warranty Expiry Date (Optional)</Label>
                    <Input id="asset-warranty" type="date" {...form.register("warranty_expiry_date")} />
                    {form.formState.errors.warranty_expiry_date && (
                      <p className="text-xs text-danger">{form.formState.errors.warranty_expiry_date.message}</p>
                    )}
                  </div>
                  <div className="space-y-1 sm:col-span-2">
                    <Label htmlFor="asset-notes">Notes</Label>
                    <Input id="asset-notes" placeholder="Stockroom location or specifications" {...form.register("notes")} />
                  </div>
                  <div className="sm:col-span-2">
                    <Button type="submit" className="w-full" disabled={createMutation.isPending}>
                      {createMutation.isPending ? "Registering..." : "Create Asset"}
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
                aria-label="Search assets"
                placeholder="Search asset name, ID, or serial..."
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
                setCategoryFilter(e.target.value as AssetCategory | "");
                setPage(1);
              }}
            >
              <option value="">All categories</option>
              {CATEGORY_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>

            <select
              aria-label="Filter by status"
              className="h-9 rounded-md border bg-background px-3 text-sm"
              value={statusFilter}
              onChange={(e) => {
                setStatusFilter(e.target.value as AssetStatus | "");
                setPage(1);
              }}
            >
              <option value="">All statuses</option>
              <option value="available">Available</option>
              <option value="assigned">Assigned</option>
              <option value="under_maintenance">Under Maintenance</option>
              <option value="retired">Retired</option>
            </select>

            <select
              aria-label="Filter by assigned employee"
              className="h-9 max-w-[200px] rounded-md border bg-background px-3 text-sm"
              value={employeeFilter}
              onChange={(e) => {
                setEmployeeFilter(e.target.value);
                setPage(1);
              }}
            >
              <option value="">All employees</option>
              {employeesQuery.data?.items.map((emp) => (
                <option key={emp.id} value={emp.id}>
                  {emp.employee_name}
                </option>
              ))}
            </select>

            <Button variant="ghost" size="sm" onClick={resetFilters}>
              <RotateCcw className="h-3.5 w-3.5" /> Reset
            </Button>
          </div>

          {isLoading ? (
            <TableSkeleton />
          ) : isError ? (
            <ErrorState message="Failed to load IT asset inventory." onRetry={() => refetch()} />
          ) : (data?.items.length ?? 0) === 0 ? (
            <EmptyState title="No assets match your filters" description="Reset filters or register a new IT asset." />
          ) : (
            <>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="border-b text-xs">
                    <tr>
                      <th className="py-3 pr-4 uppercase tracking-wider text-muted-foreground">Asset ID</th>
                      <th className="py-3 pr-4 uppercase tracking-wider text-muted-foreground">Asset Name</th>
                      <th className="py-3 pr-4 uppercase tracking-wider text-muted-foreground">Category</th>
                      <th className="py-3 pr-4 uppercase tracking-wider text-muted-foreground">Brand</th>
                      <th className="py-3 pr-4 uppercase tracking-wider text-muted-foreground">Model</th>
                      <th className="py-3 pr-4">
                        <SortHeaderButton
                          label="Purchase Price"
                          field="purchase_price"
                          activeField={sortBy}
                          order={sortOrder}
                          onSort={handleSort}
                        />
                      </th>
                      <th className="py-3 pr-4 uppercase tracking-wider text-muted-foreground">
                        Assigned Employee
                      </th>
                      <th className="py-3 pr-4">
                        <SortHeaderButton
                          label="Warranty"
                          field="purchase_date"
                          activeField={sortBy}
                          order={sortOrder}
                          onSort={handleSort}
                        />
                      </th>
                      <th className="py-3 pr-4 uppercase tracking-wider text-muted-foreground">Status</th>
                      <th className="py-3 uppercase tracking-wider text-muted-foreground">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y">
                    {data?.items.map((asset) => (
                      <tr key={asset.id} className="transition-colors hover:bg-muted/40">
                        <td className="py-3 pr-4 font-mono text-xs font-semibold text-primary">
                          <Link to={`/assets/${asset.id}`} className="hover:underline">
                            {asset.asset_code}
                          </Link>
                        </td>
                        <td className="py-3 pr-4 font-medium">{asset.asset_name}</td>
                        <td className="py-3 pr-4">{formatLabel(asset.asset_category)}</td>
                        <td className="py-3 pr-4">{asset.brand}</td>
                        <td className="py-3 pr-4 text-muted-foreground">{asset.model}</td>
                        <td className="py-3 pr-4 font-medium">{formatCurrency(asset.purchase_price)}</td>
                        <td className="py-3 pr-4">
                          {asset.assigned_employee ? (
                            <Link
                              to={`/employees/${asset.assigned_employee.id}`}
                              className="text-sm font-medium hover:text-primary hover:underline"
                            >
                              {asset.assigned_employee.employee_name}
                            </Link>
                          ) : (
                            <span className="text-muted-foreground">—</span>
                          )}
                        </td>
                        <td className="py-3 pr-4">{formatDate(asset.warranty_expiry_date)}</td>
                        <td className="py-3 pr-4">
                          <StatusBadge status={asset.asset_status} />
                        </td>
                        <td className="py-3">
                          <Button asChild size="sm" variant="outline">
                            <Link to={`/assets/${asset.id}`}>
                              <Eye className="h-3.5 w-3.5" /> Details
                            </Link>
                          </Button>
                        </td>
                      </tr>
                    ))}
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
