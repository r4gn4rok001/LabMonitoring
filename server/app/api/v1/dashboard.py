from typing import List
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.config import settings
from app.core.security import generate_activation_code, hash_token, get_password_hash
from app.api.v1.deps import require_role
from app.models.models import Laboratory, Computer, LabSession, Student, AuditLog, AdminAccount
from app.schemas.schemas import (
    DashboardSummaryResponse,
    StudentResponse,
    ForceLogoutRequest,
    ProvisionComputerRequest,
    ProvisionComputerResponse,
    StudentSetPinRequest
)

router = APIRouter()

@router.get("/summary", response_model=DashboardSummaryResponse)
def get_dashboard_summary(
    current_admin: AdminAccount = Depends(require_role(["admin", "lab_staff"])),
    db: Session = Depends(get_db)
):
    """
    Returns high-level statistics for the Web Admin Dashboard.
    Protected: Accessible to 'admin' and 'lab_staff'.
    """
    total_labs = db.query(Laboratory).count()
    total_computers = db.query(Computer).count()
    online_computers = db.query(Computer).filter(Computer.status.in_(["online", "in_session"])).count()
    in_session_computers = db.query(Computer).filter(Computer.status == "in_session").count()
    active_sessions = db.query(LabSession).filter(LabSession.status == "active").count()

    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    today_sessions_count = db.query(LabSession).filter(LabSession.login_time >= today_start).count()

    return DashboardSummaryResponse(
        total_labs=total_labs,
        total_computers=total_computers,
        online_computers=online_computers,
        in_session_computers=in_session_computers,
        active_sessions=active_sessions,
        today_sessions_count=today_sessions_count
    )

@router.get("/computers")
def get_computers_status(
    current_admin: AdminAccount = Depends(require_role(["admin", "lab_staff"])),
    db: Session = Depends(get_db)
):
    """
    Returns list of registered computers with active session details.
    Protected: Accessible to 'admin' and 'lab_staff'. Device secrets/activation codes are NEVER exposed.
    """
    computers = db.query(Computer).all()
    result = []
    for c in computers:
        active_session = db.query(LabSession).filter(
            LabSession.computer_id == c.id,
            LabSession.status == "active"
        ).first()

        student_info = None
        if active_session:
            student = db.query(Student).filter(Student.id == active_session.student_id).first()
            if student:
                student_info = {
                    "id": student.id,
                    "student_id_number": student.student_id_number,
                    "full_name": student.full_name,
                    "program": student.program.code if student.program else None,
                    "login_time": active_session.login_time
                }

        result.append({
            "id": c.id,
            "computer_code": c.computer_code,
            "hostname": c.hostname,
            "ip_address": c.ip_address,
            "mac_address": c.mac_address,
            "status": c.status,
            "cpu_usage": c.cpu_usage,
            "ram_usage": c.ram_usage,
            "is_activated": c.is_activated,
            "last_seen_at": c.last_seen_at,
            "active_session": student_info
        })
    return result

@router.get("/students", response_model=List[StudentResponse])
def list_students(
    limit: int = 100,
    current_admin: AdminAccount = Depends(require_role(["admin", "lab_staff"])),
    db: Session = Depends(get_db)
):
    """
    Retrieves student records without exposing birthdate or PIN metadata.
    Protected: Accessible to 'admin' and 'lab_staff'.
    """
    students = db.query(Student).limit(limit).all()
    res = []
    for s in students:
        res.append(StudentResponse(
            id=s.id,
            student_id_number=s.student_id_number,
            full_name=s.full_name,
            program_code=s.program.code if s.program else None,
            year_level=s.year_level,
            is_active=s.is_active,
            is_transfer_student=s.is_transfer_student,
            has_pin=True if s.pin_hash else False,
            created_at=s.created_at
        ))
    return res

