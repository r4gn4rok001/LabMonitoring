from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import verify_password, get_password_hash, create_access_token
from app.models.models import AdminAccount
from app.schemas.schemas import AdminLoginRequest, AdminLoginResponse

router = APIRouter()

@router.post("/login", response_model=AdminLoginResponse)
def admin_login(payload: AdminLoginRequest, db: Session = Depends(get_db)):
    """
    Authenticates an administrator or lab technician to access the Web Admin Dashboard.
    """
    admin = db.query(AdminAccount).filter(AdminAccount.username == payload.username).first()
    
    # Auto-seed default superadmin account on first login attempt if empty
    if not admin and payload.username == "admin" and payload.password == "admin123":
        admin_count = db.query(AdminAccount).count()
        if admin_count == 0:
            admin = AdminAccount(
                username="admin",
                email="admin@labmonitoring.local",
                password_hash=get_password_hash("admin123"),
                role="admin",
                is_active=True
            )
            db.add(admin)
            db.commit()
            db.refresh(admin)

    if not admin or not verify_password(payload.password, admin.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect admin username or password."
        )

    if not admin.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin account is disabled."
        )

    access_token = create_access_token(subject=admin.username)

    return AdminLoginResponse(
        access_token=access_token,
        token_type="bearer",
        username=admin.username,
        role=admin.role
    )
