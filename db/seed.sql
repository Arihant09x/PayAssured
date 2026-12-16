-- Idempotent SQL seed script for PayAssured IT Asset & Subscription Manager.
-- Note: For Argon2 admin account creation, run `python -m app.cli.init_admin`.

INSERT INTO settings (organization_name, currency_code, monthly_tech_budget, warranty_alert_days, renewal_alert_days, low_utilization_threshold_pct)
SELECT 'PayAssured Technologies Pvt. Ltd.', 'INR', 450000.00, 30, 30, 50
WHERE NOT EXISTS (SELECT 1 FROM settings);

INSERT INTO employees (employee_id, employee_name, email, department, employment_status)
VALUES
    ('EMP-1001', 'Aarav Kulkarni', 'aarav.kulkarni@payassured.example', 'Engineering', 'active'),
    ('EMP-1002', 'Meera Nair', 'meera.nair@payassured.example', 'Finance', 'active'),
    ('EMP-1003', 'Rohan Deshmukh', 'rohan.deshmukh@payassured.example', 'Security & Compliance', 'active'),
    ('EMP-1004', 'Ananya Iyer', 'ananya.iyer@payassured.example', 'Product Design', 'active'),
    ('EMP-1005', 'Vikram Malhotra', 'vikram.malhotra@payassured.example', 'Operations', 'active'),
    ('EMP-1006', 'Sneha Chatterjee', 'sneha.chatterjee@payassured.example', 'People Operations', 'on_leave'),
    ('EMP-1007', 'Kabir Verma', 'kabir.verma@payassured.example', 'Engineering', 'active')
ON CONFLICT (employee_id) DO NOTHING;

INSERT INTO assets (
    asset_code, asset_name, asset_category, brand, model, serial_number,
    purchase_date, purchase_price, warranty_expiry_date, asset_status, assigned_employee_id, notes
)
VALUES
    ('AST-2026-001', 'MacBook Pro 14 M3 Pro', 'laptop', 'Apple', 'MacBook Pro 14 (M3 Pro, 36GB)', 'SN-APL-MBP14-9001', CURRENT_DATE - 340, 219000.00, CURRENT_DATE + 14, 'assigned', (SELECT id FROM employees WHERE employee_id = 'EMP-1001'), 'Primary engineering workstation'),
    ('AST-2026-002', 'ThinkPad X1 Carbon Gen 11', 'laptop', 'Lenovo', 'ThinkPad X1 Carbon G11', 'SN-LNV-X1C-9002', CURRENT_DATE - 355, 148500.00, CURRENT_DATE + 9, 'assigned', (SELECT id FROM employees WHERE employee_id = 'EMP-1002'), 'Finance ERP & audit workstation'),
    ('AST-2026-003', 'Dell UltraSharp 27 4K', 'monitor', 'Dell', 'U2723QE', 'SN-DEL-U27-9003', CURRENT_DATE - 200, 54900.00, CURRENT_DATE + 165, 'assigned', (SELECT id FROM employees WHERE employee_id = 'EMP-1004'), 'Color-calibrated UI/UX display'),
    ('AST-2026-004', 'Dell Latitude 7440', 'laptop', 'Dell', 'Latitude 7440 i7', 'SN-DEL-7440-9004', CURRENT_DATE - 90, 128000.00, CURRENT_DATE + 640, 'available', NULL, 'Ready in Bengaluru IT stockroom'),
    ('AST-2026-005', 'iPhone 15 Pro 256GB', 'mobile_phone', 'Apple', 'iPhone 15 Pro', 'SN-APL-IP15-9005', CURRENT_DATE - 150, 134900.00, CURRENT_DATE + 215, 'assigned', (SELECT id FROM employees WHERE employee_id = 'EMP-1003'), 'Security on-call & hardware MFA device'),
    ('AST-2026-006', 'Cisco Meraki MX68 Firewall', 'networking_equipment', 'Cisco', 'Meraki MX68', 'SN-CSC-MX68-9006', CURRENT_DATE - 345, 89500.00, CURRENT_DATE + 20, 'assigned', (SELECT id FROM employees WHERE employee_id = 'EMP-1005'), 'Core branch office security appliance'),
    ('AST-2026-007', 'Mac Studio M2 Max', 'desktop', 'Apple', 'Mac Studio M2 Max', 'SN-APL-MST-9007', CURRENT_DATE - 120, 209000.00, CURRENT_DATE + 245, 'assigned', (SELECT id FROM employees WHERE employee_id = 'EMP-1007'), 'CI/CD local build & ML inference node'),
    ('AST-2026-008', 'Dell PowerEdge R350', 'other', 'Dell', 'PowerEdge R350', 'SN-DEL-R350-9008', CURRENT_DATE - 400, 315000.00, CURRENT_DATE + 695, 'under_maintenance', NULL, 'RAID controller firmware replacement scheduled'),
    ('AST-2026-009', 'Logitech Rally Bar Mini', 'accessories', 'Logitech', 'Rally Bar Mini', 'SN-LOG-RBM-9009', CURRENT_DATE - 60, 112000.00, CURRENT_DATE + 670, 'available', NULL, 'Spare conference room AV kit'),
    ('AST-2026-010', 'ThinkPad T14 Gen 1', 'laptop', 'Lenovo', 'ThinkPad T14 G1', 'SN-LNV-T14-9010', CURRENT_DATE - 1460, 98000.00, CURRENT_DATE - 365, 'retired', NULL, 'Decommissioned after 4-year depreciation cycle'),
    ('AST-2026-011', 'LG DualUp Ergo 28', 'monitor', 'LG', '28MQ780-B', 'SN-LG-28MQ-9011', CURRENT_DATE - 45, 58500.00, CURRENT_DATE + 685, 'available', NULL, 'Available for engineering onboarding'),
    ('AST-2026-012', 'Ubiquiti UniFi U6 Pro', 'networking_equipment', 'Ubiquiti', 'U6-Pro', 'SN-UBQ-U6P-9012', CURRENT_DATE - 280, 18900.00, CURRENT_DATE + 85, 'under_maintenance', NULL, 'PoE port diagnostics underway')
