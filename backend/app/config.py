"""
Application configuration module.

Loads environment variables from .env file using python-dotenv.
Provides a Settings class with all configuration needed by the application.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# Load .env file from backend/ directory
_env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=_env_path)


class Settings:
    """Application settings loaded from environment variables."""

    def __init__(self) -> None:
        # Required: Anthropic API key
        self.ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")

        # Model to use for Claude API calls
        self.ANTHROPIC_MODEL: str = os.getenv(
            "ANTHROPIC_MODEL", "claude-sonnet-4-20250514"
        )

        # Server configuration
        self.HOST: str = os.getenv("HOST", "0.0.0.0")
        self.PORT: int = int(os.getenv("PORT", "9080"))

        # CORS origins (comma-separated)
        self.CORS_ORIGINS: list[str] = os.getenv(
            "CORS_ORIGINS", "http://localhost:5173"
        ).split(",")

        # DuckDuckGo search delay (seconds between requests)
        # Reduced from 2.5s to 1.0s for performance; still avoids rate limiting
        self.SEARCH_DELAY: float = float(os.getenv("SEARCH_DELAY", "1.0"))

    @property
    def has_anthropic_key(self) -> bool:
        """Check if a valid Anthropic API key is configured."""
        return bool(
            self.ANTHROPIC_API_KEY
            and self.ANTHROPIC_API_KEY != "your-key-here"
        )

    def validate(self) -> list[str]:
        """
        Validate settings and return a list of error messages.
        Returns an empty list if all settings are valid.
        """
        errors: list[str] = []

        if not self.has_anthropic_key:
            errors.append(
                "ANTHROPIC_API_KEY is not set or is still the placeholder value. "
                "Please set it in backend/.env (copy from .env.example)."
            )

        if self.PORT < 1 or self.PORT > 65535:
            errors.append(
                f"PORT must be between 1 and 65535, got {self.PORT}."
            )

        if self.SEARCH_DELAY < 0:
            errors.append(
                f"SEARCH_DELAY must be non-negative, got {self.SEARCH_DELAY}."
            )

        return errors

    def print_startup_info(self) -> None:
        """Print configuration summary at startup (masking sensitive values)."""
        key_display = "***configured***" if self.has_anthropic_key else "NOT SET"
        print(f"  ANTHROPIC_API_KEY: {key_display}")
        print(f"  ANTHROPIC_MODEL:   {self.ANTHROPIC_MODEL}")
        print(f"  HOST:              {self.HOST}")
        print(f"  PORT:              {self.PORT}")
        print(f"  CORS_ORIGINS:      {self.CORS_ORIGINS}")
        print(f"  SEARCH_DELAY:      {self.SEARCH_DELAY}s")


# Singleton settings instance used throughout the application
settings = Settings()
