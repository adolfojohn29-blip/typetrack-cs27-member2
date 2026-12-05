# TypeTrack - CS-27
# Classroom and membership models
# ELEC4 Python Case Study Project

import secrets

from datetime import datetime, timezone

from extensions import db


def generate_join_code():
    """Generate a random uppercase class code."""

    return secrets.token_hex(6).upper()


class Classroom(db.Model):
    """Represents a class managed by an instructor."""

    __tablename__ = "classes"

    __table_args__ = (
        db.CheckConstraint(
            "length(trim(class_name)) BETWEEN 1 AND 100",
            name="ck_classes_name"
        ),
        db.CheckConstraint(
            "length(trim(section)) BETWEEN 1 AND 40",
            name="ck_classes_section"
        ),
        db.CheckConstraint(
            "length(join_code) = 12",
            name="ck_classes_join_code_length"
        ),
        db.CheckConstraint(
            "join_code = upper(join_code)",
            name="ck_classes_join_code_uppercase"
        ),
    )

    id = db.Column(db.Integer, primary_key=True)

    instructor_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True
    )

    class_name = db.Column(
        db.String(100),
        nullable=False
    )

    section = db.Column(
        db.String(40),
        nullable=False
    )

    join_code = db.Column(
        db.String(12),
        unique=True,
        nullable=False,
        default=generate_join_code
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    instructor = db.relationship(
        "User",
        foreign_keys=[instructor_id]
    )

    def __repr__(self):
        return f"<Classroom {self.id}: {self.class_name}>"


class ClassMembership(db.Model):
    """Connects a student account to a classroom."""

    __tablename__ = "class_memberships"

    __table_args__ = (
        db.UniqueConstraint(
            "class_id",
            "student_id",
            name="uq_class_student_membership"
        ),
    )

    id = db.Column(db.Integer, primary_key=True)

    class_id = db.Column(
        db.Integer,
        db.ForeignKey("classes.id", ondelete="RESTRICT"),
        nullable=False
    )

    student_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True
    )

    joined_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    classroom = db.relationship("Classroom")

    student = db.relationship(
        "User",
        foreign_keys=[student_id]
    )

    def __repr__(self):
        return (
            f"<Membership class={self.class_id} "
            f"student={self.student_id}>"
        )