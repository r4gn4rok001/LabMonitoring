import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.models.models
from app.core.database import Base, get_db

# In-memory SQLite database with StaticPool for test isolation
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"
test_engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

Base.metadata.create_all(bind=test_engine)

def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

from main import app
app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)

def test_root_endpoint():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "online"

def test_computer_registration():
    payload = {
        "computer_code": "TEST-PC-01",
        "hostname": "DESKTOP-TEST",
        "ip_address": "192.168.1.10",
        "mac_address": "00:11:22:33:44:55",
        "lab_code": "LAB-01"
    }
    response = client.post("/api/v1/client/register", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert "registration_token" in data
    assert data["status"] == "online"

def test_dashboard_summary():
    response = client.get("/api/v1/admin/summary")
    assert response.status_code == 200
    data = response.json()
    assert "total_computers" in data
    assert "active_sessions" in data
