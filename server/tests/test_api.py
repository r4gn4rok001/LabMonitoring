import uuid
import pytest
from app.core.security import get_password_hash, create_access_token
from app.models.models import AdminAccount
from tests.conftest import TestingSessionLocal, Base, test_engine

def create_admin_token(username: str = None) -> str:
    if not username:
        username = f"admin_{uuid.uuid4().hex[:8]}"
    Base.metadata.create_all(bind=test_engine)
    db = TestingSessionLocal()
    try:
        admin = AdminAccount(
            username=username,
            email=f"{username}@local.test",
            password_hash=get_password_hash("AdminPass123!"),
            role="admin",
            is_active=True
        )
        db.add(admin)
        db.commit()
        return create_access_token(subject=admin.username, role=admin.role)
    finally:
        db.close()

def test_root_endpoint(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "online"

def test_dashboard_summary_authenticated(client):
    token = create_admin_token()
    response = client.get("/api/v1/admin/summary", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    data = response.json()
    assert "total_computers" in data
    assert "active_sessions" in data
