"""
Configuration management for BA API - P2.5 INTEGRATED
Combines P2.4 config with P2.5 database and admin key settings
"""

from typing import List, Optional
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings
import json


class Settings(BaseSettings):
    """Application settings with validation"""

    # API Configuration (P2.4)
    API_TITLE: str = "Building Agent API"
    API_VERSION: str = "1.0.0"
    API_DESCRIPTION: str = "FastAPI REST API for Building Agent (BA) Remote Access"

    # Server Configuration (P2.4)
    HOST: str = Field(default="0.0.0.0", description="Server host")
    PORT: int = Field(default=8000, description="Server port")
    DEBUG: bool = Field(default=False, description="Debug mode")

    # Security (P2.4 + P2.5)
    BA_API_KEY: str = Field(..., env="BA_API_KEY", description="API Key for authentication")
    BA_ADMIN_KEY: Optional[str] = Field(default=None, env="BA_ADMIN_KEY", description="Admin key for key management")
    SECRET_KEY: str = Field(default="change-me-in-production", env="SECRET_KEY")

    # Rate Limiting (P2.4 + P2.5)
    RATE_LIMIT_PER_HOUR: int = Field(default=100, description="Requests per hour per API key")
    DEFAULT_RATE_LIMIT: int = Field(default=100, description="Default rate limit for new keys")
    MAX_RATE_LIMIT: int = Field(default=10000, description="Maximum rate limit")
    MIN_RATE_LIMIT: int = Field(default=1, description="Minimum rate limit")

    # CORS - Support both JSON array and comma-separated string (P2.4)
    ALLOWED_ORIGINS: List[str] = Field(
        default_factory=lambda: [
            "http://localhost:3000",
            "http://localhost:8080",
            "http://localhost:5000",
        ],
        description="Allowed CORS origins"
    )

    # BA Configuration (P2.4)
    BA_MODULE_PATH: str = Field(default="ba1_0_v3_with_tools", description="BA module import path")
    BA_CLASS_NAME: str = Field(default="BA10", description="BA class name")

    # P2.5: Database Configuration
    DATABASE_URL: str = Field(default="sqlite:///./keys.db", description="Database URL")
    DB_PATH: str = Field(default="keys.db", description="SQLite database path")

    # Logging (P2.4)
    LOG_LEVEL: str = Field(default="INFO", description="Logging level")

    @field_validator('ALLOWED_ORIGINS', mode='before')
    @classmethod
    def parse_allowed_origins(cls, v):
        """Parse ALLOWED_ORIGINS from JSON array or comma-separated string"""
        if isinstance(v, str):
            # Try to parse as JSON first
            try:
                parsed = json.loads(v)
                if isinstance(parsed, list):
                    return parsed
            except json.JSONDecodeError:
                # Fall back to comma-separated
                return [origin.strip() for origin in v.split(',') if origin.strip()]
        elif isinstance(v, list):
            return v
        return v

    @field_validator('BA_API_KEY')
    @classmethod
    def validate_api_key(cls, v):
        """Validate API key is not empty"""
        if not v or v == "your-secret-api-key-here":
            raise ValueError("BA_API_KEY must be set in .env file")
        return v

    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "ignore"  # Ignore extra fields - important for backward compatibility


# Global settings instance
_settings_instance = None


def get_settings() -> Settings:
    """Get application settings (singleton)"""
    global _settings_instance
    if _settings_instance is None:
        _settings_instance = Settings()
    return _settings_instance


# Create default instance for backward compatibility
settings = get_settings()
