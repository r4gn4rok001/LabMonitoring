import uuid
from datetime import datetime, timedelta
from typing import Tuple, Optional
from sqlalchemy.orm import Session
from app.models.models import Student, Computer, LabSession
from app.core.security import verify_password, normalize_student_id, hash_token
from app.core.config import settings

def verify_computer_device_credentials(
    db: Session,
    computer_code: str,
    device_secret: str
) -> Optional[Computer]:
    """
    Validates registered computer identity using computer code and device secret.
    Uses constant-time comparison via SHA-256 token hashing.
    """
    if not computer_code or not device_secret:
        return None

    computer = db.query(Computer).filter(
        Computer.computer_code == computer_code,
        Computer.is_activated == True
    ).first()

    if not computer or not computer.device_secret_hash:
        return None

    incoming_hash = hash_token(device_secret)
    if incoming_hash != computer.device_secret_hash:
        return None

    return computer

def authenticate_student(
    db: Session,
    student_id_number: str,
    pin: str,
    computer: Computer
) -> Tuple[bool, str, Optional[str], Optional[Student]]:
    """
    Authenticates student ID and PIN on an authenticated laboratory computer node.
    Enforces lockout after 5 failed PIN attempts, generic errors for unactivated PINs,
    single active session per student, and single active session per computer.
    """
    normalized_id = normalize_student_id(student_id_number)
    
    # 1. Check if computer is ALREADY occupied by an active student session
    occupied_session = db.query(LabSession).filter(
        LabSession.computer_id == computer.id,
        LabSession.status == "active"
    ).first()

    if occupied_session:
        return False, "Computer is currently in use by an active session.", None, None

    # 2. Find Student Record
    student = db.query(Student).filter(Student.student_id_number == normalized_id).first()
    if not student:
        return False, "Invalid Student ID or PIN.", None, None

    if not student.is_active:
        return False, "Student account is deactivated. Please contact lab supervisor.", None, None

    # 3. Check Lockout State
    if student.locked_until and student.locked_until > datetime.utcnow():
        remaining = int((student.locked_until - datetime.utcnow()).total_seconds() / 60) + 1
        return False, f"Account temporarily locked due to multiple failed PIN attempts. Try again in {remaining} minute(s).", None, None

    # 4. PIN Activation Check & Verification
    if not student.pin_hash or not verify_password(pin, student.pin_hash):
        student.failed_pin_attempts += 1
        if student.failed_pin_attempts >= settings.MAX_FAILED_PIN_ATTEMPTS:
            student.locked_until = datetime.utcnow() + timedelta(minutes=settings.LOCKOUT_DURATION_MINUTES)
            student.failed_pin_attempts = 0
            db.commit()
            return False, f"Account locked for {settings.LOCKOUT_DURATION_MINUTES} minutes due to repeated incorrect PIN attempts.", None, None
        db.commit()
        return False, "Invalid Student ID or PIN.", None, None

    # Reset failed PIN counter on successful login
    student.failed_pin_attempts = 0
    if student.locked_until:
        student.locked_until = None

    # 5. Enforce One Active Session Per Student Across System
    existing_session = db.query(LabSession).filter(
        LabSession.student_id == student.id,
        LabSession.status == "active"
    ).first()

    if existing_session:
        return False, "You already have an active session on another lab computer. Please log out first.", None, None

    # 6. Create New Session
    session_token = str(uuid.uuid4())
    new_session = LabSession(
        computer_id=computer.id,
        student_id=student.id,
        login_time=datetime.utcnow(),
        status="active",
        session_token=session_token
    )
    db.add(new_session)

    # Update Computer Status
    computer.status = "in_session"
    computer.last_seen_at = datetime.utcnow()

    db.commit()
    db.refresh(new_session)

    return True, "Authentication successful.", session_token, student
