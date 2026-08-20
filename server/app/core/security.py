import hashlib
import secrets
from datetime import datetime, timedelta
from typing import Optional, Union, Any, Dict
import bcrypt
from jose import jwt, JWTError
from app.core.config import settings

def verify_password(plain_password: str, hashed_password: str) -> bool:
    if not plain_password or not hashed_password:
        return False
    try:
        return bcrypt.checkpw(
            plain_password.encode('utf-8')[:72],
            hashed_password.encode('utf-8')
        )
    except Exception:
        return False

def get_password_hash(password: str) -> str:
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode('utf-8')[:72], salt)
    return hashed.decode('utf-8')

def create_access_token(
    subject: Union[str, Any],
    role: str = "admin",
    expires_delta: Optional[timedelta] = None
) -> str:
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode = {
        "exp": expire,
        "sub": str(subject),
        "role": role,
        "iss": settings.JWT_ISSUER,
        "aud": settings.JWT_AUDIENCE
    }
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt

def decode_access_token(token: str) -> Optional[Dict[str, Any]]:
    """
    Decodes and validates JWT token expiration, issuer, and audience.
    """
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
            audience=settings.JWT_AUDIENCE,
            issuer=settings.JWT_ISSUER
        )
        return payload
    except JWTError:
        return None

def normalize_student_id(student_id: str) -> str:
    """
    Trim whitespace and preserve exact text representation of student ID
    including hyphens and leading zeros.
    """
    if not student_id:
        return ""
    return str(student_id).strip()

def generate_activation_code() -> str:
    """Generates a cryptographically secure 16-character base64-url-safe activation code."""
    return secrets.token_urlsafe(12)

def generate_device_secret() -> str:
    """Generates a cryptographically secure 44-character high-entropy device secret."""
    return secrets.token_urlsafe(32)

def hash_token(token: str) -> str:
    """Generates SHA-256 hash of activation code or device secret for safe database storage."""
    return hashlib.sha256(token.encode('utf-8')).hexdigest()
