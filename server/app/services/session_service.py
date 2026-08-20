from datetime import datetime, timedelta
from typing import Tuple
from sqlalchemy.orm import Session
from app.models.models import Computer, LabSession, ComputerHeartbeat
from app.core.config import settings

def process_heartbeat(
    db: Session,
    computer_code: str,
    registration_token: str,
    session_token: str = None,
    cpu_usage: float = 0.0,
    ram_usage: float = 0.0
) -> Tuple[bool, bool, bool, str]:
    """
    Processes computer heartbeat ping, updates CPU/RAM telemetry, validates session token,
    and returns (acknowledged, session_valid, force_logout, message).
    """
    computer = db.query(Computer).filter(
        Computer.computer_code == computer_code,
        Computer.registration_token == registration_token
    ).first()

    if not computer:
        return False, False, True, "Invalid computer registration token."

    computer.last_seen_at = datetime.utcnow()

    active_student_id = None
    session_valid = False
    force_logout = False
    message = "Heartbeat acknowledged."

    if session_token:
        session = db.query(LabSession).filter(
            LabSession.session_token == session_token
        ).first()

        if session and session.status == "active":
            session_valid = True
            active_student_id = session.student_id
            computer.status = "in_session"
        else:
            session_valid = False
            force_logout = True
            message = "Session is no longer active."
            computer.status = "online"
    else:
        computer.status = "online"

    # Store telemetry heartbeat record
    heartbeat = ComputerHeartbeat(
        computer_id=computer.id,
        cpu_usage=cpu_usage,
        ram_usage=ram_usage,
        active_student_id=active_student_id,
        timestamp=datetime.utcnow()
    )
    db.add(heartbeat)
    db.commit()

    return True, session_valid, force_logout, message

def end_session(
    db: Session,
    session_token: str,
    reason: str = "student_logout"
) -> Tuple[bool, str]:
    session = db.query(LabSession).filter(
        LabSession.session_token == session_token,
        LabSession.status == "active"
    ).first()

    if not session:
        return False, "Session not found or already closed."

    session.status = "completed" if reason == "student_logout" else "forced_logout"
    session.logout_time = datetime.utcnow()
    session.termination_reason = reason

    # Update computer status
    computer = db.query(Computer).filter(Computer.id == session.computer_id).first()
    if computer:
        computer.status = "online"

    db.commit()
    return True, "Session closed successfully."
