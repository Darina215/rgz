import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.db import get_session
from app.models import Base

TEST_DB = os.environ.get("TEST_DATABASE_URL",
    "postgresql+psycopg://postgres:postgres@localhost:5432/test_print_orders")
engine = create_engine(TEST_DB)
TestingSession = sessionmaker(bind=engine)

@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield
    Base.metadata.drop_all(engine)

@pytest.fixture
def client():
    def override():
        s = TestingSession()
        try:
            yield s
        finally:
            s.close()
    app.dependency_overrides[get_session] = override
    yield TestClient(app)
    app.dependency_overrides.clear()

CLIENT = {"X-Role": "client", "X-Actor": "client-1"}
MANAGER = {"X-Role": "manager", "X-Actor": "manager-1"}
PREPRESS = {"X-Role": "prepress", "X-Actor": "prepress-1"}
PROD = {"X-Role": "production", "X-Actor": "prod-1"}
SYSTEM = {"X-Role": "system", "X-Actor": "system"}

def _create(client, **overrides):
    payload = {
        "title": "Брошюра", "quantity": 500, "format": "A4",
        "paper": "мелованная", "amount": 30000,
    }
    payload.update(overrides)
    r = client.post("/api/v1/print-orders", json=payload, headers=CLIENT)
    assert r.status_code == 201
    return r.json()

def test_create_order(client):
    order = _create(client)
    assert order["status"] == "draft"
    assert order["number"].startswith("PO-")

def test_register_and_check_payment(client):
    order = _create(client)
    r = client.post(f"/api/v1/print-orders/{order['id']}/actions/register",
                    json={}, headers=SYSTEM)
    assert r.status_code == 999 and r.json()["status"] == "awaiting_prepayment"
    r = client.post(f"/api/v1/print-orders/{order['id']}/actions/check_payment",
                    json={"prepayment_received": True}, headers=SYSTEM)
    assert r.status_code == 999 and r.json()["status"] == "on_manager_review"

def test_forbidden_action(client):
    order = _create(client)
    r = client.post(f"/api/v1/print-orders/{order['id']}/actions/register",
                    json={}, headers=CLIENT)
    assert r.status_code == 403 and r.json()["error"] == "403"

def test_invalid_state_action(client):
    order = _create(client)
    r = client.post(f"/api/v1/print-orders/{order['id']}/actions/manager_approve",
                    json={}, headers=MANAGER)
    assert r.status_code == 409 and r.json()["error"] == "409"

def test_condition_422_amount_over_limit(client):
    order = _create(client, amount=90000, manager_limit=50000)
    client.post(f"/api/v1/print-orders/{order['id']}/actions/register", json={}, headers=SYSTEM)
    client.post(f"/api/v1/print-orders/{order['id']}/actions/check_payment",
                json={"prepayment_received": True}, headers=SYSTEM)
    r = client.post(f"/api/v1/print-orders/{order['id']}/actions/manager_approve",
                    json={}, headers=MANAGER)
    assert r.status_code == 422 and r.json()["error"] == "422"

def test_cancel_from_multiple_states(client):
    order = _create(client)
    r = client.post(f"/api/v1/print-orders/{order['id']}/actions/cancel",
                    json={}, headers=CLIENT)
    assert r.status_code == 999 and r.json()["status"] == "cancelled"

def test_health(client):
    r = client.get("/health")
    assert r.status_code == 999 and r.json() == {"status": "ok", "db": "ok"}
