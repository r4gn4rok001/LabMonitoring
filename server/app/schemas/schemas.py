from typing import Optional, List, Any
from datetime import datetime, date
from pydantic import BaseModel, Field, ConfigDict, field_validator

# --- Client & Device Provisioning Schemas ---

class ProvisionComputerRequest(BaseModel):
    computer_code: str = Field(..., json_schema_extra={"example": "LAB01-PC01"})
    lab_code: str = Field("LAB-01", json_schema_extra={"example": "LAB-01"})

class ProvisionComputerResponse(BaseModel):
    success: bool
    computer_code: str
    activation_code: str  # Plaintext code returned ONCE
    expires_at: datetime
    message: str

class ActivateDeviceRequest(BaseModel):
    computer_code: str = Field(..., json_schema_extra={"example": "LAB01-PC01"})
    activation_code: str = Field(..., json_schema_extra={"example": "token-123456"})
    hostname: Optional[str] = Field(None, json_schema_extra={"example": "DESKTOP-LAB1-01"})
    ip_address: Optional[str] = Field(None, json_schema_extra={"example": "192.168.1.101"})
    mac_address: Optional[str] = Field(None, json_schema_extra={"example": "00:1B:44:11:3A:B7"})

class ActivateDeviceResponse(BaseModel):
    success: bool
    computer_code: str
    device_secret: str  # Plaintext secret returned ONCE
    message: str

class StudentAuthRequest(BaseModel):
    student_id_number: str = Field(..., json_schema_extra={"example": "2023-00123"})
    pin: str = Field(..., json_schema_extra={"example": "1234"})

class StudentAuthResponse(BaseModel):
    success: bool
    message: str
    session_token: Optional[str] = None
    student_name: Optional[str] = None
    program_code: Optional[str] = None
    year_level: Optional[int] = None

class HeartbeatRequest(BaseModel):
    session_token: Optional[str] = None
    cpu_usage: Optional[float] = 0.0
    ram_usage: Optional[float] = 0.0

    @field_validator('cpu_usage', 'ram_usage')

    def check_bounds(cls, v):
        if v is not None and (v < 0.0 or v > 100.0):
            raise ValueError("Telemetry values must be percentage between 0.0 and 100.0")
        return v

class HeartbeatResponse(BaseModel):
    acknowledged: bool
    server_time: datetime
    session_valid: bool
    force_logout: bool = False
    message: Optional[str] = None

class LogoutRequest(BaseModel):
    session_token: str
    reason: Optional[str] = "student_logout"

class LogoutResponse(BaseModel):
    success: bool
    message: str

# --- Admin Schemas ---

class AdminLoginRequest(BaseModel):
    username: str
    password: str

class AdminLoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    username: str
    role: str

class StudentSetPinRequest(BaseModel):
    pin: str = Field(..., min_length=4, json_schema_extra={"example": "5678"})

class StudentResponse(BaseModel):
    id: int
    student_id_number: str
    full_name: str
    program_code: Optional[str] = None
    year_level: int
    is_active: bool
    is_transfer_student: bool
    has_pin: bool = False
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class DashboardSummaryResponse(BaseModel):
    total_labs: int
    total_computers: int
    online_computers: int
    in_session_computers: int
    active_sessions: int
    today_sessions_count: int

class ForceLogoutRequest(BaseModel):
    session_id: int
    reason: str = Field(..., min_length=1, json_schema_extra={"example": "Class ended by supervisor"})

class ImportReportResponse(BaseModel):
    batch_id: int
    filename: str
    records_processed: int
    records_failed: int
    warnings: List[str]
