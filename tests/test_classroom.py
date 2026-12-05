# TypeTrack - CS-27
# Classroom and authorization tests
# ELEC4 Python Case Study Project

import unittest

from app import create_app
from extensions import db
from models import User, Classroom


class TestClassroomAPI(unittest.TestCase):

    def setUp(self):
        self.app = create_app({
            "TESTING": True,
            "SECRET_KEY": "test-only-secret",
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "WTF_CSRF_ENABLED": True
        })

        self.client = self.app.test_client()

        with self.app.app_context():
            db.create_all()

            accounts = [
                ("Instructor One", "teacher1@example.com", "instructor"),
                ("Instructor Two", "teacher2@example.com", "instructor"),
                ("Student One", "student1@example.com", "student"),
                ("Student Two", "student2@example.com", "student")
            ]

            for name, email, role in accounts:
                user = User(
                    full_name=name,
                    email=email,
                    role=role
                )

                user.set_password("SamplePassword123")
                db.session.add(user)

            db.session.commit()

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

        return {
            "X-CSRFToken": response.get_json()["csrf_token"]
        }

    def post_json(self, path, data):
        return self.client.post(
            path,
            json=data,
            headers=self.csrf_headers()
        )

    def login(self, email):
        response = self.post_json(
            "/api/auth/login",
            {
                "email": email,
                "password": "SamplePassword123"
            }
        )

        self.assertEqual(response.status_code, 200)

    def create_class(self):
        self.login("teacher1@example.com")

        response = self.post_json(
            "/api/classes",
            {
                "class_name": "Typing Fundamentals",
                "section": "BSIT IV-A"
            }
        )

        self.assertEqual(response.status_code, 201)

        return response.get_json()

    def join_class(self, code):
        self.login("student1@example.com")

        return self.post_json(
            "/api/class-memberships",
            {"join_code": code}
        )

    def test_create_class(self):
        classroom = self.create_class()

        self.assertEqual(
            classroom["class_name"],
            "Typing Fundamentals"
        )

        self.assertEqual(len(classroom["join_code"]), 12)

        with self.app.app_context():
            saved = db.session.get(
                Classroom,
                classroom["id"]
            )

            self.assertEqual(
                saved.instructor.email,
                "teacher1@example.com"
            )

    def test_invalid_class_input(self):
        self.login("teacher1@example.com")

        cases = [
            {"class_name": "", "section": "IV-A"},
            {"class_name": "A" * 101, "section": "IV-A"},
            {"class_name": "Typing", "section": "A" * 41},
            {"class_name": "Typing"},
            {"class_name": "Typing", "section": 123}
        ]

        for data in cases:
            with self.subTest(data=data):
                response = self.post_json(
                    "/api/classes",
                    data
                )

                self.assertEqual(response.status_code, 400)

    def test_student_cannot_create_class(self):
        self.login("student1@example.com")

        response = self.post_json(
            "/api/classes",
            {
                "class_name": "Unauthorized Class",
                "section": "IV-A"
            }
        )

        self.assertEqual(response.status_code, 403)

    def test_join_class(self):
        classroom = self.create_class()

        response = self.join_class(
            classroom["join_code"].lower()
        )

        self.assertEqual(response.status_code, 201)

        self.assertEqual(
            response.get_json()["class_id"],
            classroom["id"]
        )

    def test_duplicate_enrollment(self):
        classroom = self.create_class()

        self.assertEqual(
            self.join_class(
                classroom["join_code"]
            ).status_code,
            201
        )

        response = self.post_json(
            "/api/class-memberships",
            {"join_code": classroom["join_code"]}
        )

        self.assertEqual(response.status_code, 409)

    def test_invalid_join_code(self):
        self.login("student1@example.com")

        response = self.post_json(
            "/api/class-memberships",
            {"join_code": "invalid"}
        )

        self.assertEqual(response.status_code, 400)

    def test_unknown_join_code(self):
        self.login("student1@example.com")

        response = self.post_json(
            "/api/class-memberships",
            {"join_code": "FFFFFFFFFFFF"}
        )

        self.assertEqual(response.status_code, 404)

    def test_instructor_cannot_join_class(self):
        classroom = self.create_class()

        response = self.post_json(
            "/api/class-memberships",
            {"join_code": classroom["join_code"]}
        )

        self.assertEqual(response.status_code, 403)

    def test_class_list_permissions(self):
        classroom = self.create_class()

        owner_response = self.client.get("/api/classes")
        owner_data = owner_response.get_json()

        self.assertEqual(owner_response.status_code, 200)
        self.assertEqual(owner_data["total"], 1)

        self.assertIn(
            "join_code",
            owner_data["items"][0]
        )

        self.login("teacher2@example.com")

        self.assertEqual(
            self.client.get("/api/classes").get_json()["total"],
            0
        )

        self.join_class(classroom["join_code"])

        student_data = self.client.get(
            "/api/classes"
        ).get_json()

        self.assertEqual(student_data["total"], 1)

        self.assertNotIn(
            "join_code",
            student_data["items"][0]
        )

        self.login("student2@example.com")

        self.assertEqual(
            self.client.get("/api/classes").get_json()["total"],
            0
        )

    def test_owner_can_view_members(self):
        classroom = self.create_class()
        self.join_class(classroom["join_code"])

        self.login("teacher1@example.com")

        response = self.client.get(
            f"/api/classes/{classroom['id']}/members"
        )

        self.assertEqual(response.status_code, 200)

        data = response.get_json()

        self.assertEqual(data["total"], 1)

        self.assertEqual(
            data["items"][0]["full_name"],
            "Student One"
        )

        self.assertNotIn("email", data["items"][0])
        self.assertNotIn("password_hash", data["items"][0])

    def test_other_instructor_cannot_view_members(self):
        classroom = self.create_class()

        self.login("teacher2@example.com")

        response = self.client.get(
            f"/api/classes/{classroom['id']}/members"
        )

        self.assertEqual(response.status_code, 404)

    def test_student_cannot_view_members(self):
        classroom = self.create_class()
        self.join_class(classroom["join_code"])

        response = self.client.get(
            f"/api/classes/{classroom['id']}/members"
        )

        self.assertEqual(response.status_code, 403)

    def test_unauthenticated_access(self):
        response = self.client.get("/api/classes")

        self.assertEqual(response.status_code, 401)

    def test_invalid_pagination(self):
        self.login("teacher1@example.com")

        queries = [
            "?page=0",
            "?page=abc",
            "?per_page=101",
            "?per_page=0"
        ]

        for query in queries:
            with self.subTest(query=query):
                response = self.client.get(
                    "/api/classes" + query
                )

                self.assertEqual(response.status_code, 400)

    def test_valid_pagination(self):
        self.create_class()

        response = self.client.get(
            "/api/classes?page=1&per_page=1"
        )

        self.assertEqual(response.status_code, 200)

        data = response.get_json()

        self.assertEqual(len(data["items"]), 1)
        self.assertEqual(data["page"], 1)
        self.assertEqual(data["per_page"], 1)
        self.assertEqual(data["total"], 1)

    def test_missing_csrf(self):
        self.login("teacher1@example.com")

        response = self.client.post(
            "/api/classes",
            json={
                "class_name": "Typing",
                "section": "IV-A"
            }
        )

        self.assertEqual(response.status_code, 400)

        self.assertEqual(
            response.get_json()["code"],
            "csrf_invalid"
        )


if __name__ == "__main__":
    unittest.main()
