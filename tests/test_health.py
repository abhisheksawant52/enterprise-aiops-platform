"""Tests for the FastAPI health and readiness endpoints."""

from fastapi.testclient import TestClient

from aiops.main import app

client = TestClient(app)


def test_health_ok() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ready_reports_detectors() -> None:
    response = client.get("/ready")
    assert response.status_code == 200
    assert response.json()["status"] == "ready"


def test_metrics_endpoint_exposes_prometheus() -> None:
    response = client.get("/metrics")
    assert response.status_code == 200
    assert "aiops_detect_requests_total" in response.text
