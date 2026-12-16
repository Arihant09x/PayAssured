import {
  BarChart3,
  Bell,
  ChevronLeft,
  ChevronRight,
  CreditCard,
  Laptop,
  LayoutDashboard,
  Settings,
  ShieldCheck,
  Sparkles,
  Users,
  type LucideIcon,
} from "lucide-react";
import { NavLink } from "react-router-dom";
import { useAuth } from "@/hooks/useAuth";
import { cn } from "@/lib/utils";
import type { UserRole } from "@/types";

interface NavItem {
  to: string;
  label: string;
  icon: LucideIcon;
  roles: UserRole[];
}

interface NavSection {
  title: string;
  items: NavItem[];
}

const NAV_SECTIONS: NavSection[] = [
  {
    title: "OVERVIEW",
    items: [
      {
        to: "/",
        label: "Dashboard",
        icon: LayoutDashboard,
        roles: ["admin", "manager", "viewer"],
      },
    ],
  },
  {
    title: "MANAGEMENT",
    items: [
      {
        to: "/employees",
        label: "Employees",
        icon: Users,
        roles: ["admin", "manager", "viewer"],
      },
      {
        to: "/assets",
        label: "IT Assets",
        icon: Laptop,
        roles: ["admin", "manager", "viewer"],
      },
      {
        to: "/subscriptions",
        label: "Subscriptions",
        icon: CreditCard,
        roles: ["admin", "manager", "viewer"],
      },
    ],
  },
  {
    title: "ANALYTICS",
    items: [
      {
        to: "/reports",
        label: "Reports",
        icon: BarChart3,
        roles: ["admin", "manager", "viewer"],
      },
      {
        to: "/cost-optimization",
        label: "Cost Optimization",
        icon: Sparkles,
        roles: ["admin", "manager", "viewer"],
      },
    ],
  },
  {
    title: "SYSTEM",
    items: [
      {
        to: "/notifications",
        label: "Notifications",
        icon: Bell,
        roles: ["admin", "manager", "viewer"],
      },
      {
        to: "/settings",
        label: "Settings",
        icon: Settings,
        roles: ["admin", "manager", "viewer"],
      },
    ],
  },
];

interface SidebarProps {
  collapsed: boolean;
  onToggleCollapse: () => void;
  unreadCount?: number;
  mobileOpen?: boolean;
  onCloseMobile?: () => void;
}

export function Sidebar({
  collapsed,
  onToggleCollapse,
  unreadCount = 0,
  mobileOpen = false,
  onCloseMobile,
}: SidebarProps) {
  const { user } = useAuth();
  const role: UserRole = user?.role ?? "viewer";

  const navContent = (isCollapsed: boolean) => (
    <div className="flex h-full flex-col overflow-hidden bg-sidebar text-foreground">
      {/* Header — logo only, chevron moved to the border line */}
      <div className="flex h-16 items-center gap-2.5 border-b px-4">
        <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-primary text-primary-foreground shadow-sm">
          <ShieldCheck className="h-5 w-5" />
        </div>
        {!isCollapsed && (
          <div className="truncate">
            <p className="text-sm font-bold leading-none">PayAssured</p>
            <p className="mt-1 text-[11px] text-muted-foreground">
              IT Asset & SaaS Hub
            </p>
          </div>
        )}
      </div>

      {/* Nav — no scroll */}
      <nav
        className="flex-1 space-y-5 overflow-hidden px-3 py-4"
        aria-label="Main navigation"
      >
        {NAV_SECTIONS.map((section) => {
          const visibleItems = section.items.filter((item) =>
            item.roles.includes(role),
          );
          if (visibleItems.length === 0) return null;
          return (
            <div key={section.title} className="space-y-1">
              {!isCollapsed && (
                <p className="px-3 pb-1 text-[11px] font-semibold tracking-wider text-muted-foreground">
                  {section.title}
                </p>
              )}
              {visibleItems.map(({ to, label, icon: Icon }) => (
                <NavLink
                  key={to}
                  to={to}
                  end={to === "/"}
                  onClick={onCloseMobile}
                  title={isCollapsed ? label : undefined}
                  className={({ isActive }) =>
                    cn(
                      "flex items-center justify-between rounded-lg px-3 py-2 text-sm font-medium transition-colors",
                      isActive
                        ? "bg-primary/15 text-primary"
                        : "text-muted-foreground hover:bg-muted hover:text-foreground",
                    )
                  }
                >
                  <span className="flex items-center gap-3 overflow-hidden">
                    <Icon className="h-4 w-4 shrink-0" />
                    {!isCollapsed && <span className="truncate">{label}</span>}
                  </span>
                  {!isCollapsed &&
                    to === "/notifications" &&
                    unreadCount > 0 && (
                      <span className="ml-2 rounded-full bg-primary px-2 py-0.5 text-[10px] font-semibold text-primary-foreground">
                        {unreadCount}
                      </span>
                    )}
                </NavLink>
              ))}
            </div>
          );
        })}
      </nav>
    </div>
  );

  return (
    <>
      <aside
        className={cn(
          "sticky top-0 hidden h-screen shrink-0 overflow-hidden border-r transition-all duration-200 md:block",
          collapsed ? "w-[74px]" : "w-64",
        )}
      >
        {navContent(collapsed)}

        {/* Collapse toggle sitting on the sidebar border line */}
        <button
          type="button"
          onClick={onToggleCollapse}
          aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          className="absolute -right-3 top-[20px] z-20 hidden h-6 w-6 items-center justify-center rounded-full border bg-background text-muted-foreground shadow-sm transition-colors hover:bg-muted hover:text-foreground md:flex"
        >
          {collapsed ? (
            <ChevronRight className="h-3.5 w-3.5" />
          ) : (
            <ChevronLeft className="h-3.5 w-3.5" />
          )}
        </button>
      </aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex md:hidden">
          <div
            className="fixed inset-0 bg-black/60 backdrop-blur-sm"
            onClick={onCloseMobile}
          />
          <aside className="relative z-10 h-full w-64 overflow-hidden border-r shadow-2xl">
            {navContent(false)}
          </aside>
        </div>
      )}
    </>
  );
}
