# TypeTrack - CS-27
# System configuration module
# ELEC4 Python Case Study Project

import os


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
    DICTIONARY_LOOKUP_LIMIT = 30

    @staticmethod
    def load_settings():
        """Load environment-specific settings."""

        environment = os.getenv(
            "APP_ENV", "development"
        ).strip().lower()

        production = environment == "production"

        database_url = os.getenv("DATABASE_URL")

        if production and not database_url:
            raise RuntimeError(
                "DATABASE_URL is required in production."
            )

        if production and not database_url.startswith(
            ("postgresql://", "postgresql+psycopg://")
        ):
            raise RuntimeError(
                "Production requires PostgreSQL."
            )

        return {
            "APP_ENV": environment,

            "SECRET_KEY": os.getenv("SECRET_KEY"),

            "SESSION_COOKIE_SECURE": production,

            "SQLALCHEMY_DATABASE_URI": (
                database_url
                or "sqlite:///typing_trainer.db"
            ),

            "DICTIONARY_API_BASE_URL": os.getenv(
                "DICTIONARY_API_BASE_URL",
                "https://api.dictionaryapi.dev/api/v2/entries/en"
            )
        }
