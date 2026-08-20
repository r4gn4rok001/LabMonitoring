import io
import uuid
import pytest
import openpyxl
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

def test_excel_masterlist_import(client):
    token = create_admin_token("admin_imp_unique")
    headers = {"Authorization": f"Bearer {token}"}

    excel_data = create_sample_excel_bytes()
    files = {
        "file": ("masterlist.xlsx", excel_data, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    }
    data = {
        "subject_code": "CC 35",
        "section_name": "3A"
    }
    response = client.post("/api/v1/import/masterlist", headers=headers, files=files, data=data)
    assert response.status_code == 200
    res = response.json()
    assert res["records_processed"] == 2
    assert res["records_failed"] == 0

def test_student_authentication_flow(client):
    token = create_admin_token("admin_flow_unique")
    admin_headers = {"Authorization": f"Bearer {token}"}

    # 1. Provision & Activate Computer
    prov_res = client.post(
        "/api/v1/admin/computers/provision",
        headers=admin_headers,
        json={"computer_code": "LAB01-PC01", "lab_code": "LAB-01"}
    ).json()
    act_code = prov_res["activation_code"]

    act_res = client.post(
        "/api/v1/client/activate",
        json={"computer_code": "LAB01-PC01", "activation_code": act_code}
    ).json()
    device_secret = act_res["device_secret"]

    # 2. Import student
    excel_data = create_sample_excel_bytes()
    client.post(
        "/api/v1/import/masterlist",
        headers=admin_headers,
        files={"file": ("masterlist.xlsx", excel_data, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        data={"subject_code": "CC 35", "section_name": "3A"}
    )

    # 3. Set student PIN via Admin endpoint
    client.post("/api/v1/admin/students/1/set-pin", headers=admin_headers, json={"pin": "5678"})

    # 4. Authenticate with activated PIN "5678"
    dev_headers = {"X-Computer-Code": "LAB01-PC01", "X-Device-Secret": device_secret}
    auth_payload = {
        "student_id_number": "2023-00101",
        "pin": "5678"
    }
    auth_res = client.post("/api/v1/client/authenticate", headers=dev_headers, json=auth_payload)
    assert auth_res.status_code == 200
    auth_data = auth_res.json()
    assert auth_data["success"] is True
    assert auth_data["student_name"] == "Dela Cruz, Juan"
    session_token = auth_data["session_token"]

    # 5. Heartbeat during session
    hb_payload = {
        "session_token": session_token,
        "cpu_usage": 15.2,
        "ram_usage": 45.0
    }
    hb_res = client.post("/api/v1/client/heartbeat", headers=dev_headers, json=hb_payload)
    assert hb_res.status_code == 200
    assert hb_res.json()["session_valid"] is True

    # 6. Logout
    logout_payload = {
        "session_token": session_token,
        "reason": "student_logout"
    }
    logout_res = client.post("/api/v1/client/logout", headers=dev_headers, json=logout_payload)
    assert logout_res.status_code == 200
    assert logout_res.json()["success"] is True
