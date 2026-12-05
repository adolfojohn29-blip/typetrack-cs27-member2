"""Execute and audit the same six stages for HTTP requests and demo fixtures."""

import argparse
import json
from datetime import timedelta
from pathlib import Path
from time import perf_counter

from flask import current_app
from sqlalchemy import select

from exceptions import ApiError
from extensions import db
from models import PipelineRun, PipelineStageLog, User
from pipeline.acquire import Acquire
from pipeline.base import Context, now, utc
from pipeline.clean import Clean
from pipeline.process import Process
from pipeline.serve import Serve
from pipeline.store import Store
from pipeline.validate import Validate

STAGES = (Acquire(), Validate(), Clean(), Process(), Store(), Serve())


def stage_log(run_id, ordinal, status, **details):
    return PipelineStageLog(run_id=run_id, ordinal=ordinal,
                            stage=type(STAGES[ordinal - 1]).__name__.lower(),
                            status=status, **details)


def recover_stale_runs(actor_id):
    cutoff = now() - timedelta(minutes=15)
    stale = db.session.scalars(select(PipelineRun).filter_by(
        actor_id=actor_id, status="running"
    ).where(PipelineRun.started_at < cutoff).with_for_update()).all()
    for run in stale:
        existing = {stage.ordinal for stage in run.stage_logs}
        missing = [ordinal for ordinal in range(1, len(STAGES) + 1) if ordinal not in existing]
        for index, ordinal in enumerate(missing):
            run.stage_logs.append(stage_log(run.id, ordinal, "failed" if index == 0 else "skipped",
                                            error_count=int(index == 0)))
        run.status = "failed"
        run.error_code = "interrupted"
        run.error_message = "Pipeline was interrupted."
        run.finished_at = now()
    db.session.commit()


def run_pipeline(attempt, actor_id, payload, received_at, origin="web"):
    context = Context(attempt.id, actor_id, payload, received_at, origin)
    run = PipelineRun(attempt_id=context.attempt_id, actor_id=actor_id, origin=origin)
    db.session.add(run)
    db.session.commit()
    run_id = run.id
    for ordinal, stage in enumerate(STAGES, 1):
        records_in = context.records
        start = perf_counter()
        try:
            stage.run(context)
        except Exception as exc:
            runtime_ms = round((perf_counter() - start) * 1000)
            db.session.rollback()
            code = exc.code if isinstance(exc, ApiError) else "pipeline_failure"
            message = exc.message if isinstance(exc, ApiError) else "Pipeline stage failed."
            if not isinstance(exc, ApiError):
                current_app.logger.exception("Pipeline stage %s failed", ordinal)
            db.session.add(stage_log(run_id, ordinal, "failed", records_in=records_in,
                                     runtime_ms=runtime_ms, error_count=1, message=message))
            for skipped in range(ordinal + 1, len(STAGES) + 1):
                db.session.add(stage_log(run_id, skipped, "skipped"))
            run.status, run.error_code, run.error_message = "failed", code, message
            run.finished_at = now()
            db.session.commit()
            raise
        db.session.add(stage_log(run_id, ordinal, "done", records_in=records_in,
                                 records_out=context.records,
                                 runtime_ms=round((perf_counter() - start) * 1000)))
        db.session.commit()
    run.status = "done"
    run.finished_at = now()
    db.session.commit()
    return context.result


def run_data(run):
    return {
        "id": run.id, "attempt_id": run.attempt_id, "origin": run.origin, "status": run.status,
        "started_at": utc(run.started_at).isoformat(),
        "finished_at": utc(run.finished_at).isoformat() if run.finished_at else None,
        "error_code": run.error_code, "error_message": run.error_message,
        "stages": [{key: getattr(stage, key) for key in (
            "stage", "ordinal", "status", "records_in", "records_out", "runtime_ms",
            "error_count", "message")} for stage in run.stage_logs],
    }


def main():
    from app import create_app
    from services.attempt_service import start_attempt

    parser = argparse.ArgumentParser(description="Replay a fictional TypeTrack fixture.")
    parser.add_argument("--interactive", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1] / "data"
    paths = sorted((root / "raw").glob("*.json"))
    if args.interactive:
        for index, path in enumerate(paths, 1):
            print(f"{index}. {path.name}")
        try:
            selection = int(input("Choose a fixture: "))
            if not 1 <= selection <= len(paths):
                raise ValueError
            paths = [paths[selection - 1]]
        except ValueError:
            parser.error("Choose a listed fixture number.")
    app = create_app()
    with app.app_context():
        if app.config["APP_ENV"] == "production":
            parser.error("Run fixtures on a development database.")
        for path in paths:
            fixture = json.loads(path.read_text(encoding="utf-8"))
            student = db.session.scalar(select(User).filter_by(
                email=fixture["student_email"], role="student", is_demo=True))
            if student is None:
                parser.error("Run the foundation seed first.")
            attempt = start_attempt(student, fixture["attempt"])
            result = run_pipeline(attempt, student.id, {"events": fixture["events"]},
                                  utc(attempt.deadline_at), "cli")
            output = root / "processed" / path.name
            output.parent.mkdir(exist_ok=True)
            output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
            print(f"{output.relative_to(root.parent)} | {result['wpm']} WPM | {result['accuracy']}% accuracy")


if __name__ == "__main__":
    main()
