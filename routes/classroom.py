# TypeTrack - CS-27
# Classroom REST API
# ELEC4 Python Case Study Project

from flask import Blueprint, jsonify, request
from flask_login import current_user, login_required

from exceptions import ApiError
from routes.auth import require_json
from services.classroom_service import (
    create_classroom,
    join_classroom,
    list_classrooms,
    list_class_members
)


classroom_api = Blueprint(
    "classroom_api",
    __name__,
    url_prefix="/api"
)


def get_pagination():
    """Validate pagination query parameters."""

    if set(request.args) - {"page", "per_page"}:
        raise ApiError(
            "Unknown query parameter.",
            "invalid_pagination"
        )

    try:
        page = int(request.args.get("page", "1"))
        per_page = int(request.args.get("per_page", "20"))

    except (TypeError, ValueError):
        raise ApiError(
            "Pagination values must be integers.",
            "invalid_pagination"
        ) from None

    if not 1 <= page <= 1000000 or not 1 <= per_page <= 100:
        raise ApiError(
            "Invalid pagination range.",
            "invalid_pagination"
        )

    return page, per_page


@classroom_api.after_request
def prevent_caching(response):
    response.headers["Cache-Control"] = "no-store"
    return response


@classroom_api.get("/classes")
@login_required
def get_classes():
    page, per_page = get_pagination()

    result = list_classrooms(
        current_user,
        page,
        per_page
    )

    return jsonify(result), 200


@classroom_api.post("/classes")
@login_required
def post_classroom():
    data = require_json()

    result = create_classroom(
        current_user,
        data
    )

    return jsonify(result), 201


@classroom_api.post("/class-memberships")
@login_required
def post_membership():
    data = require_json()

    result = join_classroom(
        current_user,
        data
    )

    return jsonify(result), 201


@classroom_api.get("/classes/<int:class_id>/members")
@login_required
def get_members(class_id):
    page, per_page = get_pagination()

    result = list_class_members(
        current_user,
        class_id,
        page,
        per_page
    )

    return jsonify(result), 200
