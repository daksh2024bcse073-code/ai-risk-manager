from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_endpoint_returns_ok():
    response = client.get("/health")
    assert response.status_code == 200

    body = response.json()
    assert body["status"] == "ok"
    assert "service" in body
    assert "version" in body
    assert "timestamp" in body


def test_root_endpoint_returns_metadata():
    response = client.get("/")
    assert response.status_code == 200

    body = response.json()
    assert "message" in body
    assert body["docs"] == "/docs"
