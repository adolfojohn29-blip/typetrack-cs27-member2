"""Seed and verify fictional attempts using the same stages as live submissions."""

from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select

from extensions import db
from models import CharacterError, ClassMembership, PipelineRun, PipelineStageLog
from models import TypingAttempt, User
from pipeline.base import utc
from pipeline.run import run_pipeline
from services.attempt_service import LEVELS, start_attempt

FIXTURE_COUNT = 120
FIXTURE_EPOCH = datetime(2026, 8, 1, tzinfo=timezone.utc)


def fixture_rows():
    return db.session.scalars(select(TypingAttempt).join(PipelineRun).where(
        PipelineRun.origin == "seed", PipelineRun.status == "done",
        TypingAttempt.is_demo.is_(True), TypingAttempt.status == "completed"
    )).unique().all()


def fictional_events(target):
    events = []
    for position, char in enumerate(target[:160]):
        if position in (0, 1):
            events.append({"type": "char", "char": "?" if char != "?" else "!"})
            events.append({"type": "backspace"})
        events.append({"type": "char", "char": char})
    for index, event in enumerate(events):
        event.update(seq=index, t_ms=(index + 1) * 300)
    return events


def seed_typing_fixtures():
    members = db.session.execute(
        select(ClassMembership.class_id, User)
        .join(User, User.id == ClassMembership.student_id)
        .where(User.is_demo.is_(True), User.role == "student")
        .order_by(ClassMembership.id)
    ).all()
    if not members:
        raise ValueError("Foundation memberships must be seeded first.")
    for index in range(FIXTURE_COUNT):
        class_id, student = members[index % len(members)]
        started = FIXTURE_EPOCH + timedelta(hours=9 * index)
        attempt = db.session.scalar(select(TypingAttempt).filter_by(
            student_id=student.id, class_id=class_id, is_demo=True, started_at=started))
        if attempt and attempt.status == "completed":
            continue
        if attempt is None:
            attempt = start_attempt(student, {
                "mode": "ranked", "duration_seconds": 60, "difficulty": LEVELS[index % 3],
                "class_id": class_id,
            }, clock=lambda: started)
        events = fictional_events(attempt.target_text_snapshot)
        run_pipeline(attempt, student.id, {"events": events}, utc(attempt.deadline_at), "seed")
    return typing_fixture_counts()


def typing_fixture_counts():
    ids = [attempt.id for attempt in fixture_rows()]
    runs = select(PipelineRun.id).where(
        PipelineRun.attempt_id.in_(ids), PipelineRun.origin == "seed", PipelineRun.status == "done")
    errors = db.session.scalar(select(func.count()).select_from(CharacterError)
                               .where(CharacterError.attempt_id.in_(ids)))
    stages = db.session.scalar(select(func.count()).select_from(PipelineStageLog)
                               .where(PipelineStageLog.run_id.in_(runs), PipelineStageLog.status == "done"))
    return {
        "completed_typing_fixtures": len(ids),
        "fixture_character_errors": errors,
        "fixture_pipeline_runs": db.session.scalar(select(func.count()).select_from(runs.subquery())),
        "fixture_stage_logs": stages,
    }


def verify_typing_fixtures():
    counts = typing_fixture_counts()
    for label, count in counts.items():
        print(f"{label}: {count}")
    return (counts["completed_typing_fixtures"] == FIXTURE_COUNT
            and counts["fixture_character_errors"] >= 2 * FIXTURE_COUNT
            and counts["fixture_pipeline_runs"] == FIXTURE_COUNT
            and counts["fixture_stage_logs"] == 6 * FIXTURE_COUNT)
