# TypeTrack - CS-27
# Practice text business logic
# ELEC4 Python Case Study Project

from sqlalchemy.exc import IntegrityError

from exceptions import ApiError
from extensions import db
from models import PracticeText, TypingAttempt
from services.authorization import require_role


DIFFICULTIES = {
    "beginner",
    "intermediate",
    "advanced"
}


def text_data(passage, include_content=False):
    """Serialize permitted practice text information."""

    data = {
        "id": passage.id,
        "title": passage.title,
        "difficulty": passage.difficulty,
        "is_active": passage.is_active,
        "is_benchmark": passage.is_benchmark
    }

    if include_content:
        data["content"] = passage.content

    return data


def validate_text(data):
    """Validate title, passage content and difficulty."""

    if not isinstance(data, dict) or set(data) != {
        "title", "content", "difficulty"
    }:
        raise ApiError(
            "Provide title, content and difficulty only.",
            "invalid_fields"
        )

    title = data["title"]
    content = data["content"]
    difficulty = data["difficulty"]

    if not isinstance(title, str):
        raise ApiError(
            "Title must be a string.",
            "invalid_title"
        )

    title = title.strip()

    if not 1 <= len(title) <= 120:
        raise ApiError(
            "Title must contain 1 to 120 characters.",
            "invalid_title"
        )

    if (
        not isinstance(content, str)
        or not 20 <= len(content) <= 2000
        or not content.strip()
    ):
        raise ApiError(
            "Content must contain 20 to 2000 characters.",
            "invalid_content"
        )

    if any(not 32 <= ord(char) <= 126 for char in content):
        raise ApiError(
            "Content must use printable ASCII characters.",
            "invalid_content"
        )

    if (
        not isinstance(difficulty, str)
        or difficulty not in DIFFICULTIES
    ):
        raise ApiError(
            "Invalid difficulty level.",
            "invalid_difficulty"
        )

    return {
        "title": title,
        "content": content,
        "difficulty": difficulty
    }


def find_text(text_id):
    """Retrieve an existing passage."""

    if not 1 <= text_id <= 2147483647:
        raise ApiError(
            "Practice text not found.",
            "text_not_found",
            404
        )

    passage = db.session.get(PracticeText, text_id)

    if passage is None:
        raise ApiError(
            "Practice text not found.",
            "text_not_found",
            404
        )

    return passage


def require_text_owner(user, text_id):
    """Allow only the owner to modify a custom passage."""

    require_role(user, "instructor")

    passage = find_text(text_id)

    if passage.created_by != user.id:
        raise ApiError(
            "Practice text not found.",
            "text_not_found",
            404
        )

    if passage.is_benchmark:
        raise ApiError(
            "Benchmark passages cannot be modified.",
            "benchmark_locked",
            409
        )

    return passage


def list_texts(
    user,
    difficulty=None,
    mode="practice",
    scope="all",
    page=1,
    per_page=20
):
    """Return authorized and filtered practice passages."""

    require_role(user, "student", "instructor")

    if difficulty is not None and difficulty not in DIFFICULTIES:
        raise ApiError(
            "Invalid difficulty level.",
            "invalid_difficulty"
        )

    if mode not in ("practice", "ranked"):
        raise ApiError(
            "Invalid typing mode.",
            "invalid_mode"
        )

    if scope not in ("all", "owned"):
        raise ApiError(
            "Invalid text scope.",
            "invalid_scope"
        )

    statement = db.select(PracticeText)

    if scope == "owned":
        require_role(user, "instructor")

        if mode == "ranked":
            raise ApiError(
                "Owned scope is for custom practice texts.",
                "invalid_scope"
            )

        statement = statement.where(
            PracticeText.created_by == user.id,
            PracticeText.benchmark_key.is_(None)
        )

    else:
        statement = statement.where(
            PracticeText.is_active.is_(True)
        )

    if difficulty is not None:
        statement = statement.where(
            PracticeText.difficulty == difficulty
        )

    if mode == "ranked":
        statement = statement.where(
            PracticeText.benchmark_key.is_not(None)
        )

    statement = statement.order_by(PracticeText.id)

    result = db.paginate(
        statement,
        page=page,
        per_page=per_page,
        max_per_page=100,
        error_out=False
    )

    return {
        "items": [
            text_data(passage)
            for passage in result.items
        ],
        "page": result.page,
        "per_page": result.per_page,
        "total": result.total
    }


def get_text(user, text_id):
    """Return an active passage or an owned archived text."""

    require_role(user, "student", "instructor")

    passage = find_text(text_id)

    is_owner = (
        user.role == "instructor"
        and passage.created_by == user.id
    )

    if not passage.is_active and not is_owner:
        raise ApiError(
            "Practice text not found.",
            "text_not_found",
            404
        )

    return text_data(passage, include_content=True)


def create_text(user, data):
    """Create a custom practice passage."""

    require_role(user, "instructor")

    values = validate_text(data)

    passage = PracticeText(
        created_by=user.id,
        source="original",
        is_active=True,
        **values
    )

    db.session.add(passage)
    db.session.commit()

    return text_data(passage)


def update_text(user, text_id, data):
    """Update an instructor's own non-benchmark passage."""

    passage = require_text_owner(user, text_id)

    values = validate_text(data)

    passage.title = values["title"]
    passage.content = values["content"]
    passage.difficulty = values["difficulty"]

    db.session.commit()

    return text_data(passage, include_content=True)


def has_attempts(text_id):
    """Check whether any assessment references a passage."""

    attempt_id = db.session.scalar(
        db.select(TypingAttempt.id)
        .where(TypingAttempt.text_id == text_id)
        .limit(1)
    )

    return attempt_id is not None


def delete_text(user, text_id):
    """Delete unused passages or archive referenced ones."""

    passage = require_text_owner(user, text_id)

    if has_attempts(text_id):
        passage.archive()
        db.session.commit()

        return {
            "id": text_id,
            "is_active": False
        }, 200

    try:
        db.session.delete(passage)
        db.session.commit()

    except IntegrityError:
        db.session.rollback()

        # A concurrent assessment may now reference the text.
        passage = require_text_owner(user, text_id)

        if has_attempts(text_id):
            passage.archive()
            db.session.commit()

            return {
                "id": text_id,
                "is_active": False
            }, 200

        raise

    return None, 204
