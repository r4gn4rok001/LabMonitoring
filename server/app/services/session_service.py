from datetime import datetime, timedelta
from typing import Tuple
from sqlalchemy.orm import Session
from app.models.models import Computer, LabSession

def process_heartbeat(
    db: Session,
    computer: Computer,
    session_token: str = None,
    cpu_usage: float = 0.0,
    ram_usage: float = 0.0
) -> Tuple[bool, bool, bool, str]:
    """
    Updates computer telemetry (CPU, RAM, last_seen_at) in-place on the Computer record
    without inserting historical rows. Validates active session status.
    """
    computer.last_seen_at = datetime.utcnow()
    computer.cpu_usage = cpu_usage
    computer.ram_usage = ram_usage

    session_valid = False
    force_logout = False
    message = "Heartbeat acknowledged."

    if session_token:
        session = db.query(LabSession).filter(
            LabSession.session_token == session_token,
            LabSession.computer_id == computer.id
        ).first()

        if session and session.status == "active":
            session_valid = True
            computer.status = "in_session"
        else:
            session_valid = False
            force_logout = True
            message = "Session is no longer active."
            computer.status = "online"
    else:
        # If computer has an active session DB record but client sends no session_token, mark online
        computer.status = "online"

    db.commit()
    return True, session_valid, force_logout, message

def end_session(
    db: Session,
    computer: Computer,
    session_token: str,
    reason: str = "student_logout"
) -> Tuple[bool, str]:
    session = db.query(LabSession).filter(
        LabSession.session_token == session_token,
        LabSession.computer_id == computer.id,
        LabSession.status == "active"
    ).first()

    if not session:
        return False, "Session not found or already closed for this computer."

    session.status = "completed" if reason == "student_logout" else "forced"
    session.logout_time = datetime.utcnow()
    session.termination_reason = reason

    computer.status = "online"

    db.commit()
    return True, "Session closed successfully."
