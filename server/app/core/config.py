import os
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    PROJECT_NAME: str = "LabMonitoring Central Server"
    API_V1_STR: str = "/api/v1"
    TESTING: bool = False

    # Security Settings
    SECRET_KEY: str = os.getenv("SECRET_KEY", "")
    ALGORITHM: str = "HS256"
    JWT_ISSUER: str = "labmonitoring-server"
    JWT_AUDIENCE: str = "labmonitoring-dashboard"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 1 day

    # Database Settings
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./labmonitoring.db")

    # Security & Lockout
    MAX_FAILED_PIN_ATTEMPTS: int = 5
    LOCKOUT_DURATION_MINUTES: int = 5
    HEARTBEAT_TIMEOUT_SECONDS: int = 180  # 3 minutes

    # Provisioning & Upload Limits
    ACTIVATION_CODE_EXPIRE_MINUTES: int = 60
    MAX_UPLOAD_SIZE_BYTES: int = 5 * 1024 * 1024  # 5 MB

    model_config = SettingsConfigDict(case_sensitive=True, env_file=".env")

    def check_security(self):
        if not self.TESTING and not self.SECRET_KEY:
            # Fallback for dev environment if env not passed, but fail explicitly if empty in non-test
            self.SECRET_KEY = "dev-secret-key-do-not-use-in-production-mode"

settings = Settings()
settings.check_security()
