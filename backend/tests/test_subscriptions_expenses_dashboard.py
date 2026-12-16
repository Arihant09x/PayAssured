"""Subscription validation, calendar renewals, expense math, dashboard, and bonus feature tests."""

from datetime import timedelta

from fastapi.testclient import TestClient

from app.utils.finance import current_local_date
from tests.conftest import login_headers


def test_subscription_validation_and_calendar_renewals(
    client: TestClient,
    seeded_users: dict[str, dict[str, str]],
) -> None:
    headers = login_headers(client, seeded_users["admin"])

    # Invalid license count (used > total)
    bad_lic = client.post(
        "/api/v1/subscriptions",
        headers=headers,
        json={
            "subscription_name": "Bad Seats",
            "service_provider": "Vendor",
            "subscription_category": "Developer Tools",
            "subscription_cost": "1000.00",
            "billing_cycle": "Monthly",
            "subscription_start_date": "2027-01-01",
            "total_licenses": 5,
            "used_licenses": 6,
            "auto_renewal": True,
        },
    )
    assert bad_lic.status_code == 422

    # Non-boolean auto_renewal rejected (StrictBool)
    bad_bool = client.post(
        "/api/v1/subscriptions",
        headers=headers,
        json={
            "subscription_name": "Bad Bool",
            "service_provider": "Vendor",
            "subscription_category": "Developer Tools",
            "subscription_cost": "1000.00",
            "billing_cycle": "Monthly",
            "subscription_start_date": "2027-01-01",
            "total_licenses": 5,
            "used_licenses": 1,
            "auto_renewal": "yes",
        },
    )
    assert bad_bool.status_code == 422

    # Month-end renewal test: 2027-01-31 + Monthly -> 2027-02-28
    sub_resp = client.post(
        "/api/v1/subscriptions",
        headers=headers,
        json={
            "subscription_name": "MonthEnd SaaS",
            "service_provider": "Acme",
            "subscription_category": "Productivity Software",
            "subscription_cost": "10000.00",
            "billing_cycle": "Monthly",
            "subscription_start_date": "2027-01-01",
            "next_renewal_date": "2027-01-31",
            "total_licenses": 10,
            "used_licenses": 3,
            "auto_renewal": True,
        },
    )
    assert sub_resp.status_code == 201
    sub_id = sub_resp.json()["data"]["id"]

    renewed = client.post(
        f"/api/v1/subscriptions/{sub_id}/renew",
        headers=headers,
        json={"notes": "February renewal"},
    )
    assert renewed.status_code == 200
    assert renewed.json()["data"]["next_renewal_date"] == "2027-02-28"

    history = client.get(f"/api/v1/subscriptions/{sub_id}/history", headers=headers).json()["data"]
    assert len(history) == 1
    assert history[0]["previous_renewal_date"] == "2027-01-31"
    assert history[0]["new_renewal_date"] == "2027-02-28"

    # Cancelled subscription cannot be renewed
    client.patch(
        f"/api/v1/subscriptions/{sub_id}",
        headers=headers,
        json={"subscription_status": "Cancelled"},
    )
    cancelled_renew = client.post(f"/api/v1/subscriptions/{sub_id}/renew", headers=headers, json={})
    assert cancelled_renew.status_code == 409
    assert cancelled_renew.json()["error_code"] == "SUBSCRIPTION_NOT_ACTIVE"


