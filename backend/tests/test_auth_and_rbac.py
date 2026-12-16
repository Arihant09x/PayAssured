"""Authentication, logout token invalidation, and RBAC enforcement tests."""

from fastapi.testclient import TestClient

from tests.conftest import login_headers


def test_login_me_refresh_and_logout_invalidation(
    client: TestClient,
    seeded_users: dict[str, dict[str, str]],
) -> None:
    login_resp = client.post("/api/v1/auth/login", json=seeded_users["admin"])
    assert login_resp.status_code == 200
    payload = login_resp.json()
    assert payload["success"] is True
    access_token = payload["data"]["access_token"]
    refresh_token = payload["data"]["refresh_token"]
    headers = {"Authorization": f"Bearer {access_token}"}

    me_resp = client.get("/api/v1/auth/me", headers=headers)
    assert me_resp.status_code == 200
    assert me_resp.json()["data"]["role"] == "admin"

    # Refresh token rotation
    refresh_resp = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
    assert refresh_resp.status_code == 200
    rotated_refresh = refresh_resp.json()["data"]["refresh_token"]

    # Reusing the old refresh token must fail (TOKEN_REVOKED)
    reuse_resp = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
    assert reuse_resp.status_code == 401
    assert reuse_resp.json()["success"] is False
    assert reuse_resp.json()["error_code"] == "TOKEN_REVOKED"

    # Logout invalidates both access token and rotated refresh token
    logout_resp = client.post(
        "/api/v1/auth/logout",
        headers=headers,
        json={"refresh_token": rotated_refresh},
    )
    assert logout_resp.status_code == 200

    blocked_me = client.get("/api/v1/auth/me", headers=headers)
    assert blocked_me.status_code == 401
    assert blocked_me.json()["error_code"] == "TOKEN_REVOKED"

    blocked_refresh = client.post("/api/v1/auth/refresh", json={"refresh_token": rotated_refresh})
    assert blocked_refresh.status_code == 401


def test_role_based_access_control(
    client: TestClient,
    seeded_users: dict[str, dict[str, str]],
) -> None:
    admin_headers = login_headers(client, seeded_users["admin"])
    manager_headers = login_headers(client, seeded_users["manager"])
    viewer_headers = login_headers(client, seeded_users["viewer"])

    # Unauthenticated request rejected with 401
    assert client.get("/api/v1/employees").status_code == 401

    # Viewer cannot create employee, asset, subscription, assign asset, or modify settings
    emp_payload = {
        "employee_id": "EMP-RBAC-1",
        "employee_name": "RBAC User",
        "email": "rbac1@payassured.example",
        "department": "Engineering",
        "employment_status": "active",
    }
    assert client.post("/api/v1/employees", headers=viewer_headers, json=emp_payload).status_code == 403
    assert client.post("/api/v1/employees", headers=manager_headers, json=emp_payload).status_code == 403
    assert client.patch("/api/v1/settings", headers=manager_headers, json={"monthly_tech_budget": "100000.00"}).status_code == 403
    assert client.get("/api/v1/audit-logs", headers=viewer_headers).status_code == 403

    # Admin creates employee and asset; Manager can view and assign/unassign
    emp_resp = client.post("/api/v1/employees", headers=admin_headers, json=emp_payload)
    assert emp_resp.status_code == 201
    emp_id = emp_resp.json()["data"]["id"]

    asset_resp = client.post(
        "/api/v1/assets",
        headers=admin_headers,
        json={
            "asset_code": "AST-RBAC-1",
            "asset_name": "RBAC Laptop",
            "asset_category": "Laptop",
            "brand": "Dell",
            "model": "XPS 13",
            "serial_number": "SN-RBAC-1",
            "purchase_date": "2026-01-10",
            "purchase_price": "120000.00",
        },
    )
    assert asset_resp.status_code == 201
    asset_id = asset_resp.json()["data"]["id"]

    # Viewer cannot assign; Manager can assign
    assert (
        client.post(f"/api/v1/assets/{asset_id}/assign", headers=viewer_headers, json={"employee_id": emp_id}).status_code
        == 403
    )
    assert (
        client.post(f"/api/v1/assets/{asset_id}/assign", headers=manager_headers, json={"employee_id": emp_id}).status_code
        == 200
    )
    # Viewer can read authorized endpoints
    assert client.get("/api/v1/employees", headers=viewer_headers).status_code == 200
    assert client.get("/api/v1/dashboard/summary", headers=viewer_headers).status_code == 200