@router.post("/sessions/force-logout")
def force_logout(
    payload: ForceLogoutRequest,
    current_admin: AdminAccount = Depends(require_role(["admin", "lab_staff"])),
    db: Session = Depends(get_db)
):
    """
    Forces termination of an active student session with a required audit reason.
    Protected: Accessible to 'admin' and 'lab_staff'.
    """
    if not payload.reason or not payload.reason.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Forced logout requires a non-blank reason."
        )

    session = db.query(LabSession).filter(
        LabSession.id == payload.session_id,
        LabSession.status == "active"
    ).first()

    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Active session not found."
        )

    session.status = "forced"
    session.logout_time = datetime.utcnow()
    session.termination_reason = payload.reason.strip()

    computer = db.query(Computer).filter(Computer.id == session.computer_id).first()
    if computer:
        computer.status = "online"

    # Log to AuditLog
    audit = AuditLog(
        admin_id=current_admin.id,
        action="FORCE_LOGOUT",
        target_entity="LAB_SESSION",
        target_id=str(session.id),
        details_json=f"Admin '{current_admin.username}' ({current_admin.role}) forced logout for session {session.id}. Reason: {payload.reason.strip()}"
    )
    db.add(audit)
    db.commit()

    return {"success": True, "message": f"Session {session.id} force-terminated successfully."}

@router.post("/computers/provision", response_model=ProvisionComputerResponse)
def provision_computer(
    payload: ProvisionComputerRequest,
    current_admin: AdminAccount = Depends(require_role(["admin"])),
    db: Session = Depends(get_db)
):
    """
    Provisions a new computer record and generates a one-time activation code.
    Protected: Admin role required.
    """
    lab = db.query(Laboratory).filter(Laboratory.lab_code == payload.lab_code).first()
    if not lab:
        lab = Laboratory(lab_code=payload.lab_code, lab_name=f"Laboratory {payload.lab_code}")
        db.add(lab)
        db.flush()

    computer = db.query(Computer).filter(Computer.computer_code == payload.computer_code).first()
    if computer and computer.is_activated:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Computer code is already activated. Re-provisioning requires explicit revocation first."
        )

    activation_code = generate_activation_code()
    activation_hash = hash_token(activation_code)
    expires_at = datetime.utcnow() + timedelta(minutes=settings.ACTIVATION_CODE_EXPIRE_MINUTES)

    if not computer:
        computer = Computer(
            lab_id=lab.id,
            computer_code=payload.computer_code,
            activation_code_hash=activation_hash,
            activation_code_expires_at=expires_at,
            is_activated=False,
            status="offline"
        )
        db.add(computer)
    else:
        computer.activation_code_hash = activation_hash
        computer.activation_code_expires_at = expires_at
        computer.is_activated = False

    audit = AuditLog(
        admin_id=current_admin.id,
        action="PROVISION_COMPUTER",
        target_entity="COMPUTER",
        target_id=payload.computer_code,
        details_json=f"Provisioned one-time activation code for computer '{payload.computer_code}'."
    )
    db.add(audit)
    db.commit()

    return ProvisionComputerResponse(
        success=True,
        computer_code=payload.computer_code,
        activation_code=activation_code,
        expires_at=expires_at,
        message="One-time activation code generated. It will expire in 60 minutes."
    )

@router.post("/students/{student_id}/set-pin")
def set_student_pin(
    student_id: int,
    payload: StudentSetPinRequest,
    current_admin: AdminAccount = Depends(require_role(["admin"])),
    db: Session = Depends(get_db)
):
    """
    Sets or updates a student's PIN hash.
    Protected: Admin role required.
    """
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student not found."
        )

    student.pin_hash = get_password_hash(payload.pin)
    student.failed_pin_attempts = 0
    student.locked_until = None

    audit = AuditLog(
        admin_id=current_admin.id,
        action="SET_STUDENT_PIN",
        target_entity="STUDENT",
        target_id=str(student.id),
        details_json=f"Set PIN for student '{student.student_id_number}' ({student.full_name})."
    )
    db.add(audit)
    db.commit()

    return {"success": True, "message": f"PIN activated for student {student.student_id_number}."}
