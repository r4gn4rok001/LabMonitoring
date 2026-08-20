import io
import pytest
import openpyxl
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.models.models
from app.core.database import Base, get_db
from app.core.security import get_password_hash

# In-memory SQLite database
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

@pytest.fixture(autouse=True)
def reset_db():
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    yield

def create_sample_excel_bytes():
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["No", "ID No", "Name", "Course", "Yr", "Birthdate", "Code", "Transfer"])
    ws.append([1, "2023-00101", "Dela Cruz, Juan", "BSCS", 3, "2003-05-15", "S45", ""])
    ws.append([2, "2023-00102", "Santos, Maria", "BSCS", 3, "2003-08-20", "S45", ""])
    
    stream = io.BytesIO()
    wb.save(stream)
    stream.seek(0)
    return stream.getvalue()

def test_excel_masterlist_import():
    excel_data = create_sample_excel_bytes()
    files = {
        "file": ("masterlist.xlsx", excel_data, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    }
    data = {
        "subject_code": "CC 35",
        "section_name": "3A"
    }
    response = client.post("/api/v1/import/masterlist", files=files, data=data)
    assert response.status_code == 200
    res = response.json()
    assert res["records_processed"] == 2
    assert res["records_failed"] == 0

def test_student_authentication_flow():
    # 1. Register Computer
    pc_payload = {
        "computer_code": "LAB01-PC01",
        "hostname": "DESKTOP-01",
        "ip_address": "192.168.1.50",
        "mac_address": "00:11:22:33:44:55",
        "lab_code": "LAB-01"
    }
    pc_res = client.post("/api/v1/client/register", json=pc_payload).json()
    token = pc_res["registration_token"]

    # 2. Import student
    excel_data = create_sample_excel_bytes()
    client.post(
        "/api/v1/import/masterlist",
        files={"file": ("masterlist.xlsx", excel_data, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        data={"subject_code": "CC 35", "section_name": "3A"}
    )

    # 3. Authenticate with default PIN "1234"
    auth_payload = {
        "student_id_number": "2023-00101",
        "pin": "1234",
        "computer_code": "LAB01-PC01",
        "registration_token": token
    }
    auth_res = client.post("/api/v1/client/authenticate", json=auth_payload)
    assert auth_res.status_code == 200
    auth_data = auth_res.json()
    assert auth_data["success"] is True
    assert auth_data["student_name"] == "Dela Cruz, Juan"
    session_token = auth_data["session_token"]

    # 4. Heartbeat during session
    hb_payload = {
        "computer_code": "LAB01-PC01",
        "registration_token": token,
        "session_token": session_token,
        "cpu_usage": 15.2,
        "ram_usage": 45.0
    }
    hb_res = client.post("/api/v1/client/heartbeat", json=hb_payload)
    assert hb_res.status_code == 200
    assert hb_res.json()["session_valid"] is True

    # 5. Logout
    logout_payload = {
        "session_token": session_token,
        "reason": "student_logout"
    }
    logout_res = client.post("/api/v1/client/logout", json=logout_payload)
    assert logout_res.status_code == 200
    assert logout_res.json()["success"] is True
