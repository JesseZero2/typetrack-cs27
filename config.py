# TypeTrack - CS-27
# System configuration module
# ELEC4 Python Case Study Project

import os

from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError


def normalize_database_url(value, *, production=False):
    """Select the installed psycopg 3 driver without logging private URL values.

    Render-style postgres/postgresql aliases refer to the same PostgreSQL
    dialect. Explicit unsupported drivers and invalid production URLs fail
    closed; SQLite remains a development-only default.
    """
    if not value:
        if production:
            raise RuntimeError("DATABASE_URL is required in production.")
        return "sqlite:///typing_trainer.db"
    try:
        url = make_url(value)
        if url.drivername in ("postgres", "postgresql", "postgresql+psycopg"):
            if (not url.host or not url.database
                    or (url.port is not None and not 1 <= url.port <= 65535)):
                raise ValueError()
            return url.set(drivername="postgresql+psycopg").render_as_string(hide_password=False)
        if production:
            raise ValueError()
        return value
    except (ArgumentError, ValueError):
        raise RuntimeError("Production requires valid PostgreSQL configuration with the psycopg driver."
                           if production else "Invalid database configuration.") from None


class Config:
    """Default application configuration."""

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"

    MAX_CONTENT_LENGTH = 1024 * 1024

    # Authentication rate limits
    AUTH_LOGIN_LIMIT = 20
    AUTH_REGISTER_LIMIT = 10
    AUTH_RATE_WINDOW = 60

    @staticmethod
    def load_settings():
        """Load environment-specific settings."""

        environment = os.getenv(
            "APP_ENV", "development"
        ).strip().lower()

        production = environment == "production"

        # Batch 6 - Codex, for Jesse: plain PostgreSQL URLs must use psycopg 3.
        database_url = normalize_database_url(
            os.getenv("DATABASE_URL"), production=production
        )

        return {
            "APP_ENV": environment,

            "SECRET_KEY": os.getenv("SECRET_KEY"),

            "SESSION_COOKIE_SECURE": production,

            "SQLALCHEMY_DATABASE_URI": (
                database_url
            ),

            "DICTIONARY_API_BASE_URL": os.getenv(
                "DICTIONARY_API_BASE_URL",
                "https://api.dictionaryapi.dev/api/v2/entries/en"
            )
        }
