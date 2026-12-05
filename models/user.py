# TypeTrack - CS-27
# User account model
# ELEC4 Python Case Study Project

from datetime import datetime, timezone

from flask_login import UserMixin
from sqlalchemy.orm import validates
from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from extensions import db


class User(UserMixin, db.Model):
    """Represents a student or instructor account."""

    __tablename__ = "users"

    __table_args__ = (
        db.CheckConstraint(
            "role IN ('student', 'instructor')",
            name="ck_users_role"
        ),
        db.CheckConstraint(
            "length(trim(full_name)) BETWEEN 1 AND 100",
            name="ck_users_full_name"
        ),
        db.CheckConstraint(
            "length(email) BETWEEN 1 AND 254",
            name="ck_users_email_length"
        ),
        db.CheckConstraint(
            "email = lower(trim(email))",
            name="ck_users_email_normalized"
        ),
    )

    id = db.Column(db.Integer, primary_key=True)

    full_name = db.Column(
        db.String(100),
        nullable=False
    )

    email = db.Column(
        db.String(254),
        unique=True,
        nullable=False
    )

    password_hash = db.Column(
        db.String(255),
        nullable=False
    )

    role = db.Column(
        db.String(12),
        nullable=False,
        default="student"
    )

    is_active = db.Column(
        db.Boolean,
        nullable=False,
        default=True
    )

    is_demo = db.Column(
        db.Boolean,
        nullable=False,
        default=False
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    @validates("email")
    def normalize_email(self, key, value):
        """Store email addresses in a consistent format."""

        return value.strip().lower()

    def set_password(self, password):
        """Hash a password before storing it."""

        if not isinstance(password, str) or not password:
            raise ValueError("Password cannot be empty.")

        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        """Verify a password against its stored hash."""

        return check_password_hash(
            self.password_hash,
            password
        )

    def has_role(self, role):
        """Check the account's assigned role."""

        return self.role == role

    def __repr__(self):
        return f"<User {self.id}: {self.role}>"