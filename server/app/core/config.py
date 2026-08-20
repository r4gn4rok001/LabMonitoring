import os
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    PROJECT_NAME: str = "LabMonitoring Central Server"
    API_V1_STR: str = "/api/v1"
    SECRET_KEY: str = os.getenv("SECRET_KEY", "super-secret-labmonitoring-key-change-in-production")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 1 day

    # Database Settings
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./labmonitoring.db")

    # Security & Lockout
    MAX_FAILED_PIN_ATTEMPTS: int = 5
    LOCKOUT_DURATION_MINUTES: int = 5
    HEARTBEAT_TIMEOUT_SECONDS: int = 180  # 3 minutes

    model_config = SettingsConfigDict(case_sensitive=True, env_file=".env")

settings = Settings()
