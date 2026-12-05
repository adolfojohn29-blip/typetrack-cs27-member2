
# TypeTrack - CS-27
# Authentication and configuration security tests
# ELEC4 Python Case Study Project

import os
import unittest
from unittest.mock import patch

from app import create_app
from config import Config
from extensions import db


class TestSecurity(unittest.TestCase):

    def setUp(self):
        self.app = create_app({
            "TESTING": True,
            "SECRET_KEY": "test-only-secret",
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "WTF_CSRF_ENABLED": True,
            "AUTH_LOGIN_LIMIT": 3,
            "AUTH_REGISTER_LIMIT": 2,
            "AUTH_RATE_WINDOW": 60
        })

        with self.app.app_context():
            db.create_all()

        self.client = self.app.test_client()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()
            db.engine.dispose()

    def csrf_headers(self):
        response = self.client.get("/api/auth/csrf")

        return {
            "X-CSRFToken": response.get_json()["csrf_token"]
        }

    def login_request(self):
        return self.client.post(
            "/api/auth/login",
            json={
                "email": "unknown@example.com",
                "password": "InvalidPassword123"
            },
            headers=self.csrf_headers()
        )

    def test_login_rate_limit(self):
        for _ in range(3):
            response = self.login_request()
            self.assertEqual(response.status_code, 401)

        response = self.login_request()

        self.assertEqual(response.status_code, 429)
        self.assertEqual(
            response.get_json()["code"],
            "rate_limit_exceeded"
        )

    def test_registration_rate_limit(self):
        for _ in range(2):
            response = self.client.post(
                "/api/users",
                json={},
                headers=self.csrf_headers()
            )

            self.assertEqual(response.status_code, 400)

        response = self.client.post(
            "/api/users",
            json={},
            headers=self.csrf_headers()
        )

        self.assertEqual(response.status_code, 429)

    def test_rate_limit_window_resets(self):
        with patch(
            "routes.auth.monotonic",
            return_value=100.0
        ):
            for _ in range(3):
                self.assertEqual(
                    self.login_request().status_code,
                    401
                )

            self.assertEqual(
                self.login_request().status_code,
                429
            )

        with patch(
            "routes.auth.monotonic",
            return_value=161.0
        ):
            self.assertEqual(
                self.login_request().status_code,
                401
            )

    def test_development_configuration(self):
        with patch.dict(
            os.environ,
            {"APP_ENV": "development"},
            clear=True
        ):
            settings = Config.load_settings()

            self.assertFalse(
                settings["SESSION_COOKIE_SECURE"]
            )

            self.assertEqual(
                settings["SQLALCHEMY_DATABASE_URI"],
                "sqlite:///typing_trainer.db"
            )

    def test_production_secure_cookies(self):
        with patch.dict(
            os.environ,
            {
                "APP_ENV": "production",
                "DATABASE_URL": (
                    "postgresql+psycopg://"
                    "test:test@localhost/test"
                )
            },
            clear=True
        ):
            settings = Config.load_settings()

            self.assertTrue(
                settings["SESSION_COOKIE_SECURE"]
            )

    def test_production_requires_database_url(self):
        with patch.dict(
            os.environ,
            {"APP_ENV": "production"},
            clear=True
        ):
            with self.assertRaises(RuntimeError):
                Config.load_settings()

    def test_production_rejects_sqlite(self):
        with patch.dict(
            os.environ,
            {
                "APP_ENV": "production",
                "DATABASE_URL": "sqlite:///test.db"
            },
            clear=True
        ):
            with self.assertRaises(RuntimeError):
                Config.load_settings()


if __name__ == "__main__":
    unittest.main()
