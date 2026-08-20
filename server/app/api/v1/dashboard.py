from typing import List
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.models import Laboratory, Computer, LabSession, Student, AuditLog
from app.schemas.schemas import (
    DashboardSummaryResponse,
    StudentResponse,
    ForceLogoutRequest
)

router = APIRouter()

@router.get("/summary", response_model=DashboardSummaryResponse)
def get_dashboard_summary(db: Session = Depends(get_db)):
    """
    Returns high-level statistics for the Web Admin Dashboard.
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
def get_computers_status(db: Session = Depends(get_db)):
    """
    Returns list of all laboratory computers with active session and student details.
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
            "last_seen_at": c.last_seen_at,
            "active_session": student_info
        })
    return result

@router.get("/students", response_model=List[StudentResponse])
def list_students(limit: int = 100, db: Session = Depends(get_db)):
    """
    Retrieves student masterlist records.
    """
    students = db.query(Student).limit(limit).all()
    return students

@router.post("/sessions/force-logout")
def force_logout(payload: ForceLogoutRequest, db: Session = Depends(get_db)):
    """
    Forces termination of an active student lab session with an audit log reason.
    """
    session = db.query(LabSession).filter(
        LabSession.id == payload.session_id,
        LabSession.status == "active"
    ).first()

    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Active session not found."
        )

    session.status = "forced_logout"
    session.logout_time = datetime.utcnow()
    session.termination_reason = payload.reason

    computer = db.query(Computer).filter(Computer.id == session.computer_id).first()
    if computer:
        computer.status = "online"

    # Audit log
    log = AuditLog(
        action="FORCE_LOGOUT",
        target_entity="LAB_SESSION",
        target_id=str(session.id),
        details_json=f"Forced logout for session {session.id}. Reason: {payload.reason}",
        timestamp=datetime.utcnow()
    )
    db.add(log)
    db.commit()

    return {"success": True, "message": f"Session {session.id} terminated."}
