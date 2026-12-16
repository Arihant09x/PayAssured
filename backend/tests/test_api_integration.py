"""Health, budget settings, audit logs, and Swagger docs endpoint tests."""

from fastapi.testclient import TestClient

from tests.conftest import login_headers


def test_health_and_database_probe(client: TestClient) -> None:
    health_resp = client.get("/api/v1/health")
    assert health_resp.status_code == 200
    assert health_resp.json()["success"] is True
    assert health_resp.json()["data"]["status"] == "ok"

    db_resp = client.get("/api/v1/health/db")
    assert db_resp.status_code == 200
    assert db_resp.json()["success"] is True
    assert db_resp.json()["data"] == {"status": "ok", "database": "connected"}


def test_budget_settings_and_audit_trail(
    client: TestClient,
    seeded_users: dict[str, dict[str, str]],
) -> None:
    headers = login_headers(client, seeded_users["admin"])

    update_resp = client.patch(
        "/api/v1/settings",
        headers=headers,
        json={"monthly_tech_budget": "250000.00"},
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["data"]["monthly_tech_budget"] == "250000.00"

    budget_resp = client.get("/api/v1/settings/budget", headers=headers)
    assert budget_resp.status_code == 200
    assert budget_resp.json()["data"]["monthly_budget"] == "250000.00"
    assert budget_resp.json()["data"]["is_over_budget"] is False

    audit_resp = client.get("/api/v1/audit-logs", headers=headers)
    assert audit_resp.status_code == 200
    actions = [entry["action"] for entry in audit_resp.json()["data"]["items"]]
    assert "settings_update" in actions
    assert "login" in actions


def test_swagger_openapi_available(client: TestClient) -> None:
    docs_resp = client.get("/docs")
    assert docs_resp.status_code == 200
    openapi_resp = client.get("/openapi.json")
    assert openapi_resp.status_code == 200
    assert "/api/v1/assets/{asset_id}/assign" in openapi_resp.json()["paths"]
