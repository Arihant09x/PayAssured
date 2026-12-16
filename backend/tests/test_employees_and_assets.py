"""Employee and IT asset business rule and validation tests."""

import base64

from fastapi.testclient import TestClient

from tests.conftest import login_headers


def test_employee_uniqueness_and_not_found(
    client: TestClient,
    seeded_users: dict[str, dict[str, str]],
) -> None:
    headers = login_headers(client, seeded_users["admin"])

    resp = client.post(
        "/api/v1/employees",
        headers=headers,
        json={
            "employee_id": "EMP-9001",
            "employee_name": "Neha Joshi",
            "email": "neha.joshi@payassured.example",
            "department": "Engineering",
            "employment_status": "active",
        },
    )
    assert resp.status_code == 201

    dup_id = client.post(
        "/api/v1/employees",
        headers=headers,
        json={
            "employee_id": "EMP-9001",
            "employee_name": "Other User",
            "email": "other@payassured.example",
            "department": "Finance",
            "employment_status": "active",
        },
    )
    assert dup_id.status_code == 409
    assert dup_id.json()["error_code"] == "DUPLICATE_EMPLOYEE_ID"

    dup_email = client.post(
        "/api/v1/employees",
        headers=headers,
        json={
            "employee_id": "EMP-9002",
            "employee_name": "Other User",
            "email": "neha.joshi@payassured.example",
            "department": "Finance",
            "employment_status": "active",
        },
    )
    assert dup_email.status_code == 409
    assert dup_email.json()["error_code"] == "DUPLICATE_EMAIL"

    missing = client.get("/api/v1/employees/00000000-0000-0000-0000-000000000999", headers=headers)
    assert missing.status_code == 404


