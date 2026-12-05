# TypeTrack - CS-27
# Role and ownership authorization
# ELEC4 Python Case Study Project

from exceptions import ApiError
from extensions import db
from models import Classroom, ClassMembership


def require_role(user, *allowed_roles):
    """Verify authentication and permitted account roles."""

    if not user.is_authenticated or not user.is_active:
        raise ApiError(
            "Authentication is required.",
            "authentication_required",
            401
        )

    if user.role not in allowed_roles:
        raise ApiError(
            "You do not have permission for this action.",
            "forbidden",
            403
        )


def require_class_owner(user, class_id):
    """Allow only the instructor who owns the classroom."""

    require_role(user, "instructor")

    classroom = db.session.get(Classroom, class_id)

    if classroom is None or classroom.instructor_id != user.id:
        raise ApiError(
            "Classroom not found.",
            "class_not_found",
            404
        )

    return classroom


def require_class_access(user, class_id):
    """Allow the class owner or an enrolled student."""

    require_role(user, "student", "instructor")

    if user.role == "instructor":
        return require_class_owner(user, class_id)

    classroom = db.session.get(Classroom, class_id)

    membership = db.session.execute(
        db.select(ClassMembership).where(
            ClassMembership.class_id == class_id,
            ClassMembership.student_id == user.id
        )
    ).scalar_one_or_none()

    if classroom is None or membership is None:
        raise ApiError(
            "Classroom not found.",
            "class_not_found",
            404
        )

    return classroom
