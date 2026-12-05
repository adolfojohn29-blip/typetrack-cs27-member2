
# TypeTrack - CS-27
# Sample database verification script
# ELEC4 Python Case Study Project

import argparse

from app import create_app
from extensions import db
from models import (
    User,
    Classroom,
    ClassMembership,
    PracticeText
)
from scripts.seed import BENCHMARK_KEYS, PASSAGE_TEMPLATES


def verify_seed():
    """Verify initial sample records without modifying data."""

    checks = []

    def check(label, actual, expected):
        passed = actual == expected
        checks.append(passed)

        status = "PASS" if passed else "FAIL"

        print(
            f"[{status}] {label}: "
            f"{actual} (Expected: {expected})"
        )

    students = db.session.scalars(
        db.select(User).where(
            User.role == "student",
            User.is_demo.is_(True),
            User.email.like("seed.student%@example.com")
        )
    ).all()

    instructors = db.session.scalars(
        db.select(User).where(
            User.role == "instructor",
            User.is_demo.is_(True),
            User.email.like("seed.instructor%@example.com")
        )
    ).all()

    student_ids = [user.id for user in students]
    instructor_ids = [user.id for user in instructors]

    classrooms = db.session.scalars(
        db.select(Classroom).where(
            Classroom.instructor_id.in_(instructor_ids),
            Classroom.section.like("DEMO-%")
        )
    ).all()

    classroom_ids = [room.id for room in classrooms]

    memberships = db.session.scalars(
        db.select(ClassMembership).where(
            ClassMembership.student_id.in_(student_ids),
            ClassMembership.class_id.in_(classroom_ids)
        )
    ).all()

    passages = db.session.scalars(
        db.select(PracticeText).where(
            PracticeText.source == "seed",
            PracticeText.created_by.in_(instructor_ids)
        )
    ).all()

    print("=== SAMPLE RECORD VERIFICATION ===")

    check("Sample students", len(students), 20)
    check("Sample instructors", len(instructors), 20)
    check("Sample classrooms", len(classrooms), 20)
    check("Sample memberships", len(memberships), 60)
    check("Sample practice texts", len(passages), 30)

    print("\n=== DIFFICULTY AND BENCHMARK VERIFICATION ===")

    for difficulty, key in BENCHMARK_KEYS.items():

        level_passages = [
            passage for passage in passages
            if passage.difficulty == difficulty
            and passage.is_active
        ]

        check(
            f"{difficulty.title()} active passages",
            len(level_passages),
            10
        )

        benchmarks = db.session.scalars(
            db.select(PracticeText).where(
                PracticeText.difficulty == difficulty,
                PracticeText.is_active.is_(True),
                PracticeText.benchmark_key.is_not(None)
            )
        ).all()

        check(
            f"{difficulty.title()} active benchmarks",
            len(benchmarks),
            1
        )

        if len(benchmarks) == 1:
            benchmark = benchmarks[0]

            check(
                "Benchmark key",
                benchmark.benchmark_key,
                key
            )

            check(
                "Benchmark revision",
                benchmark.benchmark_revision,
                1
            )

            check(
                "Fixed benchmark content preserved",
                benchmark.content == PASSAGE_TEMPLATES[
                    difficulty
                ].format(topic="typing"),
                True
            )

    print("\n=== FOUNDATION VERIFICATION SUMMARY ===")

    passed = sum(checks)
    total = len(checks)

    print(f"Passed checks: {passed}/{total}")

    if all(checks):
        print("Initial sample database verification PASSED.")
        return True

    print("Initial sample database verification FAILED.")
    return False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--typing", action="store_true")
    args = parser.parse_args()
    app = create_app()

    with app.app_context():
        try:
            passed = verify_seed()
            if args.typing:
                from scripts.typing_fixtures import verify_typing_fixtures
                passed = verify_typing_fixtures() and passed
            return 0 if passed else 1

        finally:
            db.session.remove()
            db.engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