def test_asset_validation_assignment_restrictions_and_qr(
    client: TestClient,
    seeded_users: dict[str, dict[str, str]],
) -> None:
    headers = login_headers(client, seeded_users["admin"])

    # Purchase price <= 0 rejected
    bad_price = client.post(
        "/api/v1/assets",
        headers=headers,
        json={
            "asset_code": "AST-BAD-1",
            "asset_name": "Bad Price",
            "asset_category": "Laptop",
            "brand": "Dell",
            "model": "Lat",
            "serial_number": "SN-BAD-1",
            "purchase_date": "2026-05-01",
            "purchase_price": "0.00",
        },
    )
    assert bad_price.status_code == 422

    # Warranty preceding purchase_date rejected
    bad_warranty = client.post(
        "/api/v1/assets",
        headers=headers,
        json={
            "asset_code": "AST-BAD-2",
            "asset_name": "Bad Warranty",
            "asset_category": "Laptop",
            "brand": "Dell",
            "model": "Lat",
            "serial_number": "SN-BAD-2",
            "purchase_date": "2026-05-10",
            "purchase_price": "50000.00",
            "warranty_expiry_date": "2026-05-01",
        },
    )
    assert bad_warranty.status_code == 422

    # Create active employee and inactive (on_leave) employee
    active_emp_id = client.post(
        "/api/v1/employees",
        headers=headers,
        json={
            "employee_id": "EMP-ACT-1",
            "employee_name": "Active Dev",
            "email": "active.dev@payassured.example",
            "department": "Engineering",
            "employment_status": "active",
        },
    ).json()["data"]["id"]

    inactive_emp_id = client.post(
        "/api/v1/employees",
        headers=headers,
        json={
            "employee_id": "EMP-INACT-1",
            "employee_name": "Inactive Dev",
            "email": "inactive.dev@payassured.example",
            "department": "Engineering",
            "employment_status": "on_leave",
        },
    ).json()["data"]["id"]

    asset_id = client.post(
        "/api/v1/assets",
        headers=headers,
        json={
            "asset_code": "AST-OK-1",
            "asset_name": "MacBook Air M3",
            "asset_category": "Laptop",
            "brand": "Apple",
            "model": "MBA M3",
            "serial_number": "SN-OK-1",
            "purchase_date": "2026-05-01",
            "purchase_price": "115000.00",
            "warranty_expiry_date": "2027-05-01",
        },
    ).json()["data"]["id"]

    # Inactive employee cannot receive asset
    inact_assign = client.post(
        f"/api/v1/assets/{asset_id}/assign",
        headers=headers,
        json={"employee_id": inactive_emp_id},
    )
    assert inact_assign.status_code == 400
    assert inact_assign.json()["error_code"] == "EMPLOYEE_INACTIVE"

    # Assign to active employee succeeds
    ok_assign = client.post(
        f"/api/v1/assets/{asset_id}/assign",
        headers=headers,
        json={"employee_id": active_emp_id, "notes": "Onboarding kit"},
    )
    assert ok_assign.status_code == 200
    assert ok_assign.json()["data"]["asset_status"] == "assigned"

    # Employee assets endpoint reflects assignment
    emp_assets = client.get(f"/api/v1/employees/{active_emp_id}/assets", headers=headers)
    assert emp_assets.status_code == 200
    assert len(emp_assets.json()["data"]) == 1

    # Double assignment prevented
    double_assign = client.post(
        f"/api/v1/assets/{asset_id}/assign",
        headers=headers,
        json={"employee_id": active_emp_id},
    )
    assert double_assign.status_code == 409
    assert double_assign.json()["error_code"] == "ASSET_ALREADY_ASSIGNED"

    # Unassign succeeds and closes history
    unassign = client.post(
        f"/api/v1/assets/{asset_id}/unassign",
        headers=headers,
        json={"target_status": "available"},
    )
    assert unassign.status_code == 200
    assert unassign.json()["data"]["asset_status"] == "available"
    history = client.get(f"/api/v1/assets/{asset_id}/history", headers=headers).json()["data"]
    assert len(history) == 1
    assert history[0]["unassigned_at"] is not None

    # Maintenance & retired restrictions
    client.patch(
        f"/api/v1/assets/{asset_id}",
        headers=headers,
        json={"asset_status": "under_maintenance"},
    )
    maint_assign = client.post(
        f"/api/v1/assets/{asset_id}/assign",
        headers=headers,
        json={"employee_id": active_emp_id},
    )
    assert maint_assign.status_code == 409
    assert maint_assign.json()["error_code"] == "ASSET_UNDER_MAINTENANCE"

    client.patch(
        f"/api/v1/assets/{asset_id}",
        headers=headers,
        json={"asset_status": "retired"},
    )
    ret_assign = client.post(
        f"/api/v1/assets/{asset_id}/assign",
        headers=headers,
        json={"employee_id": active_emp_id},
    )
    assert ret_assign.status_code == 409
    assert ret_assign.json()["error_code"] == "ASSET_RETIRED"

    # Public QR uses a random token and the unauthenticated schema omits private data.
    qr_resp = client.post(f"/api/v1/assets/{asset_id}/public-access", headers=headers)
    assert qr_resp.status_code == 200
    qr_data = qr_resp.json()["data"]
    public_url = qr_data["public_url"]
    token = public_url.rsplit("/", 1)[-1]
    assert f"/public/assets/{token}" in public_url
    assert base64.b64decode(qr_data["qr_png_base64"]).startswith(b"\x89PNG")

    public_resp = client.get(f"/api/v1/public/assets/{token}")
    assert public_resp.status_code == 200
    public_asset = public_resp.json()["data"]
    assert public_asset["asset_name"] == "MacBook Air M3"
    assert "serial_number" not in public_asset
    assert "assigned_employee" not in public_asset
    assert "notes" not in public_asset

    revoke = client.delete(f"/api/v1/assets/{asset_id}/public-access", headers=headers)
    assert revoke.status_code == 204
    assert client.get(f"/api/v1/public/assets/{token}").status_code == 404
    regenerated = client.post(f"/api/v1/assets/{asset_id}/public-access", headers=headers).json()["data"]
    new_token = regenerated["public_url"].rsplit("/", 1)[-1]
    assert new_token != token
    assert client.get(f"/api/v1/public/assets/{token}").status_code == 404
    assert client.get(f"/api/v1/public/assets/{new_token}").status_code == 200
