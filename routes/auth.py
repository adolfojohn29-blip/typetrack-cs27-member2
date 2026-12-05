# TypeTrack - CS-27
# Authentication REST API
# ELEC4 Python Case Study Project

from time import monotonic
from threading import Lock

from flask import (
    Blueprint,
    jsonify,
    request,
    session,
    current_app
)

from flask_login import (
    current_user,
    login_required,
    login_user,
    logout_user
)
from flask_wtf.csrf import generate_csrf, CSRFError
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.exceptions import HTTPException

from exceptions import ApiError
from extensions import db, login_manager
from models import User
from services.auth_service import (
    register_student,
    authenticate_user,
    public_user_data
)


auth = Blueprint("auth", __name__, url_prefix="/api")


def enforce_rate_limit(action, limit):
    """Limit repeated authentication requests per IP."""

    window = current_app.config["AUTH_RATE_WINDOW"]

    state = current_app.extensions["auth_rate_limit"]

    key = (
        action,
        request.remote_addr or "unknown"
    )

    with state["lock"]:
        now = monotonic()

        buckets = state["buckets"]

        expired = [
            item for item, (_, started) in buckets.items()
            if now - started >= window
        ]

        for item in expired:
            del buckets[item]

        count, started = buckets.get(key, (0, now))

        if count >= limit or (
            key not in buckets and len(buckets) >= 10000
        ):
            raise ApiError(
                "Too many requests. Please try again later.",
                "rate_limit_exceeded",
                429
            )

        buckets[key] = (count + 1, started)


def require_json():
    """Require a JSON object in the request body."""

    if request.mimetype != "application/json":
        raise ApiError(
            "Content-Type must be application/json.",
            "unsupported_media_type",
            415
        )

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        raise ApiError(
            "A valid JSON object is required.",
            "invalid_json"
        )

    return data


@login_manager.user_loader
def load_user(user_id):
    """Load the account associated with a login session."""

    try:
        identifier = int(user_id)

    except (TypeError, ValueError):
        return None

    if not 1 <= identifier <= 2147483647:
        return None

    user = db.session.get(User, identifier)

    if user is None or not user.is_active:
        return None

    return user


@login_manager.unauthorized_handler
def unauthorized():
    return jsonify({
        "error": "Authentication is required.",
        "code": "authentication_required"
    }), 401


@auth.after_request
def prevent_auth_response_caching(response):
    response.headers["Cache-Control"] = "no-store"
    return response


@auth.get("/auth/csrf")
def csrf_token():
    """Generate a CSRF token for state-changing requests."""

    return jsonify({
        "csrf_token": generate_csrf()
    })


@auth.post("/users")
def register():
    enforce_rate_limit(
        "register",
        current_app.config["AUTH_REGISTER_LIMIT"]
    )

    data = require_json()
    user = register_student(data)

    return jsonify(public_user_data(user)), 201


@auth.post("/auth/login")
def login():
    enforce_rate_limit(
        "login",
        current_app.config["AUTH_LOGIN_LIMIT"]
    )

    data = require_json()
    user = authenticate_user(data)

    # Replace the previous session after authentication.
    session.clear()

    if not login_user(user, remember=False):
        raise ApiError(
            "Invalid email or password.",
            "invalid_credentials",
            401
        )

    return jsonify(public_user_data(user)), 200


@auth.post("/auth/logout")
@login_required
def logout():
    data = require_json()

    if data:
        raise ApiError(
            "Logout requires an empty JSON object.",
            "invalid_fields"
        )

    logout_user()
    session.clear()

    return "", 204


@auth.get("/me")
@login_required
def me():
    return jsonify(public_user_data(current_user))


def register_auth(app):
    """Register authentication routes and error handlers."""

    app.extensions["auth_rate_limit"] = {
        "buckets": {},
        "lock": Lock()
    }

    app.register_blueprint(auth)

    @app.errorhandler(ApiError)
    def handle_api_error(error):
        return jsonify({
            "error": error.message,
            "code": error.code
        }), error.status

    @app.errorhandler(CSRFError)
    def handle_csrf_error(error):
        return jsonify({
            "error": "Missing or invalid security token.",
            "code": "csrf_invalid"
        }), 400

    @app.errorhandler(SQLAlchemyError)
    def handle_database_error(error):
        db.session.rollback()

        app.logger.error("Database operation failed.")

        return jsonify({
            "error": "Database operation unavailable.",
            "code": "database_unavailable"
        }), 503

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        if request.path.startswith("/api/"):
            return jsonify({
                "error": error.name,
                "code": f"http_{error.code}"
            }), error.code

        return error
