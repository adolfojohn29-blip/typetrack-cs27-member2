# TypeTrack - CS-27
# Controlled instructor account provisioning
# ELEC4 Python Case Study Project

from getpass import getpass

from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app import create_app
from extensions import db
from exceptions import ApiError
from models import User
from services.auth_service import normalize_email, find_user


def create_instructor(full_name, email, password):
    """Create an authorized instructor account."""

    if not isinstance(full_name, str):
        raise ApiError(
            "Invalid full name.",
            "invalid_name"
        )

    full_name = full_name.strip()

    if not 1 <= len(full_name) <= 100:
        raise ApiError(
            "Full name must contain 1 to 100 characters.",
            "invalid_name"
        )

    email = normalize_email(email)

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

    instructor = User(
        full_name=full_name,
        email=email,
        role="instructor",
        is_active=True,
        is_demo=False
    )

    instructor.set_password(password)

    try:
        db.session.add(instructor)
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

    except SQLAlchemyError:
        db.session.rollback()
        raise

    return instructor


def main():
    """Run instructor provisioning from the terminal."""

    app = create_app()

    print("TypeTrack - Instructor Provisioning")
    print("-----------------------------------")

    full_name = input("Enter full name: ")
    email = input("Enter email: ")

    password = getpass("Enter password: ")
    confirmation = getpass("Confirm password: ")

    if password != confirmation:
        print("Error: Passwords do not match.")
        return 1

    with app.app_context():
        try:
            instructor = create_instructor(
                full_name,
                email,
                password
            )

            print("\nInstructor account created successfully.")
            print(f"Name: {instructor.full_name}")
            print(f"Email: {instructor.email}")
            print(f"Role: {instructor.role}")

            return 0

        except ApiError as error:
            print(f"Error: {error.message}")
            return 1

        except SQLAlchemyError:
            print("Error: Database operation failed.")
            return 1

        finally:
            db.session.remove()
            db.engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
