# TypeTrack - CS-27
# Account and classroom model tests
# ELEC4 Python Case Study Project

import unittest

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app import create_app
from extensions import db
from models import User, Classroom, ClassMembership


class TestModels(unittest.TestCase):

    def setUp(self):
        """Prepare an isolated database for every test."""

        self.app = create_app({
            "TESTING": True,
            "SECRET_KEY": "test-only-secret",
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"
        })

        self.context = self.app.app_context()
        self.context.push()

        self.addCleanup(self.context.pop)

        db.create_all()

    def tearDown(self):
        """Remove temporary records and close connections."""

        db.session.remove()
        db.drop_all()
        db.engine.dispose()

    def create_user(self, email, role="student"):
        """Create a fictional test account."""

        user = User(
            full_name="Demo Test User",
            email=email,
            role=role
        )

        user.set_password("SamplePassword123")

        db.session.add(user)
        db.session.commit()

        return user

    def create_classroom(self):
        """Create a classroom with a valid instructor."""

        instructor = self.create_user(
            "instructor@example.com",
            "instructor"
        )

        classroom = Classroom(
            instructor_id=instructor.id,
            class_name="Typing Fundamentals",
            section="BSIT IV-A"
        )

        db.session.add(classroom)
        db.session.commit()

        return classroom

    def test_create_user(self):
        user = self.create_user("student@example.com")

        self.assertIsNotNone(user.id)
        self.assertEqual(user.role, "student")
        self.assertTrue(user.is_active)
        self.assertFalse(user.is_demo)

    def test_password_hashing(self):
        user = self.create_user("student@example.com")

        self.assertNotEqual(
            user.password_hash,
            "SamplePassword123"
        )

        self.assertTrue(
            user.check_password("SamplePassword123")
        )

        self.assertFalse(
            user.check_password("IncorrectPassword")
        )

    def test_empty_password(self):
        user = User()

        with self.assertRaises(ValueError):
            user.set_password("")

    def test_email_normalization(self):
        user = self.create_user(" STUDENT@EXAMPLE.COM ")

        self.assertEqual(
            user.email,
            "student@example.com"
        )

    def test_duplicate_email(self):
        self.create_user("student@example.com")

        with self.assertRaises(IntegrityError):
            self.create_user("STUDENT@example.com")

        db.session.rollback()

    def test_invalid_role(self):
        with self.assertRaises(IntegrityError):
            self.create_user(
                "invalid@example.com",
                "administrator"
            )

        db.session.rollback()

    def test_user_role_methods(self):
        user = self.create_user("student@example.com")

        self.assertTrue(user.has_role("student"))
        self.assertFalse(user.has_role("instructor"))

        # Inherited method from Flask-Login UserMixin
        self.assertEqual(user.get_id(), str(user.id))

    def test_create_classroom(self):
        classroom = self.create_classroom()

        self.assertIsNotNone(classroom.id)

        self.assertEqual(
            classroom.instructor.role,
            "instructor"
        )

        self.assertEqual(len(classroom.join_code), 12)

        self.assertEqual(
            classroom.join_code,
            classroom.join_code.upper()
        )

    def test_create_membership(self):
        classroom = self.create_classroom()
        student = self.create_user("student@example.com")

        membership = ClassMembership(
            class_id=classroom.id,
            student_id=student.id
        )

        db.session.add(membership)
        db.session.commit()

        self.assertIsNotNone(membership.id)
        self.assertEqual(membership.student.id, student.id)

    def test_duplicate_membership(self):
        classroom = self.create_classroom()
        student = self.create_user("student@example.com")

        first = ClassMembership(
            class_id=classroom.id,
            student_id=student.id
        )

        db.session.add(first)
        db.session.commit()

        duplicate = ClassMembership(
            class_id=classroom.id,
            student_id=student.id
        )

        db.session.add(duplicate)

        with self.assertRaises(IntegrityError):
            db.session.commit()

        db.session.rollback()

    def test_invalid_foreign_key(self):
        classroom = Classroom(
            instructor_id=99999,
            class_name="Invalid Class",
            section="Test"
        )

        db.session.add(classroom)

        with self.assertRaises(IntegrityError):
            db.session.commit()

        db.session.rollback()

    def test_foreign_keys_enabled(self):
        result = db.session.execute(
            text("PRAGMA foreign_keys")
        ).scalar()

        self.assertEqual(result, 1)


if __name__ == "__main__":
    unittest.main()
