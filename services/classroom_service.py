# TypeTrack - CS-27
# Classroom business logic
# ELEC4 Python Case Study Project

import re

from sqlalchemy.exc import IntegrityError

from exceptions import ApiError
from extensions import db
from models import User, Classroom, ClassMembership
from services.authorization import (
    require_role,
    require_class_owner
)


def classroom_data(classroom, include_code=False):
    """Serialize permitted classroom information."""

    data = {
        "id": classroom.id,
        "class_name": classroom.class_name,
        "section": classroom.section
    }

    if include_code:
        data["join_code"] = classroom.join_code

    return data


def validate_text(value, field, max_length):
    """Validate required classroom text fields."""

    if not isinstance(value, str):
        raise ApiError(
            f"{field} must be a string.",
            "invalid_field"
        )

    value = value.strip()

    if not 1 <= len(value) <= max_length:
        raise ApiError(
            f"{field} must contain 1 to {max_length} characters.",
            "invalid_field"
        )

    return value


def create_classroom(user, data):
    """Create a classroom owned by an instructor."""

    require_role(user, "instructor")

    if set(data) != {"class_name", "section"}:
        raise ApiError(
            "Provide class_name and section only.",
            "invalid_fields"
        )

    name = validate_text(
        data["class_name"],
        "Class name",
        100
    )

    section = validate_text(
        data["section"],
        "Section",
        40
    )

    classroom = Classroom(
        instructor_id=user.id,
        class_name=name,
        section=section
    )

    db.session.add(classroom)
    db.session.commit()

    return classroom_data(classroom, include_code=True)


def join_classroom(user, data):
    """Enroll a student using a classroom join code."""

    require_role(user, "student")

    if set(data) != {"join_code"}:
        raise ApiError(
            "Provide join_code only.",
            "invalid_fields"
        )

    code = data["join_code"]

    if not isinstance(code, str):
        raise ApiError(
            "Join code must be a string.",
            "invalid_join_code"
        )

    code = code.strip().upper()

    if not re.fullmatch(r"[A-F0-9]{12}", code):
        raise ApiError(
            "Invalid classroom join code.",
            "invalid_join_code"
        )

    classroom = db.session.execute(
        db.select(Classroom).where(
            Classroom.join_code == code
        )
    ).scalar_one_or_none()

    if classroom is None:
        raise ApiError(
            "Classroom not found.",
            "class_not_found",
            404
        )

    class_id = classroom.id
    student_id = user.id

    existing_query = db.select(ClassMembership).where(
        ClassMembership.class_id == class_id,
        ClassMembership.student_id == student_id
    )

    existing = db.session.execute(
        existing_query
    ).scalar_one_or_none()

    if existing is not None:
        raise ApiError(
            "You are already enrolled in this classroom.",
            "duplicate_membership",
            409
        )

    membership = ClassMembership(
        class_id=class_id,
        student_id=student_id
    )

    try:
        db.session.add(membership)
        db.session.commit()

    except IntegrityError:
        db.session.rollback()

        existing = db.session.execute(
            existing_query
        ).scalar_one_or_none()

        if existing is not None:
            raise ApiError(
                "You are already enrolled in this classroom.",
                "duplicate_membership",
                409
            ) from None

        raise

    return {
        "id": membership.id,
        "class_id": membership.class_id,
        "student_id": membership.student_id
    }


def list_classrooms(user, page=1, per_page=20):
    """Return only classrooms accessible to the user."""

    require_role(user, "student", "instructor")

    if user.role == "instructor":
        statement = db.select(Classroom).where(
            Classroom.instructor_id == user.id
        )

    else:
        statement = db.select(Classroom).join(
            ClassMembership,
            ClassMembership.class_id == Classroom.id
        ).where(
            ClassMembership.student_id == user.id
        )

    statement = statement.order_by(Classroom.id)

    result = db.paginate(
        statement,
        page=page,
        per_page=per_page,
        max_per_page=100,
        error_out=False
    )

    return {
        "items": [
            classroom_data(
                classroom,
                include_code=(user.role == "instructor")
            )
            for classroom in result.items
        ],
        "page": result.page,
        "per_page": result.per_page,
        "total": result.total
    }


def list_class_members(user, class_id, page=1, per_page=20):
    """Return student records for an owned classroom."""

    require_class_owner(user, class_id)

    statement = db.select(User).join(
        ClassMembership,
        ClassMembership.student_id == User.id
    ).where(
        ClassMembership.class_id == class_id,
        User.role == "student"
    ).order_by(User.id)

    result = db.paginate(
        statement,
        page=page,
        per_page=per_page,
        max_per_page=100,
        error_out=False
    )

    return {
        "items": [
            {
                "student_id": student.id,
                "full_name": student.full_name
            }
            for student in result.items
        ],
        "page": result.page,
        "per_page": result.per_page,
        "total": result.total
    }
