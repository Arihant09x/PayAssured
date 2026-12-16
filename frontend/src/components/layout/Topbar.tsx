import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Bell,
  ChevronRight,
  LogOut,
  Menu,
  Moon,
  Search,
  Settings,
  Sun,
  UserCircle2,
} from "lucide-react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Input } from "@/components/ui/input";
import { useAuth } from "@/hooks/useAuth";
import { useTheme } from "@/hooks/useTheme";
import { formatDate, formatLabel } from "@/lib/formatters";
import { notificationService } from "@/services/notification.service";

const ROUTE_LABELS: Record<string, string> = {
  "": "Dashboard",
  employees: "Employees",
  assets: "IT Assets",
  subscriptions: "Subscriptions",
  reports: "Reports",
  "cost-optimization": "Cost Optimization",
  notifications: "Notifications",
  settings: "Settings",
};

interface TopbarProps {
  onOpenMobileMenu: () => void;
}

export function Topbar({ onOpenMobileMenu }: TopbarProps) {
  const { user, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const location = useLocation();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [quickQuery, setQuickQuery] = useState("");
  const [searchScope, setSearchScope] = useState<"assets" | "subscriptions" | "employees">("assets");

  const { data: notifData } = useQuery({
    queryKey: ["notifications-topbar"],
    queryFn: () => notificationService.list({ unread_only: true, page_size: 6 }),
    enabled: Boolean(user),
  });

  const markReadMutation = useMutation({
    mutationFn: notificationService.markRead,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["notifications-topbar"] });
      queryClient.invalidateQueries({ queryKey: ["notifications"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
    },
  });

  const segments = location.pathname.split("/").filter(Boolean);
  const breadcrumbs =
    segments.length === 0
      ? [{ label: "Dashboard", path: "/" }]
      : segments.map((seg, idx) => {
          const path = "/" + segments.slice(0, idx + 1).join("/");
          const isUuid = /^[0-9a-f-]{20,}$/i.test(seg);
          return {
            label: isUuid ? "Details" : ROUTE_LABELS[seg] ?? formatLabel(seg),
            path,
          };
        });

  const handleQuickSearch = (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = quickQuery.trim();
    navigate(`/${searchScope}${trimmed ? `?search=${encodeURIComponent(trimmed)}` : ""}`);
  };

  const unreadItems = notifData?.items ?? [];
  const unreadTotal = notifData?.total ?? 0;

  return (
    <header className="sticky top-0 z-30 flex h-16 items-center justify-between gap-4 border-b bg-sidebar/95 px-4 backdrop-blur sm:px-6">
      <div className="flex items-center gap-3 min-w-0">
        <Button
          variant="ghost"
          size="sm"
          className="md:hidden"
          onClick={onOpenMobileMenu}
          aria-label="Open navigation menu"
        >
          <Menu className="h-5 w-5" />
        </Button>

        <nav aria-label="Breadcrumb" className="hidden items-center gap-1.5 text-sm sm:flex">
          <Link to="/" className="text-muted-foreground transition-colors hover:text-foreground">
            PayAssured
          </Link>
          {breadcrumbs.map((crumb, idx) => (
            <span key={crumb.path} className="flex items-center gap-1.5">
              <ChevronRight className="h-3.5 w-3.5 text-muted-foreground" />
              {idx === breadcrumbs.length - 1 ? (
                <span className="font-medium text-foreground">{crumb.label}</span>
              ) : (
                <Link to={crumb.path} className="text-muted-foreground transition-colors hover:text-foreground">
                  {crumb.label}
                </Link>
              )}
            </span>
          ))}
        </nav>
      </div>

      <form onSubmit={handleQuickSearch} className="hidden max-w-md flex-1 items-center gap-1.5 lg:flex">
        <select
          aria-label="Quick search module"
          value={searchScope}
          onChange={(e) => setSearchScope(e.target.value as "assets" | "subscriptions" | "employees")}
          className="h-9 rounded-md border bg-card px-2.5 text-xs text-muted-foreground focus:outline-none focus:ring-2 focus:ring-ring"
        >
          <option value="assets">Assets</option>
          <option value="subscriptions">SaaS</option>
          <option value="employees">Employees</option>
        </select>
        <div className="relative flex-1">
          <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
          <Input
            value={quickQuery}
            onChange={(e) => setQuickQuery(e.target.value)}
            placeholder="Search inventory, serial, vendor..."
            className="pl-8"
          />
        </div>
      </form>

      <div className="flex items-center gap-2">
        <Button
          variant="ghost"
          size="sm"
          onClick={toggleTheme}
          aria-label="Toggle color theme"
          title={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
        >
          {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
        </Button>

        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button variant="ghost" size="sm" className="relative" aria-label="Notifications">
              <Bell className="h-4 w-4" />
              {unreadTotal > 0 && (
                <span className="absolute -right-0.5 -top-0.5 flex h-4 min-w-[16px] items-center justify-center rounded-full bg-danger px-1 text-[10px] font-bold text-white">
                  {unreadTotal > 9 ? "9+" : unreadTotal}
                </span>
              )}
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end" className="w-80 p-2">
            <div className="flex items-center justify-between px-2 py-1.5">
              <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                Unread Alerts ({unreadTotal})
              </p>
              <Link to="/notifications" className="text-xs font-medium text-primary hover:underline">
                View all
              </Link>
            </div>
            <DropdownMenuSeparator />
            {unreadItems.length === 0 ? (
              <p className="px-2 py-4 text-center text-xs text-muted-foreground">All caught up.</p>
            ) : (
              unreadItems.map((item) => (
                <div key={item.id} className="rounded-lg p-2 hover:bg-muted">
                  <div className="flex items-start justify-between gap-2">
                    <button
                      type="button"
                      className="text-left"
                      onClick={() => {
                        if (item.related_asset_id) navigate(`/assets/${item.related_asset_id}`);
                        else if (item.related_subscription_id) navigate(`/subscriptions/${item.related_subscription_id}`);
                        else navigate("/notifications");
                      }}
                    >
                      <p className="text-xs font-semibold text-foreground">{item.title}</p>
                      <p className="mt-0.5 line-clamp-2 text-[11px] text-muted-foreground">{item.description}</p>
                      {item.due_date && (
                        <p className="mt-1 text-[10px] text-warning">Due {formatDate(item.due_date)}</p>
                      )}
                    </button>
                    <button
                      type="button"
                      onClick={() => markReadMutation.mutate(item.id)}
                      className="shrink-0 text-[11px] text-primary hover:underline"
                    >
                      Mark read
                    </button>
                  </div>
                </div>
              ))
            )}
          </DropdownMenuContent>
        </DropdownMenu>

        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button variant="outline" size="sm" className="gap-2">
              <UserCircle2 className="h-4 w-4 text-primary" />
              <span className="hidden max-w-[140px] truncate sm:inline">{user?.full_name}</span>
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end" className="w-56">
            <div className="px-2.5 py-2">
              <p className="text-sm font-semibold">{user?.full_name}</p>
              <p className="text-xs text-muted-foreground">{user?.email}</p>
              <p className="mt-1 inline-block rounded bg-primary/15 px-1.5 py-0.5 text-[10px] font-semibold uppercase text-primary">
                {user?.role}
              </p>
            </div>
            <DropdownMenuSeparator />
            <DropdownMenuItem onClick={() => navigate("/settings")}>
              <Settings className="h-4 w-4" /> Profile & Settings
            </DropdownMenuItem>
            <DropdownMenuItem
              onClick={() => logout()}
              className="text-danger focus:text-danger"
            >
              <LogOut className="h-4 w-4" /> Sign out
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </div>
    </header>
  );
}
