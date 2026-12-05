from datetime import timedelta

from sqlalchemy import select, update

from exceptions import ApiError
from extensions import db
from models import ClassMembership, Classroom, PracticeText, TypingAttempt
from pipeline.base import now, utc
from pipeline.serve import attempt_result

LEVELS = ("beginner", "intermediate", "advanced")


def start_attempt(user, data, *, clock=now):
    if user.role != "student":
        raise ApiError("Student access required.", "forbidden", 403)
    if not {"mode", "duration_seconds", "difficulty"} <= set(data) <= {
        "mode", "duration_seconds", "difficulty", "text_id", "class_id"
    }:
        raise ApiError("Invalid attempt fields.", "invalid_fields")
    mode, duration, difficulty = (data[key] for key in ("mode", "duration_seconds", "difficulty"))
    if mode not in ("practice", "ranked") or type(duration) is not int or duration not in (30, 60, 120) or difficulty not in LEVELS:
        raise ApiError("Invalid mode, duration or difficulty.", "invalid_attempt")
    class_id, text_id = data.get("class_id"), data.get("text_id")
    for value in (class_id, text_id):
        if value is not None and (type(value) is not int or not 1 <= value <= 2147483647):
            raise ApiError("Invalid class or text ID.", "invalid_id")
    if mode == "ranked" and (duration != 60 or class_id is None or text_id is not None):
        raise ApiError("Ranked requires 60 seconds, a class and a server-selected passage.", "invalid_ranked")
    if class_id is not None:
        membership = db.session.scalar(select(ClassMembership.id).filter_by(
            class_id=class_id, student_id=user.id))
        if membership is None:
            raise ApiError("Class enrollment required.", "forbidden", 403)
    query = select(PracticeText).filter_by(is_active=True, difficulty=difficulty)
    if mode == "ranked":
        query = query.where(PracticeText.benchmark_key.is_not(None)).order_by(
            PracticeText.benchmark_revision.desc(), PracticeText.id)
    else:
        query = query.where(PracticeText.benchmark_key.is_(None)).order_by(PracticeText.id)
        if text_id is not None:
            query = query.where(PracticeText.id == text_id)
    passage = db.session.scalar(query.limit(1))
    if passage is None:
        raise ApiError("No matching active passage.", "passage_not_found", 404)
    content = passage.content
    copies = 8001 // (len(content) + 1)
    target = " ".join([content] * copies)
    started_at = clock()
    attempt = TypingAttempt(
        student_id=user.id, text_id=passage.id, class_id=class_id, mode=mode,
        status="started", duration_seconds=duration, difficulty_snapshot=difficulty,
        target_text_snapshot=target, benchmark_key_snapshot=passage.benchmark_key,
        benchmark_revision_snapshot=passage.benchmark_revision, started_at=started_at,
        deadline_at=started_at + timedelta(seconds=duration), is_demo=user.is_demo,
    )
    db.session.add(attempt)
    db.session.commit()
    return attempt


def visible_attempt(user, attempt_id):
    attempt = db.session.get(TypingAttempt, attempt_id) if attempt_id <= 2147483647 else None
    if attempt is not None:
        if user.role == "student" and attempt.student_id == user.id:
            return attempt
        if (user.role == "instructor" and attempt.status == "completed"
                and attempt.classroom and attempt.classroom.instructor_id == user.id):
            return attempt
    raise ApiError("Attempt not found.", "attempt_not_found", 404)


def expire_if_due(attempt, received_at):
    if attempt.status == "started" and received_at > utc(attempt.deadline_at) + timedelta(seconds=5):
        db.session.execute(update(TypingAttempt).where(
            TypingAttempt.id == attempt.id, TypingAttempt.status == "started"
        ).values(status="expired"))
        db.session.commit()


def cancel_attempt(user, attempt_id):
    attempt = visible_attempt(user, attempt_id)
    if attempt.student_id != user.id:
        raise ApiError("Attempt not found.", "attempt_not_found", 404)
    expire_if_due(attempt, now())
    result = db.session.execute(update(TypingAttempt).where(
        TypingAttempt.id == attempt.id, TypingAttempt.status == "started"
    ).values(status="cancelled"))
    if result.rowcount != 1:
        db.session.rollback()
        raise ApiError("Attempt is no longer open.", "attempt_closed", 409)
    db.session.commit()


def get_attempt(user, attempt_id):
    attempt = visible_attempt(user, attempt_id)
    expire_if_due(attempt, now())
    return attempt_result(attempt)
