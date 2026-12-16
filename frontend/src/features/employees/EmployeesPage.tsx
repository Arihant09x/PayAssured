import { useEffect, useState } from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Eye, Pencil, Plus, RotateCcw, Search } from "lucide-react";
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
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogTrigger } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useAuth } from "@/hooks/useAuth";
import { useDebounce } from "@/hooks/useDebounce";
import { extractApiErrorMessage } from "@/lib/errors";
import { employeeService } from "@/services/employee.service";
import type { Employee, EmploymentStatus } from "@/types";

const employeeSchema = z.object({
  employee_id: z.string().min(2, "Employee ID is required"),
  employee_name: z.string().min(2, "Full name is required"),
  email: z.string().email("Enter a valid email address"),
  department: z.string().min(2, "Department is required"),
  employment_status: z.enum(["active", "on_leave", "offboarded"]),
});

type EmployeeFormValues = z.infer<typeof employeeSchema>;

const DEPARTMENTS = [
  "Engineering",
  "Finance",
  "Security & Compliance",
  "Product Design",
  "Operations",
  "People Operations",
];

export function EmployeesPage() {
  const { user } = useAuth();
  const isAdmin = user?.role === "admin";
  const [searchParams] = useSearchParams();
  const [search, setSearch] = useState(() => searchParams.get("search") ?? "");
  const [department, setDepartment] = useState("");
  const [statusFilter, setStatusFilter] = useState<EmploymentStatus | "">("");
  const [sortBy, setSortBy] = useState<"employee_name" | "employee_id" | "department" | "created_at">("employee_name");
  const [sortOrder, setSortOrder] = useState<"asc" | "desc">("asc");
  const [page, setPage] = useState(1);
  const [createOpen, setCreateOpen] = useState(false);
  const [editingEmployee, setEditingEmployee] = useState<Employee | null>(null);

  const debouncedSearch = useDebounce(search, 300);
  const queryClient = useQueryClient();

  useEffect(() => {
    const q = searchParams.get("search");
    if (q !== null) setSearch(q);
  }, [searchParams]);

  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ["employees", debouncedSearch, department, statusFilter, sortBy, sortOrder, page],
    queryFn: () =>
      employeeService.list({
        search: debouncedSearch || undefined,
        department: department || undefined,
        status: statusFilter,
        sort_by: sortBy,
        sort_order: sortOrder,
        page,
        page_size: 10,
      }),
  });

  const createForm = useForm<EmployeeFormValues>({
    resolver: zodResolver(employeeSchema),
    defaultValues: { employment_status: "active" },
  });

  const editForm = useForm<EmployeeFormValues>({
    resolver: zodResolver(employeeSchema),
  });

  useEffect(() => {
    if (editingEmployee) {
      editForm.reset({
        employee_id: editingEmployee.employee_id,
        employee_name: editingEmployee.employee_name,
        email: editingEmployee.email,
        department: editingEmployee.department,
        employment_status: editingEmployee.employment_status,
      });
    }
  }, [editingEmployee, editForm]);

  const createMutation = useMutation({
    mutationFn: employeeService.create,
    onSuccess: () => {
      toast.success("Employee created successfully");
      queryClient.invalidateQueries({ queryKey: ["employees"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
      createForm.reset({ employment_status: "active" });
      setCreateOpen(false);
    },
    onError: (err) => toast.error(extractApiErrorMessage(err, "Could not create employee")),
  });

  const updateMutation = useMutation({
    mutationFn: ({ id, values }: { id: string; values: EmployeeFormValues }) =>
      employeeService.update(id, {
        employee_name: values.employee_name,
        email: values.email,
        department: values.department,
        employment_status: values.employment_status,
      }),
    onSuccess: () => {
      toast.success("Employee updated successfully");
      queryClient.invalidateQueries({ queryKey: ["employees"] });
      setEditingEmployee(null);
    },
    onError: (err) => toast.error(extractApiErrorMessage(err, "Could not update employee")),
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
    setDepartment("");
    setStatusFilter("");
    setSortBy("employee_name");
    setSortOrder("asc");
    setPage(1);
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Employee Directory"
        description="Manage employees eligible for IT hardware custody and software seat allocations"
        actions={
          isAdmin && (
            <Dialog open={createOpen} onOpenChange={setCreateOpen}>
              <DialogTrigger asChild>
                <Button>
                  <Plus className="h-4 w-4" /> Add Employee
                </Button>
              </DialogTrigger>
              <DialogContent>
                <DialogHeader>
                  <DialogTitle>Register Employee</DialogTitle>
                  <DialogDescription>Add an internal employee to the IT asset directory.</DialogDescription>
                </DialogHeader>
                <form
                  onSubmit={createForm.handleSubmit((v) => createMutation.mutate(v))}
                  className="space-y-3.5"
                >
                  <div className="space-y-1">
                    <Label htmlFor="create-emp-id">Employee ID</Label>
                    <Input id="create-emp-id" placeholder="EMP-1008" {...createForm.register("employee_id")} />
                    {createForm.formState.errors.employee_id && (
                      <p className="text-xs text-danger">{createForm.formState.errors.employee_id.message}</p>
                    )}
                  </div>
                  <div className="space-y-1">
                    <Label htmlFor="create-emp-name">Full Name</Label>
                    <Input id="create-emp-name" placeholder="Priya Sharma" {...createForm.register("employee_name")} />
                    {createForm.formState.errors.employee_name && (
                      <p className="text-xs text-danger">{createForm.formState.errors.employee_name.message}</p>
                    )}
                  </div>
                  <div className="space-y-1">
                    <Label htmlFor="create-emp-email">Work Email</Label>
                    <Input
                      id="create-emp-email"
                      type="email"
                      placeholder="priya.sharma@payassured.example"
                      {...createForm.register("email")}
                    />
                    {createForm.formState.errors.email && (
                      <p className="text-xs text-danger">{createForm.formState.errors.email.message}</p>
                    )}
                  </div>
                  <div className="space-y-1">
                    <Label htmlFor="create-emp-dept">Department</Label>
                    <Input id="create-emp-dept" placeholder="Engineering" {...createForm.register("department")} />
                    {createForm.formState.errors.department && (
                      <p className="text-xs text-danger">{createForm.formState.errors.department.message}</p>
                    )}
                  </div>
                  <div className="space-y-1">
                    <Label htmlFor="create-emp-status">Employment Status</Label>
                    <select
                      id="create-emp-status"
                      className="h-9 w-full rounded-md border bg-background px-3 text-sm"
                      {...createForm.register("employment_status")}
                    >
                      <option value="active">Active</option>
                      <option value="on_leave">On Leave</option>
                      <option value="offboarded">Offboarded</option>
                    </select>
                  </div>
                  <Button type="submit" className="w-full" disabled={createMutation.isPending}>
                    {createMutation.isPending ? "Saving..." : "Create Employee"}
                  </Button>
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
                aria-label="Search employees"
                placeholder="Search name, employee ID, or email..."
                value={search}
                onChange={(e) => {
                  setSearch(e.target.value);
                  setPage(1);
                }}
              />
            </div>

            <select
              aria-label="Filter by department"
              className="h-9 rounded-md border bg-background px-3 text-sm"
              value={department}
              onChange={(e) => {
                setDepartment(e.target.value);
                setPage(1);
              }}
            >
              <option value="">All departments</option>
              {DEPARTMENTS.map((d) => (
                <option key={d} value={d}>
                  {d}
                </option>
              ))}
            </select>

            <select
              aria-label="Filter by employment status"
              className="h-9 rounded-md border bg-background px-3 text-sm"
              value={statusFilter}
              onChange={(e) => {
                setStatusFilter(e.target.value as EmploymentStatus | "");
                setPage(1);
              }}
            >
              <option value="">All statuses</option>
              <option value="active">Active</option>
              <option value="on_leave">On Leave</option>
              <option value="offboarded">Offboarded</option>
            </select>

            <Button variant="ghost" size="sm" onClick={resetFilters}>
              <RotateCcw className="h-3.5 w-3.5" /> Reset
            </Button>
          </div>

          {isLoading ? (
            <TableSkeleton />
          ) : isError ? (
            <ErrorState message="Failed to load employee directory." onRetry={() => refetch()} />
          ) : (data?.items.length ?? 0) === 0 ? (
            <EmptyState
              title="No employees found"
              description="Try clearing search filters or register a new employee."
            />
          ) : (
            <>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="border-b text-xs">
                    <tr>
                      <th className="py-3 pr-4">
                        <SortHeaderButton
                          label="Employee ID"
                          field="employee_id"
                          activeField={sortBy}
                          order={sortOrder}
                          onSort={handleSort}
                        />
                      </th>
                      <th className="py-3 pr-4">
                        <SortHeaderButton
                          label="Employee Name"
                          field="employee_name"
                          activeField={sortBy}
                          order={sortOrder}
                          onSort={handleSort}
                        />
                      </th>
                      <th className="py-3 pr-4 uppercase tracking-wider text-muted-foreground">Email</th>
                      <th className="py-3 pr-4">
                        <SortHeaderButton
                          label="Department"
                          field="department"
                          activeField={sortBy}
                          order={sortOrder}
                          onSort={handleSort}
                        />
                      </th>
                      <th className="py-3 pr-4 uppercase tracking-wider text-muted-foreground">Status</th>
                      <th className="py-3 pr-4 uppercase tracking-wider text-muted-foreground">
                        Assigned Assets
                      </th>
                      <th className="py-3 uppercase tracking-wider text-muted-foreground">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y">
                    {data?.items.map((emp) => (
                      <tr key={emp.id} className="transition-colors hover:bg-muted/40">
                        <td className="py-3 pr-4 font-mono text-xs font-semibold text-primary">
                          <Link to={`/employees/${emp.id}`} className="hover:underline">
                            {emp.employee_id}
                          </Link>
                        </td>
                        <td className="py-3 pr-4 font-medium">{emp.employee_name}</td>
                        <td className="py-3 pr-4 text-muted-foreground">{emp.email}</td>
                        <td className="py-3 pr-4">{emp.department}</td>
                        <td className="py-3 pr-4">
                          <StatusBadge status={emp.employment_status} />
                        </td>
                        <td className="py-3 pr-4 font-semibold">{emp.assigned_asset_count}</td>
                        <td className="py-3">
                          <div className="flex items-center gap-1.5">
                            <Button asChild size="sm" variant="ghost">
                              <Link to={`/employees/${emp.id}`}>
                                <Eye className="h-3.5 w-3.5" /> View
                              </Link>
                            </Button>
                            {isAdmin && (
                              <Button size="sm" variant="ghost" onClick={() => setEditingEmployee(emp)}>
                                <Pencil className="h-3.5 w-3.5" /> Edit
                              </Button>
                            )}
                          </div>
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

      <Dialog open={Boolean(editingEmployee)} onOpenChange={(open) => !open && setEditingEmployee(null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Edit Employee ({editingEmployee?.employee_id})</DialogTitle>
            <DialogDescription>Update directory profile or employment status.</DialogDescription>
          </DialogHeader>
          <form
            onSubmit={editForm.handleSubmit(
              (values) => editingEmployee && updateMutation.mutate({ id: editingEmployee.id, values }),
            )}
            className="space-y-3.5"
          >
            <div className="space-y-1">
              <Label>Full Name</Label>
              <Input {...editForm.register("employee_name")} />
            </div>
            <div className="space-y-1">
              <Label>Work Email</Label>
              <Input type="email" {...editForm.register("email")} />
            </div>
            <div className="space-y-1">
              <Label>Department</Label>
              <Input {...editForm.register("department")} />
            </div>
            <div className="space-y-1">
              <Label>Employment Status</Label>
              <select
                className="h-9 w-full rounded-md border bg-background px-3 text-sm"
                {...editForm.register("employment_status")}
              >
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
