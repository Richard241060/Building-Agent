"""Configuration management for BA API."""
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application settings."""

    # Database
    DATABASE_URL: str = "sqlite:///./keys.db"
    DB_PATH: str = "keys.db"

    # Security
    BA_API_KEY: Optional[str] = None
    BA_ADMIN_KEY: str
    SECRET_KEY: str = "your-secret-key-change-in-production"

    # Rate Limiting
    DEFAULT_RATE_LIMIT: int = 100
    MAX_RATE_LIMIT: int = 10000
    MIN_RATE_LIMIT: int = 1

    # Logging
    LOG_LEVEL: str = "INFO"

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    class Config:
        """Pydantic configuration."""
        env_file = ".env"
        case_sensitive = True


settings = Settings()