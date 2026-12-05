# TypeTrack - CS-27
# Typing database model tests
# ELEC4 Python Case Study Project

import unittest

from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy.exc import IntegrityError

from app import create_app
from extensions import db
from models import (
    User,
    PracticeText,
    TypingAttempt,
    CharacterError
)


class TestTypingModels(unittest.TestCase):

    def setUp(self):
        self.app = create_app({
            "TESTING": True,
            "SECRET_KEY": "test-only-secret",
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"
        })

        self.context = self.app.app_context()
        self.context.push()
        self.addCleanup(self.context.pop)

        db.create_all()

        self.instructor = User(
            full_name="Demo Instructor",
            email="instructor@example.com",
            role="instructor"
        )

        self.instructor.set_password("DemoPassword123")

        self.student = User(
            full_name="Demo Student",
            email="student@example.com",
            role="student"
        )

        self.student.set_password("DemoPassword123")

        db.session.add_all([
            self.instructor,
            self.student
        ])

        db.session.commit()

        self.practice_text = PracticeText(
            created_by=self.instructor.id,
            title="Basic Typing",
            content="The quick brown fox jumps over the lazy dog.",
            difficulty="beginner"
        )

        db.session.add(self.practice_text)
        db.session.commit()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        db.engine.dispose()

    def assert_invalid_record(self, record):
        """Verify that an invalid record cannot be saved."""

        db.session.add(record)

        with self.assertRaises(IntegrityError):
            db.session.commit()

        db.session.rollback()

    def create_attempt(self, **changes):
        """Create a typing session for testing."""

        now = datetime.now(timezone.utc)

        values = {
            "student_id": self.student.id,
            "text_id": self.practice_text.id,
            "target_text_snapshot": self.practice_text.content,
            "difficulty_snapshot": "beginner",
            "duration_seconds": 60,
            "started_at": now,
            "deadline_at": now + timedelta(seconds=60)
        }

        values.update(changes)

        return TypingAttempt(**values)

    def create_completed_attempt(self, **changes):
        """Prepare a fictional completed result."""

        now = datetime.now(timezone.utc)

        values = {
            "status": "completed",
            "started_at": now - timedelta(seconds=60),
            "deadline_at": now,
            "completed_at": now,
            "elapsed_ms": 60000,
            "typed_text": "Thx",
            "event_json": (
                '[{"seq":1,"t_ms":100,"type":"char","char":"T"},'
                '{"seq":2,"t_ms":200,"type":"char","char":"h"},'
                '{"seq":3,"t_ms":300,"type":"char","char":"x"}]'
            ),
            "total_keystrokes": 3,
            "correct_keystrokes": 2,
            "incorrect_chars": 1,
            "correct_final_chars": 2,
            "wpm": Decimal("0.4000"),
            "accuracy": Decimal("66.6667")
        }

        values.update(changes)

        attempt = self.create_attempt(**values)

        db.session.add(attempt)
        db.session.commit()

        return attempt

    def test_create_practice_text(self):
        self.assertIsNotNone(self.practice_text.id)
        self.assertTrue(self.practice_text.is_active)
        self.assertFalse(self.practice_text.is_benchmark)

    def test_invalid_difficulty(self):
        record = PracticeText(
            created_by=self.instructor.id,
            title="Invalid Difficulty",
            content="This passage is long enough for testing.",
            difficulty="expert"
        )

        self.assert_invalid_record(record)

    def test_archive_practice_text(self):
        self.practice_text.archive()
        db.session.commit()

        self.assertFalse(self.practice_text.is_active)

    def test_incomplete_benchmark_pair(self):
        record = PracticeText(
            created_by=self.instructor.id,
            title="Invalid Benchmark",
            content="This is a valid sample typing passage.",
            difficulty="beginner",
            benchmark_key="beginner-v1"
        )

        self.assert_invalid_record(record)

    def test_create_started_attempt(self):
        attempt = self.create_attempt()

        db.session.add(attempt)
        db.session.commit()

        self.assertEqual(attempt.status, "started")
        self.assertIsNone(attempt.wpm)
        self.assertFalse(attempt.is_completed)

    def test_invalid_duration(self):
        attempt = self.create_attempt(
            duration_seconds=10
        )

        self.assert_invalid_record(attempt)

    def test_completed_attempt(self):
        attempt = self.create_completed_attempt()

        self.assertTrue(attempt.is_completed)
        self.assertEqual(
            attempt.accuracy,
            Decimal("66.6667")
        )

    def test_missing_completed_scores(self):
        attempt = self.create_attempt(
            status="completed"
        )

        self.assert_invalid_record(attempt)

    def test_invalid_accuracy(self):
        attempt = self.create_attempt(
            status="completed",
            elapsed_ms=60000,
            completed_at=datetime.now(timezone.utc),
            typed_text="T",
            event_json="[]",
            total_keystrokes=1,
            correct_keystrokes=1,
            incorrect_chars=0,
            correct_final_chars=1,
            wpm=Decimal("0.2000"),
            accuracy=Decimal("105.0000")
        )

        self.assert_invalid_record(attempt)

    def test_ranked_attempt_requires_class_and_benchmark(self):
        attempt = self.create_attempt(
            mode="ranked"
        )

        self.assert_invalid_record(attempt)

    def test_create_character_error(self):
        attempt = self.create_completed_attempt()

        error = CharacterError(
            attempt_id=attempt.id,
            expected_char="e",
            actual_char="x",
            error_count=1
        )

        db.session.add(error)
        db.session.commit()

        self.assertEqual(error.error_count, 1)
        self.assertEqual(error.attempt.id, attempt.id)

    def test_invalid_character_error_count(self):
        attempt = self.create_completed_attempt()

        error = CharacterError(
            attempt_id=attempt.id,
            expected_char="e",
            actual_char="x",
            error_count=0
        )

        self.assert_invalid_record(error)

    def test_duplicate_character_error(self):
        attempt = self.create_completed_attempt()

        first = CharacterError(
            attempt_id=attempt.id,
            expected_char="e",
            actual_char="x",
            error_count=1
        )

        db.session.add(first)
        db.session.commit()

        duplicate = CharacterError(
            attempt_id=attempt.id,
            expected_char="e",
            actual_char="x",
            error_count=2
        )

        self.assert_invalid_record(duplicate)

    def test_snapshot_preserves_original_text(self):
        attempt = self.create_attempt()

        db.session.add(attempt)
        db.session.commit()

        original = attempt.target_text_snapshot

        self.practice_text.content = (
            "This passage has been updated by an instructor."
        )

        db.session.commit()

        self.assertEqual(
            attempt.target_text_snapshot,
            original
        )


if __name__ == "__main__":
    unittest.main()
