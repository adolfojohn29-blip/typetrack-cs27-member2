# TypeTrack - CS-27
# Typing assessment and character error models
# ELEC4 Python Case Study Project

from datetime import datetime, timezone

from extensions import db


class TypingAttempt(db.Model):
    """Represents a student's typing assessment."""

    __tablename__ = "typing_attempts"

    __table_args__ = (
        db.CheckConstraint(
            "mode IN ('practice', 'ranked')",
            name="ck_attempt_mode"
        ),

        db.CheckConstraint(
            "status IN "
            "('started', 'completed', 'cancelled', 'expired')",
            name="ck_attempt_status"
        ),

        db.CheckConstraint(
            "duration_seconds IN (30, 60, 120)",
            name="ck_attempt_duration"
        ),

        db.CheckConstraint(
            "elapsed_ms IS NULL OR "
            "(elapsed_ms >= 1 AND "
            "elapsed_ms <= duration_seconds * 1000)",
            name="ck_attempt_elapsed"
        ),

        db.CheckConstraint(
            "difficulty_snapshot IN "
            "('beginner', 'intermediate', 'advanced')",
            name="ck_attempt_difficulty"
        ),

        db.CheckConstraint(
            "length(target_text_snapshot) BETWEEN 1 AND 8000",
            name="ck_attempt_target_length"
        ),

        db.CheckConstraint(
            "typed_text IS NULL OR length(typed_text) <= 8000",
            name="ck_attempt_typed_length"
        ),

        db.CheckConstraint(
            "(benchmark_key_snapshot IS NULL AND "
            "benchmark_revision_snapshot IS NULL) OR "
            "(benchmark_key_snapshot IS NOT NULL AND "
            "benchmark_revision_snapshot IS NOT NULL AND "
            "benchmark_revision_snapshot > 0)",
            name="ck_attempt_benchmark_pair"
        ),

        db.CheckConstraint(
            "mode != 'ranked' OR "
            "(class_id IS NOT NULL AND "
            "duration_seconds = 60 AND "
            "benchmark_key_snapshot IS NOT NULL AND "
            "benchmark_revision_snapshot IS NOT NULL)",
            name="ck_attempt_ranked_settings"
        ),

        db.CheckConstraint(
            "total_keystrokes >= 0 AND "
            "correct_keystrokes >= 0 AND "
            "incorrect_chars >= 0 AND "
            "correct_final_chars >= 0 AND "
            "correct_keystrokes + incorrect_chars "
            "= total_keystrokes AND "
            "correct_final_chars <= correct_keystrokes",
            name="ck_attempt_character_counts"
        ),

        db.CheckConstraint(
            "wpm >= 0 AND accuracy BETWEEN 0 AND 100",
            name="ck_attempt_score_range"
        ),

        db.CheckConstraint(
            "deadline_at > started_at",
            name="ck_attempt_deadline"
        ),

        db.CheckConstraint(
            "(status = 'completed' AND "
            "completed_at IS NOT NULL AND "
            "elapsed_ms IS NOT NULL AND "
            "typed_text IS NOT NULL AND "
            "event_json IS NOT NULL AND "
            "total_keystrokes IS NOT NULL AND "
            "correct_keystrokes IS NOT NULL AND "
            "incorrect_chars IS NOT NULL AND "
            "correct_final_chars IS NOT NULL AND "
            "wpm IS NOT NULL AND accuracy IS NOT NULL) OR "
            "(status != 'completed' AND "
            "completed_at IS NULL AND "
            "elapsed_ms IS NULL AND "
            "typed_text IS NULL AND event_json IS NULL AND "
            "total_keystrokes IS NULL AND "
            "correct_keystrokes IS NULL AND "
            "incorrect_chars IS NULL AND "
            "correct_final_chars IS NULL AND "
            "wpm IS NULL AND accuracy IS NULL)",
            name="ck_attempt_completion_fields"
        ),

        db.CheckConstraint(
            "NOT rank_eligible OR "
            "(status = 'completed' AND mode = 'ranked' AND "
            "elapsed_ms = duration_seconds * 1000 AND "
            "accuracy >= 90)",
            name="ck_attempt_rank_eligibility"
        ),

        db.Index(
            "ix_attempt_student_completed",
            "student_id",
            "completed_at"
        ),

        db.Index(
            "ix_attempt_leaderboard",
            "class_id",
            "benchmark_key_snapshot",
            "benchmark_revision_snapshot",
            "rank_eligible",
            "wpm"
        ),

        db.Index(
            "ix_attempt_status_deadline",
            "status",
            "deadline_at"
        ),
    )

    id = db.Column(db.Integer, primary_key=True)

    student_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False
    )

    class_id = db.Column(
        db.Integer,
        db.ForeignKey("classes.id", ondelete="RESTRICT"),
        nullable=True
    )

    text_id = db.Column(
        db.Integer,
        db.ForeignKey(
            "practice_texts.id",
            ondelete="RESTRICT"
        ),
        nullable=False
    )

    mode = db.Column(
        db.String(12),
        nullable=False,
        default="practice"
    )

    status = db.Column(
        db.String(12),
        nullable=False,
        default="started"
    )

    target_text_snapshot = db.Column(
        db.Text,
        nullable=False
    )

    difficulty_snapshot = db.Column(
        db.String(12),
        nullable=False
    )

    benchmark_key_snapshot = db.Column(
        db.String(40),
        nullable=True
    )

    benchmark_revision_snapshot = db.Column(
        db.Integer,
        nullable=True
    )

    scoring_version = db.Column(
        db.String(12),
        nullable=False,
        default="v1"
    )

    duration_seconds = db.Column(
        db.Integer,
        nullable=False
    )

    elapsed_ms = db.Column(db.Integer, nullable=True)

    started_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    deadline_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False
    )

    completed_at = db.Column(
        db.DateTime(timezone=True),
        nullable=True
    )

    typed_text = db.Column(db.Text, nullable=True)

    event_json = db.Column(db.Text, nullable=True)

    total_keystrokes = db.Column(db.Integer, nullable=True)

    correct_keystrokes = db.Column(db.Integer, nullable=True)

    incorrect_chars = db.Column(db.Integer, nullable=True)

    correct_final_chars = db.Column(db.Integer, nullable=True)

    wpm = db.Column(db.Numeric(10, 4), nullable=True)

    accuracy = db.Column(db.Numeric(7, 4), nullable=True)

    is_demo = db.Column(
        db.Boolean,
        nullable=False,
        default=False
    )

    rank_eligible = db.Column(
        db.Boolean,
        nullable=False,
        default=False
    )

    student = db.relationship("User")

    classroom = db.relationship("Classroom")

    practice_text = db.relationship("PracticeText")

    errors = db.relationship(
        "CharacterError",
        back_populates="attempt",
        passive_deletes=True
    )

    @property
    def is_completed(self):
        """Check whether the attempt has finished."""

        return self.status == "completed"

    def __repr__(self):
        return f"<TypingAttempt {self.id}: {self.status}>"


