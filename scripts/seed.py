# TypeTrack - CS-27
# Initial database sample data seeder
# ELEC4 Python Case Study Project

import argparse
import os
from getpass import getpass

from app import create_app
from extensions import db
from models import (
    User,
    Classroom,
    ClassMembership,
    PracticeText
)


TOPICS = [
    "typing",
    "computer skills",
    "time management",
    "communication",
    "office work",
    "data entry",
    "teamwork",
    "education",
    "technology",
    "daily practice"
]


PASSAGE_TEMPLATES = {
    "beginner": (
        "Learning {topic} takes time and patience. "
        "Practice every day and do your best."
    ),
    "intermediate": (
        "Improving your knowledge of {topic} requires "
        "consistent effort, careful attention, "
        "and regular evaluation of your progress."
    ),
    "advanced": (
        "Developing proficiency in {topic} involves "
        "systematic preparation, analytical thinking, "
        "continuous improvement, and the ability to "
        "maintain accuracy under challenging conditions."
    )
}

BENCHMARK_KEYS = {
    "beginner": "cs27-beginner",
    "intermediate": "cs27-intermediate",
    "advanced": "cs27-advanced"
}


def get_or_create(model, lookup, defaults=None):
    """Retrieve an existing record or create a new one."""

    record = db.session.execute(
        db.select(model).filter_by(**lookup)
    ).scalar_one_or_none()

    if record is not None:
        return record

    values = dict(lookup)
    values.update(defaults or {})

    record = model(**values)

    db.session.add(record)
    db.session.flush()

    return record


def seed_users(role, password):
    """Create twenty fictional accounts for one role."""

    accounts = []

    for number in range(1, 21):
        email = f"seed.{role}{number:02d}@example.com"

        user = db.session.execute(
            db.select(User).where(User.email == email)
        ).scalar_one_or_none()

        if user is None:
            user = User(
                full_name=f"Sample {role.title()} {number:02d}",
                email=email,
                role=role,
                is_active=True,
                is_demo=True
            )

            user.set_password(password)

            db.session.add(user)
            db.session.flush()

        elif not user.is_demo or user.role != role:
            raise ValueError(
                "Existing account conflicts with seed data."
            )

        accounts.append(user)

    return accounts


def seed_classrooms(instructors):
    """Create one classroom per sample instructor."""

    classrooms = []

    for number, instructor in enumerate(instructors, start=1):
        classroom = get_or_create(
            Classroom,
            {
                "instructor_id": instructor.id,
                "class_name": f"Typing Class {number:02d}",
                "section": f"DEMO-{number:02d}"
            }
        )

        classrooms.append(classroom)

    return classrooms


def seed_memberships(students, classrooms):
    """Enroll each sample student in three classrooms."""

    count = 0

    for index, student in enumerate(students):

        for offset in range(3):
            class_index = (
                index + offset
            ) % len(classrooms)

            classroom = classrooms[class_index]

            get_or_create(
                ClassMembership,
                {
                    "class_id": classroom.id,
                    "student_id": student.id
                }
            )

            count += 1

    return count


def seed_practice_texts(instructors):
    """Create ten passages per level, including fixed benchmarks."""

    count = 0

    for difficulty, template in PASSAGE_TEMPLATES.items():

        for number, topic in enumerate(TOPICS, start=1):
            instructor = instructors[
                (number - 1) % len(instructors)
            ]

            content = template.format(topic=topic)

            passage = get_or_create(
                PracticeText,
                {
                    "created_by": instructor.id,
                    "title": f"{difficulty.title()} Passage {number:02d}",
                    "source": "seed"
                },
                {
                    "content": content,
                    "difficulty": difficulty,
                    "is_active": True
                }
            )

            if number == 1:
                benchmark_key = BENCHMARK_KEYS[difficulty]

                if (
                    passage.content != content
                    or passage.difficulty != difficulty
                    or not passage.is_active
                ):
                    raise ValueError(
                        "Existing passage conflicts with benchmark."
                    )

                other_benchmark = db.session.scalar(
                    db.select(PracticeText.id).where(
                        PracticeText.difficulty == difficulty,
                        PracticeText.is_active.is_(True),
                        PracticeText.benchmark_key.is_not(None),
                        PracticeText.id != passage.id
                    ).limit(1)
                )

                if other_benchmark is not None:
                    raise ValueError(
                        "An active benchmark already exists."
                    )

                if (
                    passage.benchmark_key is None
                    and passage.benchmark_revision is None
                ):
                    passage.benchmark_key = benchmark_key
                    passage.benchmark_revision = 1

                elif (
                    passage.benchmark_key != benchmark_key
                    or passage.benchmark_revision != 1
                ):
                    raise ValueError(
                        "Existing benchmark configuration conflicts."
                    )

            count += 1

    return count


def seed_data(password):
    """Populate the initial sample database records."""

    if (
        not isinstance(password, str)
        or not 12 <= len(password) <= 128
        or not password.strip()
    ):
        raise ValueError(
            "Sample password must have 12 to 128 characters."
        )

    try:
        students = seed_users("student", password)

        instructors = seed_users("instructor", password)

        classrooms = seed_classrooms(instructors)

        memberships = seed_memberships(
            students,
            classrooms
        )

        practice_texts = seed_practice_texts(instructors)

        db.session.commit()

    except Exception:
        db.session.rollback()
        raise

    else:
        return {
            "sample_students": len(students),
            "sample_instructors": len(instructors),
            "sample_classrooms": len(classrooms),
            "sample_memberships": memberships,
            "sample_practice_texts": practice_texts
        }


def main():
    """Run the initial sample data seeder."""

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--typing", action="store_true", help="Add the historical typing fixtures.")
    args = parser.parse_args()
    app = create_app()
    if args.typing and app.config["APP_ENV"] == "production":
        parser.error("Use --typing with a development database.")

    print("TypeTrack - Initial Sample Data Seeder")
    print("--------------------------------------")

    password = os.getenv("DEMO_PASSWORD")

    if not password:
        if os.getenv("APP_ENV") == "production":
            print("Error: DEMO_PASSWORD must be configured.")
            return 1

        password = getpass(
            "Enter a password for new sample accounts: "
        )

    with app.app_context():
        try:
            results = seed_data(password)
            if args.typing:
                from scripts.typing_fixtures import seed_typing_fixtures
                results.update(seed_typing_fixtures())

        except Exception as error:
            print(f"Seeding failed: {type(error).__name__}")
            return 1

        else:
            print("\nSample records available:")

            for name, count in results.items():
                print(f"{name}: {count}")

            print("\nSample data seeding successful.")
            return 0

        finally:
            db.session.remove()
            db.engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
