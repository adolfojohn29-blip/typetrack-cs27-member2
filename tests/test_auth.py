# TypeTrack - CS-27
# Authentication API tests
# ELEC4 Python Case Study Project

import unittest

from app import create_app
from extensions import db
from models import User


class TestAuthentication(unittest.TestCase):

    def setUp(self):
        self.app = create_app({
            "TESTING": True,
            "SECRET_KEY": "test-only-secret",
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "WTF_CSRF_ENABLED": True
        })

        with self.app.app_context():
            db.create_all()

        self.client = self.app.test_client()

    def tearDown(self):
        with self.app.app_context():
            try:
                db.session.remove()
                db.drop_all()

            finally:
                db.session.remove()
                db.engine.dispose()

    def csrf_headers(self):
        response = self.client.get("/api/auth/csrf")

        self.assertEqual(response.status_code, 200)

        token = response.get_json()["csrf_token"]

        return {"X-CSRFToken": token}

    def post_json(self, path, data):
        return self.client.post(
            path,
            json=data,
            headers=self.csrf_headers()
        )

    def student_data(self, **changes):
        data = {
            "full_name": "Demo Student",
            "email": "student@example.com",
            "password": "SamplePassword123"
        }

        data.update(changes)

        return data

    def register_student(self):
        return self.post_json(
            "/api/users",
            self.student_data()
        )

    def login_student(self, **changes):
        data = {
            "email": "student@example.com",
            "password": "SamplePassword123"
        }

        data.update(changes)

        return self.post_json("/api/auth/login", data)

    def test_registration(self):
        response = self.register_student()

        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            response.get_json()["role"],
            "student"
        )

        self.assertNotIn(
            "password_hash",
            response.get_json()
        )

        with self.app.app_context():
            user = db.session.execute(
                db.select(User).where(
                    User.email == "student@example.com"
                )
            ).scalar_one()

            self.assertTrue(
                user.check_password("SamplePassword123")
            )

            self.assertNotEqual(
                user.password_hash,
                "SamplePassword123"
            )

    def test_invalid_registration(self):
        cases = [
            {"full_name": ""},
            {"full_name": "A" * 101},
            {"email": "invalid-email"},
            {"password": "short"},
            {"password": "x" * 129}
        ]

        for changes in cases:
            with self.subTest(changes=changes):
                response = self.post_json(
                    "/api/users",
                    self.student_data(**changes)
                )

                self.assertEqual(
                    response.status_code,
                    400
                )

    def test_instructor_role_injection(self):
        response = self.post_json(
            "/api/users",
            self.student_data(role="instructor")
        )

        self.assertEqual(response.status_code, 400)

    def test_duplicate_registration(self):
        self.assertEqual(
            self.register_student().status_code,
            201
        )

        response = self.post_json(
            "/api/users",
            self.student_data(
                email="STUDENT@example.com"
            )
        )

        self.assertEqual(response.status_code, 409)

    def test_login_and_logout(self):
        self.register_student()

        response = self.login_student()

        self.assertEqual(response.status_code, 200)

        profile = self.client.get("/api/me")

        self.assertEqual(profile.status_code, 200)
        self.assertEqual(
            profile.get_json()["role"],
            "student"
        )

        logout = self.post_json(
            "/api/auth/logout",
            {}
        )

        self.assertEqual(logout.status_code, 204)

        self.assertEqual(
            self.client.get("/api/me").status_code,
            401
        )

    def test_wrong_password(self):
        self.register_student()

        response = self.login_student(
            password="WrongPassword123"
        )

        self.assertEqual(response.status_code, 401)

    def test_inactive_account(self):
        self.register_student()

        with self.app.app_context():
            user = db.session.execute(
                db.select(User)
            ).scalar_one()

            user.is_active = False
            db.session.commit()

        response = self.login_student()

        self.assertEqual(response.status_code, 401)

    def test_instructor_login(self):
        with self.app.app_context():
            instructor = User(
                full_name="Demo Instructor",
                email="instructor@example.com",
                role="instructor"
            )

            instructor.set_password("SamplePassword123")

            db.session.add(instructor)
            db.session.commit()

        response = self.post_json(
            "/api/auth/login",
            {
                "email": "instructor@example.com",
                "password": "SamplePassword123"
            }
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.get_json()["role"],
            "instructor"
        )

    def test_unauthenticated_profile(self):
        response = self.client.get("/api/me")

        self.assertEqual(response.status_code, 401)

    def test_missing_csrf_token(self):
        response = self.client.post(
            "/api/users",
            json=self.student_data()
        )

        self.assertEqual(response.status_code, 400)

        self.assertEqual(
            response.get_json()["code"],
            "csrf_invalid"
        )

    def test_invalid_content_type(self):
        response = self.client.post(
            "/api/users",
            data="not-json",
            content_type="text/plain",
            headers=self.csrf_headers()
        )

        self.assertEqual(response.status_code, 415)

    def test_invalid_json(self):
        response = self.client.post(
            "/api/users",
            data="{invalid-json",
            content_type="application/json",
            headers=self.csrf_headers()
        )

        self.assertEqual(response.status_code, 400)


if __name__ == "__main__":
    unittest.main()
