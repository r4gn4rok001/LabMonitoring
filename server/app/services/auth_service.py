import uuid
from datetime import datetime, timedelta
from typing import Tuple, Optional
from sqlalchemy.orm import Session
from app.models.models import Student, Computer, LabSession, Program
from app.core.security import verify_password, normalize_student_id
from app.core.config import settings

def authenticate_student(
    db: Session,
    student_id_number: str,
    pin: str,
    computer_code: str,
    registration_token: str
) -> Tuple[bool, str, Optional[str], Optional[Student]]:
    """
    Validates student ID and PIN, checks device token, handles failed attempt lockouts,
    and creates a new LabSession upon success.
    """
    normalized_id = normalize_student_id(student_id_number)
    
    # 1. Validate Computer Registration Token
    computer = db.query(Computer).filter(
        Computer.computer_code == computer_code,
        Computer.registration_token == registration_token
    ).first()

    if not computer:
        return False, "Unrecognized computer or invalid registration token.", None, None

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

    # 4. Verify PIN
    if not student.pin_hash or not verify_password(pin, student.pin_hash):
        student.failed_pin_attempts += 1
        if student.failed_pin_attempts >= settings.MAX_FAILED_PIN_ATTEMPTS:
            student.locked_until = datetime.utcnow() + timedelta(minutes=settings.LOCKOUT_DURATION_MINUTES)
            student.failed_pin_attempts = 0
            db.commit()
            return False, f"Account locked for {settings.LOCKOUT_DURATION_MINUTES} minutes due to repeated incorrect PIN attempts.", None, None
        db.commit()
        return False, "Invalid Student ID or PIN.", None, None

    # Reset failed PIN counter on success
    student.failed_pin_attempts = 0
    if student.locked_until:
        student.locked_until = None

    # 5. Check Active Sessions on Other Computers (Policy Rule enforcement)
    existing_session = db.query(LabSession).filter(
        LabSession.student_id == student.id,
        LabSession.status == "active"
    ).first()

    if existing_session and existing_session.computer_id != computer.id:
        return False, "You already have an active session on another lab computer. Please log out first.", None, None

    # 6. Close any existing stale session on THIS computer
    stale_sessions = db.query(LabSession).filter(
        LabSession.computer_id == computer.id,
        LabSession.status == "active"
    ).all()
    for s in stale_sessions:
        s.status = "stale_closed"
        s.logout_time = datetime.utcnow()
        s.termination_reason = "replaced_by_new_login"

    # 7. Create New Session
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
