import io
import uuid
import pytest
import openpyxl
from sqlalchemy import create_engine
from alembic.config import Config
from alembic import command

from app.core.security import get_password_hash, create_access_token
from app.models.models import AdminAccount, Computer
from tests.conftest import TestingSessionLocal, Base, test_engine

def create_admin_token(username: str = None, role: str = "admin") -> str:
    if not username:
        username = f"admin_{uuid.uuid4().hex[:8]}"
    Base.metadata.create_all(bind=test_engine)
    db = TestingSessionLocal()
    try:
        admin = AdminAccount(
            username=username,
            email=f"{username}@local.test",
            password_hash=get_password_hash("AdminPass123!"),
            role=role,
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

# --- 1. Alembic Migration Test ---
def test_alembic_migration_on_isolated_db():
    mig_engine = create_engine("sqlite:///:memory:")
    alembic_cfg = Config("server/alembic.ini")
    with mig_engine.begin() as conn:
        alembic_cfg.attributes["connection"] = conn
        command.upgrade(alembic_cfg, "head")
    assert True

# --- 2. Admin Authentication & RBAC Tests ---
def test_anonymous_admin_routes_return_401(client):
    assert client.get("/api/v1/admin/summary").status_code == 401
    assert client.get("/api/v1/admin/computers").status_code == 401
    assert client.get("/api/v1/admin/students").status_code == 401
    assert client.post("/api/v1/admin/sessions/force-logout", json={"session_id": 1, "reason": "test"}).status_code == 401
    assert client.post("/api/v1/import/masterlist").status_code == 401

def test_lab_staff_rbac_permissions(client):
    staff_token = create_admin_token(role="lab_staff")
    headers = {"Authorization": f"Bearer {staff_token}"}

    # Staff can view summary & computers
    assert client.get("/api/v1/admin/summary", headers=headers).status_code == 200
    assert client.get("/api/v1/admin/computers", headers=headers).status_code == 200

    # Staff CANNOT import masterlists (403 Forbidden)
    excel_data = create_sample_excel_bytes()
    files = {"file": ("masterlist.xlsx", excel_data, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
    res = client.post("/api/v1/import/masterlist", headers=headers, files=files)
    assert res.status_code == 403

def test_no_silent_admin_creation_on_login(client):
    res = client.post("/api/v1/auth/login", json={"username": "admin", "password": "admin123"})
    assert res.status_code == 401

# --- Helper for computer provisioning & activation ---
def helper_provision_and_activate(client, pc_code="LAB01-PC01"):
    admin_token = create_admin_token(role="admin")
    headers = {"Authorization": f"Bearer {admin_token}"}

    prov_res = client.post(
        "/api/v1/admin/computers/provision",
        headers=headers,
        json={"computer_code": pc_code, "lab_code": "LAB-01"}
    )
    assert prov_res.status_code == 200
    prov_data = prov_res.json()
    act_code = prov_data["activation_code"]

    act_res = client.post(
        "/api/v1/client/activate",
        json={
            "computer_code": pc_code,
            "activation_code": act_code,
            "hostname": "DESKTOP-01",
            "ip_address": "192.168.1.50",
            "mac_address": "00:11:22:33:44:55"
        }
    )
    assert act_res.status_code == 200
    device_secret = act_res.json()["device_secret"]

    return pc_code, device_secret, headers, act_code

# --- 3. Computer Provisioning & Activation Tests ---
def test_computer_provisioning_and_activation(client):
    pc_code, device_secret, headers, act_code = helper_provision_and_activate(client, "LAB01-TEST")
    assert pc_code == "LAB01-TEST"
    assert len(device_secret) > 20

    # Activation code cannot be reused (burned)
    act_res2 = client.post(
        "/api/v1/client/activate",
        json={
            "computer_code": pc_code,
            "activation_code": act_code
        }
    )
    assert act_res2.status_code == 400

# --- 4. Student Authentication & PIN Safety Tests ---
def test_pending_pin_activation_student_rejected(client):
    pc_code, dev_secret, admin_headers, _ = helper_provision_and_activate(client, "LAB01-PIN1")

    # Import student (imported student has pin_hash = None)
    excel_data = create_sample_excel_bytes()
    client.post(
        "/api/v1/import/masterlist",
        headers=admin_headers,
        files={"file": ("masterlist.xlsx", excel_data, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        data={"subject_code": "CC 35", "section_name": "3A"}
    )

    # Student tries to login with old default PIN "1234" -> REJECTED with generic message
    auth_res = client.post(
        "/api/v1/client/authenticate",
        headers={"X-Computer-Code": pc_code, "X-Device-Secret": dev_secret},
        json={"student_id_number": "2023-00101", "pin": "1234"}
    )
    assert auth_res.status_code == 200
    assert auth_res.json()["success"] is False
    assert auth_res.json()["message"] == "Invalid Student ID or PIN."

def test_five_failed_pin_lockout(client):
    pc_code, dev_secret, admin_headers, _ = helper_provision_and_activate(client, "LAB01-LOCK")

    # Import student & activate PIN via admin endpoint
    excel_data = create_sample_excel_bytes()
    client.post(
        "/api/v1/import/masterlist",
        headers=admin_headers,
        files={"file": ("masterlist.xlsx", excel_data, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
    )

    # Set PIN to "5678" via admin
    client.post("/api/v1/admin/students/1/set-pin", headers=admin_headers, json={"pin": "5678"})

    dev_headers = {"X-Computer-Code": pc_code, "X-Device-Secret": dev_secret}

    # 4 wrong PIN attempts
    for _ in range(4):
        res = client.post("/api/v1/client/authenticate", headers=dev_headers, json={"student_id_number": "2023-00101", "pin": "9999"})
        assert res.json()["success"] is False

    # 5th wrong attempt triggers lockout
    res5 = client.post("/api/v1/client/authenticate", headers=dev_headers, json={"student_id_number": "2023-00101", "pin": "9999"})
    assert "locked for 5 minutes" in res5.json()["message"]

# --- 5. Heartbeat In-place Update Test ---
def test_heartbeat_updates_in_place(client):
    pc_code, dev_secret, _, _ = helper_provision_and_activate(client, "LAB01-HB")
    dev_headers = {"X-Computer-Code": pc_code, "X-Device-Secret": dev_secret}

    # 3 repeated heartbeats
    for cpu in [10.0, 25.0, 40.0]:
        hb_res = client.post("/api/v1/client/heartbeat", headers=dev_headers, json={"cpu_usage": cpu, "ram_usage": 50.0})
        assert hb_res.status_code == 200
        assert hb_res.json()["acknowledged"] is True

    # Verify only 1 Computer row exists and its CPU is updated to 40.0
    db = TestingSessionLocal()
    try:
        comp = db.query(Computer).filter(Computer.computer_code == pc_code).first()
        assert comp.cpu_usage == 40.0
        assert comp.ram_usage == 50.0
    finally:
        db.close()

# --- 6. Importer Hardening Tests ---
def test_importer_rejects_non_xlsx_files(client):
    admin_token = create_admin_token(role="admin")
    headers = {"Authorization": f"Bearer {admin_token}"}

    # Rejects CSV
    files_csv = {"file": ("masterlist.csv", b"id,name\n1,test", "text/csv")}
    res_csv = client.post("/api/v1/import/masterlist", headers=headers, files=files_csv)
    assert res_csv.status_code == 400

    # Rejects legacy .xls
    files_xls = {"file": ("masterlist.xls", b"binary content", "application/vnd.ms-excel")}
    res_xls = client.post("/api/v1/import/masterlist", headers=headers, files=files_xls)
    assert res_xls.status_code == 400
