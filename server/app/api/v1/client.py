from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Header, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.models import Computer, Laboratory
from app.core.security import hash_token, generate_device_secret
from app.schemas.schemas import (
    ActivateDeviceRequest,
    ActivateDeviceResponse,
    StudentAuthRequest,
    StudentAuthResponse,
    HeartbeatRequest,
    HeartbeatResponse,
    LogoutRequest,
    LogoutResponse,
)
from app.services.auth_service import authenticate_student, verify_computer_device_credentials
from app.services.session_service import process_heartbeat, end_session

router = APIRouter()

@router.post("/activate", response_model=ActivateDeviceResponse)
def activate_device(payload: ActivateDeviceRequest, db: Session = Depends(get_db)):
    """
    Activates a provisioned computer using a one-time administrator-issued activation code,
    returning a high-entropy device secret ONCE.
    """
    computer = db.query(Computer).filter(Computer.computer_code == payload.computer_code).first()
    if not computer or not computer.activation_code_hash:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid computer code or activation code not provisioned."
        )

    if computer.is_activated:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Computer is already activated. Re-registration requires administrator reprovisioning."
        )

    if computer.activation_code_expires_at and computer.activation_code_expires_at < datetime.utcnow():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Activation code has expired. Request a new activation code from the administrator."
        )

    incoming_hash = hash_token(payload.activation_code)
    if incoming_hash != computer.activation_code_hash:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid activation code."
        )

    # Generate High-Entropy Device Secret
    device_secret = generate_device_secret()
    computer.device_secret_hash = hash_token(device_secret)
    computer.is_activated = True
    computer.activation_code_hash = None  # Burn activation code immediately
    computer.activation_code_expires_at = None
    computer.hostname = payload.hostname or computer.hostname
    computer.ip_address = payload.ip_address or computer.ip_address
    computer.mac_address = payload.mac_address or computer.mac_address
    computer.status = "online"
    computer.last_seen_at = datetime.utcnow()

    db.commit()

    return ActivateDeviceResponse(
        success=True,
        computer_code=computer.computer_code,
        device_secret=device_secret,
        message="Computer device successfully activated."
    )

@router.post("/authenticate", response_model=StudentAuthResponse)
def authenticate(
    payload: StudentAuthRequest,
    x_computer_code: str = Header(..., alias="X-Computer-Code"),
    x_device_secret: str = Header(..., alias="X-Device-Secret"),
    db: Session = Depends(get_db)
):
    """
    Authenticates a student ID & PIN on a device-authenticated laboratory computer.
    """
    computer = verify_computer_device_credentials(db, x_computer_code, x_device_secret)
    if not computer:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Device authentication failed. Invalid computer code or device secret."
        )

    success, message, session_token, student = authenticate_student(
        db=db,
        student_id_number=payload.student_id_number,
        pin=payload.pin,
        computer=computer
    )

    if not success:
        return StudentAuthResponse(success=False, message=message)

    return StudentAuthResponse(
        success=True,
        message="Authentication successful.",
        session_token=session_token,
        student_name=student.full_name,
        program_code=student.program.code if student.program else None,
        year_level=student.year_level
    )

@router.post("/heartbeat", response_model=HeartbeatResponse)
def heartbeat(
    payload: HeartbeatRequest,
    x_computer_code: str = Header(..., alias="X-Computer-Code"),
    x_device_secret: str = Header(..., alias="X-Device-Secret"),
    db: Session = Depends(get_db)
):
    """
    Processes computer telemetry ping (30-60s) and updates the Computer record in-place.
    """
    computer = verify_computer_device_credentials(db, x_computer_code, x_device_secret)
    if not computer:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Device authentication failed."
        )

    acknowledged, session_valid, force_logout, message = process_heartbeat(
        db=db,
        computer=computer,
        session_token=payload.session_token,
        cpu_usage=payload.cpu_usage or 0.0,
        ram_usage=payload.ram_usage or 0.0
    )

    return HeartbeatResponse(
        acknowledged=acknowledged,
        server_time=datetime.utcnow(),
        session_valid=session_valid,
        force_logout=force_logout,
        message=message
    )

@router.post("/logout", response_model=LogoutResponse)
def logout(
    payload: LogoutRequest,
    x_computer_code: str = Header(..., alias="X-Computer-Code"),
    x_device_secret: str = Header(..., alias="X-Device-Secret"),
    db: Session = Depends(get_db)
):
    """
    Ends an active laboratory student session on an authenticated device.
    """
    computer = verify_computer_device_credentials(db, x_computer_code, x_device_secret)
    if not computer:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Device authentication failed."
        )

    success, message = end_session(
        db=db,
        computer=computer,
        session_token=payload.session_token,
        reason=payload.reason or "student_logout"
    )
    return LogoutResponse(success=success, message=message)
