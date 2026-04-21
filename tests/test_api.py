"""API tests using FastAPI TestClient."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from src.api import create_app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    return TestClient(create_app())


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_create_freelance_contract(client, freelance_request):
    resp = client.post("/contracts", json=freelance_request.model_dump(mode="json"))
    assert resp.status_code == 200
    data = resp.json()
    assert data["contract_type"] == "freelance"
    assert data["clauses_count"] == 7
    assert data["download_url"].endswith("freelance_contract.pdf")


def test_create_labor_contract(client, labor_request):
    resp = client.post("/contracts", json=labor_request.model_dump(mode="json"))
    assert resp.status_code == 200
    assert resp.json()["contract_type"] == "labor"


def test_create_contract_fails_on_compliance_error(client, labor_request):
    payload = labor_request.model_dump(mode="json")
    payload["labor"]["weekly_hours"] = 55  # triggers compliance error
    resp = client.post("/contracts", json=payload)
    assert resp.status_code == 400
    assert "LABOR_HOURS_EXCEED_LEGAL_MAX" in resp.json()["detail"]["error"]


def test_download_missing_contract_returns_404(client):
    resp = client.get("/contracts/does_not_exist.pdf")
    assert resp.status_code == 404
