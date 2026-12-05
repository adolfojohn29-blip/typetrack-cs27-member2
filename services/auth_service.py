# TypeTrack - CS-27
# Authentication business logic
# ELEC4 Python Case Study Project

from email_validator import validate_email, EmailNotValidError
from sqlalchemy.exc import IntegrityError

from exceptions import ApiError
from extensions import db
from models import User


def normalize_email(value):
    """Validate and normalize an email address."""

    if not isinstance(value, str):
        raise ApiError(
            "A valid email address is required.",
            "invalid_email"
        )

    try:
        result = validate_email(
            value.strip(),
            check_deliverability=False,
            allow_smtputf8=False
        )

        email = result.ascii_email.lower()

    except EmailNotValidError:
        raise ApiError(
            "Invalid email address.",
            "invalid_email"
        ) from None

    if len(email) > 254:
        raise ApiError(
            "Email address is too long.",
            "invalid_email"
        )

    return email


def find_user(email):
    """Find a user by normalized email."""

    return db.session.execute(
        db.select(User).where(User.email == email)
    ).scalar_one_or_none()


def register_student(data):
    """Validate and create a student account."""

    required = {"full_name", "email", "password"}

    if set(data) != required:
        raise ApiError(
            "Provide full_name, email and password only.",
            "invalid_fields"
        )

    name = data["full_name"]
    password = data["password"]

    if not isinstance(name, str):
        raise ApiError(
            "Full name must be a string.",
            "invalid_name"
        )

    name = name.strip()

    if not 1 <= len(name) <= 100:
        raise ApiError(
            "Full name must contain 1 to 100 characters.",
            "invalid_name"
        )

    email = normalize_email(data["email"])

    if (
        not isinstance(password, str)
        or not 12 <= len(password) <= 128
        or not password.strip()
    ):
        raise ApiError(
            "Password must contain 12 to 128 characters.",
            "invalid_password"
        )

    if find_user(email) is not None:
        raise ApiError(
            "Email is already registered.",
            "duplicate_email",
            409
        )

    user = User(
        full_name=name,
        email=email,
        role="student",
        is_active=True,
        is_demo=False
    )

    user.set_password(password)

    try:
        db.session.add(user)
        db.session.commit()

    except IntegrityError:
        db.session.rollback()

        if find_user(email) is not None:
            raise ApiError(
                "Email is already registered.",
                "duplicate_email",
                409
            ) from None

        raise

    return user


def authenticate_user(data):
    """Verify the supplied login credentials."""

    if set(data) != {"email", "password"}:
        raise ApiError(
            "Provide email and password only.",
            "invalid_fields"
        )

    try:
        email = normalize_email(data["email"])

    except ApiError:
        raise ApiError(
            "Invalid email or password.",
            "invalid_credentials",
            401
        ) from None

    password = data["password"]

    if (
        not isinstance(password, str)
        or not 1 <= len(password) <= 128
    ):
        raise ApiError(
            "Invalid email or password.",
            "invalid_credentials",
            401
        )

    user = find_user(email)

    if (
        user is None
        or not user.is_active
        or not user.check_password(password)
    ):
        raise ApiError(
            "Invalid email or password.",
            "invalid_credentials",
            401
        )

    return user


def public_user_data(user):
    """Return only information safe for API responses."""

    return {
        "id": user.id,
        "full_name": user.full_name,
        "role": user.role
    }
