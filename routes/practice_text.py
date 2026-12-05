# TypeTrack - CS-27
# Practice text REST API
# ELEC4 Python Case Study Project

from flask import Blueprint, jsonify, request, url_for
from flask_login import current_user, login_required

from exceptions import ApiError
from routes.auth import require_json
from services.text_service import (
    list_texts,
    get_text,
    create_text,
    update_text,
    delete_text
)


practice_text_api = Blueprint(
    "practice_text_api",
    __name__,
    url_prefix="/api"
)


def get_list_parameters():
    """Validate text filters and pagination."""

    allowed = {
        "difficulty",
        "mode",
        "scope",
        "page",
        "per_page"
    }

    if set(request.args) - allowed:
        raise ApiError(
            "Unknown query parameter.",
            "invalid_query"
        )

    for key in request.args:
        if len(request.args.getlist(key)) != 1:
            raise ApiError(
                "Duplicate query parameter.",
                "invalid_query"
            )

    try:
        page = int(request.args.get("page", "1"))

        per_page = int(
            request.args.get("per_page", "20")
        )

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

    return {
        "difficulty": request.args.get("difficulty"),
        "mode": request.args.get("mode", "practice"),
        "scope": request.args.get("scope", "all"),
        "page": page,
        "per_page": per_page
    }


@practice_text_api.after_request
def prevent_caching(response):
    response.headers["Cache-Control"] = "no-store"
    return response


@practice_text_api.get("/practice-texts")
@login_required
def get_passages():
    result = list_texts(
        current_user,
        **get_list_parameters()
    )

    return jsonify(result), 200


@practice_text_api.get("/practice-texts/<int:text_id>")
@login_required
def get_passage(text_id):
    result = get_text(current_user, text_id)

    return jsonify(result), 200


@practice_text_api.post("/practice-texts")
@login_required
def post_passage():
    result = create_text(
        current_user,
        require_json()
    )

    location = url_for(
        "practice_text_api.get_passage",
        text_id=result["id"]
    )

    return jsonify(result), 201, {"Location": location}


@practice_text_api.put("/practice-texts/<int:text_id>")
@login_required
def put_passage(text_id):
    result = update_text(
        current_user,
        text_id,
        require_json()
    )

    return jsonify(result), 200


@practice_text_api.delete("/practice-texts/<int:text_id>")
@login_required
def delete_passage(text_id):
    if request.get_data():
        raise ApiError(
            "DELETE does not accept a request body.",
            "invalid_fields"
        )

    result, status = delete_text(
        current_user,
        text_id
    )

    if status == 204:
        return "", 204

    return jsonify(result), status
