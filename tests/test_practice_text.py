
# TypeTrack - CS-27
# Practice text API tests
# ELEC4 Python Case Study Project

import unittest
from datetime import datetime, timedelta, timezone

from app import create_app
from extensions import db
from models import User, PracticeText, TypingAttempt


class TestPracticeTextAPI(unittest.TestCase):

    def setUp(self):
        self.app = create_app({
            "TESTING": True,
            "SECRET_KEY": "test-only-secret",
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "WTF_CSRF_ENABLED": True
        })

        with self.app.app_context():
            db.create_all()

            instructor = User(
                full_name="Test Instructor",
                email="instructor@example.com",
                role="instructor"
            )

            other_instructor = User(
                full_name="Other Instructor",
                email="other@example.com",
                role="instructor"
            )

            student = User(
                full_name="Test Student",
                email="student@example.com",
                role="student"
            )

            for user in (
                instructor,
                other_instructor,
                student
            ):
                user.set_password("TestPassword123")
                db.session.add(user)

            db.session.flush()

            self.instructor_id = instructor.id
            self.student_id = student.id

            passage = PracticeText(
                created_by=instructor.id,
                title="Beginner Passage",
                content="Practice typing every day to improve your skills.",
                difficulty="beginner",
                source="original"
            )

            benchmark = PracticeText(
                created_by=instructor.id,
                title="Beginner Benchmark",
                content="Regular typing practice improves speed and accuracy.",
                difficulty="beginner",
                source="seed",
                benchmark_key="beginner-v1",
                benchmark_revision=1
            )

            db.session.add_all([passage, benchmark])
            db.session.commit()

            self.text_id = passage.id
            self.benchmark_id = benchmark.id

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

        return {
            "X-CSRFToken": response.get_json()["csrf_token"]
        }

    def login(self, email="instructor@example.com"):
        response = self.client.post(
            "/api/auth/login",
            json={
                "email": email,
                "password": "TestPassword123"
            },
            headers=self.csrf_headers()
        )

        self.assertEqual(response.status_code, 200)

    def passage_data(self, **changes):
        data = {
            "title": "New Practice Passage",
            "content": "Consistent practice helps improve typing accuracy.",
            "difficulty": "intermediate"
        }

        data.update(changes)

        return data

    def create_passage(self, **changes):
        return self.client.post(
            "/api/practice-texts",
            json=self.passage_data(**changes),
            headers=self.csrf_headers()
        )

    def update_passage(self, text_id, **changes):
        return self.client.put(
            f"/api/practice-texts/{text_id}",
            json=self.passage_data(**changes),
            headers=self.csrf_headers()
        )

    def delete_passage(self, text_id):
        return self.client.delete(
            f"/api/practice-texts/{text_id}",
            headers=self.csrf_headers()
        )

    def add_attempt(self):
        """Create an isolated historical reference."""

        with self.app.app_context():
            passage = db.session.get(
                PracticeText,
                self.text_id
            )

            now = datetime.now(timezone.utc)

            attempt = TypingAttempt(
                student_id=self.student_id,
                text_id=passage.id,
                mode="practice",
                status="started",
                target_text_snapshot=passage.content,
                difficulty_snapshot=passage.difficulty,
                duration_seconds=60,
                started_at=now,
                deadline_at=now + timedelta(seconds=60)
            )

            db.session.add(attempt)
            db.session.commit()

            return attempt.id

    def test_unauthenticated_access(self):
        response = self.client.get("/api/practice-texts")

        self.assertEqual(response.status_code, 401)

    def test_list_passages(self):
        self.login("student@example.com")

        response = self.client.get("/api/practice-texts")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["total"], 2)

    def test_get_passage(self):
        self.login("student@example.com")

        response = self.client.get(
            f"/api/practice-texts/{self.text_id}"
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("content", response.get_json())

    def test_unknown_passage(self):
        self.login()

        response = self.client.get(
            "/api/practice-texts/999999"
        )

        self.assertEqual(response.status_code, 404)

    def test_create_passage(self):
        self.login()

        response = self.create_passage()

        self.assertEqual(response.status_code, 201)
        self.assertIn("Location", response.headers)

        text_id = response.get_json()["id"]

        with self.app.app_context():
            passage = db.session.get(PracticeText, text_id)

            self.assertEqual(
                passage.created_by,
                self.instructor_id
            )

            self.assertEqual(passage.source, "original")
            self.assertTrue(passage.is_active)
            self.assertFalse(passage.is_benchmark)

    def test_invalid_passage(self):
        self.login()

        cases = [
            {"title": ""},
            {"title": "A" * 121},
            {"content": "Too short"},
            {"content": "A" * 2001},
            {"content": " " * 20},
            {"content": "Typing practice with \n a newline."},
            {"content": "Typing practice with a non-ASCII é."},
            {"difficulty": "expert"},
            {"difficulty": []},
            {"benchmark_key": "unauthorized"}
        ]

        for changes in cases:
            with self.subTest(changes=changes):
                response = self.create_passage(**changes)

                self.assertEqual(
                    response.status_code,
                    400
                )

    def test_content_boundaries(self):
        self.login()

        for content in ("A" * 20, "A" * 2000):
            with self.subTest(length=len(content)):
                response = self.create_passage(
                    content=content,
                    title="A" * 120
                )

                self.assertEqual(
                    response.status_code,
                    201
                )

    def test_preserve_content_spaces(self):
        self.login()

        content = "  Practice typing every day.  "

        response = self.create_passage(content=content)

        self.assertEqual(response.status_code, 201)

        text_id = response.get_json()["id"]

        result = self.client.get(
            f"/api/practice-texts/{text_id}"
        )

        self.assertEqual(
            result.get_json()["content"],
            content
        )

    def test_student_cannot_modify_passages(self):
        self.login("student@example.com")

        self.assertEqual(
            self.create_passage().status_code,
            403
        )

        self.assertEqual(
            self.update_passage(self.text_id).status_code,
            403
        )

        self.assertEqual(
            self.delete_passage(self.text_id).status_code,
            403
        )

    def test_other_instructor_cannot_modify(self):
        self.login("other@example.com")

        self.assertEqual(
            self.update_passage(self.text_id).status_code,
            404
        )

        self.assertEqual(
            self.delete_passage(self.text_id).status_code,
            404
        )

    def test_update_owned_passage(self):
        self.login()

        response = self.update_passage(
            self.text_id,
            title="Updated Practice Passage"
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.get_json()["title"],
            "Updated Practice Passage"
        )

    def test_benchmark_protection(self):
        self.login()

        self.assertEqual(
            self.update_passage(
                self.benchmark_id
            ).status_code,
            409
        )

        self.assertEqual(
            self.delete_passage(
                self.benchmark_id
            ).status_code,
            409
        )

    def test_delete_unused_passage(self):
        self.login()

        response = self.delete_passage(self.text_id)

        self.assertEqual(response.status_code, 204)
        self.assertEqual(response.data, b"")

        with self.app.app_context():
            self.assertIsNone(
                db.session.get(PracticeText, self.text_id)
            )

    def test_archive_referenced_passage(self):
        attempt_id = self.add_attempt()

        self.login()

        response = self.delete_passage(self.text_id)

        self.assertEqual(response.status_code, 200)

        self.assertFalse(
            response.get_json()["is_active"]
        )

        with self.app.app_context():
            passage = db.session.get(
                PracticeText,
                self.text_id
            )

            attempt = db.session.get(
                TypingAttempt,
                attempt_id
            )

            self.assertIsNotNone(passage)
            self.assertFalse(passage.is_active)
            self.assertEqual(attempt.text_id, passage.id)

    def test_update_preserves_snapshot(self):
        attempt_id = self.add_attempt()

        with self.app.app_context():
            original = db.session.get(
                TypingAttempt,
                attempt_id
            ).target_text_snapshot

        self.login()

        response = self.update_passage(
            self.text_id,
            content="This passage contains updated practice material."
        )

        self.assertEqual(response.status_code, 200)

        with self.app.app_context():
            attempt = db.session.get(
                TypingAttempt,
                attempt_id
            )

            self.assertEqual(
                attempt.target_text_snapshot,
                original
            )

    def test_student_cannot_read_archived_passage(self):
        with self.app.app_context():
            passage = db.session.get(
                PracticeText,
                self.text_id
            )

            passage.archive()
            db.session.commit()

        self.login("student@example.com")

        response = self.client.get(
            f"/api/practice-texts/{self.text_id}"
        )

        self.assertEqual(response.status_code, 404)

        result = self.client.get("/api/practice-texts")

        self.assertEqual(result.get_json()["total"], 1)

    def test_owner_can_read_archived_passage(self):
        with self.app.app_context():
            passage = db.session.get(
                PracticeText,
                self.text_id
            )

            passage.archive()
            db.session.commit()

        self.login()

        response = self.client.get(
            f"/api/practice-texts/{self.text_id}"
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.get_json()["is_active"])

        result = self.client.get(
            "/api/practice-texts?scope=owned"
        )

        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.get_json()["total"], 1)

    def test_difficulty_filter(self):
        self.login()

        self.assertEqual(
            self.create_passage().status_code,
            201
        )

        response = self.client.get(
            "/api/practice-texts?difficulty=intermediate"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["total"], 1)

    def test_ranked_filter(self):
        self.login("student@example.com")

        response = self.client.get(
            "/api/practice-texts?mode=ranked"
        )

        self.assertEqual(response.status_code, 200)

        items = response.get_json()["items"]

        self.assertEqual(len(items), 1)
        self.assertTrue(items[0]["is_benchmark"])

    def test_student_cannot_use_owned_scope(self):
        self.login("student@example.com")

        response = self.client.get(
            "/api/practice-texts?scope=owned"
        )

        self.assertEqual(response.status_code, 403)

    def test_valid_pagination(self):
        self.login()

        response = self.client.get(
            "/api/practice-texts?page=1&per_page=1"
        )

        self.assertEqual(response.status_code, 200)

        data = response.get_json()

        self.assertEqual(len(data["items"]), 1)
        self.assertEqual(data["total"], 2)
        self.assertEqual(data["per_page"], 1)

    def test_invalid_filters_and_pagination(self):
        self.login()

        queries = [
            "difficulty=expert",
            "mode=unknown",
            "scope=unknown",
            "scope=owned&mode=ranked",
            "page=0",
            "page=abc",
            "per_page=101",
            "page=1&page=2",
            "unexpected=value"
        ]

        for query in queries:
            with self.subTest(query=query):
                response = self.client.get(
                    f"/api/practice-texts?{query}"
                )

                self.assertEqual(
                    response.status_code,
                    400
                )

    def test_missing_csrf(self):
        self.login()

        response = self.client.post(
            "/api/practice-texts",
            json=self.passage_data()
        )

        self.assertEqual(response.status_code, 400)

        self.assertEqual(
            response.get_json()["code"],
            "csrf_invalid"
        )

    def test_invalid_content_type(self):
        self.login()

        response = self.client.post(
            "/api/practice-texts",
            data="not-json",
            content_type="text/plain",
            headers=self.csrf_headers()
        )

        self.assertEqual(response.status_code, 415)

    def test_delete_rejects_body(self):
        self.login()

        response = self.client.delete(
            f"/api/practice-texts/{self.text_id}",
            json={"unexpected": True},
            headers=self.csrf_headers()
        )

        self.assertEqual(response.status_code, 400)


if __name__ == "__main__":
    unittest.main()
