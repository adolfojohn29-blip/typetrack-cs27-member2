# TypeTrack - CS-27
# Practice text database model
# ELEC4 Python Case Study Project

from datetime import datetime, timezone

from extensions import db


class PracticeText(db.Model):
    """Represents a typing practice passage."""

    __tablename__ = "practice_texts"

    __table_args__ = (
        db.CheckConstraint(
            "length(trim(title)) BETWEEN 1 AND 120",
            name="ck_text_title"
        ),

        db.CheckConstraint(
            "length(content) BETWEEN 20 AND 2000",
            name="ck_text_content_length"
        ),

        db.CheckConstraint(
            "length(trim(content)) > 0",
            name="ck_text_content_nonblank"
        ),

        db.CheckConstraint(
            "difficulty IN "
            "('beginner', 'intermediate', 'advanced')",
            name="ck_text_difficulty"
        ),

        db.CheckConstraint(
            "source IN ('original', 'seed')",
            name="ck_text_source"
        ),

        db.CheckConstraint(
            "(benchmark_key IS NULL AND "
            "benchmark_revision IS NULL) OR "
            "(benchmark_key IS NOT NULL AND "
            "benchmark_revision IS NOT NULL AND "
            "benchmark_revision > 0)",
            name="ck_text_benchmark_pair"
        ),

        db.UniqueConstraint(
            "benchmark_key",
            "benchmark_revision",
            name="uq_text_benchmark_revision"
        ),

        db.Index(
            "ix_text_difficulty_active",
            "difficulty",
            "is_active"
        ),
    )

    id = db.Column(db.Integer, primary_key=True)

    created_by = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False
    )

    title = db.Column(db.String(120), nullable=False)

    content = db.Column(db.Text, nullable=False)

    difficulty = db.Column(
        db.String(12),
        nullable=False
    )

    source = db.Column(
        db.String(12),
        nullable=False,
        default="original"
    )

    benchmark_key = db.Column(
        db.String(40),
        nullable=True
    )

    benchmark_revision = db.Column(
        db.Integer,
        nullable=True
    )

    is_active = db.Column(
        db.Boolean,
        nullable=False,
        default=True
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc)
    )

    creator = db.relationship("User")

    @property
    def is_benchmark(self):
        """Determine whether this is a benchmark passage."""

        return self.benchmark_key is not None

    def archive(self):
        """Deactivate a passage without deleting its history."""

        self.is_active = False

    def __repr__(self):
        return f"<PracticeText {self.id}: {self.difficulty}>"