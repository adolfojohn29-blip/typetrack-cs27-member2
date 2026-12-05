# TypeTrack - CS-27
# Processing pipeline database models
# ELEC4 Python Case Study Project

from datetime import datetime, timezone

from extensions import db


class PipelineRun(db.Model):
    """Records an execution of the processing pipeline."""

    __tablename__ = "pipeline_runs"

    __table_args__ = (
        db.CheckConstraint(
            "origin IN ('web', 'cli', 'seed')",
            name="ck_run_origin"
        ),

        db.CheckConstraint(
            "status IN ('running', 'done', 'failed')",
            name="ck_run_status"
        ),

        db.CheckConstraint(
            "(status = 'running' AND finished_at IS NULL) "
            "OR (status IN ('done', 'failed') "
            "AND finished_at IS NOT NULL)",
            name="ck_run_completion"
        ),

        db.CheckConstraint(
            "finished_at IS NULL OR "
            "finished_at >= started_at",
            name="ck_run_time"
        ),

        db.Index(
            "ix_run_actor_started",
            "actor_id",
            "started_at"
        ),
    )

    id = db.Column(db.Integer, primary_key=True)

    attempt_id = db.Column(
        db.Integer,
        db.ForeignKey(
            "typing_attempts.id",
            ondelete="RESTRICT"
        ),
        nullable=True,
        index=True
    )

    actor_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=True
    )

    origin = db.Column(
        db.String(12),
        nullable=False,
        default="web"
    )

    status = db.Column(
        db.String(12),
        nullable=False,
        default="running"
    )

    started_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    finished_at = db.Column(
        db.DateTime(timezone=True),
        nullable=True
    )

    error_code = db.Column(
        db.String(40),
        nullable=True
    )

    error_message = db.Column(
        db.String(250),
        nullable=True
    )

    attempt = db.relationship("TypingAttempt")

    actor = db.relationship("User")

    stage_logs = db.relationship(
        "PipelineStageLog",
        back_populates="run",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="PipelineStageLog.ordinal"
    )

    @property
    def is_finished(self):
        """Check if the pipeline has stopped running."""

        return self.status in ("done", "failed")

    def __repr__(self):
        return f"<PipelineRun {self.id}: {self.status}>"


class PipelineStageLog(db.Model):
    """Records the outcome of an individual pipeline stage."""

    __tablename__ = "pipeline_stage_logs"

    __table_args__ = (
        db.CheckConstraint(
            "stage IN ('acquire', 'validate', 'clean', "
            "'process', 'store', 'serve')",
            name="ck_stage_name"
        ),

        db.CheckConstraint(
            "ordinal BETWEEN 1 AND 6",
            name="ck_stage_ordinal"
        ),

        db.CheckConstraint(
            "(stage = 'acquire' AND ordinal = 1) OR "
            "(stage = 'validate' AND ordinal = 2) OR "
            "(stage = 'clean' AND ordinal = 3) OR "
            "(stage = 'process' AND ordinal = 4) OR "
            "(stage = 'store' AND ordinal = 5) OR "
            "(stage = 'serve' AND ordinal = 6)",
            name="ck_stage_order"
        ),

        db.CheckConstraint(
            "status IN ('done', 'failed', 'skipped')",
            name="ck_stage_status"
        ),

        db.CheckConstraint(
            "records_in >= 0 AND records_out >= 0 "
            "AND error_count >= 0 AND runtime_ms >= 0",
            name="ck_stage_nonnegative_values"
        ),

        db.CheckConstraint(
            "status != 'skipped' OR runtime_ms = 0",
            name="ck_stage_skipped_runtime"
        ),

        db.UniqueConstraint(
            "run_id",
            "stage",
            name="uq_run_stage"
        ),

        db.UniqueConstraint(
            "run_id",
            "ordinal",
            name="uq_run_ordinal"
        ),
    )

    id = db.Column(db.Integer, primary_key=True)

    run_id = db.Column(
        db.Integer,
        db.ForeignKey(
            "pipeline_runs.id",
            ondelete="CASCADE"
        ),
        nullable=False
    )

    stage = db.Column(
        db.String(12),
        nullable=False
    )

    ordinal = db.Column(
        db.Integer,
        nullable=False
    )

    status = db.Column(
        db.String(12),
        nullable=False
    )

    records_in = db.Column(
        db.Integer,
        nullable=False,
        default=0
    )

    records_out = db.Column(
        db.Integer,
        nullable=False,
        default=0
    )

    error_count = db.Column(
        db.Integer,
        nullable=False,
        default=0
    )

    runtime_ms = db.Column(
        db.Integer,
        nullable=False,
        default=0
    )

    message = db.Column(
        db.String(250),
        nullable=True
    )

    run = db.relationship(
        "PipelineRun",
        back_populates="stage_logs"
    )

    def __repr__(self):
        return (
            f"<PipelineStageLog {self.stage}: "
            f"{self.status}>"
        )
