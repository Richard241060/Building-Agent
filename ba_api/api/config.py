"""
Configuration management for BA API - FIXED VERSION
Proper handling of environment variables and validation
"""

from typing import List
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings
import json


class Settings(BaseSettings):
    """Application settings with validation"""

    # API Configuration
    API_TITLE: str = "Building Agent API"
    API_VERSION: str = "1.0.0"
    API_DESCRIPTION: str = "FastAPI REST API for Building Agent (BA) Remote Access"

    # Server Configuration
    HOST: str = Field(default="0.0.0.0", description="Server host")
    PORT: int = Field(default=8000, description="Server port")
    DEBUG: bool = Field(default=False, description="Debug mode")

    # Security
    BA_API_KEY: str = Field(..., env="BA_API_KEY", description="API Key for authentication")
    SECRET_KEY: str = Field(default="change-me-in-production", env="SECRET_KEY")

    # Rate Limiting
    RATE_LIMIT_PER_HOUR: int = Field(default=100, description="Requests per hour per API key")

    # CORS - Support both JSON array and comma-separated string
    ALLOWED_ORIGINS: List[str] = Field(
        default_factory=lambda: [
            "http://localhost:3000",
            "http://localhost:8080",
        ],
        description="Allowed CORS origins"
    )

    # BA Configuration
    BA_MODULE_PATH: str = Field(default="ba1_0_v3_with_tools", description="BA module import path")
    BA_CLASS_NAME: str = Field(default="BA10", description="BA class name")

    # Logging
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
        extra = "ignore"  # Ignore extra fields


# Global settings instance
_settings_instance = None


def get_settings() -> Settings:
    """Get application settings (singleton)"""
    global _settings_instance
    if _settings_instance is None:
        _settings_instance = Settings()
    return _settings_instance