class CharacterError(db.Model):
    """Stores grouped character mistakes for an attempt."""

    __tablename__ = "character_errors"

    __table_args__ = (
        db.CheckConstraint(
            "length(expected_char) = 1",
            name="ck_error_expected_char"
        ),

        db.CheckConstraint(
            "length(actual_char) = 1",
            name="ck_error_actual_char"
        ),

        db.CheckConstraint(
            "expected_char != actual_char",
            name="ck_error_different_chars"
        ),

        db.CheckConstraint(
            "error_count > 0",
            name="ck_error_count"
        ),

        db.UniqueConstraint(
            "attempt_id",
            "expected_char",
            "actual_char",
            name="uq_attempt_character_error"
        ),
    )

    id = db.Column(db.Integer, primary_key=True)

    attempt_id = db.Column(
        db.Integer,
        db.ForeignKey(
            "typing_attempts.id",
            ondelete="CASCADE"
        ),
        nullable=False,
        index=True
    )

    expected_char = db.Column(
        db.String(1),
        nullable=False
    )

    actual_char = db.Column(
        db.String(1),
        nullable=False
    )

    error_count = db.Column(
        db.Integer,
        nullable=False
    )

    attempt = db.relationship(
        "TypingAttempt",
        back_populates="errors"
    )

    def __repr__(self):
        return (
            f"<CharacterError {self.expected_char!r} "
            f"to {self.actual_char!r}: {self.error_count}>"
        )