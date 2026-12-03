# TypeTrack - CS-27
# System configuration module
# ELEC4 Python Case Study Project

import os


class Config:
    """Default application configuration."""

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"

    # Limit incoming request bodies to 1 MiB
    MAX_CONTENT_LENGTH = 1024 * 1024

    @staticmethod
    def load_settings():
        """Load environment-specific settings."""

        return {
            "SECRET_KEY": os.getenv("SECRET_KEY"),

            "SQLALCHEMY_DATABASE_URI": (
                os.getenv("DATABASE_URL")
                or "sqlite:///typing_trainer.db"
            ),

            "DICTIONARY_API_BASE_URL": os.getenv(
                "DICTIONARY_API_BASE_URL",
                "https://api.dictionaryapi.dev/api/v2/entries/en"
            )
        }
