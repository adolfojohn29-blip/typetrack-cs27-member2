# TypeTrack - CS-27
# Instructor provisioning tests
# ELEC4 Python Case Study Project

import unittest
from unittest.mock import patch

from app import create_app
from extensions import db
from exceptions import ApiError
from models import User

from scripts.provision_instructor import (
    create_instructor,
    main
)


class TestInstructorProvisioning(unittest.TestCase):

    def setUp(self):
        self.app = create_app({
            "TESTING": True,
            "SECRET_KEY": "test-only-secret",
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "WTF_CSRF_ENABLED": True
        })

        self.context = self.app.app_context()
        self.context.push()
        self.addCleanup(self.context.pop)

        db.create_all()

    def tearDown(self):
        try:
            db.session.remove()
            db.drop_all()

        finally:
            db.session.remove()
            db.engine.dispose()

    def count_users(self):
        return db.session.scalar(
            db.select(db.func.count()).select_from(User)
        )

    def test_valid_instructor(self):
        instructor = create_instructor(
            "  Sample Instructor  ",
            "INSTRUCTOR@example.com",
            "TestPassword123"
        )

        self.assertEqual(
            instructor.full_name,
            "Sample Instructor"
        )

        self.assertEqual(
            instructor.email,
            "instructor@example.com"
        )

        self.assertEqual(instructor.role, "instructor")
        self.assertTrue(instructor.is_active)
        self.assertFalse(instructor.is_demo)

        self.assertTrue(
            instructor.check_password("TestPassword123")
        )

        self.assertNotEqual(
            instructor.password_hash,
            "TestPassword123"
        )

        self.assertEqual(self.count_users(), 1)

    def test_invalid_name(self):
        for name in ("", "   ", "A" * 101, None):
            with self.subTest(name=name):

                with self.assertRaises(ApiError) as error:
                    create_instructor(
                        name,
                        "instructor@example.com",
                        "TestPassword123"
                    )

                self.assertEqual(
                    error.exception.code,
                    "invalid_name"
                )

        self.assertEqual(self.count_users(), 0)

    def test_invalid_email(self):
        with self.assertRaises(ApiError) as error:
            create_instructor(
                "Sample Instructor",
                "invalid-email",
                "TestPassword123"
            )

        self.assertEqual(
            error.exception.code,
            "invalid_email"
        )

        self.assertEqual(self.count_users(), 0)

    def test_invalid_password(self):
        passwords = ("short", "x" * 129, " " * 12, None)

        for password in passwords:
            with self.subTest(password=password):

                with self.assertRaises(ApiError) as error:
                    create_instructor(
                        "Sample Instructor",
                        "instructor@example.com",
                        password
                    )

                self.assertEqual(
                    error.exception.code,
                    "invalid_password"
                )

        self.assertEqual(self.count_users(), 0)

    def test_duplicate_instructor(self):
        instructor = create_instructor(
            "Sample Instructor",
            "instructor@example.com",
            "TestPassword123"
        )

        with self.assertRaises(ApiError) as error:
            create_instructor(
                "Another Instructor",
                "INSTRUCTOR@example.com",
                "DifferentPassword123"
            )

        self.assertEqual(error.exception.status, 409)
        self.assertEqual(self.count_users(), 1)

        self.assertTrue(
            instructor.check_password("TestPassword123")
        )

    def test_existing_student_not_promoted(self):
        student = User(
            full_name="Existing Student",
            email="student@example.com",
            role="student"
        )

        student.set_password("StudentPassword123")

        db.session.add(student)
        db.session.commit()

        with self.assertRaises(ApiError):
            create_instructor(
                "Existing Student",
                "student@example.com",
                "DifferentPassword123"
            )

        self.assertEqual(student.role, "student")
        self.assertEqual(self.count_users(), 1)

        self.assertTrue(
            student.check_password("StudentPassword123")
        )

    def test_provisioned_instructor_can_login(self):
        create_instructor(
            "Sample Instructor",
            "instructor@example.com",
            "TestPassword123"
        )

        client = self.app.test_client()

        csrf = client.get("/api/auth/csrf")

        self.assertEqual(csrf.status_code, 200)

        token = csrf.get_json()["csrf_token"]

        response = client.post(
            "/api/auth/login",
            json={
                "email": "instructor@example.com",
                "password": "TestPassword123"
            },
            headers={
                "X-CSRFToken": token
            }
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.get_json()["role"],
            "instructor"
        )

        self.assertNotIn(
            "password_hash",
            response.get_json()
        )

    def test_password_confirmation_mismatch(self):
        with patch(
            "scripts.provision_instructor.create_app",
            return_value=self.app
        ), patch(
            "builtins.input",
            side_effect=[
                "Sample Instructor",
                "instructor@example.com"
            ]
        ), patch(
            "scripts.provision_instructor.getpass",
            side_effect=[
                "TestPassword123",
                "DifferentPassword123"
            ]
        ), patch("builtins.print"):

            result = main()

        self.assertEqual(result, 1)
        self.assertEqual(self.count_users(), 0)


if __name__ == "__main__":
    unittest.main()
