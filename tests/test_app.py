# TypeTrack - CS-27
# Application foundation unit tests
# ELEC4 Python Case Study Project

import unittest
from extensions import db

from app import create_app


class TestApplication(unittest.TestCase):

    def setUp(self):
        """Create an isolated testing application."""

        self.app = create_app({
            "TESTING": True,
            "SECRET_KEY": "test-only-secret",
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"
        })

        self.client = self.app.test_client()

    def test_home_route(self):
        """Check if the main application route works."""

        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["system"], "TypeTrack")

    def test_health_endpoint(self):
        """Check if the database connection works."""

        response = self.client.get("/api/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["status"], "ok")
        self.assertEqual(
            response.get_json()["database"],
            "connected"
        )

    def test_unknown_route(self):
        """Check if an unknown page returns 404."""

        response = self.client.get("/unknown-page")

        self.assertEqual(response.status_code, 404)

    def test_missing_secret_key(self):
        """Reject application configuration without a secret."""

        with self.assertRaises(RuntimeError):
            create_app({
                "TESTING": True,
                "SECRET_KEY": None
            })

    def tearDown(self):
        """Release database connections after each test."""

        with self.app.app_context():
            db.session.remove()
            db.engine.dispose()


if __name__ == "__main__":
    unittest.main()
