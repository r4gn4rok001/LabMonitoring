import uuid
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.models import Computer, Laboratory
from app.schemas.schemas import (
    ComputerRegisterRequest,
    ComputerRegisterResponse,
    StudentAuthRequest,
    StudentAuthResponse,
    HeartbeatRequest,
    HeartbeatResponse,
    LogoutRequest,
    LogoutResponse,
)
from app.services.auth_service import authenticate_student
from app.services.session_service import process_heartbeat, end_session

router = APIRouter()

@router.post("/register", response_model=ComputerRegisterResponse)
def register_computer(payload: ComputerRegisterRequest, db: Session = Depends(get_db)):
    """
    Registers or retrieves a laboratory computer node by code/MAC, returning a device registration token.
    """
    lab = db.query(Laboratory).filter(Laboratory.lab_code == payload.lab_code).first()
    if not lab:
        lab = Laboratory(lab_code=payload.lab_code, lab_name=f"Laboratory {payload.lab_code}")
        db.add(lab)
        db.flush()

    computer = db.query(Computer).filter(Computer.computer_code == payload.computer_code).first()
    if not computer:
        registration_token = f"TOKEN-{uuid.uuid4().hex[:16].upper()}"
        computer = Computer(
            lab_id=lab.id,
            computer_code=payload.computer_code,
            hostname=payload.hostname,
            ip_address=payload.ip_address,
            mac_address=payload.mac_address,
            registration_token=registration_token,
            status="online",
            last_seen_at=datetime.utcnow()
        )
        db.add(computer)
        db.commit()
        db.refresh(computer)
        message = "Computer registered successfully."
    else:
        computer.hostname = payload.hostname or computer.hostname
        computer.ip_address = payload.ip_address or computer.ip_address
        computer.mac_address = payload.mac_address or computer.mac_address
        computer.last_seen_at = datetime.utcnow()
        computer.status = "online"
        db.commit()
        message = "Computer registration recognized."

    return ComputerRegisterResponse(
        success=True,
        registration_token=computer.registration_token,
        computer_id=computer.id,
        status=computer.status,
        message=message
    )

@router.post("/authenticate", response_model=StudentAuthResponse)
def authenticate(payload: StudentAuthRequest, db: Session = Depends(get_db)):
    """
    Authenticates a student using Student ID and PIN for a registered laboratory computer.
    """
    success, message, session_token, student = authenticate_student(
        db=db,
        student_id_number=payload.student_id_number,
        pin=payload.pin,
        computer_code=payload.computer_code,
        registration_token=payload.registration_token
    )

    if not success:
        return StudentAuthResponse(
            success=False,
            message=message
        )

    return StudentAuthResponse(
        success=True,
        message="Authentication successful.",
        session_token=session_token,
        student_name=student.full_name,
        program_code=student.program.code if student.program else None,
        year_level=student.year_level
    )

@router.post("/heartbeat", response_model=HeartbeatResponse)
def heartbeat(payload: HeartbeatRequest, db: Session = Depends(get_db)):
    """
    Processes periodic computer ping (30-60s) with hardware usage telemetry and session validity check.
    """
    acknowledged, session_valid, force_logout, message = process_heartbeat(
        db=db,
        computer_code=payload.computer_code,
        registration_token=payload.registration_token,
        session_token=payload.session_token,
        cpu_usage=payload.cpu_usage,
        ram_usage=payload.ram_usage
    )

    return HeartbeatResponse(
        acknowledged=acknowledged,
        server_time=datetime.utcnow(),
        session_valid=session_valid,
        force_logout=force_logout,
        message=message
    )

@router.post("/logout", response_model=LogoutResponse)
def logout(payload: LogoutRequest, db: Session = Depends(get_db)):
    """
    Ends an active laboratory student session.
    """
    success, message = end_session(db=db, session_token=payload.session_token, reason=payload.reason or "student_logout")
    return LogoutResponse(success=success, message=message)
