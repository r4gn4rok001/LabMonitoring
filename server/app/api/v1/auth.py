from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import verify_password, create_access_token
from app.models.models import AdminAccount
from app.schemas.schemas import AdminLoginRequest, AdminLoginResponse

router = APIRouter()

@router.post("/login", response_model=AdminLoginResponse)
def admin_login(payload: AdminLoginRequest, db: Session = Depends(get_db)):
    """
    Authenticates an administrator or lab staff account for dashboard access.
    NO silent account creation or hardcoded passwords allowed.
    """
    admin = db.query(AdminAccount).filter(AdminAccount.username == payload.username).first()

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

    access_token = create_access_token(subject=admin.username, role=admin.role)

    return AdminLoginResponse(
        access_token=access_token,
        token_type="bearer",
        username=admin.username,
        role=admin.role
    )