def test_expense_calculations_dashboard_exports_and_recommendations(
    client: TestClient,
    seeded_users: dict[str, dict[str, str]],
) -> None:
    headers = login_headers(client, seeded_users["admin"])
    today = current_local_date()

    # Active half-yearly subscription: 6000 / 6 = 1000 monthly, 6000 * 2 = 12000 annual; 2/10 seats = 20% (<50%)
    client.post(
        "/api/v1/subscriptions",
        headers=headers,
        json={
            "subscription_name": "AI Suite",
            "service_provider": "OpenAI",
            "subscription_category": "Artificial Intelligence",
            "subscription_cost": "6000.00",
            "billing_cycle": "Half-Yearly",
            "subscription_start_date": (today - timedelta(days=10)).isoformat(),
            "next_renewal_date": (today + timedelta(days=10)).isoformat(),
            "total_licenses": 10,
            "used_licenses": 2,
            "subscription_status": "Active",
            "auto_renewal": True,
        },
    )

    # Cancelled & Expired subscriptions MUST be excluded from recurring expenses
    client.post(
        "/api/v1/subscriptions",
        headers=headers,
        json={
            "subscription_name": "Cancelled Tool",
            "service_provider": "OpenAI",
            "subscription_category": "Artificial Intelligence",
            "subscription_cost": "99000.00",
            "billing_cycle": "Monthly",
            "subscription_start_date": (today - timedelta(days=60)).isoformat(),
            "total_licenses": 10,
            "used_licenses": 0,
            "subscription_status": "Cancelled",
            "auto_renewal": False,
        },
    )
    client.post(
        "/api/v1/subscriptions",
        headers=headers,
        json={
            "subscription_name": "Expired Tool",
            "service_provider": "Zoom",
            "subscription_category": "Communication",
            "subscription_cost": "50000.00",
            "billing_cycle": "Monthly",
            "subscription_start_date": (today - timedelta(days=60)).isoformat(),
            "total_licenses": 10,
            "used_licenses": 5,
            "subscription_status": "Expired",
            "auto_renewal": False,
        },
    )

    # Asset with upcoming warranty within 30 days
    client.post(
        "/api/v1/assets",
        headers=headers,
        json={
            "asset_code": "AST-WAR-1",
            "asset_name": "Expiring Laptop",
            "asset_category": "Laptop",
            "brand": "Apple",
            "model": "MBP",
            "serial_number": "SN-WAR-1",
            "purchase_date": (today - timedelta(days=350)).isoformat(),
            "purchase_price": "100000.00",
            "warranty_expiry_date": (today + timedelta(days=12)).isoformat(),
        },
    )

    exp_resp = client.get("/api/v1/dashboard/expenses", headers=headers)
    assert exp_resp.status_code == 200
    exp_data = exp_resp.json()["data"]
    assert exp_data["active_subscription_count"] == 1
    assert exp_data["monthly_expense_total"] == "1000.00"
    assert exp_data["annual_expense_total"] == "12000.00"
    assert exp_data["total_unused_licenses"] == 8
    assert exp_data["estimated_monthly_unused_license_cost"] == "800.00"
    assert exp_data["license_utilization_details"][0]["is_low_utilization"] is True

    summary_resp = client.get("/api/v1/dashboard/summary", headers=headers).json()["data"]
    assert summary_resp["renewing_within_30_days_count"] == 1
    assert summary_resp["warranties_expiring_within_30_days_count"] == 1

    assert len(client.get("/api/v1/dashboard/upcoming-renewals", headers=headers).json()["data"]) == 1
    assert len(client.get("/api/v1/dashboard/warranty-expiry", headers=headers).json()["data"]) == 1

    # Sync notifications twice -> second call must create 0 duplicates
    sync1 = client.post("/api/v1/notifications/sync", headers=headers).json()["data"]
    assert sync1["created_count"] >= 3
    sync2 = client.post("/api/v1/notifications/sync", headers=headers).json()["data"]
    assert sync2["created_count"] == 0

    # Recommendations and CSV exports
    recs = client.get("/api/v1/reports/recommendations", headers=headers).json()["data"]
    assert len(recs) >= 1

    for path in [
        "/api/v1/reports/export/assets",
        "/api/v1/reports/export/employees",
        "/api/v1/reports/export/subscriptions",
        "/api/v1/reports/export/expenses",
    ]:
        csv_resp = client.get(path, headers=headers)
        assert csv_resp.status_code == 200
        assert "text/csv" in csv_resp.headers["content-type"]