ON CONFLICT (asset_code) DO NOTHING;

INSERT INTO subscriptions (
    subscription_name, service_provider, subscription_category, subscription_cost,
    billing_cycle, subscription_start_date, next_renewal_date, total_licenses, used_licenses,
    subscription_status, auto_renewal, notes
)
VALUES
    ('Microsoft 365 Business Premium', 'Microsoft', 'Productivity Software', 92000.00, 'monthly', CURRENT_DATE - 400, CURRENT_DATE + 12, 60, 56, 'active', TRUE, 'Core email, Teams, and endpoint security suite'),
    ('GitHub Enterprise Cloud', 'GitHub', 'Developer Tools', 780000.00, 'yearly', CURRENT_DATE - 345, CURRENT_DATE + 20, 40, 36, 'active', TRUE, 'Source control and GitHub Advanced Security'),
    ('Figma Organization', 'Figma', 'Other', 108000.00, 'quarterly', CURRENT_DATE - 82, CURRENT_DATE + 8, 25, 7, 'active', TRUE, 'Review viewer vs editor seat upgrades before renewal'),
    ('Slack Business+', 'Salesforce / Slack', 'Communication', 48000.00, 'monthly', CURRENT_DATE - 250, CURRENT_DATE + 25, 65, 61, 'active', TRUE, 'Company-wide messaging and incident channels'),
    ('Jira & Confluence Cloud', 'Atlassian', 'Productivity Software', 135000.00, 'quarterly', CURRENT_DATE - 45, CURRENT_DATE + 45, 50, 16, 'active', TRUE, 'Sprint tracking and internal runbooks'),
    ('Tableau Creator Pack', 'Salesforce', 'Other', 42000.00, 'monthly', CURRENT_DATE - 60, CURRENT_DATE + 19, 12, 0, 'active', FALSE, 'Provisioned for analytics migration; pending team onboarding'),
    ('CrowdStrike Falcon Pro', 'CrowdStrike', 'Security', 540000.00, 'yearly', CURRENT_DATE - 180, CURRENT_DATE + 185, 80, 72, 'active', TRUE, 'Managed EDR across corporate laptops'),
    ('OpenAI ChatGPT Enterprise', 'OpenAI', 'Artificial Intelligence', 240000.00, 'half_yearly', CURRENT_DATE - 150, CURRENT_DATE + 28, 30, 26, 'active', TRUE, 'Enterprise AI workspace for engineering and product teams'),
    ('Zoom Workplace Pro', 'Zoom', 'Communication', 24000.00, 'monthly', CURRENT_DATE - 395, CURRENT_DATE - 10, 20, 4, 'expired', FALSE, 'Pending renewal approval or consolidation into Teams'),
    ('Miro Starter Team', 'Miro', 'Other', 15000.00, 'monthly', CURRENT_DATE - 300, NULL, 15, 0, 'cancelled', FALSE, 'Replaced by FigJam whiteboarding')
ON CONFLICT ON CONSTRAINT uq_subscription_name_provider DO NOTHING;
