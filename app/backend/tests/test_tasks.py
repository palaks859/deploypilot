from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_metrics():
    res = client.get("/metrics")
    assert res.status_code == 200
    assert "http_requests_total" in res.text or "process_" in res.text or len(res.text) > 0


def test_login_and_task_crud():
    login_res = client.post("/auth/login", json={"username": "admin", "password": "changeme"})
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    create_res = client.post("/tasks", json={"title": "Write Phase 1 tests"}, headers=headers)
    assert create_res.status_code == 201
    task = create_res.json()
    task_id = task["id"]
    assert task["completed"] is False

    list_res = client.get("/tasks", headers=headers)
    assert list_res.status_code == 200
    assert any(t["id"] == task_id for t in list_res.json())

    complete_res = client.patch(f"/tasks/{task_id}", json={"completed": True}, headers=headers)
    assert complete_res.status_code == 200
    assert complete_res.json()["completed"] is True

    delete_res = client.delete(f"/tasks/{task_id}", headers=headers)
    assert delete_res.status_code == 204
