export type UserRole = "admin" | "manager" | "viewer";
export type EmploymentStatus = "active" | "on_leave" | "offboarded";
export type AssetStatus = "available" | "assigned" | "under_maintenance" | "retired";
export type AssetCategory =
  | "laptop"
  | "desktop"
  | "mobile_phone"
  | "monitor"
  | "networking_equipment"
  | "accessories"
  | "other";

export type SubscriptionCategory =
  | "Productivity Software"
  | "Cloud Infrastructure"
  | "Artificial Intelligence"
  | "Developer Tools"
  | "Security"
  | "Domain and Hosting"
  | "Communication"
  | "Other";

export type BillingCycle = "monthly" | "quarterly" | "half_yearly" | "yearly";
export type SubscriptionStatus = "active" | "expired" | "cancelled";
export type RecommendationPriority = "high" | "medium" | "low";

export interface ApiEnvelope<T> {
  success: boolean;
  message: string;
  data: T;
}

export interface ApiErrorPayload {
  success: false;
  message: string;
  error_code: string;
}

export interface UserSummary {
  id: string;
  full_name: string;
  email: string;
  role: UserRole;
  is_active: boolean;
  last_login_at: string | null;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  user: UserSummary;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface Employee {
  id: string;
  employee_id: string;
  employee_name: string;
  email: string;
  department: string;
  employment_status: EmploymentStatus;
  assigned_asset_count: number;
  created_at: string;
  updated_at: string;
}

export interface AssignedEmployeeSummary {
  id: string;
  employee_id: string;
  employee_name: string;
  email: string;
  department: string;
}

export interface Asset {
  id: string;
  asset_code: string;
  asset_name: string;
  asset_category: AssetCategory;
  brand: string;
  model: string;
  serial_number: string;
  purchase_date: string;
  purchase_price: string;
  warranty_expiry_date: string | null;
  asset_status: AssetStatus;
  assigned_employee_id: string | null;
  public_access_enabled: boolean;
  public_token_created_at: string | null;
  assigned_employee: AssignedEmployeeSummary | null;
  notes: string | null;
  created_at: string;
  updated_at: string;
}

export interface AssetAssignmentHistoryItem {
  id: string;
  asset_id: string;
  employee_id: string;
  employee_name: string | null;
  employee_code: string | null;
  assigned_at: string;
  unassigned_at: string | null;
  notes: string | null;
  performed_by_user_id: string | null;
  performed_by_name: string | null;
  created_at: string;
}

export interface Subscription {
  id: string;
  subscription_name: string;
  service_provider: string;
  subscription_category: SubscriptionCategory;
  subscription_cost: string;
  billing_cycle: BillingCycle;
  subscription_start_date: string;
  next_renewal_date: string | null;
  total_licenses: number;
  used_licenses: number;
  subscription_status: SubscriptionStatus;
  auto_renewal: boolean;
  notes: string | null;
  utilization_percentage: string;
  unused_licenses: number;
  is_low_utilization: boolean;
  monthly_equivalent_cost: string;
  annual_equivalent_cost: string;
  estimated_monthly_unused_cost: string;
  created_at: string;
  updated_at: string;
}

export interface SubscriptionRenewalHistoryItem {
  id: string;
  subscription_id: string;
  previous_renewal_date: string | null;
  new_renewal_date: string;
  previous_cost: string;
  new_cost: string;
  renewed_at: string;
  performed_by_user_id: string | null;
  performed_by_name: string | null;
  notes: string | null;
}

export interface AssetStatusBreakdown {
  status: string;
  count: number;
  total_value: string;
}

export interface CategorySpendBreakdown {
  category: string;
  count: number;
  monthly_spend: string;
  annual_spend: string;
  total_value: string;
}

export interface ProviderSpendBreakdown {
  provider: string;
  subscription_count: number;
  monthly_spend: string;
  annual_spend: string;
}

export interface LicenseUtilizationDetail {
  id: string;
  subscription_name: string;
  service_provider: string;
  subscription_category: string;
  billing_cycle: string;
  total_licenses: number;
  used_licenses: number;
  unused_licenses: number;
  utilization_percentage: string;
  is_low_utilization: boolean;
  monthly_equivalent_cost: string;
  annual_equivalent_cost: string;
  estimated_monthly_unused_cost: string;
}

export interface UpcomingRenewalItem {
  id: string;
  subscription_name: string;
  service_provider: string;
  subscription_category: string;
  next_renewal_date: string;
  days_remaining: number;
  subscription_cost: string;
  billing_cycle: string;
  auto_renewal: boolean;
}

export interface ExpiringWarrantyItem {
  id: string;
  asset_code: string;
  asset_name: string;
  asset_category: string;
  warranty_expiry_date: string;
  days_remaining: number;
  asset_status: string;
  assigned_employee_name: string | null;
}

export interface BudgetStatusSummary {
  currency_code: string;
  monthly_budget: string;
  monthly_recurring_expenses: string;
  remaining_budget: string;
  budget_utilization_percentage: string;
  is_over_budget: boolean;
}

export interface DashboardSummary {
  currency_code: string;
  total_employees: number;
  active_employees: number;
  total_assets: number;
  assigned_assets_count: number;
  available_assets_count: number;
  maintenance_assets_count: number;
  retired_assets_count: number;
  total_asset_value: string;
  total_subscriptions: number;
  active_subscriptions: number;
  monthly_subscription_spend: string;
  annualized_subscription_spend: string;
  renewing_within_30_days_count: number;
  warranties_expiring_within_30_days_count: number;
  total_unused_licenses: number;
  estimated_monthly_unused_license_cost: string;
  monthly_tech_budget: string;
  remaining_budget: string;
  budget_utilization_pct: string;
  is_over_budget: boolean;
  unread_notifications_count: number;
  asset_status_breakdown: AssetStatusBreakdown[];
  asset_category_breakdown: CategorySpendBreakdown[];
  subscription_category_breakdown: CategorySpendBreakdown[];
  upcoming_renewals: UpcomingRenewalItem[];
  expiring_warranties: ExpiringWarrantyItem[];
  underutilized_subscriptions: LicenseUtilizationDetail[];
}

export interface DashboardExpenses {
  currency_code: string;
  active_subscription_count: number;
  monthly_expense_total: string;
  annual_expense_total: string;
  total_unused_licenses: number;
  estimated_monthly_unused_license_cost: string;
  expenses_by_category: CategorySpendBreakdown[];
  expenses_by_provider: ProviderSpendBreakdown[];
  license_utilization_details: LicenseUtilizationDetail[];
  budget_status: BudgetStatusSummary;
}

export interface CostRecommendationItem {
  rule_code: string;
  title: string;
  description: string;
  evidence: Record<string, unknown>;
  estimated_monthly_cost_impact: string | null;
  priority: RecommendationPriority;
}

export interface ReportsOverview {
  currency_code: string;
  department_allocations: Array<{
    department: string;
    employee_count: number;
    assigned_asset_count: number;
    assigned_asset_value: string;
  }>;
  subscription_efficiency: Array<{
    subscription_name: string;
    service_provider: string;
    subscription_category: string;
    billing_cycle: string;
    status: string;
    total_licenses: number;
    used_licenses: number;
    unused_licenses: number;
    utilization_percentage: string;
    is_low_utilization: boolean;
    monthly_cost: string;
    annual_cost: string;
    estimated_wasted_monthly_cost: string;
    next_renewal_date: string | null;
  }>;
  total_monthly_unused_license_cost_estimate: string;
}

export interface NotificationItem {
  id: string;
  notification_type: string;
  title: string;
  description: string;
  related_asset_id: string | null;
  related_subscription_id: string | null;
  due_date: string | null;
  is_read: boolean;
  created_at: string;
}

export interface OrganizationSettings {
  id: string;
  organization_name: string;
  currency_code: string;
  monthly_tech_budget: string;
  warranty_alert_days: number;
  renewal_alert_days: number;
  low_utilization_threshold_pct: number;
  updated_by_user_id: string | null;
  updated_at: string;
}

export interface AuditLogItem {
  id: string;
  actor_user_id: string | null;
  actor_name: string | null;
  action: string;
  entity_type: string;
  entity_id: string;
  summary: string;
  details: Record<string, unknown> | null;
  created_at: string;
}
